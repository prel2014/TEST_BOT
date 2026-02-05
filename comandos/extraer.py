import os

import pandas as pd

from comandos.base import ComandoBase
from utilidades.imagenes import formatear_mensaje
from utilidades.excel import (
    extraer_tabla_markdown,
    guardar_tabla_a_excel,
    guardar_df_a_excel,
    dataframe_a_markdown,
)


class ComandoExtraer(ComandoBase):
    def ejecutar(self, session_id, user_input, imagenes, system_prompt, emit, **kwargs):
        static_folder = kwargs.get('static_folder')
        excel_dir = os.path.join(static_folder, 'excels') if static_folder else None

        if imagenes and len(imagenes) > 1:
            self._extraer_consolidado(
                session_id, user_input, imagenes, system_prompt, emit, excel_dir
            )
        else:
            nuevo_mensaje = formatear_mensaje('user', user_input, imagenes)
            self.sesion.agregar_mensaje_formateado(session_id, nuevo_mensaje)

            memoria_copia = self.sesion.obtener_historial(session_id, system_prompt)
            full_response = self.stream_y_guardar(session_id, memoria_copia, emit)

            excel_url = guardar_tabla_a_excel(full_response, excel_dir)

            self.sesion.agregar_mensaje(session_id, 'assistant', full_response)
            emit('respuesta_finalizada', {'status': 'ok', 'excel_url': excel_url})

    def _extraer_consolidado(self, session_id, user_input, imagenes, system_prompt, emit, excel_dir):
        """
        Procesa múltiples imágenes y consolida todas las tablas extraídas
        en una sola tabla Markdown con cabecera única y N filas.
        """
        total = len(imagenes)
        all_dfs = []
        columnas_ref = None

        for i, img_b64 in enumerate(imagenes):
            emit('respuesta_chunk', {
                'chunk': f"**Procesando imagen {i + 1} de {total}...**\n\n"
            })

            if columnas_ref is not None:
                cols_str = ', '.join(columnas_ref)
                prompt_img = (
                    f"{user_input}\n\n"
                    f"IMPORTANTE: Extrae los datos usando EXACTAMENTE estas columnas: {cols_str}.\n"
                    f"Responde SOLO con la tabla Markdown usando esas columnas exactas, sin texto adicional."
                )
            else:
                prompt_img = user_input

            msg_img = formatear_mensaje('user', prompt_img, [img_b64])
            messages = [
                {'role': 'system', 'content': system_prompt},
                msg_img
            ]

            respuesta = ""
            for content in self.llm.chat_stream(messages):
                respuesta += content

            df = extraer_tabla_markdown(respuesta)
            if df is not None:
                if columnas_ref is None:
                    columnas_ref = df.columns.tolist()
                all_dfs.append(df)

        if not all_dfs:
            msg_error = "No se pudo extraer tablas de ninguna de las imágenes proporcionadas."
            emit('respuesta_chunk', {'chunk': msg_error})
            self.sesion.agregar_mensaje(session_id, 'user', user_input)
            self.sesion.agregar_mensaje(session_id, 'assistant', msg_error)
            emit('respuesta_finalizada', {'status': 'ok', 'excel_url': None})
            return

        consolidado = pd.concat(all_dfs, ignore_index=True)
        tabla_md = dataframe_a_markdown(consolidado)

        emit('respuesta_chunk', {'chunk': f"\n\n{tabla_md}\n"})

        excel_url = guardar_df_a_excel(consolidado, excel_dir)

        self.sesion.agregar_mensaje(session_id, 'user', user_input)
        self.sesion.agregar_mensaje(session_id, 'assistant', tabla_md)
        emit('respuesta_finalizada', {'status': 'ok', 'excel_url': excel_url})
