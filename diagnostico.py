#!/usr/bin/env python3
"""Diagnóstico rápido de rede e sistema para suporte técnico N1.

Sem dependências externas (só biblioteca padrão do Python 3).
Uso:
    python diagnostico.py                 # relatório completo
    python diagnostico.py --host 8.8.8.8  # testa um host específico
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

def diagnosticar(host="www.google.com"):
    dns = resolver_dns(host)
    portas = [testar_porta(host, p) for p in PORTAS_COMUNS] if dns["ok"] else []
    return {
        "gerado_em": datetime.now().isoformat(timespec="seconds"),
        "sistema": info_sistema(),
        "dns": dns,
        "portas": portas,
        "internet_ok": dns["ok"] and any(p["aberta"] for p in portas if p["porta"] in (80, 443)),
    }

def imprimir(rel):
    s = rel["sistema"]
    print(f"=== Diagnóstico de rede — {rel['gerado_em']} ===")
    print(f"Computador : {s['hostname']} ({s['sistema']}, {s['arquitetura']})")
    d = rel["dns"]
    print(f"DNS        : {d['host']} -> {d.get('ip', 'FALHOU')} ({d.get('ms', '-')} ms)")
    for p in rel["portas"]:
        estado = f"aberta ({p['ms']} ms)" if p["aberta"] else "fechada/sem resposta"
        print(f"Porta {p['porta']:<5} ({p['servico']:<5}): {estado}")
    print("Internet   :", "OK" if rel["internet_ok"] else "PROBLEMA DETECTADO")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="www.google.com")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    relatorio = diagnosticar(args.host)
    print(json.dumps(relatorio, indent=2, ensure_ascii=False)) if args.json else imprimir(relatorio)
    sys.exit(0 if relatorio["internet_ok"] else 1)
