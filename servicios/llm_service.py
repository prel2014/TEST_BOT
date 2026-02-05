import threading

from ollama import chat

from config import MODEL_NAME, MAX_CONCURRENT_LLM


class LLMService:
    def __init__(self):
        self.model = MODEL_NAME
        self.semaforo = threading.Semaphore(MAX_CONCURRENT_LLM)

    def chat_stream(self, messages):
        """Generador que yield chunks de texto del LLM."""
        stream = chat(model=self.model, messages=messages, stream=True)
        for chunk in stream:
            yield chunk['message']['content']

    def chat_once(self, messages):
        """Llamada única sin streaming. Retorna la respuesta completa como string."""
        response = chat(model=self.model, messages=messages)
        return response['message']['content']
