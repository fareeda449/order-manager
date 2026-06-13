# 📦 منظم الطلبيات v3.0

تطبيق سطح مكتب (Windows) وأندرويد لإدارة طلبيات الشراء، الموردين، المخزون، والفواتير.

## المميزات

- **إدارة الموردين**: إضافة، تعديل، حذف الموردين وربطهم بالأصناف.
- **معالجة كشوف الطلبيات**: تحميل ملف Excel، ربط الأصناف بالموردين يدوياً أو تلقائياً.
- **مراجعة وإرسال**: مراجعة الطلبيات المجمعة لكل مورد، إرسال عبر واتساب، تصدير PDF.
- **واتساب الموردين**: إرسال رسائل واتساب للموردين بشكل فردي أو جماعي مع حفظ الرقم الشخصي.
- **السجل**: سجل كامل للإرسال والمشتريات.
- **التحليلات**: تحليلات المشتريات (إجمالي، متوسط، أعلى الموردين).
- **الاستلام**: متابعة استلام الطلبيات (معلق/جزئي/مكتمل).
- **الفواتير**: إدارة الفواتير والمدفوعات مع تتبع المستحقات.
- **المخزن**: إدارة المخزون (إضافة، صرف، تسوية) مع جرد إجمالي.

## هيكل المشروع

```
منظم الطلبيات/
├── main.pyw                    # مدخل التطبيق (ويندوز)
├── src/
│   ├── app.py                  # التطبيق الرئيسي (WizardApp)
│   ├── config.py               # الثوابت (APP_DIR, DB_PATH, BACKUP_DIR)
│   ├── database.py             # قاعدة البيانات (JSON)
│   ├── excel_parser.py         # تحليل ملفات Excel
│   ├── pdf_export.py           # تصدير PDF
│   ├── whatsapp_sender.py      # إرسال واتساب
│   ├── utils/
│   │   ├── __init__.py
│   │   └── widgets.py          # أدوات مشتركة (AutocompletePopup...)
│   └── tabs/
│       ├── __init__.py
│       ├── base_tab.py         # الكلاس الأساسي للتبويبات
│       ├── database_tab.py     # تبويب 1: قاعدة البيانات
│       ├── order_processing_tab.py  # تبويب 2: معالجة الطلبية
│       ├── review_tab.py       # تبويب 3: مراجعة وإرسال
│       ├── history_tab.py      # تبويب 4: السجل
│       ├── analytics_tab.py    # تبويب 5: التحليلات
│       ├── entry_tab.py        # تبويب 7: الإدخال اليدوي
│       ├── supplier_wa_tab.py  # تبويب 8: واتساب الموردين
│       ├── receiving_tab.py    # تبويب 9: الاستلام
│       ├── invoices_tab.py     # تبويب 10: الفواتير
│       └── inventory_tab.py    # تبويب 11: المخزن
├── kivy_app/
│   ├── main.py                 # مدخل تطبيق أندرويد (Kivy)
│   ├── app.py                  # OrderApp (Kivy)
│   ├── arabic_utils.py         # أدوات تشكيل العربية (ALabel, AButton, AInput)
│   ├── buildozer.spec          # إعدادات بناء APK
│   ├── requirements.txt        # متطلبات Kivy
│   └── screens/
│       ├── home.py             # الشاشة الرئيسية
│       ├── suppliers.py        # إدارة الموردين
│       ├── orders.py           # معالجة طلبية + مراجعة + استلام
│       ├── whatsapp.py         # واتساب الموردين
│       ├── finance.py          # السجل + التحليلات + الفواتير
│       └── inventory.py        # المخزن
├── requirements.txt            # متطلبات ويندوز
└── README.md
```

## متطلبات التشغيل (ويندوز)

- Python 3.10+
- المكتبات: `pip install -r requirements.txt`

```
# requirements.txt محتويات
sv-ttk
openpyxl
xlrd
matplotlib
pyperclip
pillow
arabic-reshaper
python-bidi
selenium
```

## تشغيل نسخة ويندوز

```
python main.pyw
```

أو بناء نسخة محمولة (EXE):

```
pyinstaller --onefile --windowed --icon=icon.ico --add-data "src;src" --add-data "kivy_app;kivy_app" --hidden-import sv_ttk --name "منظم الطلبيات" main.pyw
```

## تشغيل نسخة أندرويد (Kivy)

```
cd kivy_app
python main.py
```

### بناء APK (يتطلب WSL/Linux مع buildozer)

```bash
cd kivy_app
buildozer android debug
```

## ترقيم التبويبات

| الرقم | التبويب | الملف |
|-------|---------|-------|
| 1 | قاعدة البيانات | `database_tab.py` |
| 2 | معالجة الطلبية | `order_processing_tab.py` |
| 3 | مراجعة وإرسال | `review_tab.py` |
| 4 | السجل | `history_tab.py` |
| 5 | التحليلات | `analytics_tab.py` |
| 6 | *(محذوف — مكرر)* | — |
| 7 | الإدخال اليدوي | `entry_tab.py` |
| 8 | واتساب الموردين | `supplier_wa_tab.py` |
| 9 | الاستلام | `receiving_tab.py` |
| 10 | الفواتير | `invoices_tab.py` |
| 11 | المخزن | `inventory_tab.py` |

## الترخيص

MIT
