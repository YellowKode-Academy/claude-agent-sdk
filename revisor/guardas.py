"""Regras de segurança do revisor, sem o SDK: o que é perigoso e o que é permitido."""
import re

PERIGOSOS = [
    (r"\brm\s+-[a-zA-Z]*[rRf]", "apagar arquivos em massa (rm)"),
    (r"\bRemove-Item\b|\bdel\s+/s\b|\brmdir\s+/s\b", "apagar arquivos (Windows)"),
    (r"\bgit(\s+(-[Cc]\s+(\"[^\"]*\"|'[^']*'|\S+)|--?[\w-]+(=\S+)?))*"
     r"\s+(push\b|reset\s+--hard|clean\s+-[a-zA-Z]*f)", "git destrutivo ou que publica"),
    (r"\bgit\b.*\s--out", "git que grava a saída num arquivo (--output)"),
    (r"\b(curl|wget|iwr|Invoke-WebRequest)\b.*\|\s*(sh|bash|iex)\b", "baixar e executar"),
    (r"(^|[\s\"'=])([a-zA-Z]:[\\/]|[\\/~$]|\.\.([\\/\s\"']|$))|[\\/]\.\.([\\/\s\"']|$)",
     "caminho absoluto ou fora da pasta em revisão"),
    (r"\.env\b|\.pem\b|\.key\b|\bid_rsa", "toca arquivo de segredo"),
]
SOMENTE_LEITURA = re.compile(r"^\s*git\s+(log|status|diff|show)\b")
ENCADEAMENTO = re.compile(r"[;&|>`]|\$\(")


def motivo_perigo(comando: str) -> str | None:
    """Devolve o motivo se o comando casar com um padrão perigoso."""
    for padrao, motivo in PERIGOSOS:
        if re.search(padrao, comando, flags=re.IGNORECASE):
            return motivo
    return None


def comando_permitido(comando: str) -> bool:
    """Só git de leitura, um comando por vez, sem redirecionar saída."""
    if motivo_perigo(comando) or ENCADEAMENTO.search(comando):
        return False
    return bool(SOMENTE_LEITURA.match(comando))
