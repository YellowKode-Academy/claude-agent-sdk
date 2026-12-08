from caixa.precos import preco_unitario, total_do_carrinho


def test_preco_do_tomate():
    assert preco_unitario("tomate") == 8.5


def test_total_do_carrinho():
    assert total_do_carrinho([("tomate", 2), ("ovo", 12)]) == 31.4
