import uuid

from flask import Flask, render_template
from flask_socketio import SocketIO, emit

from config import SECRET_KEY, CORS_ORIGINS, MAX_HTTP_BUFFER, PORT, TEMPLATE_DIR
from prompts import SYSTEM_PROMPTS
from servicios import LLMService, SesionService
from comandos import ComandoDefault, ComandoExtraer, ComandoTranscribir, ComandoPlacas, ComandoAnalizar
from utilidades.texto import detectar_comando

app = Flask(__name__, template_folder=TEMPLATE_DIR)
app.config['SECRET_KEY'] = SECRET_KEY
socketio = SocketIO(app, cors_allowed_origins=CORS_ORIGINS, max_http_buffer_size=MAX_HTTP_BUFFER)

llm = LLMService()
sesion = SesionService()

COMANDOS = {
    'analizar':    ComandoAnalizar(llm, sesion),
    'extraer':     ComandoExtraer(llm, sesion),
    'transcribir': ComandoTranscribir(llm, sesion),
    'placas':      ComandoPlacas(llm, sesion),
    None:          ComandoDefault(llm, sesion),
}


@app.route('/')
def index():
    try:
        return render_template('index.html')
    except Exception as e:
        return f"Error: No se encontró index.html en {TEMPLATE_DIR}. Asegúrate de que la carpeta y el archivo existan.", 404


@socketio.on('connect')
def handle_connect():
    session_id = str(uuid.uuid4())
    sesion.crear(session_id)
    emit('session_assigned', {'session_id': session_id})


@socketio.on('enviar_mensaje')
def handle_message(data):
    session_id = data.get('session_id')
    user_input = data.get('mensaje', '')
    imagenes = data.get('imagenes', [])

    if not sesion.es_valida(session_id):
        emit('error', {'msg': 'Sesión no válida'})
        return

    comando = data.get('comando')
    if not comando:
        comando, user_input = detectar_comando(user_input)

    prompt_key = comando if comando in SYSTEM_PROMPTS else 'default'
    system_prompt = SYSTEM_PROMPTS[prompt_key]

    handler = COMANDOS.get(comando, COMANDOS[None])

    with llm.semaforo:
        try:
            handler.ejecutar(
                session_id, user_input, imagenes, system_prompt, emit,
                archivo_base64=data.get('archivo_base64'),
                archivo_nombre=data.get('archivo_nombre', ''),
                static_folder=app.static_folder,
            )
        except Exception as e:
            emit('error', {'msg': str(e)})


if __name__ == '__main__':
    socketio.run(app, debug=True, port=PORT)
