"""
شاشات إدارة الموردين — عرض القائمة، إضافة، تعديل، حذف.
"""
from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.popup import Popup
from kivy.app import App
from kivy.metrics import dp

from arabic_utils import ALabel as Label, AButton as Button, AInput as Input, a


class SupplierListScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation="vertical", spacing=dp(4), padding=dp(8))
        root.add_widget(Label(text=a("الموردين"), font_size=dp(18), bold=True, size_hint_y=0.08))
        bar = BoxLayout(size_hint_y=0.08, spacing=dp(6))
        for txt, cb in [(a("➕ إضافة"), self.add), (a("🔄 تحديث"), self.refresh), (a("🔙 رجوع"), self.go_home)]:
            b = Button(text=txt, font_size=dp(12)); b.bind(on_press=lambda _, c=cb: c()); bar.add_widget(b)
        root.add_widget(bar)
        sv = ScrollView()
        self.grid = GridLayout(cols=1, spacing=dp(2), size_hint_y=None)
        self.grid.bind(minimum_height=self.grid.setter("height"))
        sv.add_widget(self.grid)
        root.add_widget(sv)
        self.add_widget(root)

    def on_enter(self):
        self.refresh()

    def refresh(self):
        self.grid.clear_widgets()
        db = App.get_running_app().db
        for s in db.get_suppliers():
            sid, name, phone = s["id"], s["name"], s.get("phone", "—")
            cnt = len(db.get_supplier_items(sid))
            card = BoxLayout(size_hint_y=None, height=dp(45))
            card.add_widget(Label(text=f"{name}  {phone}  {cnt} {a('صنف')}", font_size=dp(11)))
            eb = Button(text=a("✏️"), size_hint_x=0.12, font_size=dp(12))
            eb.bind(on_press=lambda _, x=sid: self.edit(x))
            card.add_widget(eb)
            db_btn = Button(text=a("🗑️"), size_hint_x=0.12, font_size=dp(12))
            db_btn.bind(on_press=lambda _, x=sid: self.delete(x))
            card.add_widget(db_btn)
            self.grid.add_widget(card)

    def add(self):
        self._dialog()

    def edit(self, sid):
        s = App.get_running_app().db.get_supplier(sid)
        if s:
            self._dialog(s)

    def _dialog(self, s=None):
        app = App.get_running_app()
        popup = Popup(title=a("إضافة/تعديل مورد"), size_hint=(0.85, 0.55))
        content = BoxLayout(orientation="vertical", spacing=dp(6), padding=dp(10))
        content.add_widget(Label(text=a("الاسم:"), font_size=dp(12)))
        ni = Input(text=s["name"] if s else "", multiline=False, font_size=dp(12))
        content.add_widget(ni)
        content.add_widget(Label(text=a("الهاتف:"), font_size=dp(12)))
        pi = Input(text=s.get("phone", "") if s else "", multiline=False, font_size=dp(12))
        content.add_widget(pi)
        def save(_):
            n, p = ni.text.strip(), pi.text.strip()
            if n:
                if s:
                    app.db.update_supplier(s["id"], n, p, "")
                else:
                    app.db.add_supplier(n, p)
                popup.dismiss(); self.refresh()
        bb = BoxLayout(size_hint_y=0.15, spacing=dp(6))
        bb.add_widget(Button(text=a("💾 حفظ"), on_press=save))
        bb.add_widget(Button(text=a("إلغاء"), on_press=lambda _: popup.dismiss()))
        content.add_widget(bb)
        popup.content = content
        popup.open()

    def delete(self, sid):
        s = App.get_running_app().db.get_supplier(sid)
        if not s:
            return
        popup = Popup(title=a("تأكيد"), size_hint=(0.7, 0.35))
        content = BoxLayout(orientation="vertical", spacing=dp(6), padding=dp(10))
        content.add_widget(Label(text=f"{a('حذف')} {s['name']}{a('؟')}", font_size=dp(12)))
        bb = BoxLayout(size_hint_y=0.3, spacing=dp(6))
        bb.add_widget(Button(text=a("نعم"), on_press=lambda _: (App.get_running_app().db.delete_supplier(sid), popup.dismiss(), self.refresh())))
        bb.add_widget(Button(text=a("لا"), on_press=lambda _: popup.dismiss()))
        content.add_widget(bb)
        popup.content = content
        popup.open()

    def go_home(self):
        self.manager.current = "home"