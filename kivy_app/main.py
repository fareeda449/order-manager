#!/usr/bin/env python3
"""
منظم الطلبيات v3.0 — نسخة Android (Kivy)
مدخل التطبيق
"""
import os, sys

_kivy_dir = os.path.dirname(os.path.abspath(__file__))
_src_dir = os.path.join(_kivy_dir, "src")
_project_root = os.path.dirname(_kivy_dir)
# في التطوير: نضيف مجلد المشروع الأب (حيث توجد src/)
if os.path.isdir(os.path.join(_project_root, "src")):
    if _project_root not in sys.path:
        sys.path.insert(0, _project_root)
# في APK: src/ منسوخة ضمن kivy_app/
if os.path.isdir(_src_dir) and _src_dir not in sys.path:
    sys.path.insert(0, _src_dir)

if __name__ == "__main__":
    from app import OrderApp
    OrderApp().run()