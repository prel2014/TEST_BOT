import base64
import io
from PIL import Image

from config import JPEG_QUALITY


def preparar_imagen_ollama(base64_string):
    """
    Decodifica base64, convierte formatos (PNG, WebP, AVIF, etc.) a JPEG.
    """
    try:
        if "," in base64_string:
            base64_string = base64_string.split(",")[1]

        img_data = base64.b64decode(base64_string)
        img_io = io.BytesIO(img_data)

        with Image.open(img_io) as img:
            img = img.convert('RGB')
            buffer = io.BytesIO()
            img.save(buffer, format="JPEG", quality=JPEG_QUALITY)
            return base64.b64encode(buffer.getvalue()).decode('utf-8')

    except Exception as e:
        print(f"Error procesando imagen: {e}")
        return None


def formatear_mensaje(rol, contenido, lista_imagenes_base64=None):
    """
    Construye un mensaje para Ollama, opcionalmente con imágenes procesadas.
    """
    mensaje = {'role': rol, 'content': contenido}

    if lista_imagenes_base64:
        imagenes_procesadas = []
        for img_b64 in lista_imagenes_base64:
            procesada = preparar_imagen_ollama(img_b64)
            if procesada:
                imagenes_procesadas.append(procesada)

        if imagenes_procesadas:
            mensaje['images'] = imagenes_procesadas

    return mensaje
