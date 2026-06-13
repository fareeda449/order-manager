"""
تبويب المخزن — إدارة مخزون الأصناف: عرض، بحث، استيراد رصيد، صرف، تسوية، وعرض حركة الصنف.
"""
import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from ..utils.widgets import add_text_context_menu


class InventoryTab:
    """تبويب المخزن: عرض الرصيد مع إحصائيات، بحث، فلترة، وإدارة الأصناف (إضافة/صرف/تسوية/حركة)."""

    def __init__(self, app, parent):
        """تهيئة التبويب بمرجع للتطبيق الأب والإطار الأب."""
        self.app = app
        self.parent = parent

    def build(self):
        """بناء واجهة التبويب: بطاقات إحصائيات (أعلى)، شجرة الأصناف مع ترقيم (يمين)، حركة الصنف (يسار)."""
        f = ttk.Frame(self.parent, padding=6)
        f.pack(fill="both", expand=True)

        top = ttk.Frame(f)
        top.pack(fill="x")
        ttk.Label(top, text="⑥ المخزن - مخزون الأصناف", style="Title.TLabel").pack(side="left")
        ttk.Button(top, text="🔄 تحديث", command=self.refresh).pack(side="right", padx=2)

        self.app.inv_cards = ttk.Frame(f)
        self.app.inv_cards.pack(fill="x", pady=3)
        for lbl in ("إجمالي الأصناف", "إجمالي الكميات", "قيمة المخزن"):
            card = tk.Frame(self.app.inv_cards, bg="#2d5a8c", width=150, height=50, relief="solid", bd=1)
            card.pack(side="left", padx=4)
            card.pack_propagate(False)
            tk.Label(card, text=lbl, fg="white", bg="#2d5a8c", font=("Segoe UI", 7)).pack(anchor="w", padx=5, pady=(2, 0))
            setattr(self.app, f"inv_{lbl}_val", tk.Label(card, text="0", fg="white", bg="#2d5a8c",
                     font=("Segoe UI", 13, "bold")))
            getattr(self.app, f"inv_{lbl}_val").pack(anchor="w", padx=5)

        search_f = ttk.Frame(f)
        search_f.pack(fill="x", pady=3)
        ttk.Label(search_f, text="🔍").pack(side="left")
        self.app.inv_search = tk.StringVar()
        self.app.inv_search.trace_add("write", lambda *_: self._inv_filter())
        ttk.Entry(search_f, textvariable=self.app.inv_search).pack(side="left", fill="x", expand=True, padx=3)
        ttk.Label(search_f, text="قسم:").pack(side="left", padx=(5, 0))
        self.app.inv_cat_filter = tk.StringVar(value="الكل")
        self.app.inv_cat_combo = ttk.Combobox(search_f, textvariable=self.app.inv_cat_filter, state="readonly", width=12)
        self.app.inv_cat_combo.pack(side="left", padx=2)
        self.app.inv_cat_combo.bind("<<ComboboxSelected>>", lambda *_: self._inv_filter())

        paned = ttk.PanedWindow(f, orient="horizontal")
        paned.pack(fill="both", expand=True, pady=3)

        left = ttk.LabelFrame(paned, text="الأصناف في المخزن", padding=3)
        paned.add(left, weight=2)

        cols = ("code", "desc", "cat", "qty", "unit", "price", "avg_price", "value", "min_stock")
        self.app.inv_tree = ttk.Treeview(left, columns=cols, show="headings", height=10)
        for c, h, w in [("code", "الكود", 55), ("desc", "البيان", 140),
                         ("cat", "القسم", 60), ("qty", "الرصيد", 55),
                         ("unit", "الوحدة", 40), ("price", "آخر سعر", 60),
                         ("avg_price", "متوسط السعر", 60), ("value", "القيمة", 65),
                         ("min_stock", "حد الطلب", 50)]:
            self.app.inv_tree.heading(c, text=h)
            self.app.inv_tree.column(c, width=w, anchor="center" if c != "desc" else "w")
        self.app.inv_tree.pack(fill="both", expand=True)
        self.app.inv_tree.bind("<<TreeviewSelect>>", self._on_inv_sel)
        self.app.inv_tree.tag_configure("low", foreground="#cc6600")
        self.app.inv_tree.tag_configure("empty", foreground="#cc0000")

        inv_pg = ttk.Frame(left)
        inv_pg.pack(fill="x")
        self.app._inv_pg_lbl = ttk.Label(inv_pg, text="الصفحة 1 من 1")
        self.app._inv_pg_lbl.pack(side="left", padx=5)
        ttk.Button(inv_pg, text="▶", width=3,
                   command=lambda: self._inv_pg(1)).pack(side="right")
        ttk.Button(inv_pg, text="◀", width=3,
                   command=lambda: self._inv_pg(-1)).pack(side="right", padx=2)

        bf = ttk.Frame(left)
        bf.pack(fill="x", pady=4)
        ttk.Button(bf, text="📂 استيراد رصيد (Excel)", command=self.inv_import_excel).pack(side="left", padx=1)
        ttk.Button(bf, text="➕ إضافة صنف", command=self.inv_add_item).pack(side="left", padx=1)
        ttk.Button(bf, text="📤 صرف من المخزن", command=self.inv_consume).pack(side="left", padx=1)
        ttk.Button(bf, text="⚖️ تسوية", command=self.inv_adjust).pack(side="left", padx=1)
        ttk.Button(bf, text="📋 حركة الصنف", command=self.inv_show_movements, state="disabled").pack(side="left", padx=1)
        self.app.inv_count_lbl = ttk.Label(bf, text="0 صنف")
        self.app.inv_count_lbl.pack(side="right", padx=5)

        right = ttk.LabelFrame(paned, text="حركة الصنف", padding=5)
        paned.add(right, weight=1)

        self.app.inv_detail = ttk.Label(right, text="اختر صنفاً لعرض حركته", font=("Segoe UI", 9))
        self.app.inv_detail.pack(anchor="w")

        cols2 = ("date", "type", "qty", "balance", "ref")
        self.app.inv_mov_tree = ttk.Treeview(right, columns=cols2, show="headings", height=8)
        for c, h, w in [("date", "التاريخ", 80), ("type", "النوع", 65),
                         ("qty", "الكمية", 50), ("balance", "الرصيد", 55),
                         ("ref", "المرجع", 100)]:
            self.app.inv_mov_tree.heading(c, text=h)
            self.app.inv_mov_tree.column(c, width=w, anchor="center")
        self.app.inv_mov_tree.pack(fill="both", expand=True)

    def refresh(self):
        """تحديث إحصائيات المخزن وقائمة الأصناف مع تطبيق الفلتر والبحث."""
        summary = self.app.db.get_inventory_summary()
        for attr, val in [("inv_إجمالي الأصناف_val", str(summary["total_items"])),
                           ("inv_إجمالي الكميات_val", str(int(summary["total_qty"]))),
                           ("inv_قيمة المخزن_val", f"{summary['total_value']:.2f}")]:
            try:
                getattr(self.app, attr).config(text=val)
            except AttributeError:
                pass

        inventory = self.app.db.get_inventory()
        cats = set()
        for item in inventory:
            cats.add(item.get("category", ""))
        self.app.inv_cat_combo["values"] = ["الكل"] + sorted(c for c in cats if c)
        self.app.inv_cat_combo.set("الكل")

        search = self.app.inv_search.get().strip().lower()
        cat_filt = self.app.inv_cat_filter.get()
        self.app._inv_pg_data = []
        for item in inventory:
            if search and search not in item["code"].lower() and search not in item["desc"].lower():
                continue
            if cat_filt and cat_filt != "الكل" and item.get("category", "") != cat_filt:
                continue
            self.app._inv_pg_data.append(item)
        self.app._inv_pg_page = 0
        self._render_inv_page()

    def _inv_filter(self):
        """تطبيق فلتر البحث والنقر على refresh."""
    # (تُعيد تحميل القائمة بالكامل عبر refresh)

    def _render_inv_page(self):
        """عرض صفحة من جدول المخزن مع الترقيم وتلوين الأصناف منخفضة/منتهية الرصيد."""
        for row in self.app.inv_tree.get_children():
            self.app.inv_tree.delete(row)
        data = self.app._inv_pg_data
        sz = self.app._inv_pg_size
        pg = self.app._inv_pg_page
        total_pages = max((len(data) + sz - 1) // sz, 1)
        pg = min(pg, total_pages - 1)
        self.app._inv_pg_page = pg
        start = pg * sz
        end = start + sz
        for item in data[start:end]:
            val = item["qty"] * item.get("avg_price", 0)
            min_stock = item.get("min_stock", 0)
            tag = ""
            if item["qty"] <= 0:
                tag = "empty"
            elif min_stock > 0 and item["qty"] <= min_stock:
                tag = "low"
            self.app.inv_tree.insert("", "end", tags=(tag,) if tag else (),
                                     values=(item["code"], item["desc"], item.get("category", ""),
                                             item["qty"], item.get("unit", ""),
                                             item.get("last_price", 0), item.get("avg_price", 0),
                                             f"{val:.2f}", min_stock))
        self.app.inv_count_lbl.config(text=f"{len(data)} صنف  —  الصفحة {pg+1} من {total_pages}")
        self.app.inv_detail.config(text="اختر صنفاً لعرض حركته")
        self.app.inv_mov_tree.delete(*self.app.inv_mov_tree.get_children())

    def _inv_pg(self, delta):
        """التنقل بين صفحات المخزن (السابق/التالي)."""
        dp = self.app._inv_pg_page + delta
        total = max((len(self.app._inv_pg_data) + self.app._inv_pg_size - 1) // self.app._inv_pg_size, 1)
        if 0 <= dp < total:
            self.app._inv_pg_page = dp
            self._render_inv_page()

    def _on_inv_sel(self, e):
        """عرض حركة الصنف المحدد في شجرة الحركة."""
        sel = self.app.inv_tree.selection()
        if not sel:
            return
        vals = self.app.inv_tree.item(sel[0], "values")
        code = vals[0]
        item = self.app.db.get_inventory_item(code)
        if not item:
            return
        self.app.inv_detail.config(text=f"{item['desc']} — الرصيد: {item['qty']} {item.get('unit', '')}")
        self.app.inv_mov_tree.delete(*self.app.inv_mov_tree.get_children())
        type_map = {"initial": "📥 رصيد افتتاحي", "receive": "📦 وارد", "consume": "📤 صرف",
                     "adjust_inc": "⚖️ زيادة", "adjust_dec": "⚖️ تسوية"}
        for m in self.app.db.get_inventory_movements(code):
            qty = m["qty"]
            qty_str = f"+{qty}" if qty > 0 else str(qty)
            self.app.inv_mov_tree.insert("", "end", values=(
                m["date"][:16], type_map.get(m["type"], m["type"]),
                qty_str, m["balance_after"], m.get("ref", "")))

    def inv_import_excel(self):
        """استيراد رصيد أول المدة من ملف Excel."""
        path = filedialog.askopenfilename(
            title="اختر ملف Excel لرصيد أول المدة",
            filetypes=[("Excel", "*.xlsx *.xls"), ("All", "*.*")],
        )
        if not path:
            return
        try:
            count = self.app.db.import_inventory_from_excel(path)
            if count:
                messagebox.showinfo("تم", f"✅ تم استيراد {count} صنف إلى المخزن")
                self.refresh()
            else:
                messagebox.showwarning("", "لم يتم العثور على أصناف صالحة في الملف\n"
                                      "تأكد من التنسيق: كود | بيان | كمية | وحدة | سعر")
        except Exception as e:
            messagebox.showerror("خطأ", f"فشل الاستيراد:\n{e}")

    def inv_add_item(self):
        """فتح نافذة إضافة صنف جديد إلى المخزن (رصيد أول المدة)."""
        d = tk.Toplevel(self.app.root)
        d.title("إضافة رصيد أول المدة")
        d.geometry("450x220")
        d.grab_set()

        f = ttk.Frame(d, padding=10)
        f.pack(fill="both", expand=True)
        ttk.Label(f, text="إضافة صنف إلى المخزن", font=("Segoe UI", 12, "bold")).pack(anchor="w")

        fields = [("الكود:", "ac_code"), ("البيان:", "ac_desc"), ("الكمية:", "ac_qty"),
                   ("الوحدة:", "ac_unit"), ("السعر:", "ac_price"), ("القسم:", "ac_cat")]
        for label, attr in fields:
            rf = ttk.Frame(f)
            rf.pack(fill="x", pady=1)
            ttk.Label(rf, text=label, width=10).pack(side="left")
            setattr(self.app, attr, tk.StringVar())
            ttk.Entry(rf, textvariable=getattr(self.app, attr), width=25).pack(side="left", padx=3)

        def save():
            code = self.app.ac_code.get().strip()
            desc = self.app.ac_desc.get().strip()
            qty_s = self.app.ac_qty.get().strip()
            unit = self.app.ac_unit.get().strip()
            price_s = self.app.ac_price.get().strip()
            cat = self.app.ac_cat.get().strip()
            if not code or not qty_s:
                return messagebox.showerror("", "أدخل الكود والكمية على الأقل")
            try:
                qty = float(qty_s)
                price = float(price_s) if price_s else 0
            except ValueError:
                return messagebox.showerror("", "الكمية والسعر أرقام")
            self.app.db.set_initial_stock(code, desc, qty, unit, price, cat)
            messagebox.showinfo("تم", f"✅ تم إضافة {desc} إلى المخزن")
            d.destroy()
            self.refresh()

        bf = ttk.Frame(f)
        bf.pack(fill="x", pady=5)
        ttk.Button(bf, text="💾 حفظ", command=save).pack(side="left", padx=3)
        ttk.Button(bf, text="إلغاء", command=d.destroy).pack(side="left", padx=3)

    def inv_consume(self):
        """فتح نافذة صرف كمية من الصنف المحدد من المخزن."""
        sel = self.app.inv_tree.selection()
        if not sel:
            return messagebox.showwarning("", "اختر صنفاً من المخزن أولاً")
        vals = self.app.inv_tree.item(sel[0], "values")
        code, desc, current_qty = vals[0], vals[1], float(vals[3])

        d = tk.Toplevel(self.app.root)
        d.title(f"صرف من المخزن - {desc}")
        d.geometry("400x250")
        d.grab_set()

        f = ttk.Frame(d, padding=12)
        f.pack(fill="both", expand=True)
        ttk.Label(f, text=f"صرف: {desc}", font=("Segoe UI", 12, "bold")).pack(anchor="w")
        ttk.Label(f, text=f"الرصيد الحالي: {current_qty}", font=("Segoe UI", 10)).pack(anchor="w", pady=3)
        ttk.Label(f, text="الكمية المنصرفة:").pack(anchor="w", pady=(8, 0))
        qty_v = tk.StringVar()
        ttk.Entry(f, textvariable=qty_v, width=15).pack(anchor="w")
        ttk.Label(f, text="الغرض/ملاحظات:").pack(anchor="w", pady=(5, 0))
        notes_v = tk.StringVar()
        ttk.Entry(f, textvariable=notes_v, width=30).pack(fill="x")
        ttk.Label(f, text="رقم إذن الصرف:").pack(anchor="w", pady=(5, 0))
        ref_v = tk.StringVar()
        ttk.Entry(f, textvariable=ref_v, width=20).pack(anchor="w")

        def save():
            try:
                qty = float(qty_v.get().strip())
            except ValueError:
                return messagebox.showerror("", "أدخل كمية صحيحة")
            if qty <= 0:
                return messagebox.showerror("", "الكمية يجب أن تكون أكبر من صفر")
            ok, result = self.app.db.consume_from_inventory(code, qty, notes_v.get().strip(), ref_v.get().strip())
            if ok:
                messagebox.showinfo("تم", f"✅ تم صرف {qty} وحدة\nالرصيد المتبقي: {result}")
                d.destroy()
                self.refresh()
            else:
                messagebox.showerror("خطأ", result)

        bf = ttk.Frame(f)
        bf.pack(fill="x", pady=8)
        ttk.Button(bf, text="💾 صرف", command=save).pack(side="left", padx=3)
        ttk.Button(bf, text="إلغاء", command=d.destroy).pack(side="left", padx=3)

    def inv_adjust(self):
        """فتح نافذة تسوية مخزنية (زيادة أو نقصان) للصنف المحدد."""
        sel = self.app.inv_tree.selection()
        if not sel:
            return messagebox.showwarning("", "اختر صنفاً من المخزن أولاً")
        vals = self.app.inv_tree.item(sel[0], "values")
        code, desc, current_qty = vals[0], vals[1], float(vals[3])

        d = tk.Toplevel(self.app.root)
        d.title(f"تسوية مخزنية - {desc}")
        d.geometry("400x230")
        d.grab_set()

        f = ttk.Frame(d, padding=12)
        f.pack(fill="both", expand=True)
        ttk.Label(f, text=f"تسوية: {desc}", font=("Segoe UI", 12, "bold")).pack(anchor="w")
        ttk.Label(f, text=f"الرصيد الحالي: {current_qty}", font=("Segoe UI", 10)).pack(anchor="w", pady=3)
        ttk.Label(f, text="التعديل (موجب للزيادة، سالب للنقصان):").pack(anchor="w", pady=(5, 0))
        qty_v = tk.StringVar(value="0")
        ttk.Entry(f, textvariable=qty_v, width=15).pack(anchor="w")
        ttk.Label(f, text="سبب التسوية:").pack(anchor="w", pady=(5, 0))
        notes_v = tk.StringVar()
        ttk.Entry(f, textvariable=notes_v, width=35).pack(fill="x")

        def save():
            try:
                qty = float(qty_v.get().strip())
            except ValueError:
                return messagebox.showerror("", "أدخل رقماً صحيحاً")
            if qty == 0:
                return messagebox.showerror("", "التعديل لا يمكن أن يكون صفراً")
            ok, result = self.app.db.adjust_inventory(code, qty, notes_v.get().strip())
            if ok:
                msg = "زيادة" if qty > 0 else "نقصان"
                messagebox.showinfo("تم", f"✅ تم تسجيل {msg} بمقدار {abs(qty)}\nالرصيد الجديد: {result}")
                d.destroy()
                self.refresh()
            else:
                messagebox.showerror("خطأ", result)

        bf = ttk.Frame(f)
        bf.pack(fill="x", pady=8)
        ttk.Button(bf, text="💾 تطبيق التسوية", command=save).pack(side="left", padx=3)
        ttk.Button(bf, text="إلغاء", command=d.destroy).pack(side="left", padx=3)

    def inv_show_movements(self):
        """فتح نافذة منفصلة لعرض كامل حركة الصنف المحدد (جميع الإدخالات)."""
        sel = self.app.inv_tree.selection()
        if not sel:
            return
        vals = self.app.inv_tree.item(sel[0], "values")
        code, desc = vals[0], vals[1]
        item = self.app.db.get_inventory_item(code)
        if not item:
            return

        d = tk.Toplevel(self.app.root)
        d.title(f"حركة الصنف - {desc}")
        d.geometry("650x400")
        d.grab_set()

        f = ttk.Frame(d, padding=10)
        f.pack(fill="both", expand=True)

        info = (f"الصنف: {desc} ({code})\n"
                f"الرصيد الحالي: {item['qty']} {item.get('unit', '')}\n"
                f"آخر سعر: {item.get('last_price', 0):.2f}\n"
                f"متوسط السعر: {item.get('avg_price', 0):.2f}")
        ttk.Label(f, text=info, font=("Segoe UI", 10)).pack(anchor="w")

        cols = ("date", "type", "qty", "balance", "ref", "notes", "supplier")
        tree = ttk.Treeview(f, columns=cols, show="headings", height=12)
        for c, h, w in [("date", "التاريخ", 120), ("type", "النوع", 70),
                         ("qty", "الكمية", 55), ("balance", "الرصيد بعد", 65),
                         ("ref", "المرجع", 80), ("notes", "ملاحظات", 100),
                         ("supplier", "المورد", 100)]:
            tree.heading(c, text=h)
            tree.column(c, width=w, anchor="center")
        tree.pack(fill="both", expand=True, pady=5)

        type_map = {"initial": "📥 رصيد افتتاحي", "receive": "📦 وارد", "consume": "📤 صرف",
                     "adjust_inc": "⚖️ زيادة", "adjust_dec": "⚖️ تسوية"}
        for m in self.app.db.get_inventory_movements(code, limit=200):
            qty = m["qty"]
            qty_str = f"+{qty}" if qty > 0 else str(qty)
            tree.insert("", "end", values=(
                m["date"][:16], type_map.get(m["type"], m["type"]),
                qty_str, m["balance_after"],
                m.get("ref", ""), m.get("notes", ""), m.get("supplier", "")))

        ttk.Button(f, text="إغلاق", command=d.destroy).pack()
