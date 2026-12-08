"""Lê o fluxo de mensagens e devolve o que a execução custou."""
from collections import Counter
from dataclasses import dataclass, field

from claude_agent_sdk import AssistantMessage, ResultMessage, TextBlock, ToolUseBlock


@dataclass
class Medicao:
    subtipo: str
    erro: bool
    turnos: int
    custo_usd: float | None
    duracao_ms: int
    duracao_api_ms: int
    sessao: str
    tokens: dict = field(default_factory=dict)
    modelos: list = field(default_factory=list)
    chamadas: dict = field(default_factory=dict)
    negacoes: int = 0
    resposta: str = ""


def contar_chamadas(mensagens) -> Counter:
    """Quantas vezes o modelo pediu cada ferramenta."""
    return Counter(bloco.name for m in mensagens if isinstance(m, AssistantMessage)
                   for bloco in m.content if isinstance(bloco, ToolUseBlock))


def ultimo_texto(mensagens) -> str:
    for m in reversed(mensagens):
        if isinstance(m, AssistantMessage):
            textos = [b.text for b in m.content if isinstance(b, TextBlock)]
            if textos:
                return "\n".join(textos)
    return ""


def medir(mensagens: list) -> Medicao:
    """Usa o ResultMessage, a última mensagem de cada execução."""
    fim = next((m for m in reversed(mensagens) if isinstance(m, ResultMessage)), None)
    if fim is None:
        raise ValueError("a execução terminou sem ResultMessage")
    uso = fim.usage or {}
    tokens = {k: uso.get(k, 0) for k in ("input_tokens", "output_tokens",
              "cache_read_input_tokens", "cache_creation_input_tokens")}
    return Medicao(
        subtipo=fim.subtype, erro=fim.is_error, turnos=fim.num_turns,
        custo_usd=fim.total_cost_usd, duracao_ms=fim.duration_ms,
        duracao_api_ms=fim.duration_api_ms, sessao=fim.session_id, tokens=tokens,
        modelos=sorted((fim.model_usage or {}).keys()),
        chamadas=dict(contar_chamadas(mensagens)),
        negacoes=len(fim.permission_denials or []),
        resposta=fim.result or ultimo_texto(mensagens))
