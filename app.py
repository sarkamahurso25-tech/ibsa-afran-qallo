import os
import io
import csv
import json
import uuid
from datetime import datetime
from functools import wraps
from flask import (
    redirect,
    Flask, render_template, request, redirect, url_for,
    session, Response, send_from_directory, jsonify
)

app = Flask(__name__)

@app.before_request
def intercept_cover_save_before_staff():
    if request.method == "POST" and (
        request.path == "/upload_cover"
        or "cover_file" in request.files
        or ("cover_url" in request.form and not request.form.get("username") and not request.form.get("full_name"))
    ):
        f = request.files.get("cover_file")
        url = save_cover_upload_file(f) if "save_cover_upload_file" in globals() else None
        form_url = (request.form.get("cover_url") or "").strip()
        final_url = url or form_url
        if final_url:
            _persist_cover_url(final_url)
        if request.path == "/upload_cover" and (
            request.headers.get("X-Requested-With") == "XMLHttpRequest"
            or "application/json" in (request.headers.get("Accept") or "")
        ):
            return jsonify({"ok": True, "cover_url": final_url or ""})
        return redirect(request.referrer or "/")

def save_item_upload_file(file_storage):
    if not file_storage or not getattr(file_storage, "filename", ""):
        return None
    ext = os.path.splitext(file_storage.filename)[1].lower()
    if ext not in [".jpg", ".jpeg", ".png", ".webp", ".gif"]:
        ext = ".jpg"
    up_dir = os.path.join("static", "uploads", "items")
    os.makedirs(up_dir, exist_ok=True)
    fname = f"item_{uuid.uuid4().hex[:12]}{ext}"
    fpath = os.path.join(up_dir, fname)
    file_storage.save(fpath)
    return f"/static/uploads/items/{fname}"


@app.before_request
def attach_uploaded_image_to_new_item():
    if request.method == "POST" and request.files:
        img_file = (
            request.files.get("item_image")
            or request.files.get("image")
            or request.files.get("photo")
            or request.files.get("product_image")
        )
        if img_file and getattr(img_file, "filename", ""):
            saved_url = save_item_upload_file(img_file)
            if saved_url:
                try:
                    form_mut = request.form.copy()
                    for k in ("image_url", "photo_url", "image", "item_image_url"):
                        form_mut[k] = saved_url
                    request.form = form_mut
                except Exception:
                    pass
                try:
                    if "db" in globals() and isinstance(db, dict):
                        for list_key in ("items", "stock", "products", "inventory", "store_items"):
                            lst = db.get(list_key)
                            if isinstance(lst, list) and len(lst) > 0:
                                last_item = lst[-1]
                                if isinstance(last_item, dict):
                                    last_item.setdefault("image_url", saved_url)
                                    last_item.setdefault("photo_url", saved_url)
                                    last_item.setdefault("image", saved_url)
                        if "save_db" in globals() and callable(save_db):
                            save_db(db)
                except Exception:
                    pass

import os, uuid
from flask import request, jsonify

def _persist_cover_url(final_url):
    if not final_url:
        return False
    saved = False
    try:
        cur_db = None
        if "db" in globals() and isinstance(globals()["db"], dict):
            cur_db = globals()["db"]
        elif "load_db" in globals() and callable(globals()["load_db"]):
            cur_db = globals()["load_db"]()
        if isinstance(cur_db, dict):
            cur_db.setdefault("config", {})["cover_url"] = final_url
            if "db" in globals() and isinstance(globals()["db"], dict):
                globals()["db"].setdefault("config", {})["cover_url"] = final_url
            if "save_db" in globals() and callable(globals()["save_db"]):
                globals()["save_db"](cur_db)
                saved = True
    except Exception:
        pass
    return saved

def save_cover_upload_file(file_storage):
    if not file_storage or not getattr(file_storage, "filename", ""):
        return None
    ext = os.path.splitext(file_storage.filename)[1].lower()
    if ext not in [".jpg", ".jpeg", ".png", ".webp", ".gif"]:
        ext = ".jpg"
    up_dir = os.path.join("static", "uploads")
    os.makedirs(up_dir, exist_ok=True)
    fname = f"cover_{uuid.uuid4().hex[:12]}{ext}"
    fpath = os.path.join(up_dir, fname)
    file_storage.save(fpath)
    # Also update static/cover.jpg if jpg/jpeg
    try:
        with open(fpath, "rb") as src, open(os.path.join("static", "cover.jpg"), "wb") as dst:
            dst.write(src.read())
    except Exception:
        pass
    return f"/static/uploads/{fname}"
app.secret_key = os.environ.get("SECRET_KEY", "pro-2026")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
PHOTO_DIR = os.path.join(DATA_DIR, "staff_photos")
CHAT_DIR = os.path.join(DATA_DIR, "chat_media")
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(PHOTO_DIR, exist_ok=True)
os.makedirs(CHAT_DIR, exist_ok=True)
DB_FILE = os.path.join(DATA_DIR, "_db.json")

DEFAULT_DB = {
    "auth": {
        "username": "admin",
        "password": "123",
    },
    "users": [
        {
            "id": 1,
            "username": "admin",
            "password": "123",
            "full_name": "Bulchaa / Manager",
            "phone": "",
            "photo": "",
            "role": "admin",
            "location": "Waajjira Gidduu",
            "active": True,
        },
        {
            "id": 2,
            "username": "seller1",
            "password": "123",
            "full_name": "Hojjetaa Gurgurtaa 1",
            "phone": "+251900000000",
            "photo": "",
            "role": "seller",
            "location": "Garaa / Damee 1",
            "active": True,
        },
    ],
    "customers": [
        {
            "id": 1,
            "name": "Maamila Waliigalaa",
            "phone": "+251911000000",
            "location": "Dire Dawa",
            "pin": "1111",
        }
    ],
    "config": {
        "org_name": "System",
        "cover_url": "",
        "admin_title": "Bulchaa / Manager",
        "currency": "ETB",
        "low_stock_threshold": 10.0,
        "btn_color": "#d97706",
        "text_color": "",
    },
    "items": [],
    "stock_history": [],
    "sales": [],
    "orders": [],
    "credits": [],
    "chat_messages": [
        {
            "id": 1,
            "sender": "admin",
            "sender_role": "admin",
            "text": "Baga nagaan dhuftan! Gurgurtaa, ajaja maamilaa, fi liqii asirratti wal-qunnamuu dandeessu.",
            "media_file": "",
            "media_type": "text",
            "media_name": "",
            "timestamp": "2026-12-14 12:00:00",
        }
    ],
    "notifications": [
        {
            "id": 1,
            "kind": "SALE",
            "title": "Gurgurtaa Jalqabaa",
            "detail": "seller1 (Garaa / Damee 1) -> Siminto (Dangote) x10.0 = 17000.0 ETB (Bu'aa: 1500.0 ETB)",
            "read": False,
            "timestamp": "2026-12-14 09:15:00",
        }
    ],
    "gps_logs": [],
}

def get_lang() -> str:
    q_lang = request.args.get("lang")
    if q_lang:
        lang = q_lang.strip().upper()
        if lang in {"OM", "AM", "SO", "EN"}:
            session["lang"] = lang
            return lang
    s_lang = (session.get("lang") or "OM").strip().upper()
    if s_lang not in {"OM", "AM", "SO", "EN"}:
        s_lang = "OM"
    session["lang"] = s_lang
    return s_lang

def deep_default():
    return json.loads(json.dumps(DEFAULT_DB))

def safe_float(val, default=0.0):
    try:
        if val is None or str(val).strip() == "":
            return float(default)
        return float(val)
    except Exception:
        return float(default)

def earth_url(lat, lon):
    return f"https://earth.google.com/web/@{lat},{lon},300a,35y,0h,0t,0r"

MERCHANTS_DIR = os.path.join(DATA_DIR, "merchants")
os.makedirs(MERCHANTS_DIR, exist_ok=True)
SUPER_MERCHANT_KEY = os.environ.get("IBSA_SUPER_KEY", "ibsa-super-2026")
MERCHANTS_INDEX = os.path.join(DATA_DIR, "_merchants.json")

def _slugify_merchant(val):
    s = "".join(ch.lower() if ch.isalnum() else "-" for ch in (val or "").strip())
    while "--" in s:
        s = s.replace("--", "-")
    s = s.strip("-")
    return s[:48] or "default-shop"

def load_merchants_index():
    default_idx = [{
        "slug": "main",
        "name": "SIRNA DALDALA",
        "owner": "admin",
        "created_at": now_ts() if "now_ts" in globals() else "2026-01-01 00:00:00",
    }]
    if not os.path.exists(MERCHANTS_INDEX):
        with open(MERCHANTS_INDEX, "w", encoding="utf-8") as f:
            json.dump(default_idx, f, indent=2, ensure_ascii=False)
        return default_idx
    try:
        with open(MERCHANTS_INDEX, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list) and data:
            return data
    except Exception:
        pass
    return default_idx

def save_merchants_index(rows):
    with open(MERCHANTS_INDEX, "w", encoding="utf-8") as f:
        json.dump(rows, f, indent=2, ensure_ascii=False)

def get_merchant_slug():
    try:
        slug = (session.get("merchant_slug") or "").strip()
    except Exception:
        slug = ""
    return _slugify_merchant(slug) if slug else "main"

def get_merchant_db_file(slug=None):
    m_slug = _slugify_merchant(slug or get_merchant_slug())
    if m_slug == "main":
        return DB_FILE
    m_dir = os.path.join(MERCHANTS_DIR, m_slug)
    os.makedirs(m_dir, exist_ok=True)
    return os.path.join(m_dir, "_db.json")

def load_db():
    base = deep_default()
    db_path = get_merchant_db_file()
    if not os.path.exists(db_path):
        save_db(base)
        return base
    try:
        with open(db_path, "r", encoding="utf-8") as f:
            d = json.load(f)
        if not isinstance(d, dict):
            return base
        for k, v in base.items():
            if k not in d or d[k] is None:
                d[k] = v
        if not isinstance(d.get("config"), dict):
            d["config"] = base["config"]
        for k, v in base["config"].items():
            if k not in d["config"]:
                d["config"][k] = v
        if not isinstance(d.get("auth"), dict):
            d["auth"] = base["auth"]
        if not isinstance(d.get("users"), list) or not d["users"]:
            d["users"] = base["users"]
        for list_key in ("customers", "items", "stock_history", "sales", "orders", "credits", "chat_messages", "notifications", "gps_logs"):
            if not isinstance(d.get(list_key), list):
                d[list_key] = base[list_key]
            return _strip_default_seed_if_unrequested(d)
    except Exception:
        return base


def _sync_unified_after_item_delete(db):
    try:
        data_dir = os.environ.get("IBSA_DATA_DIR") or ("/tmp/ibsa_data" if os.path.isdir("/tmp") else DATA_DIR)
        os.makedirs(data_dir, exist_ok=True)
        store_path = os.path.join(data_dir, "unified_commerce_store.json")
        state = {
            "items": db.get("items") if isinstance(db.get("items"), list) else [],
            "stock": db.get("stock_history") if isinstance(db.get("stock_history"), list) else [],
            "sales": db.get("sales") if isinstance(db.get("sales"), list) else [],
        }
        with open(store_path, "w", encoding="utf-8") as sf:
            json.dump(state, sf, ensure_ascii=False, indent=2)
    except Exception:
        pass


def _record_cashbook_and_sync(db, entry_type, amount, note, ref_code="", ref_item=""):
    if not isinstance(db.get("cash_book"), list):
        db["cash_book"] = []
    db["cash_book"].insert(0, {
        "id": next_id(db["cash_book"]),
        "type": entry_type,
        "amount": round(safe_float(amount, 0.0), 2),
        "code": ref_code or "",
        "item_name": ref_item or "",
        "note": note or "",
        "timestamp": now_ts(),
    })
    try:
        _sync_unified_after_item_delete(db)
    except Exception:
        pass


def _strip_default_seed_if_unrequested(d):
    if not isinstance(d, dict):
        return d
    for k in ("items", "sales", "stock_history"):
        if not isinstance(d.get(k), list):
            d[k] = []
    return d

def save_db(d):
    db_path = get_merchant_db_file()
    with open(db_path, "w", encoding="utf-8") as f:
        json.dump(d, f, indent=2, ensure_ascii=False)

def next_id(rows):
    if not isinstance(rows, list) or not rows:
        return 1
    return max([int(r.get("id", 0) or 0) for r in rows], default=0) + 1

def now_ts():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def add_notification(db, kind, title, detail):
    db["notifications"].insert(0, {
        "id": next_id(db["notifications"]),
        "kind": kind,
        "title": title,
        "detail": detail,
        "read": False,
        "timestamp": now_ts(),
    })
    db["notifications"] = db["notifications"][:100]

def save_uploaded_file(file_storage, target_dir, allowed_exts=None):
    if not file_storage or not file_storage.filename:
        return "", ""
    orig = os.path.basename(file_storage.filename)
    ext = os.path.splitext(orig)[1].lower()
    if allowed_exts and ext not in allowed_exts:
        ext = ext or ".bin"
    fname = f"{uuid.uuid4().hex}{ext}"
    file_storage.save(os.path.join(target_dir, fname))
    return fname, orig

def detect_media_type(ext):
    ext = (ext or "").lower()
    if ext in (".jpg", ".jpeg", ".png", ".gif", ".webp"):
        return "image"
    if ext in (".mp4", ".webm", ".mov", ".m4v", ".3gp"):
        return "video"
    if ext:
        return "doc"
    return "text"

def is_staff_logged():
    return bool(session.get("logged_in"))

def is_customer_logged():
    return bool(session.get("customer_logged_in"))

def any_logged():
    return is_staff_logged() or is_customer_logged()

def is_manager():
    return is_staff_logged() and session.get("role") == "admin"

def staff_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not is_staff_logged():
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

def manager_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not is_staff_logged():
            return redirect(url_for("login"))
        if not is_manager():
            return redirect(url_for("sales"))
        return fn(*args, **kwargs)
    return wrapper

def any_login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not any_logged():
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

def filter_sales_by_period(sales_list, period, seller_filter="ALL"):
    if period not in ("day", "week", "month", "year", "all"):
        period = "all"
    now = datetime.now()
    cur_yr, cur_wk, _ = now.isocalendar()
    out = []
    for s in sales_list:
        s_seller = str(s.get("seller") or "admin")
        if seller_filter and seller_filter != "ALL" and s_seller != seller_filter:
            continue
        ts_str = str(s.get("timestamp") or "")
        dt = None
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
            try:
                dt = datetime.strptime(ts_str, fmt)
                break
            except Exception:
                pass
        if period == "all" or dt is None:
            out.append(s)
        elif period == "day" and dt.strftime("%Y-%m-%d") == now.strftime("%Y-%m-%d"):
            out.append(s)
        elif period == "week":
            yr, wk, _ = dt.isocalendar()
            if yr == cur_yr and wk == cur_wk:
                out.append(s)
        elif period == "month" and dt.strftime("%Y-%m") == now.strftime("%Y-%m"):
            out.append(s)
        elif period == "year" and dt.strftime("%Y") == now.strftime("%Y"):
            out.append(s)
    return out

def ui_context(db, page, msg=None, err=None, extra=None):
    lang = request.args.get("lang") or session.get("lang", "OM")
    if lang not in ("OM", "AM", "SO", "EN"):
        lang = "OM"
    session["lang"] = lang

    theme = request.args.get("theme") or session.get("theme", "light")
    if theme not in ("light", "dark"):
        theme = "light"
    session["theme"] = theme

    btn_color = session.get("btn_color") or db["config"].get("btn_color") or "#d97706"
    text_color = session.get("text_color") if "text_color" in session else (db["config"].get("text_color") or "")
    low_th = safe_float(db["config"].get("low_stock_threshold"), 10.0)

    items_list = db.get("items", [])
    sales_list = db.get("sales", [])
    users_list = db.get("users", [])
    gps_list = db.get("gps_logs", [])
    notifs = db.get("notifications", [])
    unread_count = sum(1 for n in notifs if not n.get("read"))

    low_items = [it for it in items_list if safe_float(it.get("qty"), 0.0) <= low_th]
    total_stock_qty = sum(safe_float(it.get("qty"), 0.0) for it in items_list)
    total_stock_buy_val = sum(safe_float(it.get("qty"), 0.0) * safe_float(it.get("buy_price"), 0.0) for it in items_list)
    total_sales_amt = sum(safe_float(s.get("total"), 0.0) for s in sales_list)
    total_profit_amt = sum(safe_float(s.get("profit"), 0.0) for s in sales_list)

    if is_staff_logged():
        cur_u = session.get("user", db["auth"]["username"])
        u_rec = next((u for u in users_list if u.get("username") == cur_u), {})
        cur_phone = u_rec.get("phone", "")
        cur_photo = u_rec.get("photo", "")
        cur_loc = session.get("location", u_rec.get("location", "Waajjira Gidduu"))
    elif is_customer_logged():
        cur_u = session.get("customer_name", "Customer")
        cur_phone = session.get("customer_phone", "")
        cur_photo = ""
        cur_loc = session.get("customer_location", "Bakka Maamilaa")
    else:
        cur_u = db["auth"]["username"]
        cur_phone = ""
        cur_photo = ""
        cur_loc = ""

    latest_gps_by_user = {}
    for g in gps_list:
        gu = g.get("user") or "admin"
        if gu not in latest_gps_by_user:
            lat = safe_float(g.get("lat"), 0.0)
            lon = safe_float(g.get("lon"), 0.0)
            latest_gps_by_user[gu] = {**g, "earth_url": earth_url(lat, lon)}

    enriched_gps = []
    for g in gps_list[:20]:
        lat = safe_float(g.get("lat"), 0.0)
        lon = safe_float(g.get("lon"), 0.0)
        enriched_gps.append({**g, "earth_url": earth_url(lat, lon)})

    ctx = {
        "db": db,
        "page": page,
        "lang": lang,
        "theme": theme,
        "btn_color": btn_color,
        "text_color": text_color,
        "msg": msg,
        "err": err,
        "low_th": low_th,
        "low_items": low_items,
        "total_stock_qty": round(total_stock_qty, 2),
        "total_stock_buy_val": round(total_stock_buy_val, 2),
        "total_sales_amt": round(total_sales_amt, 2),
        "total_profit_amt": round(total_profit_amt, 2),
        "logged_in": any_logged(),
        "staff_logged": is_staff_logged(),
        "customer_logged": is_customer_logged(),
        "is_manager": is_manager(),
        "current_user": cur_u,
        "current_phone": cur_phone,
        "current_photo": cur_photo,
        "current_location": cur_loc,
        "latest_gps_by_user": latest_gps_by_user,
        "enriched_gps": enriched_gps,
        "notifications": notifs[:25],
        "unread_count": unread_count,
        "now_str": now_ts(),
    }
    if extra:
        ctx.update(extra)
    return ctx

@app.route("/staff-photo/<path:filename>")
@any_login_required
def staff_photo(filename):
    return send_from_directory(PHOTO_DIR, os.path.basename(filename))

@app.route("/chat-media/<path:filename>")
@any_login_required
def chat_media(filename):
    return send_from_directory(CHAT_DIR, os.path.basename(filename))

@app.route("/m/<slug>")
def open_merchant_link(slug):
    cur_lang = get_lang()
    clean_slug = _slugify_merchant(slug)
    rows = load_merchants_index()
    m_rec = next((r for r in rows if r.get("slug") == clean_slug), None)
    if not m_rec:
        m_rec = {
            "slug": clean_slug,
            "name": clean_slug.replace("-", " ").upper(),
            "owner": "admin",
            "admin_pass": "123",
            "created_at": now_ts(),
        }
        rows.append(m_rec)
        save_merchants_index(rows)
    session.clear()
    session["merchant_slug"] = clean_slug
    session["lang"] = cur_lang
    db = load_db()
    changed = False
    if not db.get("config", {}).get("org_name") or db["config"]["org_name"] == "System":
        db.setdefault("config", {})["org_name"] = m_rec["name"]
        changed = True
    owner_u = (m_rec.get("owner") or "admin").strip() or "admin"
    owner_p = (m_rec.get("admin_pass") or "").strip()
    if owner_p:
        if (db.get("auth") or {}).get("username") != owner_u or (db.get("auth") or {}).get("password") != owner_p:
            db.setdefault("auth", {})["username"] = owner_u
            db["auth"]["password"] = owner_p
            changed = True
    if changed:
        save_db(db)
    return redirect(url_for("login", lang=cur_lang))


@app.route("/merchants", methods=["GET", "POST"])
def merchants_portal():
    lang = get_lang()
    i18n_m = {
        "OM": {
            "page_title": "Daldalttoota — SIRNA DALDALA",
            "heading": "SIRNA DALDALA — Link Addaa Daldalttootaa",
            "subtitle": "Daldalaan hunduu linkii fi data mataa isaa qabaata. Daldalaa haaraa uumi, edit godhi ykn haqi.",
            "err_key": "Hayyama hin qabdu! Link nama biraaf uumuuf Super Admin Key sirrii galchi.",
            "err_name": "Maqaa daldalaa galchi.",
            "err_exists": "Link '{slug}' duraan jira. Maqaa/slug biraa filadhu.",
            "msg_created": "Daldalaa '{name}' linkii '/m/{slug}' wajjin uumameera!",
            "err_not_found": "Daldalaan '{slug}' hin argamne.",
            "err_empty_name": "Maqaa daldalaa duwwaa ta'uu hin danda'u.",
            "msg_edited": "Daldalaa '{name}' (/m/{slug}) sirriitti edit ta'eera!",
            "err_main_del": "Daldalaan 'main' haqamuu hin danda'u.",
            "msg_deleted": "Daldalaan '/m/{slug}' haqameera.",
            "super_key_lbl": "Super Admin Key (Link Uumuuf Qofa)",
            "super_key_ph": "Super Admin Key",
            "m_name_lbl": "Maqaa Daldalaa / Suuqii",
            "m_name_ph": "Fakkeenya: Suuqii Diree / Abdi Mart",
            "slug_lbl": "Link Slug (Afaan Ingiliffaa / Lakkoofsa)",
            "slug_ph": "Fakkeenya: dire-mart (duwwaa yoo dhiiste maqaa irraa uuma)",
            "admin_user_lbl": "Admin Username Daldala Kanaa",
            "admin_pass_lbl": "Admin Password Daldala Kanaa",
            "admin_pass_ph": "Password",
            "create_btn": "+ Daldalaa Haaraa Uumi & Linkii Maddisiisi",
            "registered_hdr": "Daldalttoota Galmaa'an ({count})",
            "link_lbl": "Link",
            "user_lbl": "User",
            "copy_btn": "Copy Link",
            "open_btn": "Open Shop",
            "del_btn": "Delete",
            "del_confirm": "Daldalaa {name} (/m/{slug}) haquu barbaaddaa?",
            "edit_name_lbl": "Maqaa",
            "edit_user_lbl": "Username",
            "edit_pass_lbl": "Password Haaraa",
            "edit_pass_ph": "Kan duraa eeguuf duwwaa dhiisi",
            "save_edit_btn": "Save Edit",
        },
        "AM": {
            "page_title": "ነጋዴዎች — SIRNA DALDALA",
            "heading": "SIRNA DALDALA — የነጋዴዎች ልዩ ሊንክ",
            "subtitle": "እያንዳንዱ ነጋዴ የራሱ ሊንክ እና ዳታ ይኖረዋል። አዲስ ነጋዴ ይፍጠሩ፣ ያስተካክሉ ወይም ይሰርዙ።",
            "err_key": "ፈቃድ የለዎትም! ለሌላ ሰው ሊንክ ለመፍጠር ትክክለኛ Super Admin Key ያስገቡ።",
            "err_name": "የንግድ/ሱቅ ስም ያስገቡ።",
            "err_exists": "ሊንክ '{slug}' ቀድሞ አለ። ሌላ ስም/slug ይምረጡ።",
            "msg_created": "ነጋዴ '{name}' ከሊንክ '/m/{slug}' ጋር ተፈጥሯል!",
            "err_not_found": "ነጋዴ '{slug}' አልተገኘም።",
            "err_empty_name": "የነጋዴ ስም ባዶ መሆን አይችልም።",
            "msg_edited": "ነጋዴ '{name}' (/m/{slug}) በትክክል ተስተካክሏል!",
            "err_main_del": "'main' ነጋዴ መሰረዝ አይቻልም።",
            "msg_deleted": "ነጋዴ '/m/{slug}' ተሰርዟል።",
            "super_key_lbl": "Super Admin Key (ሊንክ ለመፍጠር ብቻ)",
            "super_key_ph": "Super Admin Key",
            "m_name_lbl": "የንግድ / የሱቅ ስም",
            "m_name_ph": "ለምሳሌ፡ ድሬ ማርት / አብዲ ሱቅ",
            "slug_lbl": "ሊንክ Slug (እንግሊዝኛ / ቁጥር)",
            "slug_ph": "ለምሳሌ፡ dire-mart (ባዶ ከተተወ ከስሙ ይፈጠራል)",
            "admin_user_lbl": "የዚህ ነጋዴ Admin Username",
            "admin_pass_lbl": "የዚህ ነጋዴ Admin Password",
            "admin_pass_ph": "Password",
            "create_btn": "+ አዲስ ነጋዴ ፍጠር እና ሊንክ አውጣ",
            "registered_hdr": "የተመዘገቡ ነጋዴዎች ({count})",
            "link_lbl": "ሊንክ",
            "user_lbl": "ተጠቃሚ",
            "copy_btn": "ሊንክ ቅዳ",
            "open_btn": "ሱቅ ክፈት",
            "del_btn": "ሰርዝ",
            "del_confirm": "ነጋዴ {name} (/m/{slug}) መሰረዝ ይፈልጋሉ?",
            "edit_name_lbl": "ስም",
            "edit_user_lbl": "Username",
            "edit_pass_lbl": "አዲስ Password",
            "edit_pass_ph": "የቀድሞውን ለማቆየት ባዶ ይተዉ",
            "save_edit_btn": "ለውጥ ያስቀምጡ",
        },
        "SO": {
            "page_title": "Ganacsatada — SIRNA DALDALA",
            "heading": "SIRNA DALDALA — Linkiga Gaarka ah ee Ganacsatada",
            "subtitle": "Ganacsade kastaa wuxuu leeyahay link iyo xog u gaar ah. Abuur, wax ka beddel ama tirtir.",
            "err_key": "Ogolaansho ma lihid! Geli Super Admin Key sax ah si aad link u abuurto.",
            "err_name": "Geli magaca ganacsiga / dukaanka.",
            "err_exists": "Linkiga '{slug}' horay ayuu u jiraa. Dooro magac/slug kale.",
            "msg_created": "Ganacsade '{name}' oo leh link '/m/{slug}' waa la abuuray!",
            "err_not_found": "Ganacsade '{slug}' lama helin.",
            "err_empty_name": "Magaca ganacsigu ma banaanaan karo.",
            "msg_edited": "Ganacsade '{name}' (/m/{slug}) si sax ah ayaa loo cusboonaysiiyay!",
            "err_main_del": "Ganacsadaha 'main' lama tirtiri karo.",
            "msg_deleted": "Ganacsade '/m/{slug}' waa la tirtiray.",
            "super_key_lbl": "Super Admin Key (Abuurista Linkiga Kaliya)",
            "super_key_ph": "Super Admin Key",
            "m_name_lbl": "Magaca Ganacsiga / Dukaanka",
            "m_name_ph": "Tusaale: Dire Mart / Abdi Shop",
            "slug_lbl": "Link Slug (Ingiriisi / Tiro)",
            "slug_ph": "Tusaale: dire-mart (haddii la banneeyo magaca ayaa laga sameeyaa)",
            "admin_user_lbl": "Admin Username-ka Ganacsigan",
            "admin_pass_lbl": "Admin Password-ka Ganacsigan",
            "admin_pass_ph": "Password",
            "create_btn": "+ Abuur Ganacsade Cusub & Soo Saar Link",
            "registered_hdr": "Ganacsatada Diiwaangashan ({count})",
            "link_lbl": "Link",
            "user_lbl": "Isticmaale",
            "copy_btn": "Koobiyee Link",
            "open_btn": "Fur Dukaanka",
            "del_btn": "Tirtir",
            "del_confirm": "Ma hubtaa inaad tirtirto {name} (/m/{slug})?",
            "edit_name_lbl": "Magaca",
            "edit_user_lbl": "Username",
            "edit_pass_lbl": "Password Cusub",
            "edit_pass_ph": "Bannee si aad u haysato kii hore",
            "save_edit_btn": "Kaydi Isbeddelka",
        },
        "EN": {
            "page_title": "Merchants — SIRNA DALDALA",
            "heading": "SIRNA DALDALA — Merchant Dedicated Links",
            "subtitle": "Each merchant has a dedicated link and isolated data. Create, edit, or delete a merchant.",
            "err_key": "Permission denied! Enter a valid Super Admin Key to create a merchant link.",
            "err_name": "Enter a merchant/shop name.",
            "err_exists": "Link '{slug}' already exists. Choose another name or slug.",
            "msg_created": "Merchant '{name}' created with link '/m/{slug}'!",
            "err_not_found": "Merchant '{slug}' not found.",
            "err_empty_name": "Merchant name cannot be empty.",
            "msg_edited": "Merchant '{name}' (/m/{slug}) updated successfully!",
            "err_main_del": "Merchant 'main' cannot be deleted.",
            "msg_deleted": "Merchant '/m/{slug}' deleted.",
            "super_key_lbl": "Super Admin Key (Required to Create Link)",
            "super_key_ph": "Super Admin Key",
            "m_name_lbl": "Merchant / Shop Name",
            "m_name_ph": "Example: Dire Mart / Abdi Shop",
            "slug_lbl": "Link Slug (Letters / Numbers)",
            "slug_ph": "Example: dire-mart (auto-generated if left blank)",
            "admin_user_lbl": "Merchant Admin Username",
            "admin_pass_lbl": "Merchant Admin Password",
            "admin_pass_ph": "Password",
            "create_btn": "+ Create Merchant & Generate Link",
            "registered_hdr": "Registered Merchants ({count})",
            "link_lbl": "Link",
            "user_lbl": "User",
            "copy_btn": "Copy Link",
            "open_btn": "Open Shop",
            "del_btn": "Delete",
            "del_confirm": "Delete merchant {name} (/m/{slug})?",
            "edit_name_lbl": "Name",
            "edit_user_lbl": "Username",
            "edit_pass_lbl": "New Password",
            "edit_pass_ph": "Leave blank to keep current password",
            "save_edit_btn": "Save Edit",
        },
    }
    tx = i18n_m.get(lang) or i18n_m["OM"]

    rows = load_merchants_index()
    msg = None
    err = None

    def _sync_merchant_db(slug_val, m_name_val, u_val, p_val):
        m_dir = os.path.join(MERCHANTS_DIR, slug_val)
        os.makedirs(m_dir, exist_ok=True)
        db_path = os.path.join(m_dir, "_db.json")
        if os.path.exists(db_path):
            try:
                with open(db_path, "r", encoding="utf-8") as f:
                    m_db = json.load(f)
            except Exception:
                m_db = deep_default()
        else:
            m_db = deep_default()
        m_db.setdefault("config", {})["org_name"] = m_name_val
        m_db.setdefault("auth", {})["username"] = u_val
        m_db["auth"]["password"] = p_val
        users = m_db.get("users") or []
        updated_user = False
        for usr in users:
            if usr.get("role") == "admin" or usr.get("id") == 1:
                usr["username"] = u_val
                usr["password"] = p_val
                usr["full_name"] = m_name_val
                usr["location"] = m_name_val
                usr["active"] = True
                updated_user = True
                break
        if not updated_user:
            users.insert(0, {
                "id": 1,
                "username": u_val,
                "password": p_val,
                "full_name": m_name_val,
                "phone": "",
                "photo": "",
                "location": m_name_val,
                "role": "admin",
                "active": True,
            })
        m_db["users"] = users
        with open(db_path, "w", encoding="utf-8") as mf:
            json.dump(m_db, mf, indent=2, ensure_ascii=False)

    if request.method == "POST":
        action_type = (request.form.get("m_action") or "create").strip().lower()
        s_key = (request.form.get("super_key") or "").strip()

        if action_type == "edit":
            target_slug = _slugify_merchant(request.form.get("target_slug") or "")
            new_name = (request.form.get("edit_name") or "").strip()
            new_user = (request.form.get("edit_user") or "admin").strip() or "admin"
            new_pass = (request.form.get("edit_pass") or "").strip()
            rec = next((r for r in rows if r.get("slug") == target_slug), None)
            if not rec:
                err = tx["err_not_found"].format(slug=target_slug)
            elif not new_name:
                err = tx["err_empty_name"]
            else:
                rec["name"] = new_name
                rec["owner"] = new_user
                if new_pass:
                    rec["admin_pass"] = new_pass
                save_merchants_index(rows)
                eff_pass = new_pass or rec.get("admin_pass") or "123"
                _sync_merchant_db(target_slug, new_name, new_user, eff_pass)
                msg = tx["msg_edited"].format(name=new_name, slug=target_slug)

        elif action_type == "delete":
            target_slug = _slugify_merchant(request.form.get("target_slug") or "")
            if not target_slug or target_slug == "main":
                err = tx["err_main_del"]
            else:
                new_rows = [r for r in rows if r.get("slug") != target_slug]
                if len(new_rows) == len(rows):
                    err = tx["err_not_found"].format(slug=target_slug)
                else:
                    rows = new_rows
                    save_merchants_index(rows)
                    m_dir = os.path.join(MERCHANTS_DIR, target_slug)
                    if os.path.isdir(m_dir):
                        shutil.rmtree(m_dir, ignore_errors=True)
                    if session.get("merchant_slug") == target_slug:
                        session.pop("merchant_slug", None)
                    msg = tx["msg_deleted"].format(slug=target_slug)

        else:
            m_name = (request.form.get("merchant_name") or "").strip()
            if s_key != SUPER_MERCHANT_KEY:
                err = tx["err_key"]
                m_name = ""
            if not err and not m_name:
                err = tx["err_name"]
            if not err:
                m_slug_raw = (request.form.get("merchant_slug") or m_name).strip()
                m_slug = _slugify_merchant(m_slug_raw)
                m_admin_u = (request.form.get("merchant_admin_user") or "admin").strip() or "admin"
                m_admin_p = (request.form.get("merchant_admin_pass") or "123").strip() or "123"
            if not err and any(r.get("slug") == m_slug for r in rows):
                err = tx["err_exists"].format(slug=m_slug)
            elif not err:
                rec = {
                    "slug": m_slug,
                    "name": m_name,
                    "owner": m_admin_u,
                    "admin_pass": m_admin_p,
                    "created_at": now_ts(),
                }
                rows.append(rec)
                save_merchants_index(rows)
                _sync_merchant_db(m_slug, m_name, m_admin_u, m_admin_p)
                msg = tx["msg_created"].format(name=m_name, slug=m_slug)

    base_url = request.host_url.rstrip("/")
    lang_q = f"?lang={lang}"
    html_rows = ""
    for r in rows:
        s_val = r.get("slug", "main")
        n_val = r.get("name", s_val)
        u_val = r.get("owner", "admin")
        link_full = f"{base_url}/m/{s_val}"
        confirm_msg = tx["del_confirm"].format(name=n_val, slug=s_val).replace('"', "&quot;")
        del_btn_html = "" if s_val == "main" else f"""
              <form method="POST" action="/merchants{lang_q}" style="display:inline;margin:0;" onsubmit="return confirm(&quot;{confirm_msg}&quot;);">
                <input type="hidden" name="m_action" value="delete" />
                <input type="hidden" name="target_slug" value="{s_val}" />
                <button type="submit" style="padding:7px 12px;border-radius:8px;border:1px solid #dc2626;background:#fee2e2;color:#991b1b;font-weight:700;cursor:pointer;">{tx["del_btn"]}</button>
              </form>"""
        html_rows += f"""
        <div style="padding:12px 14px;border:1px solid rgba(217,119,6,0.35);border-radius:12px;margin-bottom:12px;background:#fffbeb;">
          <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;">
            <div>
              <strong style="font-size:15px;color:#78350f;">{n_val}</strong>
              <div style="font-size:12px;color:#92400e;">{tx["link_lbl"]}: <code>{link_full}</code> &bull; {tx["user_lbl"]}: <code>{u_val}</code></div>
            </div>
            <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;">
              <button type="button" onclick="navigator.clipboard && navigator.clipboard.writeText(&quot;{link_full}&quot;)" style="padding:7px 12px;border-radius:8px;border:1px solid #d97706;background:#fef3c7;color:#78350f;font-weight:700;cursor:pointer;">{tx["copy_btn"]}</button>
              <a href="/m/{s_val}?lang={lang}" style="padding:7px 14px;border-radius:8px;background:#d97706;color:#fff;font-weight:800;text-decoration:none;">{tx["open_btn"]} &rarr;</a>
              {del_btn_html}
            </div>
          </div>
          <form method="POST" action="/merchants{lang_q}" style="margin-top:10px;padding-top:10px;border-top:1px dashed #fcd34d;display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:8px;align-items:end;">
            <input type="hidden" name="m_action" value="edit" />
            <input type="hidden" name="target_slug" value="{s_val}" />
            <div>
              <label style="font-size:11px;font-weight:700;color:#78350f;">{tx["edit_name_lbl"]}</label>
              <input type="text" name="edit_name" value="{n_val}" style="margin:2px 0 0;padding:7px 9px;" required />
            </div>
            <div>
              <label style="font-size:11px;font-weight:700;color:#78350f;">{tx["edit_user_lbl"]}</label>
              <input type="text" name="edit_user" value="{u_val}" style="margin:2px 0 0;padding:7px 9px;" required />
            </div>
            <div>
              <label style="font-size:11px;font-weight:700;color:#78350f;">{tx["edit_pass_lbl"]}</label>
              <input type="text" name="edit_pass" placeholder="{tx["edit_pass_ph"]}" style="margin:2px 0 0;padding:7px 9px;" />
            </div>
            <div>
              <button type="submit" style="width:100%;padding:8px 12px;border-radius:8px;border:1px solid #b45309;background:#fef3c7;color:#78350f;font-weight:800;cursor:pointer;">{tx["save_edit_btn"]}</button>
            </div>
          </form>
        </div>"""

    status_banner = ""
    if msg:
        status_banner = f'<div style="padding:10px 14px;border-radius:10px;background:#dcfce7;color:#166534;font-weight:700;margin-bottom:12px;">{msg}</div>'
    if err:
        status_banner = f'<div style="padding:10px 14px;border-radius:10px;background:#fee2e2;color:#991b1b;font-weight:700;margin-bottom:12px;">{err}</div>'

    lang_btns_html = "".join(
        f'<a href="/merchants?lang={code}" style="display:inline-flex;align-items:center;justify-content:center;'
        f'padding:6px 12px;border-radius:8px;text-decoration:none;font-size:12px;font-weight:800;'
        f'border:1.5px solid {"#b45309" if lang == code else "#d97706"};'
        f'background:{"#d97706" if lang == code else "#fef3c7"};'
        f'color:{"#ffffff" if lang == code else "#78350f"};cursor:pointer;">{label}</a>'
        for code, label in [("OM", "OM"), ("AM", "አማ"), ("SO", "SO"), ("EN", "EN")]
    )

    lang_bar = f"""
<div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:12px;">
  <div style="display:flex;gap:6px;flex-wrap:wrap;align-items:center;">
    {lang_btns_html}
  </div>
  <a href="/login?lang={lang}" style="font-size:12px;font-weight:800;color:#92400e;text-decoration:none;">&larr; Login</a>
</div>"""

    page_html = f"""<!doctype html>
<html lang="{lang.lower()}"><head><meta name="viewport" content="width=device-width,initial-scale=1"><title>{tx["page_title"]}</title>
<style>body{{font-family:sans-serif;background:#fef9e7;color:#1f2937;margin:0;padding:16px;}}.box{{max-width:820px;margin:0 auto;background:#fff;border:1.5px solid #f59e0b;border-radius:16px;padding:20px;box-shadow:0 8px 24px rgba(180,83,9,0.08);}}input{{width:100%;padding:10px;margin:6px 0 12px;border:1px solid #d97706;border-radius:8px;box-sizing:border-box;}}button.sub{{background:#d97706;color:#fff;border:none;padding:11px 18px;border-radius:10px;font-weight:800;cursor:pointer;width:100%;}}</style></head>
<body><div class="box">
{lang_bar}
<h2 style="margin:0 0 6px 0;color:#92400e;">{tx["heading"]}</h2>
<p style="margin:0 0 14px 0;font-size:13px;color:#4b5563;">{tx["subtitle"]}</p>
{status_banner}
<form method="POST" action="/merchants{lang_q}">
  <input type="hidden" name="m_action" value="create" />
  <label><strong>{tx["super_key_lbl"]}</strong></label>
  <input type="password" name="super_key" placeholder="{tx["super_key_ph"]}" required />
  <label><strong>{tx["m_name_lbl"]}</strong></label>
  <input name="merchant_name" placeholder="{tx["m_name_ph"]}" required />
  <label><strong>{tx["slug_lbl"]}</strong></label>
  <input name="merchant_slug" placeholder="{tx["slug_ph"]}" />
  <label><strong>{tx["admin_user_lbl"]}</strong></label>
  <input name="merchant_admin_user" placeholder="admin" value="admin" required />
  <label><strong>{tx["admin_pass_lbl"]}</strong></label>
  <input type="password" name="merchant_admin_pass" placeholder="{tx["admin_pass_ph"]}" required />
  <button type="submit" class="sub">{tx["create_btn"]}</button>
</form>
<hr style="margin:20px 0;border:none;border-top:1px solid #fde68a;">
<h3 style="margin:0 0 10px 0;color:#78350f;">{tx["registered_hdr"].format(count=len(rows))}</h3>
{html_rows}
</div></body></html>"""
    return page_html

@app.route("/cover")
def cover():
    lang = get_lang()
    return redirect(url_for("login", lang=lang))

@app.route("/login", methods=["GET", "POST"])
def login():
    db = load_db()
    err = None
    if request.method == "POST":
        login_mode = request.form.get("login_mode", "staff")
        if login_mode == "customer":
            cname = (request.form.get("cust_name") or "").strip()
            cphone = (request.form.get("cust_phone") or "").strip()
            cloc = (request.form.get("cust_location") or "").strip()
            if not cname or not cphone:
                err = "Maqaa fi lakkoofsa bilbila maamilaa galchi."
            else:
                existing = next((c for c in db.get("customers", []) if c.get("phone") == cphone), None)
                if not existing:
                    existing = {
                        "id": next_id(db["customers"]),
                        "name": cname,
                        "phone": cphone,
                        "location": cloc or "Bakka Maamilaa",
                        "pin": "1111",
                    }
                    db["customers"].append(existing)
                    save_db(db)
                elif cloc:
                    existing["location"] = cloc
                    save_db(db)
                session.clear()
                session["customer_logged_in"] = True
                session["customer_name"] = existing.get("name", cname)
                session["customer_phone"] = existing.get("phone", cphone)
                session["customer_location"] = cloc or existing.get("location", "Bakka Maamilaa")
                return redirect(url_for("shop"))
        else:
            u = (request.form.get("username") or "").strip()
            p = (request.form.get("password") or "").strip()
            matched = None
            for usr in db.get("users", []):
                uu = (usr.get("username") or "").strip()
                pp = (usr.get("password") or "").strip()
                if uu == u and pp == p and usr.get("active", True):
                    matched = usr
                    break
            auth_u = ((db.get("auth") or {}).get("username") or "admin").strip()
            auth_p = ((db.get("auth") or {}).get("password") or "123").strip()
            if not matched and ((u == auth_u and p == auth_p) or (u == "admin" and p == "123")):
                matched = {
                    "username": u,
                    "role": "admin",
                    "location": (db.get("config") or {}).get("admin_title", "Waajjira Gidduu"),
                }
            if matched:
                session.clear()
                session["logged_in"] = True
                session["user"] = matched.get("username")
                session["role"] = matched.get("role", "seller")
                session["location"] = matched.get("location", "Bakka Gurgurtaa")
                if session["role"] == "admin":
                    return redirect(url_for("dashboard"))
                return redirect(url_for("sales"))
            err = "Username ykn Password sirrii miti (Default Admin: admin / 123)."
    return render_template("index.html", **ui_context(db, "login", err=err))

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/notifications/read", methods=["POST"])
@manager_required
def notifications_read():
    db = load_db()
    for n in db.get("notifications", []):
        n["read"] = True
    save_db(db)
    return redirect(request.referrer or url_for("dashboard"))

@app.route("/style-quick", methods=["POST"])
@manager_required
def style_quick():
    db = load_db()
    b = (request.form.get("btn_color") or "").strip()
    t = (request.form.get("text_color") or "").strip()
    if b:
        db["config"]["btn_color"] = b
        session["btn_color"] = b
    db["config"]["text_color"] = t
    if t:
        session["text_color"] = t
    else:
        session.pop("text_color", None)
    save_db(db)
    return redirect(request.referrer or url_for("dashboard"))

@app.route("/gps-log", methods=["POST"])
@any_login_required
def gps_log():
    db = load_db()
    data = request.get_json(silent=True) or request.form
    lat = data.get("lat")
    lon = data.get("lon")
    acc = data.get("accuracy")
    if lat is not None and lon is not None:
        lat_f = round(safe_float(lat, 0.0), 6)
        lon_f = round(safe_float(lon, 0.0), 6)
        if is_staff_logged():
            cur_u = session.get("user", db["auth"]["username"])
            u_rec = next((u for u in db.get("users", []) if u.get("username") == cur_u), {})
            full_n = u_rec.get("full_name", cur_u)
            phone = u_rec.get("phone", "")
            loc = session.get("location", u_rec.get("location", ""))
        else:
            cur_u = session.get("customer_name", "Customer")
            full_n = f"Customer: {cur_u}"
            phone = session.get("customer_phone", "")
            loc = session.get("customer_location", "")
        entry = {
            "id": next_id(db["gps_logs"]),
            "user": cur_u,
            "full_name": full_n,
            "phone": phone,
            "location": loc,
            "lat": lat_f,
            "lon": lon_f,
            "accuracy": safe_float(acc, 0.0) if acc not in (None, "") else None,
            "timestamp": now_ts(),
        }
        db["gps_logs"].insert(0, entry)
        db["gps_logs"] = db["gps_logs"][:80]
        save_db(db)
        return jsonify({"ok": True, "entry": {**entry, "earth_url": earth_url(lat_f, lon_f)}})
    return jsonify({"ok": False}), 400

@app.route("/", methods=["GET", "POST"])
@app.route("/dashboard", methods=["GET", "POST"])
@manager_required
def dashboard():
    db = load_db()
    return render_template("index.html", **ui_context(db, "dashboard"))

@app.route("/items", methods=["GET", "POST"])
@manager_required
def items():
    db = load_db()
    msg = None
    err = None
    if request.method == "POST":
        action = request.form.get("action")
        if action == "add":
            code = (request.form.get("code") or "").strip() or f"IAQ-{100 + next_id(db['items'])}"
            name = (request.form.get("name") or "").strip()
            cat = (request.form.get("category") or "Meeshaa Ijaarsaa").strip()
            unit = (request.form.get("unit") or "Pcs").strip()
            buy_p = safe_float(request.form.get("buy_price"), 0.0)
            sell_p = safe_float(request.form.get("sell_price"), 0.0)
            qty = safe_float(request.form.get("qty"), 0.0)
            if not name:
                err = "Maqaa meeshaa galchi."
            else:
                db["items"].append({
                    "id": next_id(db["items"]),
                    "code": code,
                    "name": name,
                    "category": cat,
                    "unit": unit,
                    "buy_price": buy_p,
                    "sell_price": sell_p,
                    "qty": qty,
                })
                db["stock_history"].insert(0, {
                    "id": next_id(db["stock_history"]),
                    "code": code,
                    "item_name": name,
                    "type": "NEW_ITEM",
                    "change_qty": qty,
                    "after_qty": qty,
                    "note": f"Galmee haaraa ({session.get('user')})",
                    "timestamp": now_ts(),
                })
                save_db(db)
                msg = "Meeshaan haaraa fi gatii bittaa/gurgurtaa galmaa'eera."
        elif action == "edit":
            iid = int(safe_float(request.form.get("item_id"), 0))
            it = next((x for x in db["items"] if x.get("id") == iid), None)
            if it:
                old_qty = safe_float(it.get("qty"), 0.0)
                new_qty = safe_float(request.form.get("qty"), 0.0)
                it["code"] = (request.form.get("code") or it.get("code") or "").strip()
                it["name"] = (request.form.get("name") or it.get("name") or "").strip()
                it["category"] = (request.form.get("category") or it.get("category") or "Meeshaa Ijaarsaa").strip()
                it["unit"] = (request.form.get("unit") or it.get("unit") or "Pcs").strip()
                it["buy_price"] = safe_float(request.form.get("buy_price"), 0.0)
                it["sell_price"] = safe_float(request.form.get("sell_price"), 0.0)
                it["qty"] = new_qty
                diff = round(new_qty - old_qty, 4)
                db["stock_history"].insert(0, {
                    "id": next_id(db["stock_history"]),
                    "code": it["code"],
                    "item_name": it["name"],
                    "type": "EDIT",
                    "change_qty": diff,
                    "after_qty": new_qty,
                    "note": f"Gatii/Meeshaa fooyya'e ({session.get('user')})",
                    "timestamp": now_ts(),
                })
                save_db(db)
                msg = "Gatii bittaa/gurgurtaa fi meeshaan sirreeffameera."
        elif action == "delete":
            iid = int(safe_float(request.form.get("item_id"), 0))
            req_code = (request.form.get("code") or "").strip().lower()
            req_name = (request.form.get("name") or "").strip().lower()
            it = next(
                (x for x in db["items"] if x.get("id") == iid),
                None
            ) or next(
                (x for x in db["items"] if (req_code and str(x.get("code") or "").strip().lower() == req_code) or (req_name and str(x.get("name") or "").strip().lower() == req_name)),
                None
            )
            if it:
                iid = it.get("id")
                del_code = str(it.get("code") or "").strip().lower()
                del_name = str(it.get("name") or "").strip().lower()
                db["items"] = [x for x in db["items"] if x.get("id") != iid]
                if isinstance(db.get("sales"), list):
                    db["sales"] = [
                        s for s in db["sales"]
                        if not (
                            (isinstance(s, dict)) and (
                                (s.get("item_id") == iid)
                                or (del_code and str(s.get("code") or s.get("item_code") or "").strip().lower() == del_code)
                                or (del_name and str(s.get("item_name") or s.get("name") or s.get("item") or "").strip().lower() == del_name)
                            )
                        )
                    ]
                db["stock_history"].insert(0, {
                    "id": next_id(db["stock_history"]),
                    "code": it.get("code", ""),
                    "item_name": it.get("name", ""),
                    "type": "DELETE",
                    "change_qty": -safe_float(it.get("qty"), 0.0),
                    "after_qty": 0.0,
                    "note": "Meeshaan haqameera",
                    "timestamp": now_ts(),
                })
                if not db.get("items"):
                    db["sales"] = []
                save_db(db)
                _sync_unified_after_item_delete(db)
                msg = "Meeshaan haqameera."

    edit_id = request.args.get("edit_id", type=int)
    edit_item = next((x for x in db["items"] if x.get("id") == edit_id), None) if edit_id else None
    return render_template("index.html", **ui_context(db, "items", msg, err, {"edit_item": edit_item}))

@app.route("/stock", methods=["GET", "POST"])
@manager_required
def stock():
    db = load_db()
    msg = None
    err = None
    if request.method == "POST":
        iid = int(safe_float(request.form.get("item_id"), 0))
        add_q = safe_float(request.form.get("add_qty"), 0.0)
        note = (request.form.get("note") or "Kuusaa dabaluu").strip()
        it = next((x for x in db["items"] if x.get("id") == iid), None)
        if not it or add_q == 0:
            err = "Meeshaa fi baay'ina sirrii galchi."
        elif safe_float(it.get("qty"), 0.0) + add_q < 0:
            err = "Baay'inni kuusaa zeeroo gadi ta'uu hin danda'u."
        else:
            it["qty"] = round(safe_float(it.get("qty"), 0.0) + add_q, 4)
            ev_type = "STOCK_IN" if add_q > 0 else "STOCK_OUT"
            db["stock_history"].insert(0, {
                "id": next_id(db["stock_history"]),
                "code": it.get("code", ""),
                "item_name": it.get("name", ""),
                "type": ev_type,
                "change_qty": add_q,
                "after_qty": it["qty"],
                "note": note,
                "timestamp": now_ts(),
            })
            cb_amt = abs(add_q) * safe_float(it.get("buy_price"), 0.0)
            cb_type = "CASH_OUT (STOCK_IN)" if add_q > 0 else "CASH_ADJ (STOCK_OUT)"
            _record_cashbook_and_sync(db, cb_type, cb_amt, note, it.get("code", ""), it.get("name", ""))
            if safe_float(it.get("qty"), 0.0) <= 0:
                iid_del = it.get("id")
                del_code = str(it.get("code") or "").strip().lower()
                del_name = str(it.get("name") or "").strip().lower()
                db["items"] = [x for x in db["items"] if x.get("id") != iid_del]
                if isinstance(db.get("sales"), list):
                    db["sales"] = [
                        s for s in db["sales"]
                        if not (
                            isinstance(s, dict) and (
                                s.get("item_id") == iid_del
                                or (del_code and str(s.get("code") or s.get("item_code") or "").strip().lower() == del_code)
                                or (del_name and str(s.get("item_name") or s.get("name") or s.get("item") or "").strip().lower() == del_name)
                            )
                        )
                    ]
                if not db.get("items"):
                    db["sales"] = []
                try:
                    _sync_unified_after_item_delete(db)
                except Exception:
                    pass
            save_db(db)
            msg = "Kuusaan haaromfameera."
    return render_template("index.html", **ui_context(db, "stock", msg, err))

@app.route("/sales", methods=["GET", "POST"])
@staff_required
def sales():
    db = load_db()
    msg = None
    err = None
    cur_user = session.get("user", "admin")
    cur_loc = session.get("location", "Bakka Gurgurtaa")
    cur_currency = db["config"].get("currency", "ETB")

    if request.method == "POST":
        iid = int(safe_float(request.form.get("item_id"), 0))
        customer = (request.form.get("customer") or "Maamila Waliigalaa").strip()
        qty = safe_float(request.form.get("qty"), 0.0)
        custom_price = request.form.get("unit_price")
        it = next((x for x in db["items"] if x.get("id") == iid), None)
        if not it:
            err = "Meeshaan hin argamne."
        elif qty <= 0 or qty > safe_float(it.get("qty"), 0.0):
            err = f"Stock gahaa hin jiru ({it.get('name')} kuusaa keessa {it.get('qty')} {it.get('unit')} qofa jira)."
        else:
            u_price = safe_float(custom_price, safe_float(it.get("sell_price"), 0.0))
            if u_price <= 0:
                u_price = safe_float(it.get("sell_price"), 0.0)
            b_price = safe_float(it.get("buy_price"), 0.0)
            total = round(qty * u_price, 2)
            profit = round(qty * (u_price - b_price), 2)
            it["qty"] = round(safe_float(it.get("qty"), 0.0) - qty, 4)
            ts = now_ts()
            db["sales"].insert(0, {
                "id": next_id(db["sales"]),
                "code": it.get("code", ""),
                "item_name": it.get("name", ""),
                "customer": customer,
                "seller": cur_user,
                "location": cur_loc,
                "qty": qty,
                "unit": it.get("unit", "Pcs"),
                "unit_price": u_price,
                "buy_price": b_price,
                "total": total,
                "profit": profit,
                "timestamp": ts,
            })
            db["stock_history"].insert(0, {
                "id": next_id(db["stock_history"]),
                "code": it.get("code", ""),
                "item_name": it.get("name", ""),
                "type": "SALE",
                "change_qty": -qty,
                "after_qty": it["qty"],
                "note": f"Gurgurtaa ({cur_user} - {cur_loc}) -> {customer}",
                "timestamp": ts,
            })
            add_notification(
                db,
                "SALE",
                f"Gurgurtaa Raawwatame ({cur_user})",
                f"{cur_user} [{cur_loc}] -> {it.get('name')} ({qty} {it.get('unit')}) | Maamila: {customer} | Waliigala: {total} {cur_currency} | Bu'aa: {profit} {cur_currency}",
            )
            save_db(db)
            msg = f"Gurgurtiin galmaa'ee Notification Admin ga'eera! Waliigala: {total} {cur_currency} | Bu'aa: {profit} {cur_currency}"

    visible_sales = db.get("sales", []) if is_manager() else [
        s for s in db.get("sales", []) if s.get("seller") == cur_user
    ]
    return render_template("index.html", **ui_context(db, "sales", msg, err, {"visible_sales": visible_sales}))

@app.route("/shop", methods=["GET", "POST"])
@any_login_required
def shop():
    db = load_db()
    msg = None
    err = None
    cur_currency = db["config"].get("currency", "ETB")
    cust_name = session.get("customer_name") or session.get("user") or "Maamila"
    cust_phone = session.get("customer_phone") or ""
    cust_loc = session.get("customer_location") or session.get("location") or ""

    if request.method == "POST":
        iid = int(safe_float(request.form.get("item_id"), 0))
        qty = safe_float(request.form.get("qty"), 1.0)
        cname = (request.form.get("order_customer") or cust_name).strip()
        cphone = (request.form.get("order_phone") or cust_phone).strip()
        cloc = (request.form.get("order_location") or cust_loc).strip()
        cnote = (request.form.get("order_note") or "").strip()
        it = next((x for x in db["items"] if x.get("id") == iid), None)
        if not it or qty <= 0:
            err = "Meeshaa fi baay'ina sirrii filadhu."
        elif not cloc:
            err = "Iddoo / Bakka geessisuu barbaaddu galchi."
        else:
            u_price = safe_float(it.get("sell_price"), 0.0)
            est_total = round(qty * u_price, 2)
            order_obj = {
                "id": next_id(db["orders"]),
                "item_id": it.get("id"),
                "code": it.get("code", ""),
                "item_name": it.get("name", ""),
                "customer": cname,
                "phone": cphone,
                "location": cloc,
                "qty": qty,
                "unit": it.get("unit", "Pcs"),
                "unit_price": u_price,
                "est_total": est_total,
                "note": cnote,
                "status": "PENDING",
                "timestamp": now_ts(),
            }
            db["orders"].insert(0, order_obj)
            add_notification(
                db,
                "ORDER",
                f"Ajaja Meeshaa Haaraa ({cname})",
                f"{cname} ({cphone or '-'}) @ {cloc} -> {it.get('name')} x{qty} {it.get('unit')} (~{est_total} {cur_currency})",
            )
            save_db(db)
            msg = f"Ajajni keessan ergameera! ({it.get('name')} x{qty} -> {cloc})"

    my_orders = db.get("orders", []) if is_staff_logged() else [
        o for o in db.get("orders", []) if o.get("customer") == cust_name or (cust_phone and o.get("phone") == cust_phone)
    ]
    return render_template("index.html", **ui_context(db, "shop", msg, err, {
        "my_orders": my_orders,
        "cust_name": cust_name,
        "cust_phone": cust_phone,
        "cust_loc": cust_loc,
    }))

@app.route("/credits", methods=["GET", "POST"])
@staff_required
def credits():
    db = load_db()
    msg = None
    err = None
    cur_user = session.get("user", "admin")
    cur_currency = db["config"].get("currency", "ETB")

    if request.method == "POST":
        action = request.form.get("action")
        if action == "add_credit":
            ctype = "ITEM" if request.form.get("credit_type") == "ITEM" else "CASH"
            party = (request.form.get("party_name") or "").strip()
            phone = (request.form.get("phone") or "").strip()
            note = (request.form.get("note") or "").strip()
            ts = now_ts()

            if not party:
                err = "Maqaa nama/maamila liqii fudhate galchi."
            elif ctype == "ITEM":
                iid = int(safe_float(request.form.get("item_id"), 0))
                qty = safe_float(request.form.get("qty"), 0.0)
                it = next((x for x in db["items"] if x.get("id") == iid), None)
                if not it or qty <= 0:
                    err = "Meeshaa fi baay'ina liqii galchi."
                elif qty > safe_float(it.get("qty"), 0.0):
                    err = f"Kuusaa keessa {it.get('qty')} {it.get('unit')} qofa jira."
                else:
                    u_price = safe_float(it.get("sell_price"), 0.0)
                    principal = round(qty * u_price, 2)
                    it["qty"] = round(safe_float(it.get("qty"), 0.0) - qty, 4)
                    db["credits"].insert(0, {
                        "id": next_id(db["credits"]),
                        "credit_type": "ITEM",
                        "party_name": party,
                        "phone": phone,
                        "item_name": it.get("name", ""),
                        "qty": qty,
                        "remaining_qty": qty,
                        "unit": it.get("unit", "Pcs"),
                        "principal_amount": principal,
                        "paid_amount": 0.0,
                        "remaining_amount": principal,
                        "status": "OPEN",
                        "note": note,
                        "created_by": cur_user,
                        "timestamp": ts,
                        "repayments": [],
                    })
                    db["stock_history"].insert(0, {
                        "id": next_id(db["stock_history"]),
                        "code": it.get("code", ""),
                        "item_name": it.get("name", ""),
                        "type": "CREDIT_OUT",
                        "change_qty": -qty,
                        "after_qty": it["qty"],
                        "note": f"Liqii meeshaa -> {party}",
                        "timestamp": ts,
                    })
                    save_db(db)
                    msg = f"Liqiin meeshaa ({it.get('name')} x{qty}) galmaa'eera."
            else:
                amt = safe_float(request.form.get("amount"), 0.0)
                if amt <= 0:
                    err = "Hamma birrii liqii galchi."
                else:
                    db["credits"].insert(0, {
                        "id": next_id(db["credits"]),
                        "credit_type": "CASH",
                        "party_name": party,
                        "phone": phone,
                        "item_name": "",
                        "qty": 0.0,
                        "remaining_qty": 0.0,
                        "unit": "",
                        "principal_amount": round(amt, 2),
                        "paid_amount": 0.0,
                        "remaining_amount": round(amt, 2),
                        "status": "OPEN",
                        "note": note,
                        "created_by": cur_user,
                        "timestamp": ts,
                        "repayments": [],
                    })
                    save_db(db)
                    msg = f"Liqiin birrii ({round(amt, 2)} {cur_currency}) galmaa'eera."

        elif action == "repay_credit":
            cid = int(safe_float(request.form.get("credit_id"), 0))
            pay_amt = safe_float(request.form.get("pay_amount"), 0.0)
            ret_qty = safe_float(request.form.get("return_qty"), 0.0)
            rnote = (request.form.get("repay_note") or "Deebii liqii").strip()
            cr = next((x for x in db["credits"] if x.get("id") == cid), None)
            if not cr:
                err = "Galmeen liqii hin argamne."
            elif pay_amt == 0 and ret_qty == 0:
                err = "Hamma birrii ykn baay'ina meeshaa galchi (+ ykn -)."
            else:
                ts = now_ts()
                if ret_qty != 0:
                    rem_q = safe_float(cr.get("remaining_qty", cr.get("qty", 0.0)), 0.0)
                    if ret_qty > 0:
                        actual_q = min(ret_qty, rem_q) if rem_q > 0 else ret_qty
                        cr["remaining_qty"] = round(max(0.0, rem_q - actual_q), 4)
                        delta_q = actual_q
                    else:
                        # Negative return_qty increases remaining loan quantity / adjusts stock
                        delta_q = ret_qty
                        cr["remaining_qty"] = round(max(0.0, rem_q - delta_q), 4)
                    it = next((x for x in db["items"] if x.get("name") == cr.get("item_name")), None)
                    if it:
                        it["qty"] = round(max(0.0, safe_float(it.get("qty"), 0.0) + delta_q), 4)
                        db["stock_history"].insert(0, {
                            "id": next_id(db["stock_history"]),
                            "code": it.get("code", ""),
                            "item_name": it.get("name", ""),
                            "type": "CREDIT_RETURN" if delta_q > 0 else "CREDIT_ADJ",
                            "change_qty": delta_q,
                            "after_qty": it["qty"],
                            "note": f"Meeshaan liqii deebi'e ({cr.get('party_name')})",
                            "timestamp": ts,
                        })
                    if pay_amt <= 0 and cr.get("principal_amount", 0.0) > 0:
                        unit_val = safe_float(cr.get("principal_amount"), 0.0) / max(safe_float(cr.get("qty"), 1.0), 1.0)
                        pay_amt = round(actual_q * unit_val, 2)

                rem_amt = safe_float(cr.get("remaining_amount"), 0.0)
                actual_pay = min(pay_amt, rem_amt) if rem_amt > 0 else pay_amt
                cr["paid_amount"] = round(safe_float(cr.get("paid_amount"), 0.0) + actual_pay, 2)
                cr["remaining_amount"] = round(max(0.0, rem_amt - actual_pay), 2)
                cr["status"] = "PAID" if cr["remaining_amount"] <= 0 else "PARTIAL"
                cr.setdefault("repayments", []).insert(0, {
                    "amount": actual_pay,
                    "qty_returned": ret_qty,
                    "note": rnote,
                    "recorded_by": cur_user,
                    "timestamp": ts,
                })
                save_db(db)
                msg = f"Deebiin liqii galmaa'eera! Kaffalame: {actual_pay} {cur_currency} | Hafe: {cr['remaining_amount']} {cur_currency}"

    total_credit_rem = round(sum(safe_float(x.get("remaining_amount"), 0.0) for x in db.get("credits", [])), 2)
    return render_template("index.html", **ui_context(db, "credits", msg, err, {"total_credit_rem": total_credit_rem}))

@app.route("/chat", methods=["GET", "POST"])
@any_login_required
def chat():
    db = load_db()
    msg = None
    err = None
    if is_staff_logged():
        sender = session.get("user", "admin")
        s_role = session.get("role", "seller")
    else:
        sender = f"Customer: {session.get('customer_name', 'Maamila')}"
        s_role = "customer"

    if request.method == "POST":
        txt = (request.form.get("text") or "").strip()
        f_obj = request.files.get("media_file")
        m_file, m_orig = save_uploaded_file(f_obj, CHAT_DIR)
        ext = os.path.splitext(m_file)[1] if m_file else ""
        m_type = detect_media_type(ext) if m_file else "text"
        if not txt and not m_file:
            err = "Ergaa barreessi ykn suura/video/doc filadhu."
        else:
            db["chat_messages"].append({
                "id": next_id(db["chat_messages"]),
                "sender": sender,
                "sender_role": s_role,
                "text": txt,
                "media_file": m_file,
                "media_type": m_type,
                "media_name": m_orig,
                "timestamp": now_ts(),
            })
            db["chat_messages"] = db["chat_messages"][-200:]
            save_db(db)
            msg = "Ergaan ergameera."

    return render_template("index.html", **ui_context(db, "chat", msg, err))

@app.route("/reports")
@staff_required
def reports():
    db = load_db()
    period = request.args.get("period", "all")
    if period not in ("day", "week", "month", "year", "all"):
        period = "all"

    if is_manager():
        seller_filter = request.args.get("seller", "ALL")
    else:
        seller_filter = session.get("user", "seller1")

    filtered = filter_sales_by_period(db.get("sales", []), period, seller_filter)

    staff_summaries = []
    users_list = db.get("users", [])
    known_sellers = [u.get("username") for u in users_list]
    for s in db.get("sales", []):
        su = s.get("seller") or "admin"
        if su not in known_sellers:
            known_sellers.append(su)

    for su in known_sellers:
        if not is_manager() and su != seller_filter:
            continue
        u_obj = next((u for u in users_list if u.get("username") == su), None)
        u_name = u_obj.get("full_name") if u_obj else su
        u_phone = u_obj.get("phone") if u_obj else ""
        u_photo = u_obj.get("photo") if u_obj else ""
        u_loc = u_obj.get("location") if u_obj else ""
        u_sales = filter_sales_by_period(db.get("sales", []), period, su)
        staff_summaries.append({
            "username": su,
            "full_name": u_name,
            "phone": u_phone,
            "photo": u_photo,
            "location": u_loc,
            "count": len(u_sales),
            "qty": round(sum(safe_float(x.get("qty"), 0.0) for x in u_sales), 2),
            "total": round(sum(safe_float(x.get("total"), 0.0) for x in u_sales), 2),
            "profit": round(sum(safe_float(x.get("profit"), 0.0) for x in u_sales), 2),
        })

    rep_total = round(sum(safe_float(x.get("total"), 0.0) for x in filtered), 2)
    rep_profit = round(sum(safe_float(x.get("profit"), 0.0) for x in filtered), 2)
    rep_qty = round(sum(safe_float(x.get("qty"), 0.0) for x in filtered), 2)

    return render_template(
        "index.html",
        **ui_context(db, "reports", extra={
            "period": period,
            "seller_filter": seller_filter,
            "filtered_sales": filtered,
            "staff_summaries": staff_summaries,
            "rep_total": rep_total,
            "rep_profit": rep_profit,
            "rep_qty": rep_qty,
        })
    )

@app.route("/reports/excel")
@staff_required
def reports_excel():
    db = load_db()
    period = request.args.get("period", "all")
    if period not in ("day", "week", "month", "year", "all"):
        period = "all"
    seller_filter = request.args.get("seller", "ALL") if is_manager() else session.get("user", "seller1")
    filtered = filter_sales_by_period(db.get("sales", []), period, seller_filter)

    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow([
        "Organization", "Period", "Seller", "Location", "Item Name",
        "Customer", "Qty", "Unit", "Buy Price", "Sell Price", "Total", "Profit", "Timestamp"
    ])
    for s in filtered:
        writer.writerow([
            db["config"].get("org_name", "System"),
            period.upper(),
            s.get("seller", ""),
            s.get("location", ""),
            s.get("item_name", ""),
            s.get("customer", ""),
            s.get("qty", 0),
            s.get("unit", ""),
            s.get("buy_price", 0),
            s.get("unit_price", 0),
            s.get("total", 0),
            s.get("profit", 0),
            s.get("timestamp", ""),
        ])

    csv_bytes = ("\ufeff" + out.getvalue()).encode("utf-8-sig")
    fname = f"_report_{period}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    return Response(
        csv_bytes,
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename={fname}"},
    )

@app.route("/admin", methods=["GET", "POST"])
@manager_required
def admin():
    db = load_db()
    msg = None
    err = None
    if request.method == "POST":
        action = request.form.get("action")
        if action == "add_admin":
            au = (request.form.get("admin_username") or "").strip()
            ap = (request.form.get("admin_password") or "").strip()
            af = (request.form.get("admin_fullname") or au).strip()
            aphone = (request.form.get("admin_phone") or "").strip()
            al = (request.form.get("admin_location") or db["config"].get("admin_title") or "Waajjira Gidduu").strip()
            aphoto, _ = save_uploaded_file(request.files.get("admin_photo"), PHOTO_DIR, {".jpg", ".jpeg", ".png", ".webp"})
            if not au or not ap:
                err = "Username fi Password Admin haaraa galchi."
            elif any(u.get("username") == au for u in db.get("users", [])) or au == db.get("auth", {}).get("username"):
                err = f"Account '{au}' duraan jira."
            else:
                db.setdefault("users", []).append({
                    "id": next_id(db["users"]),
                    "username": au,
                    "password": ap,
                    "full_name": af,
                    "phone": aphone,
                    "photo": aphoto,
                    "location": al,
                    "role": "admin",
                    "active": True,
                })
                save_db(db)
                msg = f"Admin haaraa '{au}' milkaa'inaan uumameera!"
        elif action == "toggle_user_role":
            uid = int(safe_float(request.form.get("user_id"), 0))
            target = next((u for u in db.get("users", []) if u.get("id") == uid), None)
            if target:
                if target.get("username") == session.get("user"):
                    err = "Account keessan mataa keessanii role hin jijjiirinaa."
                else:
                    target["role"] = "seller" if target.get("role") == "admin" else "admin"
                    save_db(db)
                    msg = f"Role '{target.get('username')}' gara '{target['role']}' jijjiirameera."
        elif action == "toggle_user_active":
            uid = int(safe_float(request.form.get("user_id"), 0))
            target = next((u for u in db.get("users", []) if u.get("id") == uid), None)
            if target:
                if target.get("username") == session.get("user"):
                    err = "Account keessan mataa keessanii hin cufinaa."
                else:
                    target["active"] = not bool(target.get("active", True))
                    save_db(db)
                    msg = f"Haalli '{target.get('username')}' jijjiirameera."
        elif action == "delete_user":
            uid = int(safe_float(request.form.get("user_id"), 0))
            target = next((u for u in db.get("users", []) if u.get("id") == uid), None)
            if target:
                if target.get("username") == session.get("user"):
                    err = "Account keessan mataa keessanii hin haqinaa."
                else:
                    db["users"] = [u for u in db.get("users", []) if u.get("id") != uid]
                    save_db(db)
                    msg = f"Account '{target.get('username')}' haqameera."
        elif action == "add_staff":
            su = (request.form.get("staff_username") or "").strip()
            sp = (request.form.get("staff_password") or "").strip()
            sf = (request.form.get("staff_fullname") or su).strip()
            sphone = (request.form.get("staff_phone") or "").strip()
            sl = (request.form.get("staff_location") or "Bakka Gurgurtaa").strip()
            sr = request.form.get("staff_role") if request.form.get("staff_role") in ("seller", "admin") else "seller"
            sphoto, _ = save_uploaded_file(request.files.get("staff_photo"), PHOTO_DIR, {".jpg", ".jpeg", ".png", ".webp"})
            if not su or not sp:
                err = "Username fi Password hojjetaa galchi."
            elif any(u.get("username") == su for u in db.get("users", [])):
                err = f"Account '{su}' duraan jira."
            else:
                db["users"].append({
                    "id": next_id(db["users"]),
                    "username": su,
                    "password": sp,
                    "full_name": sf,
                    "phone": sphone,
                    "photo": sphoto,
                    "role": sr,
                    "location": sl,
                    "active": True,
                })
                save_db(db)
                msg = f"Account hojjetaa '{su}' suuraa, bilbila fi bakka waliin galmaa'eera."
        elif action == "delete_staff":
            uid = int(safe_float(request.form.get("user_id"), 0))
            target = next((u for u in db.get("users", []) if u.get("id") == uid), None)
            if target and target.get("username") != session.get("user"):
                if target.get("photo"):
                    p_file = os.path.join(PHOTO_DIR, os.path.basename(target["photo"]))
                    if os.path.exists(p_file):
                        try:
                            os.remove(p_file)
                        except Exception:
                            pass
                db["users"] = [u for u in db["users"] if u.get("id") != uid]
                save_db(db)
                msg = "Account haqameera."
            else:
                err = "Account ofii haquu hin dandeessu."
        elif action == "update_auth":
            new_u = (request.form.get("username") or "").strip()
            new_p = (request.form.get("password") or "").strip()
            if new_u and new_p:
                old_u = db["auth"].get("username")
                db["auth"]["username"] = new_u
                db["auth"]["password"] = new_p
                for u in db.get("users", []):
                    if u.get("username") == old_u or u.get("role") == "admin":
                        u["username"] = new_u
                        u["password"] = new_p
                        break
                session["user"] = new_u
                save_db(db)
                msg = "Username fi Password Manager haaromfamaniiru."
            else:
                err = "Username fi Password duwwaa ta'uu hin danda'an."
        elif action == "update_config":
            db["config"]["org_name"] = (request.form.get("org_name") or "System").strip()
        if "cover_url" in request.form:
            db["config"]["cover_url"] = (request.form.get("cover_url") or "").strip()
            db["config"]["admin_title"] = (request.form.get("admin_title") or "Bulchaa / Manager").strip()
            db["config"]["currency"] = (request.form.get("currency") or "ETB").strip()
            db["config"]["low_stock_threshold"] = safe_float(request.form.get("low_stock_threshold"), 10.0)
            b = (request.form.get("btn_color") or "").strip()
            t = (request.form.get("text_color") or "").strip()
            if b:
                db["config"]["btn_color"] = b
                session["btn_color"] = b
            db["config"]["text_color"] = t
            if t:
                session["text_color"] = t
            else:
                session.pop("text_color", None)
            save_db(db)
            msg = "Configuration ol kaafameera."
        elif action == "clear_sales":
            db["sales"] = []
            save_db(db)
            msg = "Galmeen gurgurtaa hunduu qulqullaa'eera."
        elif action == "reset_all":
            db = deep_default()
            save_db(db)
            session.pop("btn_color", None)
            session.pop("text_color", None)
            msg = "Sirni guutuu gara jalqabaatti deebi'eera."

    return render_template("index.html", **ui_context(db, "admin", msg, err))

@app.route("/backup", methods=["GET", "POST"])
@manager_required
def backup():
    import tempfile
    db = load_db()
    msg = None
    err = None

    def _atomic_write(target_path, payload):
        os.makedirs(os.path.dirname(target_path), exist_ok=True)
        fd, tmp_p = tempfile.mkstemp(prefix=".tmp_bk_", suffix=".json", dir=os.path.dirname(target_path))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(payload, f, indent=2, ensure_ascii=False)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp_p, target_path)
        except Exception:
            if os.path.exists(tmp_p):
                try:
                    os.remove(tmp_p)
                except OSError:
                    pass
            raise

    def _save_pre_restore(current_db):
        pre_name = f"_pre_restore_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        _atomic_write(os.path.join(DATA_DIR, pre_name), current_db)
        return pre_name

    if request.method == "POST":
        action = request.form.get("action")
        if action == "save_snapshot":
            snap_name = f"_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            _atomic_write(os.path.join(DATA_DIR, snap_name), db)
            msg = f"Backup kuufameera: {snap_name}"
        elif action == "restore_upload":
            up = request.files.get("backup_file")
            if up and up.filename:
                try:
                    parsed = json.load(up.stream)
                    if isinstance(parsed, dict) and ("items" in parsed or "sales" in parsed or "data" in parsed):
                        restored_obj = parsed["data"] if ("data" in parsed and isinstance(parsed["data"], dict)) else parsed
                        pre_name = _save_pre_restore(db)
                        _atomic_write(os.path.join(DATA_DIR, "_db.json"), restored_obj)
                        save_db(restored_obj)
                        db = load_db()
                        msg = f"Backup guutummaatti deebifameera! (Pre-restore: {pre_name})"
                    else:
                        err = "Faayilli backup sirrii miti."
                except Exception as e:
                    err = f"Dogoggora restore: {e}"
            else:
                err = "Maaloo faayilii backup (.json) filadhu."
        elif action == "restore_snap":
            sn = os.path.basename(request.form.get("snap_name") or "")
            p = os.path.join(DATA_DIR, sn)
            if sn.endswith(".json") and os.path.exists(p):
                try:
                    with open(p, "r", encoding="utf-8") as f:
                        parsed = json.load(f)
                    restored_obj = parsed["data"] if (isinstance(parsed, dict) and "data" in parsed and isinstance(parsed["data"], dict)) else parsed
                    pre_name = _save_pre_restore(db)
                    _atomic_write(os.path.join(DATA_DIR, "_db.json"), restored_obj)
                    save_db(restored_obj)
                    db = load_db()
                    msg = f"Snapshot {sn} deebifameera! (Pre-restore: {pre_name})"
                except Exception as e:
                    err = f"Dogoggora snapshot restore: {e}"
            else:
                err = "Snapshot hin argamne."

    snaps = []
    if os.path.isdir(DATA_DIR):
        for fn in sorted(os.listdir(DATA_DIR), reverse=True):
            if fn.endswith(".json") and (fn.startswith("_backup_") or fn.startswith("_pre_restore_")):
                fp = os.path.join(DATA_DIR, fn)
                try:
                    st = os.stat(fp)
                    snaps.append({
                        "name": fn,
                        "size_kb": round(st.st_size / 1024.0, 1),
                        "modified": datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
                    })
                except OSError:
                    pass

    return render_template("index.html", **ui_context(db, "backup", msg, err, {"snaps": snaps}))

@app.route("/backup/download")
@manager_required
def backup_download():
    db = load_db()
    fname = f"_full_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    return Response(
        json.dumps(db, indent=2, ensure_ascii=False),
        mimetype="application/json",
        headers={"Content-Disposition": f"attachment; filename={fname}"},
    )

@app.route("/upload_cover", methods=["GET", "POST"])
def upload_cover():
    if request.method == "GET":
        return redirect("/cover")
    f = request.files.get("cover_file")
    url = save_cover_upload_file(f) if "save_cover_upload_file" in globals() else None
    form_url = (request.form.get("cover_url") or "").strip()
    final_url = url or form_url
    if not final_url:
        return jsonify({"ok": False, "error": "No cover file or URL"}), 400
    _persist_cover_url(final_url)
    if request.headers.get("X-Requested-With") == "XMLHttpRequest" or "application/json" in (request.headers.get("Accept") or ""):
        return jsonify({"ok": True, "cover_url": final_url})
    return redirect(request.referrer or "/")



def _delete_stock_history_entry(idx_raw, item_id_raw=""):
    if "db" not in globals() or not isinstance(db, dict):
        return False
    hist = None
    for key in ("stock_history", "history", "stock_logs", "movements"):
        if isinstance(db.get(key), list):
            hist = db[key]
            break
    if hist is None:
        return False

    removed = False
    if item_id_raw:
        new_hist = [
            row for row in hist
            if not (isinstance(row, dict) and str(row.get("id", "")) == str(item_id_raw))
        ]
        if len(new_hist) != len(hist):
            hist[:] = new_hist
            removed = True

    if not removed and idx_raw is not None and str(idx_raw).isdigit():
        idx = int(idx_raw)
        if 0 <= idx < len(hist):
            hist.pop(idx)
            removed = True

    if removed and "save_db" in globals() and callable(save_db):
        try:
            save_db(db)
        except Exception:
            pass
    return removed


@app.route("/delete_stock_history", methods=["POST"])
def delete_stock_history():
    data = request.get_json(silent=True) if request.is_json else {}
    idx_raw = (data.get("index") if isinstance(data, dict) else None) or request.form.get("index")
    item_id_raw = (data.get("id") if isinstance(data, dict) else "") or request.form.get("id") or ""
    ok = _delete_stock_history_entry(idx_raw, item_id_raw)
    if request.is_json or request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return jsonify({"ok": ok})
    return redirect(request.referrer or "/")


@app.before_request
def intercept_stock_history_delete():
    if request.method == "POST" and (
        request.form.get("delete_stock_history_index") is not None
        or request.form.get("delete_stock_history_id") is not None
    ):
        idx_raw = request.form.get("delete_stock_history_index")
        item_id_raw = request.form.get("delete_stock_history_id") or ""
        _delete_stock_history_entry(idx_raw, item_id_raw)
        return redirect(request.referrer or "/")



@app.route("/api/admin/delete-selected", methods=["POST"])
def api_admin_delete_selected():
    try:
        from flask import request, jsonify
        data = request.get_json(silent=True) or {}
        ids = data.get("ids") or []
        clear_all = bool(data.get("clear_all"))
        removed_count = 0

        if "db" in globals() and isinstance(db, dict):
            for key in ("items", "stock", "stock_history", "sales", "loans", "repayments", "orders", "notifications", "messages", "chat", "history", "records"):
                bucket = db.get(key)
                if isinstance(bucket, list):
                    if clear_all:
                        removed_count += len(bucket)
                        bucket.clear()
                    elif ids:
                        str_ids = {str(x) for x in ids}
                        before = len(bucket)
                        kept = []
                        for row in bucket:
                            rid = str(row.get("id", "")) if isinstance(row, dict) else ""
                            if rid and rid in str_ids:
                                removed_count += 1
                            else:
                                kept.append(row)
                        if len(kept) != before:
                            db[key] = kept

        return jsonify({"ok": True, "removed": removed_count, "clear_all": clear_all})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400


def _ibsa_clear_persisted_buckets():
    try:
        import os, json
        if "db" in globals() and isinstance(db, dict):
            for k in ("items", "stock", "stock_history", "sales", "loans", "repayments", "orders", "notifications", "messages", "chat", "history", "records"):
                if isinstance(db.get(k), list):
                    db[k].clear()
                elif isinstance(db.get(k), dict):
                    db[k].clear()
        for fname in ("data.json", "db.json", "store.json", "database.json"):
            if os.path.exists(fname):
                try:
                    with open(fname, "r", encoding="utf-8") as fp:
                        payload = json.load(fp)
                    if isinstance(payload, dict):
                        for k in ("items", "stock", "stock_history", "sales", "loans", "repayments", "orders", "notifications", "messages", "chat", "history", "records"):
                            if isinstance(payload.get(k), list):
                                payload[k] = []
                        with open(fname, "w", encoding="utf-8") as fp:
                            json.dump(payload, fp, indent=2)
                except Exception:
                    pass
    except Exception:
        pass


@app.route("/api/admin/clear-stock-history", methods=["POST"])
def api_admin_clear_stock_history():
    try:
        from flask import jsonify
        removed = 0
        if "db" in globals() and isinstance(db, dict):
            for key in ("stock_history", "stock_logs", "stock"):
                bucket = db.get(key)
                if isinstance(bucket, list):
                    removed += len(bucket)
                    bucket.clear()
        return jsonify({"ok": True, "removed": removed})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400


@app.route("/api/items/upload-image", methods=["POST"])
def api_items_upload_image():
    try:
        import os, uuid
        from flask import request, jsonify, url_for
        file = request.files.get("image") or request.files.get("file")
        if not file or not file.filename:
            return jsonify({"ok": False, "error": "No image file provided"}), 400
        ext = os.path.splitext(file.filename)[1].lower()
        if ext not in (".png", ".jpg", ".jpeg", ".webp", ".gif"):
            ext = ".jpg"
        upload_dir = os.path.join("static", "uploads", "items")
        os.makedirs(upload_dir, exist_ok=True)
        fname = f"{uuid.uuid4().hex}{ext}"
        fpath = os.path.join(upload_dir, fname)
        file.save(fpath)
        rel_url = f"/static/uploads/items/{fname}"
        return jsonify({"ok": True, "url": rel_url, "filename": fname})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400


@app.route("/api/items/create", methods=["POST"])
def api_items_create():
    try:
        import os, json
        from datetime import datetime
        from flask import request, jsonify

        payload = request.get_json(silent=True)
        if not payload:
            payload = request.form.to_dict() if request.form else {}

        code_val = str(payload.get("code") or payload.get("item_code") or "").strip()
        name_val = str(payload.get("name") or payload.get("item_name") or "").strip()
        cat_val = str(payload.get("category") or "Items").strip()
        unit_val = str(payload.get("unit") or "Pcs").strip()
        cost_val = float(payload.get("cost_price") or payload.get("price_bittuu") or payload.get("price_bittii") or 0)
        sell_val = float(payload.get("selling_price") or payload.get("price_sales") or 0)
        qty_val = float(payload.get("quantity") or 0)
        img_val = str(payload.get("image_url") or "").strip()

        if not name_val:
            return jsonify({"ok": False, "error": "Item name is required"}), 400

        data_dir = os.environ.get("IBSA_DATA_DIR") or ("/tmp/ibsa_data" if os.path.isdir("/tmp") else "data")
        os.makedirs(data_dir, exist_ok=True)
        store_path = os.path.join(data_dir, "items_stock_store.json")

        store = {"items": [], "stock_history": []}
        if os.path.exists(store_path):
            try:
                with open(store_path, "r", encoding="utf-8") as sf:
                    loaded = json.load(sf)
                    if isinstance(loaded, dict):
                        store["items"] = loaded.get("items") or []
                        store["stock_history"] = loaded.get("stock_history") or []
            except Exception:
                pass

        if not code_val:
            code_val = f"IAQ-{len(store['items']) + 1:03d}"

        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        item_obj = {
            "code": code_val,
            "name": name_val,
            "category": cat_val,
            "unit": unit_val,
            "cost_price": cost_val,
            "selling_price": sell_val,
            "quantity": qty_val,
            "image_url": img_val,
            "created_at": now_str,
        }
        store["items"].insert(0, item_obj)
        store["stock_history"].insert(0, {
            "time": now_str,
            "code": code_val,
            "name": name_val,
            "subject": "ADD ITEM",
            "delta": f"+{qty_val}",
            "remaining": qty_val,
        })

        with open(store_path, "w", encoding="utf-8") as sf:
            json.dump(store, sf, ensure_ascii=False, indent=2)

        return jsonify({"ok": True, "item": item_obj, "stock_history": store["stock_history"][:20]})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400


@app.route("/api/summary/cash-remaining-stock", methods=["GET"])
def api_cash_remaining_stock_summary():
    try:
        import os, json
        from flask import jsonify

        data_dir = os.environ.get("IBSA_DATA_DIR") or ("/tmp/ibsa_data" if os.path.isdir("/tmp") else "data")
        store_path = os.path.join(data_dir, "items_stock_store.json")
        items = []
        if os.path.exists(store_path):
            try:
                with open(store_path, "r", encoding="utf-8") as sf:
                    loaded = json.load(sf)
                    if isinstance(loaded, dict):
                        items = loaded.get("items") or []
            except Exception:
                pass

        return jsonify({
            "ok": True,
            "cash_in": 0.0,
            "cash_out": 0.0,
            "net_cash": 0.0,
            "remaining_items": items
        })
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400


@app.route("/api/unified/state", methods=["GET"])
def api_unified_state():
    try:
        import os, json
        from flask import jsonify

        data_dir = os.environ.get("IBSA_DATA_DIR") or ("/tmp/ibsa_data" if os.path.isdir("/tmp") else "data")
        store_path = os.path.join(data_dir, "unified_commerce_store.json")
        state = {"items": [], "stock": [], "sales": []}
        if os.path.exists(store_path):
            try:
                with open(store_path, "r", encoding="utf-8") as sf:
                    loaded = json.load(sf)
                    if isinstance(loaded, dict):
                        state["items"] = loaded.get("items") or []
                        state["stock"] = loaded.get("stock") or []
                        state["sales"] = loaded.get("sales") or []
            except Exception:
                pass
        return jsonify({"ok": True, "state": state})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400


@app.route("/api/unified/sync", methods=["POST"])
def api_unified_sync():
    try:
        import os, json
        from flask import request, jsonify

        payload = request.get_json(silent=True) or {}
        data_dir = os.environ.get("IBSA_DATA_DIR") or ("/tmp/ibsa_data" if os.path.isdir("/tmp") else "data")
        os.makedirs(data_dir, exist_ok=True)
        store_path = os.path.join(data_dir, "unified_commerce_store.json")

        state = {
            "items": payload.get("items") if isinstance(payload.get("items"), list) else [],
            "stock": payload.get("stock") if isinstance(payload.get("stock"), list) else [],
            "sales": payload.get("sales") if isinstance(payload.get("sales"), list) else [],
        }
        with open(store_path, "w", encoding="utf-8") as sf:
            json.dump(state, sf, ensure_ascii=False, indent=2)

        return jsonify({"ok": True, "counts": {k: len(v) for k, v in state.items()}})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400


@app.route("/api/unified/staff-chat-report", methods=["GET"])
def api_unified_staff_chat_report():
    try:
        from flask import jsonify
        db = load_db() if "load_db" in globals() else {}
        staff_raw = db.get("staff") if isinstance(db, dict) else []
        sales_raw = db.get("sales") if isinstance(db, dict) else []

        if not isinstance(staff_raw, list):
            staff_raw = []
        if not isinstance(sales_raw, list):
            sales_raw = []

        staff_map = {}
        for s in staff_raw:
            if not isinstance(s, dict):
                continue
            uname = str(s.get("username") or s.get("name") or "").strip()
            if not uname:
                continue
            role = str(s.get("role") or ("admin" if uname.lower() == "root" else "seller")).strip().lower()
            loc = str(s.get("location") or s.get("branch") or ("Waajjira Gidduu" if role == "admin" else "Damee 1")).strip()
            staff_map[uname.lower()] = {
                "username": uname,
                "name": str(s.get("name") or uname).strip(),
                "role": role,
                "location": loc,
                "phone": str(s.get("phone") or "-").strip()
            }

        for key_u, default_role, default_loc in [("root", "admin", "Waajjira Gidduu"), ("seller1", "seller", "Damee 1")]:
            if key_u not in staff_map:
                staff_map[key_u] = {
                    "username": key_u,
                    "name": key_u,
                    "role": default_role,
                    "location": default_loc,
                    "phone": "-"
                }

        sales_by_actor = {}
        for sl in sales_raw:
            if not isinstance(sl, dict):
                continue
            actor = str(sl.get("seller") or sl.get("username") or sl.get("created_by") or "root").strip()
            k = actor.lower()
            if k not in sales_by_actor:
                sales_by_actor[k] = {"count": 0, "sales_total": 0.0, "profit_total": 0.0}
            amt = float(sl.get("total") or sl.get("total_sales") or 0.0)
            cost = float(sl.get("cost_price") or 0.0) * float(sl.get("qty") or 0.0)
            prof = float(sl.get("total_profit") if sl.get("total_profit") is not None else max(0.0, amt - cost))
            sales_by_actor[k]["count"] += 1
            sales_by_actor[k]["sales_total"] += amt
            sales_by_actor[k]["profit_total"] += prof

        report_rows = []
        for k, st in staff_map.items():
            ac = sales_by_actor.get(k, {"count": 0, "sales_total": 0.0, "profit_total": 0.0})
            report_rows.append({
                "username": st["username"],
                "name": st["name"],
                "role": st["role"],
                "location": st["location"],
                "phone": st["phone"],
                "entries_count": ac["count"],
                "sales_total": round(ac["sales_total"], 2),
                "profit_total": round(ac["profit_total"], 2)
            })

        return jsonify({
            "ok": True,
            "staff": list(staff_map.values()),
            "report_rows": report_rows
        })
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400


@app.route("/api/staff/register", methods=["GET", "POST"])
def api_staff_register():
    try:
        import os, json, re, base64
        from datetime import datetime
        from flask import request, jsonify

        data_dir = os.environ.get("IBSA_DATA_DIR") or ("/tmp/ibsa_data" if os.path.isdir("/tmp") else "data")
        os.makedirs(data_dir, exist_ok=True)
        staff_file = os.path.join(data_dir, "staff_profiles.json")
        photo_dir = os.path.join(data_dir, "staff_photos")
        os.makedirs(photo_dir, exist_ok=True)

        records = []
        if os.path.exists(staff_file):
            try:
                with open(staff_file, "r", encoding="utf-8") as sf:
                    loaded = json.load(sf)
                    if isinstance(loaded, list):
                        records = loaded
            except Exception:
                records = []

        if request.method == "POST":
            body = request.get_json(silent=True) or {}
            full_name = str(body.get("name") or body.get("full_name") or "").strip()
            phone = str(body.get("phone") or "").strip()
            fan_number = str(body.get("fan_number") or body.get("fan") or "").strip()
            birthplace = str(body.get("birthplace") or body.get("birth_place") or "").strip()
            role = str(body.get("role") or "seller").strip().lower()
            location = str(body.get("location") or body.get("branch") or ("Waajjira Gidduu" if role in ("admin", "manager") else "Damee 1")).strip()
            photo_data = str(body.get("photo") or body.get("photo_data") or "").strip()

            if not full_name:
                return jsonify({"ok": False, "error": "Name is required"}), 400

            photo_url = ""
            if photo_data.startswith("data:image/"):
                m = re.match(r"^data:image/(png|jpe?g|webp);base64,(.+)$", photo_data, re.DOTALL | re.IGNORECASE)
                if m:
                    ext = "jpg" if m.group(1).lower() in ("jpg", "jpeg") else m.group(1).lower()
                    fname = f"staff_{int(datetime.utcnow().timestamp() * 1000)}.{ext}"
                    fpath = os.path.join(photo_dir, fname)
                    try:
                        raw_bytes = base64.b64decode(m.group(2))
                        with open(fpath, "wb") as pf:
                            pf.write(raw_bytes)
                        photo_url = f"/staff-photo/{fname}"
                    except Exception:
                        photo_url = photo_data[:180000]
            elif photo_data:
                photo_url = photo_data

            entry = {
                "id": f"STF-{int(datetime.utcnow().timestamp() * 1000)}",
                "name": full_name,
                "phone": phone or "-",
                "fan_number": fan_number or "-",
                "birthplace": birthplace or "-",
                "role": role if role in ("admin", "manager", "seller") else "seller",
                "location": location,
                "photo": photo_url,
                "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }

            records.insert(0, entry)
            records = records[:200]
            with open(staff_file, "w", encoding="utf-8") as sf:
                json.dump(records, sf, ensure_ascii=False, indent=2)

            return jsonify({"ok": True, "staff": entry, "records": records})

        return jsonify({"ok": True, "records": records})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400


@app.route("/api/items/media", methods=["GET", "POST"])
def api_items_media():
    try:
        from flask import request, jsonify
        if request.method == "GET":
            return jsonify({"ok": True, "mapping": {}}), 200
        import os, json, re, base64
        from datetime import datetime
        from flask import request, jsonify

        data_dir = os.environ.get("IBSA_DATA_DIR") or ("/tmp/ibsa_data" if os.path.isdir("/tmp") else "data")
        os.makedirs(data_dir, exist_ok=True)
        media_json = os.path.join(data_dir, "item_media_map.json")
        img_dir = os.path.join(data_dir, "item_photos")
        os.makedirs(img_dir, exist_ok=True)

        mapping = {}
        if os.path.exists(media_json):
            try:
                with open(media_json, "r", encoding="utf-8") as mf:
                    loaded = json.load(mf)
                    if isinstance(loaded, dict):
                        mapping = loaded
            except Exception:
                mapping = {}

        if request.method == "POST":
            body = request.get_json(silent=True) or {}
            key = str(body.get("key") or body.get("name") or body.get("code") or "").strip().lower()
            raw_img = str(body.get("image_url") or body.get("photo") or "").strip()
            if not key or not raw_img:
                return jsonify({"ok": False, "error": "key and image_url are required"}), 400

            stored_url = raw_img
            if raw_img.startswith("data:image/"):
                m = re.match(r"^data:image/(png|jpe?g|webp|gif);base64,(.+)$", raw_img, re.DOTALL | re.IGNORECASE)
                if m:
                    ext = "jpg" if m.group(1).lower() in ("jpg", "jpeg") else m.group(1).lower()
                    fname = f"item_{int(datetime.utcnow().timestamp() * 1000)}.{ext}"
                    fpath = os.path.join(img_dir, fname)
                    try:
                        with open(fpath, "wb") as out_f:
                            out_f.write(base64.b64decode(m.group(2)))
                        stored_url = f"/item-photo/{fname}"
                    except Exception:
                        stored_url = raw_img[:180000]

            mapping[key] = {
                "name": str(body.get("name") or key).strip(),
                "code": str(body.get("code") or "").strip(),
                "image_url": stored_url,
                "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
            with open(media_json, "w", encoding="utf-8") as mf:
                json.dump(mapping, mf, ensure_ascii=False, indent=2)

            return jsonify({"ok": True, "item": mapping[key], "mapping": mapping})

        return jsonify({"ok": True, "mapping": mapping})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400


@app.route("/item-photo/<path:filename>")
def serve_item_photo(filename):
    import os
    from flask import send_from_directory, abort
    data_dir = os.environ.get("IBSA_DATA_DIR") or ("/tmp/ibsa_data" if os.path.isdir("/tmp") else "data")
    img_dir = os.path.join(data_dir, "item_photos")
    safe_name = os.path.basename(filename)
    full_path = os.path.join(img_dir, safe_name)
    if not os.path.isfile(full_path):
        abort(404)
    return send_from_directory(img_dir, safe_name)


@app.route("/api/customer/media", methods=["GET", "POST"])
def api_customer_media():
    try:
        import os, json, re, base64
        from datetime import datetime
        from flask import request, jsonify

        data_dir = os.environ.get("IBSA_DATA_DIR") or ("/tmp/ibsa_data" if os.path.isdir("/tmp") else "data")
        os.makedirs(data_dir, exist_ok=True)
        cust_json = os.path.join(data_dir, "customer_photos.json")
        cust_dir = os.path.join(data_dir, "customer_photos")
        os.makedirs(cust_dir, exist_ok=True)

        gallery = []
        if os.path.exists(cust_json):
            try:
                with open(cust_json, "r", encoding="utf-8") as cf:
                    loaded = json.load(cf)
                    if isinstance(loaded, list):
                        gallery = loaded
            except Exception:
                gallery = []

        if request.method == "POST":
            body = request.get_json(silent=True) or {}
            caption = str(body.get("caption") or body.get("title") or "Customer Photo").strip()
            raw_img = str(body.get("image_url") or body.get("photo") or "").strip()
            if not raw_img:
                return jsonify({"ok": False, "error": "image_url is required"}), 400

            url_out = raw_img
            if raw_img.startswith("data:image/"):
                m = re.match(r"^data:image/(png|jpe?g|webp|gif);base64,(.+)$", raw_img, re.DOTALL | re.IGNORECASE)
                if m:
                    ext = "jpg" if m.group(1).lower() in ("jpg", "jpeg") else m.group(1).lower()
                    fname = f"cust_{int(datetime.utcnow().timestamp() * 1000)}.{ext}"
                    fpath = os.path.join(cust_dir, fname)
                    try:
                        with open(fpath, "wb") as out_f:
                            out_f.write(base64.b64decode(m.group(2)))
                        url_out = f"/customer-photo/{fname}"
                    except Exception:
                        url_out = raw_img[:180000]

            rec = {
                "id": f"CPH-{int(datetime.utcnow().timestamp() * 1000)}",
                "caption": caption,
                "image_url": url_out,
                "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
            gallery.insert(0, rec)
            gallery = gallery[:100]
            with open(cust_json, "w", encoding="utf-8") as cf:
                json.dump(gallery, cf, ensure_ascii=False, indent=2)

            return jsonify({"ok": True, "photo": rec, "gallery": gallery})

        return jsonify({"ok": True, "gallery": gallery})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400


@app.route("/customer-photo/<path:filename>")
def serve_customer_photo(filename):
    import os
    from flask import send_from_directory, abort
    data_dir = os.environ.get("IBSA_DATA_DIR") or ("/tmp/ibsa_data" if os.path.isdir("/tmp") else "data")
    cust_dir = os.path.join(data_dir, "customer_photos")
    safe_name = os.path.basename(filename)
    full_path = os.path.join(cust_dir, safe_name)
    if not os.path.isfile(full_path):
        abort(404)
    return send_from_directory(cust_dir, safe_name)


@app.route("/api/chat/messages", methods=["GET", "POST"])
def api_chat_messages():
    try:
        import os, json, re, base64
        from datetime import datetime
        from flask import request, jsonify

        data_dir = os.environ.get("IBSA_DATA_DIR") or ("/tmp/ibsa_data" if os.path.isdir("/tmp") else "data")
        os.makedirs(data_dir, exist_ok=True)
        chat_json = os.path.join(data_dir, "chat_messages_v2.json")
        media_dir = os.path.join(data_dir, "chat_photos")
        os.makedirs(media_dir, exist_ok=True)

        msgs = []
        if os.path.exists(chat_json):
            try:
                with open(chat_json, "r", encoding="utf-8") as cf:
                    loaded = json.load(cf)
                    if isinstance(loaded, list):
                        msgs = loaded
            except Exception:
                msgs = []

        if request.method == "POST":
            body = request.get_json(silent=True) or {}
            action = str(body.get("action") or "create").strip().lower()
            msg_id = str(body.get("id") or "").strip()

            if action == "edit" and msg_id:
                new_txt = str(body.get("text") or "").strip()
                for m in msgs:
                    if str(m.get("id")) == msg_id:
                        m["text"] = new_txt
                        m["edited"] = True
                        m["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            elif action == "delete" and msg_id:
                msgs = [m for m in msgs if str(m.get("id")) != msg_id]
            elif action == "save" and msg_id:
                for m in msgs:
                    if str(m.get("id")) == msg_id:
                        m["saved"] = not bool(m.get("saved"))
            elif action == "delete_image" and msg_id:
                for m in msgs:
                    if str(m.get("id")) == msg_id:
                        m["image_url"] = ""
            else:
                txt_val = str(body.get("text") or "").strip()
                to_val = str(body.get("to") or "root").strip()
                raw_img = str(body.get("image_url") or "").strip()
                img_out = ""
                if raw_img.startswith("data:image/"):
                    mt = re.match(r"^data:image/(png|jpe?g|webp|gif);base64,(.+)$", raw_img, re.DOTALL | re.IGNORECASE)
                    if mt:
                        ext = "jpg" if mt.group(1).lower() in ("jpg", "jpeg") else mt.group(1).lower()
                        fname = f"chat_{int(datetime.utcnow().timestamp() * 1000)}.{ext}"
                        fpath = os.path.join(media_dir, fname)
                        try:
                            with open(fpath, "wb") as out_f:
                                out_f.write(base64.b64decode(mt.group(2)))
                            img_out = f"/chat-photo/{fname}"
                        except Exception:
                            img_out = raw_img[:180000]
                elif raw_img:
                    img_out = raw_img

                if txt_val or img_out:
                    new_rec = {
                        "id": f"MSG-{int(datetime.utcnow().timestamp() * 1000)}",
                        "to": to_val,
                        "text": txt_val,
                        "image_url": img_out,
                        "saved": bool(body.get("saved")),
                        "edited": False,
                        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    }
                    msgs.insert(0, new_rec)
                    msgs = msgs[:150]

            with open(chat_json, "w", encoding="utf-8") as cf:
                json.dump(msgs, cf, ensure_ascii=False, indent=2)

        return jsonify({"ok": True, "messages": msgs})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400


@app.route("/chat-photo/<path:filename>")
def serve_chat_photo(filename):
    import os
    from flask import send_from_directory, abort
    data_dir = os.environ.get("IBSA_DATA_DIR") or ("/tmp/ibsa_data" if os.path.isdir("/tmp") else "data")
    media_dir = os.path.join(data_dir, "chat_photos")
    safe_name = os.path.basename(filename)
    full_path = os.path.join(media_dir, safe_name)
    if not os.path.isfile(full_path):
        abort(404)
    return send_from_directory(media_dir, safe_name)


@app.route("/api/credits/ledger", methods=["GET", "POST"])
def api_credits_ledger():
    try:
        import os, json
        from datetime import datetime
        from flask import request, jsonify

        data_dir = os.environ.get("IBSA_DATA_DIR") or ("/tmp/ibsa_data" if os.path.isdir("/tmp") else "data")
        os.makedirs(data_dir, exist_ok=True)
        ledger_path = os.path.join(data_dir, "credits_ledger.json")

        entries = []
        if os.path.exists(ledger_path):
            try:
                with open(ledger_path, "r", encoding="utf-8") as lf:
                    loaded = json.load(lf)
                    if isinstance(loaded, list):
                        entries = loaded
            except Exception:
                entries = []

        if request.method == "POST":
            body = request.get_json(silent=True) or {}
            tx_type = str(body.get("transaction_type") or body.get("type") or "credit_given").strip().lower()
            if tx_type not in ("credit_given", "credit_repaid"):
                tx_type = "credit_given"
            record = {
                "id": body.get("id") or f"CR-{int(datetime.utcnow().timestamp() * 1000)}",
                "customer": str(body.get("customer") or body.get("name") or "-").strip(),
                "item": str(body.get("item") or "-").strip(),
                "amount": float(body.get("amount") or 0.0),
                "transaction_type": tx_type,
                "note": str(body.get("note") or "").strip(),
                "created_at": body.get("created_at") or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
            entries.insert(0, record)
            entries = entries[:200]
            with open(ledger_path, "w", encoding="utf-8") as lf:
                json.dump(entries, lf, ensure_ascii=False, indent=2)

        given_sum = sum(float(x.get("amount") or 0.0) for x in entries if x.get("transaction_type") == "credit_given")
        repaid_sum = sum(float(x.get("amount") or 0.0) for x in entries if x.get("transaction_type") == "credit_repaid")
        balance_sum = max(0.0, given_sum - repaid_sum)

        return jsonify({
            "ok": True,
            "entries": entries,
            "summary": {
                "credit_given": round(given_sum, 2),
                "credit_repaid": round(repaid_sum, 2),
                "balance": round(balance_sum, 2)
            }
        }), 200
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 200


@app.route("/api/items/media/status", methods=["GET"])
def api_items_media_status():
    import os, json
    from flask import jsonify
    data_dir = os.environ.get("IBSA_DATA_DIR") or ("/tmp/ibsa_data" if os.path.isdir("/tmp") else "data")
    media_json = os.path.join(data_dir, "item_media_map.json")
    mapping = {}
    if os.path.exists(media_json):
        try:
            with open(media_json, "r", encoding="utf-8") as mf:
                d = json.load(mf)
                if isinstance(d, dict):
                    mapping = d
        except Exception:
            mapping = {}
    return jsonify({"ok": True, "mapping": mapping}), 200

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5050))
    app.run(host="0.0.0.0", port=port, debug=True)
