"""
شاشات معالجة الطلبيات — تحميل Excel، ربط الأصناف، مراجعة وإرسال، استلام.
"""
from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.popup import Popup
from kivy.app import App
from kivy.metrics import dp
from collections import OrderedDict
from datetime import datetime
import os, threading

from src.excel_parser import parse_order_excel
from src.whatsapp_sender import format_message, send_wa, send_bulk_wa_via_selenium
from src.pdf_export import export_all_purchase_orders, try_convert_to_pdf
from src.config import BACKUP_DIR
from arabic_utils import ALabel as Label, AButton as Button, AInput as Input, a


class OrderLoadScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation="vertical", spacing=dp(4), padding=dp(8))
        root.add_widget(Label(text=a("معالجة كشف الطلبية"), font_size=dp(18), bold=True, size_hint_y=0.08))
        bar = BoxLayout(size_hint_y=0.08, spacing=dp(4))
        self.lb = Button(text=a("📂 اختيار ملف"), font_size=dp(12)); self.lb.bind(on_press=self.load)
        bar.add_widget(self.lb)
        self.fl = Label(text="", font_size=dp(10)); bar.add_widget(self.fl)
        bar.add_widget(Button(text=a("🔙 رجوع"), font_size=dp(12), on_press=lambda _: self.go_home()))
        root.add_widget(bar)
        paned = BoxLayout()
        left = BoxLayout(orientation="vertical")
        self.st = Label(text="", font_size=dp(10), size_hint_y=0.06); left.add_widget(self.st)
        sv = ScrollView(); self.ig = GridLayout(cols=1, spacing=dp(1), size_hint_y=None)
        self.ig.bind(minimum_height=self.ig.setter("height"))
        sv.add_widget(self.ig); left.add_widget(sv); paned.add_widget(left)
        right = BoxLayout(orientation="vertical", size_hint_x=0.35)
        right.add_widget(Label(text=a("ربط الصنف"), font_size=dp(12), bold=True, size_hint_y=0.1))
        self.sc = Input(hint_text=a("اختر/اكتب اسم المورد"), multiline=False, size_hint_y=0.07)
        right.add_widget(self.sc)
        self.pi = Input(hint_text=a("هاتف المورد الجديد"), multiline=False, size_hint_y=0.07)
        right.add_widget(self.pi)
        right.add_widget(Button(text=a("🔗 ربط"), font_size=dp(12), size_hint_y=0.08, on_press=self.assign))
        right.add_widget(Button(text=a("🔗 ربط تلقائي"), font_size=dp(12), size_hint_y=0.08, on_press=self.auto_assign))
        right.add_widget(Label(text=a("تعديل:"), font_size=dp(11), bold=True, size_hint_y=0.06))
        ef = BoxLayout(size_hint_y=0.08)
        self.qi = Input(hint_text=a("كمية"), multiline=False); self.pr = Input(hint_text=a("سعر"), multiline=False)
        ef.add_widget(self.qi); ef.add_widget(self.pr); right.add_widget(ef)
        right.add_widget(Button(text=a("تطبيق التعديل"), font_size=dp(12), size_hint_y=0.08, on_press=self.apply_edit))
        right.add_widget(Button(text=a("📤 → مراجعة"), font_size=dp(12), size_hint_y=0.1, background_color=(0.2, 0.7, 0.3, 1), color=(1,1,1,1), on_press=lambda _: self.go_review()))
        paned.add_widget(right); root.add_widget(paned); self.add_widget(root)
        self._items = []

    def load(self, _):
        try:
            from plyer import filechooser
            p = filechooser.open_file(title=a("اختر كشف الطلبية"), filters=[("Excel", "*.xlsx *.xls")])
            if p:
                self._do_load(p[0])
        except:
            Popup(title="", content=Label(text=a("اختيار الملف غير متاح\nاستخدم الإدخال اليدوي")), size_hint=(0.8, 0.4)).open()

    def _do_load(self, path):
        def run():
            try:
                items = parse_order_excel(path)
                App.get_running_app().root.after(0, lambda: self._loaded(items, path))
            except Exception as e:
                App.get_running_app().root.after(0, lambda: Popup(title=a("خطأ"), content=Label(text=str(e)), size_hint=(0.8, 0.4)).open())
        threading.Thread(target=run, daemon=True).start()

    def _loaded(self, items, path=None):
        app = App.get_running_app()
        app.current_items = items
        if path:
            app.current_file = os.path.basename(path); self.fl.text = app.current_file
        self._items = items; self.ig.clear_widgets()
        app.unmatched = []; pu = pd = pn = 0
        for it in items:
            sid = app.db.get_item_supplier(it["code"])
            sn = ""
            if sid is not None:
                s = app.db.get_supplier(sid)
                if s: sn = s["name"]
            else:
                app.unmatched.append(it)
            op = app.db.get_last_price(it["code"])
            if op and op > 0:
                d = (it.get("price", 0) or 0) - op
                if d > 0: pu += 1
                elif d < 0: pd += 1
            else: pn += 1
            if it.get("price", 0) > 0:
                app.db.set_last_price(it["code"], it["price"])
            card = BoxLayout(size_hint_y=None, height=dp(30))
            card.add_widget(Label(text=f"{it['code']}  {it['desc']}", font_size=dp(9)))
            card.add_widget(Label(text=f"{it.get('qty',0)}×{it.get('price',0)}={it.get('total',0)}", font_size=dp(9)))
            card.add_widget(Label(text=sn, font_size=dp(9)))
            self.ig.add_widget(card)
        self.st.text = f"{len(items)} {a('صنف')}"
        if pu: self.st.text += f" | 🔺{pu}"
        if pd: self.st.text += f" | 🔻{pd}"
        if pn: self.st.text += f" | 🆕{pn}"

    def assign(self, _):
        app = App.get_running_app()
        if not app.unmatched:
            return
        sn = self.sc.text.strip(); ph = self.pi.text.strip()
        if not sn: return
        sid = None
        for s in app.db.get_suppliers():
            if s["name"] == sn: sid = s["id"]; break
        if sid is None:
            if not ph: return
            sid = app.db.add_supplier(sn, ph)
        it = app.unmatched[0]
        app.db.set_item_supplier(it["code"], sid)
        app.unmatched.pop(0)
        self._loaded(app.current_items)

    def auto_assign(self, _):
        app = App.get_running_app()
        pm = {"100": "اغذية", "101": "اغذية", "200": "مشروبات", "201": "مشروبات",
              "300": "جنرال", "301": "جنرال", "400": "جنرال", "401": "مصنعات",
              "500": "ادوات التشغيل", "501": "ادوات التشغيل"}
        cs = app.db.category_supplier_map()
        asn = []
        for it in app.current_items:
            if app.db.get_item_supplier(it["code"]) is not None: continue
            p = it["code"][:3]; c = pm.get(p)
            if c and c in cs: asn.append((it["code"], cs[c]))
        if asn:
            app.db.set_item_suppliers_bulk(asn); self._loaded(app.current_items)

    def apply_edit(self, _):
        pass

    def go_review(self):
        self.manager.current = "review"

    def go_home(self):
        self.manager.current = "home"


class ReviewScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation="vertical", spacing=dp(4), padding=dp(8))
        root.add_widget(Label(text=a("مراجعة الطلبيات"), font_size=dp(18), bold=True, size_hint_y=0.08))
        bar = BoxLayout(size_hint_y=0.08, spacing=dp(4))
        bar.add_widget(Button(text=a("🔄 تحديث"), font_size=dp(11), on_press=lambda _: self.refresh()))
        bar.add_widget(Button(text=a("📤 واتساب للكل"), font_size=dp(11), on_press=lambda _: self.send_all()))
        bar.add_widget(Button(text=a("📄 PDF الكل"), font_size=dp(11), on_press=lambda _: self.export_all()))
        bar.add_widget(Button(text=a("🔙 رجوع"), font_size=dp(11), on_press=lambda _: self.go_home()))
        root.add_widget(bar)
        paned = BoxLayout()
        sv = ScrollView(); self.og = GridLayout(cols=1, spacing=dp(2), size_hint_y=None)
        self.og.bind(minimum_height=self.og.setter("height"))
        sv.add_widget(self.og); paned.add_widget(sv)
        right = BoxLayout(orientation="vertical", size_hint_x=0.4)
        right.add_widget(Label(text=a("المعاينة"), font_size=dp(12), bold=True, size_hint_y=0.08))
        self.pv = Input(text="", readonly=True, font_size=dp(9))
        right.add_widget(self.pv); paned.add_widget(right); root.add_widget(paned)
        self.add_widget(root)

    def on_enter(self): self.refresh()

    def refresh(self):
        self.og.clear_widgets()
        app = App.get_running_app()
        if not app.current_items:
            self.pv.text = a("⚠️ لا توجد طلبية"); return
        matched = []
        for it in app.current_items:
            sid = app.db.get_item_supplier(it["code"])
            if sid is not None:
                s = app.db.get_supplier(sid)
                if s: matched.append({**it, "supplier": s})
        app.orders_map = OrderedDict()
        for it in matched:
            sid = it["supplier"]["id"]
            if sid not in app.orders_map: app.orders_map[sid] = {"supplier": it["supplier"], "items": []}
            app.orders_map[sid]["items"].append(it)
        for sid, g in app.orders_map.items():
            sc = sum(it.get("total", 0) or (it.get("qty", 0) * it.get("price", 0)) for it in g["items"])
            card = BoxLayout(size_hint_y=None, height=dp(35))
            card.add_widget(Label(text=f"{g['supplier']['name']}  {len(g['items'])} {a('صنف')}  {sc:.2f}", font_size=dp(10)))
            b = Button(text=a("📤"), size_hint_x=0.12, font_size=dp(14))
            gg = g; b.bind(on_press=lambda _, x=gg: self.send_one(x))
            card.add_widget(b); self.og.add_widget(card)

    def send_one(self, g):
        s = g["supplier"]; ph = s.get("phone", "")
        if not ph:
            Popup(title="", content=Label(text=f"{s['name']} {a('ليس له رقم!')}"), size_hint=(0.8,0.4)).open(); return
        msg = format_message(s["name"], g["items"], datetime.now().strftime("%Y/%m/%d"))
        self.pv.text = msg
        threading.Thread(target=lambda: send_wa(ph, msg), daemon=True).start()

    def send_all(self):
        app = App.get_running_app()
        if not app.orders_map: return
        orders = []
        for sid, g in app.orders_map.items():
            s = g["supplier"]; ph = s.get("phone", "")
            if not ph: continue
            msg = format_message(s["name"], g["items"], datetime.now().strftime("%Y/%m/%d"))
            orders.append({"phone": ph, "message": msg, "supplier_name": s["name"], "supplier": s, "items": g["items"]})
        if orders:
            threading.Thread(target=lambda: send_bulk_wa_via_selenium(orders), daemon=True).start()

    def export_all(self):
        app = App.get_running_app()
        if not app.orders_map: return
        now = datetime.now()
        xlsx = os.path.join(os.path.expanduser("~"), "Desktop", f"أوامر شراء - {now.strftime('%Y-%m-%d %H%M%S')}.xlsx")
        try:
            logo = app.db.get_logo_path()
            export_all_purchase_orders(app.orders_map, xlsx, now.strftime("%Y/%m/%d"), logo_path=logo)
            pdf = try_convert_to_pdf(xlsx)
            Popup(title=a("تم"), content=Label(text=f"✅ {a('تم التصدير')}\n{pdf or xlsx}"), size_hint=(0.8, 0.4)).open()
        except Exception as e:
            Popup(title=a("خطأ"), content=Label(text=str(e)), size_hint=(0.8, 0.4)).open()

    def go_home(self): self.manager.current = "home"


class ReceivingScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation="vertical", spacing=dp(4), padding=dp(8))
        root.add_widget(Label(text=a("استلام الطلبيات"), font_size=dp(18), bold=True, size_hint_y=0.08))
        bar = BoxLayout(size_hint_y=0.08, spacing=dp(4))
        bar.add_widget(Button(text=a("🔄 تحديث"), font_size=dp(12), on_press=lambda _: self.refresh()))
        bar.add_widget(Button(text=a("🔙 رجوع"), font_size=dp(12), on_press=lambda _: self.go_home()))
        root.add_widget(bar)
        sv = ScrollView(); self.rg = GridLayout(cols=1, spacing=dp(2), size_hint_y=None)
        self.rg.bind(minimum_height=self.rg.setter("height"))
        sv.add_widget(self.rg); root.add_widget(sv); self.add_widget(root)

    def on_enter(self): self.refresh()

    def refresh(self):
        self.rg.clear_widgets()
        sm = {"pending": a("⏳ معلق"), "partial": a("📦 جزئي"), "complete": a("✅ مكتمل")}
        for o in App.get_running_app().db.get_receiving_orders():
            card = BoxLayout(size_hint_y=None, height=dp(35))
            card.add_widget(Label(text=f"{o['supplier_name']} | {o['order_date'][:10]} | {sm.get(o['status'], o['status'])} | {len(o['items'])} {a('صنف')}", font_size=dp(10)))
            self.rg.add_widget(card)

    def go_home(self): self.manager.current = "home"