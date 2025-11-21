# utils/yt_dlp_transcript.py
import os
import uuid
import whisper
import yt_dlp
from pydub import AudioSegment
import threading

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEMP_AUDIO_DIR = os.path.join(BASE_DIR, "temp_audio")

MODEL = None
MODEL_LOCK = threading.Lock()

def init_model(model_name='base'):
    global MODEL
    with MODEL_LOCK:
        if MODEL is None:
            print(f"[whisper] Loading model {model_name} ...")
            MODEL = whisper.load_model(model_name)
            print("[whisper] Model loaded.")

def extract_audio_with_yt_dlp(url, temp_folder=TEMP_AUDIO_DIR):
    """
    Альтернативная функция загрузки через yt-dlp
    """
    print(f"[yt-dlp] Saving files to: {temp_folder}")
    os.makedirs(temp_folder, exist_ok=True)
    
    file_id = str(uuid.uuid4())
    output_template = os.path.join(temp_folder, f"{file_id}.%(ext)s")
    wav_path = os.path.join(temp_folder, f"{file_id}.wav")
    
    ydl_opts = {
        'format': 'bestaudio/best',
        'outtmpl': output_template,
        'quiet': False,
        'no_warnings': False,
    }
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            print(f"[yt-dlp] Downloading: {url}")
            info = ydl.extract_info(url, download=True)
            downloaded_file = ydl.prepare_filename(info)
            print(f"[yt-dlp] Downloaded: {downloaded_file}")
        
        # Конвертируем в WAV
        print(f"[yt-dlp] Converting to WAV: {wav_path}")
        audio = AudioSegment.from_file(downloaded_file)
        audio = audio.set_frame_rate(16000).set_channels(1)
        audio.export(wav_path, format="wav")
        
        # Удаляем исходный файл
        try:
            os.remove(downloaded_file)
        except:
            pass
            
        return wav_path
        
    except Exception as e:
        print(f"[yt-dlp] Error: {e}")
        raise

def get_transcript_with_yt_dlp(url, model_name='base', temp_folder=TEMP_AUDIO_DIR, language=None):
    """
    Альтернативная функция с yt-dlp
    """
    print(f"[transcribe] Using yt-dlp for: {url}")
    
    wav = None
    try:
        wav = extract_audio_with_yt_dlp(url, temp_folder=temp_folder)
        
        global MODEL
        with MODEL_LOCK:
            if MODEL is None:
                MODEL = whisper.load_model(model_name)
        
        result = MODEL.transcribe(wav, language=language, fp16=False)
        text = result["text"].strip()
        
        return {
            'text': text,
            'language': result.get('language', 'auto'),
            'success': True
        }
        
    except Exception as e:
        return {
            'text': '',
            'language': None,
            'success': False,
            'error': f"yt-dlp error: {str(e)}"
        }
    finally:
        if wav and os.path.exists(wav):
            try:
                os.remove(wav)
            except:
                pass