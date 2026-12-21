import socket, sys, threading
sys.path.insert(0, "..")
from diagnostico import diagnosticar, resolver_dns, testar_porta

def test_dns_localhost():
    assert resolver_dns("localhost")["ok"]

def test_dns_invalido(monkeypatch=None):
    from unittest.mock import patch
    with patch("diagnostico.socket.gethostbyname", side_effect=socket.gaierror("sem DNS")):
        assert not resolver_dns("qualquer-host")["ok"]

def test_porta_aberta_e_fechada():
    servidor = socket.socket(); servidor.bind(("127.0.0.1", 0)); servidor.listen(1)
    porta = servidor.getsockname()[1]
    threading.Thread(target=lambda: servidor.accept(), daemon=True).start()
    assert testar_porta("127.0.0.1", porta)["aberta"]
    servidor.close()
    assert not testar_porta("127.0.0.1", porta, timeout=0.5)["aberta"]

def test_relatorio_estrutura():
    rel = diagnosticar("localhost")
    assert {"gerado_em", "sistema", "dns", "portas", "internet_ok"} <= rel.keys()
