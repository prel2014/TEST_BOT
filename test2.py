from mcp import ClientSession
from mcp.client.sse import sse_client
import ollama
import asyncio
import json
import re

MODEL = "qwen2.5:7b"

# Palabras clave que indican que el usuario quiere escribir/crear un archivo
WRITE_KEYWORDS = re.compile(
    r"(escrib|crea|guard|gener|haz|hac|pon|grab|salv|sav|write|create|make)",
    re.IGNORECASE,
)
FILE_KEYWORDS = re.compile(
    r"(archivo|fichero|file|script|programa|código)\s.*?\b(\S+\.\w{1,5})\b",
    re.IGNORECASE,
)
# Captura nombre de archivo mencionado explícitamente: "llamado calc.py", "como calc.py", "en calc.py"
FILENAME_PATTERN = re.compile(
    r"(?:llamad[oa]|como|nombre|en|named|called)\s+(\S+\.\w{1,5})",
    re.IGNORECASE,
)


def build_system_prompt(tools):
    """Construye un system prompt que describe las herramientas disponibles."""
    tool_descriptions = []
    for tool in tools:
        func = tool["function"]
        props = func["parameters"].get("properties", {})
        params_brief = ", ".join(
            f'{k} ({v.get("type", "?")})' for k, v in props.items()
        )
        tool_descriptions.append(f'- {func["name"]}({params_brief}): {func["description"]}')

    tools_text = "\n".join(tool_descriptions)

    return f"""Eres un asistente que ejecuta acciones usando herramientas. Responde en español.

HERRAMIENTAS:
{tools_text}

REGLAS:
1. Si el usuario pide algo que una herramienta puede hacer, DEBES usarla.
2. Para usar una herramienta responde SOLO con este JSON (sin texto adicional):
```json
{{"tool": "nombre", "arguments": {{"param": "valor"}}}}
```
3. NUNCA respondas con código fuente si puedes usar write_file para guardarlo directamente.
4. Si te piden crear/escribir un archivo, usa write_file.
5. Si te piden listar, leer, mover, copiar o borrar archivos, usa la herramienta correspondiente.
6. Solo responde con texto libre cuando NINGUNA herramienta aplique.

EJEMPLOS:
- "crea un archivo hola.py" → {{"tool": "write_file", "arguments": {{"path": "hola.py", "content": "print('hola')"}}}}
- "lista la carpeta C:/Users" → {{"tool": "list_files", "arguments": {{"uri": "C:/Users"}}}}
- "qué hora es" → {{"tool": "get_datetime", "arguments": {{}}}}
- "cuánto es 5+3" → {{"tool": "calculate", "arguments": {{"expression": "5+3"}}}}"""


def extract_tool_call(text):
    """Intenta extraer una llamada a tool del texto generado por el modelo."""
    # Buscar JSON en bloques de código
    match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', text, re.DOTALL)
    if match:
        try:
            parsed = json.loads(match.group(1))
            if "tool" in parsed and "arguments" in parsed:
                return parsed
        except json.JSONDecodeError:
            pass

    # Buscar JSON suelto con estructura {"tool": ..., "arguments": ...}
    for match in re.finditer(r'\{[^{}]*"tool"\s*:', text):
        start = match.start()
        depth = 0
        for i in range(start, len(text)):
            if text[i] == '{':
                depth += 1
            elif text[i] == '}':
                depth -= 1
                if depth == 0:
                    try:
                        parsed = json.loads(text[start:i + 1])
                        if "tool" in parsed and "arguments" in parsed:
                            return parsed
                    except json.JSONDecodeError:
                        break
    return None


def extract_code_block(text):
    """Extrae el primer bloque de código (```...```) del texto."""
    match = re.search(r'```\w*\n(.*?)```', text, re.DOTALL)
    if match:
        return match.group(1).strip()
    return None


def detect_filename(user_msg):
    """Intenta extraer el nombre de archivo que el usuario quiere crear."""
    m = FILENAME_PATTERN.search(user_msg)
    if m:
        return m.group(1)
    m = FILE_KEYWORDS.search(user_msg)
    if m:
        return m.group(2)
    return None


def should_auto_write(user_msg, reply, tool_call):
    """Detecta si el modelo debió usar write_file pero no lo hizo."""
    if tool_call:
        return False  # ya detectó un tool call
    if not WRITE_KEYWORDS.search(user_msg):
        return False  # el usuario no pidió crear/escribir
    code = extract_code_block(reply)
    if not code:
        return False  # no hay bloque de código en la respuesta
    filename = detect_filename(user_msg)
    if not filename:
        return False  # no se pudo determinar nombre de archivo
    return True


async def run():
    async with sse_client(url="http://localhost:8000/sse") as stream:
        async with ClientSession(*stream) as session:
            await session.initialize()

            # 1. Descubrir tools MCP y convertir a formato Ollama
            mcp_tools = await session.list_tools()
            ollama_tools = []
            for tool in mcp_tools.tools:
                ollama_tools.append({
                    "type": "function",
                    "function": {
                        "name": tool.name,
                        "description": tool.description or "",
                        "parameters": tool.inputSchema
                    }
                })

            print("Tools disponibles:", [t["function"]["name"] for t in ollama_tools])

            system_prompt = build_system_prompt(ollama_tools)
            messages = [{"role": "system", "content": system_prompt}]

            # 2. Loop de chat con el usuario
            while True:
                user_input = input("\nTú: ")
                if user_input.lower() in ("salir", "exit"):
                    break

                messages.append({"role": "user", "content": user_input})

                # 3. Enviar a Ollama (sin tools= nativo, lo manejamos via prompt)
                response = ollama.chat(
                    model=MODEL,
                    messages=messages
                )

                reply = response.message.content
                tool_call = extract_tool_call(reply)

                # 4a. Fallback: si el modelo generó código pero no llamó a write_file
                if should_auto_write(user_input, reply, tool_call):
                    code = extract_code_block(reply)
                    filename = detect_filename(user_input)
                    tool_call = {
                        "tool": "write_file",
                        "arguments": {"path": filename, "content": code}
                    }
                    print(f"[Auto-detectado: el modelo generó código sin usar write_file]")

                # 4b. Si hay tool call (detectado o auto-generado)
                if tool_call:
                    name = tool_call["tool"]
                    args = tool_call["arguments"]

                    print(f"[Llamando tool: {name}({json.dumps(args, ensure_ascii=False)[:200]}...)]")

                    try:
                        result = await session.call_tool(name, arguments=args)
                        tool_output = "\n".join(c.text for c in result.content)
                    except Exception as e:
                        tool_output = f"Error al ejecutar {name}: {e}"

                    # Agregar al historial y pedir respuesta final
                    messages.append({"role": "assistant", "content": reply})
                    messages.append({
                        "role": "user",
                        "content": f"Resultado de la herramienta {name}:\n{tool_output}\n\nPresenta estos resultados al usuario de forma clara y legible."
                    })

                    # 5. Respuesta final con el resultado del tool
                    final = ollama.chat(
                        model=MODEL,
                        messages=messages
                    )
                    print(f"\nBot: {final.message.content}")
                    messages.append({"role": "assistant", "content": final.message.content})
                else:
                    # Respuesta directa sin tool
                    print(f"\nBot: {reply}")
                    messages.append({"role": "assistant", "content": reply})


if __name__ == "__main__":
    asyncio.run(run())
