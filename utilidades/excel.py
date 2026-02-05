import os
import re
import uuid

import pandas as pd

from config import EXCEL_OUTPUT_DIR


def extraer_tabla_markdown(contenido_markdown):
    """
    Extrae una tabla Markdown del texto y la devuelve como DataFrame.
    Retorna None si no hay tabla.
    """
    try:
        if '|' not in contenido_markdown or '-|-' not in contenido_markdown:
            return None

        lineas = [l.strip() for l in contenido_markdown.split('\n') if '|' in l]

        tabla_limpia = []
        for l in lineas:
            fila = re.sub(r'^\||\|$', '', l).split('|')
            tabla_limpia.append([c.strip() for c in fila])

        tabla_datos = [f for f in tabla_limpia if not all(re.match(r'^[ \-:]+$', c) for c in f)]

        if len(tabla_datos) < 2:
            return None

        return pd.DataFrame(tabla_datos[1:], columns=tabla_datos[0])
    except Exception as e:
        print(f"Error al extraer tabla: {e}")
        return None


def guardar_tabla_a_excel(contenido_markdown, static_folder=None):
    """
    Busca una tabla Markdown en el texto, la convierte a DataFrame y la guarda como Excel.
    Retorna la ruta relativa del archivo generado o None si no hay tabla.
    """
    if static_folder is None:
        static_folder = EXCEL_OUTPUT_DIR
    df = extraer_tabla_markdown(contenido_markdown)
    if df is None:
        return None
    try:
        if not os.path.exists(static_folder):
            os.makedirs(static_folder)
        filename = f"extraido_{uuid.uuid4().hex[:8]}.xlsx"
        filepath = os.path.join(static_folder, filename)
        df.to_excel(filepath, index=False)
        return f"/static/excels/{filename}"
    except Exception as e:
        print(f"Error al exportar Excel: {e}")
        return None


def dataframe_a_markdown(df):
    """
    Convierte un DataFrame de pandas a string de tabla Markdown.
    """
    columnas = df.columns.tolist()
    header = '| ' + ' | '.join(str(c) for c in columnas) + ' |'
    separator = '| ' + ' | '.join('---' for _ in columnas) + ' |'
    filas = []
    for _, row in df.iterrows():
        fila = '| ' + ' | '.join(str(v) for v in row.values) + ' |'
        filas.append(fila)
    return '\n'.join([header, separator] + filas)


def merge_tablas_a_excel(respuestas_markdown, static_folder=None):
    """
    Recibe una lista de respuestas Markdown (una por imagen), extrae la tabla de cada una
    y las consolida en un solo Excel donde cada fila es la extracción de una imagen.
    """
    if static_folder is None:
        static_folder = EXCEL_OUTPUT_DIR
    try:
        all_dfs = []
        for resp in respuestas_markdown:
            df = extraer_tabla_markdown(resp)
            if df is not None:
                all_dfs.append(df)

        if not all_dfs:
            return None

        merged = pd.concat(all_dfs, ignore_index=True)

        if not os.path.exists(static_folder):
            os.makedirs(static_folder)

        filename = f"consolidado_{uuid.uuid4().hex[:8]}.xlsx"
        filepath = os.path.join(static_folder, filename)
        merged.to_excel(filepath, index=False)
        return f"/static/excels/{filename}"
    except Exception as e:
        print(f"Error al exportar Excel consolidado: {e}")
        return None


def guardar_df_a_excel(df, static_folder=None):
    """
    Guarda un DataFrame directamente a Excel.
    Retorna la ruta relativa del archivo generado o None si falla.
    """
    if static_folder is None:
        static_folder = EXCEL_OUTPUT_DIR
    try:
        if not os.path.exists(static_folder):
            os.makedirs(static_folder)
        filename = f"consolidado_{uuid.uuid4().hex[:8]}.xlsx"
        filepath = os.path.join(static_folder, filename)
        df.to_excel(filepath, index=False)
        return f"/static/excels/{filename}"
    except Exception as e:
        print(f"Error al exportar Excel: {e}")
        return None
