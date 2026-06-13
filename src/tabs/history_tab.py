"""
تبويب سجل الإرسال — عرض تاريخ الطلبيات المرسلة مع النسخ الاحتياطية وإمكانية فتحها.
"""
import os
import tkinter as tk
from tkinter import ttk, messagebox

from ..config import BACKUP_DIR


class HistoryTab:
    """تبويب السجل: عرض سجل الإرسالات السابقة مع إمكانية فتح النسخ الاحتياطية."""

    def __init__(self, app, parent):
        """تهيئة التبويب بمرجع للتطبيق الأب والإطار الأب."""
        self.app = app
        self.parent = parent

    def build(self):
        """بناء واجهة التبويب: جدول السجل مع أزرار التحديث وفتح المجلد وعرض PDF."""
        f = ttk.Frame(self.parent, padding=10)
        f.pack(fill="both", expand=True)
        ttk.Label(f, text="سجل الإرسال مع النسخ الاحتياطية", style="Title.TLabel").pack(anchor="w")

        bf = ttk.Frame(f)
        bf.pack(anchor="w", pady=3)
        ttk.Button(bf, text="🔄 تحديث", command=self.refresh).pack(side="left", padx=2)
        ttk.Button(bf, text="📂 فتح مجلد النسخ الاحتياطية", command=self.open_backup_folder).pack(side="left", padx=5)
        self.app.view_pdf_btn = ttk.Button(bf, text="📄 عرض النسخة المحفوظة", command=self.view_backup, state="disabled")
        self.app.view_pdf_btn.pack(side="left", padx=2)

        cols = ("time", "supplier", "phone", "items", "cost", "status")
        self.app.full_hist = ttk.Treeview(f, columns=cols, show="headings", height=20)
        for c, h, w in [("time", "التاريخ والوقت", 145), ("supplier", "المورد", 155),
                         ("phone", "رقم الهاتف", 115), ("items", "العدد", 55),
                         ("cost", "التكلفة", 80), ("status", "الحالة", 55)]:
            self.app.full_hist.heading(c, text=h)
            self.app.full_hist.column(c, width=w, anchor="center" if c in ("items", "cost", "status") else "w")
        scry = ttk.Scrollbar(f, orient="vertical", command=self.app.full_hist.yview)
        scrx = ttk.Scrollbar(f, orient="horizontal", command=self.app.full_hist.xview)
        self.app.full_hist.configure(yscrollcommand=scry.set, xscrollcommand=scrx.set)
        scry.pack(side="right", fill="y")
        scrx.pack(side="bottom", fill="x")
        self.app.full_hist.pack(fill="both", expand=True)
        self.app.full_hist.bind("<<TreeviewSelect>>", self._on_hist_sel)

    def _on_hist_sel(self, e):
        """تفعيل زر عرض PDF إذا كان للعنصر المحدد نسخة احتياطية."""
        sel = self.app.full_hist.selection()
        if sel:
            idx = self.app.full_hist.index(sel[0])
            history = self.app.db.get_history()
            if idx < len(history):
                bp = history[idx].get("backup_path", "")
                self.app.view_pdf_btn.config(state="normal" if bp and os.path.exists(bp) else "disabled")
                return
        self.app.view_pdf_btn.config(state="disabled")

    def open_backup_folder(self):
        """فتح مجلد النسخ الاحتياطية في مستكشف الملفات."""
        if os.path.exists(BACKUP_DIR):
            os.startfile(BACKUP_DIR)
        else:
            messagebox.showinfo("", "لا يوجد مجلد نسخ احتياطية بعد.\nسيتم إنشاؤه عند إرسال أول طلبية.")

    def view_backup(self):
        """فتح ملف النسخة الاحتياطية (PDF) للتأكيد المحدد في السجل."""
        sel = self.app.full_hist.selection()
        if not sel:
            return
        idx = self.app.full_hist.index(sel[0])
        history = self.app.db.get_history()
        if idx >= len(history):
            return
        bp = history[idx].get("backup_path", "")
        if bp and os.path.exists(bp):
            os.startfile(bp)
        else:
            messagebox.showwarning("", "ملف النسخة الاحتياطية غير موجود.\nربما تم نقله أو حذفه.")

    def refresh(self):
        """تحديث جدول سجل الإرسال بآخر الإدخالات من قاعدة البيانات."""
        self.app.full_hist.delete(*self.app.full_hist.get_children())
        for h in self.app.db.get_history():
            tc = h.get("total_cost", 0)
            cost_str = f"{tc:.2f}" if isinstance(tc, (int, float)) else ""
            self.app.full_hist.insert("", "end", values=(
                h.get("time", ""), h.get("supplier", ""),
                h.get("phone", ""), h.get("items_count", ""),
                cost_str, h.get("status", "")))
