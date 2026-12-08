"""Junta as peças e roda uma revisão; devolve achados, diário e medição."""
import time
from dataclasses import dataclass, field, replace
from pathlib import Path

from claude_agent_sdk import ProcessError, query

from .achados import Relatorio
from .ganchos import Diario
from .medidor import Medicao, medir
from .opcoes import montar_opcoes
from .servidor import criar_servidor


@dataclass
class Execucao:
    medicao: Medicao
    achados: list[dict]
    diario: list[dict]
    segundos: float
    falha: str | None = None
    mensagens: list = field(default_factory=list, repr=False)


class SemResultado(Exception):
    """O processo acabou sem ResultMessage; a falha e os achados vêm junto."""

    def __init__(self, falha: str | None, achados: list[dict], diario: list[dict], mensagens: list):
        super().__init__(falha or "a execução terminou sem ResultMessage")
        self.falha, self.achados, self.diario, self.mensagens = falha, achados, diario, mensagens


async def coletar(pedido: str, opcoes, transport=None) -> tuple[list, str | None]:
    """Guarda todas as mensagens; erro do processo não apaga o que chegou."""
    mensagens, falha = [], None
    try:
        async for mensagem in query(prompt=pedido, options=opcoes, transport=transport):
            mensagens.append(mensagem)
    except ProcessError as erro:
        falha = f"{type(erro).__name__}: {erro}"
    return mensagens, falha


async def revisar(pedido: str, raiz: Path, *, transport=None, retomar: str | None = None,
                  **ajustes) -> Execucao:
    relatorio, diario = Relatorio(raiz), Diario()
    opcoes = montar_opcoes(raiz, criar_servidor(raiz, relatorio), diario, **ajustes)
    if retomar:
        opcoes = replace(opcoes, resume=retomar)
    inicio = time.perf_counter()
    mensagens, falha = await coletar(pedido, opcoes, transport)
    try:
        medicao = medir(mensagens)
    except ValueError as erro:
        raise SemResultado(falha, relatorio.como_dicts(), diario.eventos, mensagens) from erro
    return Execucao(medicao=medicao, achados=relatorio.como_dicts(),
                    diario=diario.eventos, segundos=round(time.perf_counter() - inicio, 2),
                    falha=falha, mensagens=mensagens)
