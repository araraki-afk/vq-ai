import os
import uuid
import whisper
import yt_dlp
from pydub import AudioSegment
import json
import time
from .config import TEMP_AUDIO_DIR, MODEL, MODEL_LOCK, MAX_VIDEO_DURATION
import re 


def init_model(model_name="base"):
    global MODEL
    with MODEL_LOCK:
        if MODEL is None:
            print(f"[whisper] Loading model '{model_name}'...")
            MODEL = whisper.load_model(model_name)
            print("[whisper] Model loaded successfully.")

def _fix_unicode(text: str) -> str:
    """
    Абсолютно надёжное исправление всех известных багов Whisper с кириллицей:
    - \u043f\u0440\u0438\u0432\u0435\u0442
    - \u2013 (en-dash)
    - \u041f\u0440\u0438\u0432\u0435\u0442 (даже если уже "нормальная" строка)
    Работает везде: Windows, Linux, Python 3.9–3.12
    """
    if not text:
        return text

    # 1. Самый частый случай — строка вида \u043f\u0440\u0438\u0432\u0435\u0442 (4 hex-цифры)
    def replace_four(match):
        try:
            return chr(int(match.group(1), 16))
        except:
            return match.group(0)

    text = re.sub(r'\\u([0-9a-fA-F]{4})', replace_four, text)

    # 2. Специально для \u2013, \u2014, \u2026 и других "длинных" юникодов, которые Whisper любит
    def replace_any_u(sequence):
        try:
            code = sequence[2:]  # убираем \u
            return chr(int(code, 16))
        except:
            return sequence

    # Ищем все \uXXXX и \uXXXXXXXX (8 символов — для суррогатных пар и т.п.)
    text = re.sub(r'\\u[0-9a-fA-F]{4,8}', replace_any_u, text)

    # 3. На всякий случай — если где-то уже есть нормальная кириллица, не ломаем её
    return text

def get_video_info(url):
    """Получаем длительность без скачивания всего видео"""
    ydl_opts = {'quiet': True, 'no_warnings': True}
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=False)
        return {
            'duration': info.get('duration'),
            'title': info.get('title', 'Unknown')
        }

def download_audio(url):
    """Скачиваем и конвертируем в WAV 16kHz mono"""
    os.makedirs(TEMP_AUDIO_DIR, exist_ok=True)
    file_id = str(uuid.uuid4())
    output_template = os.path.join(TEMP_AUDIO_DIR, f"{file_id}.%(ext)s")
    wav_path = os.path.join(TEMP_AUDIO_DIR, f"{file_id}.wav")

    ydl_opts = {
        'format': 'bestaudio/best',
        'outtmpl': output_template,
        'quiet': False,
        'postprocessor_hooks': [],
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            downloaded_file = ydl.prepare_filename(info)

        # Конвертация в нужный формат
        audio = AudioSegment.from_file(downloaded_file)
        audio = audio.set_frame_rate(16000).set_channels(1)
        audio.export(wav_path, format="wav")

        # Удаляем оригинал
        try:
            os.remove(downloaded_file)
        except:
            pass

        return wav_path

    except Exception as e:
        if os.path.exists(wav_path):
            try: os.remove(wav_path)
            except: pass
        raise e

def get_transcript(url: str, model_name: str = "base"):
    print(f"[transcribe] Starting: {url}")

    # 1. Проверка длительности
    try:
        info = get_video_info(url)
        duration = info.get('duration', 0)
        if duration is None or duration > MAX_VIDEO_DURATION:
            return {
                'success': False,
                'error': f'Видео слишком длинное (>{MAX_VIDEO_DURATION//60} мин). Сейчас: {duration//60 if duration else "неизвестно"} мин'
            }
    except Exception as e:
        return {'success': False, 'error': f'Не удалось получить информацию о видео: {e}'}

    wav_path = None
    try:
        # 2. Скачивание
        wav_path = download_audio(url)

        # 3. Загрузка модели (один раз)
        init_model(model_name)

        # 4. Транскрипция
        print(f"[whisper] Transcribing {os.path.getsize(wav_path)/1e6:.1f} MB...")
        result = MODEL.transcribe(wav_path, fp16=False)  # language=None → автоопределение

        raw_text = result["text"].strip()
        clean_text = _fix_unicode(raw_text)
        detected_lang = result.get("language", "unknown")

        print(f"[whisper] Language: {detected_lang}")
        print(f"[whisper] Text length: {len(clean_text)} chars")

        return {
            'success': True,
            'text': clean_text,
            'language': detected_lang,
            'title': info.get('title', ''),
            'duration': duration
        }

    except Exception as e:
        print(f"[transcribe] Error: {e}")
        return {
            'success': False,
            'error': str(e)
        }
    finally:
        if wav_path and os.path.exists(wav_path):
            try:
                os.remove(wav_path)
            except:
                pass