import os
import re
from datetime import datetime

import openpyxl
from openpyxl.styles import Font as XFont, Alignment as XAlign, Border as XBorder, Side as XSide, PatternFill as XFill
from openpyxl.drawing.image import Image as XImage


def export_purchase_order(supplier, items, filepath=None, order_date=None, wb=None, logo_path=None):
    if order_date is None:
        order_date = datetime.now().strftime("%Y/%m/%d")

    new_wb = wb is None
    if new_wb:
        wb = openpyxl.Workbook()
        ws = wb.active
    else:
        ws = wb.create_sheet()

    safe_name = re.sub(r'[\\/*?:"<>|]', "_", supplier["name"])
    ws.title = safe_name[:31]
    ws.rtl = True
    ws.sheet_view.rightToLeft = True

    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 1
    ws.page_setup.topMargin = 0.3
    ws.page_setup.bottomMargin = 0.3
    ws.page_setup.leftMargin = 0.25
    ws.page_setup.rightMargin = 0.25

    title_font = XFont(name="Segoe UI", size=12, bold=True, color="FFFFFF")
    header_font = XFont(name="Segoe UI", size=8, bold=True, color="FFFFFF")
    data_font = XFont(name="Segoe UI", size=7)
    bold_font = XFont(name="Segoe UI", size=7, bold=True)
    title_fill = XFill("solid", fgColor="1a3a5c")
    header_fill = XFill("solid", fgColor="2d5a8c")
    alt_fill = XFill("solid", fgColor="e8f0f8")
    thin_border = XBorder(
        left=XSide(style="thin"), right=XSide(style="thin"),
        top=XSide(style="thin"), bottom=XSide(style="thin"),
    )
    center_align = XAlign(horizontal="center", vertical="center")
    wrap_align = XAlign(horizontal="center", vertical="center", wrap_text=True)

    ws.merge_cells("A1:G1")
    c = ws["A1"]
    c.value = "أمر شراء - Purchase Order"
    c.font = title_font
    c.fill = title_fill
    c.alignment = center_align
    ws.row_dimensions[1].height = 24

    ws.merge_cells("A2:C2")
    ws["A2"].value = f"المورد: {supplier['name']}"
    ws["A2"].font = bold_font
    ws.merge_cells("D2:G2")
    ws["D2"].value = f"التاريخ: {order_date}"
    ws["D2"].font = bold_font
    ws["D2"].alignment = XAlign(horizontal="right")
    ws.row_dimensions[2].height = 14

    phone = supplier.get("phone", "")
    ws.merge_cells("A3:C3")
    ws["A3"].value = f"الهاتف: {phone}" if phone else ""
    ws["A3"].font = data_font
    ws.merge_cells("D3:G3")
    ts = datetime.now().strftime("%Y%m%d%H%M%S")
    ws["D3"].value = f"رقم المستند: PO-{supplier['id']}-{ts}"
    ws["D3"].font = data_font
    ws["D3"].alignment = XAlign(horizontal="right")
    ws.row_dimensions[3].height = 14

    if logo_path and os.path.exists(logo_path):
        try:
            img = XImage(logo_path)
            img.width = 100
            img.height = 70
            ws.add_image(img, "F1")
            ws.row_dimensions[1].height = 55
        except:
            pass

    ws.row_dimensions[4].height = 4

    headers_list = ["م", "البيان", "الكمية", "الوحدة", "سعر الوحدة", "الإجمالي", "ملاحظات"]
    cols = ["A", "B", "C", "D", "E", "F", "G"]
    widths = [3.5, 38, 7, 6, 8, 9, 8]
    header_row = 5

    for i, (h, col) in enumerate(zip(headers_list, cols)):
        c = ws[f"{col}{header_row}"]
        c.value = h
        c.font = header_font
        c.fill = header_fill
        c.alignment = wrap_align
        c.border = thin_border
        ws.column_dimensions[col].width = widths[i]
    ws.row_dimensions[header_row].height = 16

    total_qty = 0
    total_cost = 0
    for idx, it in enumerate(items):
        row = header_row + 1 + idx
        ws.row_dimensions[row].height = 13
        q = it.get("qty", 0)
        p = it.get("price", 0)
        t = it.get("total", 0) or (q * p)
        values = [idx + 1, it.get("desc", ""), q, it.get("unit", ""), p, t, ""]
        for i, (v, col) in enumerate(zip(values, cols)):
            c = ws[f"{col}{row}"]
            c.value = v
            c.font = data_font
            c.alignment = center_align
            c.border = thin_border
            if idx % 2 == 1:
                c.fill = alt_fill
        total_qty += q if isinstance(q, (int, float)) else 0
        total_cost += t if isinstance(t, (int, float)) else 0

    summary_row = header_row + 1 + len(items)
    ws.merge_cells(f"A{summary_row}:C{summary_row}")
    ws[f"A{summary_row}"].value = f"الإجمالي: {len(items)} صنف"
    ws[f"A{summary_row}"].font = bold_font
    ws[f"A{summary_row}"].alignment = center_align
    ws[f"A{summary_row}"].border = thin_border

    ws.merge_cells(f"D{summary_row}:E{summary_row}")
    ws[f"D{summary_row}"].value = f"الكمية: {total_qty}"
    ws[f"D{summary_row}"].font = bold_font
    ws[f"D{summary_row}"].alignment = center_align
    ws[f"D{summary_row}"].border = thin_border

    ws.merge_cells(f"F{summary_row}:G{summary_row}")
    ws[f"F{summary_row}"].value = f"الإجمالي: {total_cost:.2f}"
    ws[f"F{summary_row}"].font = bold_font
    ws[f"F{summary_row}"].alignment = center_align
    ws[f"F{summary_row}"].border = thin_border

    ws.row_dimensions[summary_row].height = 16

    footer_row = summary_row + 1
    ws.merge_cells(f"A{footer_row}:G{footer_row}")
    ws[f"A{footer_row}"].value = "نرجو التكرم بتجهيز الطلبية في أقرب وقت - وجزاكم الله خيراً"
    ws[f"A{footer_row}"].font = XFont(name="Segoe UI", size=8, italic=True, color="555555")
    ws[f"A{footer_row}"].alignment = center_align
    ws.row_dimensions[footer_row].height = 16

    if new_wb and filepath:
        wb.save(filepath)
    return filepath if new_wb else wb


def export_all_purchase_orders(orders_map, filepath, order_date=None, logo_path=None):
    if order_date is None:
        order_date = datetime.now().strftime("%Y/%m/%d")
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    for sid, g in orders_map.items():
        export_purchase_order(g["supplier"], g["items"], wb=wb, order_date=order_date, logo_path=logo_path)
    wb.save(filepath)
    return filepath


def try_convert_to_pdf(xlsx_path):
    try:
        import win32com.client
        excel = win32com.client.Dispatch("Excel.Application")
        excel.Visible = False
        pdf_path = xlsx_path.rsplit(".", 1)[0] + ".pdf"
        wb = excel.Workbooks.Open(os.path.abspath(xlsx_path))
        wb.ExportAsFixedFormat(0, os.path.abspath(pdf_path))
        wb.Close(False)
        excel.Quit()
        return pdf_path
    except Exception:
        return None


def save_backup_pdf(supplier, items, backup_dir, order_date=None, logo_path=None):
    if order_date is None:
        order_date = datetime.now().strftime("%Y/%m/%d")
    try:
        os.makedirs(backup_dir, exist_ok=True)
        now = datetime.now()
        safe_name = re.sub(r'[\\/*?:"<>|]', "_", supplier["name"])
        ts = now.strftime("%Y-%m-%d_%H%M%S")
        xlsx_path = os.path.join(backup_dir, f"أمر شراء - {safe_name} - {ts}.xlsx")
        export_purchase_order(supplier, items, xlsx_path, order_date, logo_path=logo_path)
        pdf_path = try_convert_to_pdf(xlsx_path)
        return pdf_path if pdf_path else xlsx_path
    except Exception:
        return None


def save_backup_pdf_all(orders_map, backup_dir, order_date=None, logo_path=None):
    if order_date is None:
        order_date = datetime.now().strftime("%Y/%m/%d")
    try:
        os.makedirs(backup_dir, exist_ok=True)
        now = datetime.now()
        ts = now.strftime("%Y-%m-%d_%H%M%S")
        xlsx_path = os.path.join(backup_dir, f"أوامر شراء - {ts}.xlsx")
        export_all_purchase_orders(orders_map, xlsx_path, order_date, logo_path=logo_path)
        pdf_path = try_convert_to_pdf(xlsx_path)
        return pdf_path if pdf_path else xlsx_path
    except Exception:
        return None
