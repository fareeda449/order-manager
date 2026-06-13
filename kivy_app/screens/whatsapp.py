"""
شاشة واتساب الموردين — إرسال رسائل واتساب مع حفظ رقم المستخدم.
"""
from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.popup import Popup
from kivy.app import App
from kivy.metrics import dp
from datetime import datetime
import re

from src.whatsapp_sender import format_message, open_whatsapp_web
from arabic_utils import ALabel as Label, AButton as Button, AInput as Input, a


class WhatsAppScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation="vertical", spacing=dp(3), padding=dp(6))
        root.add_widget(Label(text=a("واتساب الموردين"), font_size=dp(18), bold=True, size_hint_y=0.07))
        sett = BoxLayout(size_hint_y=0.08, spacing=dp(4))
        self.wv = Input(text="201063536903", hint_text=a("رقمي على واتساب"), multiline=False, font_size=dp(10))
        sett.add_widget(self.wv)
        sett.add_widget(Button(text=a("💾 حفظ"), font_size=dp(11), on_press=self.save))
        root.add_widget(sett)
        bar = BoxLayout(size_hint_y=0.07, spacing=dp(4))
        bar.add_widget(Button(text=a("🔄 تحديث"), font_size=dp(11), on_press=lambda _: self.refresh()))
        bar.add_widget(Button(text=a("☑️ الكل"), font_size=dp(11), on_press=lambda _: (setattr(self, '_sel', {s["id"] for s in App.get_running_app().db.get_suppliers()}), self.refresh())))
        bar.add_widget(Button(text=a("🔲 إلغاء"), font_size=dp(11), on_press=lambda _: (setattr(self, '_sel', set()), self.refresh())))
        bar.add_widget(Button(text=a("🔙 رجوع"), font_size=dp(11), on_press=lambda _: self.go_home()))
        root.add_widget(bar)
        paned = BoxLayout()
        sv = ScrollView(); self.sg = GridLayout(cols=1, spacing=dp(2), size_hint_y=None)
        self.sg.bind(minimum_height=self.sg.setter("height"))
        sv.add_widget(self.sg); paned.add_widget(sv)
        right = BoxLayout(orientation="vertical", size_hint_x=0.45)
        right.add_widget(Label(text=a("الرسالة:"), font_size=dp(11), bold=True, size_hint_y=0.06))
        self.mi = Input(text=a("السلام عليكم ورحمة الله وبركاته\n\n"), font_size=dp(10))
        right.add_widget(self.mi)
        bb = BoxLayout(size_hint_y=0.12, spacing=dp(4))
        bb.add_widget(Button(text=a("📤 أرسل"), font_size=dp(11), on_press=self.send_sel))
        bb.add_widget(Button(text=a("📤 للكل"), font_size=dp(11), on_press=self.send_all))
        bb.add_widget(Button(text=a("📋 أمر شراء"), font_size=dp(10), on_press=self.ins_ord))
        right.add_widget(bb); paned.add_widget(right); root.add_widget(paned)
        self.add_widget(root); self._sel = set()

    def on_enter(self): self.refresh()

    def save(self, _):
        ph = re.sub(r"\D", "", self.wv.text.strip())
        if not ph.startswith("20"):
            Popup(title=a("خطأ"), content=Label(text=a("يجب أن يبدأ بـ 20")), size_hint=(0.8,0.4)).open(); return
        App.get_running_app().db.save_user_whatsapp(ph)
        Popup(title="", content=Label(text=f"✅ {a('تم حفظ')} {ph}"), size_hint=(0.8,0.4)).open()

    def refresh(self):
        self.sg.clear_widgets()
        app = App.get_running_app()
        wa = app.db.get_user_whatsapp()
        if wa: self.wv.text = wa
        for s in app.db.get_suppliers():
            sid, name, ph = s["id"], s["name"], s.get("phone", "—")
            cnt = len(app.db.get_supplier_items(sid))
            card = BoxLayout(size_hint_y=None, height=dp(35))
            card.add_widget(Label(text=f"{name}  {ph}  {cnt} {a('صنف')}", font_size=dp(10)))
            chk = Button(text=a("✅" if sid in self._sel else "⬜"), size_hint_x=0.08, font_size=dp(14))
            chk.bind(on_press=lambda _, x=sid, c=chk: (self._sel.add(x) if x not in self._sel else self._sel.discard(x), setattr(c, 'text', a("✅" if x in self._sel else "⬜"))))
            card.add_widget(chk); self.sg.add_widget(card)

    def send_sel(self, _):
        msg = self.mi.text.strip()
        if not msg: return
        for sid in self._sel:
            s = App.get_running_app().db.get_supplier(sid)
            if s and s.get("phone"): open_whatsapp_web(s["phone"], msg)

    def send_all(self, _):
        msg = self.mi.text.strip()
        if not msg: return
        for s in App.get_running_app().db.get_suppliers():
            if s.get("phone"): open_whatsapp_web(s["phone"], msg)

    def ins_ord(self, _):
        for sid, g in list(App.get_running_app().orders_map.items())[:1]:
            self.mi.text = format_message(g["supplier"]["name"], g["items"], datetime.now().strftime("%Y/%m/%d"))

    def go_home(self): self.manager.current = "home"