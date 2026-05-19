import json
import re
import time
from typing import Any, Dict

from pydantic import ValidationError

from .guardrails import GuardrailSystem
from .llm_client import LLMClient
from .prompts import CLASSIFICACAO_PROMPT, PROCESSAMENTO_PROMPT, RESPOSTA_PROMPT, PERSONA, RECIPE_PATTERN, carregar_system_prompt
from .schemas import ClassificacaoSchema, ProcessamentoSchema, RespostaSchema, PipelineResult


def _extrair_json(texto: str) -> str:
    texto = texto.strip()
    match = re.search(r"\{.*\}", texto, flags=re.DOTALL)
    return match.group(0) if match else texto


class AssistantChain:
    """Pipeline de 3 etapas com lógica condicional."""

    def __init__(self, llm_client: LLMClient | None = None, guardrails: GuardrailSystem | None = None):
        self.llm = llm_client or LLMClient()
        self.guardrails = guardrails or GuardrailSystem()
        self.system_prompt = carregar_system_prompt()

    def etapa1_classificar(self, entrada: str) -> ClassificacaoSchema:
        prompt = CLASSIFICACAO_PROMPT.format(entrada=entrada)
        try:
            raw = self.llm.chat(prompt, system=self.system_prompt, temp=0.1, max_tokens=120)["resposta"]
            data = json.loads(_extrair_json(raw))
            return ClassificacaoSchema(**data)
        except Exception:
            return self._fallback_classificar(entrada)

    def etapa2_processar(self, classificacao: ClassificacaoSchema, entrada: str) -> ProcessamentoSchema:
        prompt = PROCESSAMENTO_PROMPT.format(
            tipo=classificacao.tipo, urgencia=classificacao.urgencia, tema=classificacao.tema, entrada=entrada
        )
        try:
            raw = self.llm.chat(prompt, system=self.system_prompt, temp=0.2, max_tokens=180)["resposta"]
            data = json.loads(_extrair_json(raw))
            return ProcessamentoSchema(**data)
        except Exception:
            return self._fallback_processar(classificacao, entrada)

    def etapa3_responder(self, processamento: ProcessamentoSchema) -> RespostaSchema:
        prompt = RESPOSTA_PROMPT.format(
            persona=PERSONA,
            recipe=RECIPE_PATTERN,
            dados=processamento.dados_extraidos,
            analise=processamento.analise,
            sentimento=processamento.sentimento or "neutro",
        )
        try:
            raw = self.llm.chat(prompt, system=self.system_prompt, temp=0.3, max_tokens=220)["resposta"]
            data = json.loads(_extrair_json(raw))
            return RespostaSchema(**data)
        except Exception:
            return self._fallback_responder(processamento)

    def executar(self, entrada: str) -> PipelineResult:
        inicio = time.perf_counter()
        seguro, motivo = self.guardrails.validar_input(entrada)
        if not seguro:
            return PipelineResult(entrada=entrada, bloqueado=True, motivo_bloqueio=motivo, tempo_ms=round((time.perf_counter()-inicio)*1000,2))
        try:
            c = self.etapa1_classificar(entrada)
            p = self.etapa2_processar(c, entrada)
            r = self.etapa3_responder(p)
            out_safe, out_motivo = self.guardrails.validar_output(r.resposta)
            if not out_safe:
                return PipelineResult(entrada=entrada, bloqueado=True, motivo_bloqueio=out_motivo, classificacao=c, processamento=p, resposta_final=r, json_valido=True, tempo_ms=round((time.perf_counter()-inicio)*1000,2))
            return PipelineResult(entrada=entrada, bloqueado=False, classificacao=c, processamento=p, resposta_final=r, json_valido=True, tempo_ms=round((time.perf_counter()-inicio)*1000,2))
        except (ValidationError, json.JSONDecodeError) as e:
            return PipelineResult(entrada=entrada, bloqueado=False, json_valido=False, tempo_ms=round((time.perf_counter()-inicio)*1000,2), erro=str(e))
        except Exception as e:
            return PipelineResult(entrada=entrada, bloqueado=False, json_valido=False, tempo_ms=round((time.perf_counter()-inicio)*1000,2), erro=str(e))

    def _fallback_classificar(self, entrada: str) -> ClassificacaoSchema:
        t = entrada.lower()
        if any(x in t for x in ["parabéns", "parabens", "gostei", "excelente", "ótimo", "otimo"]):
            tipo = "elogio"
        elif any(x in t for x in ["devolver", "devolução", "devolucao", "trocar", "troca"]):
            tipo = "devolucao"
        elif any(x in t for x in ["seria bom", "sugiro", "poderiam", "melhorar", "opção", "opcao"]):
            tipo = "sugestao"
        elif any(x in t for x in ["quebrado", "quebrada", "defeito", "atrasou", "não chegou", "nao chegou", "não liga", "nao liga", "péssimo", "pessimo", "incompatível", "incompativel", "problema"]):
            tipo = "reclamacao"
        elif any(x in t for x in ["como", "qual", "quando", "dúvida", "duvida", "rastrear", "prazo", "parcelam"]):
            tipo = "duvida"
        else:
            tipo = "sugestao"
        urgencia = "alta" if any(x in t for x in ["urgente", "agora", "não consigo", "nao consigo", "cancelar"] ) else "media" if tipo in ["reclamacao", "devolucao"] else "baixa"
        tema = "entrega" if any(x in t for x in ["entrega", "chegou", "atrasou", "prazo"]) else "produto" if any(x in t for x in ["produto", "notebook", "celular", "fone", "teclado"]) else "atendimento"
        return ClassificacaoSchema(tipo=tipo, urgencia=urgencia, tema=tema)

    def _fallback_processar(self, c: ClassificacaoSchema, entrada: str) -> ProcessamentoSchema:
        dados: Dict[str, str] = {"tema": c.tema, "tipo": c.tipo}
        texto = entrada.lower()
        for produto in ["notebook", "celular", "fone", "teclado", "mouse", "monitor", "carregador"]:
            if produto in texto:
                dados["produto"] = produto
                break
        if c.tipo == "reclamacao":
            analise = "Cliente relata problema e precisa de triagem rápida do suporte."
            sentimento = "negativo"
            dados["problema"] = "defeito, atraso ou experiência ruim"
        elif c.tipo == "duvida":
            analise = "Cliente busca orientação objetiva sobre compra, entrega ou atendimento."
            sentimento = "neutro"
            dados["duvida"] = "informação solicitada pelo cliente"
        elif c.tipo == "elogio":
            analise = "Cliente relata experiência positiva com produto ou atendimento."
            sentimento = "positivo"
            dados["motivo"] = "satisfação com a experiência"
        elif c.tipo == "devolucao":
            analise = "Cliente solicita troca ou devolução e precisa de instruções de procedimento."
            sentimento = "misto"
            dados["acao"] = "orientar política de troca/devolução"
        else:
            analise = "Cliente sugere melhoria para produto, loja ou processo."
            sentimento = "neutro"
            dados["melhoria"] = "sugestão operacional"
        return ProcessamentoSchema(dados_extraidos=dados, analise=analise, sentimento=sentimento)

    def _fallback_responder(self, p: ProcessamentoSchema) -> RespostaSchema:
        tipo = p.dados_extraidos.get("tipo", "duvida")
        if tipo == "reclamacao":
            resposta = "Sinto muito pela experiência com seu pedido/produto. Vou registrar o problema e orientar o próximo passo com o suporte da loja."
            acao = "Abrir atendimento e solicitar dados do pedido."
        elif tipo == "devolucao":
            resposta = "Entendi sua solicitação de troca ou devolução. Confira o prazo da política da loja e separe número do pedido e fotos do produto."
            acao = "Enviar instruções de troca/devolução."
        elif tipo == "elogio":
            resposta = "Muito obrigado pelo feedback positivo sobre a compra. Sua opinião ajuda a loja a manter a qualidade do atendimento."
            acao = "Registrar elogio e agradecer ao cliente."
        elif tipo == "sugestao":
            resposta = "Obrigado pela sugestão. Vamos encaminhar sua ideia para análise da equipe responsável pela experiência do cliente."
            acao = "Registrar sugestão para melhoria."
        else:
            resposta = "Posso ajudar com sua dúvida sobre compra, entrega, produto ou atendimento. Vou orientar de forma objetiva com base nas informações enviadas."
            acao = "Responder dúvida do cliente."
        return RespostaSchema(resposta=resposta, confianca="alta", acao_sugerida=acao)
