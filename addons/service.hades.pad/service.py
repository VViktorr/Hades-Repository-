import traceback
from native import startup, log
try:
    startup()
except Exception:
    log(traceback.format_exc(), True)
