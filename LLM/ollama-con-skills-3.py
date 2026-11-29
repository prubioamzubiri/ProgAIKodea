import json
from openai import OpenAI
from tools.adibideak.tool_tiempo import obtener_tiempo
from tools.adibideak.tool_wikipedia import buscar_wikipedia, resumen_wikipedia, PARAM_IDIOMA

# 1) Importar las funciones de skills
from use_skills_2 import SKILLS, TOOLS_SKILLS, FUNCIONES_SKILLS, prompt_skills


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
    },
        {
        "type": "function",
        "function": {
            "name": "buscar_wikipedia",
            "description": "Busca artículos en Wikipedia sobre un tema. Devuelve una lista "
                           "de títulos con un fragmento. Úsala cuando no sepas el título "
                           "exacto del artículo.",
            "parameters": {
                "type": "object",
                "properties": {
                    "consulta": {"type": "string", "description": "Texto a buscar"},
                    "idioma": PARAM_IDIOMA,
                },
                "required": ["consulta"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "resumen_wikipedia",
            "description": "Obtiene el resumen de un artículo de Wikipedia a partir de su "
                           "título exacto (por ejemplo, uno devuelto por buscar_wikipedia).",
            "parameters": {
                "type": "object",
                "properties": {
                    "titulo": {"type": "string", "description": "Título exacto del artículo"},
                    "idioma": PARAM_IDIOMA,
                },
                "required": ["titulo"],
            },
        },
    },
]
# Mapa nombre -> función, para poder añadir más tools fácilmente
FUNCIONES = {"obtener_tiempo": obtener_tiempo, "buscar_wikipedia": buscar_wikipedia, "resumen_wikipedia": resumen_wikipedia}

SISTEMA = (
    "Eres un asistente útil. Para preguntas de conocimiento general usa las "
    "herramientas de Wikipedia: primero buscar_wikipedia y después resumen_wikipedia "
    "pero no lo indiques al usuario qué es lo que utilizas, solo da la información. "
    "Basa tu respuesta en lo que devuelvan e indica la URL."
    "También puedes usar la herramienta de obtener_tiempo para dar información sobre el tiempo en una ciudad."
)

# ---- SKILLS (con references/, assets/ y scripts/): solo hacen falta estas 3 líneas ----
TOOLS += TOOLS_SKILLS                       # 2) añadir las tools de skills
FUNCIONES.update(FUNCIONES_SKILLS)         # 3) conectar las tools con sus funciones
SISTEMA += prompt_skills()                 # 4) listar las skills en el system prompt
print(f"Skills cargadas: {', '.join(SKILLS) or '(ninguna)'}")

client = OpenAI(base_url="http://localhost:11434/v1", api_key="colibri")

messages = [{"role": "system", "content": SISTEMA},]


sarrera_testua = input(">> ")

while sarrera_testua != "exit":
    messages.append({"role": "user", "content": sarrera_testua})

    while True:
        response = client.chat.completions.create(
            model="qwen2.5:7b",
            messages=messages,
            tools=TOOLS,
        )

        erantzuna = response.choices[0].message

        # Si el modelo no pide ninguna tool, ya tenemos la respuesta final
        if not erantzuna.tool_calls:
            print(f"  [assistant] {erantzuna.content}")
            messages.append({"role": "assistant", "content": erantzuna.content})
            break  # salir ya; si no, el for de abajo recorre None

        # Guardar el mensaje del asistente (con sus tool_calls) en el historial
        messages.append(erantzuna)

        # Ejecutar cada tool pedida y devolver el resultado al modelo
        for llamada in erantzuna.tool_calls:
            nombre = llamada.function.name
            args = json.loads(llamada.function.arguments)
            print(f"  [tool] {nombre}({args})")

            resultado = FUNCIONES[nombre](**args)

            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": llamada.id,
                    "content": json.dumps(resultado, ensure_ascii=False),
                }
             )
        

    sarrera_testua = input(">> ")

