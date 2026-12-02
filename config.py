import os

# ---- EDIT THESE ------------------------------------------------------
SHOP_NAME = "BETRO"

# Your WhatsApp number with country code, digits only (no + or spaces).
# Example: India 98765 43210  ->  "919876543210"
WHATSAPP_NUMBER = "919567704615"

ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
# Change this before going live (or set the ADMIN_PASSWORD environment variable)
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "123")
# ----------------------------------------------------------------------

MAX_UPLOAD_MB = 16
ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp", "gif"}
