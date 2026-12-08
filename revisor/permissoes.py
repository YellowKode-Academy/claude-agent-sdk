"""O callback can_use_tool: a última palavra sobre o que nenhuma regra decidiu."""
from claude_agent_sdk import PermissionResultAllow, PermissionResultDeny

from .guardas import comando_permitido

SHELLS = ("Bash", "PowerShell")


async def decidir(nome: str, entrada: dict, contexto) -> PermissionResultAllow | PermissionResultDeny:
    """Chamado só quando nenhuma regra anterior aprovou ou negou a chamada."""
    if nome in SHELLS:
        comando = entrada.get("command", "")
        if comando_permitido(comando):
            return PermissionResultAllow()
        return PermissionResultDeny(
            message=f"O revisor só roda git log, status, diff e show. Negado: {comando[:80]}")
    return PermissionResultDeny(message=f"O revisor não usa a ferramenta {nome}.")
