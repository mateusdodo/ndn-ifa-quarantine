#!/usr/bin/env python3
"""Executa docs/matrix_e8.csv no conteiner ndn-ifa.
  bench : as 30 configuracoes com UMA semente de desenvolvimento (1), em sim/results/dev/e8bench
  run   : as 2220 execucoes (sementes 401-430), em sim/results/e8; exige arvore limpa, tag protocol-e8 e nenhum
          codigo, modelo, matriz ou analise alterado desde a tag. Ao final sem falhas, grava docs/manifest_e8.sha256.
Retomavel (execucoes com `done` sao puladas). Uso (raiz do repo): python3 scripts/run_e8.py bench|run [-j 5]"""
import argparse, collections, concurrent.futures as cf, csv, os, sys, time

from run_matrix import ROOT, SIM, die, git, guards, run_one, sha256

MATRIX = os.path.join(ROOT, 'docs', 'matrix_e8.csv')
FROZEN = ['sim', 'ml', 'docs/matrix_e8.csv', 'scripts/matrix_e8.py', 'scripts/run_e8.py', 'scripts/run_matrix.py',
          'analysis/analyze.py', 'analysis/analyze_e8.py', 'analysis/analyze_e6.py']
MANIFEST = 'docs/manifest_e8.sha256'


def guards_e8():
    dirty = [l for l in git('status', '--porcelain').stdout.splitlines() if not l.endswith(MANIFEST)]
    if dirty:
        die('arvore com modificacoes nao registradas; faca commit antes:\n' + '\n'.join(dirty))
    if not git('tag', '--list', 'protocol-e8').stdout.strip():
        die('tag protocol-e8 inexistente')
    if git('merge-base', '--is-ancestor', 'protocol-e8', 'HEAD').returncode != 0:
        die('HEAD nao descende de protocol-e8')
    if git('diff', '--quiet', 'protocol-e8', 'HEAD', '--', *FROZEN).returncode != 0:
        die('codigo, modelo, matriz ou analise mudaram desde a tag protocol-e8')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', choices=['bench', 'run'])
    ap.add_argument('-j', type=int, default=5)
    a = ap.parse_args()
    guards('bench')     # so confere o conteiner
    rows = list(csv.DictReader(open(MATRIX)))
    if a.mode == 'run':
        guards_e8()
        base, seed = 'results/e8', None
    else:
        rows = [r for r in rows if r['seed'] == rows[0]['seed']]
        base, seed = 'results/dev/e8bench', 1
    binp = os.path.join(SIM, 'build', 'ifa-arms')
    if not os.path.exists(binp):
        die('binario sim/build/ifa-arms ausente')
    commit = git('rev-parse', 'HEAD').stdout.strip()
    os.makedirs(os.path.join(SIM, base), exist_ok=True)
    env = [f'commit={commit}', f'modo={a.mode}', f'j={a.j}', f'matriz_sha256={sha256(MATRIX)}',
           f'binario_sha256={sha256(binp)}', 'inicio=' + time.strftime('%Y-%m-%d %H:%M:%S')]
    open(os.path.join(SIM, base, '_env.txt'), 'a').write('\n'.join(env) + '\n\n')

    t0, stat, fails = time.time(), collections.Counter(), []
    with cf.ThreadPoolExecutor(max_workers=a.j) as ex:
        futs = [ex.submit(run_one, r, f"{base}/{r['id']}", commit, seed) for r in rows]
        for n, fu in enumerate(cf.as_completed(futs), 1):
            r, st, _ = fu.result()
            # run_one so exige detector.csv no A5; o A6C tambem precisa dele
            d = os.path.join(SIM, base, r['id'])
            if st != 'FAIL' and '--confirm=' in r['args'] and not os.path.exists(os.path.join(d, 'detector.csv')):
                os.remove(os.path.join(d, 'done'))
                st = 'FAIL'
            stat[st] += 1
            if st == 'FAIL':
                fails.append(r['id'])
            if n % 50 == 0 or n == len(futs):
                print(f'[{n}/{len(futs)}] {(time.time() - t0) / 60:.1f} min; ok={stat["ok"]} skip={stat["skip"]} FAIL={stat["FAIL"]}', flush=True)
    if fails:
        print('FALHAS (veja stderr.txt em cada pasta):', ' '.join(fails[:30]))
        sys.exit(2)
    if a.mode == 'run':
        with open(os.path.join(ROOT, MANIFEST), 'w') as f:
            for r in rows:
                for name in ('isr.csv', 'faces.csv', 'detector.csv'):
                    p = os.path.join(SIM, base, r['id'], name)
                    if os.path.exists(p):
                        f.write(f"{sha256(p)}  e8/{r['id']}/{name}\n")
        print('manifesto gravado em', MANIFEST)


if __name__ == '__main__':
    main()
