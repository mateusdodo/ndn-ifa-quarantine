#!/usr/bin/env python3
"""Gera docs/matrix_e6.csv (extensao E6, pos-protocol-v1): 30 configuracoes x sementes 301-330 = 900 execucoes.
Uso (raiz do repo): python3 scripts/matrix_e6.py"""
import csv

SEEDS = range(301, 331)
PICOS = [40, 60, 80]


def cfg(label, **kw):
    kw.setdefault('topo', 2)
    return label, ' '.join(f'--{k}={v:g}' for k, v in sorted(kw.items()))


configs = []
for pk in PICOS:     # rho = 2
    c = dict(rho=2, fcPeak=pk)
    configs.append(cfg('A4', arm=4, qFrac=0.5, **c))
    configs.append(cfg('A6', arm=6, qFrac=0.5, **c))
    configs += [cfg('A6L', arm=6, action=1, actFrac=a, **c) for a in (0.25, 0.5, 1.0)]
    configs += [cfg('A6C', arm=6, qFrac=0.5, confirm=k, **c) for k in (1, 2)]
for pk in PICOS:     # rho = 0
    c = dict(rho=0, fcPeak=pk)
    configs.append(cfg('A0', arm=0, **c))
    configs.append(cfg('A6', arm=6, qFrac=0.5, **c))
    configs.append(cfg('A6C', arm=6, qFrac=0.5, confirm=2, **c))

assert len(configs) == 30 and len({a for _, a in configs}) == 30
with open('docs/matrix_e6.csv', 'w', newline='') as f:
    w = csv.writer(f, lineterminator='\n')
    w.writerow(['id', 'exps', 'labels', 'seed', 'args'])
    n = 0
    for label, args in configs:
        for s in SEEDS:
            n += 1
            w.writerow([f'r{n:05d}', 'E6', label, s, f'{args} --RngRun={s}'])
print(f'{len(configs)} configuracoes x {len(SEEDS)} sementes = {n} execucoes')
