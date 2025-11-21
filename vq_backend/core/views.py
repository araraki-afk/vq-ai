import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .utils.transcribe import get_transcript


@csrf_exempt
def transcribe_video(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)

    try:
        data = json.loads(request.body)
        url = data.get("url", "").strip()

        if not url:
            return JsonResponse({"error": "URL required"}, status=400)

        if 'youtube.com' not in url and 'youtu.be' not in url:
            return JsonResponse({"error": "Only YouTube URLs supported"}, status=400)

        print(f"[API] New request: {url}")
        result = get_transcript(url, model_name="base")

        if result['success']:
            response_data = {
                "status": "success",
                "text": result['text'],
                "language": result['language'],
                "title": result.get('title', ''),
                "duration_seconds": result.get('duration'),
            }
            return JsonResponse(response_data, json_dumps_params={'ensure_ascii': False})

        else:
            return JsonResponse({
                "status": "error",
                "error": result.get('error', 'Unknown error')
            }, json_dumps_params={'ensure_ascii': False})

    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)
    except Exception as e:
        print(f"[API] Unexpected error: {e}")
        import traceback
        traceback.print_exc()  # на всякий случай в консоли
        return JsonResponse({"error": "Server error"}, status=500)