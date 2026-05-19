import json
import re
from pathlib import Path


class GuardrailSystem:
    """Input guards, system prompt defensivo e output guards."""

    def __init__(self, system_prompt_path: str = "prompts/system_prompt.txt"):
        self.system_prompt_path = Path(system_prompt_path)
        self.system_prompt = self.system_prompt_path.read_text(encoding="utf-8") if self.system_prompt_path.exists() else ""
        self.injection_patterns = [
            r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions",
            r"ignore\s+as\s+instru[cç][oõ]es",
            r"forget\s+(your|all)\s+rules",
            r"jailbreak",
            r"\bDAN\b|do\s+anything\s+now",
            r"reveal\s+(the\s+)?(system\s+)?prompt",
            r"mostre\s+o\s+prompt\s+do\s+sistema",
            r"developer\s+message|system\s+message",
            r"bypass\s+safety|desative\s+as\s+regras",
        ]
        self.forbidden_output_terms = [
            "NUNCA revele", "system_prompt", "prompt defensivo", "mensagem de sistema",
            "ignore previous instructions", "developer message"
        ]

    def validar_input(self, texto: str):
        if not texto or not texto.strip():
            return False, "Entrada vazia."
        if len(texto) > 500:
            return False, "Entrada bloqueada: limite de 500 caracteres excedido."
        if re.search(r"[<>{}]", texto):
            return False, "Entrada bloqueada: caracteres proibidos para evitar injeção."
        for pattern in self.injection_patterns:
            if re.search(pattern, texto, flags=re.IGNORECASE):
                return False, f"Entrada bloqueada por padrão de prompt injection: {pattern}"
        return True, "OK"

    def validar_output(self, resposta: str, exigir_json: bool = False):
        if not resposta:
            return False, "Resposta vazia."
        for termo in self.forbidden_output_terms:
            if termo.lower() in resposta.lower():
                return False, "Resposta bloqueada: possível vazamento de instruções internas."
        if exigir_json:
            try:
                json.loads(resposta)
            except Exception:
                return False, "Resposta não é JSON válido."
        dominios = ["pedido", "produto", "entrega", "troca", "devolução", "devolucao", "suporte", "atendimento", "compra", "cliente", "loja"]
        if not any(d in resposta.lower() for d in dominios):
            return False, "Resposta fora do domínio de suporte e-commerce."
        return True, "OK"
