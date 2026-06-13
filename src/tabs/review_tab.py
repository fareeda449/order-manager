"""
تبويب مراجعة الطلبيات وإرسالها عبر واتساب أو تصدير PDF — عرض أوامر الشراء المجمعة لكل مورد.
"""
import os
import re
import threading
import time
import tkinter as tk
from tkinter import ttk, messagebox
from collections import OrderedDict
from datetime import datetime

from ..utils.widgets import add_text_context_menu
from ..whatsapp_sender import format_message, send_wa, open_whatsapp_web, send_bulk_wa_via_selenium
from ..pdf_export import export_purchase_order, export_all_purchase_orders, try_convert_to_pdf, save_backup_pdf, save_backup_pdf_all
from ..config import BACKUP_DIR


class ReviewTab:
    """تبويب المراجعة: عرض الطلبيات لكل مورد، معاينة الرسالة، إرسال واتساب أو تصدير PDF."""

    def __init__(self, app, parent):
        """تهيئة التبويب بمرجع للتطبيق الأب والإطار الأب."""
        self.app = app
        self.parent = parent

    def build(self):
        """بناء واجهة التبويب: شجرة الطلبيات (يسار)، معاينة الرسالة (يمين)، وأحداث الإرسال."""
        f = ttk.Frame(self.parent, padding=8)
        f.pack(fill="both", expand=True)

        top = ttk.Frame(f)
        top.pack(fill="x")
        ttk.Label(top, text="مراجعة الطلبيات وإرسال WhatsApp", style="Title.TLabel").pack(side="left")
        ttk.Button(top, text="🔄 تحديث", command=self.refresh).pack(side="right")

        paned = ttk.PanedWindow(f, orient="horizontal")
        paned.pack(fill="both", expand=True, pady=5)

        left = ttk.LabelFrame(paned, text="الطلبيات", padding=5)
        paned.add(left, weight=1)

        cols = ("name", "items", "cost", "phone")
        self.app.ord_tree = ttk.Treeview(left, columns=cols, show="headings", height=10)
        self.app.ord_tree.heading("name", text="المورد")
        self.app.ord_tree.heading("items", text="الأصناف")
        self.app.ord_tree.heading("cost", text="الإجمالي")
        self.app.ord_tree.heading("phone", text="الهاتف")
        self.app.ord_tree.column("name", width=150)
        self.app.ord_tree.column("items", width=55, anchor="center")
        self.app.ord_tree.column("cost", width=75, anchor="center")
        self.app.ord_tree.column("phone", width=120)
        self.app.ord_tree.pack(fill="both", expand=True)
        self.app.ord_tree.bind("<<TreeviewSelect>>", self._on_ord_sel)

        bf = ttk.Frame(left)
        bf.pack(fill="x", pady=5)

        self.app.mode_var = tk.StringVar(value="manual")
        ttk.Radiobutton(bf, text="يدوي", variable=self.app.mode_var, value="manual").pack(side="left", padx=2)
        ttk.Radiobutton(bf, text="مساعد", variable=self.app.mode_var, value="assist").pack(side="left", padx=2)

        self.app.send_btn = ttk.Button(bf, text="📤 فتح واتساب", command=self.send_one, state="disabled")
        self.app.send_btn.pack(side="left", padx=2)

        self.app.send_all_wa_btn = ttk.Button(bf, text="📤 إرسال واتساب للكل", command=self.send_all_wa, state="disabled")
        self.app.send_all_wa_btn.pack(side="left", padx=2)

        self.app.export_btn = ttk.Button(bf, text="📄 PDF", command=self.export_one_pdf, state="disabled")
        self.app.export_btn.pack(side="left", padx=2)
        self.app.export_all_btn = ttk.Button(bf, text="📄 PDF الكل", command=self.export_all_pdf, state="disabled")
        self.app.export_all_btn.pack(side="left", padx=2)
        self.app.copy_preview_btn = ttk.Button(bf, text="📋 نسخ", command=self.copy_preview_message)
        self.app.copy_preview_btn.pack(side="left", padx=2)
        self.app.send_stat = ttk.Label(bf, text="")
        self.app.send_stat.pack(side="right", padx=5)

        right = ttk.LabelFrame(paned, text="معاينة الرسالة", padding=5)
        paned.add(right, weight=1)

        self.app.preview = tk.Text(right, font=("Courier New", 10), wrap="word")
        self.app.preview.pack(fill="both", expand=True)
        self.app.preview.insert("1.0", "اختر مورداً من القائمة لمعاينة رسالته")
        add_text_context_menu(self.app.preview)

        hist = ttk.LabelFrame(f, text="آخر الإرسالات", padding=5)
        hist.pack(fill="x", pady=(5, 0))
        self.app.hist_tree = ttk.Treeview(hist, columns=("t", "s", "n", "st"), show="headings", height=2)
        for c, h, w in [("t", "الوقت", 130), ("s", "المورد", 140), ("n", "عدد", 50), ("st", "الحالة", 60)]:
            self.app.hist_tree.heading(c, text=h)
            self.app.hist_tree.column(c, width=w, anchor="center")
        self.app.hist_tree.pack(fill="x")

    def refresh(self):
        """تحديث قائمة الطلبيات وسجل الإرسال بناءً على current_items الحالي."""
        if not self.app.current_items:
            self.app.preview.delete("1.0", "end")
            self.app.preview.insert("1.0", "⚠️ لا توجد طلبية.\n\nاذهب إلى خطوة ② ومعالجة طلبية أولاً.")
            self.app.send_btn.config(state="disabled")
            self.app.send_all_wa_btn.config(state="disabled")
            self.app.export_btn.config(state="disabled")
            self.app.export_all_btn.config(state="disabled")
            return

        matched = []
        unmatched = []
        for it in self.app.current_items:
            sid = self.app.db.get_item_supplier(it["code"])
            if sid is not None:
                s = self.app.db.get_supplier(sid)
                if s:
                    matched.append({**it, "supplier": s})
                    continue
            unmatched.append(it)

        self.app.orders_map = OrderedDict()
        for it in matched:
            sid = it["supplier"]["id"]
            if sid not in self.app.orders_map:
                self.app.orders_map[sid] = {"supplier": it["supplier"], "items": []}
            self.app.orders_map[sid]["items"].append(it)

        self.app.ord_tree.delete(*self.app.ord_tree.get_children())
        for sid, g in self.app.orders_map.items():
            sup_cost = sum(
                it.get("total", 0) or (it.get("qty", 0) * it.get("price", 0))
                for it in g["items"]
            )
            self.app.ord_tree.insert("", "end", values=(
                g["supplier"]["name"], len(g["items"]), f"{sup_cost:.2f}", g["supplier"].get("phone", "")))

        self.app.send_all_wa_btn.config(state="normal" if self.app.orders_map else "disabled")
        self.app.export_all_btn.config(state="normal" if self.app.orders_map else "disabled")

        self.app.hist_tree.delete(*self.app.hist_tree.get_children())
        for h in self.app.db.get_history()[:5]:
            self.app.hist_tree.insert("", "end", values=(
                h.get("time", "")[-8:], h.get("supplier", ""),
                h.get("items_count", ""), h.get("status", "")))

    def get_sel_order(self):
        """إرجاع بيانات الطلبية المحددة في شجرة الطلبيات."""
        sel = self.app.ord_tree.selection()
        if not sel:
            return None
        idx = self.app.ord_tree.index(sel[0])
        vals = list(self.app.orders_map.values())
        if idx < len(vals):
            return vals[idx]
        return None

    def _on_ord_sel(self, e):
        """عرض معاينة رسالة الطلبية للمورد المحدد."""
        g = self.get_sel_order()
        if not g:
            self.app.send_btn.config(state="disabled")
            self.app.export_btn.config(state="disabled")
            return
        msg = format_message(g["supplier"]["name"], g["items"],
                             datetime.now().strftime("%Y/%m/%d"))
        self.app.preview.delete("1.0", "end")
        self.app.preview.insert("1.0", msg)
        self.app.send_btn.config(state="normal")
        self.app.export_btn.config(state="normal")
        self.app.send_stat.config(text="اختر المورد ثم اضغط 'فتح واتساب' للإرسال")

    def send_one(self):
        """فتح نافذة إرسال رسالة واتساب لطلب المورد المحدد يدوياً."""
        g = self.get_sel_order()
        if not g:
            return
        s = g["supplier"]
        phone = s.get("phone", "")
        if not phone:
            return messagebox.showerror("", f"{s['name']} ليس له رقم هاتف!")

        mode = self.app.mode_var.get()
        msg = format_message(s["name"], g["items"],
                             datetime.now().strftime("%Y/%m/%d"))

        d = tk.Toplevel(self.app.root)
        d.title(f"إرسال — {s['name']}")
        d.geometry("520x400")
        d.grab_set()
        d.attributes("-topmost", True)

        tk.Label(d, text=f"📤 إرسال إلى: {s['name']}",
                 font=("Segoe UI", 14, "bold"), fg="#2d5a8c").pack(pady=(12, 2))
        tk.Label(d, text=f"📞 {phone}  |  📦 {len(g['items'])} صنف",
                 font=("Segoe UI", 10)).pack()

        info = tk.Text(d, height=5, font=("Courier New", 8), wrap="word")
        info.pack(fill="both", expand=True, padx=12, pady=5)
        info.insert("1.0", msg[:500])
        info.config(state="disabled")

        stat_lbl = tk.Label(d, text="🔄 جاري فتح Chrome...", font=("Segoe UI", 10), fg="#2d5a8c")
        stat_lbl.pack(pady=2)

        def _wa_cb(txt):
            self.app.root.after(0, lambda t=txt: stat_lbl.config(text=t))

        sent_flag = [False]

        def do_send():
            ok = send_wa(phone, msg, callback=_wa_cb, parent_window=d)
            if ok:
                sent_flag[0] = True
                self.app.root.after(0, lambda: stat_lbl.config(
                    text="✅ تم الإرسال بنجاح!"))

        threading.Thread(target=do_send, daemon=True).start()

        bf = tk.Frame(d)
        bf.pack(pady=6)

        def on_done():
            sup_cost = sum(
                it.get("total", 0) or (it.get("qty", 0) * it.get("price", 0))
                for it in g["items"]
            )
            self.app.db.add_purchase_record(s["name"], g["items"], sup_cost)
            backup_path = save_backup_pdf(s, g["items"], BACKUP_DIR, logo_path=self.app.db.get_logo_path())
            self.app.db.add_history({
                "supplier": s["name"], "phone": phone,
                "items_count": len(g["items"]), "total_cost": sup_cost,
                "file": os.path.basename(self.app.current_file) if self.app.current_file else "",
                "backup_path": backup_path or "", "status": "مرسل",
            })
            self.app.db.add_receiving_order(
                s["id"], s["name"], g["items"],
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
            d.destroy()
            self.app.send_stat.config(text=f"✅ تم تسجيل {s['name']}")
            self.refresh()
            self.app.tab9.refresh()

        ttk.Button(bf, text="✅ تم الإرسال - سجل", command=on_done).pack(side="left", padx=5)
        ttk.Button(bf, text="🔙 إلغاء", command=d.destroy).pack(side="left", padx=5)

        self.app.send_stat.config(text=f"📋 جاري فتح Chrome لـ {s['name']} — امسح QR إن ظهر")

    def send_all_wa(self):
        """إرسال رسائل واتساب لجميع الموردين في الطلبية الحالية عبر الإرسال الجماعي."""
        if not self.app.orders_map:
            return messagebox.showwarning("", "لا توجد طلبات للإرسال")

        orders_list = []
        for sid, g in self.app.orders_map.items():
            s = g["supplier"]
            phone = s.get("phone", "")
            if not phone:
                continue
            msg = format_message(s["name"], g["items"], datetime.now().strftime("%Y/%m/%d"))
            orders_list.append({
                "phone": phone,
                "message": msg,
                "supplier_name": s["name"],
                "supplier": s,
                "items": g["items"]
            })

        if not orders_list:
            return messagebox.showerror("", "جميع الموردين في هذه الطلبية ليس لديهم أرقام هواتف مسجلة!")

        self.app._do_bulk_send_whatsapp("إرسال طلبيات جماعي تلقائي", orders_list)

    def copy_preview_message(self):
        """نسخ نص المعاينة إلى الحافظة."""
        msg = self.app.preview.get("1.0", "end-1c").strip()
        if not msg:
            return messagebox.showwarning("", "لا يوجد نص للنسخ")
        try:
            import pyperclip
            pyperclip.copy(msg)
        except Exception:
            self.app.root.clipboard_clear()
            self.app.root.clipboard_append(msg)
        self.app.send_stat.config(text="✅ تم نسخ المعاينة")

    def export_one_pdf(self):
        """تصدير أمر الشراء للمورد المحدد إلى PDF."""
        g = self.get_sel_order()
        if g:
            self._do_export_pdf(g)

    def export_all_pdf(self):
        """تصدير أوامر الشراء لجميع الموردين إلى PDF موحد."""
        if self.app.orders_map:
            self.app._do_export_pdf_all()

    def _do_export_pdf(self, g):
        """تنفيذ تصدير أمر شراء لمجموعة مورد واحدة إلى Excel/PDF مع الحفظ والنسخ الاحتياطي."""
        s = g["supplier"]
        items = g["items"]
        now = datetime.now()
        safe_name = re.sub(r'[\\/*?:"<>|]', "_", s["name"])
        xlsx_path = os.path.join(os.path.expanduser("~"), "Desktop",
                                 f"أمر شراء - {safe_name} - {now.strftime('%Y-%m-%d %H%M%S')}.xlsx")
        try:
            logo_path = self.app.db.get_logo_path()
            export_purchase_order(s, items, xlsx_path, now.strftime("%Y/%m/%d"), logo_path=logo_path)
            pdf_path = try_convert_to_pdf(xlsx_path)
            sup_cost = sum(
                it.get("total", 0) or (it.get("qty", 0) * it.get("price", 0))
                for it in items
            )
            self.app.db.add_purchase_record(s["name"], items, sup_cost)
            backup_path = save_backup_pdf(s, items, BACKUP_DIR, logo_path=logo_path)
            if pdf_path:
                self.app.send_stat.config(text=f"✅ PDF: {s['name']}")
                self.app.db.add_history({
                    "supplier": s["name"], "phone": s.get("phone", ""),
                    "items_count": len(items),
                    "file": os.path.basename(pdf_path),
                    "backup_path": backup_path or "",
                    "status": "PDF",
                })
            else:
                self.app.send_stat.config(text=f"✅ Excel: {s['name']}")
                self.app.db.add_history({
                    "supplier": s["name"], "phone": s.get("phone", ""),
                    "items_count": len(items),
                    "file": os.path.basename(xlsx_path),
                    "backup_path": backup_path or "",
                    "status": "Excel",
                })
        except Exception as e:
            messagebox.showerror("خطأ", f"فشل تصدير أمر الشراء لـ {s['name']}\n{e}")
            return
        self.refresh()
