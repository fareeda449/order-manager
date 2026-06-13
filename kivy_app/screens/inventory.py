"""
شاشة المخزن — عرض وإدارة مخزون الأصناف.
"""
from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.popup import Popup
from kivy.app import App
from kivy.metrics import dp

from arabic_utils import ALabel as Label, AButton as Button, AInput as Input, a


class InventoryScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation="vertical", spacing=dp(3), padding=dp(6))
        root.add_widget(Label(text=a("المخزن"), font_size=dp(18), bold=True, size_hint_y=0.07))
        bar = BoxLayout(size_hint_y=0.07, spacing=dp(4))
        for txt, cb in [(a("🔄 تحديث"), self.refresh), (a("➕ إضافة"), self.add), (a("📤 صرف"), self.consume), (a("⚖️ تسوية"), self.adjust), (a("🔙 رجوع"), self.go_home)]:
            b = Button(text=txt, font_size=dp(11)); b.bind(on_press=lambda _, c=cb: c()); bar.add_widget(b)
        root.add_widget(bar)
        self.si = Input(hint_text=a("🔍 بحث"), multiline=False, size_hint_y=0.06, font_size=dp(11))
        self.si.bind(text=lambda _, __: self.refresh())
        root.add_widget(self.si)
        self.sl = Label(text="", font_size=dp(11), size_hint_y=0.06); root.add_widget(self.sl)
        sv = ScrollView(); self.ig = GridLayout(cols=1, spacing=dp(2), size_hint_y=None)
        self.ig.bind(minimum_height=self.ig.setter("height"))
        sv.add_widget(self.ig); root.add_widget(sv); self.add_widget(root)

    def on_enter(self): self.refresh()

    def refresh(self):
        self.ig.clear_widgets()
        inv = App.get_running_app().db.get_inventory()
        s = self.si.text.strip().lower()
        flt = [it for it in inv if not s or s in it["code"].lower() or s in it["desc"].lower()]
        tv = sum(it["qty"] * it.get("avg_price", 0) for it in flt)
        self.sl.text = f"{a('إجمالي الأصناف')}: {len(flt)}  {a('القيمة')}: {tv:.2f}"
        for item in flt[:50]:
            val = item["qty"] * item.get("avg_price", 0)
            c = (1, 0.6, 0.6, 1) if item["qty"] <= 0 else (1, 0.9, 0.6, 1) if item.get("min_stock", 0) > 0 and item["qty"] <= item["min_stock"] else (1, 1, 1, 1)
            card = BoxLayout(size_hint_y=None, height=dp(30))
            card.add_widget(Label(text=f"{item['code']}  {item['desc']}  {item['qty']} {item.get('unit','')}  {val:.2f}", font_size=dp(9), color=c))
            self.ig.add_widget(card)

    def add(self, _):
        app = App.get_running_app()
        popup = Popup(title=a("إضافة صنف"), size_hint=(0.85, 0.7))
        content = BoxLayout(orientation="vertical", spacing=dp(5), padding=dp(10))
        fields = {}
        for t, k in [(a("الكود:"), "code"), (a("البيان:"), "desc"), (a("الكمية:"), "qty"), (a("الوحدة:"), "unit"), (a("السعر:"), "price"), (a("القسم:"), "cat")]:
            content.add_widget(Label(text=t, font_size=dp(11)))
            inp = Input(multiline=False, font_size=dp(11))
            fields[k] = inp; content.add_widget(inp)
        def save(_):
            try:
                qty = float(fields["qty"].text.strip())
                price = float(fields["price"].text.strip()) if fields["price"].text.strip() else 0
            except:
                Popup(title=a("خطأ"), content=Label(text=a("الكمية والسعر أرقام")), size_hint=(0.8,0.4)).open(); return
            if not fields["code"].text.strip(): return
            app.db.set_initial_stock(fields["code"].text.strip(), fields["desc"].text.strip(), qty, fields["unit"].text.strip(), price, fields["cat"].text.strip())
            popup.dismiss(); self.refresh()
        bb = BoxLayout(size_hint_y=0.12, spacing=dp(6))
        bb.add_widget(Button(text=a("💾 حفظ"), on_press=save))
        bb.add_widget(Button(text=a("إلغاء"), on_press=lambda _: popup.dismiss()))
        content.add_widget(bb); popup.content = content; popup.open()

    def consume(self, _):
        items = App.get_running_app().db.get_inventory()[:10]
        if not items: return
        popup = Popup(title=a("اختر صنفاً للصرف"), size_hint=(0.85, 0.7))
        content = BoxLayout(orientation="vertical", spacing=dp(5), padding=dp(10))
        sv = ScrollView(); grid = GridLayout(cols=1, spacing=dp(2), size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))
        for it in items:
            b = Button(text=f"{it['desc']} ({it['code']})  {a('رصيد')}: {it['qty']}", size_hint_y=None, height=dp(35), font_size=dp(10))
            b.bind(on_press=lambda _, x=it: self._consume(x, popup))
            grid.add_widget(b)
        sv.add_widget(grid); content.add_widget(sv)
        content.add_widget(Button(text=a("إلغاء"), size_hint_y=0.1, on_press=lambda _: popup.dismiss()))
        popup.content = content; popup.open()

    def _consume(self, item, pp):
        pp.dismiss()
        popup = Popup(title=f"{a('صرف')}: {item['desc']}", size_hint=(0.8, 0.45))
        content = BoxLayout(orientation="vertical", spacing=dp(6), padding=dp(10))
        content.add_widget(Label(text=f"{a('الرصيد الحالي')}: {item['qty']}", font_size=dp(12)))
        content.add_widget(Label(text=a("الكمية:"), font_size=dp(11)))
        qi = Input(multiline=False, font_size=dp(12)); content.add_widget(qi)
        def save(_):
            try:
                qty = float(qi.text.strip())
            except: return
            ok, r = App.get_running_app().db.consume_from_inventory(item["code"], qty, "", "")
            if ok:
                Popup(title=a("تم"), content=Label(text=f"✅ {a('تم صرف')} {qty}"), size_hint=(0.8,0.4)).open()
                popup.dismiss(); self.refresh()
            else: Popup(title=a("خطأ"), content=Label(text=r), size_hint=(0.8,0.4)).open()
        bb = BoxLayout(size_hint_y=0.2, spacing=dp(6))
        bb.add_widget(Button(text=a("💾 صرف"), on_press=save))
        bb.add_widget(Button(text=a("إلغاء"), on_press=lambda _: popup.dismiss()))
        content.add_widget(bb); popup.content = content; popup.open()

    def adjust(self, _):
        items = App.get_running_app().db.get_inventory()[:10]
        if not items: return
        popup = Popup(title=a("اختر صنفاً للتسوية"), size_hint=(0.85, 0.7))
        content = BoxLayout(orientation="vertical", spacing=dp(5), padding=dp(10))
        sv = ScrollView(); grid = GridLayout(cols=1, spacing=dp(2), size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))
        for it in items:
            b = Button(text=f"{it['desc']} ({it['code']})  {a('رصيد')}: {it['qty']}", size_hint_y=None, height=dp(35), font_size=dp(10))
            b.bind(on_press=lambda _, x=it: self._adjust(x, popup))
            grid.add_widget(b)
        sv.add_widget(grid); content.add_widget(sv)
        content.add_widget(Button(text=a("إلغاء"), size_hint_y=0.1, on_press=lambda _: popup.dismiss()))
        popup.content = content; popup.open()

    def _adjust(self, item, pp):
        pp.dismiss()
        popup = Popup(title=f"{a('تسوية')}: {item['desc']}", size_hint=(0.8, 0.5))
        content = BoxLayout(orientation="vertical", spacing=dp(6), padding=dp(10))
        content.add_widget(Label(text=f"{a('الرصيد الحالي')}: {item['qty']}", font_size=dp(12)))
        content.add_widget(Label(text=a("التعديل (موجب/سالب):"), font_size=dp(11)))
        qi = Input(text="0", multiline=False, font_size=dp(12)); content.add_widget(qi)
        content.add_widget(Label(text=a("السبب:"), font_size=dp(11)))
        ni = Input(multiline=False, font_size=dp(11)); content.add_widget(ni)
        def save(_):
            try:
                qty = float(qi.text.strip())
            except: return
            if qty == 0: return
            ok, r = App.get_running_app().db.adjust_inventory(item["code"], qty, ni.text.strip())
            if ok:
                Popup(title=a("تم"), content=Label(text=a("✅ تمت التسوية")), size_hint=(0.8,0.4)).open()
                popup.dismiss(); self.refresh()
        bb = BoxLayout(size_hint_y=0.2, spacing=dp(6))
        bb.add_widget(Button(text=a("💾 تطبيق"), on_press=save))
        bb.add_widget(Button(text=a("إلغاء"), on_press=lambda _: popup.dismiss()))
        content.add_widget(bb); popup.content = content; popup.open()

    def go_home(self): self.manager.current = "home"