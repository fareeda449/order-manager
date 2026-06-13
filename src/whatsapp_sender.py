import os
import re
import time
import socket
import webbrowser
import urllib.parse
import tkinter as tk
from tkinter import ttk, messagebox


def format_message(supplier_name, items, date_str):
    lines = [
        "╔══════════════════════════════════════╗",
        "║           📄  أمر شراء             ║",
        "╚══════════════════════════════════════╝",
        "",
        f"  🏢 المورد: {supplier_name}",
        f"  📅 التاريخ: {date_str}",
        f"  🔢 عدد الأصناف: {len(items)}",
        "",
        "═" * 50,
        f"  {'البيان':<22}{'الكمية':<8}{'الوحدة':<6}{'سعر الوحدة':<10}{'الإجمالي':<10}",
        "─" * 50,
    ]
    total_sum = 0
    for it in items:
        q = it.get("qty", 0)
        p = it.get("price", 0)
        t = it.get("total", 0) or (q * p)
        total_sum += t
        desc = it.get("desc", "")[:22]
        unit = it.get("unit", "")
        lines.append(f"  {desc:<22}{str(q):<8}{unit:<6}{str(p):<10}{str(t):<10}")
    lines += [
        "─" * 50,
        f"  {'':<30}{'المبلغ الإجمالي:':<12}{total_sum:<8.2f}",
        "═" * 50,
        "",
        "  يرجى التكرم بتجهيز الطلبية في أقرب وقت،",
        "  وجزاكم الله خيراً.",
        "",
        "  {المشتريات}",
    ]
    return "\n".join(lines)


def clean_phone(phone):
    phone = re.sub(r"\D", "", str(phone))
    if phone.startswith("00"):
        phone = phone[2:]
    if len(phone) == 11 and phone.startswith("01"):
        return "20" + phone
    elif len(phone) == 10 and phone.startswith("1"):
        return "20" + phone
    elif len(phone) == 12 and phone.startswith("201"):
        return phone
    if phone.startswith("0"):
        phone = phone.lstrip("0")
    return phone


def copy_to_clipboard(text):
    try:
        import pyperclip
        pyperclip.copy(text)
        return True
    except Exception:
        try:
            temp = tk.Tk()
            temp.withdraw()
            temp.clipboard_clear()
            temp.clipboard_append(text)
            temp.destroy()
            return True
        except Exception:
            return False


WHATSAPP_PROFILE = os.path.join(
    os.environ.get("APPDATA", os.environ.get("LOCALAPPDATA", "")),
    "OrderManagerWA", "ChromeProfile",
)


def _get_chrome_path():
    try:
        import winreg
        for key in [
            r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\chrome.exe",
            r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\App Paths\chrome.exe",
        ]:
            try:
                with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key) as k:
                    return winreg.QueryValue(k, None)
            except:
                pass
    except:
        pass
    for p in [
        os.environ.get("LOCALAPPDATA", "") + r"\Google\Chrome\Application\chrome.exe",
        os.environ.get("ProgramFiles(x86)", "") + r"\Google\Chrome\Application\chrome.exe",
        os.environ.get("ProgramFiles", "") + r"\Google\Chrome\Application\chrome.exe",
    ]:
        if os.path.isfile(p):
            return p
    return "chrome"


def is_port_open(ip="127.0.0.1", port=9222):
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(0.5)
            s.connect((ip, port))
            return True
    except:
        return False


def _cleanup_orphaned_chrome():
    try:
        import subprocess
        result = subprocess.run(
            ["wmic", "process", "where", f'name="chrome.exe"', "get", "processid,commandline", "/format:csv"],
            capture_output=True, text=True, timeout=5
        )
        for line in result.stdout.splitlines():
            if WHATSAPP_PROFILE.replace("/", "\\").lower() in line.lower():
                parts = line.split(",")
                if len(parts) >= 2:
                    try:
                        pid = int(parts[-2] if parts[-2].strip().isdigit() else parts[-1].strip())
                        os.kill(pid, 9)
                    except:
                        pass
    except:
        pass


def _create_driver(options):
    try:
        from selenium import webdriver
        return webdriver.Chrome(options=options)
    except Exception as e1:
        try:
            from webdriver_manager.chrome import ChromeDriverManager
            from selenium.webdriver.chrome.service import Service
            service = Service(ChromeDriverManager().install())
            from selenium import webdriver
            return webdriver.Chrome(service=service, options=options)
        except Exception as e2:
            print(f"تعذر تشغيل WebDriver لـ Chrome. خطأ 1: {e1}، خطأ 2: {e2}")
            return None


def _find_send_button(driver):
    from selenium.webdriver.common.by import By
    for xpath in [
        '//button[@data-testid="compose-btn-send"]',
        '//span[@data-icon="send"]/ancestor::button',
        '//button[@aria-label="إرسال" or @aria-label="Send" or @aria-label="ارسال"]',
        '//span[@data-testid="send"]/ancestor::button'
    ]:
        try:
            el = driver.find_element(By.XPATH, xpath)
            if el.is_displayed() and el.is_enabled():
                return el
        except:
            pass
    return None


def _is_qr_shown(driver):
    from selenium.webdriver.common.by import By
    for xpath in [
        '//canvas[@aria-label="Scan me!"]',
        '//*[contains(@data-testid, "qrcode")]',
        '//div[contains(@aria-label, "QR") or contains(@aria-label, "qrcode")]'
    ]:
        try:
            driver.find_element(By.XPATH, xpath)
            return True
        except:
            pass
    return False


def _is_logged_in(driver):
    from selenium.webdriver.common.by import By
    for xpath in [
        '//div[@contenteditable="true"]',
        '//*[contains(@data-testid, "chat-list")]',
        '//button[@aria-label="New chat" or @title="New chat"]',
        '//div[contains(@id, "pane-side")]'
    ]:
        try:
            driver.find_element(By.XPATH, xpath)
            return True
        except:
            pass
    return False


def _is_invalid_number(driver):
    from selenium.webdriver.common.by import By
    for xpath in [
        '//*[contains(text(), "Phone number shared via url is invalid")]',
        '//*[contains(text(), "رقم الهاتف غير صالح")]',
        '//*[contains(text(), "invalid")]',
        '//button//span[text()="OK" or text()="موافق" or text()="Close"]'
    ]:
        try:
            driver.find_element(By.XPATH, xpath)
            return True
        except:
            pass
    return False


def _auto_heal_textbox(driver, message):
    from selenium.webdriver.common.by import By
    from selenium.webdriver.common.keys import Keys
    try:
        textbox_xpath = '//div[@contenteditable="true"][@role="textbox"] | //div[contains(@class, "copyable-text")][@contenteditable="true"]'
        textbox = driver.find_element(By.XPATH, textbox_xpath)
        if not textbox.text.strip():
            copy_to_clipboard(message)
            textbox.click()
            time.sleep(0.3)
            textbox.send_keys(Keys.CONTROL + "a")
            time.sleep(0.1)
            textbox.send_keys(Keys.CONTROL + "v")
            time.sleep(0.5)
    except:
        pass


def _wait_for_send_button(driver, timeout=40, auto_heal_msg=None):
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC

    start = time.time()
    while time.time() - start < timeout:
        try:
            _ = driver.current_url
        except Exception:
            return None

        if _is_invalid_number(driver):
            return "INVALID"

        send_btn = _find_send_button(driver)
        if send_btn:
            return send_btn

        elapsed = time.time() - start
        if auto_heal_msg and elapsed > 8:
            _auto_heal_textbox(driver, auto_heal_msg)

        if elapsed >= 14:
            try:
                from selenium.webdriver.common.keys import Keys
                active_el = driver.switch_to.active_element
                if active_el and active_el.get_attribute("contenteditable") == "true":
                    active_el.send_keys(Keys.ENTER)
                    time.sleep(0.5)
                    try:
                        WebDriverWait(driver, 5).until_not(
                            EC.presence_of_element_located((By.XPATH, '//span[@data-icon="msg-time"]'))
                        )
                    except:
                        pass
                    time.sleep(2)
                    return "ENTER_SENT"
            except:
                pass

        time.sleep(0.5)
    return None


def send_wa_via_selenium(phone, message, parent_window=None):
    try:
        from selenium import webdriver
        from selenium.webdriver.common.by import By
        from selenium.webdriver.common.keys import Keys
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC
        from selenium.webdriver.chrome.options import Options
    except ImportError:
        return None

    phone = clean_phone(phone)
    encoded = urllib.parse.quote(message)
    wa_url = f"https://web.whatsapp.com/send?phone={phone}&text={encoded}"

    options = Options()
    is_debugger = is_port_open("127.0.0.1", 9222)

    if is_debugger:
        options.add_experimental_option("debuggerAddress", "127.0.0.1:9222")
    else:
        options.add_argument(f"--user-data-dir={WHATSAPP_PROFILE}")
        options.add_argument("--no-first-run")
        options.add_argument("--no-default-browser-check")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_argument("--disable-gpu")

    _cleanup_orphaned_chrome()

    driver = _create_driver(options)
    if not driver:
        return None

    original_handle = None
    if is_debugger:
        try:
            original_handle = driver.current_window_handle
            driver.execute_script("window.open('about:blank', '_blank');")
            driver.switch_to.window(driver.window_handles[-1])
        except Exception as e:
            print("فشل فتح لسان تبويب جديد في جلسة التصحيح:", e)

    try:
        driver.get(wa_url)
        if not is_debugger:
            driver.maximize_window()

        qr_notified = [False]

        for attempt in range(60):
            time.sleep(0.5)
            try:
                _ = driver.current_url
            except Exception:
                return False

            if not qr_notified[0] and _is_qr_shown(driver):
                qr_notified[0] = True
                if parent_window:
                    parent_window.after(0, lambda: messagebox.showinfo(
                        "واتساب ويب",
                        "📱 قم بمسح رمز QR الذي ظهر في شاشة Chrome\n"
                        "افتح واتساب على هاتفك ← الأجهزة المرتبطة ← ربط جهاز\n"
                        "ثم امسح الرمز الظاهر على الشاشة\n\n"
                        "سيتم الإرسال تلقائياً بعد الربط"
                    ))

            current_url = driver.current_url.lower()
            if "send?phone" not in current_url and "web.whatsapp.com" not in current_url:
                continue

            result = _wait_for_send_button(driver, timeout=40, auto_heal_msg=message)
            if result is None:
                continue

            if result == "INVALID":
                break

            if result == "ENTER_SENT":
                try:
                    WebDriverWait(driver, 5).until_not(
                        EC.presence_of_element_located((By.XPATH, '//span[@data-icon="msg-time"]'))
                    )
                except:
                    pass
                time.sleep(2)
                break

            try:
                result.click()
            except:
                pass
            try:
                WebDriverWait(driver, 5).until_not(
                    EC.presence_of_element_located((By.XPATH, '//span[@data-icon="msg-time"]'))
                )
            except:
                pass
            time.sleep(2)
            break
        else:
            pass

        try:
            if is_debugger:
                driver.close()
                if original_handle and original_handle in driver.window_handles:
                    driver.switch_to.window(original_handle)
            else:
                driver.quit()
        except:
            pass

        return True

    except Exception as e:
        print("حدث خطأ في Selenium أثناء الإرسال:", e)
        try:
            if is_debugger:
                driver.close()
                if original_handle and original_handle in driver.window_handles:
                    driver.switch_to.window(original_handle)
            else:
                driver.quit()
        except:
            pass
        return False


def send_bulk_wa_via_selenium(orders_list, callback=None, parent_window=None):
    try:
        from selenium import webdriver
        from selenium.webdriver.common.by import By
        from selenium.webdriver.common.keys import Keys
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC
        from selenium.webdriver.chrome.options import Options
    except ImportError:
        if callback:
            callback("ERROR_SELENIUM_MISSING")
        return False

    options = Options()
    is_debugger = is_port_open("127.0.0.1", 9222)

    if is_debugger:
        options.add_experimental_option("debuggerAddress", "127.0.0.1:9222")
    else:
        options.add_argument(f"--user-data-dir={WHATSAPP_PROFILE}")
        options.add_argument("--no-first-run")
        options.add_argument("--no-default-browser-check")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_argument("--disable-gpu")

    _cleanup_orphaned_chrome()

    driver = _create_driver(options)
    if not driver:
        if callback:
            callback("ERROR_CHROME_START_FAILED")
        return False

    original_handle = None
    if is_debugger:
        try:
            original_handle = driver.current_window_handle
            driver.execute_script("window.open('about:blank', '_blank');")
            driver.switch_to.window(driver.window_handles[-1])
        except Exception as e:
            print("فشل فتح لسان تبويب للتصحيح في الإرسال الجماعي:", e)

    try:
        if not is_debugger:
            driver.maximize_window()

        if callback:
            callback("🔄 جاري تهيئة واتساب ويب... يرجى الانتظار")

        driver.get("https://web.whatsapp.com/")

        logged_in = False
        qr_notified = False

        for attempt in range(60):
            time.sleep(0.5)
            try:
                _ = driver.current_url
            except Exception:
                if callback:
                    callback("❌ تم إغلاق المتصفح من قبل المستخدم")
                return False

            if not qr_notified and _is_qr_shown(driver):
                qr_notified = True
                if callback:
                    callback("📱 يرجى مسح رمز QR في Chrome لتسجيل الدخول...")
                if parent_window:
                    parent_window.after(0, lambda: messagebox.showinfo(
                        "واتساب ويب",
                        "📱 قم بمسح رمز QR الذي ظهر في شاشة Chrome\n"
                        "افتح واتساب على هاتفك ← الأجهزة المرتبطة ← ربط جهاز\n"
                        "ثم امسح الرمز الظاهر على الشاشة.\n\n"
                        "سيبدأ الإرسال التلقائي للطلبيات فور تسجيل الدخول."
                    ))

            if _is_logged_in(driver):
                logged_in = True
                break

        if not logged_in:
            if callback:
                callback("❌ انتهت مهلة تسجيل الدخول")
            try:
                if is_debugger:
                    driver.close()
                    if original_handle and original_handle in driver.window_handles:
                        driver.switch_to.window(original_handle)
                else:
                    driver.quit()
            except:
                pass
            return False

        success_count = 0
        total_count = len(orders_list)

        for idx, ord_data in enumerate(orders_list):
            phone = clean_phone(ord_data["phone"])
            msg = ord_data["message"]
            sname = ord_data.get("supplier_name", f"المورد {idx+1}")

            if callback:
                callback(f"⏳ جاري إرسال الطلبية ({idx+1}/{total_count}) إلى: {sname}...")

            encoded = urllib.parse.quote(msg)
            wa_url = f"https://web.whatsapp.com/send?phone={phone}&text={encoded}"

            try:
                driver.get(wa_url)
            except Exception:
                if callback:
                    callback("❌ تم إغلاق المتصفح أثناء الإرسال")
                return False

            result = _wait_for_send_button(driver, timeout=30, auto_heal_msg=msg)
            if result is None:
                if callback:
                    callback(f"❌ فشل إرسال الطلبية لـ {sname} (تجاوز الوقت)")
                time.sleep(1)
                continue

            if result == "INVALID":
                if callback:
                    callback(f"⚠️ الرقم {phone} الخاص بـ {sname} غير صحيح! تم تخطيه.")
                try:
                    btn = driver.find_element(By.XPATH, '//button[span[text()="OK" or text()="موافق" or text()="Close"]]')
                    btn.click()
                except:
                    pass
                time.sleep(2)
                continue

            if result == "ENTER_SENT":
                sent = True
                success_count += 1
                if callback:
                    callback(f"SENT_SUCCESS:{idx}")
                time.sleep(3)
                continue

            try:
                result.click()
                try:
                    WebDriverWait(driver, 5).until_not(
                        EC.presence_of_element_located((By.XPATH, '//span[@data-icon="msg-time"]'))
                    )
                except:
                    pass
                sent = True
                success_count += 1
                if callback:
                    callback(f"SENT_SUCCESS:{idx}")
                time.sleep(3)
            except:
                if callback:
                    callback(f"❌ فشل النقر على زر الإرسال لـ {sname}")

        if callback:
            callback(f"SUCCESS_COMPLETED:{success_count}:{total_count}")

        time.sleep(2)

        try:
            if is_debugger:
                driver.close()
                if original_handle and original_handle in driver.window_handles:
                    driver.switch_to.window(original_handle)
            else:
                driver.quit()
        except:
            pass
        return True

    except Exception as e:
        if callback:
            callback(f"❌ حدث خطأ: {str(e)[:50]}")
        try:
            if is_debugger:
                driver.close()
                if original_handle and original_handle in driver.window_handles:
                    driver.switch_to.window(original_handle)
            else:
                driver.quit()
        except:
            pass
        return False


def open_whatsapp_web(phone, message):
    import subprocess

    phone = clean_phone(phone)
    encoded = urllib.parse.quote(message)
    wa_url = f"https://web.whatsapp.com/send?phone={phone}&text={encoded}"

    copy_to_clipboard(message)

    try:
        os.startfile(wa_url)
        return
    except Exception:
        pass

    try:
        webbrowser.open(wa_url)
        return
    except Exception:
        pass

    try:
        subprocess.run(["cmd", "/c", "start", wa_url], shell=True, capture_output=True)
    except Exception:
        pass


def send_wa(phone, message, callback=None, parent_window=None):
    result = send_wa_via_selenium(phone, message, parent_window)

    if result is True:
        if callback:
            callback("✅ تم الإرسال بنجاح عبر واتساب ويب مؤتمتاً")
        return True

    open_whatsapp_web(phone, message)
    if callback:
        callback("📋 تم نسخ الرسالة وفتح واتساب — الصق وأرسل يدوياً")
    return False
