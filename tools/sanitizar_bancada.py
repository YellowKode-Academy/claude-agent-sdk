"""Gera bancada-publica/ a partir de bancada/: os mesmos registros, sem dados da conta e da máquina.

Uso: python tools/sanitizar_bancada.py
A bancada/ original fica só na máquina de quem rodou (está no .gitignore).

Tira: o uso e os limites da assinatura (do rate_limit_info fica só o status); caminhos locais;
o ambiente do Claude Code de quem rodou (skills, plugins, agentes, comandos, memória, servidores MCP
que não sejam o do revisor); as assinaturas cifradas do raciocínio; os uuid das mensagens.
Os ids de sessão, de mensagem e de chamada viram apelidos estáveis (sessao-01, msg-001, chamada-001),
para que o B8 continue na sessão do B3, as mensagens de uma resposta continuem agrupadas e o
"antes" e o "depois" do diário continuem casando.
Mantém: pedido, custo informado, tokens, turnos, tempos, ferramentas chamadas, diário, achados,
placar e resultado. Sai com código 1 se sobrar alguma coisa da lista de pendências.
"""
import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "tools"))
from limpar_caminhos import limpar  # noqa: E402

ORIGEM, DESTINO = RAIZ / "bancada", RAIZ / "bancada-publica"
INIT_MANTIDO = ("type", "subtype", "cwd", "session_id", "model", "permissionMode", "tools",
                "mcp_servers", "apiKeySource", "claude_code_version", "output_style")
CHAVES_FORA = {"uuid", "user_message_uuid", "user_message_uuids", "transcript_path"}
APELIDOS = [("sessao-{:02d}", r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b"),
            ("msg-{:03d}", r"\bmsg_[A-Za-z0-9]{16,}\b"),
            ("chamada-{:03d}", r"\btoolu_[A-Za-z0-9]{16,}\b")]
PENDENCIAS = {
    "uso da assinatura": r"utilization|overage|seven_day|resets_?[aA]t|rateLimitType",
    "caminho local": r"<home>|[A-Za-z]:\\\\|\\\\\\\\\.\\\\pipe|/Users/|/home/",
    "ambiente do autor": r"\"(memory_paths|skills|plugins|agents|slash_commands|capabilities|"
                         r"terminal_slash_commands|powershell_path|messaging_socket_path)\"",
    "id real": r"\b[0-9a-f]{8}-[0-9a-f]{4}-|\bmsg_[A-Za-z0-9]{16,}|\btoolu_[A-Za-z0-9]{16,}",
    "assinatura cifrada": r"\"signature\": \"(?!<omitida>)",
    "usuário da máquina": r"(?i)kelvi|biffi|@gmail|@builtin",
}


def limpar_mensagem(no):
    """Percorre o registro e tira o que não sai da máquina de quem rodou."""
    if isinstance(no, list):
        return [limpar_mensagem(v) for v in no]
    if not isinstance(no, dict):
        return no
    if no.get("subtype") == "init" and "apiKeySource" in no:
        no = {k: no[k] for k in INIT_MANTIDO if k in no}
        no["mcp_servers"] = [s for s in no.get("mcp_servers", []) if s.get("source") == "sdk"]
    saida = {}
    for chave, valor in no.items():
        if chave in CHAVES_FORA:
            continue
        if chave == "rate_limit_info" and isinstance(valor, dict):
            saida[chave] = {"status": valor.get("status")}
        elif chave == "signature":
            saida[chave] = "<omitida>"
        else:
            saida[chave] = limpar_mensagem(valor)
    return saida


def apelidar(texto: str, vistos: dict) -> str:
    """Troca cada id real por um apelido; o mesmo id vira sempre o mesmo apelido."""
    for formato, padrao in APELIDOS:
        def trocar(m, formato=formato):
            if m.group(0) not in vistos:
                vistos[m.group(0)] = formato.format(sum(v.split("-")[0] == formato.split("-")[0]
                                                        for v in vistos.values()) + 1)
            return vistos[m.group(0)]
        texto = re.sub(padrao, trocar, texto)
    return texto


def pendencias(texto: str) -> list[str]:
    """O que ainda não pode ir a público; lista vazia quer dizer pronto."""
    return [nome for nome, padrao in PENDENCIAS.items() if re.search(padrao, texto)]


def ordem(caminho: Path) -> tuple:
    return (caminho.stem == "resumo", int(caminho.stem[1:]) if caminho.stem != "resumo" else 0)


def main() -> int:
    DESTINO.mkdir(exist_ok=True)
    vistos, problemas = {}, {}
    for arquivo in sorted(ORIGEM.glob("*.json"), key=ordem):
        registro = limpar_mensagem(json.loads(limpar(arquivo.read_text(encoding="utf-8"))))
        texto = apelidar(json.dumps(registro, ensure_ascii=False, indent=1), vistos)
        (DESTINO / arquivo.name).write_text(texto, encoding="utf-8")
        if pendencias(texto):
            problemas[arquivo.name] = pendencias(texto)
    print(f"{len(list(DESTINO.glob('*.json')))} arquivos em bancada-publica/;",
          "pendências:", problemas or "nenhuma")
    return 1 if problemas else 0


if __name__ == "__main__":
    sys.exit(main())
