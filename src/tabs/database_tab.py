"""
تبويب إدارة قاعدة بيانات الموردين والأصناف — إضافة/تعديل/حذف الموردين وعرض أصنافهم.
"""
import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from ..utils.widgets import add_text_context_menu


class DatabaseTab:
    """تبويب قاعدة البيانات: عرض وإدارة الموردين والأصناف المرتبطة بهم."""

    def __init__(self, app, parent):
        """تهيئة التبويب بمرجع للتطبيق الأب والإطار الأب."""
        self.app = app
        self.parent = parent

    def build(self):
        """بناء واجهة التبويب: شجرة الموردين (يمين) وشجرة أصناف المورد المحدد (يسار)."""
        f = ttk.Frame(self.parent, padding=8)
        f.pack(fill="both", expand=True)

        top = ttk.Frame(f)
        top.pack(fill="x")
        ttk.Label(top, text="قاعدة بيانات الموردين والأصناف", style="Title.TLabel").pack(side="left")
        self.app.logo_btn = ttk.Button(top, text="اختيار اللوجو", command=self.app.choose_logo)
        self.app.logo_btn.pack(side="right", padx=2)
        self.app.logo_lbl = ttk.Label(top, text="", foreground="green", font=("", 8))
        self.app.logo_lbl.pack(side="right", padx=2)
        ttk.Button(top, text="استيراد كتالوج المنتجات (مخزن.xls)",
                   command=self.app.import_catalog).pack(side="right", padx=5)

        paned = ttk.PanedWindow(f, orient="horizontal")
        paned.pack(fill="both", expand=True, pady=5)

        left = ttk.LabelFrame(paned, text="الموردين", padding=5)
        paned.add(left, weight=1)

        bf = ttk.Frame(left)
        bf.pack(fill="x")
        ttk.Button(bf, text="➕ إضافة", command=self.add_sup).pack(side="left", padx=1)
        ttk.Button(bf, text="✏️ تعديل", command=self.edit_sup).pack(side="left", padx=1)
        ttk.Button(bf, text="🗑️ حذف", command=self.del_sup).pack(side="left", padx=1)

        cols = ("id", "name", "phone", "items")
        self.app.sup_tree = ttk.Treeview(left, columns=cols, show="headings", height=10)
        self.app.sup_tree.heading("id", text="#")
        self.app.sup_tree.heading("name", text="المورد")
        self.app.sup_tree.heading("phone", text="الهاتف")
        self.app.sup_tree.heading("items", text="عدد الأصناف")
        self.app.sup_tree.column("id", width=35, anchor="center")
        self.app.sup_tree.column("name", width=130)
        self.app.sup_tree.column("phone", width=120)
        self.app.sup_tree.column("items", width=70, anchor="center")
        self.app.sup_tree.pack(fill="both", expand=True)
        self.app.sup_tree.bind("<<TreeviewSelect>>", self._on_sup_sel)

        right = ttk.LabelFrame(paned, text="أصناف هذا المورد", padding=5)
        paned.add(right, weight=1)

        self.app.sup_label = ttk.Label(right, text="اختر مورداً من اليسار")
        self.app.sup_label.pack(anchor="w")
        self.app.sup_items_text = tk.Text(right, font=("Courier New", 9), wrap="none", state="disabled")
        self.app.sup_items_text.pack(fill="both", expand=True)
        add_text_context_menu(self.app.sup_items_text)

    def refresh(self):
        """تحديث قائمة الموردين وعرض اللوجو الحالي."""
        logo_path = self.app.db.get_logo_path()
        if logo_path and os.path.exists(logo_path):
            self.app.logo_lbl.config(text=f"✅ {os.path.basename(logo_path)}")
        else:
            self.app.logo_lbl.config(text="")
        for row in self.app.sup_tree.get_children():
            self.app.sup_tree.delete(row)
        for s in self.app.db.get_suppliers():
            cnt = len(self.app.db.get_supplier_items(s["id"]))
            self.app.sup_tree.insert("", "end", values=(s["id"], s["name"], s.get("phone", ""), cnt))

    def _on_sup_sel(self, e):
        """عرض أصناف المورد المحدد في شجرة الأصناف."""
        sel = self.app.sup_tree.selection()
        if not sel:
            return
        vals = self.app.sup_tree.item(sel[0], "values")
        sid = int(vals[0])
        s = self.app.db.get_supplier(sid)
        codes = self.app.db.get_supplier_items(sid)
        catalog = self.app.db.data.get("catalog", {}).get("items", {})
        lines = [f"المورد: {s['name']}", f"الهاتف: {s.get('phone', '')}",
                 f"عدد الأصناف: {len(codes)}", "─" * 40]
        for c in codes[:100]:
            info = catalog.get(c, {})
            desc = info.get("desc", "") if info else ""
            cat = info.get("category", "") if info else ""
            lines.append(f"{c:>8}  {desc:<30}  {cat}")
        if len(codes) > 100:
            lines.append(f"... و {len(codes) - 100} أخرى")
        self.app.sup_items_text.config(state="normal")
        self.app.sup_items_text.delete("1.0", "end")
        self.app.sup_items_text.insert("1.0", "\n".join(lines))
        self.app.sup_items_text.config(state="disabled")

    def add_sup(self):
        """فتح نافذة إضافة مورد جديد."""
        self.app._sup_dialog()

    def edit_sup(self):
        """فتح نافذة تعديل بيانات المورد المحدد."""
        sel = self.app.sup_tree.selection()
        if not sel:
            return messagebox.showwarning("", "اختر مورداً أولاً")
        vals = self.app.sup_tree.item(sel[0], "values")
        s = self.app.db.get_supplier(int(vals[0]))
        if s:
            self.app._sup_dialog(s)

    def del_sup(self):
        """حذف المورد المحدد بعد التأكيد."""
        sel = self.app.sup_tree.selection()
        if not sel:
            return messagebox.showwarning("", "اختر مورداً أولاً")
        vals = self.app.sup_tree.item(sel[0], "values")
        s = self.app.db.get_supplier(int(vals[0]))
        if messagebox.askyesno("تأكيد", f"حذف {s['name']}؟"):
            self.app.db.delete_supplier(s["id"])
            self.refresh()
