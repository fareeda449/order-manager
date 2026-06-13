import openpyxl
from collections import OrderedDict


def parse_order_excel(filepath):
    if filepath.lower().endswith(".xls") and not filepath.lower().endswith(".xlsx"):
        import xlrd
        wb = xlrd.open_workbook(filepath)
        ws = wb.sheet_by_index(0)
        cell = lambda r, c: ws.cell_value(r - 1, c - 1)
        max_row = ws.nrows
        max_col = _get_max_col(ws)
        is_empty_row = lambda r: all(
            cell(r, c) == "" or str(cell(r, c)).strip() == ""
            for c in range(1, min(max_col + 1, 21))
        )
    else:
        wb = openpyxl.load_workbook(filepath, data_only=True)
        ws = wb.active
        cell = lambda r, c: ws.cell(r, c).value
        max_row = ws.max_row or 0
        max_col = _get_max_col(ws)
        is_empty_row = lambda r: all(
            (ws.cell(r, c).value is None or str(ws.cell(r, c).value).strip() == "")
            for c in range(1, min(max_col + 1, 21))
        )

    HEADER_PATTERNS = {
        "code": [
            "code", "item code", "itemcode", "product code", "productcode",
            "رقم", "الكود", "كد", "كود", "الرقم", "رقم الصنف",
            "item #", "item no", "code.", "رقم.",
        ],
        "desc": [
            "description", "desc", "البيان", "الصنف", "اسم", "item name",
            "item", "product", "product name", "الاسم", "اسم الصنف",
            "بيان", "الوصف", "item description",
        ],
        "qty": [
            "qty", "quantity", "الكمية", "الكميه", "req", "req.", "required",
            "الكمية المطلوبة", "الكميه المطلوبه", "required quantity",
            "order", "طلب", "الطلب", "quantity required", "qty required",
            "ordered", "المطلوب", "qty.",
        ],
        "unit": [
            "unit", "units", "الوحدة", "الوحده", "u/m", "uom",
            "unit of measure", "قياس", "و.ق", "unit meas",
        ],
        "price": [
            "price", "unit price", "unitprice", "السعر", "سعر", "سعر الوحدة",
            "سعر الوحده", "unit price.", "cost", "التكلفة",
        ],
        "total": [
            "total", "value", "الاجمالي", "الإجمالي", "المجموع", "total value",
            "total.", "amount", "المبلغ", "القيمة", "total price",
            "total cost", "net", "صافي",
        ],
        "on_hand": [
            "on hand", "onhand", "balance", "المخزون", "الرصيد", "stock",
            "in stock", "current stock", "المتوفر", "المتبقي", "on-hand",
            "store", "المستودع", "bal.", "remain",
        ],
    }

    col_map = {}
    header_row = None
    best_score = 0

    for r in range(1, min(max_row + 1, 100)):
        row_map = {}
        row_score = 0
        for c in range(1, min(max_col + 1, 60)):
            v = str(cell(r, c) or "").strip().lower()
            if not v:
                continue
            for field, keywords in HEADER_PATTERNS.items():
                if field in row_map:
                    continue
                for kw in keywords:
                    kwl = kw.lower()
                    if v == kwl or v.startswith(kwl + " ") or v.startswith(kwl + ".") or v.startswith(kwl + ":") or (" " + kwl + " ") in v:
                        row_map[field] = c
                        row_score += 1
                        break
                if field in row_map:
                    break
        for c in range(1, min(max_col + 1, 60)):
            v = str(cell(r, c) or "").strip().lower()
            if not v:
                continue
            for field, keywords in HEADER_PATTERNS.items():
                if field in row_map:
                    continue
                for kw in keywords:
                    if len(kw) >= 3 and kw.lower() in v:
                        row_map[field] = c
                        row_score += 1
                        break
                if field in row_map:
                    break
        if row_score >= 2 and row_score > best_score:
            col_map = dict(row_map)
            best_score = row_score
            header_row = r

    if not col_map or len(col_map) < 3:
        content_map = _infer_columns_by_content(ws, cell, max_row, max_col, header_row, is_empty_row, col_map or None)
        if content_map:
            for field, col in content_map.items():
                if field not in col_map:
                    col_map[field] = col

    if not col_map:
        col_map = {"code": 1, "desc": 4, "qty": 22, "unit": 26, "price": 33, "total": 39, "on_hand": 9}

    def _calibrate():
        start = (header_row or 1) + 1
        for r in range(start, min(start + 50, max_row + 1)):
            if is_empty_row(r):
                continue
            cv = cell(r, col_map.get("code", 1))
            if not cv:
                continue
            raw = str(cv).strip().replace(",", "").replace(".0", "")
            try:
                float(raw)
                if len(raw) < 3:
                    continue
            except:
                continue
            qc = col_map.get("qty", 22)
            if qc and qc <= max_col:
                qv = cell(r, qc)
                try:
                    qv = float(str(qv or 0).replace(",", ""))
                except:
                    qv = 0
                if qv == 0:
                    if qc + 1 <= max_col:
                        qv2 = cell(r, qc + 1)
                        try:
                            qv2 = float(str(qv2 or 0).replace(",", ""))
                        except:
                            qv2 = 0
                        if qv2 > 0:
                            col_map["qty"] = qc + 1
                    if col_map.get("qty") == qc and qc > 1:
                        qv2 = cell(r, qc - 1)
                        try:
                            qv2 = float(str(qv2 or 0).replace(",", ""))
                        except:
                            qv2 = 0
                        if qv2 > 0:
                            col_map["qty"] = qc - 1
            uc = col_map.get("unit", 26)
            if uc and uc <= max_col:
                uv = str(cell(r, uc) or "").strip()
                if not uv and uc + 1 <= max_col:
                    uv2 = str(cell(r, uc + 1) or "").strip()
                    if uv2:
                        col_map["unit"] = uc + 1
            nr = r + 1
            if nr <= max_row:
                if qc and col_map.get("qty") == qc:
                    pass
                if uc and col_map.get("unit") == uc:
                    nuv = str(cell(nr, uc) or "").strip()
                    if not nuv and uc + 1 <= max_col:
                        nuv2 = str(cell(nr, uc + 1) or "").strip()
                        if nuv2:
                            col_map["unit"] = uc + 1
            break

    _calibrate()

    items = []
    r = (header_row or 1) + 1
    while r <= max_row:
        if is_empty_row(r):
            r += 1
            continue
        code_val = cell(r, col_map.get("code", 1))
        raw = str(code_val or "").strip().replace(",", "").replace(".0", "")
        try:
            float(raw)
            if len(raw) < 3:
                r += 1
                continue
        except:
            r += 1
            continue

        desc = str(cell(r, col_map.get("desc", 4)) or "").strip()
        on_hand = _to_num(cell(r, col_map.get("on_hand", 9)))
        same_qty = _to_num(cell(r, col_map.get("qty", 22)))
        same_unit = str(cell(r, col_map.get("unit", 26)) or "").strip()
        price = _to_num(cell(r, col_map.get("price", 33)))
        total = _to_num(cell(r, col_map.get("total", 39)))

        if same_qty == 0 and not same_unit:
            nr = r + 1
            if nr <= max_row and not is_empty_row(nr):
                ncode = cell(nr, col_map.get("code", 1))
                raw_n = str(ncode or "").strip().replace(",", "").replace(".0", "")
                try:
                    float(raw_n)
                    is_next_code = len(raw_n) >= 3
                except:
                    is_next_code = False
                if not is_next_code:
                    same_qty = _to_num(cell(nr, col_map.get("qty", 22)))
                    same_unit = str(cell(nr, col_map.get("unit", 26)) or "").strip()
                    price = _to_num(cell(nr, col_map.get("price", 33)))
                    total = _to_num(cell(nr, col_map.get("total", 39)))
                    r = nr + 1

        items.append({
            "code": raw, "desc": desc, "qty": same_qty,
            "unit": same_unit, "price": price, "total": total, "on_hand": on_hand,
        })
        r += 1

    return items


def _to_num(v):
    try:
        return float(str(v or 0).replace(",", ""))
    except:
        return 0


def _get_max_col(ws):
    if hasattr(ws, 'ncols'):
        return ws.ncols
    try:
        mc = ws.max_column
        return mc if mc and mc > 0 else 50
    except:
        return 50


def _infer_columns_by_content(ws, cell, max_row, max_col, header_row, is_empty_row, existing_map=None):
    if existing_map is None:
        existing_map = {}
    data_start = (header_row or 1) + 1 if header_row else 1
    samples = []
    for r in range(data_start, min(data_start + 150, max_row + 1)):
        if is_empty_row(r):
            continue
        row_data = {}
        for c in range(1, min(max_col + 1, 40)):
            v = cell(r, c)
            if v is not None:
                row_data[c] = v
        if row_data:
            samples.append(row_data)
    if len(samples) < 2:
        return dict(existing_map)

    scores = {f: {} for f in ["code", "desc", "qty", "unit", "price", "total", "on_hand"]}
    for c in range(1, min(max_col + 1, 40)):
        values = [s.get(c) for s in samples if s.get(c) is not None]
        if not values:
            continue
        str_vals = [str(v).strip() for v in values]
        num_vals = []
        for v in values:
            try:
                num_vals.append(float(str(v).replace(",", "").replace(" ", "")))
            except:
                pass
        if not num_vals and all(len(s) == 0 for s in str_vals):
            continue

        if num_vals:
            int_vals = [int(n) for n in num_vals if n == int(n) and 100 <= n <= 999999]
            if len(int_vals) >= max(3, len(values) * 0.4):
                scores["code"][c] = len(int_vals)

            qty_vals = [int(n) for n in num_vals if n == int(n) and 1 <= n <= 999]
            if qty_vals and len(qty_vals) >= max(3, len(values) * 0.4):
                scores["qty"][c] = len(qty_vals)

            dec_vals = [n for n in num_vals if n != int(n) and n < 10000]
            if len(dec_vals) >= max(2, len(values) * 0.2) and all(n < 10000 for n in num_vals):
                scores["price"][c] = len(dec_vals)

            total_vals = [n for n in num_vals if n >= 100]
            if total_vals and len(total_vals) >= max(2, len(values) * 0.3):
                scores["total"][c] = len(total_vals)

            oh_vals = [int(n) for n in num_vals if n == int(n)]
            if oh_vals and len(oh_vals) >= max(3, len(values) * 0.4):
                scores["on_hand"][c] = len(oh_vals)

        text_vals = [s for s in str_vals if any(c.isalpha() for c in s) and len(s) >= 4]
        if len(text_vals) >= max(3, len(values) * 0.4):
            scores["desc"][c] = len(text_vals)

        unit_kw = {"kg", "g", "pcs", "box", "pack", "l", "ml", "carton", "tin", "can",
                   "kgs", "gm", "unit", "dozen", "roll", "bag", "piece", "pc",
                   "كجم", "جم", "قطعة", "كرتون", "كيس", "زجاجة", "علبة", "حبة",
                   "ربطة", "صفيحة", "لتر", "مليلتر", "جرام", "كيلو", "عدد", "حبه"}
        unit_vals = [s for s in str_vals if len(s) <= 12 and any(
            kw in s.lower() for kw in unit_kw
        )]
        if unit_vals and len(unit_vals) >= max(2, len(values) * 0.25):
            scores["unit"][c] = len(unit_vals)

    result = dict(existing_map)
    used = set(result.values())
    for field in ["code", "desc", "qty", "unit", "price", "total", "on_hand"]:
        if field in result:
            continue
        cols = {k: v for k, v in scores.get(field, {}).items() if k not in used}
        if cols:
            best = max(cols, key=cols.get)
            result[field] = best
            used.add(best)
    return result


def import_catalog_file(path):
    items = []
    cats = OrderedDict()
    current = "عام"

    if path.lower().endswith(".xls"):
        import xlrd
        wb = xlrd.open_workbook(path)
        ws = wb.sheet_by_index(0)
        for r in range(ws.nrows):
            c1 = str(ws.cell_value(r, 0)).strip()
            c3 = str(ws.cell_value(r, 2)).strip()
            c8 = str(ws.cell_value(r, 7)).strip()
            if c1 and c1 not in ["0.0", ""]:
                cc = c3.replace(".0", "")
                if not (cc.isdigit() and len(cc) >= 3):
                    if c1 not in ["Store Room Items List", "Summary", "Total Value"] and "Page" not in c1 and "www." not in c1:
                        current = c1
                    continue
            code = c3.replace(".0", "")
            if code.isdigit() and len(code) >= 3 and c8:
                items.append((current, code, c8))
                if current not in cats:
                    cats[current] = []
                cats[current].append((code, c8))
    else:
        wb = openpyxl.load_workbook(path)
        ws = wb.active
        for r in range(1, ws.max_row + 1):
            c1 = str(ws.cell(r, 1).value or "").strip()
            c3 = str(ws.cell(r, 3).value or "").strip()
            c8 = str(ws.cell(r, 8).value or "").strip()
            if c1 and c1 != "0.0":
                cc = c3.replace(".0", "")
                if not (cc.isdigit() and len(cc) >= 3):
                    if c1 not in ["Store Room Items List", "Summary", "Total Value"] and "Page" not in c1 and "www." not in c1:
                        current = c1
                    continue
            code = c3.replace(".0", "")
            if code.isdigit() and len(code) >= 3 and c8:
                items.append((current, code, c8))
                if current not in cats:
                    cats[current] = []
                cats[current].append((code, c8))
    return items, cats
