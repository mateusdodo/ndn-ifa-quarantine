# Quarentena por Forwarding Hint contra IFA em NDN

Código, protocolo e resultados de uma avaliação, por simulação (ndnSIM 2.8), de uma reação a *Interest Flooding Attacks* (IFA): o roteador desvia os *Interests* de interfaces suspeitas para um nó de quarentena com réplica do conteúdo, usando *Forwarding Hint*, sem alterar a FIB. Trabalho de TCC (UFC Quixadá).

```mermaid
flowchart LR
    U[Usuário] --> R1
    A[Atacante] --> R1
    R1 -- "interface normal" --> R2 --> P[Produtor]
    R1 -. "suspeita: Forwarding Hint" .-> R2
    R2 -.-> Q["Quarentena (réplica)"]
```

*Topologia 2. Na topologia 1 não há R2: R1 liga-se diretamente ao produtor e à quarentena.*

## Sumário
[Resultados](#resultados) · [Estrutura](#estrutura) · [Reprodução](#reprodução) · [Limitações](#limitações)

## Resultados

| Bloco | O que testa | Execuções | Sementes | Tag |
|---|---|---|---|---|
| Confirmação (E1 a E3, E5) | desviar, limitar e não reagir | 11.670 | 101 a 130 | `protocol-v1` |
| E4 | sobrecusto do desvio | 45 | 201 a 205 | `protocol-v1` |
| E6 | a quarentena confirma o atacante e libera o usuário | 900 | 301 a 330 | `protocol-e6` |
| E8 | controle: descarte e limite apertado | 2.220 | 401 a 430 | `protocol-e8` |

Principais achados (diferenças em pontos percentuais da taxa de satisfação de *Interests*):

- O desvio acionado pelo detector recupera a disponibilidade sob ataque (+48,5 sobre não reagir).
- No ataque distribuído, supera os limites de taxa de 0,25 a 1,0·C, mas **o descarte com o mesmo detector empata** com o desvio.
- Com um usuário marcado por engano e um atacante na mesma quarentena, o desvio com *hint* custa mais que um limitador bem calibrado. A hipótese contrária foi refutada em geral (H6).
- O *hint* é necessário quando a quarentena está a dois saltos.
- Com marcas injetadas, confirmar na quarentena reduz o custo do falso positivo (E6), e o usuário é liberado. Com descarte, não é.

Predições, limiares, decisões e desvios: [`docs/PROTOCOL.md`](docs/PROTOCOL.md). Tabelas: [`docs/resultados/`](docs/resultados/).

## Estrutura

| Caminho | Conteúdo |
|---|---|
| `sim/scenarios/` | cenários. `ifa-arms.cpp` é o dos experimentos; `ifa-base.cpp` e `ifa-hint-test.cpp` são de validação; `cenario-cifa.cpp` é do piloto |
| `sim/extensions/` | estratégia de quarentena (`quarantine-strategy.*`) e detector (`rf-*.hpp`); os arquivos `greetings` e `mylog` vêm do modelo do minicurso |
| `sim/waf`, `sim/wscript`, `sim/start-docker.sh` | compilação e contêiner |
| `ml/` | extração de atributos, treino, ablação, exportação do modelo para C++ e dados de desenvolvimento |
| `analysis/` | análise estatística (`analyze*.py`), sobrecusto, validação e reprodutibilidade |
| `scripts/` | matrizes (`matrix*.py`), executores (`run_*`) e verificações de desenvolvimento |
| `docs/matrix_*.csv` | uma linha por execução de cada coleta |
| `docs/manifest_*.sha256` | SHA-256 das saídas brutas |
| `docs/resultados/` | tabelas finais: confirmação e E4 na raiz, `e6/` e `e8/` |
| `docs/ambiente/`, `docs/env-v2.txt` | ambiente, commit e binário de cada coleta |
| `legacy/pilot-v0/` | piloto preservado. **Não é reprodutível e não deve ser citado como evidência** |

Os scripts `patch_*.py` registram como o código foi alterado em cada etapa e não precisam ser executados de novo.

## Reprodução

Requisitos: Linux, Docker, Python 3 e as dependências de `requirements.txt`. A imagem `emrevoid/ndnsim:2.8` (de terceiros) é fixada por digest em `docs/env-v2.txt`.

Cada coleta deve ser reproduzida **na sua tag**, porque o código do simulador mudou depois de `protocol-v1`.

```sh
pip install -r requirements.txt
git checkout protocol-v1          # ou protocol-e6, protocol-e8

cd sim
IMAGE="emrevoid/ndnsim@sha256:61bb5ecebcd828bc57422522f9e26f5f036ad8e03f2f61298c7790d01dcda199" bash start-docker.sh
docker exec -w /simulation ndn-ifa ./waf configure
docker exec -w /simulation ndn-ifa ./waf build
cd ..
```

| Tag | Coleta | Análise |
|---|---|---|
| `protocol-v1` | `python3 scripts/run_matrix.py confirm` | `python3 analysis/analyze.py` |
| commit `6582a05` | `bash scripts/run_e4.sh` | `python3 analysis/overhead_e4.py` |
| `protocol-e6` | `python3 scripts/run_e6.py run` | `python3 analysis/analyze_e6.py` |
| `protocol-e8` | `python3 scripts/run_e8.py run` | `python3 analysis/analyze_e8.py` |

O script final do E4 é posterior à tag `protocol-v1`, por isso é indicado o commit.

Os dados brutos não são versionados (mais de 1 GB). Os manifestos permitem conferir uma nova coleta.

## Limitações

Topologias pequenas, produtor sintético, atacante que nunca recebe resposta (o que facilita a detecção), falsos positivos injetados nos cenários A6 e comparação apenas com implementações próprias de limite e descarte.

## Créditos

O sistema de compilação (`sim/waf`, `sim/wscript`, `sim/.waf-tools`) e o modelo de extensões vêm do minicurso SBRC 2021 (`insert-lab/mc-ndn-sbrc2021`).
