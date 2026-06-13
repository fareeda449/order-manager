"""
إعدادات مشتركة للتطبيق — مسارات المجلدات والملفات.
"""
import os
import sys

if getattr(sys, 'frozen', False):
    APP_DIR = os.path.dirname(sys.executable)
else:
    APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(APP_DIR, "منظم_الطلبيات_قاعدة_بيانات.json")
BACKUP_DIR = os.path.join(APP_DIR, "منظم_الطلبيات_نسخ_احتياطية")
