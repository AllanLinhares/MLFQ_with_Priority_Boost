# ==============================================================================
# Gerador de Gráficos — Análise Experimental do MLFQ com Priority Boost
# Importa diretamente o simulador de mlfq_sim.py (sem números fixos no código).
#
# Dependência:
#   pip install matplotlib
#
# Execução:
#   python gerar_graficos.py
# ==============================================================================

import os
import matplotlib.pyplot as plt
from mlfq_sim import simular_mlfq, gerar_carga


def coletar_dados(quantidades, quantums, valores_s):
    """Executa o simulador para todas as combinações de (qtd_processos, S)."""
    dados = {}
    for qtd in quantidades:
        carga = gerar_carga(qtd)
        dados[qtd] = {}
        for valor_s in valores_s:
            procs, _, boosts, trocas = simular_mlfq(
                f"{qtd}p_S{valor_s}", carga, quantums, intervalo_boost=valor_s, atraso=0
            )
            n = len(procs)
            resp = sum(p.inicio - p.chegada for p in procs) / n
            turn = sum(p.fim - p.chegada for p in procs) / n
            esp = sum((p.fim - p.chegada) - p.burst for p in procs) / n
            max_parado = max(p.maior_espera for p in procs)
            dados[qtd][valor_s] = {
                "resp": resp,
                "turn": turn,
                "esp": esp,
                "max_parado": max_parado,
                "ctx_sw": trocas,
                "boosts": len(boosts),
            }
    return dados


def plotar_escalabilidade(ax, dados, quantidades, estilos):
    """Gráfico 1: Crescimento da starvation (MaxParado) conforme aumenta o nº de processos."""
    for valor_s, cfg in estilos.items():
        ys = [dados[q][valor_s]["max_parado"] for q in quantidades]
        ax.plot(
            quantidades, ys,
            label=cfg["label"],
            color=cfg["cor"],
            linestyle=cfg["estilo"],
            marker=cfg["marcador"],
            linewidth=2.4 if valor_s == 0 else 2.0,
            markersize=7,
        )
        # Rótulos nos pontos (evita sobreposição em N=4 onde S=0, 12 e 18 coincidem em y=8)
        for q, y in zip(quantidades, ys):
            if q == 4 and valor_s in (12, 18):
                continue
            dy = 7
            if valor_s == 4:
                dy = -14
            elif q == 10 and valor_s == 12:
                dy = -14
            ax.annotate(
                f"{y}", (q, y),
                textcoords="offset points", xytext=(0, dy),
                ha="center", fontsize=9, fontweight="bold", color=cfg["cor"]
            )

    ax.set_title("Escalabilidade da Starvation por Carga", fontsize=11, fontweight="bold", pad=10)
    ax.set_xlabel("Quantidade de Processos")
    ax.set_ylabel("Maior Tempo Parado — MaxParado (ticks)")
    ax.set_xticks(quantidades)
    ax.set_ylim(0, 37)
    ax.grid(True, linestyle=":", alpha=0.6)
    ax.legend(frameon=True, fontsize=8.5, loc="upper left")


def plotar_tradeoff(ax, dados, qtd_ref, valores_s, estilos):
    """Gráfico 2: Correlação inversa entre Starvation (MaxParado) e Tempo de Resposta."""
    # Ordena os pontos pelo eixo X (MaxParado) para traçar a curva de trade-off
    ordenados = sorted(valores_s, key=lambda s: dados[qtd_ref][s]["max_parado"])
    xs = [dados[qtd_ref][s]["max_parado"] for s in ordenados]
    ys = [dados[qtd_ref][s]["resp"] for s in ordenados]

    ax.plot(xs, ys, color="#64748b", linestyle="--", linewidth=1.4, zorder=1)

    deslocamentos = {
        4:  (10, -4),
        12: (10, 4),
        18: (10, 4),
        0:  (-82, 12),
    }

    for s in ordenados:
        d = dados[qtd_ref][s]
        cfg = estilos[s]
        ax.scatter(
            d["max_parado"], d["resp"],
            color=cfg["cor"], s=95, zorder=3, edgecolors="white", linewidth=1.2
        )
        dx, dy = deslocamentos.get(s, (8, 6))
        texto = f"S={s} ({d['ctx_sw']} CtxSw)" if s > 0 else f"Sem Boost ({d['ctx_sw']} CtxSw)"
        ax.annotate(
            texto,
            (d["max_parado"], d["resp"]),
            textcoords="offset points", xytext=(dx, dy),
            fontsize=8.5, fontweight="bold", color=cfg["cor"]
        )

    # Destaque na região ideal (canto inferior esquerdo: menor starvation e menor resposta)
    ax.annotate(
        "Regiao ideal\n(menor starvation\ne menor resposta)",
        xy=(4.6, -0.05), xytext=(5.5, 0.95),
        fontsize=8, color="#166534",
        bbox=dict(boxstyle="round,pad=0.35", fc="#f0fdf4", ec="#86efac"),
        arrowprops=dict(arrowstyle="->", color="#16a34a", lw=1.3),
    )

    ax.set_title(f"Trade-off: Starvation vs. Resposta ({qtd_ref} Processos)", fontsize=11, fontweight="bold", pad=10)
    ax.set_xlabel("Maior Tempo Parado — MaxParado (ticks)")
    ax.set_ylabel("Tempo Medio de Resposta (ticks)")
    ax.set_xlim(4, 36)
    ax.set_ylim(-0.3, 4.2)
    ax.grid(True, linestyle=":", alpha=0.6)


def plotar_trocas_contexto(ax, dados, quantidades, valores_s, estilos):
    """Gráfico 3: Comparação das Trocas de Contexto (CtxSw) por carga e valor de S."""
    largura = 0.19
    posicoes_base = list(range(len(quantidades)))
    n_s = len(valores_s)

    for idx, valor_s in enumerate(valores_s):
        cfg = estilos[valor_s]
        desloc = (idx - (n_s - 1) / 2) * largura
        xs = [p + desloc for p in posicoes_base]
        ys = [dados[q][valor_s]["ctx_sw"] for q in quantidades]
        barras = ax.bar(xs, ys, width=largura, label=cfg["label"], color=cfg["cor"], alpha=0.9)

        for b in barras:
            h = b.get_height()
            ax.text(
                b.get_x() + b.get_width() / 2, h + 0.4, f"{int(h)}",
                ha="center", va="bottom", fontsize=8, fontweight="bold", color="#1e293b"
            )

    ax.set_title("Overhead do Nucleo: Trocas de Contexto (CtxSw)", fontsize=11, fontweight="bold", pad=10)
    ax.set_xlabel("Quantidade de Processos")
    ax.set_ylabel("Numero de Trocas de Contexto")
    ax.set_xticks(posicoes_base)
    ax.set_xticklabels([f"{q} processos" for q in quantidades])
    ax.set_ylim(0, 30)
    ax.grid(True, axis="y", linestyle=":", alpha=0.6)
    ax.legend(frameon=True, fontsize=8.5, loc="upper left")


def main():
    quantums = [2, 4, 8]
    quantidades = [4, 6, 10]
    valores_s = [0, 4, 12, 18]

    estilos = {
        0:  {"label": "Sem Boost (S=0)",       "cor": "#dc2626", "estilo": "--", "marcador": "o"},
        4:  {"label": "Boost Frequente (S=4)", "cor": "#2563eb", "estilo": "-",  "marcador": "s"},
        12: {"label": "Boost Medio (S=12)",    "cor": "#16a34a", "estilo": "-",  "marcador": "^"},
        18: {"label": "Boost Espacado (S=18)", "cor": "#d97706", "estilo": "-.", "marcador": "D"},
    }

    dados = coletar_dados(quantidades, quantums, valores_s)

    pasta_saida = os.path.join(os.path.dirname(os.path.abspath(__file__)), "graficos")
    os.makedirs(pasta_saida, exist_ok=True)

    # 1. Gráfico individual: Escalabilidade da Starvation
    fig, ax = plt.subplots(figsize=(6.8, 4.5))
    plotar_escalabilidade(ax, dados, quantidades, estilos)
    fig.tight_layout()
    p1 = os.path.join(pasta_saida, "grafico1_escalabilidade_starvation.png")
    fig.savefig(p1, dpi=300)
    plt.close(fig)

    # 2. Gráfico individual: Trade-off Starvation vs. Resposta (10 processos)
    fig, ax = plt.subplots(figsize=(6.8, 4.5))
    plotar_tradeoff(ax, dados, 10, valores_s, estilos)
    fig.tight_layout()
    p2 = os.path.join(pasta_saida, "grafico2_tradeoff_starvation_resposta.png")
    fig.savefig(p2, dpi=300)
    plt.close(fig)

    # 3. Gráfico individual: Trocas de Contexto (CtxSw)
    fig, ax = plt.subplots(figsize=(7.0, 4.5))
    plotar_trocas_contexto(ax, dados, quantidades, valores_s, estilos)
    fig.tight_layout()
    p3 = os.path.join(pasta_saida, "grafico3_trocas_de_contexto.png")
    fig.savefig(p3, dpi=300)
    plt.close(fig)

    # 4. Painel lado a lado (ideal para o relatório de 2 páginas!)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.6))
    plotar_escalabilidade(ax1, dados, quantidades, estilos)
    plotar_tradeoff(ax2, dados, 10, valores_s, estilos)
    fig.tight_layout(w_pad=2.5)
    p4 = os.path.join(pasta_saida, "painel_relatorio_mlfq.png")
    fig.savefig(p4, dpi=300)
    plt.close(fig)

    print("Graficos gerados com sucesso em:", pasta_saida)
    for caminho in (p1, p2, p3, p4):
        print(" -", os.path.basename(caminho))


if __name__ == "__main__":
    main()
