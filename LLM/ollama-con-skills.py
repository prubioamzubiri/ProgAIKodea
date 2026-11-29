import json

from openai import OpenAI
from tools.adibideak.tool_tiempo import obtener_tiempo
from tools.adibideak.tool_wikipedia import buscar_wikipedia, resumen_wikipedia, PARAM_IDIOMA
from use_skills import SKILLS, TOOL_CARGAR_SKILL, cargar_skill, prompt_skills


# ---------------------------------------------------------------------------
# TOOLS
# ---------------------------------------------------------------------------

TOOLS = [
    TOOL_CARGAR_SKILL,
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

# Mapa nombre -> función
FUNCIONES = {
    "cargar_skill": cargar_skill,
    "obtener_tiempo": obtener_tiempo,
    "buscar_wikipedia": buscar_wikipedia,
    "resumen_wikipedia": resumen_wikipedia,
}


# ---------------------------------------------------------------------------
# SYSTEM PROMPT: prompt_skills() añade solo nombre + descripción de cada skill
# ---------------------------------------------------------------------------

SISTEMA = (
    "Eres un asistente útil. Para preguntas de conocimiento general usa las "
    "herramientas de Wikipedia: primero buscar_wikipedia y después resumen_wikipedia. "
    "No le digas al usuario qué herramientas usas, solo da la información. "
    "También puedes usar obtener_tiempo para dar el tiempo en una ciudad."
) + prompt_skills()

client = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")
MODELO = "qwen2.5:7b"

messages = [{"role": "system", "content": SISTEMA}]

print(f"Skills cargadas: {', '.join(SKILLS) or '(ninguna)'}")
print("Escribe 'exit' para salir.\n")

sarrera_testua = input(">> ")

while sarrera_testua != "exit":
    messages.append({"role": "user", "content": sarrera_testua})

    while True:
        response = client.chat.completions.create(
            model=MODELO,
            messages=messages,
            tools=TOOLS,
        )

        erantzuna = response.choices[0].message

        # Si el modelo no pide ninguna tool, ya tenemos la respuesta final
        if not erantzuna.tool_calls:
            print(f"\n{erantzuna.content}\n")
            messages.append({"role": "assistant", "content": erantzuna.content})
            break

        # Guardar el mensaje del asistente (con sus tool_calls) en el historial
        messages.append(erantzuna)

        # Ejecutar cada tool pedida y devolver el resultado al modelo
        for llamada in erantzuna.tool_calls:
            nombre = llamada.function.name
            args = json.loads(llamada.function.arguments)
            print(f"  [tool] {nombre}({args})")

            if nombre in FUNCIONES:
                resultado = FUNCIONES[nombre](**args)
            else:
                resultado = {"error": f"Tool desconocida: {nombre}"}

            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": llamada.id,
                    "content": json.dumps(resultado, ensure_ascii=False),
                }
            )

    sarrera_testua = input(">> ")
