"""
تبويب واتساب الموردين — إرسال رسائل واتساب للموردين بشكل فردي أو جماعي مع حفظ رقم المستخدم.
"""
import os
import re
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime

from ..utils.widgets import add_text_context_menu
from ..whatsapp_sender import format_message, open_whatsapp_web


class SupplierWATab:
    """تبويب واتساب الموردين: عرض الموردين، كتابة رسالة، وإرسال واتساب مع حفظ الرقم الشخصي."""

    def __init__(self, app, parent):
        """تهيئة التبويب بمرجع للتطبيق الأب والإطار الأب."""
        self.app = app
        self.parent = parent

    def build(self):
        """بناء واجهة التبويب: إعدادات رقم واتساب (أعلى)، قائمة الموردين (يسار)، محرر الرسالة (يمين)."""
        f = ttk.Frame(self.parent, padding=8)
        f.pack(fill="both", expand=True)

        top = ttk.Frame(f)
        top.pack(fill="x")
        ttk.Label(top, text="📱 إرسال رسائل واتساب للموردين", style="Title.TLabel").pack(side="left")
        ttk.Button(top, text="🔄", width=3, command=self.refresh).pack(side="right", padx=2)

        sett = ttk.LabelFrame(f, text="رقمي على واتساب", padding=6)
        sett.pack(fill="x", pady=(0, 4))
        ttk.Label(sett, text="رقم الواتساب الخاص بي:", font=("Segoe UI", 10, "bold")).pack(side="left", padx=(0, 5))
        self.app.t8_my_wa_var = tk.StringVar(value="201063536903")
        self.app.t8_my_wa_entry = ttk.Entry(sett, textvariable=self.app.t8_my_wa_var, width=22, font=("Segoe UI", 10))
        self.app.t8_my_wa_entry.pack(side="left", padx=(0, 5))
        ttk.Button(sett, text="💾 حفظ", command=self.save_my_wa).pack(side="left", padx=2)
        self.app.t8_my_wa_lbl = ttk.Label(sett, text="✅ 201063536903", font=("", 9), foreground="green")
        self.app.t8_my_wa_lbl.pack(side="left", padx=5)

        paned = ttk.PanedWindow(f, orient="horizontal")
        paned.pack(fill="both", expand=True, pady=4)

        left = ttk.LabelFrame(paned, text="الموردين", padding=5)
        paned.add(left, weight=1)

        sf = ttk.Frame(left)
        sf.pack(fill="x", pady=(0, 3))
        ttk.Label(sf, text="🔍", font=("", 12)).pack(side="left")
        self.app.t8_search = tk.StringVar()
        self.app.t8_search.trace_add("write", lambda *_: self._t8_filter())
        ttk.Entry(sf, textvariable=self.app.t8_search).pack(side="left", fill="x", expand=True, padx=(3, 0))

        cols = ("name", "phone", "items")
        self.app.t8_tree = ttk.Treeview(left, columns=cols, show="headings", height=14, selectmode="extended")
        self.app.t8_tree.heading("name", text="المورد"); self.app.t8_tree.column("name", width=130)
        self.app.t8_tree.heading("phone", text="رقم الهاتف"); self.app.t8_tree.column("phone", width=120)
        self.app.t8_tree.heading("items", text="الأصناف"); self.app.t8_tree.column("items", width=55, anchor="center")
        self.app.t8_tree.pack(fill="both", expand=True)
        self.app.t8_tree.bind("<<TreeviewSelect>>", self._t8_on_sel)

        bf = ttk.Frame(left)
        bf.pack(fill="x", pady=4)
        ttk.Button(bf, text="☑️ الكل", width=8, command=self._t8_select_all).pack(side="left", padx=1)
        ttk.Button(bf, text="🔲 إلغاء", width=8, command=self._t8_deselect_all).pack(side="left", padx=1)
        self.app.t8_count = ttk.Label(bf, text="0")
        self.app.t8_count.pack(side="right", padx=3)

        right = ttk.LabelFrame(paned, text="الرسالة", padding=8)
        paned.add(right, weight=1)

        ttk.Label(right, text="اكتب رسالتك هنا:").pack(anchor="w")
        self.app.t8_msg = tk.Text(right, font=("Segoe UI", 11), wrap="word", height=12)
        self.app.t8_msg.pack(fill="both", expand=True, pady=(2, 5))
        self.app.t8_msg.insert("1.0", "السلام عليكم ورحمة الله وبركاته\n\n")
        add_text_context_menu(self.app.t8_msg)

        qf = ttk.Frame(right)
        qf.pack(fill="x")
        ttk.Button(qf, text="📋 أمر شراء", command=self._t8_insert_order).pack(side="left", padx=1)
        ttk.Button(qf, text="🕐 تذكير", command=lambda: self.app.t8_msg.insert("end", "نذكركم بتوريد الطلبية في أقرب وقت\n")).pack(side="left", padx=1)
        ttk.Button(qf, text="✅ متابعة", command=lambda: self.app.t8_msg.insert("end", "متابعة الطلبية - يرجى تأكيد موعد التوريد\n")).pack(side="left", padx=1)
        ttk.Button(qf, text="🧹 مسح", command=lambda: self.app.t8_msg.delete("1.0", "end")).pack(side="left", padx=1)
        ttk.Separator(right, orient="horizontal").pack(fill="x", pady=4)

        inf = ttk.Frame(right)
        inf.pack(fill="x")
        self.app.t8_phone_lbl = ttk.Label(inf, text="رقم المستخدم: —", font=("Segoe UI", 9, "bold"), foreground="#2d5a8c")
        self.app.t8_phone_lbl.pack(side="left")

        sf2 = ttk.Frame(right)
        sf2.pack(fill="x", pady=5)
        self.app.t8_send_btn = ttk.Button(sf2, text="📤 أرسل للمختارين", command=self._t8_send, state="disabled")
        self.app.t8_send_btn.pack(side="left", padx=2)
        self.app.t8_send_all_btn = ttk.Button(sf2, text="📤 أرسل للكل", command=self._t8_send_all, state="disabled")
        self.app.t8_send_all_btn.pack(side="left", padx=2)
        self.app.t8_copy_btn = ttk.Button(sf2, text="📋 نسخ", command=self._t8_copy_msg)
        self.app.t8_copy_btn.pack(side="left", padx=2)
        self.app.t8_status = ttk.Label(sf2, text="✔️ جاهز")
        self.app.t8_status.pack(side="right", padx=5)

    def save_my_wa(self):
        """حفظ رقم الواتساب الخاص بالمستخدم بعد التحقق من صيغته."""
        phone = self.app.t8_my_wa_var.get().strip()
        phone = re.sub(r"\D", "", phone)
        if not phone.startswith("20"):
            messagebox.showerror("خطأ", "رقم الواتساب يجب أن يبدأ بـ 20")
            return
        self.app.db.save_user_whatsapp(phone)
        self.app.t8_my_wa_lbl.config(text=f"✅ {phone}", foreground="green")
        self.refresh()

    def refresh(self):
        """تحديث قائمة الموردين وعرض رقم الواتساب الحالي للمستخدم."""
        my_wa = self.app.db.get_user_whatsapp()
        if my_wa:
            self.app.t8_phone_lbl.config(text=f"رقم المستخدم: {my_wa}")
            self.app.t8_my_wa_var.set(my_wa)
            self.app.t8_my_wa_lbl.config(text=f"✅ {my_wa}", foreground="green")
        else:
            self.app.t8_phone_lbl.config(text="رقم المستخدم: —")
            self.app.t8_my_wa_lbl.config(text="⚠️ لم يُسجل بعد", foreground="orange")
        for row in self.app.t8_tree.get_children():
            self.app.t8_tree.delete(row)
        for s in self.app.db.get_suppliers():
            cnt = len(self.app.db.get_supplier_items(s["id"]))
            phone = s.get("phone", "")
            self.app.t8_tree.insert("", "end", values=(s["name"], phone, cnt))
        has = len(self.app.t8_tree.get_children()) > 0
        self.app.t8_send_all_btn.config(state="normal" if has else "disabled")
        self._t8_update_count()

    def _t8_filter(self):
        """تصفية الموردين في الشجرة حسب النص المدخل (اسم أو رقم)."""
        txt = self.app.t8_search.get().strip().lower()
        for row in self.app.t8_tree.get_children():
            vals = self.app.t8_tree.item(row, "values")
            if not txt or txt in vals[0].lower() or txt in vals[1]:
                self.app.t8_tree.move(row, "", "end")
            else:
                self.app.t8_tree.detach(row)

    def _t8_on_sel(self, e):
        """تحديث عداد المختارين عند تغيير التحديد."""
        self._t8_update_count()

    def _t8_update_count(self):
        """تحديث عرض عدد الموردين المختارين وحالة زر الإرسال."""
        n = len(self.app.t8_tree.selection())
        self.app.t8_count.config(text=str(n))
        self.app.t8_send_btn.config(state="normal" if n > 0 else "disabled")

    def _t8_select_all(self):
        """تحديد جميع الموردين في الشجرة."""
        for child in self.app.t8_tree.get_children():
            self.app.t8_tree.selection_add(child)
        self._t8_update_count()

    def _t8_deselect_all(self):
        """إلغاء تحديد جميع الموردين."""
        self.app.t8_tree.selection_remove(*self.app.t8_tree.selection())
        self._t8_update_count()

    def _t8_insert_order(self):
        """إدراج نص أمر الشراء للمورد المحدد في محرر الرسالة."""
        sel = self.app.t8_tree.selection()
        if len(sel) != 1:
            return messagebox.showinfo("", "اختر مورداً واحداً فقط")
        vals = self.app.t8_tree.item(sel[0], "values")
        sname = vals[0]
        sid = None
        for s in self.app.db.get_suppliers():
            if s["name"] == sname:
                sid = s["id"]; break
        if sid is None: return
        items = []
        if self.app.current_items:
            items = [it for it in self.app.current_items
                     if self.app.db.get_item_supplier(it["code"]) == sid]
        if not items:
            self.app.t8_msg.insert("end", f"أمر شراء - {sname}\n(لا توجد أصناف)\n")
            return
        msg = format_message(sname, items, datetime.now().strftime("%Y/%m/%d"))
        self.app.t8_msg.delete("1.0", "end")
        self.app.t8_msg.insert("1.0", msg)
        self.app.t8_status.config(text=f"✅ أمر شراء {sname}")

    def _t8_send(self):
        """فتح واتساب ويب للرسالة الحالية لكل الموردين المختارين."""
        sel = self.app.t8_tree.selection()
        if not sel:
            return messagebox.showwarning("", "اختر مورداً على الأقل")
        message = self.app.t8_msg.get("1.0", "end-1c").strip()
        if not message:
            return messagebox.showerror("", "اكتب رسالة أولاً")
        opened = 0
        for item in sel:
            vals = self.app.t8_tree.item(item, "values")
            phone = vals[1]
            if phone:
                open_whatsapp_web(phone, message)
                opened += 1
        if opened == 0:
            return messagebox.showerror("", "لا توجد أرقام هواتف!")
        self.app.t8_status.config(text=f"✅ تم فتح {opened} محادثة")

    def _t8_send_all(self):
        """فتح واتساب ويب للرسالة الحالية لجميع الموردين."""
        children = list(self.app.t8_tree.get_children())
        if not children:
            return messagebox.showwarning("", "لا يوجد موردين")
        message = self.app.t8_msg.get("1.0", "end-1c").strip()
        if not message:
            return messagebox.showerror("", "اكتب رسالة أولاً")
        opened = 0
        for item in children:
            vals = self.app.t8_tree.item(item, "values")
            phone = vals[1]
            if phone:
                open_whatsapp_web(phone, message)
                opened += 1
        if opened == 0:
            return messagebox.showerror("", "لا توجد أرقام هواتف!")
        self.app.t8_status.config(text=f"✅ تم فتح {opened} محادثة")

    def _t8_copy_msg(self):
        """نسخ نص الرسالة إلى الحافظة."""
        msg = self.app.t8_msg.get("1.0", "end-1c").strip()
        if not msg:
            return messagebox.showwarning("", "لا يوجد نص للنسخ")
        try:
            import pyperclip
            pyperclip.copy(msg)
        except Exception:
            self.app.root.clipboard_clear()
            self.app.root.clipboard_append(msg)
        self.app.t8_status.config(text="✅ تم النسخ")
