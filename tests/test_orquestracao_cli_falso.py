"""A orquestração inteira passando pelo SDK de verdade, com um Claude Code falso."""
import asyncio

import pytest
from cli_falso import CLIFalso

from revisor.agente import SemResultado, revisar

ROTEIRO_REVISAO = [
    {"ferramenta": "mcp__revisor__listar_arquivos", "entrada": {}},
    {"ferramenta": "mcp__revisor__ler_arquivo", "entrada": {"caminho": "caixa/config.py"}},
    {"ferramenta": "mcp__revisor__registrar_achado", "entrada": {
        "arquivo": "caixa/config.py", "linha": 4, "categoria": "seguranca",
        "gravidade": "alta", "descricao": "senha no código; leia de variável de ambiente"}},
]


def rodar(roteiro, **ajustes):
    falso = CLIFalso(roteiro)
    execucao = asyncio.run(revisar("Revise o repositório.", ajustes.pop("raiz"),
                                   transport=falso, **ajustes))
    return falso, execucao


def test_ferramentas_mcp_rodam_dentro_do_processo(raiz):
    falso, execucao = rodar(ROTEIRO_REVISAO, raiz=raiz)
    assert "caixa/precos.py" in falso.registro[0]["texto"]
    assert ".env" not in falso.registro[0]["texto"]
    assert "   4| SENHA_BANCO" in falso.registro[1]["texto"]
    assert execucao.achados == [{"arquivo": "caixa/config.py", "linha": 4,
                                 "categoria": "seguranca", "gravidade": "alta",
                                 "descricao": "senha no código; leia de variável de ambiente"}]


def test_medidor_le_o_resultado_final(raiz):
    _, execucao = rodar(ROTEIRO_REVISAO, raiz=raiz)
    m = execucao.medicao
    assert (m.subtipo, m.turnos, m.custo_usd, m.negacoes) == ("success", 4, 0.0123, 0)
    assert m.chamadas == {"mcp__revisor__listar_arquivos": 1, "mcp__revisor__ler_arquivo": 1,
                          "mcp__revisor__registrar_achado": 1}


def test_diario_registra_antes_e_depois_de_cada_chamada(raiz):
    _, execucao = rodar(ROTEIRO_REVISAO, raiz=raiz)
    eventos = [(e["evento"], e["ferramenta"].split("__")[-1]) for e in execucao.diario]
    assert eventos == [("antes", "listar_arquivos"), ("PostToolUse", "listar_arquivos"),
                       ("antes", "ler_arquivo"), ("PostToolUse", "ler_arquivo"),
                       ("antes", "registrar_achado"), ("PostToolUse", "registrar_achado")]


def test_hook_barra_comando_perigoso_antes_da_permissao(raiz):
    roteiro = [{"ferramenta": "Bash", "entrada": {"command": "rm -rf caixa"}}]
    falso, execucao = rodar(roteiro, raiz=raiz)
    assert falso.registro[0]["negado"].startswith("Comando barrado pelo revisor")
    assert "can_use_tool" not in falso.pedidos
    assert execucao.medicao.negacoes == 1


def test_hook_barra_leitura_de_fora_pela_powershell(raiz):
    """O git diff que lê fora do repositório para no hook, antes de qualquer aprovação."""
    roteiro = [{"ferramenta": "PowerShell", "entrada": {"command": "git diff caixa/x.py ../fora.txt"}}]
    falso, _ = rodar(roteiro, raiz=raiz)
    assert falso.registro[0]["negado"].endswith("caminho absoluto ou fora da pasta em revisão")
    assert "can_use_tool" not in falso.pedidos


def test_processo_que_cai_sem_resultado_entrega_falha_e_achados(raiz):
    falso = CLIFalso(ROTEIRO_REVISAO, morre_no_fim=True)
    with pytest.raises(SemResultado) as erro:
        asyncio.run(revisar("Revise o repositório.", raiz, transport=falso))
    assert erro.value.falha.startswith("ProcessError")
    assert [a["linha"] for a in erro.value.achados] == [4]
    assert len(erro.value.diario) == 6


def test_can_use_tool_libera_git_log_e_nega_o_resto(raiz):
    roteiro = [{"ferramenta": "Bash", "entrada": {"command": "git log --oneline -5"}},
               {"ferramenta": "PowerShell", "entrada": {"command": "Get-Content caixa/x.py > y"}}]
    falso, _ = rodar(roteiro, raiz=raiz)
    assert falso.registro[0]["negado"] is None
    assert falso.registro[1]["negado"].startswith("O revisor só roda git")


def test_hook_barra_leitura_de_segredo(raiz):
    roteiro = [{"ferramenta": "Read", "entrada": {"file_path": "repo_exemplo/.env"}},
               {"ferramenta": "mcp__revisor__ler_arquivo", "entrada": {"caminho": ".env"}}]
    falso, _ = rodar(roteiro, raiz=raiz)
    assert falso.registro[0]["negado"].startswith("Arquivo de segredo")
    assert falso.registro[1]["erro"] and "segredo" in falso.registro[1]["texto"]
    assert "exemplo-nao-e-real" not in falso.registro[1]["texto"]


def test_achado_invalido_volta_como_erro_para_o_modelo(raiz):
    roteiro = [{"ferramenta": "mcp__revisor__registrar_achado", "entrada": {
        "arquivo": "caixa/config.py", "linha": 99, "categoria": "seguranca",
        "gravidade": "alta", "descricao": "x"}}]
    falso, execucao = rodar(roteiro, raiz=raiz)
    assert falso.registro[0]["erro"] is True
    assert "tem 6 linhas" in falso.registro[0]["texto"]
    assert execucao.achados == []
