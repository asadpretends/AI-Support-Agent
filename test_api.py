import requests
import json

response = requests.post(
    "http://localhost:8000/api/chat",
    json={"message": "What is the return policy?", "session_id": "test1"},
    stream=True
)

for line in response.iter_lines():
    if line:
        print(line.decode("utf-8"))
