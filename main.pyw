#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
منظم الطلبيات v3.0
نظام ذكي لتقسيم طلبيات المطاعم والكافيهات على الموردين وإرسال WhatsApp
"""

import os
import sys
import tkinter as tk

from src.app import WizardApp

if __name__ == "__main__":
    root = tk.Tk()
    try:
        base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
        ico = os.path.join(base, "icon.ico")
        if os.path.exists(ico):
            root.iconbitmap(default=ico)
    except:
        pass
    app = WizardApp(root)
    try:
        root.state("zoomed")
    except:
        root.geometry("1100x680")
    root.mainloop()
