#!/usr/bin/env python3
"""Gera docs/matrix_e8.csv (extensao E8, controle: descarte e limite apertado): 74 configuracoes x sementes 401-430.
Uso (raiz do repo): python3 scripts/matrix_e8.py"""
import csv

SEEDS = range(401, 431)


def cfg(label, pk=20, **kw):
    if pk > 20:
        kw['fcPeak'] = pk
    if kw['arm'] == 5:
        kw.update(kWin=1, tMin=5)
    return label, ' '.join(f'--{k}={v}' for k, v in sorted(kw.items()))


configs = []
for pk in (20, 60):     # ataque distribuido
    configs.append(cfg('A0', pk, arm=0))
    for n in (4, 8, 16, 32):
        c = dict(rho=2, nAtk=n)
        configs.append(cfg('A5', pk, arm=5, qFrac=0.5, **c))
        configs.append(cfg('A5D', pk, arm=5, action=2, **c))
        configs.append(cfg('A5L', pk, arm=5, action=1, actFrac=0.05, **c))
        configs += [cfg('A2', pk, arm=2, rlFrac=r, **c) for r in (0.05, 0.1)]
for pk in (40, 60, 80):     # falso positivo injetado
    if pk != 60:     # o A0 de pico 60 ja entrou no bloco distribuido
        configs.append(cfg('A0', pk, arm=0))
    configs.append(cfg('A4', pk, arm=4, rho=2, qFrac=0.5))
    for rho in (0, 2):
        configs.append(cfg('A6', pk, arm=6, rho=rho, qFrac=0.5))
        configs.append(cfg('A6D', pk, arm=6, rho=rho, action=2))
        configs.append(cfg('A6L', pk, arm=6, rho=rho, action=1, actFrac=0.05))
    # reversibilidade: a marca passa pelo detector, que pode liberar (confirm inalcancavel = nunca confirma)
    r = dict(arm=6, rho=0, confirm=1000000)
    configs.append(cfg('A6R', pk, qFrac=0.5, **r))
    configs.append(cfg('A6RL', pk, action=1, actFrac=0.05, **r))
    configs.append(cfg('A6RD', pk, action=2, **r))

assert len(configs) == len({a for _, a in configs}) == 74
with open('docs/matrix_e8.csv', 'w', newline='') as f:
    w = csv.writer(f, lineterminator='\n')
    w.writerow(['id', 'exps', 'labels', 'seed', 'args'])
    n = 0
    for label, args in configs:
        for s in SEEDS:
            n += 1
            w.writerow([f'r{n:05d}', 'E8', label, s, f'{args} --RngRun={s}'])
print(f'{len(configs)} configuracoes x {len(SEEDS)} sementes = {n} execucoes')
