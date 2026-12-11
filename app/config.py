import os


ADMIN_EMAIL = os.getenv(
    "GRIDPULSE_ADMIN_EMAIL",
    "haitemamirat2006@gmail.com",
).strip().lower()
