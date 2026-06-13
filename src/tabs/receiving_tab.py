"""
تبويب استلام الطلبيات — متابعة وصول الطلبيات من الموردين، تعديل الكميات المستلمة، وإنشاء الفواتير.
"""
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime


class ReceivingTab:
    """تبويب الاستلام: عرض الطلبيات الواردة، تعديل كميات الاستلام، تأكيد الاستلام، وإنشاء فاتورة."""

    def __init__(self, app, parent):
        """تهيئة التبويب بمرجع للتطبيق الأب والإطار الأب."""
        self.app = app
        self.parent = parent

    def build(self):
        """بناء واجهة التبويب: شجرة الطلبيات (يسار) مع التصفية، وتفاصيل الاستلام (يمين)."""
        f = ttk.Frame(self.parent, padding=8)
        f.pack(fill="both", expand=True)

        top = ttk.Frame(f)
        top.pack(fill="x")
        ttk.Label(top, text="④ استلام الطلبيات من الموردين", style="Title.TLabel").pack(side="left")
        ttk.Button(top, text="🔄 تحديث", command=self.refresh).pack(side="right", padx=2)

        paned = ttk.PanedWindow(f, orient="horizontal")
        paned.pack(fill="both", expand=True, pady=5)

        left = ttk.LabelFrame(paned, text="الطلبيات الواردة", padding=5)
        paned.add(left, weight=1)

        cols = ("id", "supplier", "date", "items", "status")
        self.app.rec_tree = ttk.Treeview(left, columns=cols, show="headings", height=12)
        self.app.rec_tree.heading("id", text="#")
        self.app.rec_tree.heading("supplier", text="المورد")
        self.app.rec_tree.heading("date", text="تاريخ الطلب")
        self.app.rec_tree.heading("items", text="الأصناف")
        self.app.rec_tree.heading("status", text="الحالة")
        self.app.rec_tree.column("id", width=35, anchor="center")
        self.app.rec_tree.column("supplier", width=140)
        self.app.rec_tree.column("date", width=90, anchor="center")
        self.app.rec_tree.column("items", width=55, anchor="center")
        self.app.rec_tree.column("status", width=80, anchor="center")
        self.app.rec_tree.pack(fill="both", expand=True)
        self.app.rec_tree.bind("<<TreeviewSelect>>", self._on_rec_sel)

        bf = ttk.Frame(left)
        bf.pack(fill="x", pady=4)
        ttk.Button(bf, text="➕ استلام جديد", command=self.rec_new).pack(side="left", padx=2)
        ttk.Label(bf, text="تصفية:").pack(side="left", padx=(10, 2))
        self.app.rec_filter = tk.StringVar(value="all")
        self.app.rec_filter.trace_add("write", lambda *_: self.refresh())
        for val, txt in [("all", "الكل"), ("pending", "معلق"), ("partial", "جزئي"), ("complete", "مكتمل")]:
            ttk.Radiobutton(bf, text=txt, variable=self.app.rec_filter, value=val).pack(side="left", padx=1)

        right = ttk.LabelFrame(paned, text="تفاصيل الاستلام", padding=8)
        paned.add(right, weight=1)

        self.app.rec_info = ttk.Label(right, text="اختر طلبية من القائمة", font=("Segoe UI", 10))
        self.app.rec_info.pack(anchor="w")

        cols2 = ("code", "desc", "qty_ord", "qty_rec", "unit", "price", "notes")
        self.app.rec_items_tree = ttk.Treeview(right, columns=cols2, show="headings", height=8)
        for c, h, w in [("code", "الكود", 55), ("desc", "البيان", 130),
                         ("qty_ord", "مطلوب", 50), ("qty_rec", "مستلم", 55),
                         ("unit", "الوحدة", 45), ("price", "السعر", 60),
                         ("notes", "ملاحظات", 100)]:
            self.app.rec_items_tree.heading(c, text=h)
            self.app.rec_items_tree.column(c, width=w, anchor="center" if c != "desc" else "w")
        self.app.rec_items_tree.pack(fill="both", expand=True, pady=5)
        self.app.rec_items_tree.bind("<<TreeviewSelect>>", self._on_rec_item_sel)

        edit_f = ttk.LabelFrame(right, text="تعديل الكمية المستلمة", padding=5)
        edit_f.pack(fill="x", pady=3)

        ef = ttk.Frame(edit_f)
        ef.pack(fill="x")
        ttk.Label(ef, text="الكمية المستلمة:").pack(side="left")
        self.app.rec_edit_qty = tk.StringVar()
        ttk.Entry(ef, textvariable=self.app.rec_edit_qty, width=10).pack(side="left", padx=3)
        ttk.Label(ef, text="سعر الوحدة:").pack(side="left", padx=(8, 0))
        self.app.rec_edit_price = tk.StringVar()
        ttk.Entry(ef, textvariable=self.app.rec_edit_price, width=10).pack(side="left", padx=3)
        ttk.Label(ef, text="ملاحظات:").pack(side="left", padx=(8, 0))
        self.app.rec_edit_notes = tk.StringVar()
        ttk.Entry(ef, textvariable=self.app.rec_edit_notes, width=15).pack(side="left", padx=3)
        ttk.Button(ef, text="تطبيق", command=self.rec_apply_item).pack(side="left", padx=5)

        action_f = ttk.Frame(right)
        action_f.pack(fill="x", pady=5)
        self.app.rec_confirm_btn = ttk.Button(action_f, text="✅ تأكيد الاستلام", command=self.rec_confirm,
                                              state="disabled")
        self.app.rec_confirm_btn.pack(side="left", padx=2)
        self.app.rec_invoice_btn = ttk.Button(action_f, text="📄 إنشاء فاتورة", command=self.rec_create_invoice,
                                              state="disabled")
        self.app.rec_invoice_btn.pack(side="left", padx=2)
        self.app.rec_stat = ttk.Label(action_f, text="")
        self.app.rec_stat.pack(side="right", padx=5)

    def refresh(self):
        """تحديث قائمة الطلبيات حسب الفلتر المحدد (الكل/معلق/جزئي/مكتمل)."""
        filt = self.app.rec_filter.get()
        for row in self.app.rec_tree.get_children():
            self.app.rec_tree.delete(row)
        orders = self.app.db.get_receiving_orders()
        for o in orders:
            if filt != "all" and o["status"] != filt:
                continue
            status_map = {"pending": "⏳ معلق", "partial": "📦 جزئي", "complete": "✅ مكتمل"}
            tot_items = len(o["items"])
            self.app.rec_tree.insert("", "end", values=(
                o["id"], o["supplier_name"], o["order_date"][:10],
                tot_items, status_map.get(o["status"], o["status"])))
        self.app.rec_info.config(text="اختر طلبية من القائمة")
        self.app.rec_items_tree.delete(*self.app.rec_items_tree.get_children())
        self.app.rec_confirm_btn.config(state="disabled")
        self.app.rec_invoice_btn.config(state="disabled")

    def _on_rec_sel(self, e):
        """عرض تفاصيل الطلبية المحددة: الأصناف، الكميات المطلوبة والمستلمة."""
        sel = self.app.rec_tree.selection()
        if not sel:
            return
        vals = self.app.rec_tree.item(sel[0], "values")
        rid = int(vals[0])
        o = self.app.db.get_receiving_order(rid)
        if not o:
            return
        status_map = {"pending": "⏳ معلق", "partial": "📦 مستلم جزئياً", "complete": "✅ مستلم كلياً"}
        self.app.rec_info.config(text=f"المورد: {o['supplier_name']}  |  الحالة: {status_map.get(o['status'], o['status'])}")
        self.app.rec_items_tree.delete(*self.app.rec_items_tree.get_children())
        for it in o["items"]:
            self.app.rec_items_tree.insert("", "end", values=(
                it["code"], it["desc"], it["qty_ordered"],
                it["qty_received"], it.get("unit", ""),
                it["unit_price"], it.get("notes", "")))
        is_complete = o["status"] == "complete"
        self.app.rec_confirm_btn.config(state="disabled" if is_complete else "normal")
        self.app.rec_invoice_btn.config(state="normal")
        self.app.rec_current_rid = rid

    def _on_rec_item_sel(self, e):
        """عرض الكمية والسعر والملاحظات للصنف المحدد في حقول التعديل."""
        sel = self.app.rec_items_tree.selection()
        if sel:
            vals = self.app.rec_items_tree.item(sel[0], "values")
            self.app.rec_edit_qty.set(str(vals[3]))
            self.app.rec_edit_price.set(str(vals[5]))
            self.app.rec_edit_notes.set(str(vals[6]))

    def rec_apply_item(self):
        """تطبيق التعديلات على الكمية المستلمة والسعر والملاحظات للصنف المحدد."""
        sel = self.app.rec_items_tree.selection()
        if not sel:
            return messagebox.showwarning("", "اختر صنفاً أولاً")
        vals = list(self.app.rec_items_tree.item(sel[0], "values"))
        try:
            new_qty = float(self.app.rec_edit_qty.get().strip())
            new_price = float(self.app.rec_edit_price.get().strip())
        except ValueError:
            return messagebox.showerror("", "أدخل أرقاماً صحيحة")
        vals[3] = new_qty
        vals[5] = new_price
        vals[6] = self.app.rec_edit_notes.get().strip()
        self.app.rec_items_tree.item(sel[0], values=tuple(vals))

    def rec_new(self):
        """فتح نافذة إنشاء طلبية استلام يدوية جديدة مع اختيار المورد وإضافة الأصناف."""
        suppliers = self.app.db.get_suppliers()
        if not suppliers:
            return messagebox.showwarning("", "لا يوجد موردين.\nأضف موردين أولاً في تبويب قاعدة البيانات.")
        sup_names = [s["name"] for s in suppliers]

        d = tk.Toplevel(self.app.root)
        d.title("استلام جديد - اختيار المورد")
        d.geometry("500x400")
        d.grab_set()

        f = ttk.Frame(d, padding=10)
        f.pack(fill="both", expand=True)

        ttk.Label(f, text="إنشاء طلبية استلام يدوية", font=("Segoe UI", 12, "bold")).pack(anchor="w")
        ttk.Label(f, text="اختر المورد:").pack(anchor="w", pady=(10, 2))
        sup_var = tk.StringVar()
        sup_combo = ttk.Combobox(f, textvariable=sup_var, values=sup_names, state="readonly", width=40)
        sup_combo.pack(fill="x")

        ttk.Label(f, text="أضف الأصناف (كود - بيان - كمية):").pack(anchor="w", pady=(8, 2))
        cols = ("code", "desc", "qty", "unit", "price")
        tree = ttk.Treeview(f, columns=cols, show="headings", height=6)
        for c, h, w in [("code", "الكود", 70), ("desc", "البيان", 150),
                         ("qty", "الكمية", 60), ("unit", "الوحدة", 50),
                         ("price", "السعر", 65)]:
            tree.heading(c, text=h)
            tree.column(c, width=w, anchor="center" if c != "desc" else "w")
        tree.pack(fill="both", expand=True, pady=5)

        add_f = ttk.Frame(f)
        add_f.pack(fill="x")
        code_v = tk.StringVar()
        desc_v = tk.StringVar()
        qty_v = tk.StringVar()
        unit_v = tk.StringVar()
        price_v = tk.StringVar()
        ttk.Entry(add_f, textvariable=code_v, width=8).pack(side="left", padx=1)
        ttk.Entry(add_f, textvariable=desc_v, width=18).pack(side="left", padx=1)
        ttk.Entry(add_f, textvariable=qty_v, width=6).pack(side="left", padx=1)
        ttk.Entry(add_f, textvariable=unit_v, width=5).pack(side="left", padx=1)
        ttk.Entry(add_f, textvariable=price_v, width=7).pack(side="left", padx=1)
        ttk.Button(add_f, text="➕", width=3,
                   command=lambda: self._rec_new_add_item(tree, code_v, desc_v, qty_v, unit_v, price_v)
                   ).pack(side="left", padx=2)

        def on_create():
            sname = sup_var.get()
            if not sname:
                return messagebox.showerror("", "اختر المورد")
            sid = None
            for s in suppliers:
                if s["name"] == sname:
                    sid = s["id"]
                    break
            items = []
            for row in tree.get_children():
                v = tree.item(row, "values")
                items.append({
                    "code": v[0], "desc": v[1], "qty": float(v[2] or 0),
                    "unit": v[3], "price": float(v[4] or 0),
                    "total": float(v[2] or 0) * float(v[4] or 0),
                })
            if not items:
                return messagebox.showerror("", "أضف صنفاً واحداً على الأقل")
            self.app.db.add_receiving_order(sid, sname, items, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
            messagebox.showinfo("تم", f"✅ تم إنشاء طلبية استلام لـ {sname}")
            d.destroy()
            self.refresh()

        bf = ttk.Frame(f)
        bf.pack(fill="x", pady=5)
        ttk.Button(bf, text="إنشاء طلبية استلام", command=on_create).pack(side="left", padx=3)
        ttk.Button(bf, text="إلغاء", command=d.destroy).pack(side="left", padx=3)

    def _rec_new_add_item(self, tree, code_v, desc_v, qty_v, unit_v, price_v):
        """إضافة صنف إلى جدول طلبية الاستلام اليدوية."""
        code = code_v.get().strip()
        desc = desc_v.get().strip()
        qty_s = qty_v.get().strip()
        price_s = price_v.get().strip()
        if not code or not qty_s:
            return messagebox.showwarning("", "أدخل الكود والكمية على الأقل")
        try:
            qty = float(qty_s)
            price = float(price_s) if price_s else 0
        except ValueError:
            return messagebox.showerror("", "الكمية والسعر أرقام")
        tree.insert("", "end", values=(code, desc, qty, unit_v.get().strip(), price))
        code_v.set(""); desc_v.set(""); qty_v.set(""); unit_v.set(""); price_v.set("")

    def rec_confirm(self):
        """تأكيد استلام الطلبية: تحديث الكميات المستلمة وإضافة الأصناف إلى المخزن."""
        rid = getattr(self.app, "rec_current_rid", None)
        if not rid:
            return messagebox.showwarning("", "اختر طلبية أولاً")
        o = self.app.db.get_receiving_order(rid)
        if not o:
            return
        item_updates = []
        for row in self.app.rec_items_tree.get_children():
            vals = self.app.rec_items_tree.item(row, "values")
            item_updates.append({
                "code": vals[0],
                "qty_received": float(vals[3]),
                "unit_price": float(vals[5]),
                "notes": vals[6],
            })
        self.app.db.update_receiving_order(rid, item_updates)
        o = self.app.db.get_receiving_order(rid)
        ref = f"PO-{rid}"
        self.app.db.receive_to_inventory(o["supplier_name"], o["items"], ref)
        messagebox.showinfo("تم", "✅ تم تأكيد الاستلام وإضافة الكميات إلى المخزن")
        self.refresh()
        self.app.tab11.refresh()

    def rec_create_invoice(self):
        """فتح نافذة إنشاء فاتورة من طلبية الاستلام المحددة."""
        rid = getattr(self.app, "rec_current_rid", None)
        if not rid:
            return messagebox.showwarning("", "اختر طلبية أولاً")
        o = self.app.db.get_receiving_order(rid)
        if not o:
            return

        d = tk.Toplevel(self.app.root)
        d.title(f"إنشاء فاتورة - {o['supplier_name']}")
        d.geometry("550x480")
        d.grab_set()

        f = ttk.Frame(d, padding=10)
        f.pack(fill="both", expand=True)

        ttk.Label(f, text=f"فاتورة من: {o['supplier_name']}",
                  font=("Segoe UI", 12, "bold")).pack(anchor="w")

        ttk.Label(f, text="رقم الفاتورة:").pack(anchor="w", pady=(8, 0))
        inv_num = tk.StringVar()
        ttk.Entry(f, textvariable=inv_num, width=25).pack(fill="x")

        df = ttk.Frame(f)
        df.pack(fill="x", pady=5)
        ttk.Label(df, text="تاريخ الفاتورة:").pack(side="left")
        inv_date = tk.StringVar(value=datetime.now().strftime("%Y-%m-%d"))
        ttk.Entry(df, textvariable=inv_date, width=12).pack(side="left", padx=3)
        ttk.Label(df, text="تاريخ الاستحقاق:").pack(side="left", padx=(10, 0))
        due_date = tk.StringVar()
        ttk.Entry(df, textvariable=due_date, width=12).pack(side="left", padx=3)

        cols = ("code", "desc", "qty", "price", "total")
        tree = ttk.Treeview(f, columns=cols, show="headings", height=6)
        for c, h, w in [("code", "الكود", 55), ("desc", "البيان", 150),
                         ("qty", "الكمية", 55), ("price", "السعر", 65),
                         ("total", "الإجمالي", 75)]:
            tree.heading(c, text=h)
            tree.column(c, width=w, anchor="center" if c != "desc" else "w")
        tree.pack(fill="both", expand=True, pady=5)

        total_amount = 0
        for it in o["items"]:
            qty = it["qty_received"] or it["qty_ordered"]
            price = it["unit_price"]
            tot = qty * price
            total_amount += tot
            tree.insert("", "end", values=(it["code"], it["desc"], qty, price, tot))

        ttk.Label(f, text=f"الإجمالي: {total_amount:.2f}",
                  font=("Segoe UI", 11, "bold")).pack(anchor="e")

        def save_invoice():
            num = inv_num.get().strip()
            inv_d = inv_date.get().strip()
            due_d = due_date.get().strip()
            if not num:
                return messagebox.showerror("", "أدخل رقم الفاتورة")
            self.app.db.add_invoice(
                o["supplier_id"], o["supplier_name"], [rid],
                num, inv_d, due_d or inv_d, total_amount)
            messagebox.showinfo("تم", "✅ تم تسجيل الفاتورة")
            d.destroy()
            self.app.tab10.refresh()
            self.refresh()

        bf = ttk.Frame(f)
        bf.pack(fill="x", pady=5)
        ttk.Button(bf, text="💾 حفظ الفاتورة", command=save_invoice).pack(side="left", padx=3)
        ttk.Button(bf, text="إلغاء", command=d.destroy).pack(side="left", padx=3)
