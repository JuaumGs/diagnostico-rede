# Diagnóstico de Rede para Suporte N1

Ferramenta de linha de comando, em Python puro (sem dependências), que automatiza as primeiras verificações de um chamado de "estou sem internet": informações do sistema, resolução DNS com tempo de resposta e teste das portas mais comuns (HTTP, HTTPS, DNS, RDP, SMB, SSH).

## Como usar

```bash
python diagnostico.py                  # relatório legível no terminal
python diagnostico.py --host 8.8.8.8   # testa um host específico
python diagnostico.py --portas 80,443,3389 --timeout 1.5  # só as portas que interessam
python diagnostico.py --latencia 5     # repete a conexão 5x: latência min/média/max
python diagnostico.py --json           # saída em JSON, para anexar ao chamado
```

O código de saída é `0` quando a internet responde e `1` quando há problema, o que permite usar a ferramenta em scripts de monitoramento.

Com `--latencia N` (1–20), ele repete a conexão TCP — na porta 443, ou na primeira porta de `--portas` — e resume **min/média/max em ms**, o **jitter** (variação média entre conexões seguidas) e a **perda percentual** de tentativas sem resposta, no terminal e no campo `latencia` do JSON: é o dado que separa "link lento" de "link oscilando/caindo" sem depender de uma conexão só. Média baixa com jitter alto, por exemplo, é o clássico "a reunião trava toda hora" mesmo com o teste de velocidade normal.

Ao final, o relatório traz uma **conclusão** com o próximo passo de suporte (ex.: DNS não resolveu × DNS ok mas HTTP/HTTPS sem resposta, o que aponta para firewall/proxy), pronta para colar no chamado — também no campo `conclusao` do JSON. Se SMB ou RDP estiverem abertos no host testado, ele avisa para confirmar se a exposição é esperada.

## Exemplo de saída

```
=== Diagnóstico de rede — 2026-12-21T13:50:00 ===
Computador : PC-SUPORTE (Windows 11, AMD64)
DNS        : www.google.com -> 142.250.79.36 (12.4 ms)
Porta 443   (HTTPS): aberta (38.1 ms)
Internet   : OK
Conclusão  : DNS e HTTP/HTTPS responderam: a internet está acessível; ...
```

## Testes

```bash
python -m pytest tests/
```

## Contexto

Projeto criado para demonstrar, na prática, o roteiro de troubleshooting que aplico em suporte técnico: isolar se o problema é DNS, conectividade ou serviço antes de escalar o chamado.

**Autor:** João Victor Guedes de Souza — Bacharel em Tecnologia da Informação (UNIVESP), suporte de TI em Osasco/SP.
