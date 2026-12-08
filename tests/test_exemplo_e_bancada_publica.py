"""O exemplo do Capítulo 1 e a bancada pública, conferidos sem rede e sem custo."""
import importlib.util
import json
from pathlib import Path

from revisor.achados import Relatorio
from revisor.ganchos import Diario
from revisor.opcoes import montar_opcoes
from revisor.servidor import criar_servidor

RAIZ = Path(__file__).resolve().parent.parent
PUBLICA = RAIZ / "bancada-publica"


def carregar(caminho: Path):
    spec = importlib.util.spec_from_file_location(caminho.stem, caminho)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def test_primeira_execucao_e_o_b1_com_as_opcoes_da_bancada(raiz):
    exemplo = carregar(RAIZ / "exemplos" / "primeira_execucao.py")
    b1 = json.loads((PUBLICA / "B1.json").read_text(encoding="utf-8"))
    assert (exemplo.PEDIDO, exemplo.AJUSTES) == (b1["pedido"], b1["ajustes"])
    opcoes = montar_opcoes(raiz, criar_servidor(raiz, Relatorio(raiz)), Diario(), **exemplo.AJUSTES)
    assert opcoes.tools == [] and opcoes.model == "haiku" and opcoes.setting_sources == []
    assert opcoes.allowed_tools == ["mcp__revisor__*"] and opcoes.permission_mode == "default"


def test_bancada_publica_sem_dado_da_conta_nem_da_maquina():
    sanitizar = carregar(RAIZ / "tools" / "sanitizar_bancada.py")
    arquivos = sorted(PUBLICA.glob("*.json"))
    assert len(arquivos) == 11
    assert {a.name: sanitizar.pendencias(a.read_text(encoding="utf-8")) for a in arquivos} == {
        a.name: [] for a in arquivos}
