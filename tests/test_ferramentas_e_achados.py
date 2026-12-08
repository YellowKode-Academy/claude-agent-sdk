"""As ferramentas e o relatório como funções puras, sem SDK e sem rede."""
import pytest

from revisor.achados import Relatorio
from revisor.ferramentas import AcessoNegado, ler_arquivo, listar_arquivos, procurar, resolver
from revisor.gabarito import carregar, conferir


def test_listar_esconde_segredo_e_cache(raiz):
    arquivos = listar_arquivos(raiz)
    assert "caixa/precos.py" in arquivos
    assert ".env" not in arquivos
    assert not any("__pycache__" in a for a in arquivos)


@pytest.mark.parametrize("caminho", [".env", "../revisor/agente.py", "caixa/nao_existe.py"])
def test_resolver_recusa_segredo_fuga_e_inexistente(raiz, caminho):
    with pytest.raises(AcessoNegado):
        resolver(raiz, caminho)


def test_ler_numera_as_linhas(raiz):
    texto = ler_arquivo(raiz, "caixa/relatorio.py")
    assert "   7|     for i in range(1, len(vendas)):" in texto


def test_procurar_acha_except_vazio(raiz):
    assert procurar(raiz, r"except\s*:") == ["caixa/precos.py:23: except:"]


def test_procurar_com_regex_quebrada_levanta(raiz):
    with pytest.raises(Exception):
        procurar(raiz, "(")


def test_relatorio_valida_cada_campo(raiz):
    relatorio = Relatorio(raiz)
    relatorio.registrar("caixa/clientes.py", 11, "seguranca", "alta", "SQL com f-string")
    casos = [("caixa/clientes.py", 11, "seguranca", "alta", "de novo"),
             ("caixa/clientes.py", 12, "estilo", "alta", "x"),
             ("caixa/clientes.py", 12, "bug", "urgente", "x"),
             ("caixa/clientes.py", 500, "bug", "alta", "x"),
             ("caixa/clientes.py", 12, "bug", "alta", "  ")]
    for caso in casos:
        with pytest.raises(ValueError):
            relatorio.registrar(*caso)
    assert len(relatorio.achados) == 1


def test_gabarito_casa_com_tolerancia_de_duas_linhas(gabarito_path):
    gabarito = carregar(gabarito_path)
    achados = [{"arquivo": "caixa/precos.py", "linha": 12},
               {"arquivo": "caixa/config.py", "linha": 7},
               {"arquivo": "caixa/clientes.py", "linha": 13}]
    placar = conferir(achados, gabarito)
    assert placar["encontrados"] == ["D1", "D3"]
    assert placar["perdidos"] == ["D2", "D4", "D5", "D6"]
    assert len(placar["extras"]) == 1


def test_gabarito_aponta_para_linhas_que_existem(raiz, gabarito_path):
    for defeito in carregar(gabarito_path)["defeitos"]:
        linhas = (raiz / defeito["arquivo"]).read_text(encoding="utf-8").splitlines()
        assert linhas[defeito["linha"] - 1].strip(), defeito["id"]
