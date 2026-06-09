import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.environ["BOT_TOKEN"]
CHAT_ID   = os.environ["CHAT_ID"]

ACCOUNTS = [
    {"id": "account1", "username": "lockedzn"},
    {"id": "account2", "username": "lockedunit"},
]

TIMEZONE      = "Asia/Jakarta"
WEEKDAY_SLOTS = ["08:30", "13:45", "16:00", "20:00"]
WEEKEND_SLOTS = ["10:00", "12:00", "14:00", "16:00", "18:00"]

TEXT_COLOR   = (255, 255, 255)
STROKE_COLOR = (0, 0, 0)

BASE_DIR    = os.path.dirname(os.path.abspath(__file__))
INBOX_DIR   = os.path.join(BASE_DIR, "inbox")
OVERLAY_DIR = os.path.join(BASE_DIR, "overlays")
STATE_FILE  = os.path.join(BASE_DIR, "last_run.json")

PHOTOS_PER_ACCOUNT = 4
HASHTAGS = "#motivasi #disiplin #mindset #selfimprovement #fyp #kaya #lockedin"

FORMATS = [
    "CONTRAST",
    "SINGLE WORD",
    "SILENT CALLOUT",
    "THE REFRAME",
    "DARK MIRROR",
    "NEVER ENOUGH",
    "RELATABLE",
    "DECLARATION",
    "ORIGIN",
    "ONE SHOT",
]

ACCOUNT_CONFIG = {
    "account1": {
        "formats": [
            "CONTRAST", "SINGLE WORD", "SILENT CALLOUT",
            "THE REFRAME", "DARK MIRROR", "NEVER ENOUGH",
            "RELATABLE", "DECLARATION", "ORIGIN", "ONE SHOT",
        ],
        "text_style": (
            "Mix short and medium freely. "
            "Some slides 2-3 words, some a short sentence. "
            "Vary length within the same post."
        ),
    },
    "account2": {
        "formats": [
            "CONTRAST", "SINGLE WORD", "SILENT CALLOUT",
            "THE REFRAME", "NEVER ENOUGH", "RELATABLE",
            "DECLARATION", "ORIGIN", "ONE SHOT",
        ],
        "text_style": (
            "Lean short and punchy. Most slides 2-5 words. "
            "One short sentence per slide max."
        ),
    },
}
