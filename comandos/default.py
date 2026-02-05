import os

from comandos.base import ComandoBase
from utilidades.imagenes import formatear_mensaje
from utilidades.excel import guardar_tabla_a_excel, merge_tablas_a_excel


class ComandoDefault(ComandoBase):
    def ejecutar(self, session_id, user_input, imagenes, system_prompt, emit, **kwargs):
        static_folder = kwargs.get('static_folder')
        excel_dir = os.path.join(static_folder, 'excels') if static_folder else None

        if imagenes and len(imagenes) > 1:
            all_responses = self._procesar_multiples_imagenes(
                session_id, user_input, imagenes, system_prompt, emit
            )
            excel_url = merge_tablas_a_excel(all_responses, excel_dir)

            resumen = f"[Procesadas {len(imagenes)} imágenes]"
            self.sesion.agregar_mensaje(session_id, 'user', user_input)
            self.sesion.agregar_mensaje(session_id, 'assistant', resumen)
            emit('respuesta_finalizada', {'status': 'ok', 'excel_url': excel_url})
        else:
            nuevo_mensaje = formatear_mensaje('user', user_input, imagenes)
            self.sesion.agregar_mensaje_formateado(session_id, nuevo_mensaje)

            memoria_copia = self.sesion.obtener_historial(session_id, system_prompt)
            full_response = self.stream_y_guardar(session_id, memoria_copia, emit)

            excel_url = guardar_tabla_a_excel(full_response, excel_dir)

            self.sesion.agregar_mensaje(session_id, 'assistant', full_response)
            emit('respuesta_finalizada', {'status': 'ok', 'excel_url': excel_url})
