"""
SafeGuard AI - Configuration Constants
"""
import os
from dotenv import load_dotenv

# Load .env BEFORE any os.getenv() calls below.
# This MUST happen here (not in main.py) because config.py is imported
# by many modules at startup, before main.py's lifespan runs.
load_dotenv()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ──────────────────────────── YOLO Model ────────────────────────────
MODEL_PATH = os.path.join(BASE_DIR, "models", "best.pt")
CONFIDENCE_THRESHOLD = 0.5
IOU_THRESHOLD = 0.45
FRAME_SIZE = 640  # Resize input frames to 640x640

# ──────────────────────────── SH17 Class Map ────────────────────────
# EXACT order from the SH17 PPE dataset (17 classes, 0-indexed)
CLASS_NAMES = {
    0:  "Person",
    1:  "Head",
    2:  "Face",
    3:  "Glasses",
    4:  "Face-mask-medical",
    5:  "Face-guard",
    6:  "Ear",
    7:  "Earmuffs",
    8:  "Hands",
    9:  "Gloves",
    10: "Foot",
    11: "Shoes",
    12: "Safety-vest",
    13: "Tools",
    14: "Helmet",
    15: "Medical-suit",
    16: "Safety-suit",
}

# ──────────────────────────── Key Class IDs ─────────────────────────
PERSON_CLASS_ID = 0
HEAD_CLASS_ID = 1
FACE_CLASS_ID = 2
HELMET_CLASS_ID = 14
VEST_CLASS_ID = 12
GLOVES_CLASS_ID = 9
SHOES_CLASS_ID = 11
EARMUFFS_CLASS_ID = 7
FACE_GUARD_CLASS_ID = 5
FACE_MASK_CLASS_ID = 4
MEDICAL_SUIT_CLASS_ID = 15
SAFETY_SUIT_CLASS_ID = 16

# PPE items that should overlap with a Person bounding box
PPE_ITEMS = {
    HELMET_CLASS_ID: "Helmet",
    VEST_CLASS_ID: "Safety Vest",
}

# ──────────────────────────── PPE Logic ─────────────────────────────
PPE_CONTAINMENT_THRESHOLD = 0.3
HELMET_HEAD_OVERLAP_THRESHOLD = 0.2

# ──────────────────────────── Fall Detection ────────────────────────
FALL_ASPECT_RATIO_THRESHOLD = 1.2   # width/height > 1.2 = fallen
FALL_PERSISTENCE_SECONDS = 2.0      # Must persist for 2 seconds

# ──────────────────────────── Violation Filtering ───────────────────
VIOLATION_PERSISTENCE_SECONDS = 3.0  # Alert only after 3 seconds
SNAPSHOT_COOLDOWN_SECONDS = 10.0     # Min time between snapshots for same track

# ──────────────────────────── Pipeline ──────────────────────────────
MAX_QUEUE_SIZE = 2          # Raw frame queue (small = low latency)
OUTPUT_QUEUE_SIZE = 4       # Output frame buffer (larger = smoother stream)
CAMERA_SOURCE = 0           # 0 for webcam, or RTSP URL string
TARGET_DISPLAY_FPS = 24     # Cap the MJPEG stream framerate
STREAM_JPEG_QUALITY = 75    # JPEG encode quality for stream (lower = faster)
PRODUCER_FPS_CAP = 30       # Don't capture faster than this

# ──────────────────────────── Privacy ───────────────────────────────
PRIVACY_MODE = True
BLUR_KERNEL_SIZE = 99       # Gaussian blur kernel

# ──────────────────────────── Database ──────────────────────────────
DATABASE_URL = f"sqlite:///{os.path.join(BASE_DIR, 'safeguard.db')}"

# ──────────────────────────── Snapshots ─────────────────────────────
SNAPSHOTS_DIR = os.path.join(BASE_DIR, "snapshots")
os.makedirs(SNAPSHOTS_DIR, exist_ok=True)
os.makedirs(os.path.join(BASE_DIR, "models"), exist_ok=True)

# ──────────────────────────── Compliance ────────────────────────────
SHIFT_DURATION_HOURS = 8

# ──────────────────────────── Twilio Alerts ─────────────────────────
# Credentials are loaded from backend/.env via python-dotenv (see main.py).
# Leave these blank here; they are populated at runtime from env vars.
TWILIO_ACCOUNT_SID    = os.getenv("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH_TOKEN     = os.getenv("TWILIO_AUTH_TOKEN", "")
TWILIO_FROM_NUMBER    = os.getenv("TWILIO_FROM_NUMBER", "")   # e.g. +14155552671
TWILIO_TO_NUMBER      = os.getenv("TWILIO_TO_NUMBER", "")     # Manager's number

# Minimum seconds between repeated alerts for the same event type.
# Prevents alert storms when a violation / fall persists for a long time.
ALERT_COOLDOWN_SECONDS = int(os.getenv("ALERT_COOLDOWN_SECONDS", "30"))

# Base URL where FastAPI is reachable from the internet (used to build media URLs).
# For WhatsApp image attachments, this MUST be a public URL (e.g. ngrok).
# For SMS / MMS (US), your LAN IP may be sufficient.
BASE_SERVER_URL = os.getenv("BASE_SERVER_URL", "http://localhost:8000")

# Path to the alert log file
ALERTS_LOG_PATH = os.path.join(BASE_DIR, "alerts.log")
