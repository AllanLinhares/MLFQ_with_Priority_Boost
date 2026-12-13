# ==============================================================================
# Simulador Didático de MLFQ (Multi-Level Feedback Queue) com Priority Boost
# Visualização ao vivo 100% no TERMINAL — Python puro (apenas os e time).
# ==============================================================================

import os
import time


class Processo:
    """Representa um processo simples no sistema operacional."""

    def __init__(self, nome, chegada, burst):
        self.nome = nome          # Ex: "P1_Longo"
        self.chegada = chegada    # Tick em que o processo entra no sistema
        self.burst = burst        # Tempo total de CPU que ele precisa
        self.restante = burst     # Quanto tempo ainda falta executar

        # Controle interno do MLFQ
        self.fila = 0             # Todo processo começa na Fila 0 (maior prioridade)
        self.tempo_na_fila = 0    # Quanto do quantum da fila atual ele já gastou

        # Métricas para análise
        self.inicio = None        # Primeiro tick em que executou
        self.fim = None           # Tick em que terminou
        self.espera_seguida = 0   # Ticks consecutivos aguardando CPU (mede starvation)
        self.maior_espera = 0     # Pior sequência de ticks esperando CPU


def limpar_tela():
    """Limpa o terminal (funciona no Windows, Linux e macOS)."""
    os.system("cls" if os.name == "nt" else "clear")


def desenhar_tela(titulo, tempo, atual, filas, quantums, processos, evento, historico, trocas):
    """Desenha o estado atual do escalonador MLFQ no terminal."""
    limpar_tela()
    print("=" * 76)
    print(f" {titulo}")
    print("=" * 76)
    print(f" TICK: {tempo:02d}  |  TROCAS DE CONTEXTO: {trocas:02d}  |  EVENTO: {evento}")
    print("-" * 76)

    # 1. Mostra quem está usando a CPU agora
    if atual is None:
        print(" CPU: [ OCIOSA (IDLE) ]")
    else:
        q_max = quantums[atual.fila]
        print(f" CPU: [ {atual.nome} | Fila Q{atual.fila} | Restante: {atual.restante:02d} | Quantum: {atual.tempo_na_fila}/{q_max} ]")

    # 2. Mostra as 3 filas de prioridade
    print("\n FILAS DE PRIORIDADE:")
    for nivel in range(len(filas)):
        if len(filas[nivel]) == 0:
            conteudo = "(vazia)"
        else:
            conteudo = " -> ".join(f"{p.nome}({p.restante})" for p in filas[nivel])
        print(f"   Q{nivel} (quantum={quantums[nivel]}): {conteudo}")

    # 3. Mostra barra de progresso e indicador de starvation de cada processo
    print("\n PROGRESSO DOS PROCESSOS:")
    for p in processos:
        feito = p.burst - p.restante
        barra = "#" * feito + "." * p.restante
        if p.fim is not None:
            status = f"CONCLUIDO (tick {p.fim})"
        elif tempo < p.chegada:
            status = f"chega no tick {p.chegada}"
        elif p is atual:
            status = f"RODANDO em Q{p.fila}"
        else:
            alerta = " <-- STARVATION!" if p.espera_seguida >= 8 else ""
            status = f"esperando em Q{p.fila} ({p.espera_seguida} ticks seguidos){alerta}"
        print(f"   {p.nome:<10} [{barra:<16}] {feito:02d}/{p.burst:02d} | {status}")

    # 4. Mostra a linha do tempo recente (últimos 14 ticks)
    print("\n LINHA DO TEMPO (ultimos ticks):")
    recente = historico[-14:]
    print("   " + " ".join(recente))
    print("=" * 72)


def simular_mlfq(titulo, lista_original, quantums, intervalo_boost=0, atraso=0.35):
    """
    Simula o escalonador MLFQ tick a tick com visualização no terminal.

    Parâmetros:
      - titulo: nome do cenário exibido na tela
      - lista_original: lista de objetos Processo
      - quantums: lista com o quantum de cada fila, ex: [2, 4, 8]
      - intervalo_boost: a cada quantos ticks ocorre Priority Boost (0 = desativado)
      - atraso: segundos de pausa entre cada tick (0 = sem pausa)
    """
    # Cria cópias novas dos processos para não modificar a lista original
    processos = [Processo(p.nome, p.chegada, p.burst) for p in lista_original]

    # Cria as filas vazias: filas[0] (alta), filas[1] (média), filas[2] (baixa)
    filas = [[] for _ in quantums]

    tempo = 0
    atual = None
    ultimo_processo = None   # Guarda quem rodou no tick anterior (para contar trocas de contexto)
    trocas_contexto = 0
    historico = []
    ticks_de_boost = []

    # Continua enquanto existir algum processo que ainda não terminou
    while any(p.restante > 0 for p in processos):
        evento = "Execucao normal"

        # ------------------------------------------------------------------
        # PASSO 1: Novos processos chegam e entram na Fila 0 (alta prioridade)
        # ------------------------------------------------------------------
        for p in processos:
            if p.chegada == tempo:
                p.fila = 0
                p.tempo_na_fila = 0
                filas[0].append(p)
                evento = f"Chegou {p.nome} -> entrou em Q0"

        # ------------------------------------------------------------------
        # PASSO 2: Priority Boost (evita starvation!)
        # A cada 'intervalo_boost' ticks, TODOS voltam para a Fila 0
        # ------------------------------------------------------------------
        if intervalo_boost > 0 and tempo > 0 and tempo % intervalo_boost == 0:
            ticks_de_boost.append(tempo)
            evento = f">>> PRIORITY BOOST! Todos promovidos para Q0 <<<"

            if atual is not None:
                filas[atual.fila].insert(0, atual)
                atual = None

            for nivel in range(1, len(filas)):
                while len(filas[nivel]) > 0:
                    p = filas[nivel].pop(0)
                    p.fila = 0
                    p.tempo_na_fila = 0
                    filas[0].append(p)

            for p in filas[0]:
                p.tempo_na_fila = 0

        # ------------------------------------------------------------------
        # PASSO 3: Preempção (fila superior sempre tem prioridade)
        # ------------------------------------------------------------------
        if atual is not None:
            for nivel in range(atual.fila):
                if len(filas[nivel]) > 0:
                    filas[atual.fila].insert(0, atual)
                    evento = f"Preempcao: {atual.nome} cedeu CPU para Q{nivel}"
                    atual = None
                    break

        # ------------------------------------------------------------------
        # PASSO 4: Escolher quem vai para a CPU
        # ------------------------------------------------------------------
        if atual is None:
            for nivel in range(len(filas)):
                if len(filas[nivel]) > 0:
                    atual = filas[nivel].pop(0)
                    break

        # ------------------------------------------------------------------
        # PASSO 5: Medir Starvation (quem ficou esperando nas filas)
        # ------------------------------------------------------------------
        for fila in filas:
            for p in fila:
                p.espera_seguida += 1
                if p.espera_seguida > p.maior_espera:
                    p.maior_espera = p.espera_seguida

        # ------------------------------------------------------------------
        # PASSO 6: Executar 1 tick na CPU
        # ------------------------------------------------------------------
        if atual is None:
            historico.append("IDLE")
            if atraso > 0:
                desenhar_tela(titulo, tempo, atual, filas, quantums, processos, "CPU ociosa", historico, trocas_contexto)
                time.sleep(atraso)
            tempo += 1
            continue

        # Conta troca de contexto sempre que a CPU muda de um processo para outro
        if ultimo_processo is not None and ultimo_processo is not atual:
            trocas_contexto += 1
        ultimo_processo = atual

        if atual.inicio is None:
            atual.inicio = tempo

        atual.espera_seguida = 0
        atual.restante -= 1
        atual.tempo_na_fila += 1
        historico.append(f"{atual.nome.split('_')[0]}(Q{atual.fila})")

        # Atualiza o visualizador no terminal a cada tick
        if atraso > 0:
            desenhar_tela(titulo, tempo, atual, filas, quantums, processos, evento, historico, trocas_contexto)
            time.sleep(atraso)

        tempo += 1

        # ------------------------------------------------------------------
        # PASSO 7: Verificar se terminou ou se estourou o quantum (Feedback!)
        # ------------------------------------------------------------------
        if atual.restante == 0:
            atual.fim = tempo
            atual = None
        elif atual.tempo_na_fila == quantums[atual.fila]:
            if atual.fila < len(filas) - 1:
                atual.fila += 1
            atual.tempo_na_fila = 0
            filas[atual.fila].append(atual)
            atual = None

    return processos, historico, ticks_de_boost, trocas_contexto


def mostrar_tabela(titulo, processos, ticks_de_boost, trocas_contexto):
    """Imprime a tabela final de métricas de um cenário."""
    print("\n" + "=" * 72)
    print(f" RESULTADO: {titulo}")
    print("=" * 72)
    print(f"{'Processo':<10} {'Cheg':>4} {'Burst':>5} {'Fim':>4} {'Resp':>5} {'Turn':>5} {'Espera':>6} {'MaxParado':>10}")
    print("-" * 72)

    soma_resp = 0
    soma_turn = 0
    soma_esp = 0
    pior_starvation = 0

    for p in processos:
        resp = p.inicio - p.chegada
        turn = p.fim - p.chegada
        esp = turn - p.burst
        soma_resp += resp
        soma_turn += turn
        soma_esp += esp
        if p.maior_espera > pior_starvation:
            pior_starvation = p.maior_espera
        print(f"{p.nome:<10} {p.chegada:>4} {p.burst:>5} {p.fim:>4} {resp:>5} {turn:>5} {esp:>6} {p.maior_espera:>10}")

    n = len(processos)
    print("-" * 72)
    print(f"Medias -> Resposta: {soma_resp/n:.2f} | Turnaround: {soma_turn/n:.2f} | Espera: {soma_esp/n:.2f}")
    print(f"Pior Starvation (MaxParado): {pior_starvation} ticks | Trocas de Contexto: {trocas_contexto}")
    print(f"Priority Boosts nos ticks: {ticks_de_boost if ticks_de_boost else 'DESATIVADO'}")

    return soma_resp / n, soma_turn / n, soma_esp / n, pior_starvation, trocas_contexto, len(ticks_de_boost)


def gerar_carga(qtd_processos):
    """
    Cria uma carga com 1 processo longo (CPU-bound) e (qtd_processos - 1)
    processos curtos chegando a cada 4 ticks para testar starvation sob diferentes cargas.
    """
    carga = [Processo("P1_Longo", chegada=0, burst=16)]
    for i in range(2, qtd_processos + 1):
        chegada = 2 + (i - 2) * 4
        carga.append(Processo(f"P{i}_Curto", chegada=chegada, burst=4))
    return carga


def executar_bateria(qtd_processos, quantums, cenarios, atraso):
    """Executa todos os valores de S para uma quantidade específica de processos."""
    carga = gerar_carga(qtd_processos)
    resultados = []

    for indice, (nome_cenario, valor_s) in enumerate(cenarios):
        titulo = f"{qtd_processos} PROCESSOS | {nome_cenario}"
        procs, hist, boosts, trocas = simular_mlfq(titulo, carga, quantums, intervalo_boost=valor_s, atraso=atraso)

        if atraso > 0:
            limpar_tela()
            metricas = mostrar_tabela(titulo, procs, boosts, trocas)
            if indice < len(cenarios) - 1:
                input("\nPressione ENTER para iniciar o proximo valor de S...")
        else:
            # No modo rápido, guarda as métricas direto sem poluir a tela
            n = len(procs)
            resp_med = sum(p.inicio - p.chegada for p in procs) / n
            turn_med = sum(p.fim - p.chegada for p in procs) / n
            esp_med = sum((p.fim - p.chegada) - p.burst for p in procs) / n
            pior_starv = max(p.maior_espera for p in procs)
            metricas = (resp_med, turn_med, esp_med, pior_starv, trocas, len(boosts))

        resultados.append((nome_cenario, metricas))

    # Mostra tabela comparativa dessa quantidade de processos
    print("\n" + "=" * 86)
    print(f" COMPARACAO FINAL — {qtd_processos} PROCESSOS (DIFERENTES VALORES DE S)")
    print("=" * 86)
    print(f"{'Cenario':<24} {'Resp.Med':>9} {'Turn.Med':>9} {'Esp.Med':>9} {'MaxParado':>11} {'CtxSw':>7} {'Boosts':>8}")
    print("-" * 86)
    for nome_cenario, (resp, turn, esp, max_parado, trocas, qtd_boosts) in resultados:
        print(f"{nome_cenario:<24} {resp:>9.2f} {turn:>9.2f} {esp:>9.2f} {max_parado:>8} tk {trocas:>7} {qtd_boosts:>8}")
    print("=" * 86)


# ==============================================================================
# PROGRAMA PRINCIPAL
# ==============================================================================
if __name__ == "__main__":
    VELOCIDADE = 0.25          # Segundos por tick no modo animado
    quantums = [2, 4, 8]       # 3 filas: Q0=2, Q1=4, Q2=8
    quantidades = [4, 6, 10]   # Diferentes volumes de processos para testar escalabilidade

    # Diferentes valores de S (período do Priority Boost):
    cenarios = [
        ("Sem Boost (S=0)",        0),
        ("Boost Frequente (S=4)",  4),
        ("Boost Medio (S=12)",    12),
        ("Boost Espacado (S=18)", 18),
    ]

    print("=" * 78)
    print(" SIMULADOR MLFQ COM PRIORITY BOOST (TERMINAL)")
    print("=" * 78)
    print(" [1] Comparacao completa (4, 6 e 10 processos x todos os valores de S)")
    print(" [2] Animacao ao vivo tick a tick (voce escolhe a quantidade de processos)")
    modo = input("\nEscolha o modo (1 ou 2) [1]: ").strip()

    if modo == "2":
        entrada = input("Quantos processos deseja simular? (ex: 4, 6, 10) [6]: ").strip()
        qtd = int(entrada) if entrada.isdigit() and int(entrada) >= 2 else 6
        executar_bateria(qtd, quantums, cenarios, atraso=VELOCIDADE)
    else:
        for qtd in quantidades:
            executar_bateria(qtd, quantums, cenarios, atraso=0)
