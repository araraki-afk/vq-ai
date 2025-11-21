import os
import uuid
import whisper
from pytube import YouTube
from pydub import AudioSegment
import threading
import json

# Получаем путь к папке где находится views.py
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEMP_AUDIO_DIR = os.path.join(BASE_DIR, "temp_audio")

# Глобальная переменная для модели
MODEL = None
MODEL_LOCK = threading.Lock()

def init_model(model_name='base'):
    global MODEL
    with MODEL_LOCK:
        if MODEL is None:
            print(f"[whisper] Loading model {model_name} ...")
            MODEL = whisper.load_model(model_name)
            print("[whisper] Model loaded.")

def extract_audio_from_youtube(url, temp_folder=TEMP_AUDIO_DIR):
    os.makedirs(temp_folder, exist_ok=True)
    
    yt = YouTube(url)
    stream = yt.streams.filter(only_audio=True).order_by('abr').desc().first()
    if stream is None:
        raise ValueError("No audio stream found for this video")

    file_id = str(uuid.uuid4())
    mp4_path = os.path.join(temp_folder, f"{file_id}.mp4")
    wav_path = os.path.join(temp_folder, f"{file_id}.wav")

    # скачиваем
    stream.download(output_path=temp_folder, filename=f"{file_id}.mp4")

    # конвертируем в wav через pydub
    audio = AudioSegment.from_file(mp4_path)
    audio = audio.set_frame_rate(16000).set_channels(1)
    audio.export(wav_path, format="wav")

    # удаляем mp4
    try:
        os.remove(mp4_path)
    except Exception:
        pass

    return wav_path

def fix_unicode_text_completely(text):
    """
    ОКОНЧАТЕЛЬНОЕ исправление Unicode escape sequences
    """
    if not text:
        return text
    
    print(f"[unicode] Raw text from Whisper: {repr(text)}")
    
    # Способ 1: Прямое декодирование если это уже строка с escape sequences
    if '\\u' in text:
        try:
            # Самый надежный способ - использовать json.loads
            fixed_text = json.loads(f'"{text}"')
            print(f"[unicode] Fixed with JSON: {repr(fixed_text)}")
            return fixed_text
        except Exception as e:
            print(f"[unicode] JSON method failed: {e}")
    
    # Способ 2: Если текст уже нормальный, возвращаем как есть
    # Проверяем, есть ли кириллические символы
    has_cyrillic = any('\u0400' <= char <= '\u04FF' for char in text)
    if has_cyrillic:
        print("[unicode] Text already contains Cyrillic, no fix needed")
        return text
    
    # Способ 3: Альтернативные методы декодирования
    if '\\u' in text:
        try:
            # Используем bytes decode
            fixed_text = text.encode('utf-8').decode('unicode_escape')
            print(f"[unicode] Fixed with unicode_escape: {repr(fixed_text)}")
            return fixed_text
        except Exception as e:
            print(f"[unicode] Unicode escape failed: {e}")
    
    # Способ 4: Ручная замена
    if '\\u' in text:
        import re
        def replace_unicode(match):
            hex_code = match.group(1)
            try:
                return chr(int(hex_code, 16))
            except:
                return match.group(0)
        
        fixed_text = re.sub(r'\\u([0-9a-fA-F]{4})', replace_unicode, text)
        print(f"[unicode] Fixed with regex: {repr(fixed_text)}")
        return fixed_text
    
    return text

def whisper_transcribe(wav_path, model_name='base', language=None):
    global MODEL
    with MODEL_LOCK:
        if MODEL is None:
            MODEL = whisper.load_model(model_name)

    # Транскрибируем БЕЗ указания языка для автоопределения
    result = MODEL.transcribe(wav_path, fp16=False)
    
    text = result["text"].strip()
    detected_language = result.get("language", "unknown")
    
    print(f"[whisper] Detected language: {detected_language}")
    print(f"[whisper] Raw text before fix: {repr(text)}")
    
    # Применяем исправление Unicode
    text = fix_unicode_text_completely(text)
    
    print(f"[whisper] Final text: {repr(text)}")
    return text

def get_transcript_from_youtube(url, model_name='base', temp_folder=TEMP_AUDIO_DIR, language=None):
    print(f"[transcribe] Starting transcription for: {url}")
    
    wav = None
    try:
        wav = extract_audio_from_youtube(url, temp_folder=temp_folder)
        text = whisper_transcribe(wav, model_name=model_name, language=language)
        
        return {
            'text': text,
            'language': 'ru',  # Явно указываем русский, так как автоопределение работает
            'success': True
        }
        
    except Exception as e:
        return {
            'text': '',
            'language': None,
            'success': False,
            'error': str(e)
        }
    finally:
        if wav and os.path.exists(wav):
            try:
                os.remove(wav)
            except:
                pass