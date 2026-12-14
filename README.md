# MLFQ_with_Priority_Boost

Simulação de escalonamento Multi-Fila (MLFQ - *Multi-Level Feedback Queue*) com e sem Prevenção de *Starvation* (*Priority Boost*), desenvolvida para a disciplina de Sistemas Operacionais (IFCE — Campus Maracanaú).

## Arquivos

- `mlfq_sim.py`: simulador MLFQ em Python puro com visualização no terminal (modo comparativo e modo animado tick a tick).
- `gerar_graficos.py`: gera gráficos comparativos (escalabilidade, *trade-off*, trocas de contexto e Gantt) em `graficos/`.

## Como Executar

### 1. Simulador no terminal (Python 3, sem dependências externas)
```bash
python mlfq_sim.py
```
Ao iniciar, escolha:
- `1`: executa a comparação completa (**4, 6 e 10 processos** × **`S = 0, 4, 12, 18`**).
- `2`: executa a animação ao vivo tick a tick para a quantidade de processos informada.

### 2. Geração dos gráficos (opcional)
```bash
pip install matplotlib
python gerar_graficos.py
```
As imagens PNG (300 dpi) são salvas na pasta `graficos/`.

## Exemplo de Entrada

Configuração padrão usada em `mlfq_sim.py`:
- **Filas e *quantums*:** 3 níveis — `Q0 = 2`, `Q1 = 4`, `Q2 = 8`.
- **Períodos de *Priority Boost*:** `S = 0` (desativado), `4`, `12` e `18` ticks.
- **Carga de processos (`gerar_carga(N)` para `N = 4, 6, 10`):**
  - `P1_Longo`: chegada `t = 0`, *burst* `16` ticks.
  - `P2_Curto` a `PN_Curto`: *burst* `4` ticks, chegando a cada `4` ticks a partir de `t = 2` (ex.: para `N = 6`, chegadas em `2, 6, 10, 14, 18`).

## Exemplo de Saída

Saída do modo `[1]` no terminal (trecho para 6 e 10 processos):

```text
======================================================================================
 COMPARACAO FINAL — 6 PROCESSOS (DIFERENTES VALORES DE S)
======================================================================================
Cenario                   Resp.Med  Turn.Med   Esp.Med   MaxParado   CtxSw   Boosts
--------------------------------------------------------------------------------------
Sem Boost (S=0)               0.00     15.00      9.00       16 tk      13        0
Boost Frequente (S=4)         2.00     15.00      9.00        6 tk      15        8
Boost Medio (S=12)            1.67     15.33      9.33        8 tk      15        2
Boost Espacado (S=18)         0.00     15.33      9.33       14 tk      14        1
======================================================================================

======================================================================================
 COMPARACAO FINAL — 10 PROCESSOS (DIFERENTES VALORES DE S)
======================================================================================
Cenario                   Resp.Med  Turn.Med   Esp.Med   MaxParado   CtxSw   Boosts
--------------------------------------------------------------------------------------
Sem Boost (S=0)               0.00     15.40     10.20       32 tk      21        0
Boost Frequente (S=4)         3.60     17.80     12.60        8 tk      25       12
Boost Medio (S=12)            2.40     17.80     12.60       12 tk      24        4
Boost Espacado (S=18)         0.60     17.40     12.20       14 tk      23        2
======================================================================================
```

## Legenda de Siglas e Métricas

| Sigla | Significado |
| :--- | :--- |
| **`MLFQ`** | *Multi-Level Feedback Queue* (Escalonamento Multi-Fila com Feedback). |
| **`Q0`, `Q1`, `Q2`** | Filas de prioridade (`Q0` = alta, `Q1` = média, `Q2` = baixa). |
| **`S`** | Intervalo do *Priority Boost* em *ticks* (`S = 0` = desativado). |
| **`tk`** | *Ticks* (unidade discreta de tempo que abstrai interrupções do temporizador). |
| **`Burst`** | Tempo total de CPU necessário para o processo finalizar. |
| **`Resp.Med`** | Tempo Médio de Resposta (`inicio - chegada`): espera até a 1ª execução. |
| **`Turn.Med`** | *Turnaround* Médio (`fim - chegada`): tempo total do processo no sistema. |
| **`Esp.Med`** | Tempo Médio de Espera (`Turnaround - Burst`): tempo total pronto aguardando CPU. |
| **`MaxParado`** | Maior sequência contínua de *ticks* pronto sem CPU (indicador de *starvation*). |
| **`CtxSw`** | *Context Switches*: número de trocas de contexto realizadas pela CPU. |
| **`Boosts`** | Quantidade total de *Priority Boosts* disparados na simulação. |

