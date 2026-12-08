"""Primeira execução: o pedido do B1, pelo caminho da bancada. Gasta cota ou dinheiro."""
import asyncio
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from revisor.agente import revisar  # noqa: E402

PEDIDO = "Responda apenas: ok. Não use ferramentas."
AJUSTES = {"ferramentas_nativas": []}  # o B1: nenhuma ferramenta nativa no mapa


async def main() -> None:
    execucao = await revisar(PEDIDO, RAIZ / "repo_exemplo", **AJUSTES)
    m = execucao.medicao
    print(f"resposta: {m.resposta!r}; turnos: {m.turnos}; subtipo: {m.subtipo}")
    print(f"custo informado pelo SDK: US$ {m.custo_usd}; relógio: {execucao.segundos} s")


if __name__ == "__main__":
    asyncio.run(main())
