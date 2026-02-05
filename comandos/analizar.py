from comandos.base import ComandoBase
from utilidades.imagenes import formatear_mensaje
from utilidades.datos import (
    parsear_archivo_datos, generar_resumen_compacto,
    generar_config_grafica_desde_df, generar_config_grafica_conteo,
    buscar_columnas_similares, obtener_columnas_numericas,
)
from utilidades.texto import parsear_instruccion_llm
from prompts import PROMPT_ANALISIS_DATOS


class ComandoAnalizar(ComandoBase):
    def ejecutar(self, session_id, user_input, imagenes, system_prompt, emit, **kwargs):
        archivo_base64 = kwargs.get('archivo_base64')
        archivo_nombre = kwargs.get('archivo_nombre', '')

        # Paso 1: Cargar archivo nuevo o usar datos en caché
        if archivo_base64 and archivo_nombre:
            info = parsear_archivo_datos(archivo_base64, archivo_nombre)
            if not info:
                emit('error', {'msg': 'No se pudo leer el archivo. Verifica que sea CSV o Excel válido.'})
                return
            self.sesion.guardar_datos(session_id, info)
        else:
            info = self.sesion.obtener_datos(session_id)
            if not info:
                emit('error', {'msg': 'El comando /analizar requiere un archivo CSV o Excel.'})
                return

        solicitud = user_input if user_input else "Analiza estos datos y sugiere una gráfica apropiada"

        # Paso 2: Resumen compacto para el LLM
        resumen = generar_resumen_compacto(info)

        # Paso 3: LLM decide qué columnas y gráfica usar (sin streaming)
        prompt_llm = PROMPT_ANALISIS_DATOS.format(resumen=resumen, solicitud=solicitud)
        msg_llm = formatear_mensaje('user', prompt_llm)
        respuesta_llm = self.llm.chat_once([
            {'role': 'system', 'content': system_prompt},
            msg_llm
        ])

        # Paso 4: Parsear instrucción del LLM
        instruccion = parsear_instruccion_llm(respuesta_llm)

        if instruccion and instruccion['accion'] == 'graficar':
            self._manejar_graficar(session_id, info, instruccion, solicitud, system_prompt, emit)
        elif instruccion and instruccion['accion'] == 'preguntar':
            self._manejar_preguntar(session_id, info, instruccion, solicitud, emit)
        else:
            self._manejar_fallback(session_id, info, respuesta_llm, solicitud, emit)

    def _manejar_graficar(self, session_id, info, instruccion, solicitud, system_prompt, emit):
        hoja_nombre = instruccion.get('hoja')
        if not hoja_nombre or hoja_nombre not in info['dataframes']:
            hoja_nombre = list(info['dataframes'].keys())[0]
        df = info['dataframes'][hoja_nombre]
        columnas_df = df.columns.tolist()
        eje_x = instruccion.get('eje_x')
        ejes_y = instruccion.get('ejes_y', [])
        tipo = instruccion.get('tipo', 'bar')
        titulo = instruccion.get('titulo', 'Análisis de datos')

        # Validar columnas con búsqueda difusa
        columnas_faltantes = []
        if eje_x and eje_x not in columnas_df:
            similares = buscar_columnas_similares(columnas_df, eje_x)
            if similares:
                eje_x = similares[0]
            else:
                columnas_faltantes.append(eje_x)

        ejes_y_validos = []
        for col in ejes_y:
            if col.upper() == 'CONTEO':
                ejes_y_validos.append('CONTEO')
            elif col in columnas_df:
                ejes_y_validos.append(col)
            else:
                similares = buscar_columnas_similares(columnas_df, col)
                if similares:
                    ejes_y_validos.append(similares[0])
                else:
                    columnas_faltantes.append(col)

        # Si hay columnas no encontradas, mostrar sugerencias
        if columnas_faltantes:
            emit('renderizar_widget', {
                'type': 'sugerencia_columnas',
                'columnas_disponibles': columnas_df,
                'no_encontradas': columnas_faltantes
            })
            texto = f"No se encontraron las columnas: **{', '.join(columnas_faltantes)}**.\n\n"
            texto += f"Columnas disponibles: `{'`, `'.join(columnas_df)}`\n\n"
            texto += "Indica las columnas correctas para generar la gráfica."
            emit('respuesta_chunk', {'chunk': texto})
            self.sesion.agregar_mensaje(session_id, 'user', solicitud)
            self.sesion.agregar_mensaje(session_id, 'assistant', texto)
            emit('respuesta_finalizada', {'status': 'ok'})
            return

        # Fallback: auto-seleccionar columnas si LLM no las determinó bien
        if not eje_x:
            eje_x = columnas_df[0]

        # Detectar caso de conteo/distribución de frecuencias
        es_conteo = (
            ejes_y_validos == ['CONTEO']
            or (not ejes_y_validos and not df[eje_x].dtype.kind in ('i', 'f'))
        )

        if es_conteo:
            chart_config = generar_config_grafica_conteo(df, eje_x, tipo, titulo)
            ejes_y_validos = ['CONTEO']
        else:
            if not ejes_y_validos:
                ejes_y_validos = obtener_columnas_numericas(df, excluir=[eje_x])
            if not ejes_y_validos:
                emit('respuesta_chunk', {'chunk': 'No se encontraron columnas numéricas para graficar.'})
                emit('respuesta_finalizada', {'status': 'ok'})
                return
            # Generar gráfica estándar
            chart_config = generar_config_grafica_desde_df(df, eje_x, ejes_y_validos, tipo, titulo)
        emit('renderizar_widget', chart_config)

        # Análisis textual con LLM (streaming)
        resumen_graf = f"Gráfica generada: tipo={tipo}, eje X='{eje_x}', ejes Y={ejes_y_validos}\n"
        resumen_graf += f"Hoja: '{hoja_nombre}' ({len(df)} filas)\n"
        if es_conteo:
            conteo = df[eje_x].value_counts().head(10)
            resumen_graf += f"Distribución de '{eje_x}':\n"
            for val, cnt in conteo.items():
                resumen_graf += f"  {val}: {cnt}\n"
        else:
            resumen_graf += "Muestra:\n"
            for _, row in df.head(5).iterrows():
                vals = [f"{eje_x}={row[eje_x]}"]
                for ey in ejes_y_validos:
                    vals.append(f"{ey}={row[ey]}")
                resumen_graf += f"  {', '.join(str(v) for v in vals)}\n"
        resumen_graf += "\nDescribe brevemente los hallazgos principales de estos datos en español."

        messages = [
            {'role': 'system', 'content': system_prompt},
            formatear_mensaje('user', resumen_graf)
        ]
        full_analysis = self.stream_y_guardar(session_id, messages, emit)

        self.sesion.agregar_mensaje(session_id, 'user', solicitud)
        self.sesion.agregar_mensaje(session_id, 'assistant', full_analysis)
        emit('respuesta_finalizada', {'status': 'ok'})

    def _manejar_preguntar(self, session_id, info, instruccion, solicitud, emit):
        emit('renderizar_widget', {
            'type': 'resumen_datos',
            'hojas': {
                k: {'columns': v['columns'], 'row_count': v['row_count'], 'dtypes': v['dtypes']}
                for k, v in info['hojas'].items()
            },
            'nombre_archivo': info['nombre_archivo']
        })
        emit('respuesta_chunk', {'chunk': instruccion['mensaje']})
        self.sesion.agregar_mensaje(session_id, 'user', solicitud)
        self.sesion.agregar_mensaje(session_id, 'assistant', instruccion['mensaje'])
        emit('respuesta_finalizada', {'status': 'ok'})

    def _manejar_fallback(self, session_id, info, respuesta_llm, solicitud, emit):
        hoja_nombre = list(info['dataframes'].keys())[0]
        df = info['dataframes'][hoja_nombre]
        eje_x_auto = df.columns[0]
        ejes_y_auto = obtener_columnas_numericas(df, excluir=[eje_x_auto])
        if ejes_y_auto:
            chart_config = generar_config_grafica_desde_df(df, eje_x_auto, ejes_y_auto, 'bar')
            emit('renderizar_widget', chart_config)
        emit('renderizar_widget', {
            'type': 'resumen_datos',
            'hojas': {
                k: {'columns': v['columns'], 'row_count': v['row_count'], 'dtypes': v['dtypes']}
                for k, v in info['hojas'].items()
            },
            'nombre_archivo': info['nombre_archivo']
        })
        emit('respuesta_chunk', {'chunk': respuesta_llm})
        self.sesion.agregar_mensaje(session_id, 'user', solicitud)
        self.sesion.agregar_mensaje(session_id, 'assistant', respuesta_llm)
        emit('respuesta_finalizada', {'status': 'ok'})
