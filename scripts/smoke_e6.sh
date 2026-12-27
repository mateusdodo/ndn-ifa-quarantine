#!/usr/bin/env bash
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/sim" || exit 1
COMMIT=$(git rev-parse --short HEAD)
docker ps --format '{{.Names}}' | grep -qx ndn-ifa || { echo "ndn-ifa parado"; exit 1; }
run() { d=$1; shift; mkdir -p "$d"
  docker exec -w "/simulation/$d" -e LD_LIBRARY_PATH=/usr/local/lib ndn-ifa \
    /simulation/build/ifa-arms "$@" --commit="$COMMIT"; }
S=results/dev/e6smoke
for s in 1 2 3; do for k in 1 2; do
  run $S/c${k}_s$s --arm=6 --rho=2 --fcPeak=60 --topo=2 --qFrac=0.5 --confirm=$k --RngRun=$s
done; done
run $S/r0_s1 --arm=6 --rho=0 --fcPeak=60 --topo=2 --qFrac=0.5 --confirm=2 --RngRun=1
cd "$ROOT"
python3 - <<'PY'
import csv
def isr(d):
    sent = dl = 0
    for r in csv.DictReader(open(f'{d}/isr.csv')):
        if 10 <= int(r['sec']) < 25:
            sent += int(r['sent']); dl += int(r['recvDl'])
    return 100.0 * dl / sent
def meta(d):
    return dict(l.strip().split('=', 1) for l in open(f'{d}/meta.txt') if '=' in l)
g, e = 'sim/results/dev/gate', 'sim/results/dev/e6smoke'
avg = lambda base, name, ss=(1, 2, 3): sum(isr(f'{base}/{name}_s{s}') for s in ss) / len(ss)
a4, a6, a6l = avg(g, 'a4'), avg(g, 'a6'), avg(g, 'a6l')
print(f'referencias (topo=2, rho=2, 60 Hz, qFrac 0,5; gate, 3 sementes): A4 {a4:.1f} | A6 {a6:.1f} (CFP {a6-a4:+.1f}) | A6L {a6l:.1f} (CFP {a6l-a4:+.1f})')
for k in (1, 2):
    v = avg(e, f'c{k}')
    ms = [meta(f'{e}/c{k}_s{s}') for s in (1, 2, 3)]
    print(f'A6C confirm={k}: ISR {v:.1f} (CFP {v-a4:+.1f} p.p.) | atacante confirmado em {[m["detConf"] for m in ms]} | usuario liberado em {[m["detRel"] for m in ms]} | descartes confirmados {[m["confDrops"] for m in ms]}')
m = meta(f'{e}/r0_s1')
print(f'rho=0, confirm=2 (semente 1): ISR {isr(f"{e}/r0_s1"):.1f} | detRel {m["detRel"]} | detConf {m["detConf"]}')
PY
