"""
Tools de archivos locales para usar con la API de OpenAI contra un servidor local
(Ollama, Colibri o cualquier servidor compatible con OpenAI).

Idea clave para clase: dar a un LLM acceso a tu disco es peligroso. El modelo
puede pedir (por error o porque alguien se lo "pide" en un documento) cosas como
leer '../../.ssh/id_rsa' o '/etc/passwd'. Por eso estas tools:
  - solo pueden ver una carpeta concreta (CARPETA_BASE), nunca salir de ella;
  - son de SOLO LECTURA: no hay tool para escribir ni borrar;
  - solo leen ficheros de texto y con un tamaño máximo.

Tres tools:
  1. listar_ficheros(subcarpeta)        -> todos los ficheros (también en subcarpetas)
  2. leer_fichero(ruta)                 -> contenido de un fichero de texto
  3. buscar_en_ficheros(texto)          -> qué ficheros contienen esas palabras (y en qué línea)

Si no existe la carpeta, se crea una de ejemplo con algunos documentos.

Requisitos:
    pip install openai
    ollama pull qwen2.5        # el modelo TIENE que soportar tools
"""

import json
from pathlib import Path

from openai import OpenAI

# --- Configuración -------------------------------------------------------------
client = OpenAI(
    base_url="http://localhost:11434/v1",  # Ollama. Para Colibri, pon su URL/puerto
    api_key="no-hace-falta",
)
MODELO = "qwen2.5"

# La ÚNICA carpeta a la que el modelo tiene acceso (junto a este script)
CARPETA_BASE = (Path(__file__).parent / "documentos").resolve()
EXTENSIONES_TEXTO = {".txt", ".md", ".csv", ".json", ".py", ".html", ".xml", ".log"}
MAX_CARACTERES = 4000   # lo que se devuelve como mucho al modelo (su contexto es limitado)
MAX_RESULTADOS = 20     # coincidencias máximas en una búsqueda


# --- Seguridad: no salir nunca de CARPETA_BASE -----------------------------------
def ruta_segura(ruta: str) -> Path:
    """
    Convierte la ruta que pide el modelo en una ruta real DENTRO de CARPETA_BASE.
    resolve() elimina los '..' y sigue los enlaces simbólicos; después comprobamos
    que el resultado sigue estando dentro de la carpeta permitida.
    """
    completa = (CARPETA_BASE / ruta.strip().lstrip("/\\")).resolve()
    if not completa.is_relative_to(CARPETA_BASE):
        raise PermissionError(f"Acceso denegado: '{ruta}' está fuera de la carpeta permitida")
    return completa


def _relativa(p: Path) -> str:
    """Ruta que ve el modelo: relativa a CARPETA_BASE (no le enseñamos rutas reales)."""
    return p.relative_to(CARPETA_BASE).as_posix() or "."


# --- Funciones reales -----------------------------------------------------------
def listar_ficheros(subcarpeta: str = "") -> dict:
    """Lista TODOS los ficheros dentro de CARPETA_BASE (o de una subcarpeta), también
    los de las subcarpetas. Así el modelo ve todo el árbol de una vez y no tiene que
    adivinar nombres de carpetas."""
    try:
        carpeta = ruta_segura(subcarpeta)
    except PermissionError as e:
        return {"error": str(e)}
    if not carpeta.is_dir():
        return {"error": f"No existe la carpeta '{subcarpeta}'. "
                         "Llama a listar_ficheros sin subcarpeta para verlo todo."}

    ficheros = []
    for p in sorted(carpeta.rglob("*")):
        if p.is_file() and not any(parte.startswith(".") for parte in p.parts):  # sin ocultos
            ficheros.append({"ruta": _relativa(p), "bytes": p.stat().st_size})
    return {"carpeta": _relativa(carpeta), "ficheros": ficheros}


def leer_fichero(ruta: str) -> dict:
    """Devuelve el contenido de un fichero de texto (recortado a MAX_CARACTERES)."""
    try:
        fichero = ruta_segura(ruta)
    except PermissionError as e:
        return {"error": str(e)}
    if not fichero.is_file():
        return {"error": f"No existe el fichero '{ruta}'. Usa listar_ficheros para ver cuáles hay."}
    if fichero.suffix.lower() not in EXTENSIONES_TEXTO:
        return {"error": f"Solo se pueden leer ficheros de texto ({', '.join(sorted(EXTENSIONES_TEXTO))})"}

    texto = fichero.read_text(encoding="utf-8", errors="replace")
    recortado = len(texto) > MAX_CARACTERES
    return {
        "ruta": _relativa(fichero),
        "contenido": texto[:MAX_CARACTERES],
        "recortado": recortado,  # si es True, el modelo sabe que no lo ha visto entero
    }


def buscar_en_ficheros(texto: str) -> dict:
    """Busca palabras (sin distinguir mayúsculas) en todos los ficheros de texto.
    No busca la frase exacta: una línea cuenta si contiene ALGUNA de las palabras, y
    se ordenan primero las que contienen más. Los modelos suelen buscar frases como
    'mejor nota LLM' que nunca aparecen tal cual."""
    palabras = [w for w in texto.lower().split() if len(w) >= 3]  # fuera 'de', 'la'...
    if not palabras:
        return {"error": "Indica al menos una palabra de 3 letras o más"}

    coincidencias = []
    for fichero in sorted(CARPETA_BASE.rglob("*")):
        if not fichero.is_file() or fichero.suffix.lower() not in EXTENSIONES_TEXTO:
            continue
        lineas = fichero.read_text(encoding="utf-8", errors="replace").splitlines()
        for n, linea in enumerate(lineas, start=1):
            aciertos = sum(w in linea.lower() for w in palabras)
            if aciertos:
                c = {"fichero": _relativa(fichero), "linea": n,
                     "texto": linea.strip()[:200], "palabras": aciertos}
                # En un CSV una fila sola no se entiende sin saber qué es cada columna
                if fichero.suffix.lower() == ".csv" and n > 1:
                    c["cabecera"] = lineas[0].strip()
                coincidencias.append(c)

    coincidencias.sort(key=lambda c: -c["palabras"])
    resultado = {"coincidencias": coincidencias[:MAX_RESULTADOS]}
    if len(coincidencias) > MAX_RESULTADOS:
        resultado["aviso"] = "Hay más resultados; afina la búsqueda"
    return resultado


# --- Descripción de las tools para el modelo ------------------------------------
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "listar_ficheros",
            "description": "Lista todos los ficheros de los documentos del usuario "
                           "(incluidas subcarpetas). Úsala primero para saber qué ficheros existen.",
            "parameters": {
                "type": "object",
                "properties": {
                    "subcarpeta": {
                        "type": "string",
                        "description": "Opcional. Normalmente déjala vacía para verlo todo.",
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "leer_fichero",
            "description": "Lee el contenido de un fichero de texto a partir de su ruta "
                           "(tal como la devuelve listar_ficheros).",
            "parameters": {
                "type": "object",
                "properties": {
                    "ruta": {"type": "string", "description": "Ruta del fichero, p. ej. 'apuntes/python.md'"},
                },
                "required": ["ruta"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "buscar_en_ficheros",
            "description": "Busca palabras clave en todos los ficheros y devuelve en "
                           "cuáles aparecen y en qué línea. Útil cuando no sabes qué fichero leer.",
            "parameters": {
                "type": "object",
                "properties": {
                    "texto": {"type": "string", "description": "Palabras clave, p. ej. 'examen python'"},
                },
                "required": ["texto"],
            },
        },
    },
]

FUNCIONES = {
    "listar_ficheros": listar_ficheros,
    "leer_fichero": leer_fichero,
    "buscar_en_ficheros": buscar_en_ficheros,
}


# --- Bucle de conversación (igual que en los otros ejemplos) --------------------
SISTEMA = (
    "Eres un asistente que responde preguntas sobre los documentos del usuario. "
    "Usa las herramientas para ver qué ficheros hay, buscarlos y leerlos: llámalas "
    "directamente, sin anunciar lo que vas a hacer ni pedir permiso. Si un fichero "
    "parece útil, léelo entero con leer_fichero antes de responder; si no está ahí, "
    "lee tú los demás ficheros en vez de preguntar al usuario. Basa tu "
    "respuesta SOLO en su contenido e indica de qué fichero sale la información. "
    "Si no lo encuentras, dilo. Responde en castellano."
)


def preguntar(pregunta: str, max_pasos: int = 8) -> str:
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


# --- Documentos de ejemplo --------------------------------------------------------
def crear_documentos_demo() -> None:
    """Crea la carpeta 'documentos' con unos ficheros de prueba (solo si no existe)."""
    if CARPETA_BASE.exists():
        return
    ficheros = {
        "calendario.md": (
            "# Calendario del curso\n\n"
            "- Examen de Python: 15 de diciembre\n"
            "- Entrega del proyecto de LLM: 20 de enero\n"
            "- Vacaciones de Navidad: del 23 de diciembre al 7 de enero\n"
        ),
        "apuntes/python.md": (
            "# Apuntes de Python\n\n"
            "Una lista se crea con corchetes: numeros = [1, 2, 3]\n"
            "Un diccionario se crea con llaves: edad = {'Ane': 17, 'Jon': 18}\n"
            "Para leer un fichero: open('datos.txt', encoding='utf-8').read()\n"
        ),
        "apuntes/llm.md": (
            "# Apuntes de LLM\n\n"
            "Un LLM predice la siguiente palabra (token) a partir del texto anterior.\n"
            "Las tools permiten al modelo pedir que ejecutemos funciones nuestras.\n"
            "El modelo NO ejecuta nada: solo dice qué función quiere y con qué argumentos.\n"
        ),
        "notas.csv": (
            "alumno,nota_python,nota_llm\n"
            "Ane,8.5,9\n"
            "Jon,6,7.5\n"
            "Miren,9.5,8\n"
        ),
    }
    for ruta, contenido in ficheros.items():
        destino = CARPETA_BASE / ruta
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(contenido, encoding="utf-8")


if __name__ == "__main__":
    crear_documentos_demo()

    # Probar las funciones directamente, sin LLM
    print(json.dumps(listar_ficheros(), indent=2, ensure_ascii=False))
    print(json.dumps(buscar_en_ficheros("diccionario"), indent=2, ensure_ascii=False))
    print(leer_fichero("../../../etc/passwd"))   # debe dar "Acceso denegado"

    # Probar con el LLM
    print(preguntar("¿Cuándo es el examen de Python?"))
    print(preguntar("¿Quién tiene la mejor nota de LLM?"))
    print(preguntar("¿Cómo se crea un diccionario en Python según mis apuntes?"))
