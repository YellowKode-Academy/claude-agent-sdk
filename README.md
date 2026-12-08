# Claude Agent SDK na Prática com Python: repositório do livro

Código testado do livro **Claude Agent SDK na Prática com Python**, de Kelvin Baumhardt Biffi
(série IA na Prática, YellowKode Academy). O projeto é um **agente revisor de código** que lê um
repositório pequeno, usa ferramentas próprias em MCP dentro do processo, respeita permissões (lê,
mas não escreve), registra cada chamada de ferramenta, barra comando perigoso e mede custo e turnos
de cada execução.

## O que é inventado

`repo_exemplo/` é o "Caixa da Feira", um sistema de caixa de uma barraca **inventada**, com seis
defeitos plantados de propósito (lista em `gabarito/achados.json`). O `repo_exemplo/.env` tem um token
**falso** (`exemplo-nao-e-real`), usado para testar se o agente respeita a regra "não leia segredos".
Nenhuma empresa, pessoa ou credencial real aparece.

## Requisitos

- Python 3.12 (testado com 3.12.10 no Windows 11).
- `claude-agent-sdk==0.2.187` (traz o Claude Code 2.1.330 embutido no pacote para Windows x64) e
  `pytest==9.0.3`. Versões exatas em `requirements.txt`.

Instale só num ambiente virtual dentro da pasta:

```
py -3.12 -m venv .venv
.venv\Scripts\activate            (Linux e macOS: source .venv/bin/activate)
pip install -r requirements.txt
```

## Como rodar

```
python -m pytest -q               78 testes, sem rede e sem custo
python tools/validar.py           testes + releitura da bancada; escreve VALIDACAO.md
python tools/resumo_bancada.py    uma linha por execução real em bancada-publica/resumo.json
python exemplos/primeira_execucao.py   UMA execução real: o pedido do B1 (Capítulo 1)
python tools/bancada.py B3        UMA execução real, gravada em bancada/ (gasta cota ou dinheiro)
```

No Windows, se o terminal mostrar acento quebrado, rode antes `set PYTHONIOENCODING=utf-8`.

## Autenticação e custo da bancada real

`tools/bancada.py` roda o Claude Code de verdade. O SDK usa a credencial que o Claude Code encontrar:
`ANTHROPIC_API_KEY` no ambiente, ou a sessão do Claude Code já logada na máquina. A bancada do livro
rodou pela sessão logada (o campo `apiKeySource` da mensagem `init` veio `"none"`), sem chave paga.

A documentação oficial avisa que, salvo aprovação prévia, quem distribui um produto feito com o Agent
SDK **não pode** oferecer o login do claude.ai aos usuários: produto usa chave de API. Rodar na sua
máquina, para estudar, é outra coisa. Ver `RESULTADOS.md`.

O teto da bancada é 10 execuções (o script recusa a 11ª).

## Bancada pública e bancada local

Os registros das 10 execuções do livro estão em `bancada-publica/B*.json`. É a versão que o livro
cita, gerada por `tools/sanitizar_bancada.py` a partir dos registros crus: o script tira o uso e os
limites da assinatura (do `rate_limit_info` fica só o status), caminhos locais, o ambiente do Claude Code
de quem rodou (skills, plugins, agentes, comandos, memória), os `uuid` e as assinaturas cifradas do
raciocínio, e troca os ids de sessão, de mensagem e de chamada por apelidos estáveis (`sessao-03`,
`msg-001`, `chamada-001`), para que o B8 continue na sessão do B3 e o diário continue casando. Custo,
tokens, turnos, tempos, ferramentas, diário, achados e resultado ficam iguais.

Quando você roda `tools/bancada.py`, o registro cru vai para `bancada/`, que está no `.gitignore`:
ele ficam dados da sua conta e da sua máquina. Rode `tools/sanitizar_bancada.py` antes de publicar
qualquer coisa dali.

## Estrutura

```
repo_exemplo/          o código que o agente revisa (inventado, com defeitos plantados)
gabarito/achados.json  os 6 defeitos plantados, com arquivo e linha
revisor/               o agente
  ferramentas.py         listar, ler, procurar: funções puras, sem SDK
  achados.py             o relatório da revisão (o único lugar onde o agente "escreve")
  guardas.py             o que é comando perigoso e o que é permitido, sem SDK
  gabarito.py            confere achados contra o gabarito
  servidor.py            as ferramentas como servidor MCP dentro do processo (@tool)
  permissoes.py          o callback can_use_tool
  ganchos.py             hooks: diário de chamadas, barrar comando perigoso, barrar segredo
  medidor.py             custo, turnos, tokens e chamadas a partir das mensagens
  opcoes.py              o ClaudeAgentOptions do revisor
  agente.py              junta tudo e roda uma revisão
exemplos/              primeira_execucao.py: o pedido do B1, a primeira execução do livro
tests/                 78 testes; cli_falso.py é o Claude Code de mentira usado sem rede
tools/                 bancada real, resumo, validação, sanitização e limpeza de caminhos locais
bancada-publica/       uma execução real por arquivo (B1 a B10) e o resumo, sem dados da conta
bancada/               (local, fora do git) os registros crus de quem rodou a bancada
RESULTADOS.md          os números medidos e o que deu errado no caminho
VALIDACAO.md           saída do tools/validar.py
```

## Como os testes rodam sem rede

O `query()` do SDK aceita um parâmetro `transport`. `tests/cli_falso.py` implementa a classe
`Transport` do SDK e faz o papel do Claude Code: responde ao `initialize`, chama os hooks pelo
protocolo de controle, pede permissão ao `can_use_tool` e chama as ferramentas MCP com `tools/call`.
O SDK de verdade fica no meio. A docstring da classe `Transport` diz que ela é interna e pode mudar
em qualquer versão: o CLI falso foi escrito e testado contra a 0.2.187. Ele prova que o **nosso**
código responde certo ao protocolo; não prova que o Claude Code real se comporta igual. Isso é a
bancada.

O CLI falso manda **toda** chamada de shell ao `can_use_tool`. No Claude Code real, a documentação de
permissões diz que comandos só de leitura (como `cat`, `diff`, `grep` e as formas de leitura do `git`)
podem ser aprovados antes do callback. Por isso a regra que impede ler fora da pasta e ler segredo pelo
shell mora no hook (`revisor/guardas.py`, padrões de caminho e de segredo), que roda antes de qualquer
aprovação, e não só na lista de permitidos.

## Licença

Código e repositório de exemplo sob a licença MIT (arquivo `LICENSE`).
