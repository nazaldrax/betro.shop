# BETRO bag shop (Buy button opens WhatsApp)

Python (Flask) + HTML + JavaScript. No database needed: photos and `products.json` are saved in the `products/` folder.

## Run it
1. Install Python 3.9+ from python.org
2. In this folder:
   ```
   pip install -r requirements.txt
   python app.py
   ```
3. Open http://localhost:5000  (admin: http://localhost:5000/admin/login)

## Before you go live
Edit `config.py`:
- `SHOP_NAME`
- `WHATSAPP_NUMBER` (country code + number, digits only, e.g. `919876543210`)
- `ADMIN_USERNAME` / `ADMIN_PASSWORD` (default password is `change-me-123`, change it)

## How it works
- Admin logs in, adds a product name, price (₹) and photos. Photos go into `products/`.
- Visitors see the products. **Buy** opens WhatsApp from the visitor's own phone/number with a ready message (product + price) to your number. They press send.
- The **Contact us** button opens a pop-up where they type what they need and send it to your number.

## Putting it online
Use a host that runs Python (PythonAnywhere, Render, a VPS). Run with `gunicorn app:app` instead of `python app.py`, and serve over HTTPS.
Keep the `products/` folder on persistent storage so photos are not lost.

## Logo
The BETRO logo is in `static/logo.png`. To change it, log in as admin and use **Shop logo** on the Manage page.
