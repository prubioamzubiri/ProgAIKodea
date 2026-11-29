import json
from openai import OpenAI
from tools.adibideak.tool_tiempo import obtener_tiempo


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

client = OpenAI(base_url="http://localhost:11434/v1", api_key="colibri")

messages = [{"role": "system", "content": "Eres un asistente del tiempo."},]


sarrera_testua = input(">> ")

while sarrera_testua != "exit":
    messages.append({"role": "user", "content": sarrera_testua})


    while True:
        response = client.chat.completions.create(
            model="mistral",
            messages=messages,
            stream=True,
            tools=TOOLS,
        )
        erantzuna = ""
        tool_calls = {}  # index -> {"id", "name", "arguments"}
        for chunk in response:
            delta = chunk.choices[0].delta
            if delta.content:
                print(delta.content, end="", flush=True)
                erantzuna += delta.content
            # Tool calls arrive in delta.tool_calls, not in delta.content
            for tc in delta.tool_calls or []:
                t = tool_calls.setdefault(tc.index, {"id": "", "name": "", "arguments": ""})
                if tc.id:
                    t["id"] = tc.id
                if tc.function and tc.function.name:
                    t["name"] += tc.function.name
                if tc.function and tc.function.arguments:
                    t["arguments"] += tc.function.arguments
        print()

        if not tool_calls:
            # No tool requested: this is the final answer
            messages.append({"role": "assistant", "content": erantzuna})
            break

        # Save the assistant message with its tool_calls
        messages.append({
            "role": "assistant",
            "content": erantzuna,
            "tool_calls": [
                {"id": t["id"], "type": "function",
                 "function": {"name": t["name"], "arguments": t["arguments"]}}
                for t in tool_calls.values()
            ],
        })

        # Run each tool and send the result back to the model
        for t in tool_calls.values():
            args = json.loads(t["arguments"] or "{}")
            print(f"  [tool] {t['name']}({args})")
            resultado = FUNCIONES[t["name"]](**args)
            messages.append({
                "role": "tool",
                "tool_call_id": t["id"],
                "content": json.dumps(resultado, ensure_ascii=False),
            })
        # Loop again: the model reads the results and writes the answer

    sarrera_testua = input(">> ")

