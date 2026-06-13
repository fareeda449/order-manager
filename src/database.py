import json
import os
import threading
from datetime import datetime


class Database:
    BATCH_SAVE_THRESHOLD = 10

    def __init__(self, db_path):
        self.path = db_path
        self._lock = threading.Lock()
        self._dirty = False
        self._save_counter = 0
        self._sup_by_id = {}
        self._sup_by_name = {}
        self._item_sup_cache = {}
        self.data = {
            "suppliers": [],
            "item_supplier": {},
            "catalog": {"items": {}, "categories": []},
            "history": [],
            "logo_path": "",
            "last_prices": {},
            "user_whatsapp": "",
            "items": {},
        }
        self._load()
        self._rebuild_indexes()

    def _rebuild_indexes(self):
        self._sup_by_id = {s["id"]: s for s in self.data["suppliers"]}
        self._sup_by_name = {s["name"]: s for s in self.data["suppliers"]}
        self._item_sup_cache = dict(self.data["item_supplier"])

    def _mark_dirty(self):
        self._dirty = True
        self._save_counter += 1
        if self._save_counter >= self.BATCH_SAVE_THRESHOLD:
            self.save()

    def _load(self):
        if os.path.exists(self.path):
            try:
                with open(self.path, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                    for key in ("catalog", "history", "logo_path", "last_prices", "user_whatsapp", "items"):
                        if key not in loaded:
                            loaded[key] = self.data[key]
                    self.data.update(loaded)
            except (json.JSONDecodeError, IOError):
                pass

    def save(self):
        with self._lock:
            if not self._dirty:
                return
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump(self.data, f, ensure_ascii=False, indent=2)
            self._dirty = False
            self._save_counter = 0

    def flush(self):
        self.save()

    def get_suppliers(self):
        return self.data["suppliers"]

    def get_supplier(self, sid):
        return self._sup_by_id.get(sid)

    def get_supplier_by_name(self, name):
        return self._sup_by_name.get(name)

    def add_supplier(self, name, phone="", notes=""):
        sid = max([s["id"] for s in self.data["suppliers"]] or [0]) + 1
        self.data["suppliers"].append({"id": sid, "name": name, "phone": phone, "notes": notes})
        self._sup_by_id[sid] = self.data["suppliers"][-1]
        self._sup_by_name[name] = self.data["suppliers"][-1]
        self._mark_dirty()
        return sid

    def update_supplier(self, sid, name, phone, notes=""):
        s = self._sup_by_id.get(sid)
        if s:
            old_name = s["name"]
            s.update({"name": name, "phone": phone, "notes": notes})
            self._sup_by_name.pop(old_name, None)
            self._sup_by_name[name] = s
            self._mark_dirty()
            return True
        return False

    def delete_supplier(self, sid):
        s = self._sup_by_id.pop(sid, None)
        if s:
            self._sup_by_name.pop(s["name"], None)
            self.data["suppliers"] = [s for s in self.data["suppliers"] if s["id"] != sid]
            self.data["item_supplier"] = {k: v for k, v in self.data["item_supplier"].items() if v != sid}
            self._item_sup_cache = dict(self.data["item_supplier"])
            self._mark_dirty()

    def get_item_supplier(self, code):
        return self._item_sup_cache.get(str(code))

    def set_item_supplier(self, code, sid):
        self.data["item_supplier"][str(code)] = sid
        self._item_sup_cache[str(code)] = sid
        self._mark_dirty()

    def set_item_suppliers_bulk(self, mapping):
        self.data["item_supplier"].update({str(k): v for k, v in mapping.items()})
        self._item_sup_cache.update({str(k): v for k, v in mapping.items()})
        self._mark_dirty()

    def get_supplier_items(self, sid):
        return [c for c, s in self._item_sup_cache.items() if s == sid]

    def get_catalog(self):
        return self.data.get("catalog", {})

    def set_catalog(self, catalog_dict):
        self.data["catalog"] = catalog_dict
        self._mark_dirty()

    def add_history(self, entry):
        entry["time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.data["history"].append(entry)
        self._mark_dirty()

    def get_history(self):
        return list(reversed(self.data["history"]))

    def add_purchase_record(self, supplier_name, items, total_cost):
        record = {
            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "supplier": supplier_name,
            "total_cost": total_cost,
            "items": [
                {
                    "code": it["code"],
                    "desc": it.get("desc", ""),
                    "qty": it.get("qty", 0),
                    "price": it.get("price", 0),
                    "total": it.get("total", 0) or (it.get("qty", 0) * it.get("price", 0)),
                }
                for it in items
            ],
        }
        self.data.setdefault("purchase_records", []).append(record)
        self._mark_dirty()

    def get_purchase_records(self):
        return list(reversed(self.data.get("purchase_records", [])))

    def category_supplier_map(self):
        cat_sup = {}
        catalog = self.data.get("catalog", {}).get("items", {})
        for code, info in catalog.items():
            cat = info.get("category")
            sid = self._item_sup_cache.get(str(code))
            if cat and sid:
                cat_sup[cat] = sid
        return cat_sup

    def get_logo_path(self):
        return self.data.get("logo_path", "")

    def set_logo_path(self, path):
        self.data["logo_path"] = path
        self._mark_dirty()

    def get_user_whatsapp(self):
        return self.data.get("user_whatsapp", "")

    def set_user_whatsapp(self, number):
        self.data["user_whatsapp"] = number
        self._mark_dirty()

    def save_user_whatsapp(self, number):
        self.set_user_whatsapp(number)

    def get_last_price(self, code):
        return self.data.get("last_prices", {}).get(str(code))

    def set_last_price(self, code, price):
        try:
            self.data.setdefault("last_prices", {})[str(code)] = float(price)
        except (ValueError, TypeError):
            pass
        self._mark_dirty()

    def update_last_prices(self, items):
        for it in items:
            p = it.get("price", 0)
            if p:
                self.set_last_price(it["code"], p)

    def set_category_supplier(self, category, sid):
        catalog = self.data.get("catalog", {}).get("items", {})
        count = 0
        batch = {}
        for code, info in catalog.items():
            if info.get("category") == category:
                batch[str(code)] = sid
                count += 1
        if batch:
            self.set_item_suppliers_bulk(batch)
        return count

    # ════════════════════════════════════════════
    #  استلام الطلبيات (Receiving Orders)
    # ════════════════════════════════════════════

    def add_receiving_order(self, supplier_id, supplier_name, items, order_date):
        rid = max([r["id"] for r in self.data.get("receiving_orders", [])] or [0]) + 1
        record = {
            "id": rid,
            "supplier_id": supplier_id,
            "supplier_name": supplier_name,
            "order_date": order_date,
            "status": "pending",
            "received_date": None,
            "items": [
                {
                    "code": it["code"],
                    "desc": it.get("desc", ""),
                    "qty_ordered": it.get("qty", 0),
                    "qty_received": 0,
                    "unit": it.get("unit", ""),
                    "unit_price": it.get("price", 0),
                    "notes": "",
                }
                for it in items
            ],
        }
        self.data.setdefault("receiving_orders", []).append(record)
        self._mark_dirty()
        return rid

    def get_receiving_orders(self, status=None):
        orders = list(reversed(self.data.get("receiving_orders", [])))
        if status:
            orders = [o for o in orders if o["status"] == status]
        return orders

    def get_receiving_order(self, rid):
        for o in self.data.get("receiving_orders", []):
            if o["id"] == rid:
                return o
        return None

    def update_receiving_order(self, rid, item_updates, received_date=None):
        for o in self.data.get("receiving_orders", []):
            if o["id"] != rid:
                continue
            update_map = {u["code"]: u for u in item_updates}
            for it in o["items"]:
                if it["code"] in update_map:
                    u = update_map[it["code"]]
                    it["qty_received"] = u.get("qty_received", it["qty_received"])
                    it["unit_price"] = u.get("unit_price", it["unit_price"])
                    it["notes"] = u.get("notes", it["notes"])
            total_ordered = sum(it["qty_ordered"] for it in o["items"])
            total_received = sum(it["qty_received"] for it in o["items"])
            if total_received >= total_ordered:
                o["status"] = "complete"
            elif total_received > 0:
                o["status"] = "partial"
            else:
                o["status"] = "pending"
            if received_date:
                o["received_date"] = received_date
            elif o["status"] in ("partial", "complete"):
                o["received_date"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            self._mark_dirty()
            return True
        return False

    # ════════════════════════════════════════════
    #  الفواتير (Invoices)
    # ════════════════════════════════════════════

    def add_invoice(self, supplier_id, supplier_name, receiving_ids,
                    invoice_number, invoice_date, due_date, total_amount, notes=""):
        iid = max([inv["id"] for inv in self.data.get("invoices", [])] or [0]) + 1
        invoice = {
            "id": iid,
            "supplier_id": supplier_id,
            "supplier_name": supplier_name,
            "receiving_ids": receiving_ids,
            "invoice_number": invoice_number,
            "invoice_date": invoice_date,
            "due_date": due_date,
            "total_amount": total_amount,
            "paid_amount": 0,
            "balance": total_amount,
            "status": "unpaid",
            "payment_date": None,
            "notes": notes,
        }
        self.data.setdefault("invoices", []).append(invoice)
        self._mark_dirty()
        return iid

    def get_invoices(self, supplier_id=None, status=None):
        invoices = list(reversed(self.data.get("invoices", [])))
        if supplier_id:
            invoices = [inv for inv in invoices if inv["supplier_id"] == supplier_id]
        if status:
            invoices = [inv for inv in invoices if inv["status"] == status]
        return invoices

    def get_invoice(self, iid):
        for inv in self.data.get("invoices", []):
            if inv["id"] == iid:
                return inv
        return None

    def add_payment(self, invoice_id, amount, date, method="نقداً", notes=""):
        pid = max([p["id"] for p in self.data.get("payments", [])] or [0]) + 1
        payment = {
            "id": pid,
            "invoice_id": invoice_id,
            "amount": amount,
            "date": date,
            "method": method,
            "notes": notes,
        }
        self.data.setdefault("payments", []).append(payment)
        for inv in self.data.get("invoices", []):
            if inv["id"] == invoice_id:
                inv["paid_amount"] += amount
                inv["balance"] = inv["total_amount"] - inv["paid_amount"]
                if inv["balance"] <= 0:
                    inv["status"] = "paid"
                    inv["payment_date"] = date
                else:
                    inv["status"] = "partial"
        self._mark_dirty()
        return pid

    def get_payments(self, invoice_id=None):
        payments = list(reversed(self.data.get("payments", [])))
        if invoice_id:
            payments = [p for p in payments if p["invoice_id"] == invoice_id]
        return payments

    def get_supplier_account_summary(self, supplier_id):
        invoices = [inv for inv in self.data.get("invoices", [])
                    if inv["supplier_id"] == supplier_id]
        total_invoiced = sum(inv["total_amount"] for inv in invoices)
        total_paid = sum(inv["paid_amount"] for inv in invoices)
        balance = total_invoiced - total_paid
        return {
            "total_invoiced": total_invoiced,
            "total_paid": total_paid,
            "balance": balance,
            "invoice_count": len(invoices),
        }

    def get_all_accounts_summary(self):
        accounts = {}
        for inv in self.data.get("invoices", []):
            sid = inv["supplier_id"]
            if sid not in accounts:
                accounts[sid] = {
                    "supplier_name": inv["supplier_name"],
                    "total_invoiced": 0,
                    "total_paid": 0,
                    "balance": 0,
                    "invoice_count": 0,
                }
            accounts[sid]["total_invoiced"] += inv["total_amount"]
            accounts[sid]["total_paid"] += inv["paid_amount"]
            accounts[sid]["balance"] += inv["balance"]
            accounts[sid]["invoice_count"] += 1
        return list(accounts.values())

    def get_overdue_invoices(self, as_of_date=None):
        if as_of_date is None:
            from datetime import date as dt_date
            as_of_date = dt_date.today().strftime("%Y-%m-%d")
        overdue = []
        for inv in self.data.get("invoices", []):
            if inv["status"] in ("unpaid", "partial") and inv["due_date"] < as_of_date:
                overdue.append(inv)
        return overdue

    # ════════════════════════════════════════════
    #  المخزن (Inventory)
    # ════════════════════════════════════════════

    def get_inventory(self):
        return list(self.data.setdefault("inventory", {}).values())

    def get_inventory_item(self, code):
        return self.data.setdefault("inventory", {}).get(str(code))

    def get_inventory_movements(self, code, limit=100):
        code = str(code)
        movements = self.data.setdefault("inventory_movements", [])
        filtered = [m for m in movements if m["code"] == code]
        return list(reversed(filtered))[:limit]

    def _add_inv_movement(self, code, qty, mov_type, ref, notes, supplier="", balance=None):
        movements = self.data.setdefault("inventory_movements", [])
        if balance is None:
            inv = self.data.get("inventory", {})
            balance = inv.get(str(code), {}).get("qty", 0)
        mid = max([m["id"] for m in movements] or [0]) + 1
        movements.append({
            "id": mid, "code": str(code),
            "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "type": mov_type, "qty": qty,
            "balance_after": balance, "ref": ref,
            "notes": notes, "supplier": supplier,
        })

    def set_initial_stock(self, code, desc, qty, unit, price=0, category="", supplier=""):
        code = str(code)
        inv = self.data.setdefault("inventory", {})
        if code in inv:
            inv[code]["initial_stock"] += qty
            inv[code]["qty"] += qty
        else:
            inv[code] = {
                "code": code, "desc": desc, "qty": qty, "unit": unit,
                "last_price": price, "avg_price": price,
                "initial_stock": qty, "min_stock": 0,
                "category": category, "supplier_name": supplier,
            }
        balance = inv[code]["qty"]
        self._add_inv_movement(code, qty, "initial", "رصيد أول المدة", "", supplier, balance)
        self._mark_dirty()
        return True

    def receive_to_inventory(self, supplier_name, items, ref=""):
        inv = self.data.setdefault("inventory", {})
        results = []
        for it in items:
            code = str(it["code"])
            qty = it.get("qty_received", 0) or it.get("qty", 0)
            if qty <= 0:
                continue
            price = it.get("unit_price", 0) or it.get("price", 0)
            desc = it.get("desc", "")
            unit = it.get("unit", "")
            if code in inv:
                old_qty = inv[code]["qty"]
                inv[code]["qty"] += qty
                inv[code]["last_price"] = price
                old_val = old_qty * inv[code]["avg_price"]
                new_val = qty * price
                total_qty = old_qty + qty
                inv[code]["avg_price"] = (old_val + new_val) / total_qty if total_qty else price
            else:
                inv[code] = {
                    "code": code, "desc": desc, "qty": qty, "unit": unit,
                    "last_price": price, "avg_price": price,
                    "initial_stock": 0, "min_stock": 0,
                    "category": "", "supplier_name": supplier_name,
                }
            balance = inv[code]["qty"]
            self._add_inv_movement(code, qty, "receive", ref, "", supplier_name, balance)
            results.append({"code": code, "qty": qty, "balance": balance})
        self._mark_dirty()
        return results

    def consume_from_inventory(self, code, qty, notes="", ref=""):
        code = str(code)
        inv = self.data.setdefault("inventory", {})
        if code not in inv:
            return False, "الصنف غير موجود في المخزن"
        if inv[code]["qty"] < qty:
            return False, f"الرصيد غير كافٍ (الموجود: {inv[code]['qty']}, المطلوب: {qty})"
        inv[code]["qty"] -= qty
        balance = inv[code]["qty"]
        self._add_inv_movement(code, -qty, "consume", ref, notes, "", balance)
        self._mark_dirty()
        return True, balance

    def adjust_inventory(self, code, qty, notes=""):
        code = str(code)
        inv = self.data.setdefault("inventory", {})
        if code not in inv:
            return False, "الصنف غير موجود في المخزن"
        inv[code]["qty"] += qty
        if inv[code]["qty"] < 0:
            inv[code]["qty"] = 0
        balance = inv[code]["qty"]
        adj_type = "adjust_inc" if qty > 0 else "adjust_dec"
        self._add_inv_movement(code, qty, adj_type, "تسوية", notes, "", balance)
        self._mark_dirty()
        return True, balance

    def get_inventory_summary(self):
        inv = self.data.setdefault("inventory", {})
        total_items = len(inv)
        total_qty = sum(item["qty"] for item in inv.values())
        total_value = sum(item["qty"] * item.get("avg_price", 0) for item in inv.values())
        return {"total_items": total_items, "total_qty": total_qty, "total_value": total_value}

    def get_low_stock_items(self):
        inv = self.data.setdefault("inventory", {})
        return [item for item in inv.values() if item["qty"] <= item.get("min_stock", 0)]

    def import_inventory_from_excel(self, filepath):
        import openpyxl
        wb = openpyxl.load_workbook(filepath, data_only=True)
        ws = wb.active
        count = 0
        for r in range(2, ws.max_row + 1):
            code = str(ws.cell(r, 1).value or "").strip()
            desc = str(ws.cell(r, 2).value or "").strip()
            qty_v = ws.cell(r, 3).value
            unit = str(ws.cell(r, 4).value or "").strip()
            price_v = ws.cell(r, 5).value
            try:
                qty = float(qty_v) if qty_v else 0
                price = float(price_v) if price_v else 0
            except (ValueError, TypeError):
                continue
            if not code or qty <= 0:
                continue
            self.set_initial_stock(code, desc, qty, unit, price)
            count += 1
        if count:
            self.flush()
        return count
