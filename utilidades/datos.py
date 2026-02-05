import base64
import difflib
import io

import pandas as pd


def _extraer_info_hoja(df):
    """Extrae metadata compacta de un DataFrame."""
    cols_numericas = df.select_dtypes(include='number').columns.tolist()
    stats = {}
    for col in cols_numericas:
        try:
            stats[col] = {
                "min": round(float(df[col].min()), 2) if not pd.isna(df[col].min()) else 0,
                "max": round(float(df[col].max()), 2) if not pd.isna(df[col].max()) else 0,
                "mean": round(float(df[col].mean()), 2) if not pd.isna(df[col].mean()) else 0,
            }
        except Exception:
            pass
    sample = []
    for _, row in df.head(5).iterrows():
        safe_row = []
        for v in row:
            if pd.isna(v):
                safe_row.append(None)
            elif hasattr(v, 'item'):
                safe_row.append(v.item())
            else:
                safe_row.append(v)
        sample.append(safe_row)
    return {
        "columns": df.columns.tolist(),
        "dtypes": {col: str(df[col].dtype) for col in df.columns},
        "row_count": len(df),
        "sample": sample,
        "stats": stats
    }


def parsear_archivo_datos(file_base64, filename):
    """
    Parser multi-hoja. Lee CSV o Excel, detecta múltiples hojas.
    Retorna dict con metadata por hoja y DataFrames, o None si falla.
    """
    try:
        raw = base64.b64decode(file_base64)
        buffer = io.BytesIO(raw)
        ext = filename.lower().rsplit('.', 1)[-1] if '.' in filename else ''
        hojas = {}
        dataframes = {}
        if ext == 'csv':
            df = pd.read_csv(buffer)
            hojas["Datos"] = _extraer_info_hoja(df)
            dataframes["Datos"] = df
        elif ext in ('xlsx', 'xls'):
            xls = pd.ExcelFile(buffer)
            for sheet_name in xls.sheet_names:
                df = pd.read_excel(xls, sheet_name=sheet_name)
                if df.empty or len(df.columns) < 2:
                    continue
                hojas[sheet_name] = _extraer_info_hoja(df)
                dataframes[sheet_name] = df
            if not hojas:
                return None
        else:
            return None
        return {
            "hojas": hojas,
            "dataframes": dataframes,
            "nombre_archivo": filename,
            "total_hojas": len(hojas)
        }
    except Exception as e:
        print(f"Error parseando archivo: {e}")
        return None


def detectar_tipo_grafica(mensaje):
    """
    Keyword matching en español para tipo de gráfica.
    """
    if not mensaje:
        return "bar"
    msg = mensaje.lower()
    if any(w in msg for w in ('torta', 'pastel', 'pie', 'circular')):
        return "pie"
    if any(w in msg for w in ('linea', 'línea', 'line')):
        return "line"
    if any(w in msg for w in ('area', 'área')):
        return "line"
    return "bar"


def generar_config_grafica_desde_df(df, eje_x, ejes_y, tipo_grafica, titulo="Análisis de datos"):
    """
    Genera configuración Chart.js desde un DataFrame con columnas específicas.
    """
    labels = df[eje_x].astype(str).tolist()
    datasets = []
    for col in ejes_y:
        data = pd.to_numeric(df[col], errors='coerce').fillna(0).tolist()
        data = [round(float(v), 2) for v in data]
        datasets.append({
            "label": str(col),
            "data": data
        })
    return {
        "type": "chart",
        "chart_type": tipo_grafica,
        "title": titulo,
        "labels": labels,
        "datasets": datasets
    }


def generar_config_grafica_conteo(df, columna, tipo_grafica="bar", titulo="Distribución"):
    """
    Genera configuración Chart.js con conteo de frecuencias de una columna categórica.
    Usa value_counts() para obtener la frecuencia de cada valor único.
    """
    conteo = df[columna].value_counts()
    labels = conteo.index.astype(str).tolist()
    data = conteo.values.tolist()
    return {
        "type": "chart",
        "chart_type": tipo_grafica,
        "title": titulo,
        "labels": labels,
        "datasets": [{
            "label": f"Conteo de {columna}",
            "data": [int(v) for v in data]
        }]
    }


def buscar_columnas_similares(columnas_disponibles, nombre_buscado, n=5, cutoff=0.3):
    """
    Busca columnas similares al nombre buscado.
    Combina coincidencia exacta (case-insensitive), substring y difusa.
    """
    if not nombre_buscado or not columnas_disponibles:
        return []
    nombre_lower = nombre_buscado.lower().strip()
    for col in columnas_disponibles:
        if col.lower().strip() == nombre_lower:
            return [col]
    resultados = []
    for col in columnas_disponibles:
        col_lower = col.lower()
        if nombre_lower in col_lower or col_lower in nombre_lower:
            resultados.append(col)
    fuzzy = difflib.get_close_matches(nombre_buscado, columnas_disponibles, n=n, cutoff=cutoff)
    for col in fuzzy:
        if col not in resultados:
            resultados.append(col)
    return resultados[:n]


def obtener_columnas_numericas(df, excluir=None):
    """Retorna nombres de columnas numéricas del DataFrame, excluyendo las indicadas."""
    cols = df.select_dtypes(include='number').columns.tolist()
    if excluir:
        cols = [c for c in cols if c not in excluir]
    return cols


def generar_resumen_compacto(info_archivo, max_filas=3):
    """
    Genera resumen compacto de los datos para el LLM.
    Solo incluye metadata, tipos y pocas filas de muestra.
    """
    resumen = f"Archivo: {info_archivo['nombre_archivo']}\n"
    resumen += f"Total hojas: {info_archivo['total_hojas']}\n\n"
    for hoja_nombre, hoja_info in info_archivo['hojas'].items():
        resumen += f"=== Hoja: '{hoja_nombre}' ({hoja_info['row_count']} filas) ===\n"
        resumen += f"Columnas: {', '.join(hoja_info['columns'])}\n"
        resumen += f"Tipos: {', '.join(f'{c}({t})' for c, t in hoja_info['dtypes'].items())}\n"
        resumen += "Primeras filas:\n"
        header = " | ".join(str(c) for c in hoja_info['columns'])
        resumen += f"  {header}\n"
        for row in hoja_info['sample'][:max_filas]:
            row_str = " | ".join(str(v) if v is not None else "" for v in row)
            resumen += f"  {row_str}\n"
        if hoja_info.get('stats'):
            resumen += "Estadísticas numéricas:\n"
            for col, st in hoja_info['stats'].items():
                resumen += f"  {col}: min={st['min']}, max={st['max']}, promedio={st['mean']}\n"
        resumen += "\n"
    return resumen
