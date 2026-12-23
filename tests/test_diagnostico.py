import socket, sys, threading
sys.path.insert(0, "..")
from diagnostico import concluir, diagnosticar, parse_portas, resolver_dns, testar_porta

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
    assert {"gerado_em", "sistema", "dns", "portas", "internet_ok", "conclusao"} <= rel.keys()

def test_parse_portas():
    assert parse_portas("80, 443,80,3389") == [80, 443, 3389]
    for invalido in ("", "abc", "0", "70000", "80,https"):
        try:
            parse_portas(invalido)
            raise AssertionError(f"deveria rejeitar {invalido!r}")
        except ValueError:
            pass

def test_conclusao_por_cenario():
    assert "DNS não resolveu" in concluir({"ok": False}, [], False)[0]
    assert "internet está acessível" in concluir({"ok": True}, [], True)[0]
    assert "não de DNS" in concluir({"ok": True}, [], False)[0]
    exposta = concluir({"ok": True}, [{"porta": 3389, "servico": "RDP", "aberta": True}], True)
    assert any("RDP" in passo for passo in exposta)

def test_diagnosticar_portas_personalizadas():
    rel = diagnosticar("localhost", portas=[9], timeout=0.5)
    assert [p["porta"] for p in rel["portas"]] == [9]
