import re


def detectar_comando(mensaje):
    """
    Detecta /comando al inicio del mensaje.
    Retorna (nombre_comando, mensaje_limpio) o (None, mensaje).
    """
    if not mensaje:
        return None, mensaje
    mensaje = mensaje.strip()
    comandos_validos = ('extraer', 'transcribir', 'placas', 'analizar')
    for cmd in comandos_validos:
        prefijo = f'/{cmd}'
        if mensaje.lower().startswith(prefijo):
            resto = mensaje[len(prefijo):].strip()
            return cmd, resto if resto else mensaje
    return None, mensaje


def extraer_placas(texto_respuesta):
    """
    Regex para extraer patrones de placas vehiculares latinoamericanas.
    """
    patrones = [
        r'PLACA:\s*([A-Z0-9]{2,4}[-\s]?[A-Z0-9]{2,4})',
        r'\b([A-Z]{3}[-\s]?\d{3,4})\b',
        r'\b([A-Z]{2}\d[-\s]?\d[A-Z]\d{2})\b',
        r'\b(\d{3}[-\s]?[A-Z]{3})\b',
        r'\b([A-Z]{1,3}[-\s]?\d{1,4}[-\s]?[A-Z]{0,3})\b',
    ]
    placas = set()
    for patron in patrones:
        for match in re.finditer(patron, texto_respuesta.upper()):
            placa = match.group(1).strip()
            if len(placa) >= 5:
                placas.add(placa)
    return list(placas)


def parsear_instruccion_llm(texto):
    """
    Parsea la respuesta estructurada del LLM para selección de columnas/gráfica.
    Retorna dict con campos parseados o None si no es parseable.
    """
    if not texto:
        return None
    resultado = {}
    match = re.search(r'FUNCION:\s*(\w+)', texto, re.IGNORECASE)
    if not match:
        return None
    resultado['accion'] = match.group(1).lower().strip()

    if resultado['accion'] == 'graficar':
        m = re.search(r'HOJA:\s*(.+)', texto, re.IGNORECASE)
        resultado['hoja'] = m.group(1).strip().strip("'\"") if m else None
        m = re.search(r'TIPO:\s*(\w+)', texto, re.IGNORECASE)
        resultado['tipo'] = m.group(1).lower().strip() if m else 'bar'
        if resultado['tipo'] not in ('bar', 'pie', 'line'):
            resultado['tipo'] = 'bar'
        m = re.search(r'EJE_X:\s*(.+)', texto, re.IGNORECASE)
        resultado['eje_x'] = m.group(1).strip().strip("'\"") if m else None
        m = re.search(r'EJE_Y:\s*(.+)', texto, re.IGNORECASE)
        if m:
            raw = m.group(1).strip()
            raw = raw.split('\n')[0]
            resultado['ejes_y'] = [c.strip().strip("'\"") for c in raw.split(',') if c.strip()]
        else:
            resultado['ejes_y'] = []
        m = re.search(r'TITULO:\s*(.+)', texto, re.IGNORECASE)
        resultado['titulo'] = m.group(1).strip() if m else 'Análisis de datos'

    elif resultado['accion'] == 'preguntar':
        m = re.search(r'MENSAJE:\s*(.+)', texto, re.IGNORECASE | re.DOTALL)
        resultado['mensaje'] = m.group(1).strip() if m else 'Por favor, especifica qué deseas analizar.'
    else:
        return None
    return resultado
