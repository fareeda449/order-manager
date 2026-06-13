"""
تطبيق منظم الطلبيات — نسخة Android (Kivy)
"""
import os, sys
_kivy_dir = os.path.dirname(os.path.abspath(__file__))
if _kivy_dir not in sys.path:
    sys.path.insert(0, _kivy_dir)
_src_sub = os.path.join(_kivy_dir, "src")
if os.path.isdir(_src_sub) and _src_sub not in sys.path:
    sys.path.insert(0, _src_sub)

from kivy.app import App
from kivy.uix.screenmanager import ScreenManager
from kivy.core.window import Window
from kivy.clock import Clock

from src.database import Database
from src.config import DB_PATH


class OrderApp(App):
    """التطبيق الرئيسي لأندرويد: يدير الشاشات والحالة المشتركة."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.db = Database(DB_PATH)
        self.current_items = []
        self.current_file = ""
        self.unmatched = []
        self.orders_map = {}
        self.title = "منظم الطلبيات"

    def build(self):
        Window.minimum_width, Window.minimum_height = 360, 600
        sm = ScreenManager()
        from screens.home import HomeScreen
        from screens.suppliers import SupplierListScreen
        from screens.orders import OrderLoadScreen, ReviewScreen, ReceivingScreen
        from screens.whatsapp import WhatsAppScreen
        from screens.finance import HistoryScreen, AnalyticsScreen, InvoicesScreen
        from screens.inventory import InventoryScreen
        sm.add_widget(HomeScreen(name="home"))
        sm.add_widget(SupplierListScreen(name="suppliers"))
        sm.add_widget(OrderLoadScreen(name="order_load"))
        sm.add_widget(ReviewScreen(name="review"))
        sm.add_widget(WhatsAppScreen(name="whatsapp"))
        sm.add_widget(ReceivingScreen(name="receiving"))
        sm.add_widget(InvoicesScreen(name="invoices"))
        sm.add_widget(HistoryScreen(name="history"))
        sm.add_widget(AnalyticsScreen(name="analytics"))
        sm.add_widget(InventoryScreen(name="inventory"))
        self.sm = sm
        return sm

    def on_start(self):
        pass