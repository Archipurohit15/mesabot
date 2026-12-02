import requests

r = requests.post("http://127.0.0.1:8000/chat",
                  json={"message": "What is the Forge program?", "history": []})
print(r.status_code)
print(r.json())