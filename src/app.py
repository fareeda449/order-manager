"""
التطبيق الرئيسي — نافذة منظم الطلبيات متعددة التبويبات.
يدير الحالة المشتركة (current_items, orders_map) ويربط التبويبات بقاعدة البيانات والوظائف المساعدة.
"""
import os
import re
import threading
import time
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from collections import OrderedDict
from datetime import datetime

import sv_ttk

from src.database import Database
from src.excel_parser import import_catalog_file
from src.whatsapp_sender import send_bulk_wa_via_selenium, open_whatsapp_web
from src.pdf_export import export_all_purchase_orders, try_convert_to_pdf, save_backup_pdf, save_backup_pdf_all
from src.config import APP_DIR, DB_PATH, BACKUP_DIR


class WizardApp:
    """التطبيق الرئيسي: يحتوي على شريط التبويبات، قاعدة البيانات، والحالة المشتركة بين التبويبات."""

    def __init__(self, root):
        """تهيئة النافذة الرئيسية، قاعدة البيانات، شريط التبويبات، واستيراد وبناء جميع التبويبات."""
        self.root = root
        self.db = Database(DB_PATH)
        self.current_items = []
        self.current_file = ""
        self.unmatched = []
        self.orders_map = {}

        root.title("منظم الطلبيات")
        root.geometry("1100x680")
        root.minsize(850, 520)

        sv_ttk.set_theme("light")

        style = ttk.Style()
        style.configure("TNotebook.Tab", font=("Segoe UI", 10, "bold"), padding=[12, 6])
        style.configure("TButton", font=("Segoe UI", 10))
        style.configure("Title.TLabel", font=("Segoe UI", 18, "bold"))
        style.configure("Section.TLabel", font=("Segoe UI", 12, "bold"))
        style.configure("Success.TLabel", foreground="green", font=("Segoe UI", 9))

        title_bar = tk.Frame(root, bg="#2d5a8c", height=48)
        title_bar.pack(fill="x")
        tk.Label(title_bar, text="منظم الطلبيات v3.0", fg="white", bg="#2d5a8c",
                 font=("Segoe UI", 14, "bold")).place(x=16, y=10)
        tk.Label(title_bar, text="نظام ذكي لتقسيم طلبيات المطاعم والكافيهات على الموردين",
                 fg="#c0d4e8", bg="#2d5a8c",
                 font=("Segoe UI", 8)).place(x=16, y=30)

        self.status = tk.Label(root, text="✓ جاهز", anchor="w", font=("Segoe UI", 9))
        self.status.pack(fill="x")

        self.nb = ttk.Notebook(root)
        self.nb.pack(fill="both", expand=True, padx=8, pady=4)

        self.t1 = ttk.Frame(self.nb)
        self.nb.add(self.t1, text="① قاعدة البيانات")
        self.t2 = ttk.Frame(self.nb)
        self.nb.add(self.t2, text="② معالجة طلبية")
        self.t3 = ttk.Frame(self.nb)
        self.nb.add(self.t3, text="③ مراجعة وإرسال")
        self.t4 = ttk.Frame(self.nb)
        self.nb.add(self.t4, text="السجل")
        self.t5 = ttk.Frame(self.nb)
        self.nb.add(self.t5, text="التحليلات")
        self.t7 = ttk.Frame(self.nb)
        self.nb.add(self.t7, text="إدخال طلبيات")
        self.t8 = ttk.Frame(self.nb)
        self.nb.add(self.t8, text="📱 واتساب الموردين")
        self.t9 = ttk.Frame(self.nb)
        self.nb.add(self.t9, text="④ استلام الطلبيات")
        self.t10 = ttk.Frame(self.nb)
        self.nb.add(self.t10, text="⑤ الفواتير والموردين")
        self.t11 = ttk.Frame(self.nb)
        self.nb.add(self.t11, text="⑥ المخزن")

        # Pagination state for inventory (tab11)
        self._inv_pg_size = 50
        self._inv_pg_page = 0
        self._inv_pg_data = []
        # Pagination state for invoices (tab10)
        self._inv_pg_inv_size = 25
        self._inv_pg_inv_page = 0
        self._inv_pg_inv_data = []

        # Import and build tabs
        from src.tabs.database_tab import DatabaseTab
        from src.tabs.order_processing_tab import OrderProcessingTab
        from src.tabs.review_tab import ReviewTab
        from src.tabs.history_tab import HistoryTab
        from src.tabs.analytics_tab import AnalyticsTab
        from src.tabs.entry_tab import EntryTab
        from src.tabs.supplier_wa_tab import SupplierWATab
        from src.tabs.receiving_tab import ReceivingTab
        from src.tabs.invoices_tab import InvoicesTab
        from src.tabs.inventory_tab import InventoryTab

        self.tab1 = DatabaseTab(self, self.t1)
        self.tab2 = OrderProcessingTab(self, self.t2)
        self.tab3 = ReviewTab(self, self.t3)
        self.tab4 = HistoryTab(self, self.t4)
        self.tab5 = AnalyticsTab(self, self.t5)
        self.tab7 = EntryTab(self, self.t7)
        self.tab8 = SupplierWATab(self, self.t8)
        self.tab9 = ReceivingTab(self, self.t9)
        self.tab10 = InvoicesTab(self, self.t10)
        self.tab11 = InventoryTab(self, self.t11)

        self.tab1.build()
        self.tab2.build()
        self.tab3.build()
        self.tab4.build()
        self.tab5.build()
        self.tab7.build()
        self.tab8.build()
        self.tab9.build()
        self.tab10.build()
        self.tab11.build()

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.refresh_all()
        self.tab9.refresh()
        self.tab10.refresh()
        self.tab11.refresh()

    def _on_close(self):
        """حفظ قاعدة البيانات (flush) وإغلاق النافذة الرئيسية."""
        self.db.flush()
        self.root.destroy()

    def msg(self, txt):
        """تحديث شريط الحالة السفلي بنص معين."""
        self.status.config(text=txt)
        self.root.update()

    # ─── دوال مشتركة تستخدمها التبويبات ───

    def _sup_dialog(self, s=None):
        """فتح نافذة إضافة/تعديل مورد (الاسم، الهاتف، الملاحظات)."""
        d = tk.Toplevel(self.root)
        d.title("مورد" if s else "إضافة مورد")
        d.geometry("380x200")
        d.resizable(False, False)
        d.grab_set()
        f = ttk.Frame(d, padding=12)
        f.pack(fill="both", expand=True)

        ttk.Label(f, text="الاسم:").grid(row=0, column=0, sticky="w", pady=3)
        nv = tk.StringVar(value=s["name"] if s else "")
        ttk.Entry(f, textvariable=nv, width=30).grid(row=0, column=1, pady=3)

        ttk.Label(f, text="الهاتف (مثال: 201234567890):").grid(row=1, column=0, sticky="w", pady=3)
        pv = tk.StringVar(value=s.get("phone", "") if s else "")
        ttk.Entry(f, textvariable=pv, width=30).grid(row=1, column=1, pady=3)

        ttk.Label(f, text="ملاحظات:").grid(row=2, column=0, sticky="nw", pady=3)
        nt = tk.Text(f, height=3, width=30)
        if s:
            nt.insert("1.0", s.get("notes", ""))
        nt.grid(row=2, column=1, pady=3)

        def save():
            n = nv.get().strip()
            p = pv.get().strip()
            if not n:
                return messagebox.showerror("", "أدخل الاسم")
            if s:
                self.db.update_supplier(s["id"], n, p, nt.get("1.0", "end-1c"))
            else:
                self.db.add_supplier(n, p, nt.get("1.0", "end-1c"))
            self.tab1.refresh()
            d.destroy()

        bf = ttk.Frame(f)
        bf.grid(row=3, column=0, columnspan=2, pady=8)
        ttk.Button(bf, text="حفظ", command=save).pack(side="left", padx=5)
        ttk.Button(bf, text="إلغاء", command=d.destroy).pack(side="left", padx=5)

    def choose_logo(self):
        """فتح نافذة اختيار صورة اللوجو لطباعتها على أوامر الشراء."""
        path = filedialog.askopenfilename(
            title="اختر صورة اللوجو",
            filetypes=[("صور", "*.png *.jpg *.jpeg *.gif *.bmp"), ("All", "*.*")],
        )
        if not path:
            return
        self.db.set_logo_path(path)
        self.logo_lbl.config(text="✅")
        self.msg(f"تم اختيار اللوجو: {os.path.basename(path)}")

    def import_catalog(self):
        """استيراد كتالوج المنتجات من ملف Excel (أكواد، توصيفات، أقسام)."""
        path = filedialog.askopenfilename(
            title="اختر ملف كتالوج المخزن",
            filetypes=[("Excel", "*.xlsx *.xls"), ("All", "*.*")],
        )
        if not path:
            return

        try:
            items, cats = import_catalog_file(path)
        except ImportError:
            messagebox.showerror("", "مكتبة xlrd غير موجودة\nشغّل: pip install xlrd")
            return
        except Exception as e:
            messagebox.showerror("خطأ", str(e))
            return

        cat_items = {code: {"desc": desc, "category": cat} for cat, code, desc in items}
        self.db.set_catalog({"items": cat_items, "categories": list(cats.keys())})
        self.msg(f"تم استيراد {len(items)} صنف في {len(cats)} قسم")
        self._show_cat_assign_dialog(cats, items)

    def _show_cat_assign_dialog(self, cats, items):
        """عرض نافذة ربط الأقسام المستوردة بالموردين بعد استيراد الكتالوج."""
        d = tk.Toplevel(self.root)
        d.title("ربط الأقسام بالموردين")
        d.geometry("650x500")
        d.grab_set()

        f = ttk.Frame(d, padding=10)
        f.pack(fill="both", expand=True)

        ttk.Label(f, text=f"تم استيراد {len(items)} صنف. اختر المورد لكل قسم:",
                  font=("Segoe UI", 11)).pack(anchor="w")

        canvas = tk.Canvas(f, highlightthickness=0)
        scroll = ttk.Scrollbar(f, orient="vertical", command=canvas.yview)
        inner = ttk.Frame(canvas)
        inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=inner, anchor="nw")
        canvas.configure(yscrollcommand=scroll.set)
        canvas.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        suppliers = self.db.get_suppliers()
        sup_names = [s["name"] for s in suppliers]
        row_vars = {}

        r = 0
        for cat_name, cat_items in cats.items():
            ttk.Label(inner, text=f"📁 {cat_name} ({len(cat_items)} صنف)",
                      font=("Segoe UI", 10, "bold")).grid(row=r, column=0, columnspan=2, sticky="w", pady=(8, 2))
            r += 1

            cv = tk.StringVar()
            combo = ttk.Combobox(inner, textvariable=cv, values=sup_names + ["--- جديد ---"],
                                 state="normal", width=30)
            combo.grid(row=r, column=0, sticky="w", padx=(15, 5))
            combo.set("")

            nv = tk.StringVar()
            ttk.Entry(inner, textvariable=nv, width=15).grid(row=r, column=1, sticky="w")
            pv = tk.StringVar()
            ttk.Entry(inner, textvariable=pv, width=12).grid(row=r, column=2, sticky="w", padx=(2, 0))
            ttk.Label(inner, text="هاتف:", font=("", 8)).grid(row=r, column=1, sticky="e")

            row_vars[cat_name] = (cv, nv, pv)
            r += 1

        def assign_all():
            total = 0
            for cat_name, (cv, nv, pv) in row_vars.items():
                selected = cv.get().strip()
                new_name = nv.get().strip()
                phone = pv.get().strip()
                final = new_name if new_name else selected
                if not final:
                    continue

                sid = None
                for s in self.db.get_suppliers():
                    if s["name"] == final:
                        sid = s["id"]
                        break
                if sid is None:
                    sid = self.db.add_supplier(final, phone)

                for code, desc in cats[cat_name]:
                    self.db.set_item_supplier(code, sid)
                    total += 1

            self.tab1.refresh()
            self.msg(f"تم ربط {total} صنف")
            messagebox.showinfo("تم", f"✅ تم ربط {total} صنف بالموردين!\n\n"
                                "الآن اذهب إلى خطوة ② معالجة طلبية\nلاختبار النتيجة على كشف الطلبية")
            d.destroy()

        def skip():
            d.destroy()
            messagebox.showinfo("", "تم حفظ الكتالوج.\nيمكنك ربط الأصناف بالموردين لاحقاً\nمن خلال معالجة طلبية.")

        bf = ttk.Frame(f)
        bf.pack(fill="x", pady=8)
        ttk.Button(bf, text="✅ تطبيق الربط", command=assign_all).pack(side="left", padx=5)
        ttk.Button(bf, text="⏭ تخطي", command=skip).pack(side="left", padx=5)

    def _do_bulk_send_whatsapp(self, title, orders_list):
        """نافذة الإرسال الجماعي عبر واتساب: تشغيل Chrome أو الفتح اليدوي مع تسجيل النتائج."""
        d = tk.Toplevel(self.root)
        d.title(title)
        d.geometry("550x450")
        d.grab_set()
        d.attributes("-topmost", True)

        tk.Label(d, text=f"📤 {title}", font=("Segoe UI", 14, "bold"), fg="#2d5a8c").pack(pady=(15, 5))
        tk.Label(d, text=f"سيتم إرسال {len(orders_list)} رسالة بشكل متسلسل في نافذة Chrome واحدة.", font=("Segoe UI", 10)).pack()

        log_frame = ttk.Frame(d, padding=10)
        log_frame.pack(fill="both", expand=True)

        log_text = tk.Text(log_frame, height=15, font=("Segoe UI", 10), wrap="word")
        log_text.pack(side="left", fill="both", expand=True)

        scroll = ttk.Scrollbar(log_frame, orient="vertical", command=log_text.yview)
        scroll.pack(side="right", fill="y")
        log_text.config(yscrollcommand=scroll.set)

        log_text.insert("end", "⏳ جاري بدء تشغيل Chrome... الرجاء الانتظار...\n")
        log_text.config(state="disabled")

        def append_log(txt):
            log_text.config(state="normal")
            log_text.insert("end", txt + "\n")
            log_text.see("end")
            log_text.config(state="disabled")

        btn_frame = ttk.Frame(d)
        btn_frame.pack(pady=10)

        close_btn = ttk.Button(btn_frame, text="إغلاق النافذة", state="disabled")
        close_btn.pack()

        def _callback(msg_type):
            if msg_type == "ERROR_SELENIUM_MISSING":
                self.root.after(0, lambda t="ℹ️ Selenium غير متوفر — فتح واتساب ويب يدوياً": append_log(t))
                self.root.after(0, lambda: close_btn.config(state="normal"))
                for ord_data in orders_list:
                    sname = ord_data["supplier_name"]
                    phone = ord_data["phone"]
                    msg = ord_data["message"]
                    self.root.after(0, lambda n=sname: append_log(f"📤 واتساب: {n}"))
                    open_whatsapp_web(phone, msg)
                    time.sleep(1.5)
                self.root.after(0, lambda: append_log("✅ تم — أرسل الرسائل من واتساب ويب"))
            elif msg_type == "ERROR_CHROME_START_FAILED":
                self.root.after(0, lambda t="ℹ️ تعذر تشغيل Chrome — فتح واتساب ويب يدوياً": append_log(t))
                self.root.after(0, lambda: close_btn.config(state="normal"))
                for ord_data in orders_list:
                    sname = ord_data["supplier_name"]
                    phone = ord_data["phone"]
                    msg = ord_data["message"]
                    self.root.after(0, lambda n=sname: append_log(f"📤 واتساب: {n}"))
                    open_whatsapp_web(phone, msg)
                    time.sleep(1.5)
                self.root.after(0, lambda: append_log("✅ تم — أرسل الرسائل من واتساب ويب"))
            elif msg_type.startswith("SENT_SUCCESS:"):
                idx = int(msg_type.split(":")[1])
                ord_data = orders_list[idx]
                sname = ord_data["supplier_name"]

                if "items" in ord_data and "supplier" in ord_data:
                    s = ord_data["supplier"]
                    items = ord_data["items"]
                    phone = ord_data["phone"]
                    sup_cost = sum(it.get("total", 0) or (it.get("qty", 0) * it.get("price", 0)) for it in items)

                    self.root.after(0, lambda: self.db.add_purchase_record(s["name"], items, sup_cost))

                    def record_and_pdf(s_copy=s, items_copy=items, phone_copy=phone, cost_copy=sup_cost):
                        try:
                            logo_path = self.db.get_logo_path()
                            bp = save_backup_pdf(s_copy, items_copy, BACKUP_DIR, logo_path=logo_path)
                        except Exception:
                            bp = ""
                        self.db.add_history({
                            "supplier": s_copy["name"], "phone": phone_copy,
                            "items_count": len(items_copy), "total_cost": cost_copy,
                            "file": os.path.basename(self.current_file) if self.current_file else "",
                            "backup_path": bp or "",
                            "status": "مرسل تلقائي",
                        })
                        self.db.add_receiving_order(
                            s_copy["id"], s_copy["name"], items_copy,
                            datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

                    self.root.after(0, record_and_pdf)

                self.root.after(0, lambda: append_log(f"✅ تم إرسال الرسالة إلى: {sname} بنجاح."))
            elif msg_type.startswith("SUCCESS_COMPLETED:"):
                parts = msg_type.split(":")
                succ = parts[1]
                tot = parts[2]
                self.root.after(0, lambda: append_log(f"\n🎉 اكتمل الإرسال! تم إرسال {succ} من أصل {tot} رسائل."))
                self.root.after(0, lambda: close_btn.config(state="normal"))
                self.root.after(0, self.tab3.refresh)
            else:
                self.root.after(0, lambda t=msg_type: append_log(t))

        def run_thread():
            send_bulk_wa_via_selenium(orders_list, callback=_callback, parent_window=d)

        threading.Thread(target=run_thread, daemon=True).start()

        def on_close():
            if close_btn.cget("state") == "disabled":
                if messagebox.askyesno("تأكيد", "العملية ما زالت مستمرة. إغلاق هذه النافذة قد لا يوقف متصفح Chrome.\n\nهل أنت متأكد من الإغلاق؟"):
                    d.destroy()
                    self.tab3.refresh()
            else:
                d.destroy()
                self.tab3.refresh()

        d.protocol("WM_DELETE_WINDOW", on_close)
        close_btn.config(command=on_close)

    def _do_export_pdf_all(self):
        """تصدير أوامر شراء موحدة لجميع الموردين إلى ملف Excel/PDF واحد مع حفظ السجل."""
        now = datetime.now()
        xlsx_path = os.path.join(os.path.expanduser("~"), "Desktop",
                                 f"أوامر شراء - {now.strftime('%Y-%m-%d %H%M%S')}.xlsx")
        try:
            logo_path = self.db.get_logo_path()
            export_all_purchase_orders(self.orders_map, xlsx_path, now.strftime("%Y/%m/%d"), logo_path=logo_path)
            pdf_path = try_convert_to_pdf(xlsx_path)
            for sid, g in self.orders_map.items():
                sup_cost = sum(
                    it.get("total", 0) or (it.get("qty", 0) * it.get("price", 0))
                    for it in g["items"]
                )
                self.db.add_purchase_record(g["supplier"]["name"], g["items"], sup_cost)
            backup_path = save_backup_pdf_all(self.orders_map, BACKUP_DIR, logo_path=logo_path)
            total = len(self.orders_map)
            if pdf_path:
                self.send_stat.config(text=f"✅ PDF موحد للكل ({total} مورد)")
                self.db.add_history({
                    "supplier": "الكل", "phone": "",
                    "items_count": total,
                    "file": os.path.basename(pdf_path),
                    "backup_path": backup_path or "",
                    "status": "PDF موحد",
                })
            else:
                self.send_stat.config(text=f"✅ Excel موحد للكل ({total} مورد)")
                self.db.add_history({
                    "supplier": "الكل", "phone": "",
                    "items_count": total,
                    "file": os.path.basename(xlsx_path),
                    "backup_path": backup_path or "",
                    "status": "Excel موحد",
                })
        except Exception as e:
            messagebox.showerror("خطأ", f"فشل تصدير أوامر الشراء الموحدة\n{e}")
            return
        self.tab3.refresh()

    def refresh_all(self):
        """تحديث جميع التبويبات النشطة بعد التحميل الأولي أو بعد تغيير كبير في البيانات."""
        self.tab1.refresh()
        self.tab2.refresh()
        if self.current_items:
            self.tab3.refresh()
        self.tab7.refresh()
        self.tab8.refresh()
        self.tab9.refresh()
        self.tab10.refresh()
        self.tab11.refresh()
