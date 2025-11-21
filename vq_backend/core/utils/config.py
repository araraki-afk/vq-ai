import os
from threading import Lock

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # на уровень выше utils
TEMP_AUDIO_DIR = os.path.join(BASE_DIR, "temp_audio")
MODEL = None
MODEL_LOCK = Lock()

MAX_VIDEO_DURATION = 30 * 60