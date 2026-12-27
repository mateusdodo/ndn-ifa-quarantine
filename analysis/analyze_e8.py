#!/usr/bin/env python3
"""Analise do E8 (P28 a P32), mesma regra de decisao do protocol-v1.
Uso (raiz do repo): python3 analysis/analyze_e8.py [--root sim/results/e8] [--out sim/results/analysis_e8]"""
import argparse, csv, os, sys
import numpy as np
import pandas as pd

from analyze import Analysis, K, ci_paired, holm, load, summary_table
from analyze_e6 import events


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='sim/results/e8')
    ap.add_argument('--matrix', default='docs/matrix_e8.csv')
    ap.add_argument('--out', default='sim/results/analysis_e8')
    a = ap.parse_args()
    df, missing = load(a.matrix, a.root)
    if missing:
        sys.exit(f'coleta incompleta: {len(missing)} execucoes sem done (ex.: {missing[:5]})')
    A = Analysis(df)

    def isr(**kw):
        return A.ser(K(**kw), 'isr')

    for pk in (20, 60):
        for n in (4, 8, 16, 32):
            cell = f'nAtk={n:02d}, pico {pk}'
            c = dict(rho=2, nAtk=n, pk=pk)
            a5 = isr(arm=5, qFrac=0.5, **c)
            A.paired('P28', '|ISR(A5D) - ISR(A5)| <= 3 p.p.', cell, isr(arm=5, action=2, **c), a5, (-3, 3), 'in')
            a5l = isr(arm=5, action=1, actFrac=0.05, **c)
            theta, d = {4: (5, 'le'), 32: (20, 'ge')}.get(n, (None, 'descritiva'))
            A.paired('P29', 'ISR(A5) - ISR(A5L 0,05): <= 5 (n=4), >= 20 (n=32)', cell, a5, a5l, theta, d)
            for r in (0.05, 0.1):
                x = isr(arm=2, rlFrac=r, **c).dropna().values
                lo, hi = ci_paired(x, f'P30|{cell}|{r}')
                A.add('P30', f'ISR(A2 rl={r:g}) <= 60%' if r == 0.05 else f'ISR(A2 rl={r:g}), descritivo', f'{cell}, rl={r:g}',
                      len(x), float(x.mean()), float(lo), float(hi), 60 if r == 0.05 else None, 'le' if r == 0.05 else 'descritiva')
    ev = {r['id']: events(os.path.join(a.root, r['id'])) for r in csv.DictReader(open(a.matrix)) if '--confirm=' in r['args']}
    ids = {(r.cfg, r.seed): r.id for r in df.itertuples()}
    for pk in (40, 60, 80):
        a4 = isr(arm=4, rho=2, pk=pk, qFrac=0.5)
        for rho in (0, 2):
            cell = f'rho={rho}, pico {pk}'
            a6 = isr(arm=6, rho=rho, pk=pk, qFrac=0.5)
            ref = a4 if rho == 2 else isr(arm=0, pk=pk)
            a6d = isr(arm=6, rho=rho, pk=pk, action=2)
            A.paired('P31a', 'CFP(A6D) <= -90 p.p. (controle de sanidade)', cell, a6d, ref, -90, 'le')
            A.paired('P31b', 'ISR(A6) - ISR(A6L 0,05) >= 20 p.p.', cell, a6,
                     isr(arm=6, rho=rho, pk=pk, action=1, actFrac=0.05), 20, 'ge')
            A.paired('CFP', 'CFP(A6), descritivo', cell, a6, ref, None, 'descritiva')
        for lab, kw in [('A6R', dict(qFrac=0.5)), ('A6RL', dict(action=1, actFrac=0.05)), ('A6RD', dict(action=2))]:
            cfg = K(arm=6, rho=0, pk=pk, confirm=1000000, **kw)
            rel = [ev[ids[(cfg, s)]]['user_rel'] for s in A.S[cfg].index]
            ok = sum(t <= 16 for t in rel)
            p = 100.0 * ok / len(rel)
            theta, d = {'A6R': (95, 'ge'), 'A6RD': (0, 'le')}.get(lab, (None, 'descritiva'))
            A.add('P32', f'% de execucoes com usuario liberado ate 16 s ({lab})', f'pico {pk}, {lab}', len(rel), p, p, p, theta, d,
                  note=f'{ok}/{len(rel)}')

    R = pd.DataFrame(A.rows)
    R['p_holm'] = np.nan
    for _, i in R.groupby('family').groups.items():
        p = R.loc[i, 'p_wilcoxon'].values.astype(float)
        ok = ~np.isnan(p)
        if ok.any():
            R.loc[i[ok], 'p_holm'] = holm(p[ok])
    R = R.sort_values(['family', 'cell'])
    os.makedirs(a.out, exist_ok=True)
    R.to_csv(os.path.join(a.out, 'hypotheses_e8.csv'), index=False, float_format='%.4f')
    summary_table(df).to_csv(os.path.join(a.out, 'summary_by_config.csv'), index=False, float_format='%.4f')
    print(R[['family', 'cell', 'estimativa', 'ic_lo', 'ic_hi', 'decisao']].to_string(index=False, float_format='%.2f'))
    print(f'\nsaidas em {a.out}/')


if __name__ == '__main__':
    main()
