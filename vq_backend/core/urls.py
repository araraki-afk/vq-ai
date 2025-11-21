from django.urls import path
from .views import transcribe_video

urlpatterns = [
    path("transcribe/", transcribe_video),
    ]
