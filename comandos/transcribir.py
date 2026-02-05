from comandos.base import ComandoBase
from utilidades.imagenes import formatear_mensaje


class ComandoTranscribir(ComandoBase):
    def ejecutar(self, session_id, user_input, imagenes, system_prompt, emit, **kwargs):
        if imagenes and len(imagenes) > 1:
            all_responses = self._procesar_multiples_imagenes(
                session_id, user_input, imagenes, system_prompt, emit
            )
            combined_text = "\n\n---\n\n".join(all_responses)
            emit('renderizar_widget', {'type': 'transcripcion', 'texto': combined_text})

            resumen = f"[Procesadas {len(imagenes)} imágenes]"
            self.sesion.agregar_mensaje(session_id, 'user', user_input)
            self.sesion.agregar_mensaje(session_id, 'assistant', resumen)
            emit('respuesta_finalizada', {'status': 'ok'})
        else:
            nuevo_mensaje = formatear_mensaje('user', user_input, imagenes)
            self.sesion.agregar_mensaje_formateado(session_id, nuevo_mensaje)

            memoria_copia = self.sesion.obtener_historial(session_id, system_prompt)
            full_response = self.stream_y_guardar(session_id, memoria_copia, emit)

            emit('renderizar_widget', {'type': 'transcripcion', 'texto': full_response})

            self.sesion.agregar_mensaje(session_id, 'assistant', full_response)
            emit('respuesta_finalizada', {'status': 'ok'})
