import os
import time
from typing import Optional

from dotenv import load_dotenv
try:
    from ollama import Client
except ImportError:
    Client = None

load_dotenv()

MODEL_NAME = os.getenv("OLLAMA_MODEL", "gpt-oss:120b")
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "https://ollama.com")


class LLMClient:
    """Cliente do Ollama Cloud conforme instruções do checkpoint.

    Usa host=https://ollama.com e autenticação via OLLAMA_API_KEY.
    Caso a chave não exista, retorna uma exceção controlada para que o pipeline
    possa usar fallback determinístico nos testes locais.
    """

    def __init__(self, model: str = MODEL_NAME):
        self.model = model
        self.api_key = os.getenv("OLLAMA_API_KEY")
        self.client: Optional[Client] = None
        if Client and self.api_key and self.api_key != "sua_chave_aqui":
            self.client = Client(
                host=OLLAMA_HOST,
                headers={"Authorization": "Bearer " + self.api_key},
            )

    def chat(self, prompt: str, system: str = "", temp: float = 0.3, max_tokens: int = 300) -> dict:
        inicio = time.perf_counter()
        if not self.client:
            raise RuntimeError("OLLAMA_API_KEY não configurada. Copie .env.example para .env e preencha a chave.")
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        try:
            resposta = self.client.chat(
                model=self.model,
                messages=messages,
                options={"num_predict": max_tokens, "temperature": temp},
                stream=False,
            )["message"]["content"].strip()
            tempo_ms = round((time.perf_counter() - inicio) * 1000, 2)
            return {"resposta": resposta, "tempo_ms": tempo_ms, "erro": ""}
        except Exception as e:
            tempo_ms = round((time.perf_counter() - inicio) * 1000, 2)
            return {"resposta": "", "tempo_ms": tempo_ms, "erro": f"⚠️ {e}"}


def llm(prompt, max_tokens=100, options={"num_predict": 300}, temperature=0.3):
    """Função utilitária compatível com o script fornecido pelo professor."""
    try:
        if Client is None:
            raise RuntimeError("Biblioteca ollama não instalada. Execute: pip install -r requirements.txt")
        client = Client(
            host="https://ollama.com",
            headers={"Authorization": "Bearer " + os.getenv("OLLAMA_API_KEY")},
        )
        return client.chat(
            model=MODEL_NAME,
            messages=[{"role": "user", "content": prompt}],
            options={"num_predict": max_tokens, "temperature": temperature},
            stream=False,
        )["message"]["content"].strip()
    except Exception as e:
        return f"⚠️ {e}"
