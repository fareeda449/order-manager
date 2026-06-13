"""
تبويب معالجة كشف الطلبية — تحميل ملف Excel، ربط الأصناف بالموردين، وتعديل الكميات والأسعار.
"""
import os
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from ..utils.widgets import add_text_context_menu
from ..excel_parser import parse_order_excel


class OrderProcessingTab:
    """تبويب معالجة الطلبيات: تحميل ملف Excel، عرض الأصناف، ربطها بالموردين، وتعديل البيانات."""

    def __init__(self, app, parent):
        """تهيئة التبويب بمرجع للتطبيق الأب والإطار الأب."""
        self.app = app
        self.parent = parent

    def build(self):
        """بناء واجهة التبويب: شجرة الأصناف (يمين) ولوحة الربط والتعديل (يسار)."""
        f = ttk.Frame(self.parent, padding=8)
        f.pack(fill="both", expand=True)

        top = ttk.Frame(f)
        top.pack(fill="x")
        ttk.Label(top, text="معالجة كشف الطلبية", style="Title.TLabel").pack(side="left")
        self.app.load_btn = ttk.Button(top, text="📂 اختيار ملف الطلبية", command=self.load_order)
        self.app.load_btn.pack(side="left", padx=10)
        self.app.file_lbl = ttk.Label(top, text="", foreground="gray")
        self.app.file_lbl.pack(side="left", padx=5)
        self.app.prog = ttk.Progressbar(f, length=400)
        self.app.prog.pack(fill="x", pady=5)

        paned = ttk.PanedWindow(f, orient="horizontal")
        paned.pack(fill="both", expand=True)

        left = ttk.LabelFrame(paned, text="الأصناف المستخرجة", padding=5)
        paned.add(left, weight=1)

        self.app.stats_lbl = ttk.Label(left, text="", font=("", 9))
        self.app.stats_lbl.pack(anchor="w")

        cols = ("code", "desc", "old_price", "price", "diff", "qty", "unit", "total", "supplier")
        self.app.item_tree = ttk.Treeview(left, columns=cols, show="headings", height=12)
        for c, w, h in [("code", 55, "الكود"), ("desc", 150, "البيان"),
                         ("old_price", 60, "القديم"), ("price", 60, "الجديد"),
                         ("diff", 55, "الفرق"), ("qty", 45, "الكمية"),
                         ("unit", 40, "الوحدة"), ("total", 65, "الإجمالي"),
                         ("supplier", 105, "المورد")]:
            self.app.item_tree.heading(c, text=h)
            self.app.item_tree.column(c, width=w, anchor="center" if c not in ("desc",) else "w")
        self.app.item_tree.pack(fill="both", expand=True)
        self.app.item_tree.bind("<<TreeviewSelect>>", self._on_item_sel)

        right = ttk.LabelFrame(paned, text="ربط الصنف بمورد", padding=10)
        paned.add(right, weight=1)

        ttk.Label(right, text="① اختر صنفاً من القائمة").pack(anchor="w", pady=2)
        ttk.Label(right, text="② اختر المورد:").pack(anchor="w", pady=(8, 2))
        self.app.assign_combo = ttk.Combobox(right, state="readonly", width=35)
        self.app.assign_combo.pack(fill="x")

        ttk.Label(right, text="③ أو أدخل اسم مورد جديد:").pack(anchor="w", pady=(8, 2))
        nf = ttk.Frame(right)
        nf.pack(fill="x")
        self.app.new_sup_name = tk.StringVar()
        ttk.Entry(nf, textvariable=self.app.new_sup_name, width=18).pack(side="left", padx=(0, 3))
        self.app.new_sup_phone = tk.StringVar()
        ttk.Entry(nf, textvariable=self.app.new_sup_phone, width=14).pack(side="left")

        bf = ttk.Frame(right)
        bf.pack(fill="x", pady=10)
        ttk.Button(bf, text="🔗 ربط", command=self.assign_item).pack(side="left", padx=2)
        ttk.Button(bf, text="🔗 ربط تلقائي", command=self.auto_assign).pack(side="left", padx=2)

        ttk.Separator(right, orient="horizontal").pack(fill="x", pady=5)
        ttk.Label(right, text="تعديل الكمية والسعر:", font=("Segoe UI", 10, "bold")).pack(anchor="w")

        ef = ttk.Frame(right)
        ef.pack(fill="x", pady=3)
        ttk.Label(ef, text="الكمية:").pack(side="left")
        self.app.edit_qty = tk.StringVar()
        ttk.Entry(ef, textvariable=self.app.edit_qty, width=10).pack(side="left", padx=3)
        ttk.Label(ef, text="سعر الوحدة:").pack(side="left", padx=(8, 0))
        self.app.edit_price = tk.StringVar()
        ttk.Entry(ef, textvariable=self.app.edit_price, width=10).pack(side="left", padx=3)
        ttk.Button(ef, text="تطبيق", command=self.apply_edit).pack(side="left", padx=5)

        self.app.remarks = tk.Text(right, height=4, width=35, font=("Segoe UI", 9))
        self.app.remarks.pack(fill="x", pady=5)
        self.app.remarks.insert("1.0", "ملاحظات للرسالة (اختياري):")
        add_text_context_menu(self.app.remarks)

        self.app.go_btn = ttk.Button(right, text="📤 → مراجعة وإرسال",
                                     command=self.go_tab3, state="disabled")
        self.app.go_btn.pack(pady=5)

    def refresh(self):
        """تحديث قائمة الموردين في combobox الربط."""
        self._refresh_combo()

    def load_order(self):
        """فتح نافذة اختيار ملف Excel وتحميل الأصناف في خيط منفصل."""
        path = filedialog.askopenfilename(
            title="اختر كشف الطلبية",
            filetypes=[("Excel", "*.xlsx *.xls"), ("All", "*.*")],
        )
        if not path:
            return
        self.app.current_file = path
        self.app.file_lbl.config(text=os.path.basename(path))
        self.app.load_btn.config(state="disabled")
        self.app.prog["value"] = 0

        def run():
            try:
                items = parse_order_excel(path)
                self.app.root.after(0, lambda: self._on_loaded(items))
            except ImportError:
                self.app.root.after(0, lambda: self._on_err("مكتبة xlrd غير موجودة لقراءة .xls\nشغّل: pip install xlrd"))
            except Exception as e:
                err = str(e)
                if "zipfile" in err.lower() or "bad" in err.lower():
                    err = "الملف تالف أو ليس ملف Excel صحيح.\nحاول فتحه في Excel وحفظه مرة أخرى بصيغة .xlsx"
                self.app.root.after(0, lambda: self._on_err(err))

        threading.Thread(target=run, daemon=True).start()

    def _on_loaded(self, items):
        """معالجة الأصناف بعد تحميلها: عرضها في الشجرة مع إحصائيات الأسعار والربط."""
        self.app.current_items = items
        self.app.load_btn.config(state="normal")
        self.app.prog["value"] = 100
        self.app.item_tree.delete(*self.app.item_tree.get_children())
        self.app.unmatched = []
        price_up = 0
        price_down = 0
        price_new = 0

        for it in items:
            sid = self.app.db.get_item_supplier(it["code"])
            sname = ""
            if sid is not None:
                s = self.app.db.get_supplier(sid)
                if s:
                    sname = s["name"]
            else:
                self.app.unmatched.append(it)
            qty = it.get("qty", 0)
            price = it.get("price", 0)
            total_price = it.get("total", 0) or (qty * price)
            old_price = self.app.db.get_last_price(it["code"])
            if old_price is not None and old_price > 0:
                diff = price - old_price
                diff_str = f"+{diff:.2f}" if diff > 0 else f"{diff:.2f}"
                if diff > 0:
                    price_up += 1
                elif diff < 0:
                    price_down += 1
            else:
                old_price = 0
                diff = 0
                diff_str = "جديد"
                price_new += 1
            if price > 0:
                self.app.db.set_last_price(it["code"], price)

            tag = ""
            if isinstance(diff, float) and diff > 0:
                tag = "up"
            elif isinstance(diff, float) and diff < 0:
                tag = "down"
            self.app.item_tree.insert("", "end", tags=(tag,) if tag else (),
                                      values=(it["code"], it["desc"],
                                              f"{old_price:.2f}" if old_price else "—", price,
                                              diff_str, qty, it.get("unit", ""), total_price, sname))

        self.app.item_tree.tag_configure("up", foreground="#cc0000")
        self.app.item_tree.tag_configure("down", foreground="#007700")

        matched = len(items) - len(self.app.unmatched)
        info = f"{len(items)} صنف | ✅ {matched} مرتبط"
        if price_up:
            info += f" | 🔺{price_up}"
        if price_down:
            info += f" | 🔻{price_down}"
        if price_new:
            info += f" | 🆕{price_new}"
        self.app.stats_lbl.config(text=info)
        self._refresh_combo()
        self.app.msg(f"تم تحميل {len(items)} صنف")

        if self.app.unmatched:
            self.app.go_btn.config(state="disabled")
        else:
            self.app.go_btn.config(state="normal")

    def _on_err(self, msg):
        """عرض رسالة خطأ عند فشل تحميل الملف."""
        self.app.load_btn.config(state="normal")
        self.app.prog["value"] = 0
        messagebox.showerror("خطأ", msg)

    def _refresh_combo(self):
        """تحديث قائمة الموردين في combobox."""
        self.app.assign_combo["values"] = [s["name"] for s in self.app.db.get_suppliers()]

    def _on_item_sel(self, e):
        """عرض الكمية والسعر الحاليين للصنف المحدد في حقول التعديل."""
        sel = self.app.item_tree.selection()
        if sel:
            vals = self.app.item_tree.item(sel[0], "values")
            self.app.edit_qty.set(str(vals[5]) if vals[5] else "0")
            self.app.edit_price.set(str(vals[3]) if vals[3] else "0")
            self.app.remarks.delete("1.0", "end")
            self.app.remarks.insert("1.0", f"ملاحظات لـ {vals[1]} (اختياري):")

    def assign_item(self):
        """ربط الصنف المحدد بمورد (موجود أو جديد) وحفظ العلاقة في قاعدة البيانات."""
        sel = self.app.item_tree.selection()
        if not sel:
            return messagebox.showwarning("", "اختر صنفاً أولاً")
        vals = self.app.item_tree.item(sel[0], "values")
        code = vals[0]

        sname = self.app.assign_combo.get()
        new_name = self.app.new_sup_name.get().strip()
        phone = self.app.new_sup_phone.get().strip()
        final_name = new_name if new_name else sname
        if not final_name:
            return messagebox.showwarning("", "اختر أو أدخل اسم المورد")

        sid = None
        for s in self.app.db.get_suppliers():
            if s["name"] == final_name:
                sid = s["id"]
                break
        if sid is None:
            if not phone:
                return messagebox.showwarning("", "أدخل رقم هاتف المورد الجديد")
            sid = self.app.db.add_supplier(final_name, phone)
            self._refresh_combo()
            self.app.tab1.refresh()

        self.app.db.set_item_supplier(code, sid)
        self.app.tab1.refresh()

        s = self.app.db.get_supplier(sid)
        self.app.item_tree.item(sel[0], values=(vals[0], vals[1], vals[2], vals[3], vals[4], vals[5], vals[6], vals[7], s["name"]))

        self.app.unmatched = [it for it in self.app.current_items
                              if self.app.db.get_item_supplier(it["code"]) is None]
        matched = len(self.app.current_items) - len(self.app.unmatched)
        self.app.stats_lbl.config(
            text=f"{len(self.app.current_items)} صنف | ✅ {matched} مرتبط | ⚠️ {len(self.app.unmatched)} غير مرتبط")
        self.app.go_btn.config(state="normal" if not self.app.unmatched else "disabled")
        self.app.msg(f"تم ربط {vals[1]} ← {s['name']}")

    def apply_edit(self):
        """تطبيق التعديلات على الكمية والسعر للصنف المحدد وتحديث الإجمالي."""
        sel = self.app.item_tree.selection()
        if not sel:
            return messagebox.showwarning("", "اختر صنفاً أولاً")
        vals = list(self.app.item_tree.item(sel[0], "values"))
        old_price_val = vals[2]
        try:
            new_qty = float(self.app.edit_qty.get().strip())
            new_price = float(self.app.edit_price.get().strip())
        except ValueError:
            return messagebox.showerror("", "أدخل أرقام صحيحة للكمية وسعر الوحدة")
        new_total = new_qty * new_price
        old_p = 0
        if old_price_val not in ("—", "", None):
            try:
                old_p = float(old_price_val)
            except:
                pass
        diff = new_price - old_p
        diff_str = f"+{diff:.2f}" if diff > 0 else f"{diff:.2f}" if diff < 0 else "0.00"
        vals[5] = new_qty
        vals[3] = new_price
        vals[4] = diff_str
        vals[7] = new_total
        self.app.item_tree.item(sel[0], values=tuple(vals))
        tags = ()
        if diff > 0:
            tags = ("up",)
        elif diff < 0:
            tags = ("down",)
        self.app.item_tree.item(sel[0], tags=tags)
        code = vals[0]
        for it in self.app.current_items:
            if it["code"] == code:
                it["qty"] = new_qty
                it["price"] = new_price
                it["total"] = new_total
                break
        self.app.db.set_last_price(code, new_price)
        self.app.msg(f"تم تعديل {vals[1]}: الكمية={new_qty}, سعر الوحدة={new_price}")

    def auto_assign(self):
        """ربط تلقائي للأصناف غير المرتبطة بناءً على بادئة الكود أو تطابق الوصف مع الكتالوج."""
        catalog = self.app.db.data.get("catalog", {}).get("items", {})
        if not catalog:
            prefix_map = {"100": "اغذية", "101": "اغذية", "200": "مشروبات",
                          "201": "مشروبات", "300": "جنرال", "301": "جنرال",
                          "400": "جنرال", "401": "مصنعات", "500": "ادوات التشغيل",
                          "501": "ادوات التشغيل"}
            cat_sup = self.app.db.category_supplier_map()
            assignments = []
            for it in self.app.current_items:
                if self.app.db.get_item_supplier(it["code"]) is not None:
                    continue
                prefix = it["code"][:3]
                cat = prefix_map.get(prefix)
                if cat and cat in cat_sup:
                    assignments.append((it["code"], cat_sup[cat]))
            if assignments:
                self.app.db.set_item_suppliers_bulk(assignments)
                self.app.msg(f"تم ربط {len(assignments)} صنف تلقائياً")
            else:
                self.app.msg("لم يتم العثور على تطابقات.\nاربط يدوياً من القائمة.")
        else:
            assignments = []
            for it in self.app.current_items:
                if self.app.db.get_item_supplier(it["code"]) is not None:
                    continue
                desc = it["desc"]
                best = None
                best_score = 0
                for code, info in catalog.items():
                    cat_desc = info.get("desc", "")
                    sid = self.app.db.get_item_supplier(code)
                    if not sid:
                        continue
                    words = set(desc.split())
                    cat_words = set(cat_desc.split())
                    overlap = len(words & cat_words)
                    if overlap > best_score:
                        best_score = overlap
                        best = sid
                if best and best_score >= 1:
                    assignments.append((it["code"], best))
            if assignments:
                self.app.db.set_item_suppliers_bulk(assignments)
            if assignments:
                self.app.msg(f"تم ربط {len(assignments)} صنف تلقائياً")
            self._on_loaded(self.app.current_items)

    def go_tab3(self):
        """الانتقال إلى تبويب المراجعة بعد الانتهاء من الربط."""
        self.app.nb.select(self.app.t3)
        self.app.tab3.refresh()
