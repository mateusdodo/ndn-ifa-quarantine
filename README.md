# ndn-symlink-ifa-defense

Avaliação, por simulação (ndnSIM 2.8), de uma reação a *Interest Flooding Attacks* (IFA) em NDN que desvia os Interests de faces suspeitas para um nó de quarentena com réplica, por *Forwarding Hint*, a partir da decisão de um detector *Random Forest*. Trabalho de TCC (UFC Quixadá).

O nome do repositório vem do piloto. A proposta atual não usa links simbólicos.

## Status
Coleta encerrada em 27/12/2026. Resultados em `docs/resultados/`, predições e decisões em `docs/PROTOCOL.md`.

| Bloco | Tag | Sementes |
|---|---|---|
| Confirmação (E1 a E3, E5) | `protocol-v1` | 101 a 130 |
| Sobrecusto (E4) | `protocol-v1` | 201 a 205 |
| Extensão: confirmação e liberação na quarentena (E6) | `protocol-e6` | 301 a 330 |
| Controle: descarte e limite apertado (E8) | `protocol-e8` | 401 a 430 |

## Resumo dos achados
- O detector com desvio recupera a disponibilidade sob ataque e funciona no ataque distribuído, onde os limites de taxa de 0,25 a 1,0·C não atuam. O descarte com o mesmo detector recupera igualmente.
- Com um falso positivo e o atacante na mesma quarentena, o desvio com *hint* custa mais que um limitador bem calibrado. A hipótese de que custaria menos foi refutada em geral.
- O *hint* é necessário quando a quarentena está a dois saltos.
- Na quarentena, confirmar o atacante e liberar o usuário reduz esse custo (E6, com marcas injetadas).
- Com desvio o usuário marcado por engano é liberado; com descarte, não.

## Limitações
Topologias pequenas, produtor sintético, atacante que nunca recebe resposta, comparação apenas com implementações próprias de limite e descarte.

## Piloto
`legacy/pilot-v0/` e a tag `pilot-v0` **não são reprodutíveis e não devem ser citados como evidência**. Mantidos por transparência.

## Ambiente
Imagem `emrevoid/ndnsim:2.8` (terceiros), fixada por digest em `docs/env-v2.txt`.

## Créditos
O sistema de build (`sim/waf`, `sim/wscript`, `sim/.waf-tools`) vem do minicurso SBRC 2021 (`insert-lab/mc-ndn-sbrc2021`); veja a licença original.
