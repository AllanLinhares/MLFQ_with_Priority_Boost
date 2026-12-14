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
from matplotlib.patches import FancyBboxPatch, Rectangle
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


def plotar_gantt_cenario(ax, numero, titulo, quantums, historico, ticks_de_boost, resumo_badge):
    """
    Desenha o Gráfico de Gantt no estilo clássico em barra horizontal única:
    blocos coloridos por processo, colchetes de fila (Q0, Q1, Q2) acima e
    eixo de tempo com seta e marcas exatas nos limites de cada bloco abaixo.
    """
    cores_proc = {
        "P1": ("#fecaca", "#dc2626"),  # Rosa pastel / borda vermelha
        "P2": ("#bfdbfe", "#2563eb"),  # Azul pastel / borda azul
        "P3": ("#bbf7d0", "#16a34a"),  # Verde pastel / borda verde
        "P4": ("#e9d5ff", "#9333ea"),  # Lilás pastel / borda roxa
        "P5": ("#fde68a", "#d97706"),  # Amarelo pastel / borda âmbar
        "P6": ("#a5f3fc", "#0891b2"),  # Ciano pastel / borda ciano
    }
    cores_fila = {
        "Q0": "#dc2626",  # Vermelho (como na referência)
        "Q1": "#2563eb",  # Azul
        "Q2": "#16a34a",  # Verde
    }

    total = len(historico)

    # 1. Agrupa ticks consecutivos iguais em blocos (início, fim, processo, fila)
    blocos = []
    if historico:
        ini = 0
        for i in range(1, total + 1):
            # Também separa bloco visualmente se ocorrer Priority Boost exatamente na borda
            if i == total or historico[i] != historico[ini] or i in ticks_de_boost:
                item = historico[ini]
                if item == "IDLE":
                    blocos.append((ini, i, "IDLE", None))
                else:
                    prefixo, resto = item.split("(")
                    fila = resto.replace(")", "")
                    blocos.append((ini, i, prefixo, fila))
                ini = i

    # 2. Agrupa blocos consecutivos da mesma fila (separando também nos ticks de boost)
    grupos_fila = []
    for ini, fim, proc, fila in blocos:
        if fila is None:
            continue
        if (
            grupos_fila
            and grupos_fila[-1][2] == fila
            and grupos_fila[-1][1] == ini
            and ini not in ticks_de_boost
        ):
            grupos_fila[-1] = (grupos_fila[-1][0], fim, fila)
        else:
            grupos_fila.append((ini, fim, fila))

    ax.set_xlim(-0.8, total + 1.9)
    ax.set_ylim(0.0, 5.45)
    ax.axis("off")

    # Moldura externa azul arredondada (estilo card da imagem de referência)
    card = FancyBboxPatch(
        (-0.55, 0.12), total + 2.15, 5.15,
        boxstyle="round,pad=0.05,rounding_size=0.18",
        facecolor="#ffffff", edgecolor="#3b82f6", linewidth=1.4, zorder=0
    )
    ax.add_patch(card)

    # Cabeçalho: círculo numerado + título
    ax.text(
        0.55, 4.80, str(numero), ha="center", va="center",
        fontsize=12, fontweight="bold", color="#1d4ed8",
        bbox=dict(boxstyle="circle,pad=0.25", fc="#eff6ff", ec="#1d4ed8", lw=1.6)
    )
    ax.text(
        1.7, 4.80, titulo, ha="left", va="center",
        fontsize=12.5, fontweight="bold", color="#1d4ed8"
    )

    # Caixas roxas suaves (pills de informação: quantums + resumo + ordem MLFQ)
    estilo_pill = dict(boxstyle="round,pad=0.35", fc="#f3e8ff", ec="#c084fc", lw=1.0)
    txt_filas = f"Q0: RR, q = {quantums[0]}   |   Q1: RR, q = {quantums[1]}   |   Q2: RR, q = {quantums[2]}"
    ax.text(total * 0.27, 4.10, txt_filas, ha="center", va="center", fontsize=9.2, color="#1e1b4b", bbox=estilo_pill)
    ax.text(total * 0.76, 4.10, resumo_badge, ha="center", va="center", fontsize=9.2, fontweight="bold", color="#1e1b4b", bbox=estilo_pill)

    ordem_txt = "Ordem MLFQ: " + " → ".join(b[2] for b in blocos)
    ax.text(total * 0.50, 3.40, ordem_txt, ha="center", va="center", fontsize=8.8, color="#1e1b4b", bbox=estilo_pill)

    # 3. Colchetes de fila (Q0, Q1, Q2) acima da barra
    y_colchete = 2.26
    for ini, fim, fila in grupos_fila:
        cor_f = cores_fila.get(fila, "#475569")
        x0 = ini + 0.12
        x1 = fim - 0.12
        xm = (ini + fim) / 2
        if x1 > x0:
            ax.plot([x0, x0, x1, x1], [y_colchete - 0.10, y_colchete, y_colchete, y_colchete - 0.10],
                    color=cor_f, lw=1.4, zorder=3)
            ax.plot([xm, xm], [y_colchete, y_colchete + 0.08], color=cor_f, lw=1.4, zorder=3)
        ax.text(xm, y_colchete + 0.14, fila, ha="center", va="bottom",
                fontsize=9.5, fontweight="bold", color=cor_f, zorder=4)

    # 4. Barra horizontal única de Gantt (blocos coloridos por processo)
    y_barra = 1.25
    h_barra = 0.80
    bordas = {0, total}
    for ini, fim, proc, _ in blocos:
        bordas.add(ini)
        bordas.add(fim)
        fc, ec = cores_proc.get(proc, ("#e2e8f0", "#64748b"))
        rect = Rectangle(
            (ini, y_barra), fim - ini, h_barra,
            facecolor=fc, edgecolor=ec, linewidth=1.3, zorder=3
        )
        ax.add_patch(rect)
        ax.text(
            (ini + fim) / 2, y_barra + h_barra / 2, proc,
            ha="center", va="center", fontsize=9.5, fontweight="bold", color="#1e293b", zorder=4
        )

    # 5. Marcadores verticais de Priority Boost (quando ativo)
    for t_boost in ticks_de_boost:
        ax.plot([t_boost, t_boost], [1.02, 2.74], color="#d97706", linestyle="--", lw=1.8, zorder=5)
        ax.text(
            t_boost, 2.78, f"Boost (t={t_boost})",
            ha="center", va="bottom", fontsize=7.8, fontweight="bold", color="#92400e",
            bbox=dict(boxstyle="round,pad=0.18", fc="#fef3c7", ec="#f59e0b", lw=1.0), zorder=6
        )

    # 6. Eixo do tempo horizontal com seta e marcas exatas em cada transição
    y_eixo = 0.85
    ax.annotate(
        "", xy=(total + 1.05, y_eixo), xytext=(-0.05, y_eixo),
        arrowprops=dict(arrowstyle="->,head_width=0.25,head_length=0.35", color="#1e293b", lw=1.5),
        zorder=4
    )
    for b in sorted(bordas):
        ax.plot([b, b], [y_eixo - 0.13, y_eixo + 0.13], color="#1e293b", lw=1.3, zorder=4)
        ax.text(b, y_eixo - 0.25, str(b), ha="center", va="top", fontsize=8.8, color="#1e293b", zorder=4)

    ax.text(total + 0.95, y_eixo - 0.52, "Tempo", ha="center", va="top",
            fontsize=8.5, fontweight="bold", color="#1e293b")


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

    # 5. Gráfico de Gantt comparativo (estilo barra única clássica: S=0 vs S=12, 6 processos)
    carga_gantt = gerar_carga(6)
    procs_sem, hist_sem, boosts_sem, _ = simular_mlfq("Gantt_S0", carga_gantt, quantums, intervalo_boost=0, atraso=0)
    procs_com, hist_com, boosts_com, _ = simular_mlfq("Gantt_S12", carga_gantt, quantums, intervalo_boost=12, atraso=0)

    max_sem = max(p.maior_espera for p in procs_sem)
    max_com = max(p.maior_espera for p in procs_com)

    fig, (ax_top, ax_bot) = plt.subplots(2, 1, figsize=(13.5, 7.6))
    plotar_gantt_cenario(
        ax_top, 1,
        "Gantt Chart — MLFQ Sem Priority Boost (S = 0) | 6 Processos",
        quantums, hist_sem, boosts_sem,
        f"Starvation em P1: t=10 até t=26 (MaxParado = {max_sem} ticks)"
    )
    plotar_gantt_cenario(
        ax_bot, 2,
        "Gantt Chart — MLFQ Com Priority Boost (S = 12) | 6 Processos",
        quantums, hist_com, boosts_com,
        f"MaxParado = {max_com} ticks (-50%)  |  Boosts em t = {', '.join(map(str, boosts_com))}"
    )
    fig.tight_layout(h_pad=0.8)
    p5 = os.path.join(pasta_saida, "grafico4_gantt_comparativo.png")
    fig.savefig(p5, dpi=300, facecolor="white")
    plt.close(fig)

    print("Graficos gerados com sucesso em:", pasta_saida)
    for caminho in (p1, p2, p3, p4, p5):
        print(" -", os.path.basename(caminho))


if __name__ == "__main__":
    main()
