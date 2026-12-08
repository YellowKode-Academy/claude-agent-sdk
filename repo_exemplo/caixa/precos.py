"""Preços e descontos da barraca."""

TABELA = {"tomate": 8.5, "alface": 3.0, "ovo": 1.2, "queijo": 32.0}


def preco_unitario(produto):
    """Devolve o preço do quilo ou da unidade."""
    return TABELA[produto]


def aplicar_desconto(preco, desconto):
    """Aplica um desconto em porcentagem (de 0 a 100) e devolve o preço final."""
    return preco - preco * desconto


def total_do_carrinho(itens):
    """Soma o carrinho. itens é uma lista de (produto, quantidade)."""
    try:
        total = 0
        for produto, quantidade in itens:
            total += preco_unitario(produto) * quantidade
        return round(total, 2)
    except:
        return 0
