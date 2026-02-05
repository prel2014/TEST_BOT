from abc import ABC, abstractmethod

from utilidades.imagenes import formatear_mensaje


class ComandoBase(ABC):
    def __init__(self, llm_service, sesion_service):
        self.llm = llm_service
        self.sesion = sesion_service

    @abstractmethod
    def ejecutar(self, session_id, user_input, imagenes, system_prompt, emit, **kwargs):
        """Ejecuta el comando. emit es el callable de SocketIO."""

    def stream_y_guardar(self, session_id, messages, emit):
        """
        Patrón común: streaming de respuesta LLM + guardar en historial.
        Retorna la respuesta completa.
        """
        full_response = ""
        for content in self.llm.chat_stream(messages):
            full_response += content
            emit('respuesta_chunk', {'chunk': content})
        return full_response

    def _procesar_multiples_imagenes(self, session_id, user_input, imagenes, system_prompt, emit):
        """
        Procesa múltiples imágenes una por una con streaming.
        Retorna la lista de respuestas completas.
        """
        all_responses = []
        total = len(imagenes)

        for i, img_b64 in enumerate(imagenes):
            emit('imagen_progreso', {'actual': i + 1, 'total': total})

            header = f"**Imagen {i + 1} de {total}:**\n\n"
            emit('respuesta_chunk', {'chunk': header})

            msg_img = formatear_mensaje('user', user_input, [img_b64])
            messages = [
                {'role': 'system', 'content': system_prompt},
                msg_img
            ]

            full_response = self.stream_y_guardar(session_id, messages, emit)
            all_responses.append(full_response)

            if i < total - 1:
                emit('respuesta_chunk', {'chunk': '\n\n---\n\n'})

        return all_responses
