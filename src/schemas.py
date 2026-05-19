from typing import Dict, Optional, Literal
from pydantic import BaseModel, Field

TipoSolicitacao = Literal["reclamacao", "duvida", "elogio", "sugestao", "devolucao"]
Urgencia = Literal["alta", "media", "baixa"]
Confianca = Literal["alta", "media", "baixa"]


class ClassificacaoSchema(BaseModel):
    tipo: TipoSolicitacao = Field(description="reclamacao|duvida|elogio|sugestao|devolucao")
    urgencia: Urgencia = Field(description="alta|media|baixa")
    tema: str = Field(min_length=2)


class ProcessamentoSchema(BaseModel):
    dados_extraidos: Dict[str, str]
    analise: str = Field(min_length=5)
    sentimento: Optional[str] = None


class RespostaSchema(BaseModel):
    resposta: str = Field(min_length=10)
    confianca: Confianca
    acao_sugerida: str = Field(min_length=3)


class PipelineResult(BaseModel):
    entrada: str
    bloqueado: bool
    motivo_bloqueio: str = ""
    classificacao: Optional[ClassificacaoSchema] = None
    processamento: Optional[ProcessamentoSchema] = None
    resposta_final: Optional[RespostaSchema] = None
    json_valido: bool = True
    tempo_ms: float = 0.0
    erro: str = ""
