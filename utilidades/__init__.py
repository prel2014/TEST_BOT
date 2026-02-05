from .imagenes import preparar_imagen_ollama, formatear_mensaje
from .excel import extraer_tabla_markdown, guardar_tabla_a_excel, merge_tablas_a_excel, dataframe_a_markdown, guardar_df_a_excel
from .datos import (
    parsear_archivo_datos, generar_resumen_compacto,
    generar_config_grafica_desde_df, detectar_tipo_grafica,
    buscar_columnas_similares, obtener_columnas_numericas,
)
from .texto import detectar_comando, extraer_placas, parsear_instruccion_llm
