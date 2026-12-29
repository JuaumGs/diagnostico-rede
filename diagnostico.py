#!/usr/bin/env python3
"""Diagnóstico rápido de rede e sistema para suporte técnico N1.

Sem dependências externas (só biblioteca padrão do Python 3).
Uso:
    python diagnostico.py                 # relatório completo
    python diagnostico.py --host 8.8.8.8  # testa um host específico
    python diagnostico.py --portas 80,443,3389 --timeout 1.5
    python diagnostico.py --latencia 5    # 5 conexões p/ medir latência (min/média/max)
    python diagnostico.py --json          # saída em JSON
"""
import argparse, json, platform, socket, sys, time
from datetime import datetime

PORTAS_COMUNS = {80: "HTTP", 443: "HTTPS", 53: "DNS", 3389: "RDP", 445: "SMB", 22: "SSH"}

def info_sistema():
    return {
        "hostname": socket.gethostname(),
        "sistema": f"{platform.system()} {platform.release()}",
        "arquitetura": platform.machine(),
        "python": platform.python_version(),
    }

def resolver_dns(host):
    inicio = time.time()
    try:
        ip = socket.gethostbyname(host)
        return {"host": host, "ip": ip, "ok": True, "ms": round((time.time() - inicio) * 1000, 1)}
    except socket.gaierror as erro:
        return {"host": host, "ok": False, "erro": str(erro)}

def testar_porta(host, porta, timeout=2.0):
    inicio = time.time()
    try:
        with socket.create_connection((host, porta), timeout=timeout):
            return {"porta": porta, "servico": PORTAS_COMUNS.get(porta, "?"),
                    "aberta": True, "ms": round((time.time() - inicio) * 1000, 1)}
    except OSError:
        return {"porta": porta, "servico": PORTAS_COMUNS.get(porta, "?"), "aberta": False}

def medir_latencia(host, porta=443, tentativas=5, timeout=2.0):
    """Repete a conexão TCP e resume a latência (min/média/max), estilo ping.

    Uma conexão só pode ser sorte; a média e o máximo mostram se o link está
    estável ou oscilando — dado que ajuda a separar 'lento' de 'caindo'.
    """
    if not 1 <= tentativas <= 20:
        raise ValueError("tentativas de latência deve ser entre 1 e 20")
    tempos = []
    for _ in range(tentativas):
        resultado = testar_porta(host, porta, timeout=timeout)
        if resultado["aberta"]:
            tempos.append(resultado["ms"])
    # Jitter: variação média entre conexões seguidas. Média baixa com jitter
    # alto é o clássico "funciona, mas trava toda hora" de reunião/chamada.
    variacoes = [abs(atual - anterior) for anterior, atual in zip(tempos, tempos[1:])]
    return {
        "porta": porta,
        "servico": PORTAS_COMUNS.get(porta, "?"),
        "tentativas": tentativas,
        "sucessos": len(tempos),
        "perda_percentual": round((tentativas - len(tempos)) / tentativas * 100, 1),
        "min_ms": min(tempos) if tempos else None,
        "media_ms": round(sum(tempos) / len(tempos), 1) if tempos else None,
        "max_ms": max(tempos) if tempos else None,
        "jitter_ms": round(sum(variacoes) / len(variacoes), 1) if variacoes else None,
    }

def parse_portas(texto):
    """Converte '80,443,3389' em [80, 443, 3389], sem repetir e na ordem dada."""
    portas = []
    for parte in texto.split(","):
        parte = parte.strip()
        if not parte:
            continue
        try:
            porta = int(parte)
        except ValueError:
            raise ValueError(f"porta inválida: {parte!r} (use números separados por vírgula)")
        if not 1 <= porta <= 65535:
            raise ValueError(f"porta fora do intervalo 1-65535: {porta}")
        if porta not in portas:
            portas.append(porta)
    if not portas:
        raise ValueError("informe pelo menos uma porta, ex.: --portas 80,443")
    return portas

def concluir(dns, portas, internet_ok):
    """Traduz o resultado em próximos passos de suporte, para colar no chamado."""
    if not dns["ok"]:
        return ["DNS não resolveu o host: verificar conexão local, gateway e o servidor DNS configurado antes de escalar."]
    if internet_ok:
        passos = ["DNS e HTTP/HTTPS responderam: a internet está acessível; se o usuário segue sem navegar, olhar proxy, navegador e antivírus/firewall local."]
    else:
        passos = ["DNS resolveu, mas HTTP/HTTPS não responderam: suspeitar de firewall, proxy ou link de saída, não de DNS."]
    expostas = [p["servico"] for p in portas if p["aberta"] and p["porta"] in (445, 3389)]
    if expostas:
        passos.append(f"Atenção: {' e '.join(expostas)} aberta(s) no host testado — confirmar se essa exposição é esperada.")
    return passos

def diagnosticar(host="www.google.com", portas=None, timeout=2.0, latencia=0):
    dns = resolver_dns(host)
    alvo = list(PORTAS_COMUNS) if portas is None else portas
    resultado_portas = [testar_porta(host, p, timeout=timeout) for p in alvo] if dns["ok"] else []
    internet_ok = dns["ok"] and any(p["aberta"] for p in resultado_portas if p["porta"] in (80, 443))
    relatorio = {
        "gerado_em": datetime.now().isoformat(timespec="seconds"),
        "sistema": info_sistema(),
        "dns": dns,
        "portas": resultado_portas,
        "internet_ok": internet_ok,
        "conclusao": concluir(dns, resultado_portas, internet_ok),
    }
    if latencia:
        # Mede na 443 quando ela está no alvo; senão, na primeira porta pedida.
        porta_latencia = 443 if 443 in alvo else alvo[0]
        relatorio["latencia"] = (medir_latencia(host, porta_latencia, latencia, timeout)
                                 if dns["ok"] else
                                 {"porta": porta_latencia, "tentativas": latencia, "sucessos": 0,
                                  "perda_percentual": 100.0,
                                  "min_ms": None, "media_ms": None, "max_ms": None,
                                  "jitter_ms": None})
    return relatorio

def imprimir(rel):
    s = rel["sistema"]
    print(f"=== Diagnóstico de rede — {rel['gerado_em']} ===")
    print(f"Computador : {s['hostname']} ({s['sistema']}, {s['arquitetura']})")
    d = rel["dns"]
    print(f"DNS        : {d['host']} -> {d.get('ip', 'FALHOU')} ({d.get('ms', '-')} ms)")
    for p in rel["portas"]:
        estado = f"aberta ({p['ms']} ms)" if p["aberta"] else "fechada/sem resposta"
        print(f"Porta {p['porta']:<5} ({p['servico']:<5}): {estado}")
    if rel.get("latencia"):
        lat = rel["latencia"]
        if lat["sucessos"]:
            jitter = f" / jitter {lat['jitter_ms']} ms" if lat.get("jitter_ms") is not None else ""
            print(f"Latência   : porta {lat['porta']} min {lat['min_ms']} ms / média {lat['media_ms']} ms / "
                  f"max {lat['max_ms']} ms{jitter} ({lat['sucessos']}/{lat['tentativas']} conexões, "
                  f"perda de {lat['perda_percentual']}%)")
        else:
            print(f"Latência   : nenhuma das {lat['tentativas']} conexões na porta {lat['porta']} respondeu")
    print("Internet   :", "OK" if rel["internet_ok"] else "PROBLEMA DETECTADO")
    for passo in rel.get("conclusao", []):
        print("Conclusão  :", passo)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="www.google.com")
    parser.add_argument("--portas", help="portas a testar, separadas por vírgula (padrão: as mais comuns)")
    parser.add_argument("--timeout", type=float, default=2.0, help="timeout por porta, em segundos (padrão: 2)")
    parser.add_argument("--latencia", type=int, default=0,
                        help="repete a conexão N vezes (1-20) e mostra latência min/média/max")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        portas = parse_portas(args.portas) if args.portas else None
    except ValueError as erro:
        parser.error(str(erro))
    if args.timeout <= 0:
        parser.error("--timeout precisa ser maior que zero")
    if not 0 <= args.latencia <= 20:
        parser.error("--latencia deve ser entre 1 e 20 (ou omitida)")
    relatorio = diagnosticar(args.host, portas=portas, timeout=args.timeout, latencia=args.latencia)
    print(json.dumps(relatorio, indent=2, ensure_ascii=False)) if args.json else imprimir(relatorio)
    sys.exit(0 if relatorio["internet_ok"] else 1)
