"""O medidor com mensagens montadas à mão e as opções conferidas campo a campo."""
import asyncio

import pytest
from claude_agent_sdk import (AssistantMessage, CanUseToolShadowedWarning, ResultMessage, TextBlock,
                              ToolUseBlock)
from cli_falso import CLIFalso

from revisor.achados import Relatorio
from revisor.agente import revisar
from revisor.ganchos import Diario
from revisor.medidor import medir
from revisor.opcoes import montar_opcoes
from revisor.servidor import criar_servidor


def mensagens_de_exemplo():
    chamada = ToolUseBlock(id="t1", name="mcp__revisor__ler_arquivo", input={"caminho": "a.py"})
    return [
        AssistantMessage(content=[chamada, ToolUseBlock(id="t2", name="Grep", input={})], model="m"),
        AssistantMessage(content=[TextBlock(text="Achei 2 defeitos.")], model="m"),
        ResultMessage(subtype="success", duration_ms=9000, duration_api_ms=7000, is_error=False,
                      num_turns=3, session_id="s1", total_cost_usd=0.021, result="Achei 2 defeitos.",
                      usage={"input_tokens": 1200, "output_tokens": 300, "cache_read_input_tokens": 5000},
                      model_usage={"claude-haiku-5-5": {}}, permission_denials=[{"tool_name": "Bash"}]),
    ]


def test_medir_extrai_custo_turnos_e_chamadas():
    m = medir(mensagens_de_exemplo())
    assert (m.turnos, m.custo_usd, m.sessao, m.negacoes) == (3, 0.021, "s1", 1)
    assert m.chamadas == {"mcp__revisor__ler_arquivo": 1, "Grep": 1}
    assert m.tokens["cache_read_input_tokens"] == 5000
    assert m.tokens["cache_creation_input_tokens"] == 0
    assert m.modelos == ["claude-haiku-5-5"]


def test_medir_sem_resultado_falha_alto():
    with pytest.raises(ValueError):
        medir(mensagens_de_exemplo()[:2])


def opcoes(raiz, **ajustes):
    return montar_opcoes(raiz, criar_servidor(raiz, Relatorio(raiz)), Diario(), **ajustes)


def test_opcoes_do_revisor(raiz):
    o = opcoes(raiz)
    assert o.model == "haiku" and o.max_budget_usd == 0.50 and o.max_turns == 30
    assert o.tools == ["Read", "Grep", "Glob", "Bash", "PowerShell"]
    assert "Write" not in o.tools and "Edit" not in o.tools
    assert o.disallowed_tools == ["Read(.env)"]
    assert o.setting_sources == [] and o.strict_mcp_config is True
    assert o.mcp_servers["revisor"]["type"] == "sdk"


def test_opcoes_so_mcp(raiz):
    assert opcoes(raiz, ferramentas_nativas=[]).tools == []


def test_sdk_avisa_que_allowed_tools_esconde_o_can_use_tool(raiz):
    """O próprio SDK avisa: mcp__revisor__* aprovado nunca chega ao callback."""
    with pytest.warns(CanUseToolShadowedWarning, match=r"mcp__revisor__\*"):
        asyncio.run(revisar("Revise o repositório.", raiz, transport=CLIFalso([])))
