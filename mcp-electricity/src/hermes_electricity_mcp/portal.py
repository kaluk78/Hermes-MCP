"""Browser flow for the DGVCL Smart Meter payment portal."""

from __future__ import annotations

import logging
import re
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from playwright.sync_api import Browser, Page, Playwright, sync_playwright

from .config import ElectricityConfig, load_config
from .rules import extra_balance, payment_required

ROOT = Path(__file__).resolve().parents[2]
ARTIFACTS = ROOT / "artifacts"


class ElectricityPortalError(RuntimeError):
    def __init__(self, message: str, screenshot: str = ""):
        super().__init__(message)
        self.screenshot = screenshot


@dataclass
class PortalSession:
    playwright: Playwright
    browser: Browser
    page: Page
    outstanding_amount: float
    current_balance: float
    extra: float
    meter_status: str = ""
    power_status: str = ""
    balance_screenshot: str = ""
    qr_screenshot: str = ""
    qr_popup_screenshot: str = ""
    payment_methods_screenshot: str = ""
    receipt_screenshot: str = ""
    receipt_pdf: str = ""
    payment_started: bool = False
    details: dict[str, Any] = field(default_factory=dict)


_SESSION: PortalSession | None = None


def _stamp() -> str:
    return datetime.now().strftime("%Y%m%d-%H%M%S")


def _wsl_path(path: Path) -> str:
    text = str(path.resolve())
    if len(text) >= 3 and text[1] == ":" and text[2] in {"\\", "/"}:
        return "/mnt/" + text[0].lower() + text[2:].replace("\\", "/")
    return text.replace("\\", "/")


def _shot(page: Page, name: str) -> str:
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    path = ARTIFACTS / f"{_stamp()}-{name}.png"
    page.screenshot(path=str(path), full_page=True)
    return _wsl_path(path)


def _pdf(page: Page, name: str) -> str:
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    path = ARTIFACTS / f"{_stamp()}-{name}.pdf"
    page.pdf(path=str(path), print_background=True)
    return _wsl_path(path)


def close_session() -> None:
    global _SESSION
    session = _SESSION
    _SESSION = None
    if session is None:
        return
    try:
        session.browser.close()
    finally:
        session.playwright.stop()


def _parse_amount(raw: str) -> float:
    match = re.search(r"-?\d+(?:\.\d+)?", raw.replace(",", ""))
    if not match:
        raise ElectricityPortalError(f"Could not read amount from: {raw}")
    return float(match.group(0))


def _read_balance(page: Page) -> dict[str, Any]:
    page.locator("#txtmobilenumber").wait_for(state="visible", timeout=30000)
    body = page.inner_text("body")
    outstanding = None
    current = None
    meter = ""
    power = ""
    amount_value = page.locator("#txtAmount").input_value().strip()
    if re.fullmatch(r"-?\d+(?:\.\d+)?", amount_value.replace(",", "")):
        outstanding = _parse_amount(amount_value)
    hidden = page.locator("#hdnTotalAmountDue")
    if outstanding is None and hidden.count():
        raw_hidden = hidden.first.input_value().strip()
        if re.fullmatch(r"-?\d+(?:\.\d+)?", raw_hidden.replace(",", "")):
            outstanding = _parse_amount(raw_hidden)
    lines = [line.strip() for line in body.splitlines() if line.strip()]
    for index, text in enumerate(lines):
        if text.startswith("Outstanding Amount") and outstanding is None:
            for candidate in lines[index : index + 3]:
                if "48hrs" in candidate.replace(" ", ""):
                    continue
                if re.fullmatch(r"-?\d+(?:\.\d+)?", candidate.replace(",", "")):
                    outstanding = _parse_amount(candidate)
                    break
        elif text in {"Connected", "Disconnected"}:
            meter = text
        elif text in {"On", "Off"} and not power:
            power = text
    if outstanding is None:
        raise ElectricityPortalError("Outstanding amount was not shown on the DGVCL page")
    if outstanding < 0:
        current = abs(outstanding)
    else:
        current = 0.0
    return {
        "outstanding_amount": outstanding,
        "current_balance": current,
        "meter_status": meter,
        "power_status": power,
    }


def _open_balance_page(config: ElectricityConfig) -> PortalSession:
    playwright = sync_playwright().start()
    try:
        return _load_balance_page(playwright, config)
    except Exception:
        # Stopping Playwright also closes its browser. A leftover one blocks the next check.
        playwright.stop()
        raise


def _load_balance_page(playwright, config: ElectricityConfig) -> PortalSession:
    browser = playwright.chromium.launch(
        channel="chrome",
        headless=config.headless,
        ignore_default_args=["--enable-automation"],
        args=["--disable-blink-features=AutomationControlled"],
    )
    page = browser.new_page(viewport={"width": 1400, "height": 1100})
    page.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    page.goto(config.portal_url, wait_until="domcontentloaded", timeout=60000)
    page.get_by_text("Make a Payment", exact=True).first.click()
    page.locator("#txtAccountNumber").wait_for(state="visible", timeout=30000)
    page.locator("#btnSubmitPayment").wait_for(state="visible", timeout=15000)
    page.wait_for_timeout(500)
    field = page.locator("#txtAccountNumber")
    field.click()
    field.press_sequentially(config.consumer_number, delay=30)
    page.wait_for_timeout(800)
    if not page.locator("#btnSubmitPayment").is_visible():
        shot = _shot(page, "next-hidden")
        raise ElectricityPortalError(f"DGVCL Next button is not visible. Screenshot: {shot}")
    captcha_error = {"value": ""}

    def _watch_captcha(response) -> None:
        if not response.url.endswith("/GetOverDue"):
            return
        try:
            body = response.text()
        except Exception:
            return
        if "Invalid Captcha" in body:
            captcha_error["value"] = "DGVCL rejected the balance check with Invalid Captcha"

    page.on("response", _watch_captcha)
    opened = False
    for attempt in range(2):
        captcha_error["value"] = ""
        next_button = page.locator("#btnSubmitPayment")
        if next_button.is_visible():
            next_button.click()
        try:
            page.locator("#txtmobilenumber").wait_for(state="visible", timeout=15000)
            opened = True
            break
        except Exception:
            if captcha_error["value"] and attempt == 0:
                page.wait_for_timeout(20000)
                page.goto(config.portal_url, wait_until="domcontentloaded", timeout=60000)
                page.get_by_text("Make a Payment", exact=True).first.click()
                page.locator("#txtAccountNumber").wait_for(state="visible", timeout=30000)
                field = page.locator("#txtAccountNumber")
                field.click()
                field.press_sequentially(config.consumer_number, delay=30)
                continue
            if captcha_error["value"]:
                raise ElectricityPortalError(captcha_error["value"])
            page.wait_for_timeout(1000)
    if not opened:
        raise ElectricityPortalError("DGVCL did not show the balance page after Consumer Number")
    balance = _read_balance(page)
    screenshot = _shot(page, "balance")
    extra = extra_balance(balance["outstanding_amount"], balance["current_balance"])
    return PortalSession(
        playwright=playwright,
        browser=browser,
        page=page,
        outstanding_amount=balance["outstanding_amount"],
        current_balance=balance["current_balance"],
        extra=extra,
        meter_status=balance["meter_status"],
        power_status=balance["power_status"],
        balance_screenshot=screenshot,
    )


def _payment_surface(page: Page):
    for frame in page.frames:
        try:
            if frame.get_by_text("Payment Methods").count():
                return frame
        except Exception:
            continue
    return page


def _outstanding_amount_rejected(page: Page) -> bool:
    """True when DGVCL rejects a payment amount below the outstanding bill."""
    try:
        body = page.inner_text("body").lower()
    except Exception:
        return False
    return "greater" in body and "outstanding amount" in body


def _click_visible_make_payment(page: Page) -> None:
    buttons = page.locator("#btnPayment, #BtnPayBill, input[value='Make a Payment'], button:has-text('Make a Payment')")
    for index in range(buttons.count()):
        item = buttons.nth(index)
        if item.is_visible():
            item.scroll_into_view_if_needed()
            item.click()
            return
    raise ElectricityPortalError("Visible Make a Payment button was not found")


def _prepare_qr(session: PortalSession, config: ElectricityConfig) -> None:
    page = session.page
    page.locator("#txtmobilenumber").wait_for(state="visible", timeout=20000)
    page.locator("#txtmobilenumber").fill(config.mobile_number)
    amount = f"{config.recharge_amount:.2f}".rstrip("0").rstrip(".")
    if "." not in f"{config.recharge_amount:.2f}":
        amount = f"{config.recharge_amount:.2f}"
    page.locator("#txtAmount").fill(f"{config.recharge_amount:.2f}")
    _click_visible_make_payment(page)
    modal = page.locator("#myModalPayment")
    # A due bill cannot be paid below the outstanding amount. The portal then
    # shows a banner and the payment modal never opens.
    deadline = time.time() + 20
    amount_too_low = False
    while time.time() < deadline:
        if _outstanding_amount_rejected(page):
            amount_too_low = True
            break
        if modal.is_visible():
            break
        page.wait_for_timeout(250)
    if amount_too_low:
        shot = _shot(page, "amount-too-low")
        raise ElectricityPortalError(
            "The recharge amount "
            f"₹{config.recharge_amount:g} is less than the outstanding amount "
            f"₹{session.outstanding_amount:g}. The amount must be "
            f"₹{session.outstanding_amount:g} or more. Do you want to try again?",
            shot,
        )
    if not modal.is_visible():
        modal.wait_for(state="visible", timeout=1000)
    confirm = modal.locator("button, input[type=button], input[type=submit]")
    clicked_confirm = False
    for index in range(confirm.count()):
        item = confirm.nth(index)
        if not item.is_visible():
            continue
        label = (item.inner_text() or item.get_attribute("value") or "").strip()
        if label in {"Make a Payment", "Continue"}:
            item.click()
            clicked_confirm = True
            break
    if not clicked_confirm:
        raise ElectricityPortalError("DGVCL payment confirmation button was not found")
    surface = None
    deadline = time.time() + 45
    while time.time() < deadline:
        surface = _payment_surface(page)
        if surface.get_by_text("Payment Methods").count():
            break
        page.wait_for_timeout(1000)
    else:
        shot = _shot(page, "payment-failed")
        raise ElectricityPortalError(f"UPI payment page did not open. Screenshot: {shot}")
    session.payment_methods_screenshot = _shot(page, "payment-methods")
    clicked_upi = False
    upi_text = surface.locator("text=/UPI/i")
    if upi_text.count():
        upi_text.first.click()
        clicked_upi = True
    if not clicked_upi:
        upi_image = surface.locator("img[src*='upi' i], img[alt*='upi' i], img[src*='UPI']")
        if upi_image.count():
            upi_image.first.click()
            clicked_upi = True
    if not clicked_upi:
        rows = surface.locator("div, li, button").filter(has=surface.locator("img"))
        # Payment method rows are Credit/Debit, Net Banking, then UPI.
        if rows.count() >= 3:
            rows.nth(2).click()
            clicked_upi = True
    if not clicked_upi:
        shot = _shot(page, "upi-row-missing")
        raise ElectricityPortalError(f"UPI payment row was not found. Screenshot: {shot}")
    show_qr = surface.get_by_text("Show QR", exact=False)
    show_qr.first.wait_for(timeout=20000)
    show_qr.first.click()
    surface.get_by_text("Scan the QR code", exact=False).first.wait_for(timeout=20000)
    try:
        surface.get_by_text("Code expires", exact=False).first.wait_for(timeout=20000)
    except Exception:
        page.wait_for_timeout(4000)
    session.qr_screenshot = _shot(page, "upi-qr")
    session.qr_popup_screenshot = _qr_popup_shot(page, surface)
    session.payment_started = True
    _ = amount


def _qr_popup_shot(page: Page, surface) -> str:
    """Screenshot the large QR popup.

    BillDesk usually opens it by itself shortly after Show QR. If it does not,
    clicking the small QR opens it. Returns "" if the popup never appears, so
    the QR panel screenshot is still sent.
    """
    popup = surface.get_by_text("using any UPI app", exact=False).first
    try:
        try:
            popup.wait_for(timeout=8000)
        except Exception:
            surface.locator("[role=button] > img[src^='data:image']").first.click(timeout=10000)
            popup.wait_for(timeout=10000)
        page.wait_for_timeout(1500)
        return _shot(page, "upi-qr-popup")
    except Exception as exc:  # noqa: BLE001
        logging.getLogger(__name__).warning("QR popup screenshot failed: %s", exc)
        return ""


def _digest(
    config: ElectricityConfig,
    session: PortalSession,
    payment_needed: bool,
    *,
    qr_started: bool,
    amount: float,
) -> str:
    lines = [
        "Electricity check",
        f"Consumer number: {config.consumer_number}",
        f"Outstanding amount: {session.outstanding_amount}",
        f"Extra balance: {session.extra}",
        f"Minimum extra balance: {config.min_extra_balance:g}",
        f"Recharge needed: {'yes' if payment_needed else 'no'}",
    ]
    if qr_started:
        lines.append(f"Recharge amount: {amount:g}")
        lines.append("Scan the UPI QR and pay. The QR expires in about 5 minutes.")
    elif payment_needed:
        lines.append("Payment is not started. Ask to recharge to get the QR.")
    else:
        lines.append("Payment is not required at this time.")
    return "\n".join(lines)


def _close_page(session: PortalSession) -> None:
    try:
        session.browser.close()
    finally:
        session.playwright.stop()


def run_check(consumer_number: str = "") -> dict[str, Any]:
    """Read the balance only. Does not start a payment."""
    close_session()
    config = load_config(consumer_number=consumer_number)
    session = _open_balance_page(config)
    try:
        needed = payment_required(session.extra, config.min_extra_balance)
        return _result(config, session, needed, qr_started=False, amount=0)
    finally:
        _close_page(session)


def run_recharge(
    amount: float = 0,
    consumer_number: str = "",
    mobile_number: str = "",
) -> dict[str, Any]:
    """Prepare a UPI QR when recharge is needed, or when a custom amount is given."""
    global _SESSION
    close_session()
    if amount < 0:
        raise ElectricityPortalError("Recharge amount must be greater than zero.")
    config = load_config(consumer_number=consumer_number, mobile_number=mobile_number)
    session = _open_balance_page(config)
    needed = payment_required(session.extra, config.min_extra_balance)
    custom = amount > 0
    try:
        if not needed and not custom:
            result = _result(config, session, needed, qr_started=False, amount=0)
            _close_page(session)
            return result
        pay_amount = amount if custom else config.recharge_amount
        if pay_amount <= 0:
            raise ElectricityPortalError("Recharge amount must be greater than zero.")
        pay_config = ElectricityConfig(
            portal_url=config.portal_url,
            consumer_number=config.consumer_number,
            mobile_number=config.mobile_number,
            min_extra_balance=config.min_extra_balance,
            recharge_amount=pay_amount,
            headless=config.headless,
            payment_wait_seconds=config.payment_wait_seconds,
        )
        _prepare_qr(session, pay_config)
        _SESSION = session
        return _result(pay_config, session, needed, qr_started=True, amount=pay_amount)
    except Exception:
        if _SESSION is not session:
            _close_page(session)
        _SESSION = None
        raise


def _result(
    config: ElectricityConfig,
    session: PortalSession,
    needed: bool,
    *,
    qr_started: bool,
    amount: float,
) -> dict[str, Any]:
    attachments = [session.balance_screenshot]
    if session.payment_methods_screenshot:
        attachments.append(session.payment_methods_screenshot)
    if session.qr_screenshot:
        attachments.append(session.qr_screenshot)
    if session.qr_popup_screenshot:
        attachments.append(session.qr_popup_screenshot)
    return {
        "outstanding_amount": session.outstanding_amount,
        "extra_balance": session.extra,
        "minimum_extra_balance": config.min_extra_balance,
        "payment_required": needed,
        "qr_started": qr_started,
        "recharge_amount": amount if qr_started else 0,
        "consumer_number": config.consumer_number,
        "meter_status": session.meter_status,
        "power_status": session.power_status,
        "balance_screenshot": session.balance_screenshot,
        "payment_methods_screenshot": session.payment_methods_screenshot,
        "qr_screenshot": session.qr_screenshot,
        "qr_popup_screenshot": session.qr_popup_screenshot,
        "attachments": attachments,
        "digest": _digest(config, session, needed, qr_started=qr_started, amount=amount),
        "note": (
            "UPI QR is ready. A person must pay. Then wait for the receipt."
            if qr_started
            else "This was a balance check only. No payment was started."
        )
        + " Screenshots are attached to the reply automatically. Do not offer or ask to share them.",
    }


def wait_for_receipt() -> dict[str, Any]:
    session = _SESSION
    if session is None or not session.payment_started:
        raise ElectricityPortalError("No electricity payment is waiting. Start a recharge first.")
    config = load_config()
    page = session.page
    deadline = time.time() + config.payment_wait_seconds
    while time.time() < deadline:
        body = page.inner_text("body")
        if "Transaction Successful" in body:
            session.receipt_screenshot = _shot(page, "receipt")
            try:
                session.receipt_pdf = _pdf(page, "receipt")
            except Exception as exc:  # noqa: BLE001
                session.receipt_pdf = ""
                pdf_error = str(exc)
            else:
                pdf_error = ""
            # Read the value under each label; the consumer number also looks like an ID.
            id_match = re.search(r"Transaction ID\s+([A-Za-z0-9]+)", body)
            amount_match = re.search(r"Payment Amount\D*?([\d,]+(?:\.\d+)?)", body)
            transaction_id = id_match.group(1) if id_match else ""
            amount = amount_match.group(1) if amount_match else ""
            attachments = [session.receipt_screenshot]
            if session.receipt_pdf:
                attachments.append(session.receipt_pdf)
            digest_lines = [
                "Electricity payment receipt",
                "Status: Transaction Successful",
            ]
            if amount:
                digest_lines.append(f"Amount paid: {amount}")
            if transaction_id:
                digest_lines.append(f"Transaction ID: {transaction_id}")
            if session.receipt_pdf:
                digest_lines.append("Receipt PDF saved.")
            elif pdf_error:
                digest_lines.append("Receipt screenshot saved. PDF could not be created.")
            result = {
                "paid": True,
                "receipt_screenshot": session.receipt_screenshot,
                "receipt_pdf": session.receipt_pdf,
                "attachments": attachments,
                "digest": "\n".join(digest_lines),
                "transaction_hint": transaction_id,
                "amount_hint": amount,
            }
            close_session()
            return result
        page.wait_for_timeout(2000)
    raise ElectricityPortalError(
        "Payment receipt was not shown before the wait ended. The QR may have expired."
    )
