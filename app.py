import json
import secrets
import threading
import time
import uuid
from functools import wraps
from pathlib import Path

from flask import (Flask, abort, flash, redirect, render_template, request,
                   send_from_directory, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

import config

BASE = Path(__file__).resolve().parent
PRODUCTS_DIR = BASE / "products"          # photos + products.json live here
DATA_FILE = PRODUCTS_DIR / "products.json"
PRODUCTS_DIR.mkdir(exist_ok=True)

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = config.MAX_UPLOAD_MB * 1024 * 1024

# Keep the session key between restarts so the admin stays logged in
_key_file = BASE / ".secret_key"
if not _key_file.exists():
    _key_file.write_text(secrets.token_hex(32))
app.secret_key = _key_file.read_text().strip()

ADMIN_HASH = generate_password_hash(config.ADMIN_PASSWORD)
_lock = threading.Lock()
_failed = {}  # ip -> (count, first_time)


# ---------- data helpers ----------
def load_products():
    if not DATA_FILE.exists():
        return []
    try:
        return json.loads(DATA_FILE.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return []


def save_products(items):
    tmp = DATA_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(items, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(DATA_FILE)


SETTINGS_FILE = PRODUCTS_DIR / "settings.json"


def load_settings():
    try:
        return json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def parse_price(raw, optional=False):
    raw = str(raw or "").replace(",", "").replace("₹", "").strip()
    if optional and not raw:
        return 0
    try:
        value = round(float(raw), 2)
    except ValueError:
        return None
    return value if 0 < value <= 10_000_000 else None


def clean_details(raw):
    """One feature per line -> list (max 12 lines)."""
    return [ln.strip()[:150] for ln in str(raw or "").splitlines() if ln.strip()][:12]


def product_fields(form):
    """Validate the shared add/edit fields. Returns (fields, error)."""
    name = form.get("name", "").strip()[:120]
    price = parse_price(form.get("price"))
    mrp = parse_price(form.get("mrp"), optional=True)
    
    # Get the new category field
    category = form.get("category", "Traveling")
    if category not in ["Traveling", "Gents", "Female"]:
        category = "Traveling"

    if not name or price is None:
        return None, "Enter a product name and a price in rupees greater than 0."
    if mrp is None:
        return None, "Original price (MRP) must be a number, or leave it empty."
    if mrp <= price:
        mrp = 0  # no discount to show
        
    return {"name": name, "price": price, "mrp": mrp,
            "category": category,  # Save category
            "description": form.get("description", "").strip()[:500],
            "details": clean_details(form.get("details"))}, None

def save_images(files):
    saved = []
    for f in files:
        if not f or not f.filename:
            continue
        ext = secure_filename(f.filename).rsplit(".", 1)[-1].lower()
        if ext not in config.ALLOWED_EXTENSIONS:
            continue
        name = f"{uuid.uuid4().hex}.{ext}"
        f.save(PRODUCTS_DIR / name)
        saved.append(name)
    return saved


def delete_image(name):
    path = PRODUCTS_DIR / secure_filename(name)
    if path.suffix.lstrip(".").lower() in config.ALLOWED_EXTENSIONS and path.exists():
        path.unlink()


# ---------- template helpers ----------
@app.template_filter("inr")
def inr(value):
    """12345.5 -> ₹12,345.50 (Indian digit grouping)."""
    whole, frac = f"{float(value):.2f}".split(".")
    if len(whole) > 3:
        head, tail, parts = whole[:-3], whole[-3:], []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        whole = ",".join(parts + [tail])
    return "₹" + whole + ("" if frac == "00" else "." + frac)


@app.context_processor
def inject_globals():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    logo = load_settings().get("logo")
    logo_url = url_for("product_image", filename=logo) if logo else url_for("static", filename="logo.png")
    return {"shop_name": config.SHOP_NAME, "csrf_token": session["csrf"],
            "whatsapp_number": config.WHATSAPP_NUMBER, "logo_url": logo_url}


@app.before_request
def check_csrf():
    if request.method == "POST":
        if not secrets.compare_digest(request.form.get("csrf", ""), session.get("csrf", "x")):
            abort(400, "Session expired. Go back, refresh the page and try again.")


def admin_required(view):
    @wraps(view)
    def wrapper(*a, **kw):
        if not session.get("admin"):
            return redirect(url_for("login"))
        return view(*a, **kw)
    return wrapper


# ---------- public pages ----------
@app.route("/")
def index():
    return render_template("index.html", products=load_products())


@app.route("/product/<pid>")
def product_page(pid):
    items = load_products()
    product = next((p for p in items if p["id"] == pid), None)
    if not product:
        abort(404)
    related = [p for p in items if p["id"] != pid][:4]
    return render_template("product.html", p=product, related=related)


@app.route("/products/<path:filename>")
def product_image(filename):
    if filename.rsplit(".", 1)[-1].lower() not in config.ALLOWED_EXTENSIONS:
        abort(404)
    return send_from_directory(PRODUCTS_DIR, filename)


# ---------- admin ----------
@app.route("/admin/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        ip = request.remote_addr
        count, first = _failed.get(ip, (0, time.time()))
        if time.time() - first > 600:
            count, first = 0, time.time()
        if count >= 5:
            flash("Too many tries. Wait 10 minutes and try again.", "error")
            return render_template("login.html"), 429
        user = request.form.get("username", "")
        pw = request.form.get("password", "")
        if user == config.ADMIN_USERNAME and check_password_hash(ADMIN_HASH, pw):
            _failed.pop(ip, None)
            session.clear()
            session["admin"] = True
            return redirect(url_for("admin"))
        _failed[ip] = (count + 1, first)
        flash("Wrong username or password.", "error")
    return render_template("login.html")


@app.route("/admin/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("index"))


@app.route("/admin")
@admin_required
def admin():
    return render_template("admin.html", products=load_products())


@app.route("/admin/add", methods=["POST"])
@admin_required
def add_product():
    fields, error = product_fields(request.form)
    if error:
        flash(error, "error")
        return redirect(url_for("admin"))
    images = save_images(request.files.getlist("photos"))
    if not images:
        flash("Add at least one photo (JPG, PNG, WEBP or GIF).", "error")
        return redirect(url_for("admin"))
    with _lock:
        items = load_products()
        items.insert(0, {"id": uuid.uuid4().hex[:10], **fields, "images": images})
        save_products(items)
    flash(f"{fields['name']} added.", "ok")
    return redirect(url_for("admin"))


@app.route("/admin/edit/<pid>", methods=["POST"])
@admin_required
def edit_product(pid):
    fields, error = product_fields(request.form)
    if error:
        flash(error, "error")
        return redirect(url_for("admin"))
    new_images = save_images(request.files.getlist("photos"))
    with _lock:
        items = load_products()
        for p in items:
            if p["id"] == pid:
                p.update(fields)
                p["images"] += new_images
                save_products(items)
                flash(f"{fields['name']} saved.", "ok")
                break
        else:
            abort(404)
    return redirect(url_for("admin"))


@app.route("/admin/remove-photo/<pid>/<path:img>", methods=["POST"])
@admin_required
def remove_photo(pid, img):
    with _lock:
        items = load_products()
        for p in items:
            if p["id"] == pid and img in p["images"]:
                if len(p["images"]) == 1:
                    flash("A product needs at least one photo. Add another first.", "error")
                    return redirect(url_for("admin"))
                p["images"].remove(img)
                delete_image(img)
                save_products(items)
                break
    return redirect(url_for("admin"))


@app.route("/admin/logo", methods=["POST"])
@admin_required
def upload_logo():
    saved = save_images(request.files.getlist("logo")[:1])
    if not saved:
        flash("Choose a logo image (PNG, JPG or WEBP).", "error")
    else:
        with _lock:
            old = load_settings().get("logo")
            SETTINGS_FILE.write_text(json.dumps({"logo": saved[0]}), encoding="utf-8")
            if old:
                delete_image(old)
        flash("Logo updated.", "ok")
    return redirect(url_for("admin"))


@app.route("/admin/delete/<pid>", methods=["POST"])
@admin_required
def delete_product(pid):
    with _lock:
        items = load_products()
        keep = [p for p in items if p["id"] != pid]
        for p in items:
            if p["id"] == pid:
                for img in p["images"]:
                    delete_image(img)
        save_products(keep)
    flash("Product deleted.", "ok")
    return redirect(url_for("admin"))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
