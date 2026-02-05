from config import MAX_HISTORY
from prompts import SYSTEM_PROMPTS


class SesionService:
    def __init__(self):
        self._memoria = {}       # {session_id: [mensajes]}
        self._datos = {}         # {session_id: info_archivo}
        self._system_prompt_default = SYSTEM_PROMPTS['default']

    def crear(self, session_id):
        """Inicializa una sesión nueva con el system prompt por defecto."""
        self._memoria[session_id] = [
            {'role': 'system', 'content': self._system_prompt_default}
        ]

    def es_valida(self, session_id):
        return session_id and session_id in self._memoria

    def agregar_mensaje(self, session_id, rol, contenido):
        """Agrega un mensaje y recorta el historial al máximo permitido."""
        self._memoria[session_id].append({'role': rol, 'content': contenido})
        self._recortar(session_id)

    def agregar_mensaje_formateado(self, session_id, mensaje):
        """Agrega un mensaje ya formateado (dict con role/content/images)."""
        self._memoria[session_id].append(mensaje)
        self._recortar(session_id)

    def obtener_historial(self, session_id, system_prompt_override=None):
        """
        Retorna copia del historial. Si se provee system_prompt_override,
        reemplaza el system prompt en la copia.
        """
        historial = list(self._memoria[session_id])
        if system_prompt_override and historial and historial[0]['role'] == 'system':
            historial[0] = {'role': 'system', 'content': system_prompt_override}
        return historial

    def guardar_datos(self, session_id, info):
        """Guarda datos de archivo parseado en caché de sesión."""
        self._datos[session_id] = info

    def obtener_datos(self, session_id):
        """Retorna datos cacheados de la sesión o None."""
        return self._datos.get(session_id)

    def _recortar(self, session_id):
        historial = self._memoria[session_id]
        if len(historial) > MAX_HISTORY:
            self._memoria[session_id] = historial[-MAX_HISTORY:]
