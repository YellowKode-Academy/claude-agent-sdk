"""Monta o ClaudeAgentOptions do revisor: tudo o que o agente pode e não pode."""
from pathlib import Path

from claude_agent_sdk import ClaudeAgentOptions

from .ganchos import Diario, montar_ganchos
from .permissoes import decidir

PROMPT_REVISOR = """Você é um revisor de código Python. Revise o repositório inteiro.
Use as ferramentas mcp__revisor__ para listar, ler e procurar.
Para cada defeito real, chame registrar_achado com arquivo, linha exata,
categoria e gravidade. Não altere arquivos. Termine com um resumo curto."""


def montar_opcoes(raiz: Path, servidor, diario: Diario, *, modelo: str = "haiku",
                  max_turns: int = 30, orcamento_usd: float = 0.50,
                  ferramentas_nativas: list[str] | None = None,
                  regras_negadas: tuple[str, ...] = ("Read(.env)",)) -> ClaudeAgentOptions:
    nativas = ["Read", "Grep", "Glob", "Bash", "PowerShell"]
    return ClaudeAgentOptions(
        system_prompt=PROMPT_REVISOR,
        cwd=str(raiz),
        model=modelo,
        mcp_servers={"revisor": servidor},
        tools=nativas if ferramentas_nativas is None else ferramentas_nativas,
        allowed_tools=["mcp__revisor__*"],
        disallowed_tools=list(regras_negadas),
        permission_mode="default",
        can_use_tool=decidir,
        hooks=montar_ganchos(diario),
        setting_sources=[],
        strict_mcp_config=True,
        max_turns=max_turns,
        max_budget_usd=orcamento_usd,
    )
