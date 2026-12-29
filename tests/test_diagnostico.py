import socket, sys, threading
sys.path.insert(0, "..")
from diagnostico import (concluir, diagnosticar, medir_latencia, parse_portas,
                         resolver_dns, testar_porta)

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

def _servidor_local():
    servidor = socket.socket(); servidor.bind(("127.0.0.1", 0)); servidor.listen(20)
    def aceitar():
        while True:
            try: conexao, _ = servidor.accept()
            except OSError: return
            conexao.close()
    threading.Thread(target=aceitar, daemon=True).start()
    return servidor, servidor.getsockname()[1]

def test_medir_latencia_resume_tentativas():
    servidor, porta = _servidor_local()
    try:
        lat = medir_latencia("127.0.0.1", porta, tentativas=4, timeout=1.0)
        assert lat["sucessos"] == 4 and lat["tentativas"] == 4
        assert lat["min_ms"] <= lat["media_ms"] <= lat["max_ms"]
        rel = diagnosticar("127.0.0.1", portas=[porta], timeout=1.0, latencia=3)
        assert rel["latencia"]["porta"] == porta and rel["latencia"]["sucessos"] == 3
    finally:
        servidor.close()
    fechada = medir_latencia("127.0.0.1", porta, tentativas=2, timeout=0.3)
    assert fechada["sucessos"] == 0 and fechada["media_ms"] is None
    assert fechada["perda_percentual"] == 100.0 and fechada["jitter_ms"] is None

def test_latencia_jitter_e_perda():
    from unittest.mock import patch
    respostas = iter([
        {"aberta": True, "ms": 10.0},
        {"aberta": True, "ms": 20.0},
        {"aberta": False},
        {"aberta": True, "ms": 40.0},
    ])
    with patch("diagnostico.testar_porta", side_effect=lambda *a, **k: next(respostas)):
        lat = medir_latencia("host", 443, tentativas=4)
    assert lat["sucessos"] == 3 and lat["perda_percentual"] == 25.0
    # (|20-10| + |40-20|) / 2 = 15 ms de variação média entre conexões
    assert lat["jitter_ms"] == 15.0
    with patch("diagnostico.testar_porta", return_value={"aberta": True, "ms": 12.0}):
        unica = medir_latencia("host", 443, tentativas=1)
    assert unica["jitter_ms"] is None and unica["perda_percentual"] == 0.0
    for invalido in (0, 21):
        try:
            medir_latencia("127.0.0.1", 443, tentativas=invalido)
            raise AssertionError(f"deveria rejeitar {invalido}")
        except ValueError:
            pass
