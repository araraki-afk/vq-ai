# views.py
import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

try:
    # Пробуем сначала yt-dlp версию
    from .utils.yt_dlp_transcript import get_transcript_with_yt_dlp as get_transcript, init_model
except ImportError:
    # Fallback на pytube версию
    try:
        from .utils.whisper_transcript import get_transcript_from_youtube as get_transcript, init_model
    except ImportError:
        import os
        import sys
        sys.path.append(os.path.join(os.path.dirname(__file__), 'utils'))
        from .utils.whisper_transcript import get_transcript_from_youtube as get_transcript, init_model

# Инициализация модели
init_model('base')

@csrf_exempt
def transcribe_video(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            url = data.get("url", "").strip()
            
            if not url:
                return JsonResponse({"error": "URL required"}, status=400)
            
            if 'youtube.com' not in url and 'youtu.be' not in url:
                return JsonResponse({"error": "Invalid YouTube URL"}, status=400)
            
            print(f"[API] Processing: {url}")
            result = get_transcript(url)
            
            if result['success']:
                return JsonResponse({
                    "text": result['text'],
                    "language": result['language'],
                    "status": "success"
                })
            else:
                return JsonResponse({
                    "error": result.get('error', 'Processing failed'),
                    "status": "error"
                }, status=500)
                
        except json.JSONDecodeError:
            return JsonResponse({"error": "Invalid JSON"}, status=400)
        except Exception as e:
            print(f"[API] Unexpected error: {e}")
            return JsonResponse({"error": "Internal server error"}, status=500)
    
    return JsonResponse({"error": "POST required"}, status=405)