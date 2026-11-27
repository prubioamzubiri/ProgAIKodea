from openai import OpenAI
from tools.adibideak.tool_tiempo import obtener_tiempo
import json

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "obtener_tiempo",
            "description": "Obtiene el tiempo que hace hoy en una ciudad.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ciudad": {
                        "type": "string",
                        "description": "Nombre de la ciudad, p. ej. 'Bilbao'",
                    }
                },
                "required": ["ciudad"],
            },
        },
    }
]

# Mapa nombre -> función, para poder añadir más tools fácilmente
FUNCIONES = {"obtener_tiempo": obtener_tiempo}

client = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")

messages = [{"role": "system", "content": "Euskarazko laguntzailea zara."},]


sarrera_testua = input(">> ")

while sarrera_testua != "exit":
    messages.append({"role": "user", "content": sarrera_testua})

    bukatua = False

    while not bukatua:


        response = client.chat.completions.create(
            model="qwen2.5:7b",
            messages=messages,
            tools=TOOLS,
        )
        erantzuna = response.choices[0].message

        if not erantzuna.tool_calls:
            print(f"llm: {erantzuna.content}")
            bukatua = True
            messages.append({"role": "assistant", "content": erantzuna})

        else:
            messages.append(erantzuna)

            for tool_use in erantzuna.tool_calls:
                tool_name = tool_use.function.name
                tool_args = json.loads(tool_use.function.arguments)
                print(f"llm: Herramienta {tool_name} con argumentos {tool_args}")
                emaitza = FUNCIONES[tool_name](**tool_args)
                messages.append({
                    "role": "tool", 
                    "tool_call_id": tool_use.id,
                    "content": str(emaitza)
                    })
        
        


    sarrera_testua = input(">> ")

#pkill -9 -f ollama-froga.py      # kills the suspended copies
#sudo systemctl restart ollama    # frees the stuck request
