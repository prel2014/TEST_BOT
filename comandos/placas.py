from comandos.base import ComandoBase
from utilidades.imagenes import formatear_mensaje
from utilidades.texto import extraer_placas


class ComandoPlacas(ComandoBase):
    def ejecutar(self, session_id, user_input, imagenes, system_prompt, emit, **kwargs):
        if imagenes and len(imagenes) > 1:
            all_responses = self._procesar_multiples_imagenes(
                session_id, user_input, imagenes, system_prompt, emit
            )
            all_placas = []
            for resp in all_responses:
                all_placas.extend(extraer_placas(resp))
            if all_placas:
                emit('renderizar_widget', {'type': 'placas', 'placas': list(set(all_placas))})

            resumen = f"[Procesadas {len(imagenes)} imágenes]"
            self.sesion.agregar_mensaje(session_id, 'user', user_input)
            self.sesion.agregar_mensaje(session_id, 'assistant', resumen)
            emit('respuesta_finalizada', {'status': 'ok'})
        else:
            nuevo_mensaje = formatear_mensaje('user', user_input, imagenes)
            self.sesion.agregar_mensaje_formateado(session_id, nuevo_mensaje)

            memoria_copia = self.sesion.obtener_historial(session_id, system_prompt)
            full_response = self.stream_y_guardar(session_id, memoria_copia, emit)

            placas = extraer_placas(full_response)
            if placas:
                emit('renderizar_widget', {'type': 'placas', 'placas': placas})

            self.sesion.agregar_mensaje(session_id, 'assistant', full_response)
            emit('respuesta_finalizada', {'status': 'ok'})
