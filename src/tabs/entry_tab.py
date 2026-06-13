"""
تبويب إدخال الطلبيات — استيراد من PDF، صورة (OCR)، أو إدخال يدوي مع Autocomplete.
"""
import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from ..utils.widgets import add_text_context_menu, AutocompletePopup


class EntryTab:
    """تبويب الإدخال: إضافة أصناف الطلبية يدوياً أو عبر استيراد PDF/صورة."""

    def __init__(self, app, parent):
        """تهيئة التبويب بمرجع للتطبيق الأب والإطار الأب."""
        self.app = app
        self.parent = parent

    def build(self):
        """بناء واجهة التبويب: اختيار طريقة الإدخال (PDF/صورة/يدوي)، جدول الأصناف."""
        f = ttk.Frame(self.parent, padding=6)
        f.pack(fill="both", expand=True)

        top = ttk.Frame(f)
        top.pack(fill="x")
        ttk.Label(top, text="إدخال الطلبيات (PDF - صورة - يدوي)", style="Title.TLabel").pack(side="left")
        ttk.Button(top, text="🔄 تحديث", command=self.refresh).pack(side="right")

        modes = ttk.Frame(f)
        modes.pack(fill="x", pady=4)
        self.app.inp_mode = tk.StringVar(value="manual")
        for val, txt in [("pdf", "PDF"), ("image", "صورة"), ("manual", "يدوي")]:
            ttk.Radiobutton(modes, text=txt, variable=self.app.inp_mode, value=val,
                            command=self._switch_inp_mode).pack(side="left", padx=5)

        self.app.inp_pdf_f = ttk.LabelFrame(f, text="استيراد من PDF", padding=6)
        self.app.inp_img_f = ttk.LabelFrame(f, text="استيراد من صورة", padding=6)
        self.app.inp_man_f = ttk.LabelFrame(f, text="إدخال يدوي", padding=6)

        for mf in (self.app.inp_pdf_f, self.app.inp_img_f, self.app.inp_man_f):
            mf.pack(fill="x", pady=2)

        pf = ttk.Frame(self.app.inp_pdf_f)
        pf.pack(fill="x")
        ttk.Button(pf, text="📂 اختر ملف PDF", command=self.t7_load_pdf).pack(side="left", padx=2)
        self.app.t7_pdf_lbl = ttk.Label(pf, text="", foreground="gray")
        self.app.t7_pdf_lbl.pack(side="left", padx=5)
        ttk.Button(pf, text="🔍 استخراج الأصناف", command=self.t7_parse_pdf).pack(side="left", padx=2)
        self.app.t7_pdf_stat = ttk.Label(pf, text="")
        self.app.t7_pdf_stat.pack(side="right", padx=5)

        imf = ttk.Frame(self.app.inp_img_f)
        imf.pack(fill="x")
        ttk.Button(imf, text="📂 اختر صورة", command=self.t7_load_image).pack(side="left", padx=2)
        self.app.t7_img_lbl = ttk.Label(imf, text="", foreground="gray")
        self.app.t7_img_lbl.pack(side="left", padx=5)
        ttk.Button(imf, text="🔍 تعرف على النص (OCR)", command=self.t7_ocr_image).pack(side="left", padx=2)
        self.app.t7_img_stat = ttk.Label(imf, text="")
        self.app.t7_img_stat.pack(side="right", padx=5)
        self.app.t7_img_preview = ttk.Label(self.app.inp_img_f, text="", font=("", 8))
        self.app.t7_img_preview.pack(anchor="w")

        mf2 = ttk.Frame(self.app.inp_man_f)
        mf2.pack(fill="x")
        ttk.Label(mf2, text="أضف صنف:").pack(side="left")
        ttk.Label(mf2, text="الكود").pack(side="left", padx=(5, 0))
        self.app.t7_m_code = tk.StringVar()
        self.app.t7_m_code_entry = ttk.Entry(mf2, textvariable=self.app.t7_m_code, width=12)
        self.app.t7_m_code_entry.pack(side="left", padx=1)
        self.app.t7_m_code_entry.bind("<KeyRelease>", self._t7_code_to_desc)

        ttk.Label(mf2, text="البيان").pack(side="left", padx=(5, 0))
        self.app.t7_desc_combo = AutocompletePopup(mf2, self._t7_get_all_descs,
                                                    self._t7_on_desc_sel, width=22)
        self.app.t7_desc_combo.pack(side="left", padx=1)

        ttk.Label(mf2, text="الكمية").pack(side="left", padx=(5, 0))
        self.app.t7_m_qty = tk.StringVar()
        ttk.Entry(mf2, textvariable=self.app.t7_m_qty, width=8).pack(side="left", padx=1)
        ttk.Label(mf2, text="الوحدة").pack(side="left", padx=(5, 0))
        self.app.t7_m_unit = tk.StringVar()
        ttk.Entry(mf2, textvariable=self.app.t7_m_unit, width=8).pack(side="left", padx=1)
        ttk.Label(mf2, text="السعر").pack(side="left", padx=(5, 0))
        self.app.t7_m_price = tk.StringVar()
        ttk.Entry(mf2, textvariable=self.app.t7_m_price, width=10).pack(side="left", padx=1)

        ttk.Button(mf2, text="➕ إضافة", command=self.t7_add_manual).pack(side="left", padx=5)
        ttk.Button(mf2, text="🗑️ حذف المختار", command=self.t7_del_manual).pack(side="left", padx=2)

        tbl_frame = ttk.LabelFrame(f, text="الأصناف المستخرجة", padding=5)
        tbl_frame.pack(fill="both", expand=True, pady=4)

        cols = ("code", "desc", "qty", "unit", "price", "total")
        self.app.t7_tree = ttk.Treeview(tbl_frame, columns=cols, show="headings", height=10)
        for c, h, w in [("code", "الكود", 70), ("desc", "البيان", 200), ("qty", "الكمية", 60),
                         ("unit", "الوحدة", 55), ("price", "السعر", 70), ("total", "الإجمالي", 80)]:
            self.app.t7_tree.heading(c, text=h)
            self.app.t7_tree.column(c, width=w, anchor="center" if c != "desc" else "w")
        self.app.t7_tree.pack(fill="both", expand=True)

        bf = ttk.Frame(tbl_frame)
        bf.pack(fill="x", pady=3)
        ttk.Button(bf, text="📤 إرسال إلى المراجعة", command=self.t7_send_to_tab3).pack(side="left", padx=2)
        self.app.t7_count = ttk.Label(bf, text="0 صنف")
        self.app.t7_count.pack(side="right", padx=5)
        ttk.Button(bf, text="🧹 مسح الكل", command=self.t7_clear_all).pack(side="left", padx=2)

        self._switch_inp_mode()

    def _switch_inp_mode(self):
        """إظهار/إخفاء إطارات الإدخال حسب الوضع المختار (PDF/صورة/يدوي)."""
        mode = self.app.inp_mode.get()
        self.app.inp_pdf_f.pack_forget()
        self.app.inp_img_f.pack_forget()
        self.app.inp_man_f.pack_forget()
        if mode == "pdf":
            self.app.inp_pdf_f.pack(fill="x", pady=2)
        elif mode == "image":
            self.app.inp_img_f.pack(fill="x", pady=2)
        else:
            self.app.inp_man_f.pack(fill="x", pady=2)

    def t7_load_pdf(self):
        """اختيار ملف PDF لاستيراد الأصناف منه."""
        fp = filedialog.askopenfilename(title="اختر ملف PDF", filetypes=[("PDF", "*.pdf")])
        if fp:
            self.app.t7_pdf_lbl.config(text=os.path.basename(fp))
            self.app.t7_pdf_path = fp

    def t7_parse_pdf(self):
        """استخراج الأصناف من ملف PDF (قيد التطوير)."""
        path = getattr(self.app, "t7_pdf_path", "")
        if not path:
            return messagebox.showwarning("", "اختر ملف PDF أولاً")
        messagebox.showinfo("", "ميزة استخراج PDF قيد التطوير")

    def t7_load_image(self):
        """اختيار صورة لاستخراج النص منها عبر OCR."""
        fp = filedialog.askopenfilename(title="اختر صورة", filetypes=[("Images", "*.png *.jpg *.bmp")])
        if fp:
            self.app.t7_img_lbl.config(text=os.path.basename(fp))
            self.app.t7_img_path = fp

    def t7_ocr_image(self):
        """التعرف على النص من الصورة (OCR) — قيد التطوير."""
        path = getattr(self.app, "t7_img_path", "")
        if not path:
            return messagebox.showwarning("", "اختر صورة أولاً")
        messagebox.showinfo("", "ميزة OCR قيد التطوير")

    def _t7_get_all_descs(self):
        """إرجاع قائمة بجميع توصيفات الأصناف من الكتالوج والمخزون وسجل المشتريات."""
        seen = set()
        choices = []

        def add_desc(code, desc):
            d = (desc or "").strip()
            if d and d not in seen:
                seen.add(d)
                choices.append(d)

        catalog = self.app.db.data.get("catalog", {}).get("items", {})
        for code, info in catalog.items():
            add_desc(code, info.get("desc", ""))

        inv = self.app.db.data.get("inventory", {})
        for code, info in inv.items():
            add_desc(code, info.get("desc", ""))

        for rec in self.app.db.data.get("purchase_records", []):
            for it in rec.get("items", []):
                add_desc(it.get("code", ""), it.get("desc", ""))

        choices.sort()
        return choices

    def _t7_find_item(self, code=None, desc=None):
        """البحث عن صنف بالكود أو التوصيف في الكتالوج والمخزون وسجل المشتريات."""
        if code:
            catalog = self.app.db.data.get("catalog", {}).get("items", {})
            if code in catalog:
                return catalog[code]
            inv = self.app.db.data.get("inventory", {})
            if code in inv:
                return inv[code]
            for rec in self.app.db.data.get("purchase_records", []):
                for it in rec.get("items", []):
                    if it.get("code") == code:
                        return it
            return None
        if desc:
            catalog = self.app.db.data.get("catalog", {}).get("items", {})
            for c, info in catalog.items():
                if info.get("desc") == desc:
                    return info
            inv = self.app.db.data.get("inventory", {})
            for c, info in inv.items():
                if info.get("desc") == desc:
                    return info
            for rec in self.app.db.data.get("purchase_records", []):
                for it in rec.get("items", []):
                    if it.get("desc") == desc:
                        return it
        return None

    def _t7_code_to_desc(self, event=None):
        """تعبئة التوصيف والوحدة تلقائياً عند إدخال الكود."""
        code = self.app.t7_m_code.get().strip()
        if not code:
            return
        info = self._t7_find_item(code=code)
        if info:
            desc = info.get("desc", "")
            if desc:
                self.app.t7_desc_combo.set(desc)
            unit = info.get("unit", "")
            if unit:
                self.app.t7_m_unit.set(unit)

    def _t7_on_desc_sel(self, desc):
        """تعبئة الكود والوحدة تلقائياً عند اختيار التوصيف من القائمة."""
        desc = desc.strip()
        if not desc:
            return
        info = self._t7_find_item(desc=desc)
        if info:
            for code, inf in self.app.db.data.get("catalog", {}).get("items", {}).items():
                if inf.get("desc") == desc:
                    self.app.t7_m_code.set(code)
                    break
            else:
                for code, inf in self.app.db.data.get("inventory", {}).items():
                    if inf.get("desc") == desc:
                        self.app.t7_m_code.set(code)
                        break
                else:
                    for rec in self.app.db.data.get("purchase_records", []):
                        for it in rec.get("items", []):
                            if it.get("desc") == desc:
                                self.app.t7_m_code.set(it.get("code", ""))
                                break
            unit = info.get("unit", "")
            if unit:
                self.app.t7_m_unit.set(unit)
            last = self.app.db.get_last_price(self.app.t7_m_code.get().strip())
            if last is not None and last > 0:
                self.app.t7_m_price.set(str(last))

    def refresh(self):
        """مسح قائمة الأصناف المدخلة يدوياً."""
        self.app.t7_tree.delete(*self.app.t7_tree.get_children())
        self.app.t7_count.config(text="0 صنف")

    def t7_add_manual(self):
        """إضافة صنف إلى الجدول عبر الإدخال اليدوي مع التحقق من صحة البيانات."""
        code = self.app.t7_m_code.get().strip()
        desc = self.app.t7_desc_combo.get().strip()
        qty_s = self.app.t7_m_qty.get().strip()
        unit = self.app.t7_m_unit.get().strip()
        price_s = self.app.t7_m_price.get().strip()
        if not code or not qty_s:
            return messagebox.showwarning("", "أدخل الكود والكمية على الأقل")
        try:
            qty = float(qty_s)
            price = float(price_s) if price_s else 0
        except ValueError:
            return messagebox.showerror("", "الكمية والسعر يجب أن يكونا أرقاماً")
        tot = qty * price
        self.app.t7_tree.insert("", "end", values=(code, desc, qty, unit, price, tot))
        self.app.t7_count.config(text=f"{len(self.app.t7_tree.get_children())} صنف")
        self.app.t7_m_code.set("")
        self.app.t7_desc_combo.set("")
        self.app.t7_m_qty.set("")
        self.app.t7_m_unit.set("")
        self.app.t7_m_price.set("")
        self.app.t7_m_qty.set("1")
        self.app.t7_m_code_entry.focus_set()

    def t7_del_manual(self):
        """حذف الأصناف المحددة من الجدول."""
        sel = self.app.t7_tree.selection()
        if not sel:
            return
        for item in sel:
            self.app.t7_tree.delete(item)
        self.app.t7_count.config(text=f"{len(self.app.t7_tree.get_children())} صنف")

    def t7_send_to_tab3(self):
        """إرسال الأصناف المدخلة إلى تبويب المراجعة (دمج أو استبدال)."""
        rows = self.app.t7_tree.get_children()
        if not rows:
            return messagebox.showwarning("", "لا توجد أصناف للإرسال")
        items = []
        for item in rows:
            v = self.app.t7_tree.item(item, "values")
            items.append({"code": str(v[0]), "desc": str(v[1]), "qty": float(v[2] or 0),
                          "unit": str(v[3]), "price": float(v[4] or 0),
                          "total": float(v[5] or 0)})
        if self.app.current_items:
            if messagebox.askyesno("دمج", "توجد أصناف حالية. هل تريد دمجها مع الجديدة؟"):
                existing_codes = {it["code"] for it in self.app.current_items}
                for it in items:
                    if it["code"] not in existing_codes:
                        self.app.current_items.append(it)
                        existing_codes.add(it["code"])
            else:
                self.app.current_items = items
        else:
            self.app.current_items = items
        self.app.msg(f"✅ تم إرسال {len(self.app.current_items)} صنف إلى المراجعة")
        self.app.nb.select(self.app.t3)
        self.app.tab3.refresh()

    def t7_clear_all(self):
        """مسح جميع الأصناف من الجدول."""
        self.app.t7_tree.delete(*self.app.t7_tree.get_children())
        self.app.t7_count.config(text="0 صنف")
