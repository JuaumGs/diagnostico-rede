# Diagnóstico de Rede para Suporte N1

Ferramenta de linha de comando, em Python puro (sem dependências), que automatiza as primeiras verificações de um chamado de "estou sem internet": informações do sistema, resolução DNS com tempo de resposta e teste das portas mais comuns (HTTP, HTTPS, DNS, RDP, SMB, SSH).

## Como usar

```bash
python diagnostico.py                  # relatório legível no terminal
python diagnostico.py --host 8.8.8.8   # testa um host específico
python diagnostico.py --json           # saída em JSON, para anexar ao chamado
```

O código de saída é `0` quando a internet responde e `1` quando há problema, o que permite usar a ferramenta em scripts de monitoramento.

## Exemplo de saída

```
=== Diagnóstico de rede — 2026-12-21T13:50:00 ===
Computador : PC-SUPORTE (Windows 11, AMD64)
DNS        : www.google.com -> 142.250.79.36 (12.4 ms)
Porta 443   (HTTPS): aberta (38.1 ms)
Internet   : OK
```

## Testes

```bash
python -m pytest tests/
```

## Contexto

Projeto criado para demonstrar, na prática, o roteiro de troubleshooting que aplico em suporte técnico: isolar se o problema é DNS, conectividade ou serviço antes de escalar o chamado.

**Autor:** João Victor Guedes de Souza — Bacharel em Tecnologia da Informação (UNIVESP), suporte de TI em Osasco/SP.
