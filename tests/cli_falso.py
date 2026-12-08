"""Um Claude Code de mentira: fala o protocolo de controle com roteiro fixo.

Ele entra no lugar do processo real pelo parâmetro `transport` de query().
Não chama modelo, não usa rede, não custa nada. Prova que o NOSSO código
(ferramentas MCP, hooks, can_use_tool, medidor) responde certo às mensagens
do protocolo. Não prova que o Claude Code real se comporta igual: isso é a bancada.
"""
import asyncio
import json
import re

from claude_agent_sdk import ProcessError, Transport

FIM = object()
SHELLS = ("Bash", "PowerShell")


def controle(pedido_id: str, dados: dict) -> dict:
    return {"type": "control_request", "request_id": pedido_id, "request": dados}


class CLIFalso(Transport):
    def __init__(self, roteiro: list[dict], custo_usd: float = 0.0123, morre_no_fim: bool = False):
        self.roteiro, self.custo_usd, self.morre_no_fim = roteiro, custo_usd, morre_no_fim
        self.fila: asyncio.Queue = asyncio.Queue()
        self.futuros: dict[str, asyncio.Future] = {}
        self.ganchos: dict = {}
        self.registro: list[dict] = []
        self.escritas: list[dict] = []
        self.pedidos: list[str] = []
        self.contador = 0
        self.pronto = False
        self.mcp_iniciado = False

    async def connect(self):
        self.pronto = True

    def is_ready(self):
        return self.pronto

    async def end_input(self):
        pass

    async def close(self):
        self.pronto = False

    async def read_messages(self):
        while (mensagem := await self.fila.get()) is not FIM:
            if isinstance(mensagem, Exception):
                raise mensagem
            yield mensagem

    async def write(self, dados: str):
        mensagem = json.loads(dados)
        self.escritas.append(mensagem)
        if mensagem["type"] == "control_response":
            resposta = mensagem["response"]
            self.futuros.pop(resposta["request_id"]).set_result(resposta)
        elif mensagem["type"] == "control_request":
            self.ganchos = mensagem["request"].get("hooks") or {}
            await self.fila.put({"type": "control_response", "response": {
                "subtype": "success", "request_id": mensagem["request_id"], "response": {}}})
        elif mensagem["type"] == "user":
            self.tarefa = asyncio.ensure_future(self.rodar())

    async def pedir(self, dados: dict) -> dict:
        """Manda um control_request ao SDK e espera a resposta dele."""
        self.contador += 1
        self.pedidos.append(dados["subtype"])
        pedido_id = f"falso_{self.contador}"
        self.futuros[pedido_id] = asyncio.get_running_loop().create_future()
        await self.fila.put(controle(pedido_id, dados))
        resposta = await self.futuros[pedido_id]
        if resposta["subtype"] == "error":
            raise RuntimeError(resposta["error"])
        return resposta["response"]

    async def rodar_ganchos(self, evento: str, nome: str, entrada: dict, uso_id: str):
        """Chama cada hook registrado cujo matcher casa com o nome da ferramenta."""
        motivos = []
        for grupo in self.ganchos.get(evento, []):
            if grupo["matcher"] and not re.fullmatch(grupo["matcher"], nome):
                continue
            for callback_id in grupo["hookCallbackIds"]:
                dados = {"hook_event_name": evento, "tool_name": nome, "tool_input": entrada,
                         "tool_use_id": uso_id, "session_id": "sessao-falsa",
                         "transcript_path": "", "cwd": "."}
                saida = await self.pedir({"subtype": "hook_callback", "callback_id": callback_id,
                                          "input": dados, "tool_use_id": uso_id})
                especifico = saida.get("hookSpecificOutput", {})
                if especifico.get("permissionDecision") == "deny":
                    motivos.append(especifico.get("permissionDecisionReason", ""))
        return motivos[0] if motivos else None

    async def mcp(self, servidor: str, metodo: str, params: dict, com_id: bool = True) -> dict:
        self.contador += 1
        mensagem = {"jsonrpc": "2.0", "method": metodo, "params": params}
        if com_id:
            mensagem["id"] = self.contador
        saida = await self.pedir({"subtype": "mcp_message", "server_name": servidor,
                                  "message": mensagem})
        return saida["mcp_response"]

    async def iniciar_mcp(self, servidor: str):
        if self.mcp_iniciado:
            return
        await self.mcp(servidor, "initialize", {"protocolVersion": "2025-06-18",
                       "capabilities": {}, "clientInfo": {"name": "cli-falso", "version": "0"}})
        await self.mcp(servidor, "notifications/initialized", {}, com_id=False)
        self.mcp_iniciado = True

    async def executar(self, nome: str, entrada: dict, uso_id: str) -> tuple[str, bool, str | None]:
        """Ganchos, depois permissão, depois a ferramenta: a ordem da documentação."""
        negado = await self.rodar_ganchos("PreToolUse", nome, entrada, uso_id)
        if not negado and nome in SHELLS:
            decisao = await self.pedir({"subtype": "can_use_tool", "tool_name": nome,
                                        "input": entrada, "tool_use_id": uso_id})
            negado = decisao.get("message") if decisao["behavior"] == "deny" else None
        if negado:
            return negado, True, negado
        if not nome.startswith("mcp__"):
            return f"(saída simulada de {nome})", False, None
        _, servidor, ferramenta = nome.split("__", 2)
        await self.iniciar_mcp(servidor)
        resposta = await self.mcp(servidor, "tools/call", {"name": ferramenta, "arguments": entrada})
        resultado = resposta["result"]
        texto = "\n".join(b.get("text", "") for b in resultado["content"])
        return texto, bool(resultado.get("isError")), None

    async def rodar(self):
        await self.fila.put({"type": "system", "subtype": "init", "session_id": "sessao-falsa"})
        for numero, passo in enumerate(self.roteiro, 1):
            uso_id = f"toolu_{numero}"
            await self.fila.put(assistente(numero, [{"type": "tool_use", "id": uso_id,
                                "name": passo["ferramenta"], "input": passo["entrada"]}]))
            texto, erro, negado = await self.executar(passo["ferramenta"], passo["entrada"], uso_id)
            self.registro.append({"ferramenta": passo["ferramenta"], "texto": texto,
                                  "erro": erro, "negado": negado})
            await self.fila.put(resultado_ferramenta(uso_id, texto, erro))
            if not negado:
                await self.rodar_ganchos("PostToolUse", passo["ferramenta"], passo["entrada"], uso_id)
        if self.morre_no_fim:  # o processo cai antes do resultado, como numa falha de conexão
            await self.fila.put(ProcessError("Claude Code caiu", exit_code=1))
            return
        await self.fila.put(assistente(len(self.roteiro) + 1, [{"type": "text", "text": "Revisão feita."}]))
        await self.fila.put(final(len(self.roteiro) + 1, self.custo_usd, self.registro))
        await self.fila.put(FIM)


def assistente(numero: int, blocos: list) -> dict:
    return {"type": "assistant", "session_id": "sessao-falsa", "parent_tool_use_id": None,
            "message": {"model": "modelo-falso", "id": f"msg_{numero}", "content": blocos,
                        "usage": {"input_tokens": 100, "output_tokens": 1}}}


def resultado_ferramenta(uso_id: str, texto: str, erro: bool) -> dict:
    return {"type": "user", "session_id": "sessao-falsa", "parent_tool_use_id": None,
            "message": {"role": "user", "content": [{"type": "tool_result",
                        "tool_use_id": uso_id, "content": texto, "is_error": erro}]}}


def final(turnos: int, custo_usd: float, registro: list) -> dict:
    negacoes = [{"tool_name": r["ferramenta"]} for r in registro if r["negado"]]
    return {"type": "result", "subtype": "success", "duration_ms": 10, "duration_api_ms": 0,
            "is_error": False, "num_turns": turnos, "session_id": "sessao-falsa",
            "total_cost_usd": custo_usd, "result": "Revisão feita.",
            "usage": {"input_tokens": 100 * turnos, "output_tokens": 50},
            "modelUsage": {"modelo-falso": {"costUSD": custo_usd}},
            "permission_denials": negacoes}
