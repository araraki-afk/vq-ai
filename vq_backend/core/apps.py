from django.apps import AppConfig
import threading

class CoreConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'core'

    def ready(self):
        # Загружаем модель Whisper однократно в отдельном потоке, чтобы не блокировать стартап
        from .utils import whisper_transcript
        # если нужно — можно выбрать модель 'base' или 'small' в зависимости от GPU
        t = threading.Thread(target=whisper_transcript.init_model, kwargs={'model_name': 'base'}, daemon=True)
        t.start()
