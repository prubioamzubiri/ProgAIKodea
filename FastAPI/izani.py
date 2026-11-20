import requests

URL="http://192.168.222.10:8000"

SARRERA_JSON ={
    "izenburua": "Hola"
}


req = requests.post(f"{URL}/zereginak", json=SARRERA_JSON, timeout=10)



print(requests.get(f"{URL}/zereginak", timeout=10).json())