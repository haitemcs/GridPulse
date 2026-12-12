import os


# The administrator account is identified by this email address.
# It must be provided through the environment. There is deliberately no
# default, so a deployment cannot grant admin rights to a built-in address.
ADMIN_EMAIL = os.environ.get("GRIDPULSE_ADMIN_EMAIL", "").strip().lower()

if not ADMIN_EMAIL:
    raise RuntimeError("GRIDPULSE_ADMIN_EMAIL must be set in the environment")
