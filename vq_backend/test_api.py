import requests

payload = {"url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ"}

r = requests.post("http://127.0.0.1:8000/api/transcribe/", json=payload)

print("status:", r.status_code)
print("response:", r.text)
