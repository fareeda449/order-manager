"""
عناصر واجهة مساعدة — قائمة نقر يمين وحقل إكمال تلقائي.
"""
import tkinter as tk
from tkinter import ttk


def add_text_context_menu(widget):
    """إضافة قائمة (قص/نسخ/لصق/تحديد الكل) عند النقر بزر الفأرة الأيمن على حقل نصي."""
    menu = tk.Menu(widget, tearoff=False)
    menu.add_command(label="قص", command=lambda: widget.event_generate("<<Cut>>"))
    menu.add_command(label="نسخ", command=lambda: widget.event_generate("<<Copy>>"))
    menu.add_command(label="لصق", command=lambda: widget.event_generate("<<Paste>>"))
    menu.add_separator()
    menu.add_command(label="تحديد الكل", command=lambda: widget.event_generate("<<SelectAll>>"))
    widget.bind("<Button-3>", lambda e: menu.tk_popup(e.x_root, e.y_root))
    widget.bind("<Control-Key-a>", lambda e: widget.tag_add("sel", "1.0", "end"))


class AutocompletePopup(tk.Frame):
    """حقل إدخال مع قائمة منبثقة للاقتراحات التلقائية أثناء الكتابة."""

    def __init__(self, parent, get_all_items, on_select, width=22):
        super().__init__(parent)
        self.get_all_items = get_all_items
        self.on_select = on_select
        self._filtered = []

        self.var = tk.StringVar()
        self.entry = ttk.Entry(self, textvariable=self.var, width=width)
        self.entry.pack(fill="x", side="top")
        self.entry.bind("<KeyRelease>", self._on_keyrelease)

        self.lb_frame = tk.Frame(self, bd=1, relief="solid")
        self.lb = tk.Listbox(self.lb_frame, height=5, exportselection=False,
                              font=self.entry.cget("font"))
        self.lb.pack(fill="both", expand=True)
        self.lb.bind("<ButtonRelease-1>", self._pick)
        self.lb.bind("<Return>", self._pick)
        self.lb_frame.pack_forget()

    def _show(self, items):
        """عرض القائمة المنبثقة مع العناصر المصفاة."""
        self.lb.delete(0, "end")
        for i in items:
            self.lb.insert("end", i)
        self.lb.selection_clear(0, "end")
        self.lb.selection_set(0)
        self.lb.activate(0)
        self.lb.config(height=min(5, len(items)))
        self.lb_frame.pack(fill="x", side="bottom")

    def _hide(self):
        """إخفاء القائمة المنبثقة."""
        self.lb_frame.pack_forget()

    def _on_keyrelease(self, event):
        """معالجة أحداث لوحة المفاتيح لتصفية القائمة والتنقل فيها."""
        if event.keysym in ("Left", "Right", "Tab"):
            return
        if event.keysym == "Up":
            sel = self.lb.curselection()
            if sel and sel[0] > 0:
                self.lb.selection_clear(0, "end")
                self.lb.selection_set(sel[0] - 1)
                self.lb.activate(sel[0] - 1)
            return
        if event.keysym == "Down":
            sel = self.lb.curselection()
            if self.lb.size() == 0:
                return
            idx = (sel[0] + 1) if sel else 0
            if idx >= self.lb.size():
                idx = 0
            self.lb.selection_clear(0, "end")
            self.lb.selection_set(idx)
            self.lb.activate(idx)
            return
        if event.keysym == "Escape":
            self._hide()
            return
        if event.keysym == "Return":
            self._pick()
            return

        txt = self.var.get().strip()
        if not txt:
            self._hide()
            return
        all_items = sorted(set(self.get_all_items()))
        flt = txt.lower()
        self._filtered = [i for i in all_items if flt in i.lower()]
        if self._filtered:
            self._show(self._filtered)
        else:
            self._hide()

    def _pick(self, event=None):
        """اختيار العنصر المحدد من القائمة وإدراجه في حقل الإدخال."""
        if self.lb.curselection():
            idx = self.lb.curselection()[0]
            if idx < len(self._filtered):
                txt = self._filtered[idx]
                self.var.set(txt)
                self._hide()
                if self.on_select:
                    self.on_select(txt)
        self.entry.focus_set()

    def get(self):
        """إرجاع النص الحالي في حقل الإدخال."""
        return self.var.get()

    def set(self, txt):
        """تعيين النص في حقل الإدخال."""
        self.var.set(txt)

    def focus(self):
        """تركيز المؤشر على حقل الإدخال."""
        self.entry.focus_set()
