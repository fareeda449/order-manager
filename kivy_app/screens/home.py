"""
الشاشة الرئيسية — شبكة أزرار للتنقل إلى جميع أقسام التطبيق.
"""
from kivy.uix.screenmanager import Screen
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.boxlayout import BoxLayout
from kivy.metrics import dp

from arabic_utils import ALabel as Label, AButton as Button, a


class HomeScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation="vertical", spacing=dp(4), padding=dp(8))
        root.add_widget(Label(text=a("منظم الطلبيات v3.0"), font_size=dp(20), bold=True, size_hint_y=0.1,
                              color=(0.18, 0.35, 0.55, 1)))
        sv = ScrollView(size_hint=(1, 0.9))
        grid = GridLayout(cols=2, spacing=dp(8), padding=dp(4), size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))
        for label, sc, clr in [
            (a("الموردين"), "suppliers", (0.2, 0.5, 0.8)),
            (a("معالجة طلبية"), "order_load", (0.3, 0.6, 0.3)),
            (a("مراجعة وإرسال"), "review", (0.8, 0.4, 0.2)),
            (a("واتساب"), "whatsapp", (0.1, 0.7, 0.3)),
            (a("السجل"), "history", (0.5, 0.5, 0.5)),
            (a("التحليلات"), "analytics", (0.7, 0.2, 0.6)),
            (a("الاستلام"), "receiving", (0.9, 0.5, 0.2)),
            (a("الفواتير"), "invoices", (0.2, 0.3, 0.7)),
            (a("المخزن"), "inventory", (0.1, 0.4, 0.6)),
        ]:
            btn = Button(text=label, font_size=dp(14), bold=True, size_hint_y=None, height=dp(80),
                         background_normal="", background_color=clr, color=(1, 1, 1, 1))
            btn.bind(on_press=lambda _, s=sc: setattr(self.manager, "current", s))
            grid.add_widget(btn)
        sv.add_widget(grid)
        root.add_widget(sv)
        self.add_widget(root)