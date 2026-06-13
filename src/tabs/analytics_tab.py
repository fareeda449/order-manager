"""
تبويب التحليلات — رسوم بيانية وإحصائيات للمشتريات، الموردين، الأصناف، المخزون، والفواتير.
"""
import tkinter as tk
from tkinter import ttk
from collections import defaultdict
from datetime import date as dt_date

import matplotlib
matplotlib.use("TkAgg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


class AnalyticsTab:
    """تبويب التحليلات: عرض بطاقات إحصائية ورسوم بيانية (7 رسوم) للمشتريات والمخزون والحسابات."""

    def __init__(self, app, parent):
        """تهيئة التبويب بمرجع للتطبيق الأب والإطار الأب."""
        self.app = app
        self.parent = parent

    def build(self):
        """بناء واجهة التبويب: إطار الإحصائيات و notebook بسبع تبويبات للرسوم البيانية."""
        f = ttk.Frame(self.parent, padding=8)
        f.pack(fill="both", expand=True)

        top = ttk.Frame(f)
        top.pack(fill="x")
        ttk.Label(top, text="تحليلات المشتريات", style="Title.TLabel").pack(side="left")
        ttk.Button(top, text="🔄 تحديث", command=self.refresh).pack(side="right", padx=5)

        self.app.stats_frame = ttk.Frame(f)
        self.app.stats_frame.pack(fill="x", pady=5)

        self.app.chart_notebook = ttk.Notebook(f)
        self.app.chart_notebook.pack(fill="both", expand=True)

        self.app.chart_frames = []
        for title in ("💰 المشتريات عبر الزمن", "🏢 أعلى الموردين", "📦 أكثر الأصناف طلباً",
                       "💎 أغلى الأصناف", "📊 حسابات الموردين", "⏰ الفواتير المستحقة",
                       "🏪 المخزون"):
            cf = ttk.Frame(self.app.chart_notebook)
            self.app.chart_notebook.add(cf, text=title)
            self.app.chart_frames.append(cf)

    def refresh(self):
        """تحديث جميع الإحصائيات والرسوم البيانية بناءً على سجل المشتريات."""
        records = self.app.db.get_purchase_records()
        if not records:
            for w in self.app.stats_frame.winfo_children():
                w.destroy()
            ttk.Label(self.app.stats_frame, text="⚠️ لا توجد بيانات كافية للتحليل.\nقم بإرسال أو تصدير طلبيات أولاً.").pack()
            for cf in self.app.chart_frames:
                for w in cf.winfo_children():
                    w.destroy()
                ttk.Label(cf, text="لا توجد بيانات").pack()
            return

        for w in self.app.stats_frame.winfo_children():
            w.destroy()
        total_spent = sum(r["total_cost"] for r in records if isinstance(r.get("total_cost"), (int, float)))
        total_orders = len(records)
        all_items = []
        for r in records:
            for it in r.get("items", []):
                all_items.append(it)
        unique_items = len(set(it["code"] for it in all_items))
        avg_order = total_spent / total_orders if total_orders else 0

        cards = ttk.Frame(self.app.stats_frame)
        cards.pack()
        for label, val, color in [
            ("💸 إجمالي المشتريات", f"{total_spent:.2f}", "#2d5a8c"),
            ("📋 عدد الطلبيات", str(total_orders), "#1a7a3c"),
            ("📦 أصناف فريدة", str(unique_items), "#8a4a1a"),
            ("📈 متوسط الطلبية", f"{avg_order:.2f}", "#5a3a8c"),
        ]:
            card = tk.Frame(cards, bg=color, width=160, height=70, relief="solid", bd=1)
            card.pack(side="left", padx=4, pady=3)
            card.pack_propagate(False)
            tk.Label(card, text=label, fg="white", bg=color, font=("Segoe UI", 8)).pack(anchor="w", padx=6, pady=(4, 0))
            tk.Label(card, text=val, fg="white", bg=color, font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=6)

        self._draw_chart1(self.app.chart_frames[0], records)
        self._draw_chart2(self.app.chart_frames[1], records)
        self._draw_chart3(self.app.chart_frames[2], records)
        self._draw_chart4(self.app.chart_frames[3], records)
        self._draw_chart5(self.app.chart_frames[4])
        self._draw_chart6(self.app.chart_frames[5])
        self._draw_chart7(self.app.chart_frames[6])

    def _clear_chart(self, parent):
        """إزالة جميع العناصر من الإطار الأب لرسم بياني جديد."""
        for w in parent.winfo_children():
            w.destroy()

    def _draw_chart1(self, parent, records):
        """رسم بياني خطي: المشتريات عبر الزمن (يومياً)."""
        self._clear_chart(parent)
        daily = defaultdict(float)
        dates_sorted = []
        for r in reversed(records):
            day = r["time"][:10]
            daily[day] += r.get("total_cost", 0)
            if day not in dates_sorted:
                dates_sorted.append(day)
        if len(dates_sorted) < 2:
            ttk.Label(parent, text="بيانات غير كافية للرسم البياني").pack()
            return

        fig = Figure(figsize=(6, 3), dpi=80)
        ax = fig.add_subplot(111)
        ax.plot(range(len(dates_sorted)), [daily[d] for d in dates_sorted],
                marker="o", color="#2d5a8c", linewidth=2)
        ax.set_xticks(range(len(dates_sorted)))
        ax.set_xticklabels([d[-5:] for d in dates_sorted], rotation=30, fontsize=7)
        ax.set_ylabel("التكلفة", fontsize=8)
        ax.set_title("المشتريات عبر الزمن", fontsize=10, fontweight="bold")
        ax.grid(True, alpha=0.3)
        fig.tight_layout()
        canvas = FigureCanvasTkAgg(fig, parent)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

    def _draw_chart2(self, parent, records):
        """رسم بياني شريطي أفقي: أعلى 8 موردين من حيث التكلفة."""
        self._clear_chart(parent)
        sup_total = defaultdict(float)
        for r in records:
            sup_total[r.get("supplier", "غير معروف")] += r.get("total_cost", 0)
        if len(sup_total) < 1:
            ttk.Label(parent, text="بيانات غير كافية").pack()
            return
        sorted_sup = sorted(sup_total.items(), key=lambda x: x[1], reverse=True)[:8]
        names, vals = zip(*sorted_sup) if sorted_sup else ([], [])

        fig = Figure(figsize=(6, 3), dpi=80)
        ax = fig.add_subplot(111)
        colors = ["#2d5a8c", "#3a6a9c", "#4a7aac", "#5a8abc", "#6a9acc", "#7aaadc", "#8abae6", "#9acaf0"]
        bars = ax.barh(range(len(names)), vals, color=colors[:len(names)], height=0.6)
        ax.set_yticks(range(len(names)))
        ax.set_yticklabels(names, fontsize=8)
        ax.set_xlabel("التكلفة", fontsize=8)
        ax.set_title("أعلى الموردين تكلفة", fontsize=10, fontweight="bold")
        for i, (_, v) in enumerate(sorted_sup):
            ax.text(v + max(vals) * 0.01, i, f"{v:.0f}", va="center", fontsize=7)
        ax.invert_yaxis()
        fig.tight_layout()
        canvas = FigureCanvasTkAgg(fig, parent)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

    def _draw_chart3(self, parent, records):
        """رسم بياني شريطي عمودي: أكثر 8 أصناف طلباً من حيث الكمية."""
        self._clear_chart(parent)
        item_qty = defaultdict(float)
        item_desc = {}
        for r in records:
            for it in r.get("items", []):
                item_qty[it["code"]] += it.get("qty", 0)
                item_desc[it["code"]] = it.get("desc", it["code"])
        if len(item_qty) < 1:
            ttk.Label(parent, text="بيانات غير كافية").pack()
            return
        sorted_items = sorted(item_qty.items(), key=lambda x: x[1], reverse=True)[:8]
        codes, qtys = zip(*sorted_items)
        labels = [item_desc.get(c, c)[:15] for c in codes]

        fig = Figure(figsize=(6, 3), dpi=80)
        ax = fig.add_subplot(111)
        colors = ["#c0392b", "#e74c3c", "#e67e22", "#f39c12", "#27ae60", "#2ecc71", "#2980b9", "#3498db"]
        ax.bar(range(len(labels)), qtys, color=colors[:len(labels)], width=0.6)
        ax.set_xticks(range(len(labels)))
        ax.set_xticklabels(labels, rotation=30, fontsize=7)
        ax.set_ylabel("الكمية المطلوبة", fontsize=8)
        ax.set_title("أكثر الأصناف طلباً", fontsize=10, fontweight="bold")
        ax.grid(True, alpha=0.3, axis="y")
        fig.tight_layout()
        canvas = FigureCanvasTkAgg(fig, parent)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

    def _draw_chart4(self, parent, records):
        """رسم بياني شريطي أفقي: أغلى 8 أصناف سعراً (متوسط السعر)."""
        self._clear_chart(parent)
        item_prices = defaultdict(list)
        item_desc = {}
        for r in records:
            for it in r.get("items", []):
                if it.get("price", 0) > 0:
                    item_prices[it["code"]].append(it["price"])
                item_desc[it["code"]] = it.get("desc", it["code"])
        if len(item_prices) < 1:
            ttk.Label(parent, text="بيانات غير كافية").pack()
            return
        avg_prices = {c: sum(v) / len(v) for c, v in item_prices.items()}
        sorted_p = sorted(avg_prices.items(), key=lambda x: x[1], reverse=True)[:8]
        codes, prices = zip(*sorted_p)
        labels = [item_desc.get(c, c)[:15] for c in codes]

        fig = Figure(figsize=(6, 3), dpi=80)
        ax = fig.add_subplot(111)
        colors = ["#8e44ad", "#9b59b6", "#a569bd", "#b07cc6", "#c09ad4", "#d0b4e0", "#e0ccec", "#f0e0f5"]
        ax.barh(range(len(labels)), prices, color=colors[:len(labels)], height=0.6)
        ax.set_yticks(range(len(labels)))
        ax.set_yticklabels(labels, fontsize=8)
        ax.set_xlabel("متوسط السعر", fontsize=8)
        ax.set_title("أغلى الأصناف سعراً", fontsize=10, fontweight="bold")
        for i, (_, v) in enumerate(sorted_p):
            ax.text(v + max(prices) * 0.01, i, f"{v:.2f}", va="center", fontsize=7)
        ax.invert_yaxis()
        fig.tight_layout()
        canvas = FigureCanvasTkAgg(fig, parent)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

    def _draw_chart5(self, parent):
        """رسم بياني شريطي مزدوج: حسابات الموردين (إجمالي المشتريات مقابل المدفوع)."""
        self._clear_chart(parent)
        accounts = self.app.db.get_all_accounts_summary()
        if not accounts:
            ttk.Label(parent, text="لا توجد بيانات حسابات بعد.\nقم بتسجيل فواتير في تبويب الفواتير.").pack()
            return

        sup_names = [a["supplier_name"][:12] for a in accounts]
        totals = [a["total_invoiced"] for a in accounts]
        paids = [a["total_paid"] for a in accounts]

        fig = Figure(figsize=(6, 3), dpi=80)
        ax = fig.add_subplot(111)
        x = range(len(sup_names))
        w = 0.35
        bars1 = ax.bar([i - w/2 for i in x], totals, w, label="إجمالي المشتريات", color="#2d5a8c")
        bars2 = ax.bar([i + w/2 for i in x], paids, w, label="المدفوع", color="#27ae60")
        ax.set_xticks(list(x))
        ax.set_xticklabels(sup_names, rotation=25, fontsize=7)
        ax.set_ylabel("المبلغ", fontsize=8)
        ax.set_title("حسابات الموردين", fontsize=10, fontweight="bold")
        ax.legend(fontsize=7)
        fig.tight_layout()
        canvas = FigureCanvasTkAgg(fig, parent)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

    def _draw_chart6(self, parent):
        """رسم بياني شريطي أفقي: الفواتير المستحقة (المتأخرة)."""
        self._clear_chart(parent)
        today = dt_date.today().strftime("%Y-%m-%d")
        overdue = self.app.db.get_overdue_invoices(today)
        if not overdue:
            ttk.Label(parent, text="✅ لا توجد فواتير مستحقة!\nكل الفواتير مسددة أو لم يحن موعد استحقاقها.",
                      font=("Segoe UI", 11)).pack()
            return

        sup_names = []
        balances = []
        for inv in overdue:
            name = inv["supplier_name"][:12]
            if name in sup_names:
                idx = sup_names.index(name)
                balances[idx] += inv["balance"]
            else:
                sup_names.append(name)
                balances.append(inv["balance"])

        fig = Figure(figsize=(6, 3), dpi=80)
        ax = fig.add_subplot(111)
        colors = ["#c0392b", "#e74c3c", "#e67e22", "#f39c12"] * 3
        ax.barh(range(len(sup_names)), balances, color=colors[:len(sup_names)], height=0.6)
        ax.set_yticks(range(len(sup_names)))
        ax.set_yticklabels(sup_names, fontsize=8)
        ax.set_xlabel("المبلغ المستحق", fontsize=8)
        ax.set_title(f"الفواتير المستحقة - {len(overdue)} فاتورة متأخرة", fontsize=10, fontweight="bold")
        for i, v in enumerate(balances):
            ax.text(v + max(balances) * 0.01, i, f"{v:.0f}", va="center", fontsize=7)
        ax.invert_yaxis()
        fig.tight_layout()
        canvas = FigureCanvasTkAgg(fig, parent)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

    def _draw_chart7(self, parent):
        """رسم بياني مزدوج: أعلى 10 أصناف في المخزن (كمية + توزيع القيمة)."""
        self._clear_chart(parent)
        inventory = self.app.db.get_inventory()
        if not inventory:
            ttk.Label(parent, text="لا توجد بيانات مخزون.\nأضف رصيد أول المدة أو استلم طلبية.").pack()
            return
        top10 = sorted(inventory, key=lambda x: x["qty"], reverse=True)[:10]
        if len(top10) < 2:
            ttk.Label(parent, text="بيانات غير كافية للرسم البياني").pack()
            return
        names = [it["desc"][:15] for it in top10]
        qtys = [it["qty"] for it in top10]
        values = [it["qty"] * it.get("avg_price", 0) for it in top10]

        fig = Figure(figsize=(6, 3), dpi=80)
        ax1 = fig.add_subplot(121)
        colors = ["#2d5a8c", "#3a6a9c", "#4a7aac", "#5a8abc", "#6a9acc",
                   "#7aaadc", "#8abae6", "#9acaf0", "#aadaf5", "#baeaff"]
        ax1.barh(range(len(names)), qtys, color=colors[:len(names)], height=0.6)
        ax1.set_yticks(range(len(names)))
        ax1.set_yticklabels(names, fontsize=7)
        ax1.set_xlabel("الكمية", fontsize=8)
        ax1.set_title("أعلى 10 أصناف (بالكمية)", fontsize=9, fontweight="bold")
        ax1.invert_yaxis()

        ax2 = fig.add_subplot(122)
        vals = [it["qty"] * it.get("avg_price", 0) for it in top10]
        ax2.pie(vals, labels=None, autopct="", colors=colors[:len(vals)], startangle=90)
        ax2.set_title("توزيع القيمة", fontsize=9, fontweight="bold")

        fig.tight_layout()
        canvas = FigureCanvasTkAgg(fig, parent)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)
