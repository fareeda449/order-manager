"""
شاشات السجل المالي — السجل، التحليلات، الفواتير.
"""
from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.popup import Popup
from kivy.app import App
from kivy.metrics import dp
from datetime import date as dt_date
from collections import defaultdict

from arabic_utils import ALabel as Label, AButton as Button, AInput as Input, a


class HistoryScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation="vertical", spacing=dp(4), padding=dp(8))
        root.add_widget(Label(text=a("سجل الإرسال"), font_size=dp(18), bold=True, size_hint_y=0.08))
        bar = BoxLayout(size_hint_y=0.08, spacing=dp(4))
        bar.add_widget(Button(text=a("🔄 تحديث"), font_size=dp(12), on_press=lambda _: self.refresh()))
        bar.add_widget(Button(text=a("🔙 رجوع"), font_size=dp(12), on_press=lambda _: self.go_home()))
        root.add_widget(bar)
        sv = ScrollView(); self.hg = GridLayout(cols=1, spacing=dp(2), size_hint_y=None)
        self.hg.bind(minimum_height=self.hg.setter("height"))
        sv.add_widget(self.hg); root.add_widget(sv); self.add_widget(root)

    def on_enter(self): self.refresh()

    def refresh(self):
        self.hg.clear_widgets()
        for h in App.get_running_app().db.get_history()[:20]:
            card = BoxLayout(size_hint_y=None, height=dp(30))
            card.add_widget(Label(text=f"{h.get('time','')[:16]}  {h.get('supplier','')}  {h.get('items_count','')}  {h.get('status','')}", font_size=dp(9)))
            self.hg.add_widget(card)

    def go_home(self): self.manager.current = "home"


class AnalyticsScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation="vertical", spacing=dp(4), padding=dp(8))
        root.add_widget(Label(text=a("تحليلات المشتريات"), font_size=dp(18), bold=True, size_hint_y=0.08))
        bar = BoxLayout(size_hint_y=0.08, spacing=dp(4))
        bar.add_widget(Button(text=a("🔄 تحديث"), font_size=dp(12), on_press=lambda _: self.refresh()))
        bar.add_widget(Button(text=a("🔙 رجوع"), font_size=dp(12), on_press=lambda _: self.go_home()))
        root.add_widget(bar)
        sv = ScrollView(); self.sg = GridLayout(cols=1, spacing=dp(4), size_hint_y=None)
        self.sg.bind(minimum_height=self.sg.setter("height"))
        sv.add_widget(self.sg); root.add_widget(sv); self.add_widget(root)

    def on_enter(self): self.refresh()

    def refresh(self):
        self.sg.clear_widgets()
        records = App.get_running_app().db.get_purchase_records()
        if not records:
            self.sg.add_widget(Label(text=a("⚠️ لا توجد بيانات"), font_size=dp(12))); return
        total = sum(r["total_cost"] for r in records if isinstance(r.get("total_cost"), (int, float)))
        n = len(records); items = set()
        for r in records:
            for it in r.get("items", []): items.add(it["code"])
        self.sg.add_widget(Label(text=f"💸 {a('إجمالي المشتريات')}: {total:.2f}", font_size=dp(12), bold=True))
        self.sg.add_widget(Label(text=f"📋 {a('عدد الطلبيات')}: {n}", font_size=dp(12)))
        self.sg.add_widget(Label(text=f"📦 {a('أصناف فريدة')}: {len(items)}", font_size=dp(12)))
        self.sg.add_widget(Label(text=f"📈 {a('متوسط الطلبية')}: {total/n:.2f}", font_size=dp(12)))
        st = defaultdict(float)
        for r in records: st[r.get("supplier", a("غير معروف"))] += r.get("total_cost", 0)
        self.sg.add_widget(Label(text=f"\n{a('أعلى الموردين')}:", font_size=dp(12), bold=True))
        for s, v in sorted(st.items(), key=lambda x: x[1], reverse=True)[:5]:
            self.sg.add_widget(Label(text=f"  {s}: {v:.2f}", font_size=dp(11)))

    def go_home(self): self.manager.current = "home"


class InvoicesScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation="vertical", spacing=dp(4), padding=dp(8))
        root.add_widget(Label(text=a("الفواتير"), font_size=dp(18), bold=True, size_hint_y=0.08))
        bar = BoxLayout(size_hint_y=0.08, spacing=dp(4))
        bar.add_widget(Button(text=a("🔄 تحديث"), font_size=dp(12), on_press=lambda _: self.refresh()))
        bar.add_widget(Button(text=a("🔙 رجوع"), font_size=dp(12), on_press=lambda _: self.go_home()))
        root.add_widget(bar)
        sv = ScrollView(); self.ig = GridLayout(cols=1, spacing=dp(2), size_hint_y=None)
        self.ig.bind(minimum_height=self.ig.setter("height"))
        sv.add_widget(self.ig); root.add_widget(sv); self.add_widget(root)

    def on_enter(self): self.refresh()

    def refresh(self):
        self.ig.clear_widgets()
        sm = {"unpaid": a("🔴 غير مدفوعة"), "partial": a("🟡 مدفوعة جزئياً"), "paid": a("🟢 مدفوعة")}
        for inv in App.get_running_app().db.get_invoices()[:20]:
            card = BoxLayout(size_hint_y=None, height=dp(30))
            card.add_widget(Label(text=f"{sm.get(inv['status'],'⚪')} {inv['invoice_number']}  {inv['supplier_name']}  {inv['total_amount']:.2f}  {a('متبقي')}: {inv['balance']:.2f}", font_size=dp(9)))
            self.ig.add_widget(card)
        today = dt_date.today().strftime("%Y-%m-%d")
        overdue = App.get_running_app().db.get_overdue_invoices(today)
        if overdue:
            self.ig.add_widget(Label(text=f"\n⏰ {a('فواتير مستحقة')}:", font_size=dp(11), bold=True))
            for inv in overdue:
                card = BoxLayout(size_hint_y=None, height=dp(30))
                card.add_widget(Label(text=f"🔴 {inv['supplier_name']}  {inv['invoice_number']}  {a('متبقي')}: {inv['balance']:.2f}", font_size=dp(9)))
                self.ig.add_widget(card)

    def go_home(self): self.manager.current = "home"