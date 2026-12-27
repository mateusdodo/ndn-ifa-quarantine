#!/usr/bin/env python3
"""Analise do E6 (predicoes P22 a P27 do PROTOCOL.md), com a mesma regra de decisao do protocol-v1.
Uso (raiz do repo): python3 analysis/analyze_e6.py [--root sim/results/e6] [--out sim/results/analysis_e6]
Recusa analisar uma coleta incompleta."""
import argparse, csv, os, sys
import numpy as np
import pandas as pd

from analyze import Analysis, K, holm, load, summary_table

PICOS = (40, 60, 80)


def times(txt):
    return {} if txt == 'none' else {int(a): float(b) for a, b in (x.split(':') for x in txt.split(';'))}


def events(d):
    """instantes de confirmacao e liberacao de uma execucao A6C"""
    meta = dict(l.strip().split('=', 1) for l in open(os.path.join(d, 'meta.txt')) if '=' in l)
    att = {int(x) for x in meta['attFaces'].split(';')}
    user = {int(x) for x in pd.read_csv(os.path.join(d, 'detector.csv')).face.unique()} - att
    conf, rel = times(meta['detConf']), times(meta['detRel'])
    assert len(user) == 1, f'{d}: esperada 1 face de usuario, achadas {user}'
    u = user.pop()
    return dict(att_conf=max((conf.get(f, np.inf) for f in att)), user_rel=rel.get(u, np.inf), user_conf=u in conf)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='sim/results/e6')
    ap.add_argument('--matrix', default='docs/matrix_e6.csv')
    ap.add_argument('--out', default='sim/results/analysis_e6')
    a = ap.parse_args()
    df, missing = load(a.matrix, a.root)
    if missing:
        sys.exit(f'coleta incompleta: {len(missing)} execucoes sem done (ex.: {missing[:5]})')
    A = Analysis(df)
    ev = {}
    for r in csv.DictReader(open(a.matrix)):
        if '--confirm=' in r['args']:
            ev[r['id']] = events(os.path.join(a.root, r['id']))
    idx = {(r.cfg, r.seed): r.id for r in df.itertuples()}

    def isr(**kw):
        return A.ser(K(topo=2, **kw), 'isr')

    for pk in PICOS:
        a4 = isr(arm=4, rho=2, pk=pk, qFrac=0.5)
        a6 = isr(arm=6, rho=2, pk=pk, qFrac=0.5)
        a6l = isr(arm=6, rho=2, pk=pk, action=1, actFrac=0.5)
        for k in (1, 2):
            cell = f'rho=2, pico {pk}, confirm={k}'
            c = isr(arm=6, rho=2, pk=pk, qFrac=0.5, confirm=k)
            A.paired('P22', 'CFP(A6C) >= -4 p.p.', cell, c, a4, -4, 'ge')
            if pk >= 60:
                A.paired('P23', 'ISR(A6C) - ISR(A6) >= 5 p.p.', cell, c, a6, 5, 'ge')
            A.paired('P24', '|ISR(A6C) - ISR(A6L 0,5)| <= 3 p.p.', cell, c, a6l, (-3, 3), 'in')
            cfg = K(topo=2, arm=6, rho=2, pk=pk, qFrac=0.5, confirm=k)
            e = [ev[idx[(cfg, s)]] for s in A.S[cfg].index]
            for fam, hyp, ok in [('P25', 'atacante confirmado ate 11 + confirm s em >= 95%', [x['att_conf'] <= 11 + k for x in e]),
                                 ('P26', 'usuario liberado ate 16 s em >= 95%', [x['user_rel'] <= 16 for x in e])]:
                p = 100.0 * np.mean(ok)
                A.add(fam, hyp, cell, len(ok), p, p, p, 95, 'ge', note=f'{sum(ok)}/{len(ok)}')
            fc = sum(x['user_conf'] for x in e)
            A.add('seguranca', 'usuario confirmado como atacante (descritivo)', cell, len(e), float(fc), float(fc), float(fc), '', '-')
        cell = f'rho=0, pico {pk}, confirm=2'
        A.paired('P27', '|CFP(A6C)| <= 1 p.p. (contra A0)', cell, isr(arm=6, rho=0, pk=pk, qFrac=0.5, confirm=2),
                 isr(arm=0, rho=0, pk=pk), (-1, 1), 'in')

    R = pd.DataFrame(A.rows)
    R['p_holm'] = np.nan
    for _, i in R.groupby('family').groups.items():
        p = R.loc[i, 'p_wilcoxon'].values.astype(float)
        if (~np.isnan(p)).all():
            R.loc[i, 'p_holm'] = holm(p)
    R = R.sort_values(['family', 'cell'])
    os.makedirs(a.out, exist_ok=True)
    R.to_csv(os.path.join(a.out, 'hypotheses_e6.csv'), index=False, float_format='%.4f')
    summary_table(df).to_csv(os.path.join(a.out, 'summary_by_config.csv'), index=False, float_format='%.4f')
    print(R[['family', 'cell', 'n', 'estimativa', 'ic_lo', 'ic_hi', 'decisao']].to_string(index=False, float_format='%.2f'))
    print(f'\nsaidas em {a.out}/')


if __name__ == '__main__':
    main()
