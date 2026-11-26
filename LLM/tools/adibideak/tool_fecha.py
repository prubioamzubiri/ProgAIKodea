"""
Tools de fecha y hora para usar con la API de OpenAI contra un servidor local
(Ollama, Colibri o cualquier servidor compatible con OpenAI).

Idea clave para clase: el modelo NO sabe qué día es hoy. Solo conoce los datos
con los que se entrenó. Si le preguntas "¿qué día es hoy?" se lo inventará...
salvo que le demos una tool que lo consulte en el reloj del ordenador.

Tres tools:
  1. fecha_hora_actual(zona)                 -> fecha, hora y día de la semana
  2. dias_entre_fechas(fecha_fin, fecha_inicio) -> cuántos días hay entre dos fechas
  3. sumar_dias(dias, fecha)                 -> qué fecha será dentro de N días

(En 2 y 3 la fecha de inicio es opcional: si falta, se usa la de hoy.)

No necesita internet: todo se calcula con la librería estándar de Python.

Requisitos:
    pip install openai tzdata   # tzdata solo hace falta en Windows
    ollama pull qwen2.5         # el modelo TIENE que soportar tools
"""

import json
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from openai import OpenAI

# --- Cliente -------------------------------------------------------------------
client = OpenAI(
    base_url="http://localhost:11434/v1",  # Ollama. Para Colibri, pon su URL/puerto
    api_key="no-hace-falta",
)
MODELO = "qwen2.5"

ZONA_POR_DEFECTO = "Europe/Madrid"

# Nombres en castellano (no dependemos del "locale" del sistema, que varía mucho)
DIAS_SEMANA = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre"]


# --- Funciones reales -----------------------------------------------------------
def _hoy() -> date:
    return datetime.now(ZoneInfo(ZONA_POR_DEFECTO)).date()


def _leer_fecha(texto: str | None) -> date:
    """Convierte 'AAAA-MM-DD' en un objeto date. Vacío o 'hoy' -> la fecha de hoy.
    (Lanza ValueError si no es válida.)"""
    if not texto or texto.strip().lower() == "hoy":
        return _hoy()
    return date.fromisoformat(texto.strip())


def _describir(d: date) -> str:
    """Ejemplo: 'jueves, 26 de noviembre de 2026'."""
    return f"{DIAS_SEMANA[d.weekday()]}, {d.day} de {MESES[d.month - 1]} de {d.year}"


def fecha_hora_actual(zona: str = ZONA_POR_DEFECTO) -> dict:
    """Devuelve la fecha y la hora actuales en una zona horaria."""
    try:
        ahora = datetime.now(ZoneInfo(zona))
    except ZoneInfoNotFoundError:
        return {"error": f"Zona horaria desconocida: '{zona}'. "
                         "Usa nombres como 'Europe/Madrid' o 'America/New_York'."}
    return {
        "zona": zona,
        "fecha": ahora.date().isoformat(),
        "hora": ahora.strftime("%H:%M"),
        "dia_semana": DIAS_SEMANA[ahora.weekday()],
        "texto": f"{_describir(ahora.date())}, {ahora:%H:%M}",
    }


def dias_entre_fechas(fecha_fin: str, fecha_inicio: str = "") -> dict:
    """Cuenta los días entre dos fechas con formato AAAA-MM-DD (inicio por defecto: hoy)."""
    try:
        inicio, fin = _leer_fecha(fecha_inicio), _leer_fecha(fecha_fin)
    except ValueError:
        return {"error": "Las fechas deben tener formato AAAA-MM-DD, p. ej. 2026-12-25"}
    dias = (fin - inicio).days
    resultado = {
        "fecha_inicio": _describir(inicio),
        "fecha_fin": _describir(fin),
        "dias": dias,  # negativo si fecha_fin es anterior a fecha_inicio
        "semanas": round(dias / 7, 1),
    }
    # Los modelos suelen poner el año de sus datos de entrenamiento (p. ej. 2023).
    # Un aviso claro en la respuesta de la tool les permite corregirse solos.
    if fin < _hoy() and not fecha_inicio:
        resultado["aviso"] = (f"Esa fecha ya ha pasado: hoy es {_hoy().isoformat()}. "
                              "Si preguntaban por la próxima vez, repite con el año correcto.")
    return resultado


def sumar_dias(dias: int, fecha: str = "") -> dict:
    """Suma (o resta, si es negativo) un número de días a una fecha (por defecto: hoy)."""
    try:
        resultado = _leer_fecha(fecha) + timedelta(days=int(dias))
    except ValueError:
        return {"error": "La fecha debe tener formato AAAA-MM-DD y los días ser un número entero"}
    return {"fecha": resultado.isoformat(), "texto": _describir(resultado)}


# --- Descripción de las tools para el modelo ------------------------------------
PARAM_FECHA = {"type": "string", "description": "Fecha con formato AAAA-MM-DD, p. ej. '2026-12-25'"}
# Truco de diseño: si la fecha es opcional y por defecto es HOY, el modelo no tiene
# que adivinar la fecha actual (que es justo lo que hace mal).
PARAM_FECHA_HOY = {"type": "string", "description": "Fecha con formato AAAA-MM-DD. "
                   "Si es hoy, NO la pongas (no la inventes): por defecto se usa la de hoy."}

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "fecha_hora_actual",
            "description": "Devuelve la fecha, la hora y el día de la semana actuales. "
                           "Úsala SIEMPRE que haga falta saber qué día u hora es hoy, "
                           "porque tú no lo sabes.",
            "parameters": {
                "type": "object",
                "properties": {
                    "zona": {
                        "type": "string",
                        "description": "Zona horaria IANA, p. ej. 'Europe/Madrid', "
                                       "'America/Mexico_City'. Por defecto 'Europe/Madrid'.",
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "dias_entre_fechas",
            "description": "Calcula cuántos días hay entre dos fechas. Para '¿cuánto falta "
                           "para...?' deja fecha_inicio vacía (se usa hoy).",
            "parameters": {
                "type": "object",
                "properties": {"fecha_inicio": PARAM_FECHA_HOY, "fecha_fin": PARAM_FECHA},
                "required": ["fecha_fin"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "sumar_dias",
            "description": "Calcula qué fecha será dentro de N días (o hace N días si N es negativo).",
            "parameters": {
                "type": "object",
                "properties": {
                    "fecha": PARAM_FECHA_HOY,
                    "dias": {"type": "integer", "description": "Días a sumar (negativo para restar)"},
                },
                "required": ["dias"],
            },
        },
    },
]

FUNCIONES = {
    "fecha_hora_actual": fecha_hora_actual,
    "dias_entre_fechas": dias_entre_fechas,
    "sumar_dias": sumar_dias,
}


# --- Bucle de conversación (igual que en los otros ejemplos) --------------------
SISTEMA = (
    "Eres un asistente útil. NO sabes qué día es hoy: tus datos de entrenamiento son "
    "antiguos. Si la pregunta depende de la fecha actual ('hoy', 'mañana', 'cuánto "
    "falta'...), llama PRIMERO a fecha_hora_actual y usa esa fecha en las demás "
    "herramientas. No hagas tú las cuentas de días. Llama a las herramientas "
    "directamente, sin anunciarlo. Si una herramienta devuelve un 'aviso', corrige "
    "los datos y vuelve a llamarla antes de responder. Responde en castellano."
)


def preguntar(pregunta: str, max_pasos: int = 6) -> str:
    mensajes = [
        {"role": "system", "content": SISTEMA},
        {"role": "user", "content": pregunta},
    ]

    for _ in range(max_pasos):  # límite para evitar bucles infinitos
        msg = client.chat.completions.create(
            model=MODELO, messages=mensajes, tools=TOOLS,
            temperature=0,  # respuestas más estables: mejor para usar tools
        ).choices[0].message

        if not msg.tool_calls:
            return msg.content

        mensajes.append(msg)
        for llamada in msg.tool_calls:
            nombre = llamada.function.name
            args = {}
            try:
                args = json.loads(llamada.function.arguments or "{}")
                resultado = FUNCIONES[nombre](**args)
            except KeyError:
                resultado = {"error": f"La herramienta '{nombre}' no existe"}
            except (json.JSONDecodeError, TypeError) as e:
                resultado = {"error": f"Argumentos no válidos: {e}"}

            print(f"  [tool] {nombre}({args})")
            mensajes.append({
                "role": "tool",
                "tool_call_id": llamada.id,
                "content": json.dumps(resultado, ensure_ascii=False),
            })

    return "No he podido terminar la respuesta (demasiados pasos)."


if __name__ == "__main__":
    # Probar las funciones directamente, sin LLM
    print(fecha_hora_actual())
    print(fecha_hora_actual("America/New_York"))
    print(dias_entre_fechas(fecha_inicio="2026-01-01", fecha_fin="2026-12-25"))
    print(dias_entre_fechas(fecha_fin="2027-01-01"))   # desde hoy
    print(sumar_dias(dias=100))                        # desde hoy

    # Probar con el LLM (compara con lo que responde SIN tools: ¡se inventa la fecha!)
    print(preguntar("¿Qué día es hoy?"))
    print(preguntar("¿Cuántos días faltan para Navidad?"))
    print(preguntar("Si hoy empiezo un curso de 90 días, ¿qué día termina?"))
