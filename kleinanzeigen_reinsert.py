#!/usr/bin/env python3
"""
kleinanzeigen-reinsert
======================

Stellt deine aktiven Kleinanzeigen-Anzeigen mit identischem Inhalt (Titel,
Beschreibung, Kategorie, Eigenschaften, Preis, Versand, Ort, Bilder) neu ein
und löscht danach die alte Anzeige. Dadurch rutscht die Anzeige wieder ganz
nach oben.

Funktioniert für jeden Account: Es wird kein Passwort gespeichert. Das Script
öffnet ein privates Browserfenster, in dem du dich selbst einloggst; danach
bleibt nichts gespeichert. Mit `--keep-login` (oder `login`) bleibt die Session
stattdessen im lokalen Browser-Profil erhalten.

Befehle:
    login      einloggen und den Login dauerhaft speichern (wie --keep-login)
    list       Aktive Anzeigen auflisten
    backup     Anzeigen (Text + Bilder) lokal sichern, ohne etwas zu ändern
    reinsert   Anzeigen neu einstellen (mit --dry-run nur vorbereiten)
"""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Set
from urllib.parse import urlparse

from playwright.sync_api import BrowserContext, Page, sync_playwright
from playwright.sync_api import Error as PWError
from playwright.sync_api import TimeoutError as PWTimeout

BASE = "https://www.kleinanzeigen.de"
URL_MY_ADS = f"{BASE}/m-meine-anzeigen.html"
URL_NEW_AD = f"{BASE}/p-anzeige-aufgeben-schritt2.html"
URL_EDIT_AD = f"{BASE}/p-anzeige-bearbeiten.html?adId={{}}"

ROOT = Path(__file__).resolve().parent
PROFILE_DIR = ROOT / ".browser-profile"
BACKUP_DIR = ROOT / "backup"
SHOT_DIR = ROOT / "screenshots"
LOG_FILE = ROOT / "reinsert-log.jsonl"
BLOCK_FILE = ROOT / ".blocked"  # Zeitstempel der letzten Sperre durch Kleinanzeigen
BLOCK_COOLDOWN_MIN = 120  # so lange startet das Script nach einer Sperre nicht von selbst neu

# Bildregel für den Download der Originalbilder (öffentliche Regel der Anzeigenseite).
IMAGE_RULE = "$_59.JPG"


class ReinsertError(RuntimeError):
    """Fehler, bei dem die alte Anzeige NICHT gelöscht wird.

    old_untouched=False heißt: Es gibt evtl. eine doppelte Anzeige, der Nutzer muss nachsehen.
    """

    def __init__(self, message: str, old_untouched: bool = True) -> None:
        super().__init__(message)
        self.old_untouched = old_untouched


class BlockedError(ReinsertError):
    """Kleinanzeigen verweigert den Zugriff (z. B. 'IP-Bereich vorübergehend gesperrt'). Der Lauf stoppt sofort."""


# Von Kleinanzeigen abgelehnte Anfragen (HTTP 403/429) des aktuellen Laufs, siehe _on_response().
DENIED: List[str] = []
# Formularfelder, die der Nutzer per --ignore-field vom Vergleich ausgenommen hat.
IGNORE_FIELDS: Set[str] = set()


# --------------------------------------------------------------------------
# Hilfsfunktionen
# --------------------------------------------------------------------------
def say(msg: str = "") -> None:
    print(msg, flush=True)


def pause(lo: float = 0.4, hi: float = 1.1) -> None:
    time.sleep(random.uniform(lo, hi))


def error_text(exc: BaseException) -> str:
    """Erste Zeile einer Fehlermeldung (Playwright hängt sein Aufrufprotokoll an die weiteren Zeilen)."""
    lines = str(exc).strip().splitlines()
    return lines[0] if lines else repr(exc)


def browser_closed(exc: BaseException) -> bool:
    """True, wenn der Fehler heißt: Das Browserfenster wurde geschlossen (der Lauf ist dann nicht fortsetzbar)."""
    text = str(exc)
    return "has been closed" in text or "Target closed" in text or "closed while reading" in text


def rx_exact(text: str) -> "re.Pattern[str]":
    return re.compile(r"^\s*" + re.escape(text) + r"\s*$")


def attr_sel(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"')


def screenshot(page: Page, name: str) -> Path:
    SHOT_DIR.mkdir(exist_ok=True)
    path = SHOT_DIR / f"{datetime.now():%Y%m%d-%H%M%S}-{name}.png"
    try:
        page.screenshot(path=str(path), full_page=True)
    except Exception:  # noqa: BLE001
        pass
    return path


def dump_dialogs(page: Page, name: str) -> None:
    """Schreibt das HTML aller offenen Dialoge nach screenshots/ (zur Fehlersuche bei geänderten Formularen)."""
    try:
        SHOT_DIR.mkdir(exist_ok=True)
        html = page.evaluate("() => [...document.querySelectorAll('dialog[open]')].map(d => d.outerHTML).join('\\n<!-- ==== -->\\n')")
        (SHOT_DIR / f"{datetime.now():%Y%m%d-%H%M%S}-{name}.html").write_text(html, encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass


def find_browser() -> Optional[str]:
    """Sucht einen installierten Chromium-basierten Browser (Chrome, Brave, Edge, Chromium)."""
    env = os.environ.get("KLEINANZEIGEN_BROWSER")
    if env and Path(env).exists():
        return env
    candidates: List[str] = []
    if sys.platform == "darwin":
        for app, exe in [
            ("Google Chrome", "Google Chrome"),
            ("Brave Browser", "Brave Browser"),
            ("Microsoft Edge", "Microsoft Edge"),
            ("Chromium", "Chromium"),
        ]:
            candidates.append(f"/Applications/{app}.app/Contents/MacOS/{exe}")
    elif sys.platform.startswith("win"):
        for base in filter(None, [os.environ.get("PROGRAMFILES"), os.environ.get("PROGRAMFILES(X86)"),
                                  os.environ.get("LOCALAPPDATA")]):
            candidates += [
                f"{base}\\Google\\Chrome\\Application\\chrome.exe",
                f"{base}\\BraveSoftware\\Brave-Browser\\Application\\brave.exe",
                f"{base}\\Microsoft\\Edge\\Application\\msedge.exe",
            ]
    else:
        for name in ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
                     "brave-browser", "microsoft-edge"]:
            found = shutil.which(name)
            if found:
                candidates.append(found)
    for c in candidates:
        if Path(c).exists():
            return c
    return None


def chromium_installed(pw) -> bool:
    try:
        return Path(pw.chromium.executable_path).exists()
    except Exception:  # noqa: BLE001
        return False


def open_context(pw, headless: bool, browser_path: Optional[str], keep_login: bool = False) -> BrowserContext:
    """Öffnet den Browser. Standard: privates Fenster ohne gespeicherte Daten (Login bei jedem Start neu).
    Mit keep_login stattdessen ein dauerhaftes Profil in .browser-profile (Login bleibt erhalten)."""
    exe = browser_path or find_browser()
    kwargs: Dict[str, Any] = dict(
        headless=headless,
        ignore_default_args=["--enable-automation"],
        args=["--disable-blink-features=AutomationControlled"],
    )
    ctx_opts: Dict[str, Any] = dict(locale="de-DE", timezone_id="Europe/Berlin", no_viewport=True)
    if exe:
        kwargs["executable_path"] = exe
        say(f"Browser: {exe}")
    else:
        say("Es wurde kein Chrome, Brave oder Edge gefunden.")
        if not chromium_installed(pw):
            say("Das Script kann stattdessen einmalig einen eigenen Browser (Chromium, ca. 150 MB) laden.")
            if sys.stdin.isatty() and input("Jetzt herunterladen? [J/n] ").strip().lower() in ("n", "nein"):
                raise ReinsertError("Ohne Browser kann das Script nicht arbeiten. Installiere Chrome, Brave "
                                    "oder Edge und starte neu.")
            subprocess.run([sys.executable, "-m", "playwright", "install", "chromium"], check=True)
    if keep_login:
        PROFILE_DIR.mkdir(exist_ok=True)
        ctx = pw.chromium.launch_persistent_context(user_data_dir=str(PROFILE_DIR), **kwargs, **ctx_opts)
        say("Login wird dauerhaft in .browser-profile gespeichert.")
    else:
        ctx = pw.chromium.launch(**kwargs).new_context(**ctx_opts)  # privat: nichts wird gespeichert
        say("Privates Fenster: Es wird nichts gespeichert, du loggst dich bei jedem Start neu ein.")
    ctx.set_default_timeout(20_000)
    ctx.on("response", _on_response)
    return ctx


def close_context(ctx: BrowserContext) -> None:
    """Schließt Kontext und (beim privaten Fenster) den Browser; Fehler sind egal (evtl. schon geschlossen)."""
    browser = ctx.browser
    for closer in (ctx.close, browser.close if browser else None):
        try:
            if closer:
                closer()
        except Exception:  # noqa: BLE001
            pass


def log_event(event: Dict[str, Any]) -> None:
    event = {"time": datetime.now().isoformat(timespec="seconds"), **event}
    with LOG_FILE.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(event, ensure_ascii=False) + "\n")


# --------------------------------------------------------------------------
# Sperr-Erkennung: Wenn Kleinanzeigen den Zugriff verweigert, sofort aufhören
# --------------------------------------------------------------------------
BLOCK_RX = re.compile(r"vor[uü]bergehend gesperrt|ip-eingeschr|unsichere versuche", re.I)


def _on_response(resp) -> None:
    """Merkt sich abgelehnte (403/429) Anfragen an Kleinanzeigen, ohne Seiteninhalt oder Parameter zu speichern."""
    try:
        if resp.status in (403, 429) and resp.request.resource_type in ("document", "xhr", "fetch"):
            parts = urlparse(resp.url)
            if (parts.hostname or "").endswith("kleinanzeigen.de"):
                DENIED.append(f"HTTP {resp.status} {parts.path[:80]}")
    except Exception:  # noqa: BLE001
        pass


def check_blocked(page: Page, resp=None, strict: bool = True) -> None:
    """Wirft BlockedError, wenn Kleinanzeigen die Sperrseite zeigt (oder bei strict: HTTP 403/429 liefert)."""
    hit = ""
    if "ip-eingeschraenkt" in page.url:
        hit = page.url
    else:
        try:
            text = page.evaluate(
                "() => [document.title, ...[...document.querySelectorAll('h1, h2')].slice(0, 4)"
                ".map(h => h.innerText)].join(' | ')")
        except PWError:  # Seite lädt gerade um
            text = ""
        if BLOCK_RX.search(text or ""):
            hit = text
    status = resp.status if resp is not None else 0
    if hit or (strict and status in (403, 429)):
        raise BlockedError(
            "Kleinanzeigen verweigert den Zugriff"
            + (f" (HTTP {status})" if status in (403, 429) else "")
            + (f": „{hit[:80]}“" if hit else "") + ".")


def goto(page: Page, url: str, *, strict: bool = True, **kwargs: Any):
    """page.goto mit Sperr-Erkennung. strict=False toleriert HTTP 403 (z. B. Bot-Check beim Login)."""
    try:
        resp = page.goto(url, **kwargs)
    except PWTimeout:
        check_blocked(page, None, strict=False)
        raise
    check_blocked(page, resp, strict=strict)
    return resp


def raise_if_denied() -> None:
    """Hat Kleinanzeigen während dieser Anzeige Anfragen abgelehnt, ist weiterzumachen sinnlos und schädlich."""
    if DENIED:
        seen = ", ".join(sorted(set(DENIED))[:3])
        DENIED.clear()
        raise BlockedError(f"Kleinanzeigen hat Anfragen abgelehnt ({seen}), wahrscheinlich eine Sperre.")


def check_cooldown(ignore: bool) -> None:
    """Nach einer Sperre nicht sofort wieder anfragen: Jeder Versuch verlängert die Sperre eher."""
    if ignore or not BLOCK_FILE.exists():
        return
    try:
        since = datetime.fromisoformat(BLOCK_FILE.read_text(encoding="utf-8").strip())
    except ValueError:
        BLOCK_FILE.unlink(missing_ok=True)
        return
    left = BLOCK_COOLDOWN_MIN * 60 - (datetime.now() - since).total_seconds()
    if left > 0:
        raise ReinsertError(
            f"Kleinanzeigen hat den Zugriff zuletzt um {since:%H:%M} Uhr gesperrt. Bitte noch ca. "
            f"{int(left // 60) + 1} Minuten nichts senden, sonst dauert die Sperre länger. "
            "Prüfe zwischendurch, ob kleinanzeigen.de im normalen Browser wieder geht. "
            "(Trotzdem starten: --ignore-block)")


# --------------------------------------------------------------------------
# Login / Navigation
# --------------------------------------------------------------------------
def on_my_ads(page: Page) -> bool:
    return page.url.startswith(URL_MY_ADS)


def ensure_logged_in(page: Page, wait_minutes: int = 10) -> None:
    try:
        goto(page, URL_MY_ADS, strict=False, wait_until="commit", timeout=60_000)
    except PWTimeout:
        say("Seite lädt langsam, warte weiter ...")
    # Weiterleitungen (Login, Bot-Check) abwarten, ohne vorschnell abzubrechen.
    started = time.time()
    deadline = started + wait_minutes * 60
    announced = False
    stable_since: Optional[float] = None
    while time.time() < deadline:
        check_blocked(page, None, strict=False)  # Sperrseite liegt evtl. auch unter der Meine-Anzeigen-URL
        if on_my_ads(page):
            stable_since = stable_since or time.time()
            if time.time() - stable_since >= 2:  # kurz stabil auf der Seite
                if announced:
                    say("Login erkannt.")
                BLOCK_FILE.unlink(missing_ok=True)  # Zugriff klappt wieder
                return
        else:
            stable_since = None
            if not announced and time.time() - started > 8:
                say("Bitte logge dich jetzt im geöffneten Browserfenster bei Kleinanzeigen ein "
                    "(bzw. bestätige dort den Bot-Check). Danach geht es hier automatisch weiter. "
                    f"Ich warte bis zu {wait_minutes} Minuten ...")
                announced = True
        time.sleep(1)
    raise ReinsertError("Login nicht erkannt (Zeitlimit).")


def go_my_ads(page: Page, reuse_current: bool = False) -> None:
    """Öffnet 'Meine Anzeigen'. reuse_current=True spart den Seitenaufruf, wenn man schon dort ist."""
    if not (reuse_current and on_my_ads(page)):
        goto(page, URL_MY_ADS, wait_until="domcontentloaded")
    try:
        page.wait_for_selector('li[data-testid="ad-card"]', timeout=15_000)
    except PWTimeout:
        pass  # evtl. keine Anzeigen
    pause()


LIST_JS = """
() => [...document.querySelectorAll('li[data-testid="ad-card"]')].map(li => {
  const vis = el => el && el.getClientRects().length > 0;
  const btns = [...li.querySelectorAll('button')].filter(vis).map(b => b.innerText.trim());
  const link = li.querySelector('a[href*="/s-anzeige/"]');
  const h = li.querySelector('h2, h3, [role="heading"]');
  return {
    id: li.dataset.adid,
    title: (h ? h.innerText : (link ? link.innerText : '')).replace(/^\\s*Anzeige\\s*/i, '').trim(),
    url: link ? link.href : '',
    paused: btns.includes('Aktivieren'),
    reserved: /reserviert/i.test(li.innerText),
    text: li.innerText.replace(/\\s+/g, ' ').slice(0, 300),
  };
})
"""

NEXT_PAGE_JS = """
() => {
  const cur = document.querySelector('[aria-label*="Seite"] [aria-current], nav [aria-current="page"]');
  if (!cur) return false;
  let n = cur.nextElementSibling;
  while (n && !(n.matches('a, button') || n.querySelector('a, button'))) n = n.nextElementSibling;
  if (!n) return false;
  (n.matches('a, button') ? n : n.querySelector('a, button')).click();
  return true;
}
"""


def list_ads(page: Page, reuse_current: bool = False) -> List[Dict[str, Any]]:
    go_my_ads(page, reuse_current)
    ads: List[Dict[str, Any]] = []
    seen = set()
    for _ in range(50):  # Sicherheitslimit gegen Endlosschleifen
        cards = page.evaluate(LIST_JS)
        new = [c for c in cards if c["id"] not in seen]
        if not new:
            break
        for c in new:
            seen.add(c["id"])
            ads.append(c)
        try:
            if not page.evaluate(NEXT_PAGE_JS):
                break
        except Exception:  # noqa: BLE001
            break
        pause(1.0, 2.0)
    return ads


# --------------------------------------------------------------------------
# Anzeige auslesen (Bearbeiten-Formular ist komplett vorausgefüllt)
# --------------------------------------------------------------------------
FORM_STATE_JS = """
() => {
  const f = [...document.forms].find(x => x.querySelector('#ad-title'));
  if (!f) return null;
  const q = s => f.querySelector(s);
  const txt = el => el ? el.textContent.trim() : '';
  const val = s => { const e = q(s); return e ? e.value : ''; };
  const out = {};
  const typeEl = f.querySelector('input[name="adType"]:checked');
  out.adType = typeEl ? typeEl.value : 'OFFER';
  out.images = [...f.querySelectorAll('input[name^="adImages["]')].map(i => i.value);
  out.title = val('#ad-title');
  out.categoryId = val('input[name="categoryId"]');
  out.categoryPath = txt(q('#ad-category-path')).split(/\\s*>\\s*/).filter(Boolean);
  out.description = val('#ad-description');

  const attrs = {};
  for (const e of f.elements) {
    const m = e.name && e.name.match(/^attributeMap\\[(.+)\\]$/);
    if (!m) continue;
    const key = m[1];
    const a = attrs[key] || (attrs[key] = {key, value: '', kind: 'hidden', label: '', values: []});
    if (e.type === 'radio') {
      a.kind = 'radio';
      if (e.checked) a.value = e.value;
    } else if (e.type === 'checkbox') {
      // Auch Gruppen mit mehreren Haken (z. B. Ausstattung bei Autos): alle angehakten Werte merken.
      a.kind = 'checkbox';
      if (e.checked) a.values.push(e.value || 'on');
      a.value = a.values.slice().sort().join('|');
    } else if (e.type === 'hidden') {
      a.value = e.value;
      const combo = f.querySelector('button[role="combobox"][id="' + key + '"]');
      if (combo) {
        a.kind = 'select';
        a.label = txt(f.querySelector('[id="' + key + '-selected-option"]'));
      } else if (e.parentElement && e.parentElement.querySelector('button[aria-haspopup="dialog"]')) {
        a.kind = 'modal';
      }
    } else {
      a.kind = 'input';
      a.tag = e.tagName.toLowerCase();
      a.value = e.value;
    }
  }
  out.attributes = Object.values(attrs);

  out.priceAmount = val('#ad-price-amount');
  out.priceType = val('input[name="priceType"]');
  out.priceTypeLabel = txt(q('#ad-price-type-selected-option'));
  out.shippingOptions = [...f.querySelectorAll('input[name^="shippingOptions["]')].map(i => i.value);
  const bn = f.querySelector('input[name="buyNow"]:checked');
  out.buyNow = bn ? bn.value : null;
  out.zipCode = val('#ad-zip-code');
  out.city = val('#ad-city');
  out.locationId = val('input[name="locationId"]');
  const addr = q('#ad-address-visibility');
  out.addressVisible = addr ? addr.checked : false;
  out.streetName = val('#ad-street');
  out.contactName = val('#ad-name');
  const nameEl = q('#ad-name');  // neuerdings oft gesperrt: der Name kommt dann aus dem Profil
  out.contactNameEditable = nameEl ? !(nameEl.disabled || nameEl.readOnly) : true;
  const phone = q('input[name="phoneNumber"]');
  out.phoneNumber = phone ? phone.value : '';

  // Sicherheitsnetz für jede Kategorie: ALLE übrigen benannten Felder erfassen, damit nichts
  // unbemerkt verloren geht (Autos, Immobilien, Jobs ... haben viele Spezialfelder).
  const SKIP = /^(_csrf|trackingId|postAdWenkseSessionId|adId|adDraftUuid|articles|marketingOptIn|adImages\\[.*|attributeMap\\[.*|shippingOptions\\[.*)$/;
  const NOT_FIELD = ['button', 'submit', 'reset', 'image', 'file', 'password'];
  const fields = {}, hidden = {}, locked = {};
  for (const e of f.elements) {
    const name = e.name;
    if (!name || SKIP.test(name)) continue;
    const t = (e.type || '').toLowerCase();
    if (NOT_FIELD.includes(t) || e.tagName === 'FIELDSET' || e.tagName === 'OUTPUT') continue;
    if (e.closest('dialog') || e.closest('#ad-category-picker')) continue;
    if (t === 'hidden') { (hidden[name] = hidden[name] || []).push(e.value); continue; }
    // Gesperrte Felder (disabled/readonly) lassen sich nicht ausfüllen und werden nicht abgeschickt.
    const lk = !!(e.disabled || e.readOnly);
    locked[name] = name in locked ? locked[name] && lk : lk;
    const kind = (t === 'radio' || t === 'checkbox') ? t : (e.tagName === 'SELECT' ? 'select' : 'text');
    const d = fields[name] || (fields[name] = {kind, values: []});
    if (kind === 'radio' || kind === 'checkbox') { if (e.checked) d.values.push(e.value || 'on'); }
    else if (e.value !== '') d.values.push(e.value);
  }
  out.fields = fields;
  out.lockedFields = Object.keys(locked).filter(k => locked[k]);
  out.hiddenFields = hidden;  // nur zur Diagnose im Backup, wird nicht verglichen
  return out;
}
"""


def read_form(page: Page) -> Dict[str, Any]:
    state = page.evaluate(FORM_STATE_JS)
    if not state:
        raise ReinsertError("Anzeigenformular nicht gefunden (Seitenstruktur geändert oder nicht eingeloggt?).")
    return state


def scrape_ad(page: Page, ad_id: str) -> Dict[str, Any]:
    goto(page, URL_EDIT_AD.format(ad_id), wait_until="domcontentloaded")
    page.wait_for_selector("#ad-title", timeout=20_000)
    page.wait_for_function("document.querySelector('#ad-description') !== null")
    pause(0.8, 1.5)
    ad = read_form(page)
    ad["adId"] = ad_id
    ad["scrapedAt"] = datetime.now().isoformat(timespec="seconds")
    if not ad["title"] or not ad["description"]:
        raise ReinsertError(f"Anzeige {ad_id}: Titel oder Beschreibung leer, breche ab.")
    return ad


def image_base(url: str) -> str:
    return url.split("?")[0]


def backup_ad(ctx: BrowserContext, ad: Dict[str, Any]) -> Path:
    """Sichert Anzeigendaten als JSON und lädt die Originalbilder herunter."""
    target = BACKUP_DIR / f"{ad['adId']}-{datetime.now():%Y%m%d-%H%M%S}"
    (target / "images").mkdir(parents=True, exist_ok=True)
    files: List[str] = []
    for i, url in enumerate(ad["images"], start=1):
        resp = ctx.request.get(f"{image_base(url)}?rule={IMAGE_RULE}")
        if not resp.ok:
            raise ReinsertError(f"Bild {i} konnte nicht geladen werden (HTTP {resp.status}).")
        ctype = resp.headers.get("content-type", "image/jpeg")
        ext = {"image/png": "png", "image/webp": "webp"}.get(ctype.split(";")[0], "jpg")
        path = target / "images" / f"{i:02d}.{ext}"
        path.write_bytes(resp.body())
        files.append(str(path))
    ad = {**ad, "imageFiles": files}
    (target / "ad.json").write_text(json.dumps(ad, ensure_ascii=False, indent=2), encoding="utf-8")
    return target


# --------------------------------------------------------------------------
# Neue Anzeige anlegen
# --------------------------------------------------------------------------
def click_label_or_check(root, selector: str) -> None:
    """Radio/Checkbox sind optisch ersetzt; Klick auf das Label ist am zuverlässigsten.

    root: die Seite oder ein Dialog-Locator, in dem gesucht wird.
    """
    el = root.locator(selector).first
    el_id = el.get_attribute("id")
    if el_id:
        label = root.locator(f'label[for="{attr_sel(el_id)}"]').first
        if label.count():
            label.click()
            return
    el.check(force=True)


def pick_combobox(page: Page, element_id: str, label: str) -> None:
    page.locator(f'[id="{attr_sel(element_id)}"]').first.click()
    option = page.locator(f'[id="{attr_sel(element_id)}-menu"] li[role="option"]').filter(has_text=rx_exact(label))
    option.first.click()
    pause()


def confirm_dialog(page: Page, dlg) -> None:
    dlg.get_by_role("button", name=re.compile(r"^(Bestätigen|Übernehmen|Speichern|Fertig|OK)$")).last.click()
    page.wait_for_selector("dialog[open]", state="detached", timeout=10_000)
    pause()


def dismiss_popups(page: Page) -> None:
    """Schließt den KI-Werbedialog ('Mach deine Anzeige schnell mit KI'), der nach dem Bild-Upload erscheint."""
    # Reihenfolge: erst der KI-Dialog, dann ggf. die Nachfrage "KI-Erstellung weiterhin anbieten?".
    # Bewusst "Weiterhin anbieten" (Status quo) statt "Nicht mehr anbieten" (würde Account-Einstellung ändern).
    btn = page.locator("dialog[open]").get_by_role(
        "button", name=re.compile(r"^(Anzeige ohne KI erstellen|Weiterhin anbieten)$"))
    for _ in range(6):
        try:
            btn.first.wait_for(state="visible", timeout=1_500)
        except PWTimeout:
            return
        btn.first.click()
        pause(0.6, 1.0)


def upload_images(page: Page, files: List[str]) -> None:
    for i, path in enumerate(files, start=1):
        dismiss_popups(page)
        page.set_input_files('form input[type="file"]', path)
        try:
            page.wait_for_function(
                "n => document.querySelectorAll('form input[name^=\"adImages[\"]').length >= n",
                arg=i, timeout=120_000)
        except PWTimeout:
            raise ReinsertError(f"Upload von Bild {i}/{len(files)} hat nicht geklappt.")
        dismiss_popups(page)
        pause(0.5, 1.0)


def select_category(page: Page, ad: Dict[str, Any]) -> None:
    if page.locator('input[name="categoryId"]').first.input_value() == ad["categoryId"]:
        return
    # 1) Vorschlagsliste nach dem Titel: Radio-Wert = Kategorie-ID
    suggestion = page.locator(f'#ad-category-picker input[value="{attr_sel(ad["categoryId"])}"]')
    if suggestion.count():
        click_label_or_check(page, f'#ad-category-picker input[value="{attr_sel(ad["categoryId"])}"]')
        pause(1.0, 1.8)
        if page.locator('input[name="categoryId"]').first.input_value() == ad["categoryId"]:
            return
    # 2) Rückfall: Kategorie über den Auswahldialog per Pfad wählen
    if not ad["categoryPath"]:
        raise ReinsertError("Kategoriepfad der Originalanzeige unbekannt.")
    trigger = page.locator(
        '#ad-category-suggestions a, a:has-text("Wähle deine Kategorie"), a:has-text("Kategorie ändern")').first
    try:
        trigger.click(timeout=8_000)
    except PWTimeout:
        shot = screenshot(page, "kategorie-link")
        html = page.evaluate(
            "() => { const e = document.querySelector('#ad-category-suggestions') || "
            "document.querySelector('#ad-title'); return (e.closest('fieldset, div') || e).parentElement.outerHTML"
            ".replace(/ class=\"[^\"]*\"/g,'').slice(0, 1500); }")
        raise ReinsertError(f"Kategorie-Auswahl nicht gefunden (Screenshot: {shot}). HTML: {html}")
    dlg = page.locator("dialog[open]").first
    dlg.wait_for()
    for name in ad["categoryPath"]:
        btn = dlg.get_by_role("button", name=re.compile(r"^\s*" + re.escape(name) + r"\s*(,|$)"))
        btn.first.click()
        pause()
    dlg.get_by_role("button", name=re.compile(r"^Übernehmen$")).click()
    page.wait_for_selector("dialog[open]", state="detached", timeout=10_000)
    pause(1.0, 1.8)


def fill_attribute(page: Page, a: Dict[str, Any]) -> None:
    key, value, kind = a["key"], a["value"], a["kind"]
    if value == "":
        return
    name_sel = f'[name="attributeMap[{attr_sel(key)}]"]'
    if kind == "select":
        pick_combobox(page, key, a["label"])
    elif kind == "modal":
        page.locator(name_sel).first.locator("xpath=..").locator('button[aria-haspopup="dialog"]').click()
        dlg = page.locator("dialog[open]").first
        dlg.wait_for()
        click_label_or_check(dlg, f'input[value="{attr_sel(value)}"]')
        confirm_dialog(page, dlg)
    elif kind == "radio":
        click_label_or_check(page, f'{name_sel}[value="{attr_sel(value)}"]')
        pause()
    elif kind == "checkbox":
        # Einzelner Haken oder Gruppe: genau die Werte aus dem Original anhaken, alle anderen nicht.
        wanted = set(a.get("values") or [value])
        for box in page.locator(name_sel).all():
            if box.is_checked() != ((box.get_attribute("value") or "on") in wanted):
                toggle_box(page, box)
                pause(0.2, 0.5)
    elif kind == "input":
        if a.get("tag") == "select":
            page.locator(name_sel).first.select_option(value)
        else:
            page.locator(name_sel).first.fill(value)
    else:
        say(f"  ! Eigenschaft '{key}' ({kind}) kann nicht automatisch gesetzt werden.")


def toggle_box(page: Page, box) -> None:
    """Schaltet eine Checkbox um (über ihr Label, falls vorhanden, sonst direkt)."""
    box_id = box.get_attribute("id")
    label = page.locator(f'label[for="{attr_sel(box_id)}"]') if box_id else None
    if label is not None and label.count():
        label.first.click()
    else:
        box.set_checked(not box.is_checked(), force=True)


def field_values(spec: Optional[Dict[str, Any]]) -> List[str]:
    """Normalisierte, sortierte, nicht leere Werte eines Formularfelds (für den Vergleich)."""
    return sorted(v for v in (norm(x) for x in ((spec or {}).get("values") or [])) if v)


def set_field(page: Page, name: str, spec: Dict[str, Any]) -> None:
    """Allgemeiner Rückfall für Felder, die das Script nicht kennt: Wert aus dem Original übernehmen."""
    sel = f'[name="{attr_sel(name)}"]'
    loc = page.locator(sel)
    if loc.count() == 0:
        raise ReinsertError(f"Das Feld '{name}' gibt es im neuen Formular nicht.")
    kind, vals = spec["kind"], [v for v in spec["values"] if v != ""]
    if kind == "checkbox":
        for box in loc.all():
            if box.is_checked() != ((box.get_attribute("value") or "on") in vals):
                toggle_box(page, box)
    elif kind == "radio":
        if not vals:
            raise ReinsertError(f"Das Feld '{name}' lässt sich nicht abwählen.")
        click_label_or_check(page, f'{sel}[value="{attr_sel(vals[0])}"]')
    elif kind == "select":
        if vals:
            loc.first.select_option(vals[0])
    else:
        loc.first.fill(vals[0] if vals else "")


def skipped_fields(new: Dict[str, Any]) -> Set[str]:
    """Felder, die nicht verglichen werden: vom Nutzer ausgenommene und im neuen Formular gesperrte."""
    skipped = set(IGNORE_FIELDS)
    skipped.update(new.get("lockedFields") or [])  # gesperrt (disabled/readonly): nicht änder- und nicht abschickbar
    if new.get("contactNameEditable") is False:
        skipped.add("contactName")  # Name kommt aus dem Profil und ist nicht änderbar
    if not new.get("addressVisible"):
        skipped.add("streetName")  # Straße wird ohne Haken "Vollständige Adresse anzeigen" nie veröffentlicht
    return skipped


def fill_extra_fields(page: Page, ad: Dict[str, Any]) -> None:
    """Übernimmt alle sonstigen Formularfelder des Originals, die nach dem normalen Ausfüllen noch abweichen."""
    old_fields = ad.get("fields") or {}
    if not old_fields:
        return
    state = read_form(page)
    current = state.get("fields") or {}
    skip = skipped_fields(state)
    for name, spec in old_fields.items():
        if name in skip or field_values(spec) == field_values(current.get(name)):
            continue
        try:
            set_field(page, name, spec)
            pause(0.3, 0.7)
        except Exception as exc:  # noqa: BLE001
            say(f"  ! Feld '{name}' konnte nicht übernommen werden: {error_text(exc)}")


def set_shipping_options(page: Page, ids: List[str]) -> None:
    """Zweistufiger Dialog: 1) Paketgröße (Radio), 2) Versandmethoden (Checkboxen, Wert = Versand-ID)."""
    page.locator("#ad-shipping-options").click()
    dlg = page.locator("dialog[open]").first
    dlg.wait_for()
    pause()
    wanted = set(ids)

    def box_values() -> List[str]:
        return [b.get_attribute("value") or "" for b in dlg.locator('input[type="checkbox"]').all()]

    if dlg.locator('input[type="checkbox"]').count() and not wanted <= set(box_values()):
        # Neuer Dialog: zeigt zuerst nur die Empfehlung (z. B. Hermes M / DHL 5 kg). Die übrigen
        # Methoden stecken hinter "Andere Versandmethoden".
        more = dlg.locator("a, button, [role=button], summary, label, span, div").filter(
            has_text=re.compile(r"^\s*Andere Versandmethoden\s*$")).last
        if more.count():
            dump_dialogs(page, "versand-vorher")
            before = len(box_values())
            more.scroll_into_view_if_needed()
            more.click()
            # Die Liste kann nachgeladen werden: bis zu 6 s auf neue Checkboxen, Größen oder einen zweiten Dialog warten.
            for _ in range(12):
                pause(0.4, 0.6)
                if (len(box_values()) != before or dlg.locator('input[type="radio"]').count()
                        or page.locator("dialog[open]").count() > 1):
                    break
            dump_dialogs(page, "versand-nachher")
            if page.locator("dialog[open]").count() > 1:
                dlg = page.locator("dialog[open]").last  # zweiter, aufgesetzter Dialog
        if dlg.locator('input[type="checkbox"]').count() and not wanted <= set(box_values()) \
                and dlg.locator('input[type="radio"]').count() == 0:
            # Älterer Dialog: er zeigt gleich die Methoden einer anderen Paketgröße -> zurück zur Auswahl.
            # (Zeigt der Dialog bereits die Paketgrößen, nicht zurückgehen: dort setzt Schritt 1 an.)
            back = dlg.get_by_role("button", name=re.compile(r"^Zurück$"))
            if back.count():
                back.first.click()
                pause()

    if dlg.locator('input[type="checkbox"]').count() == 0:
        # Schritt 1: die Paketgröße finden, deren Methodenliste alle gewünschten IDs enthält
        sizes = [r.get_attribute("value") for r in dlg.locator('input[type="radio"]').all()]
        found = False
        for size in sizes:
            click_label_or_check(dlg, f'input[type="radio"][value="{attr_sel(size or "")}"]')
            dlg.get_by_role("button", name=re.compile(r"^Weiter$")).click()
            pause()
            if wanted <= set(box_values()):
                found = True
                break
            dlg.get_by_role("button", name=re.compile(r"^Zurück$")).click()
            pause()
        if not found:
            raise ReinsertError(f"Keine Paketgröße mit den Versandoptionen {sorted(wanted)} gefunden.")

    # Schritt 2: genau die gewünschten Methoden an-, alle anderen abwählen
    if not wanted <= set(box_values()):
        shot = screenshot(page, "versand-dialog")
        dump_dialogs(page, "versand-fehler")
        text = " ".join(dlg.inner_text().split())[:1200]
        radios = [r.get_attribute("value") or "" for r in dlg.locator('input[type="radio"]').all()]
        raise ReinsertError(f"Die Versandmethoden {sorted(wanted)} werden im Dialog nicht angeboten "
                            f"(angeboten: {box_values()}, Größen: {radios}). Screenshot: {shot} Dialog: {text}")
    for box in dlg.locator('input[type="checkbox"]').all():
        value = box.get_attribute("value") or ""
        if box.is_checked() != (value in wanted):
            click_label_or_check(dlg, f'input[type="checkbox"][value="{attr_sel(value)}"]')
            pause(0.3, 0.6)
    chosen = {b.get_attribute("value") or "" for b in dlg.locator('input[type="checkbox"]').all() if b.is_checked()}
    if chosen != wanted:
        shot = screenshot(page, "versand-dialog")
        raise ReinsertError(f"Versandmethoden konnten nicht gesetzt werden (gewünscht {sorted(wanted)}, "
                            f"angehakt {sorted(chosen)}). Screenshot: {shot}")
    confirm_dialog(page, dlg)


def fill_new_ad(page: Page, ad: Dict[str, Any], image_files: List[str]) -> None:
    goto(page, URL_NEW_AD, wait_until="domcontentloaded")
    page.wait_for_selector("#ad-title", timeout=20_000)
    pause(1.0, 2.0)

    if ad["adType"] != "OFFER":
        click_label_or_check(page, f'#ad-type-{ad["adType"]}')

    say(f"  Lade {len(image_files)} Bild(er) hoch ...")
    upload_images(page, image_files)

    dismiss_popups(page)
    page.locator("#ad-title").fill(ad["title"])
    page.locator("#ad-title").press("Tab")  # Kategorie-Vorschlag wird beim Verlassen gesetzt
    pause(1.5, 2.5)
    select_category(page, ad)

    page.locator("#ad-description").fill(ad["description"])
    pause()

    for a in ad["attributes"]:
        fill_attribute(page, a)

    if ad["priceType"] and page.locator("#ad-price-type").count():
        current = page.locator('input[name="priceType"]').first.input_value()
        if current != ad["priceType"] and ad["priceTypeLabel"]:
            pick_combobox(page, "ad-price-type", ad["priceTypeLabel"])
    if ad["priceAmount"] != "" and page.locator("#ad-price-amount").is_enabled():
        page.locator("#ad-price-amount").fill(ad["priceAmount"])

    if ad["shippingOptions"]:
        set_shipping_options(page, ad["shippingOptions"])

    # "Direkt kaufen" ist im neuen Formular standardmäßig an: immer ausdrücklich auf den Originalwert setzen.
    buy_now = ad["buyNow"] or "false"
    if page.locator(f"#ad-buy-now-{buy_now}").count():
        click_label_or_check(page, f"#ad-buy-now-{buy_now}")

    # Ort & Kontakt sind aus dem Account vorbelegt; nur bei Abweichung ändern.
    if ad["zipCode"] and page.locator("#ad-zip-code").input_value() != ad["zipCode"]:
        page.locator("#ad-zip-code").fill(ad["zipCode"])
        pause(1.5, 2.5)
    if ad["addressVisible"]:
        click_label_or_check(page, "#ad-address-visibility")
        page.locator("#ad-street").fill(ad["streetName"])
    name_box = page.locator("#ad-name")
    if (ad["contactName"] and name_box.count() and name_box.input_value() != ad["contactName"]
            and name_box.is_editable()):  # gesperrtes Feld = Profilname, lässt sich hier nicht ändern
        name_box.fill(ad["contactName"])
    if ad["phoneNumber"] and page.locator('input[name="phoneNumber"]').count():
        page.locator('input[name="phoneNumber"]').fill(ad["phoneNumber"])
    pause()

    # Alles, was das Script nicht ausdrücklich kennt (Spezialfelder anderer Kategorien), allgemein nachziehen.
    fill_extra_fields(page, ad)


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("\r\n", "\n")).strip()


def diff_forms(old: Dict[str, Any], new: Dict[str, Any]) -> List[str]:
    """Vergleicht das ausgefüllte neue Formular mit dem Original. Leere Liste = identisch."""
    problems: List[str] = []

    def cmp(name: str, a: Any, b: Any) -> None:
        if a != b:
            problems.append(f"{name}: Original={a!r} neu={b!r}")

    cmp("Typ", old["adType"], new["adType"])
    cmp("Titel", norm(old["title"]), norm(new["title"]))
    cmp("Beschreibung", norm(old["description"]), norm(new["description"]))
    cmp("Kategorie-ID", old["categoryId"], new["categoryId"])
    cmp("Anzahl Bilder", len(old["images"]), len(new["images"]))
    cmp("Preistyp", old["priceType"], new["priceType"])
    cmp("Preis", old["priceAmount"], new["priceAmount"])
    cmp("Versandoptionen", sorted(old["shippingOptions"]), sorted(new["shippingOptions"]))
    cmp("Ort-ID", old["locationId"], new["locationId"])
    cmp("Direkt kaufen", old["buyNow"] or "false", new["buyNow"] or "false")
    new_attrs = {a["key"]: a["value"] for a in new["attributes"]}
    for a in old["attributes"]:
        if a["value"] != "":
            cmp(f"Eigenschaft {a['key']}", a["value"], new_attrs.get(a["key"]))
    # Alle übrigen benannten Felder: nichts darf im neuen Formular fehlen oder anders sein.
    new_fields = new.get("fields") or {}
    skip = skipped_fields(new)
    for name, spec in (old.get("fields") or {}).items():
        if name not in skip:
            cmp(f"Feld {name}", field_values(spec), field_values(new_fields.get(name)))
    return problems


def diff_warnings(old: Dict[str, Any], new: Dict[str, Any]) -> List[str]:
    """Felder, die nur im neuen Formular einen Wert haben (z. B. Voreinstellungen). Nur ein Hinweis, kein Abbruch."""
    old_fields = old.get("fields") or {}
    skip = skipped_fields(new)
    hints = [f"Feld {name} hat neu den Wert {field_values(spec)!r}, im Original keinen"
             for name, spec in (new.get("fields") or {}).items()
             if name not in skip and field_values(spec) and not field_values(old_fields.get(name))]
    if new.get("contactNameEditable") is False and old.get("contactName") != new.get("contactName"):
        hints.append(f"Name: Das Formular nimmt den Profilnamen {new.get('contactName')!r} (gesperrt), "
                     f"die Originalanzeige hatte {old.get('contactName')!r}. Der Name lässt sich dort nicht ändern.")
    new_fields = new.get("fields") or {}
    for name in sorted(set(new.get("lockedFields") or []) - IGNORE_FIELDS - {"contactName", "streetName"}):
        if field_values(old_fields.get(name)) != field_values(new_fields.get(name)):
            hints.append(f"Feld {name} ist im neuen Formular gesperrt und weicht vom Original ab (nicht änderbar).")
    if not new.get("addressVisible") and field_values(new_fields.get("streetName")) != field_values(
            old_fields.get("streetName")):
        hints.append("Straße: vom Profil vorbelegt, aber gesperrt und ohne „Vollständige Adresse anzeigen“ "
                     "nicht sichtbar. Die Anzeige zeigt wie das Original nur PLZ und Ort.")
    return hints


SUBMIT_RX = re.compile(r"^(Anzeige (aufgeben|veröffentlichen|speichern)|Veröffentlichen|Anzeige jetzt aufgeben)$", re.I)


def submit_new_ad(page: Page) -> Optional[str]:
    """Schickt das Formular ab. Gibt – falls aus der URL ersichtlich – die neue Anzeigen-ID zurück."""
    btn = page.locator("form").get_by_role("button", name=SUBMIT_RX)
    if btn.count() == 0:
        screenshot(page, "kein-absenden-button")
        raise ReinsertError("Absenden-Button nicht gefunden (siehe Screenshot in ./screenshots).")
    btn.last.click()
    try:
        page.wait_for_url(lambda u: "p-anzeige-aufgeben-schritt2" not in u, timeout=60_000)
    except PWTimeout:
        screenshot(page, "nach-absenden-timeout")
        raise ReinsertError("Nach dem Absenden keine Weiterleitung (Validierungsfehler? Siehe Screenshot).")
    pause(1.5, 2.5)
    screenshot(page, "nach-absenden")
    m = re.search(r"adId=(\d+)", page.url)
    return m.group(1) if m else None


# --------------------------------------------------------------------------
# Alte Anzeige löschen
# --------------------------------------------------------------------------
REASON_RX = re.compile(r"sonstig|anderer? grund|andere|keine angabe", re.I)
DELETE_CONFIRM_RX = re.compile(r"^(Anzeige )?(endgültig )?(löschen|bestätigen|ja.*)$", re.I)


def delete_ad(page: Page, ad_id: str) -> None:
    card = page.locator(f'li[data-testid="ad-card"][data-adid="{ad_id}"]')
    if not (on_my_ads(page) and card.count()):  # nach dem Auflisten oft schon dort: spart einen Seitenaufruf
        go_my_ads(page)
    for _ in range(20):
        if card.count():
            break
        if not page.evaluate(NEXT_PAGE_JS):
            break
        pause(1.0, 2.0)
    if card.count() == 0:
        raise ReinsertError(f"Alte Anzeige {ad_id} nicht in 'Meine Anzeigen' gefunden.")
    card.get_by_role("button", name="Löschen").click()
    dlg = page.locator('dialog[open], [role="dialog"], [role="alertdialog"]').first
    dlg.wait_for(timeout=10_000)
    pause()
    reasons = dlg.locator('input[type="radio"]')
    if reasons.count():
        labels = [dlg.locator(f'label[for="{attr_sel(r.get_attribute("id") or "")}"]') for r in reasons.all()]
        chosen = next((l for l in labels if l.count() and REASON_RX.search(l.inner_text())), None)
        (chosen or labels[-1]).click()
        pause()
    confirm = dlg.get_by_role("button", name=DELETE_CONFIRM_RX)
    if confirm.count() == 0:
        screenshot(page, "loesch-dialog-unbekannt")
        raise ReinsertError("Löschdialog nicht erkannt (Screenshot in ./screenshots). Bitte alte Anzeige manuell löschen.")
    confirm.last.click()
    try:
        card.wait_for(state="detached", timeout=20_000)
    except PWTimeout:
        go_my_ads(page)
        if page.locator(f'li[data-testid="ad-card"][data-adid="{ad_id}"]').count():
            screenshot(page, "loeschen-fehlgeschlagen")
            raise ReinsertError(f"Alte Anzeige {ad_id} ist noch vorhanden. Bitte manuell prüfen.")


# --------------------------------------------------------------------------
# Ablauf pro Anzeige
# --------------------------------------------------------------------------
def reinsert_one(ctx: BrowserContext, page: Page, ad_id: str, *, dry_run: bool,
                 keep_old: bool, assume_yes: bool, known_ids: Optional[Set[str]] = None) -> bool:
    """True = erledigt (bzw. Probelauf fertig), False = übersprungen.

    known_ids: bereits bekannte Anzeigen-IDs (spart einen Seitenaufruf); wird laufend ergänzt.
    """
    DENIED.clear()
    say(f"\n=== Anzeige {ad_id} ===")
    ad = scrape_ad(page, ad_id)
    say(f"  Titel: {ad['title']}")
    say(f"  Kategorie: {' > '.join(ad['categoryPath'])} | Preis: {ad['priceAmount']} ({ad['priceTypeLabel']}) "
        f"| Bilder: {len(ad['images'])}")
    backup = backup_ad(ctx, ad)
    say(f"  Backup: {backup}")

    if known_ids is None:
        known_ids = set()
    if not known_ids:
        known_ids.update(a["id"] for a in list_ads(page))
    ids_before = set(known_ids)
    fill_new_ad(page, ad, [str(p) for p in sorted((backup / "images").iterdir())])
    new_state = read_form(page)
    problems = diff_forms(ad, new_state)
    if problems:
        screenshot(page, "abweichung")
        raise_if_denied()
        raise ReinsertError(
            "Neues Formular weicht vom Original ab:\n    " + "\n    ".join(problems)
            + "\n    (Ein Feld, das bewusst abweichen darf, lässt sich mit --ignore-field NAME ausnehmen.)")
    for hint in diff_warnings(ad, new_state):
        say(f"  Hinweis: {hint}")
    say("  Formular geprüft: identisch mit dem Original.")

    if dry_run:
        screenshot(page, "dry-run-fertig")
        say("  PROBELAUF: nicht abgeschickt. (Bei Kleinanzeigen kann ein Entwurf mit den Bildern übrig bleiben.)")
        return True

    if not assume_yes:
        answer = input(f"  '{ad['title']}' jetzt neu einstellen"
                       f"{'' if keep_old else ' und alte Anzeige löschen'}? [j/N] ").strip().lower()
        if answer not in ("j", "ja", "y", "yes"):
            say("  Übersprungen.")
            return False

    new_id = submit_new_ad(page)
    try:
        ads_after = list_ads(page)
        known_ids.update(a["id"] for a in ads_after)
        created = [a for a in ads_after if a["id"] not in ids_before]
        if new_id is None and len(created) == 1:
            new_id = created[0]["id"]
        if not created or (new_id and new_id not in {a["id"] for a in ads_after}):
            raise ReinsertError("Neue Anzeige taucht nicht in 'Meine Anzeigen' auf. Die alte Anzeige wurde "
                                "nicht gelöscht. Bitte 'Meine Anzeigen' prüfen (evtl. Duplikat).", False)
    except ReinsertError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise ReinsertError(f"Fehler nach dem Absenden: {exc}. Die neue Anzeige ist evtl. online, die alte wurde "
                            "nicht gelöscht.", False)
    new_id = new_id or created[0]["id"]  # `created` ist hier sicher nicht leer (sonst wäre oben abgebrochen worden)
    say(f"  Neue Anzeige online: {new_id}")
    log_event({"event": "published", "old": ad_id, "new": new_id, "title": ad["title"]})

    if keep_old:
        say("  Alte Anzeige bleibt bestehen (--keep-old).")
        return True
    try:
        delete_ad(page, ad_id)
    except Exception as exc:  # noqa: BLE001
        raise ReinsertError(f"Die neue Anzeige ist online, aber die alte (ID {ad_id}) konnte nicht gelöscht "
                            f"werden: {exc} Bitte die alte Anzeige selbst löschen.", False)
    say(f"  Alte Anzeige {ad_id} gelöscht.")
    log_event({"event": "deleted", "old": ad_id})
    return True


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------
def describe_error(page: Page, exc: Exception) -> ReinsertError:
    """Macht aus unerwarteten Playwright-Fehlern eine verständliche Meldung mit Screenshot."""
    if isinstance(exc, ReinsertError):
        return exc
    shot = screenshot(page, "fehler")
    dialog = ""
    try:
        dialog = page.evaluate(
            "() => [...document.querySelectorAll('dialog[open]')]"
            ".map(d => d.innerText.replace(/\\s+/g,' ').slice(0,400)).join(' | ')")
    except Exception:  # noqa: BLE001
        pass
    message = error_text(exc)
    # Das Aufrufprotokoll von Playwright nennt, WORAUF gewartet wurde (z. B. ein gesperrtes Feld).
    detail = next((ln.strip(" -") for ln in str(exc).strip().splitlines()[1:]
                   if "waiting for" in ln or "element is" in ln), "")
    if detail:
        message += f" [{detail[:160]}]"
    return ReinsertError(f"{message} (Screenshot: {shot})" + (f" Offener Dialog: {dialog}" if dialog else ""))


def run_batch(ctx: BrowserContext, page: Page, ads: List[Dict[str, Any]], *, dry_run: bool,
              keep_old: bool, assume_yes: bool, delay: int, known_ids: Optional[Set[str]] = None) -> int:
    ok = failed = skipped = 0
    known_ids = set(known_ids or ())
    for i, a in enumerate(ads):
        try:
            if reinsert_one(ctx, page, a["id"], dry_run=dry_run, keep_old=keep_old, assume_yes=assume_yes,
                            known_ids=known_ids):
                ok += 1
            else:
                skipped += 1
        except (KeyboardInterrupt, SystemExit, BlockedError):
            raise  # bei einer Sperre sofort den ganzen Lauf beenden, keine weitere Anfrage mehr
        except Exception as exc:  # noqa: BLE001  (ReinsertError + unerwartete Playwright-Fehler)
            if browser_closed(exc):
                raise
            raise_if_denied()
            err = describe_error(page, exc)
            failed += 1
            say(f"  FEHLER: {err}")
            say("  " + ("Die alte Anzeige wurde nicht angetastet." if err.old_untouched
                        else "Bitte 'Meine Anzeigen' im Browser prüfen."))
            log_event({"event": "error", "old": a["id"], "error": str(err)})
        if i < len(ads) - 1 and not dry_run:
            wait = delay + random.uniform(0, 10)
            say(f"  Kurze Pause ({int(wait)} s) vor der nächsten Anzeige ...")
            time.sleep(wait)
    say(f"\nFertig: {ok} erfolgreich, {failed} mit Fehler, {skipped} übersprungen.")
    return 1 if failed else 0


def ask(prompt: str) -> str:
    try:
        return input(prompt).strip()
    except EOFError:
        return "0"


def choose_ads(ads: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Zeigt nummerierte Liste und lässt auswählen. Gibt [] zurück, wenn nichts gewählt wurde."""
    usable = [a for a in ads if not a["paused"] and not a["reserved"]]
    for a in ads:
        if a["paused"] or a["reserved"]:
            say(f"   -  {a['title']}  ({'pausiert' if a['paused'] else 'reserviert'}, wird übersprungen)")
    for n, a in enumerate(usable, start=1):
        say(f"  {n:>2}  {a['title']}")
    if not usable:
        say("Keine aktiven Anzeigen gefunden.")
        return []
    while True:
        answer = ask("\nWelche Anzeigen? Nummern mit Komma (z. B. 1,3), Enter = alle, 0 = zurück: ")
        if answer == "":
            return usable
        if answer == "0":
            return []
        try:
            picks = sorted({int(x) for x in re.split(r"[,\s]+", answer) if x})
            if picks and all(1 <= n <= len(usable) for n in picks):
                return [usable[n - 1] for n in picks]
        except ValueError:
            pass
        say("Ungültige Eingabe.")


MENU = """
==============================================
 Kleinanzeigen neu einstellen
==============================================
  1  Meine aktiven Anzeigen anzeigen
  2  Anzeigen sichern (Text + Bilder, ändert nichts)
  3  Probelauf (alles ausfüllen und prüfen, NICHTS veröffentlichen)
  4  Anzeigen neu einstellen (alte Anzeige wird danach gelöscht)
  0  Beenden
"""


def interactive_menu(ctx: BrowserContext, page: Page, delay: int) -> int:
    first = True
    while True:
        say(MENU)
        choice = ask("Deine Wahl: ")
        if choice == "0":
            return 0
        if choice not in ("1", "2", "3", "4"):
            say("Bitte 0, 1, 2, 3 oder 4 eingeben.")
            continue
        say("\nLese Anzeigen ...")
        ads = list_ads(page, reuse_current=first)  # direkt nach dem Login schon auf der richtigen Seite
        first = False
        known = {a["id"] for a in ads}
        if choice == "1":
            for a in ads:
                flag = "  [pausiert]" if a["paused"] else "  [reserviert]" if a["reserved"] else ""
                say(f"  {a['title']}{flag}")
            continue
        chosen = choose_ads(ads)
        if not chosen:
            continue
        if choice == "2":
            for a in chosen:
                say(f"Sichere: {a['title']}")
                say(f"  -> {backup_ad(ctx, scrape_ad(page, a['id']))}")
            continue
        if choice == "3":
            run_batch(ctx, page, chosen, dry_run=True, keep_old=False, assume_yes=True, delay=delay,
                      known_ids=known)
            continue
        say("\nDiese Anzeigen werden NEU EINGESTELLT und die alten danach GELÖSCHT:")
        for a in chosen:
            say(f"  - {a['title']}")
        say("(Vorher wird von jeder Anzeige ein Backup in ./backup angelegt.)")
        if ask("Fortfahren? [j/N] ").lower() not in ("j", "ja", "y", "yes"):
            say("Abgebrochen.")
            continue
        run_batch(ctx, page, chosen, dry_run=False, keep_old=False, assume_yes=True, delay=delay,
                  known_ids=known)


def filter_ads(ads: List[Dict[str, Any]], only: List[str], limit: Optional[int]) -> List[Dict[str, Any]]:
    """Wählt aus der Anzeigenliste die zu bearbeitenden aus (ohne pausierte und reservierte)."""
    usable = []
    for a in ads:
        if only and a["id"] not in only:
            continue  # nicht gewählt: keine Meldung (bei --ad sonst Rauschen durch fremde pausierte Anzeigen)
        if a["paused"]:
            say(f"  überspringe pausiert: {a['title']}")
        elif a["reserved"]:
            say(f"  überspringe reserviert: {a['title']}")
        else:
            usable.append(a)
    return usable[:limit] if limit else usable


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Kleinanzeigen-Anzeigen neu einstellen, damit sie wieder oben stehen. "
                    "Ohne Befehl läuft 'auto': einloggen, dann alle aktiven Anzeigen automatisch neu einstellen.")
    p.add_argument("--browser-path", help="Pfad zu Chrome/Brave/Edge (sonst automatische Suche; "
                                          "oder Umgebungsvariable KLEINANZEIGEN_BROWSER)")
    p.add_argument("--keep-login", action="store_true",
                   help="Login dauerhaft im Ordner .browser-profile speichern (Standard: privates Fenster, "
                        "bei jedem Start neu einloggen)")
    p.add_argument("--ignore-block", action="store_true",
                   help=f"Wartezeit nach einer Sperre durch Kleinanzeigen ({BLOCK_COOLDOWN_MIN} Min.) übergehen")
    sub = p.add_subparsers(dest="cmd")
    a = sub.add_parser("auto", help="Standard: einloggen, Countdown, dann alle aktiven Anzeigen neu einstellen")
    a.add_argument("--ad", action="append", default=[], help="nur diese Anzeigen-ID (mehrfach möglich)")
    a.add_argument("--limit", type=int, help="maximal so viele Anzeigen")
    a.add_argument("--wait", type=int, default=15,
                   help="Sekunden Countdown vor dem Start zum Abbrechen (Standard 15, 0 = sofort)")
    a.add_argument("--dry-run", action="store_true", help="nur Probelauf, nichts veröffentlichen oder löschen")
    a.add_argument("--keep-old", action="store_true", help="alte Anzeigen nicht löschen")
    a.add_argument("--delay", type=int, default=30, help="Sekunden Pause zwischen zwei Anzeigen (Standard 30)")
    a.add_argument("--ignore-field", action="append", default=[], metavar="NAME",
                   help="Formularfeld vom Vergleich ausnehmen (mehrfach möglich)")
    sub.add_parser("menu", help="interaktives Menü")
    sub.add_parser("login", help="einmalig einloggen und den Login dauerhaft speichern (wie --keep-login)")
    sub.add_parser("list", help="aktive Anzeigen auflisten")
    b = sub.add_parser("backup", help="Anzeigen lokal sichern (ändert nichts)")
    b.add_argument("--ad", action="append", default=[], help="nur diese Anzeigen-ID (mehrfach möglich)")
    r = sub.add_parser("reinsert", help="Anzeigen neu einstellen")
    r.add_argument("--ad", action="append", default=[], help="nur diese Anzeigen-ID (mehrfach möglich)")
    r.add_argument("--limit", type=int, help="maximal so viele Anzeigen")
    r.add_argument("--dry-run", action="store_true", help="alles vorbereiten und prüfen, aber nicht absenden")
    r.add_argument("--keep-old", action="store_true", help="alte Anzeige nicht löschen")
    r.add_argument("--yes", action="store_true", help="nicht vor jeder Anzeige nachfragen")
    r.add_argument("--delay", type=int, default=30, help="Sekunden Pause zwischen zwei Anzeigen (Standard 30)")
    r.add_argument("--ignore-field", action="append", default=[], metavar="NAME",
                   help="Formularfeld vom Vergleich ausnehmen (mehrfach möglich)")
    return p


def countdown(seconds: int) -> None:
    """Gibt dem Nutzer Zeit zum Abbrechen (Strg+C oder Fenster schließen), bevor etwas verändert wird."""
    if seconds <= 0:
        return
    say(f"\nStart in {seconds} Sekunden. Zum Abbrechen: Strg+C drücken oder dieses Fenster schließen.")
    for left in range(seconds, 0, -1):
        print(f"\r  noch {left:>2} Sekunden ...   ", end="", flush=True)
        time.sleep(1)
    print("\r" + " " * 30 + "\r", end="", flush=True)


def run(args: argparse.Namespace) -> int:
    check_cooldown(args.ignore_block)  # vor dem Browserstart, damit nach einer Sperre keine Anfrage rausgeht
    IGNORE_FIELDS.update(getattr(args, "ignore_field", None) or [])
    with sync_playwright() as pw:
        ctx = open_context(pw, headless=False, browser_path=args.browser_path,
                           keep_login=args.keep_login or args.cmd == "login")
        try:
            page = ctx.pages[0] if ctx.pages else ctx.new_page()
            ensure_logged_in(page)
            if args.cmd == "menu":
                say("Eingeloggt.")
                return interactive_menu(ctx, page, delay=30)
            if args.cmd == "auto":
                say("Eingeloggt. Es geht jetzt automatisch weiter.")
                all_ads = list_ads(page, reuse_current=True)
                ads = filter_ads(all_ads, args.ad, args.limit)
                if not ads:
                    say("Keine aktiven Anzeigen gefunden. Nichts zu tun.")
                    return 0
                if args.dry_run:
                    say("\nPROBELAUF für diese Anzeigen (es wird nichts veröffentlicht oder gelöscht):")
                else:
                    say("\nDiese Anzeigen werden NEU EINGESTELLT" +
                        ("." if args.keep_old else " und die alten danach GELÖSCHT."))
                for a in ads:
                    say(f"  - {a['title']}")
                say("(Von jeder Anzeige wird vorher ein Backup in ./backup angelegt.)")
                countdown(args.wait)
                return run_batch(ctx, page, ads, dry_run=args.dry_run, keep_old=args.keep_old,
                                 assume_yes=True, delay=args.delay, known_ids={a["id"] for a in all_ads})
            if args.cmd == "login":
                say("Eingeloggt und gespeichert. Ab jetzt startest du das Script mit --keep-login, "
                    "dann musst du dich nicht mehr einloggen.")
                return 0
            if args.cmd == "list":
                for a in list_ads(page, reuse_current=True):
                    flag = " [pausiert]" if a["paused"] else " [reserviert]" if a["reserved"] else ""
                    say(f"{a['id']}  {a['title']}{flag}")
                return 0
            all_ads = list_ads(page, reuse_current=True)
            ads = filter_ads(all_ads, args.ad, getattr(args, "limit", None))
            if not ads:
                say("Keine passenden aktiven Anzeigen gefunden.")
                return 0
            if args.cmd == "backup":
                for a in ads:
                    say(f"Sichere {a['id']} {a['title']}")
                    say(f"  -> {backup_ad(ctx, scrape_ad(page, a['id']))}")
                return 0
            return run_batch(ctx, page, ads, dry_run=args.dry_run, keep_old=args.keep_old,
                             assume_yes=args.yes, delay=args.delay, known_ids={a["id"] for a in all_ads})
        finally:
            close_context(ctx)


def main() -> int:
    for stream in (sys.stdout, sys.stderr):  # Umlaute auch in der Windows-Konsole
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
        except Exception:  # noqa: BLE001
            pass
    parser = build_parser()
    argv = sys.argv[1:]
    args = parser.parse_args(argv)
    if args.cmd is None:  # kein Befehl angegeben -> Standardmodus 'auto' mit seinen Vorgabewerten
        args = parser.parse_args(argv + ["auto"])
    try:
        return run(args)
    except KeyboardInterrupt:
        say("\nAbgebrochen.")
        return 130
    except BlockedError as exc:
        try:
            BLOCK_FILE.write_text(datetime.now().isoformat(timespec="seconds"), encoding="utf-8")
            log_event({"event": "blocked", "detail": str(exc)})
        except OSError:
            pass
        say(f"\nSTOPP: {exc}")
        say("Das Script sendet jetzt nichts mehr. Bitte ca. "
            f"{BLOCK_COOLDOWN_MIN // 60} Stunden warten und kleinanzeigen.de zwischendurch im normalen "
            "Browser öffnen. Erst wenn das wieder normal geht, neu starten. Mehr Infos: "
            "themen.kleinanzeigen.de/ip-eingeschraenkt")
        say("Falls gerade eine Anzeige veröffentlicht wurde: 'Meine Anzeigen' prüfen (evtl. Duplikat, "
            "die alte Anzeige wurde in diesem Fall nicht gelöscht).")
        return 2
    except ReinsertError as exc:
        say(f"\nFEHLER: {exc}")
        return 1
    except PWError as exc:
        if browser_closed(exc):
            say("\nDas Browserfenster wurde geschlossen. Bitte lass es offen, solange das Script läuft.")
        elif "Executable doesn't exist" in str(exc):
            say("\nBrowser nicht gefunden. Installiere Chrome, Brave oder Edge, oder führe aus: "
                "python -m playwright install chromium")
        else:
            say(f"\nFEHLER: {error_text(exc)}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
