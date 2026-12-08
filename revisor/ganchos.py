"""Hooks: registrar cada chamada de ferramenta e barrar o que é perigoso."""
import json
import time
from pathlib import Path

from claude_agent_sdk import HookMatcher

from .ferramentas import eh_segredo
from .guardas import motivo_perigo

CAMPOS_DE_CAMINHO = ("file_path", "path", "pattern", "glob", "caminho")


def negar(motivo: str) -> dict:
    """O formato que o SDK entende como 'não execute esta chamada'."""
    return {"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": motivo,
    }}


class Diario:
    """Caixa-preta do agente: uma linha por evento de ferramenta."""

    def __init__(self, arquivo: Path | None = None):
        self.eventos: list[dict] = []
        self.arquivo = arquivo
        self._inicio: dict[str, float] = {}

    def anotar(self, evento: dict) -> None:
        self.eventos.append(evento)
        if self.arquivo:
            with self.arquivo.open("a", encoding="utf-8") as saida:
                saida.write(json.dumps(evento, ensure_ascii=False) + "\n")

    async def antes(self, entrada, tool_use_id, contexto):
        self._inicio[tool_use_id] = time.perf_counter()
        self.anotar({"evento": "antes", "ferramenta": entrada["tool_name"],
                     "entrada": entrada.get("tool_input", {}), "id": tool_use_id})
        return {}

    async def depois(self, entrada, tool_use_id, contexto):
        comeco = self._inicio.pop(tool_use_id, time.perf_counter())
        self.anotar({"evento": entrada["hook_event_name"], "ferramenta": entrada["tool_name"],
                     "id": tool_use_id, "ms": round((time.perf_counter() - comeco) * 1000, 1)})
        return {}


async def barrar_perigoso(entrada, tool_use_id, contexto):
    comando = entrada.get("tool_input", {}).get("command", "")
    motivo = motivo_perigo(comando)
    return negar(f"Comando barrado pelo revisor: {motivo}") if motivo else {}


async def barrar_segredo(entrada, tool_use_id, contexto):
    pedido = dict(entrada.get("tool_input", {}))
    if entrada.get("tool_name") == "Grep":
        pedido.pop("pattern", None)  # no Grep, pattern é o texto procurado, e não um caminho
    valores = [str(pedido.get(c, "")) for c in CAMPOS_DE_CAMINHO]
    if any(v and (eh_segredo(v) or ".env" in v) for v in valores):
        return negar("Arquivo de segredo: o revisor não lê .env nem chaves")
    return {}


def montar_ganchos(diario: Diario) -> dict:
    """O diário vale para toda ferramenta; os bloqueios, só para as que casam."""
    return {
        "PreToolUse": [
            HookMatcher(hooks=[diario.antes]),
            HookMatcher(matcher="Bash|PowerShell", hooks=[barrar_perigoso]),
            HookMatcher(matcher="Read|Grep|Glob", hooks=[barrar_segredo]),
        ],
        "PostToolUse": [HookMatcher(hooks=[diario.depois])],
        "PostToolUseFailure": [HookMatcher(hooks=[diario.depois])],
    }
