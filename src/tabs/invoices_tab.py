"""
تبويب الفواتير وحسابات الموردين — عرض الفواتير، تسجيل الدفعات، كشوفات الحساب، والفواتير المستحقة.
"""
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime, date as dt_date


class InvoicesTab:
    """تبويب الفواتير: ثلاث تبويبات فرعية — الفواتير، حسابات الموردين، والفواتير المستحقة."""

    def __init__(self, app, parent):
        """تهيئة التبويب بمرجع للتطبيق الأب والإطار الأب."""
        self.app = app
        self.parent = parent

    def build(self):
        """بناء واجهة التبويب: notebook بثلاث تبويبات (الفواتير، الحسابات، المستحقات)."""
        f = ttk.Frame(self.parent, padding=8)
        f.pack(fill="both", expand=True)

        top = ttk.Frame(f)
        top.pack(fill="x")
        ttk.Label(top, text="⑤ الفواتير وحسابات الموردين", style="Title.TLabel").pack(side="left")
        ttk.Button(top, text="🔄 تحديث", command=self.refresh).pack(side="right", padx=2)

        nb = ttk.Notebook(f)
        nb.pack(fill="both", expand=True, pady=4)

        ta = ttk.Frame(nb)
        nb.add(ta, text="📄 الفواتير")

        taa = ttk.Frame(ta, padding=4)
        taa.pack(fill="x")
        ttk.Button(taa, text="➕ إضافة فاتورة", command=self.inv_add).pack(side="left", padx=2)
        self.app.inv_filter_var = tk.StringVar(value="all")
        for val, txt in [("all", "الكل"), ("unpaid", "غير مدفوعة"),
                          ("partial", "مدفوعة جزئياً"), ("paid", "مدفوعة")]:
            ttk.Radiobutton(taa, text=txt, variable=self.app.inv_filter_var,
                            value=val, command=self.refresh).pack(side="left", padx=2)

        cols = ("id", "num", "supplier", "date", "due", "amount", "paid", "balance", "status")
        self.app.inv_tree = ttk.Treeview(ta, columns=cols, show="headings", height=10)
        for c, h, w in [("id", "#", 30), ("num", "رقم الفاتورة", 100),
                         ("supplier", "المورد", 120), ("date", "التاريخ", 85),
                         ("due", "الاستحقاق", 85), ("amount", "المبلغ", 80),
                         ("paid", "المدفوع", 80), ("balance", "المتبقي", 80),
                         ("status", "الحالة", 90)]:
            self.app.inv_tree.heading(c, text=h)
            self.app.inv_tree.column(c, width=w, anchor="center" if c != "num" else "w")
        self.app.inv_tree.pack(fill="both", expand=True, pady=4)
        self.app.inv_tree.bind("<<TreeviewSelect>>", self._on_inv_sel)

        inv_pg = ttk.Frame(ta)
        inv_pg.pack(fill="x")
        self.app._inv_pg_inv_lbl = ttk.Label(inv_pg, text="الصفحة 1 من 1")
        self.app._inv_pg_inv_lbl.pack(side="left", padx=5)
        ttk.Button(inv_pg, text="▶", width=3,
                   command=lambda: self._inv_pg_inv(1)).pack(side="right")
        ttk.Button(inv_pg, text="◀", width=3,
                   command=lambda: self._inv_pg_inv(-1)).pack(side="right", padx=2)

        inv_bf = ttk.Frame(ta)
        inv_bf.pack(fill="x", pady=3)
        self.app.inv_pay_btn = ttk.Button(inv_bf, text="💰 تسجيل دفعة", command=self.inv_add_payment,
                                          state="disabled")
        self.app.inv_pay_btn.pack(side="left", padx=2)
        self.app.inv_details_btn = ttk.Button(inv_bf, text="📋 عرض التفاصيل", command=self.inv_show_details,
                                              state="disabled")
        self.app.inv_details_btn.pack(side="left", padx=2)
        self.app.inv_stat = ttk.Label(inv_bf, text="")
        self.app.inv_stat.pack(side="right", padx=5)

        tb = ttk.Frame(nb)
        nb.add(tb, text="🏢 حسابات الموردين")

        cols2 = ("supplier", "inv_count", "total_inv", "total_paid", "balance")
        self.app.acc_tree = ttk.Treeview(tb, columns=cols2, show="headings", height=12)
        for c, h, w in [("supplier", "المورد", 160), ("inv_count", "عدد الفواتير", 85),
                         ("total_inv", "إجمالي المشتريات", 100),
                         ("total_paid", "إجمالي المدفوع", 100),
                         ("balance", "الرصيد", 100)]:
            self.app.acc_tree.heading(c, text=h)
            self.app.acc_tree.column(c, width=w, anchor="center")
        self.app.acc_tree.pack(fill="both", expand=True, pady=4)
        self.app.acc_tree.bind("<<TreeviewSelect>>", self._on_acc_sel)

        acc_bf = ttk.Frame(tb)
        acc_bf.pack(fill="x", pady=3)
        self.app.acc_detail_btn = ttk.Button(acc_bf, text="📋 كشف حساب", command=self.acc_show_detail,
                                             state="disabled")
        self.app.acc_detail_btn.pack(side="left", padx=2)
        self.app.acc_stat = ttk.Label(acc_bf, text="")
        self.app.acc_stat.pack(side="right", padx=5)

        tc = ttk.Frame(nb)
        nb.add(tc, text="⏰ فواتير مستحقة")

        cols3 = ("supplier", "num", "due", "amount", "balance", "days")
        self.app.overdue_tree = ttk.Treeview(tc, columns=cols3, show="headings", height=10)
        for c, h, w in [("supplier", "المورد", 150), ("num", "الفاتورة", 110),
                         ("due", "تاريخ الاستحقاق", 100), ("amount", "المبلغ", 85),
                         ("balance", "المتبقي", 85), ("days", "تأخير (أيام)", 80)]:
            self.app.overdue_tree.heading(c, text=h)
            self.app.overdue_tree.column(c, width=w, anchor="center")
        self.app.overdue_tree.pack(fill="both", expand=True, pady=4)

    def refresh(self):
        """تحديث جميع الجداول: الفواتير (مع التصفية والترقيم)، حسابات الموردين، الفواتير المستحقة."""
        filt = self.app.inv_filter_var.get()
        invoices = self.app.db.get_invoices()
        self.app._inv_pg_inv_data = [inv for inv in invoices
                                      if filt == "all" or inv["status"] == filt]
        self.app._inv_pg_inv_page = 0
        self._render_inv_page()

        for row in self.app.acc_tree.get_children():
            self.app.acc_tree.delete(row)
        accounts = self.app.db.get_all_accounts_summary()
        for acc in accounts:
            self.app.acc_tree.insert("", "end", values=(
                acc["supplier_name"], acc["invoice_count"],
                acc["total_invoiced"], acc["total_paid"], acc["balance"]))
        self.app.acc_detail_btn.config(state="disabled")
        self.app.acc_stat.config(text="")

        for row in self.app.overdue_tree.get_children():
            self.app.overdue_tree.delete(row)
        today = dt_date.today().strftime("%Y-%m-%d")
        overdue = self.app.db.get_overdue_invoices(today)
        for inv in overdue:
            due = inv["due_date"]
            try:
                d1 = dt_date.fromisoformat(due)
                d2 = dt_date.today()
                days = (d2 - d1).days
            except:
                days = 0
            self.app.overdue_tree.insert("", "end", values=(
                inv["supplier_name"], inv["invoice_number"],
                due, inv["total_amount"], inv["balance"], days))

    def _render_inv_page(self):
        """عرض صفحة من جدول الفواتير مع الترقيم."""
        for row in self.app.inv_tree.get_children():
            self.app.inv_tree.delete(row)
        data = self.app._inv_pg_inv_data
        sz = self.app._inv_pg_inv_size
        pg = self.app._inv_pg_inv_page
        total_pages = max((len(data) + sz - 1) // sz, 1)
        pg = min(pg, total_pages - 1)
        self.app._inv_pg_inv_page = pg
        start = pg * sz
        end = start + sz
        status_map = {"unpaid": "🔴 غير مدفوعة", "partial": "🟡 مدفوعة جزئياً", "paid": "🟢 مدفوعة"}
        for inv in data[start:end]:
            self.app.inv_tree.insert("", "end", values=(
                inv["id"], inv["invoice_number"], inv["supplier_name"],
                inv["invoice_date"][:10], inv["due_date"][:10],
                inv["total_amount"], inv["paid_amount"], inv["balance"],
                status_map.get(inv["status"], inv["status"])))
        self.app._inv_pg_inv_lbl.config(text=f"الصفحة {pg+1} من {total_pages}  ({len(data)} فاتورة)")
        self.app.inv_pay_btn.config(state="disabled")
        self.app.inv_details_btn.config(state="disabled")

    def _inv_pg_inv(self, delta):
        """التنقل بين صفحات الفواتير (السابق/التالي)."""
        dp = self.app._inv_pg_inv_page + delta
        total = max((len(self.app._inv_pg_inv_data) + self.app._inv_pg_inv_size - 1) // self.app._inv_pg_inv_size, 1)
        if 0 <= dp < total:
            self.app._inv_pg_inv_page = dp
            self._render_inv_page()

    def _on_inv_sel(self, e):
        """تفعيل أزرار الدفع وعرض التفاصيل عند تحديد فاتورة."""
        sel = self.app.inv_tree.selection()
        if sel:
            self.app.inv_pay_btn.config(state="normal")
            self.app.inv_details_btn.config(state="normal")
        else:
            self.app.inv_pay_btn.config(state="disabled")
            self.app.inv_details_btn.config(state="disabled")

    def inv_add(self):
        """فتح نافذة إضافة فاتورة جديدة من طلبية استلام موجودة."""
        receivers = self.app.db.get_receiving_orders()
        pending_rec = [r for r in receivers if r["status"] in ("partial", "complete")]
        if not pending_rec:
            messagebox.showinfo("", "لا توجد طلبيات مستلمة لعمل فاتورة.\n"
                                "اذهب إلى تبويب استلام الطلبيات أولاً.")
            return

        d = tk.Toplevel(self.app.root)
        d.title("إضافة فاتورة جديدة")
        d.geometry("700x550")
        d.grab_set()

        f = ttk.Frame(d, padding=10)
        f.pack(fill="both", expand=True)

        ttk.Label(f, text="إضافة فاتورة", font=("Segoe UI", 14, "bold")).pack(anchor="w")

        ttk.Label(f, text="اختر أمر الاستلام:").pack(anchor="w", pady=(8, 2))
        sel_rec = tk.StringVar()
        rec_choices = {}
        for r in pending_rec:
            label = f"#{r['id']} - {r['supplier_name']} ({r['order_date'][:10]}) - {r['status']}"
            rec_choices[label] = r
        rec_combo = ttk.Combobox(f, textvariable=sel_rec, values=list(rec_choices.keys()),
                                 state="readonly", width=50)
        rec_combo.pack(fill="x")

        ttk.Label(f, text="رقم الفاتورة:").pack(anchor="w", pady=(5, 0))
        inv_num = tk.StringVar()
        ttk.Entry(f, textvariable=inv_num, width=25).pack(fill="x")

        df = ttk.Frame(f)
        df.pack(fill="x", pady=5)
        ttk.Label(df, text="التاريخ:").pack(side="left")
        inv_date = tk.StringVar(value=datetime.now().strftime("%Y-%m-%d"))
        ttk.Entry(df, textvariable=inv_date, width=12).pack(side="left", padx=3)
        ttk.Label(df, text="الاستحقاق:").pack(side="left", padx=(10, 0))
        due_date = tk.StringVar()
        ttk.Entry(df, textvariable=due_date, width=12).pack(side="left", padx=3)
        ttk.Label(df, text="ملاحظات:").pack(side="left", padx=(10, 0))
        inv_notes = tk.StringVar()
        ttk.Entry(df, textvariable=inv_notes, width=15).pack(side="left", padx=3)

        cols = ("code", "desc", "qty", "price", "total")
        self.app._inv_add_tree = ttk.Treeview(f, columns=cols, show="headings", height=8)
        for c, h, w in [("code", "الكود", 55), ("desc", "البيان", 180),
                         ("qty", "الكمية", 60), ("price", "السعر", 65),
                         ("total", "الإجمالي", 80)]:
            self.app._inv_add_tree.heading(c, text=h)
            self.app._inv_add_tree.column(c, width=w, anchor="center" if c != "desc" else "w")
        self.app._inv_add_tree.pack(fill="both", expand=True, pady=5)

        total_lbl = ttk.Label(f, text="الإجمالي: 0.00", font=("Segoe UI", 11, "bold"))
        total_lbl.pack(anchor="e")

        def on_rec_select(*_):
            label = sel_rec.get()
            if not label or label not in rec_choices:
                return
            r = rec_choices[label]
            self.app._inv_add_tree.delete(*self.app._inv_add_tree.get_children())
            total = 0
            for it in r["items"]:
                qty = it["qty_received"] or it["qty_ordered"]
                price = it["unit_price"]
                t = qty * price
                total += t
                self.app._inv_add_tree.insert("", "end", values=(
                    it["code"], it["desc"], qty, price, t))
            total_lbl.config(text=f"الإجمالي: {total:.2f}")

        rec_combo.bind("<<ComboboxSelected>>", on_rec_select)

        def save():
            label = sel_rec.get()
            if not label or label not in rec_choices:
                return messagebox.showerror("", "اختر أمر استلام")
            r = rec_choices[label]
            num = inv_num.get().strip()
            if not num:
                return messagebox.showerror("", "أدخل رقم الفاتورة")
            total = sum(
                (it["qty_received"] or it["qty_ordered"]) * it["unit_price"]
                for it in r["items"]
            )
            self.app.db.add_invoice(r["supplier_id"], r["supplier_name"], [r["id"]],
                                    num, inv_date.get(), due_date.get() or inv_date.get(),
                                    total, inv_notes.get())
            messagebox.showinfo("تم", "✅ تم تسجيل الفاتورة")
            d.destroy()
            self.refresh()

        bf = ttk.Frame(f)
        bf.pack(fill="x", pady=5)
        ttk.Button(bf, text="💾 حفظ", command=save).pack(side="left", padx=3)
        ttk.Button(bf, text="إلغاء", command=d.destroy).pack(side="left", padx=3)

    def inv_add_payment(self):
        """فتح نافذة تسجيل دفعة على الفاتورة المحددة."""
        sel = self.app.inv_tree.selection()
        if not sel:
            return
        vals = self.app.inv_tree.item(sel[0], "values")
        inv_id = int(vals[0])
        inv = self.app.db.get_invoice(inv_id)
        if not inv:
            return
        if inv["status"] == "paid":
            return messagebox.showinfo("", "هذه الفاتورة مدفوعة بالكامل")

        d = tk.Toplevel(self.app.root)
        d.title(f"تسجيل دفعة - {inv['invoice_number']}")
        d.geometry("400x250")
        d.grab_set()

        f = ttk.Frame(d, padding=12)
        f.pack(fill="both", expand=True)

        ttk.Label(f, text=f"الفاتورة: {inv['invoice_number']}",
                  font=("Segoe UI", 11, "bold")).pack(anchor="w")
        ttk.Label(f, text=f"المبلغ: {inv['total_amount']:.2f} | المدفوع: {inv['paid_amount']:.2f} | المتبقي: {inv['balance']:.2f}",
                  font=("Segoe UI", 10)).pack(anchor="w", pady=3)

        ttk.Label(f, text="المبلغ المدفوع:").pack(anchor="w", pady=(8, 0))
        amt_var = tk.StringVar(value=str(inv["balance"]))
        ttk.Entry(f, textvariable=amt_var, width=20).pack(fill="x")

        ttk.Label(f, text="طريقة الدفع:").pack(anchor="w", pady=(5, 0))
        method_var = tk.StringVar(value="نقداً")
        ttk.Combobox(f, textvariable=method_var, values=["نقداً", "تحويل بنكي", "شيك", "بطاقة"],
                     state="readonly", width=17).pack(anchor="w")

        ttk.Label(f, text="ملاحظات:").pack(anchor="w", pady=(5, 0))
        notes_var = tk.StringVar()
        ttk.Entry(f, textvariable=notes_var, width=25).pack(fill="x")

        def save():
            try:
                amt = float(amt_var.get().strip())
            except ValueError:
                return messagebox.showerror("", "أدخل مبلغاً صحيحاً")
            if amt <= 0:
                return messagebox.showerror("", "المبلغ يجب أن يكون أكبر من صفر")
            if amt > inv["balance"]:
                if not messagebox.askyesno("تأكيد", f"المبلغ ({amt:.2f}) أكبر من المتبقي ({inv['balance']:.2f}).\nهل تريد المتابعة؟"):
                    return
            today = datetime.now().strftime("%Y-%m-%d")
            self.app.db.add_payment(inv_id, amt, today, method_var.get(), notes_var.get())
            messagebox.showinfo("تم", "✅ تم تسجيل الدفعة")
            d.destroy()
            self.refresh()

        bf = ttk.Frame(f)
        bf.pack(fill="x", pady=8)
        ttk.Button(bf, text="💾 حفظ الدفعة", command=save).pack(side="left", padx=3)
        ttk.Button(bf, text="إلغاء", command=d.destroy).pack(side="left", padx=3)

    def inv_show_details(self):
        """عرض نافذة تفاصيل الفاتورة مع سجل الدفعات."""
        sel = self.app.inv_tree.selection()
        if not sel:
            return
        vals = self.app.inv_tree.item(sel[0], "values")
        inv_id = int(vals[0])
        inv = self.app.db.get_invoice(inv_id)
        if not inv:
            return

        d = tk.Toplevel(self.app.root)
        d.title(f"تفاصيل الفاتورة - {inv['invoice_number']}")
        d.geometry("600x450")
        d.grab_set()

        f = ttk.Frame(d, padding=10)
        f.pack(fill="both", expand=True)

        info_txt = (
            f"رقم الفاتورة: {inv['invoice_number']}\n"
            f"المورد: {inv['supplier_name']}\n"
            f"التاريخ: {inv['invoice_date']}\n"
            f"تاريخ الاستحقاق: {inv['due_date']}\n"
            f"المبلغ: {inv['total_amount']:.2f}\n"
            f"المدفوع: {inv['paid_amount']:.2f}\n"
            f"المتبقي: {inv['balance']:.2f}\n"
            f"الحالة: {inv['status']}\n"
        )
        ttk.Label(f, text=info_txt, font=("Segoe UI", 10), justify="left").pack(anchor="w")

        ttk.Label(f, text="الدفعات:", font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(10, 2))
        cols = ("date", "amount", "method", "notes")
        pay_tree = ttk.Treeview(f, columns=cols, show="headings", height=5)
        for c, h, w in [("date", "التاريخ", 100), ("amount", "المبلغ", 80),
                         ("method", "طريقة الدفع", 90), ("notes", "ملاحظات", 150)]:
            pay_tree.heading(c, text=h)
            pay_tree.column(c, width=w, anchor="center")
        pay_tree.pack(fill="both", expand=True, pady=4)

        for p in self.app.db.get_payments(inv_id):
            pay_tree.insert("", "end", values=(
                p["date"][:10], p["amount"], p["method"], p.get("notes", "")))

        ttk.Button(f, text="إغلاق", command=d.destroy).pack(pady=5)

    def _on_acc_sel(self, e):
        """تفعيل زر كشف الحساب عند تحديد مورد."""
        sel = self.app.acc_tree.selection()
        self.app.acc_detail_btn.config(state="normal" if sel else "disabled")

    def acc_show_detail(self):
        """عرض نافذة كشف حساب لمورد محدد: إجمالي الفواتير والمدفوعات والرصيد."""
        sel = self.app.acc_tree.selection()
        if not sel:
            return
        vals = self.app.acc_tree.item(sel[0], "values")
        sname = vals[0]

        invoices = self.app.db.get_invoices()
        sup_invoices = [inv for inv in invoices if inv["supplier_name"] == sname]
        if not sup_invoices:
            return messagebox.showinfo("", "لا توجد فواتير لهذا المورد")

        total_inv = sum(inv["total_amount"] for inv in sup_invoices)
        total_paid = sum(inv["paid_amount"] for inv in sup_invoices)
        balance = total_inv - total_paid

        d = tk.Toplevel(self.app.root)
        d.title(f"كشف حساب - {sname}")
        d.geometry("700x500")
        d.grab_set()

        f = ttk.Frame(d, padding=10)
        f.pack(fill="both", expand=True)

        sum_text = (f"إجمالي الفواتير: {total_inv:.2f}\n"
                    f"إجمالي المدفوع: {total_paid:.2f}\n"
                    f"الرصيد: {balance:.2f}")
        ttk.Label(f, text=sum_text, font=("Segoe UI", 11, "bold")).pack(anchor="w")

        cols = ("num", "date", "due", "amount", "paid", "balance", "status")
        tree = ttk.Treeview(f, columns=cols, show="headings", height=10)
        for c, h, w in [("num", "الفاتورة", 100), ("date", "التاريخ", 85),
                         ("due", "الاستحقاق", 85), ("amount", "المبلغ", 75),
                         ("paid", "المدفوع", 75), ("balance", "المتبقي", 75),
                         ("status", "الحالة", 80)]:
            tree.heading(c, text=h)
            tree.column(c, width=w, anchor="center")
        tree.pack(fill="both", expand=True, pady=5)

        for inv in sup_invoices:
            status_map = {"unpaid": "غير مدفوعة", "partial": "مدفوعة جزئياً", "paid": "مدفوعة"}
            tree.insert("", "end", values=(
                inv["invoice_number"], inv["invoice_date"][:10],
                inv["due_date"][:10], inv["total_amount"],
                inv["paid_amount"], inv["balance"],
                status_map.get(inv["status"], inv["status"])))

        ttk.Button(f, text="إغلاق", command=d.destroy).pack(pady=5)
