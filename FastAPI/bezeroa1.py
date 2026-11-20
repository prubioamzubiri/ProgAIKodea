import requests

r = requests.get("https://jsonplaceholder.typicode.com/todos/1", timeout=10)

print(r.status_code) # 200
print(r.text) # testua (JSON formatuan)
print(r.json()) # Python dict
# {'userId ': 1, 'id': 1, 'title ': 'delectus aut autem', 'completed ': False}

JP = "https://jsonplaceholder.typicode.com"

zeregina = requests.get(f"{JP}/todos/1", timeout=10).json()
print(zeregina["title"]) # delectus aut autem
print(zeregina["completed"]) # False
erabiltzailea = requests.get(f"{JP}/users/1", timeout=10).json()
print(erabiltzailea["name"]) # Leanne Graham
print(erabiltzailea["address"]["city"]) # Gwenborough
print(erabiltzailea["company"]["name"]) # Romaguera -Crona

"""
gure_API = "http://192.168.222.1:8000"

zeregina = f"{gure_API}/score"
r = requests.get(zeregina, timeout=10)
print(r.status_code) # 200
print(r.text) # testua (JSON formatuan)

print(r.json()["score"])
"""
r = requests.get(f"{JP}/todos", params={"userId": 1}, timeout=10)
print(r.text)


zereginak = r.json() # list[dict]

print(len(zereginak)) # 20

for zeregina in zereginak:
    print(zeregina["title"])

for i in range(len(zereginak)):
    print(f"{i+1}. {zereginak[i]["title"]}")

print(r.url)

METEO = "https://api.open-meteo.com/v1/forecast"

parametroak = {
    "latitude": 43.32, "longitude": -1.98, # Donostia
    "current": "temperature_2m ,wind_speed_10m",
    "timezone": "Europe/Madrid",
}
r = requests.get(METEO, params=parametroak , timeout=10)
r.raise_for_status()

print(r.text)

datuak = r.json()


print(f"{r.url} \n \n")

print(f"{datuak["current"]["temperature_2m"]} {datuak["current_units"]["temperature_2m"]}")

parametroak["hourly"] = "temperature_2m"
parametroak["forecast_days"] = 1

##### URL?hourly=temperature_2m&forecast_days=1

req = requests.get(METEO, params=parametroak, timeout=10)
datuak = req.json()
print(req.url)

orduak = datuak["hourly"]["time"]
tenperaturak = datuak["hourly"]["temperature_2m"]
for ordua, t in list(zip(orduak, tenperaturak)):
    print(ordua[11:], t) 

print("Gehienez:", max(tenperaturak))

def tenperatura_atera(lat, lon):

    parametroak = {
    "latitude": lat,
    "longitude": lon,
    "current": "temperature_2m ,wind_speed_10m",
    "timezone": "Europe/Madrid",
    }

    r = requests.get(METEO,
                     params=parametroak, 
                     timeout=10)
    datuak = r.json()

    return f"{datuak["current"]["temperature_2m"]} {datuak["current_units"]["temperature_2m"]}"


print(tenperatura_atera(0,0))

HIRIAK = {"Donostia": (43.32, -1.98),
          "Bilbo": (43.26, -2.93),
          "Gasteiz": (42.85, -2.67)}

for izena, (lat, lon) in HIRIAK.items():
    print(f"{izena}: {tenperatura_atera(lat,lon)}")


POKEMON = "https://pokeapi.co/api/v2/"

for id in range(1,600):
    url = f"{POKEMON}/pokemon/{id}"

URL="http://192.168.222.10:8000"

SARRERA_JSON ={
    "izenburua": "izenburua"
}


req = requests.post(f"{URL}/zereginak", json=SARRERA_JSON, timeout=10)
print(requests.get(f"{URL}/zereginak", timeout=10).json())