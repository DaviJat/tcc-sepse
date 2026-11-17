"""Gráficos dos notebooks.

Cada função recebe os dados já calculados no notebook, desenha o gráfico e indica, na docstring, o
notebook e a seção que a usam. O estilo (cores, fontes, grade) vem de `src/graficos.py`.

| Função                         | Notebook                       | Seção |
|--------------------------------|--------------------------------|-------|
| `paineis_da_estadia`          | 01_exploracao_das_tabelas      | 1.5 a 1.10 |
| `intervalos_medianos`         | 01_exploracao_das_tabelas      | 1.12  |
| `funil_ate_a_sepse`            | 02_definicao_da_sepse          | 2.1.4 |
| `rotina_por_uti`               | 02_definicao_da_sepse          | 2.2.1 |
| `mortalidade_por_suspeita`     | 02_definicao_da_sepse          | 2.2.3 |
| `inicio_do_antibiotico_antes_da_uti` | 02_definicao_da_sepse    | 2.2.4 |
| `sepse_nas_estadias_e_pacientes` | 03_tabela_da_sepse           | 3.1   |
| `horarios_dos_criterios`       | 03_tabela_da_sepse             | 3.2.4 |
| `inicio_das_sepses`            | 03_tabela_da_sepse             | 3.2.7 |
| `recuo_do_inicio`              | 03_tabela_da_sepse             | 3.2.5 |
| `distancia_lactato_vasopressor` | 04_definicao_do_choque       | 4.2.1 |
| `primeiro_par_em_relacao_a_sepse` | 04_definicao_do_choque     | 4.2.2 |
| `grupos_das_estadias`          | 05_tabela_do_choque            | 5.1   |
| `mortalidade_por_grupo`        | 05_tabela_do_choque            | 5.2.1 |
| `inicio_do_choque`             | 05_tabela_do_choque            | 5.3.1 |
| `positivas_por_hora`           | 06_janelas_e_rotulos           | 6.5   |
| `contribuicao_das_estadias`    | 06_janelas_e_rotulos           | 6.6   |
| `sorteio_das_negativas`        | 06_janelas_e_rotulos           | 6.8   |
| `atraso_dos_exames`            | 07_atributos_das_janelas       | 7.3   |
| `cobertura_por_hora`           | 07_atributos_das_janelas       | 7.7   |
| `distribuicoes_por_rotulo`     | 07_atributos_das_janelas       | 7.8   |
| `curvas_precisao_sensibilidade` | 08_modelos_sepse             | 8.7   |
| `metrica_por_faixa`            | 08_modelos_sepse               | 8.8   |
| `resumo_shap`                  | 08_modelos_sepse               | 8.10  |
| `matrizes_de_confusao`         | 10_avaliacao_no_teste          | 10.7  |
| `calibracao`                   | 10_avaliacao_no_teste          | 10.8  |
| `custo_do_alerta`              | 11_alerta                      | 11.3  |
"""

import matplotlib.pyplot as plt
import numpy as np

from src.graficos import AZUL, CINZA, GRADE, LARANJA, MUDO, SERIES


def _numero(n):
    # Número inteiro com ponto de milhar
    return f"{n:,}".replace(",", ".")


def _porcentagem(p):
    # Porcentagem com uma casa decimal e vírgula
    return f"{p:.1f}%".replace(".", ",")


def funil_ate_a_sepse(funil, total):
    """Barras horizontais do funil das estadias de UTI até a sepse, com o número e a % de cada passo.

    `funil` é uma Series com o nome de cada passo e o número de estadias; `total`, o número de estadias de UTI.
    Notebook 02_definicao_da_sepse, seção 2.1.4.
    """
    fig, ax = plt.subplots(figsize=(7, 2.4))
    ax.barh(funil.index, funil, color=AZUL, height=0.55)
    for y, n in enumerate(funil):
        ax.annotate(f"{_numero(n)} ({_porcentagem(100 * n / total)})", xy=(n, y), xytext=(4, 0),
                    textcoords="offset points", va="center", fontsize=8, color=CINZA)
    ax.set_xlim(0, funil.max() * 1.25)   # espaço para os rótulos
    ax.set_xlabel("estadias de UTI")
    ax.set_title("Das estadias de UTI à sepse da mimic-code")
    ax.invert_yaxis()
    ax.grid(axis="y", visible=False)
    plt.show()


def rotina_por_uti(por_uti):
    """Barras da % de sepses com suspeita pela cefazolina e pelo rastreamento, em cada UTI de entrada.

    `por_uti` tem uma linha por UTI e as colunas `cefazolina` e `rastreamento`, em % das sepses da UTI.
    Notebook 02_definicao_da_sepse, seção 2.2.1.
    """
    y = np.arange(len(por_uti))
    fig, ax = plt.subplots(figsize=(8, 3.6))
    ax.barh(y - 0.2, por_uti.cefazolina, height=0.38, color=AZUL, label="suspeita pela cefazolina")
    ax.barh(y + 0.2, por_uti.rastreamento, height=0.38, color=LARANJA, label="suspeita por cultura de rastreamento")
    ax.set_yticks(y, [u.split("(")[-1].rstrip(")") for u in por_uti.index])   # só a sigla da UTI
    ax.set_xlabel("% das sepses da UTI (sepsis3)")
    ax.set_title("Suspeita de rotina nas sepses, por UTI de entrada")
    ax.legend(frameon=False, fontsize=8, loc="lower right")
    ax.invert_yaxis()
    ax.grid(axis="y", visible=False)
    plt.show()


def mortalidade_por_suspeita(grupos, sem_sepse):
    """Barras da mortalidade hospitalar de cada grupo de suspeita, com e sem os óbitos das 72 h.

    `grupos` tem uma linha por grupo e as colunas `sepses`, `mortalidade` e `mortalidade sem os óbitos das
    72 h` (frações); `sem_sepse` é a mortalidade das estadias sem sepse, desenhada como linha tracejada.
    Notebook 02_definicao_da_sepse, seção 2.2.3.
    """
    y = np.arange(len(grupos))
    fig, ax = plt.subplots(figsize=(8, 3.4))
    for desloc, coluna, cor, nome in [(-0.2, "mortalidade", AZUL, "todas as sepses"),
                                      (0.2, "mortalidade sem os óbitos das 72 h", LARANJA, "sem os óbitos das 72 h")]:
        ax.barh(y + desloc, 100 * grupos[coluna], height=0.38, color=cor, label=nome)
        for yi, m in zip(y + desloc, grupos[coluna]):
            ax.annotate(_porcentagem(100 * m), xy=(100 * m, yi), xytext=(4, 0),
                        textcoords="offset points", va="center", fontsize=8, color=CINZA)
    ax.axvline(100 * sem_sepse, color=CINZA, linewidth=1, linestyle="--")
    ax.annotate(f"estadias sem sepse ({_porcentagem(100 * sem_sepse)})", xy=(100 * sem_sepse, 1),
                xycoords=("data", "axes fraction"), xytext=(4, -2), textcoords="offset points",
                va="top", fontsize=8, color=CINZA)
    ax.set_yticks(y, [f"{g}\n({_numero(n)} sepses)" for g, n in zip(grupos.index, grupos.sepses)], fontsize=8)
    ax.set_xlim(0, 100 * grupos.mortalidade.max() * 1.3)   # espaço para os rótulos
    ax.set_xlabel("mortalidade hospitalar (%)")
    ax.set_title("Mortalidade das sepses da sepsis3 pelo tipo de suspeita")
    ax.legend(frameon=False, fontsize=8, loc="lower right")
    ax.invert_yaxis()
    ax.grid(axis="y", visible=False)
    plt.show()


def inicio_do_antibiotico_antes_da_uti(horas_antes):
    """Histograma das horas entre o início do antibiótico e a entrada na UTI (72 h ou mais na última faixa).

    Notebook 02_definicao_da_sepse, seção 2.2.4.
    """
    fig, ax = plt.subplots(figsize=(8, 3))
    ax.hist(horas_antes.clip(upper=72), bins=np.arange(0, 74, 2), color=AZUL)
    ax.set_xticks(np.arange(0, 73, 12))
    ax.set_xlabel("horas entre o início do antibiótico e a entrada na UTI (72 = 3 dias ou mais)")
    ax.set_ylabel("estadias")
    ax.set_title("Antibiótico iniciado antes da UTI, nas estadias sem antibiótico iniciado na UTI")
    plt.show()


def _acumulada(ax, horas, cor, inicio_h, fim_h, nome=None):
    # Proporção acumulada (%) das horas, com os valores fora do intervalo agrupados nas pontas
    x = np.sort(horas.dropna().clip(inicio_h, fim_h).to_numpy())
    ax.plot(x, 100 * np.arange(1, len(x) + 1) / len(x), color=cor, linewidth=1.8, label=nome)


def _marcas_da_uti(ax, janela_h=None):
    # A entrada na UTI (0 h) e, se dado, o fim da primeira janela de observação inteira (janela_h)
    ax.axvline(0, color=CINZA, linewidth=1)
    if janela_h is not None:
        ax.axvline(janela_h, color=MUDO, linewidth=1, linestyle="--")


def horarios_dos_criterios(horarios, janela_h=None, inicio_h=-24, fim_h=168):
    """Distribuição (em cima) e proporção acumulada (embaixo) de cada horário, em horas desde a entrada na UTI.

    `horarios` é um dicionário {nome: Series de horas}; as horas fora de `inicio_h` a `fim_h` ficam nas pontas.
    Notebook 03_tabela_da_sepse, seção 3.2.4.
    """
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9, 6), sharex=True, gridspec_kw={"height_ratios": [1.3, 1]})
    for (nome, horas), cor in zip(horarios.items(), SERIES):
        h = horas.dropna().clip(inicio_h, fim_h)
        ax1.hist(h, bins=np.arange(inicio_h, fim_h + 1, 2), weights=np.full(len(h), 100 / len(h)),
                 histtype="step", linewidth=1.8, color=cor, label=nome)
        _acumulada(ax2, horas, cor, inicio_h, fim_h)
    for ax in (ax1, ax2):
        _marcas_da_uti(ax, janela_h)
    ax1.annotate("entrada na UTI", xy=(0, 1), xycoords=("data", "axes fraction"), xytext=(4, -2),
                 textcoords="offset points", va="top", fontsize=8, color=CINZA)
    ax1.set_title("Quando o SOFA ≥ 2 aparece e quando a sepse se confirma")
    ax1.set_ylabel("% de cada grupo (faixas de 2 h)")
    ax1.legend(frameon=False, fontsize=8)
    ax2.set_ylabel("% acumulado")
    ax2.set_ylim(0, 100)
    ax2.set_xticks(np.arange(inicio_h, fim_h + 1, 24 if fim_h - inicio_h > 96 else 6))
    ax2.set_xlabel(f"horas desde a entrada na UTI (fora de {inicio_h} h a {fim_h} h, agrupados nas pontas)")
    plt.show()


def recuo_do_inicio(recuo):
    """Histograma de quantas horas o início da sepse recua do `sofa_time` até o começo do episódio de SOFA >= 2.

    Notebook 03_tabela_da_sepse, seção 3.2.5.
    """
    fig, ax = plt.subplots(figsize=(8, 3))
    ax.hist(recuo.clip(upper=168), bins=np.arange(0, 169, 4), color=AZUL)
    ax.set_xticks(np.arange(0, 169, 24))
    ax.set_xlabel("horas entre o início do episódio de SOFA ≥ 2 e o sofa_time (168 = 7 dias ou mais)")
    ax.set_ylabel("sepses")
    ax.set_title("Quanto o início da sepse recua do sofa_time até o começo do episódio")
    plt.show()


def sepse_nas_estadias_e_pacientes(contagem):
    """Barras de 100% com a parte das estadias de UTI e dos pacientes que têm sepse.

    `contagem` tem uma linha por unidade (estadias, pacientes) e as colunas `com sepse` e `total`.
    Notebook 03_tabela_da_sepse, seção 3.1.
    """
    pct = 100 * contagem["com sepse"] / contagem["total"]
    y = np.arange(len(contagem))
    fig, ax = plt.subplots(figsize=(8, 2.2))
    ax.barh(y, 100, height=0.55, color=GRADE, label="sem sepse")
    ax.barh(y, pct, height=0.55, color=AZUL, label="com sepse")
    for yi, (com, total, p) in enumerate(zip(contagem["com sepse"], contagem["total"], pct)):
        ax.annotate(f"{_numero(com)} de {_numero(total)} ({_porcentagem(p)})", xy=(p, yi), xytext=(6, 0),
                    textcoords="offset points", va="center", fontsize=9, color=CINZA)
    ax.set_yticks(y, contagem.index)
    ax.set_xlim(0, 100)
    ax.set_xlabel("%")
    ax.set_title("Estadias de UTI e pacientes com sepse, na definição do projeto")
    ax.legend(frameon=False, fontsize=8, loc="upper center", ncol=2, bbox_to_anchor=(0.5, -0.5))
    ax.invert_yaxis()
    ax.grid(axis="y", visible=False)
    plt.show()


def inicio_das_sepses(horas, marcas=(1, 6, 12), inicio_h=-24, fim_h=72):
    """Distribuição (em cima) e proporção acumulada (embaixo) do início das sepses, em horas desde a entrada na UTI.

    As linhas tracejadas marcam as horas de `marcas` (os inícios da predição avaliados), com a % das sepses que
    começam a partir de cada uma; as horas fora de `inicio_h` a `fim_h` ficam nas pontas.
    Notebook 03_tabela_da_sepse, seção 3.2.7.
    """
    h = horas.dropna()
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9, 5.6), sharex=True, gridspec_kw={"height_ratios": [1.2, 1]})
    ax1.hist(h.clip(inicio_h, fim_h), bins=np.arange(inicio_h, fim_h + 1, 1), color=AZUL)
    _acumulada(ax2, h, AZUL, inicio_h, fim_h)
    for ax in (ax1, ax2):
        ax.axvline(0, color=CINZA, linewidth=1)
        for m in marcas:
            ax.axvline(m, color=MUDO, linewidth=1, linestyle="--")
    for m in marcas:
        ax2.annotate(f"{m} h: {_porcentagem(100 * (h >= m).mean())} depois", xy=(m, 0.97), xycoords=("data", "axes fraction"),
                     xytext=(4, 0), textcoords="offset points", va="top", fontsize=8, color=CINZA, rotation=90)
    ax1.annotate("entrada na UTI", xy=(0, 1), xycoords=("data", "axes fraction"), xytext=(-4, -2),
                 textcoords="offset points", ha="right", va="top", fontsize=8, color=CINZA)
    ax1.set_title("Quando começa cada sepse, em relação à entrada na UTI")
    ax1.set_ylabel("sepses (faixas de 1 h)")
    ax2.set_ylabel("% acumulado das sepses")
    ax2.set_ylim(0, 100)
    ax2.set_xticks(np.arange(inicio_h, fim_h + 1, 12))
    ax2.set_xlabel(f"horas desde a entrada na UTI (fora de {inicio_h} h a {fim_h} h, agrupados nas pontas)")
    plt.show()


def distancia_lactato_vasopressor(horas, marcas=(3, 6, 12), fim_h=48):
    """Proporção acumulada da menor distância entre um lactato alto e um período de vasopressor, com as tolerâncias
    de `marcas` e a % das sepses alcançadas por cada uma.

    Notebook 04_definicao_do_choque, seção 4.2.1.
    """
    h = horas.dropna()
    fig, ax = plt.subplots(figsize=(8, 3.4))
    _acumulada(ax, h, AZUL, 0, fim_h)
    for m in marcas:
        ax.axvline(m, color=MUDO, linewidth=1, linestyle="--")
        ax.annotate(f"{m} h: {_porcentagem(100 * (h <= m).mean())}", xy=(m, 0.04), xycoords=("data", "axes fraction"),
                    xytext=(4, 0), textcoords="offset points", fontsize=8, color=CINZA, rotation=90, va="bottom")
    ax.set_ylim(0, 100)
    ax.set_xticks(np.arange(0, fim_h + 1, 6))
    ax.set_xlabel(f"menor distância entre um lactato > 2 e um período de vasopressor (h; {fim_h} = {fim_h} h ou mais)")
    ax.set_ylabel("% acumulado das sepses")
    ax.set_title("A que distância o lactato alto fica do vasopressor")
    plt.show()


def primeiro_par_em_relacao_a_sepse(horas, tolerancia_h=6, inicio_h=-72, fim_h=120):
    """Histograma do primeiro lactato alto com vasopressor da estadia, em horas desde o início da sepse.

    A linha cheia marca o início da sepse; a tracejada, a tolerância antes dele (o limite para o choque contar).
    Notebook 04_definicao_do_choque, seção 4.2.2.
    """
    h = horas.dropna()
    fig, ax = plt.subplots(figsize=(8, 3.2))
    ax.hist(h.clip(inicio_h, fim_h), bins=np.arange(inicio_h, fim_h + 1, 2), color=AZUL)
    ax.axvline(0, color=CINZA, linewidth=1)
    ax.axvline(-tolerancia_h, color=MUDO, linewidth=1, linestyle="--")
    ax.annotate("início da sepse", xy=(0, 1), xycoords=("data", "axes fraction"), xytext=(4, -2),
                textcoords="offset points", va="top", fontsize=8, color=CINZA)
    ax.set_xticks(np.arange(inicio_h, fim_h + 1, 24))
    ax.set_xlabel(f"horas desde o início da sepse (fora de {inicio_h} h a {fim_h} h, agrupados nas pontas)")
    ax.set_ylabel("sepses (faixas de 2 h)")
    ax.set_title("O primeiro lactato alto com vasopressor, em relação ao início da sepse")
    plt.show()


def grupos_das_estadias(contagem):
    """Barras com o número de estadias de cada grupo (sem sepse, sepse sem choque, choque séptico) e a % do total.

    `contagem` é uma Series com o grupo no índice e o número de estadias.
    Notebook 05_tabela_do_choque, seção 5.1.
    """
    total = contagem.sum()
    fig, ax = plt.subplots(figsize=(8, 2.4))
    ax.barh(contagem.index.astype(str), contagem, color=AZUL, height=0.55)
    for y, n in enumerate(contagem):
        ax.annotate(f"{_numero(n)} ({_porcentagem(100 * n / total)})", xy=(n, y), xytext=(4, 0),
                    textcoords="offset points", va="center", fontsize=8, color=CINZA)
    ax.set_xlim(0, contagem.max() * 1.25)   # espaço para os rótulos
    ax.set_xlabel("estadias de UTI")
    ax.set_title("As estadias de UTI por grupo")
    ax.invert_yaxis()
    ax.grid(axis="y", visible=False)
    plt.show()


def mortalidade_por_grupo(mortalidade, referencia=40):
    """Barras da mortalidade hospitalar (%) de cada grupo, com a linha de referência do Sepsis-3 para o choque.

    `mortalidade` é uma Series com o grupo no índice e a mortalidade em %.
    Notebook 05_tabela_do_choque, seção 5.2.1.
    """
    fig, ax = plt.subplots(figsize=(7, 2.6))
    ax.barh(mortalidade.index.astype(str), mortalidade, color=AZUL, height=0.55)
    ax.axvline(referencia, color=MUDO, linewidth=1, linestyle="--")
    ax.annotate(f"{referencia}%: referência do Sepsis-3", xy=(referencia, 1), xycoords=("data", "axes fraction"),
                xytext=(4, -2), textcoords="offset points", va="top", fontsize=8, color=MUDO)
    for y, v in enumerate(mortalidade):
        ax.annotate(_porcentagem(v), xy=(v, y), xytext=(4, 0), textcoords="offset points", va="center", fontsize=8, color=CINZA)
    ax.set_xlim(0, max(mortalidade.max(), referencia) * 1.25)
    ax.invert_yaxis()
    ax.set_xlabel("mortalidade hospitalar (%)")
    ax.set_title("Mortalidade hospitalar por grupo")
    ax.grid(axis="y", visible=False)
    plt.show()


def inicio_do_choque(desde_entrada, desde_sepse, marcas=(1, 6, 12), fim_entrada_h=72, fim_sepse_h=72):
    """O início do choque em horas desde a entrada na UTI (à esquerda, com as horas de `marcas`) e desde o início da
    sepse (à direita).

    Notebook 05_tabela_do_choque, seção 5.3.1.
    """
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 3.2))
    ax1.hist(desde_entrada.dropna().clip(upper=fim_entrada_h), bins=np.arange(0, fim_entrada_h + 1, 1), color=AZUL)
    for m in marcas:
        ax1.axvline(m, color=MUDO, linewidth=1, linestyle="--")
    ax1.set_xticks(np.arange(0, fim_entrada_h + 1, 12))
    ax1.set_title("Início do choque desde a entrada na UTI")
    ax1.set_xlabel(f"horas (acima de {fim_entrada_h} h na última faixa)")
    ax1.set_ylabel("choques (faixas de 1 h)")
    ax2.hist(desde_sepse.dropna().clip(upper=fim_sepse_h), bins=np.arange(0, fim_sepse_h + 1, 1), color=AZUL)
    ax2.set_xticks(np.arange(0, fim_sepse_h + 1, 12))
    ax2.set_title("Início do choque desde o início da sepse")
    ax2.set_xlabel(f"horas (acima de {fim_sepse_h} h na última faixa)")
    fig.tight_layout()
    plt.show()


def positivas_por_hora(taxa, contagem, marcas=(1, 6, 12)):
    """A proporção de janelas positivas (em cima) e o número de janelas (embaixo) por hora desde a entrada, por alvo.

    `taxa` e `contagem` são DataFrames com a faixa de horas no índice e uma coluna por alvo.
    Notebook 06_janelas_e_rotulos, seção 6.5.
    """
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9, 5.4), sharex=True)
    for (alvo, serie), cor in zip(taxa.items(), SERIES):
        ax1.plot(serie.index, serie.values, color=cor, linewidth=1.8, marker="o", markersize=3, label=alvo)
        ax2.plot(contagem.index, contagem[alvo].values, color=cor, linewidth=1.8, label=alvo)
    for ax in (ax1, ax2):
        for m in marcas:
            ax.axvline(m, color=MUDO, linewidth=1, linestyle="--")
    ax1.set_title("Proporção de janelas positivas por hora desde a entrada na UTI")
    ax1.set_ylabel("% de positivas")
    ax1.legend(frameon=False, fontsize=8)
    ax2.set_title("Número de janelas por hora")
    ax2.set_ylabel("janelas por hora")
    ax2.set_xlabel("horas desde a entrada (cada hora até 23 h; faixas de 6 h depois, até 7 dias)")
    fig.tight_layout()
    plt.show()


def contribuicao_das_estadias(janelas_por_estadia):
    """Proporção acumulada das janelas em função da proporção das estadias, da mais longa para a mais curta.

    Notebook 06_janelas_e_rotulos, seção 6.6.
    """
    ordenadas = janelas_por_estadia.sort_values(ascending=False).to_numpy()
    x = 100 * np.arange(1, len(ordenadas) + 1) / len(ordenadas)
    y = 100 * ordenadas.cumsum() / ordenadas.sum()
    fig, ax = plt.subplots(figsize=(6, 3.6))
    ax.plot(x, y, color=AZUL, linewidth=1.8)
    ax.plot([0, 100], [0, 100], color=MUDO, linewidth=1, linestyle="--")
    ax.set_xlabel("% das estadias (da mais longa para a mais curta)")
    ax.set_ylabel("% das janelas")
    ax.set_title("Quanto das janelas vem das estadias mais longas")
    plt.show()


def sorteio_das_negativas(horas_por_alvo, fim_h=240):
    """A distribuição das horas das negativas, todas e só as sorteadas para o treino, em cada alvo.

    `horas_por_alvo` é um dicionário {alvo: (horas de todas as negativas, horas das sorteadas)}.
    Notebook 06_janelas_e_rotulos, seção 6.8.
    """
    fig, axes = plt.subplots(1, len(horas_por_alvo), figsize=(10, 3.2), sharey=True)
    bins = np.arange(0, fim_h + 1, 6)
    for ax, (alvo, (todas, sorteadas)) in zip(np.atleast_1d(axes), horas_por_alvo.items()):
        for horas, cor, nome in [(todas, SERIES[0], "todas as negativas"), (sorteadas, SERIES[1], "negativas sorteadas")]:
            ax.hist(np.clip(horas, None, fim_h), bins=bins, density=True, histtype="step", linewidth=1.8, color=cor, label=nome)
        ax.set_title(alvo)
        ax.set_xlabel(f"horas desde a entrada (acima de {fim_h} h na última faixa)")
    np.atleast_1d(axes)[0].set_ylabel("proporção das janelas")
    np.atleast_1d(axes)[0].legend(frameon=False, fontsize=8)
    fig.tight_layout()
    plt.show()


def atraso_dos_exames(atraso):
    """Barras da mediana e do percentil 90 do atraso entre a coleta e o resultado de cada exame, em minutos.

    `atraso` tem o exame no índice e as colunas `mediana_min` e `p90_min`.
    Notebook 07_atributos_das_janelas, seção 7.3.
    """
    y = np.arange(len(atraso))
    fig, ax = plt.subplots(figsize=(8, 3.6))
    ax.barh(y - 0.2, atraso.mediana_min, height=0.38, color=AZUL, label="mediana")
    ax.barh(y + 0.2, atraso.p90_min, height=0.38, color=LARANJA, label="percentil 90")
    ax.set_yticks(y, atraso.index)
    ax.set_xlabel("minutos entre a coleta e o resultado")
    ax.set_title("Atraso entre a coleta e o resultado dos exames")
    ax.legend(frameon=False, fontsize=8, loc="upper right")
    ax.invert_yaxis()
    ax.grid(axis="y", visible=False)
    plt.show()


def cobertura_por_hora(cobertura, titulo, xlabel):
    """Linhas da % de janelas com pelo menos uma medição de cada variável, por hora (ou faixa de horas).

    `cobertura` tem a hora no índice e uma coluna por variável.
    Notebook 07_atributos_das_janelas, seção 7.7.
    """
    fig, ax = plt.subplots(figsize=(9, 3.6))
    for (nome, serie), cor in zip(cobertura.items(), SERIES + [CINZA, MUDO]):
        ax.plot(serie.index, serie.values, color=cor, linewidth=1.8, marker="o", markersize=3, label=nome)
    ax.set_ylim(0, 102)
    ax.set_title(titulo)
    ax.set_xlabel(xlabel)
    ax.set_ylabel("% das janelas")
    ax.legend(frameon=False, fontsize=8, ncol=3)
    plt.show()


def distribuicoes_por_rotulo(dados, pares):
    """Histogramas de alguns atributos nas janelas negativas e positivas de cada alvo.

    `dados` tem os atributos e as colunas `rotulo_sepse` e `rotulo_choque`; `pares` é uma lista de (alvo, atributo).
    Os valores fora dos percentis 1 e 99 ficam nas pontas.
    Notebook 07_atributos_das_janelas, seção 7.8.
    """
    colunas = 4
    linhas = int(np.ceil(len(pares) / colunas))
    fig, axes = plt.subplots(linhas, colunas, figsize=(11, 2.5 * linhas))
    for ax, (alvo, coluna) in zip(np.ravel(axes), pares):
        d = dados[[coluna, f"rotulo_{alvo}"]].dropna()
        limites = d[coluna].quantile([0.01, 0.99]).to_numpy()
        if (d[coluna] % 1 == 0).all():   # valores inteiros (como o ânion gap): uma faixa por valor
            bins = np.arange(np.floor(limites[0]), np.ceil(limites[1]) + 2) - 0.5
        else:
            bins = np.linspace(limites[0], limites[1], 30) if limites[1] > limites[0] else 10
        for rotulo, cor, nome in [(0, SERIES[0], "negativas"), (1, SERIES[1], "positivas")]:
            ax.hist(d.loc[d[f"rotulo_{alvo}"] == rotulo, coluna].clip(*limites), bins=bins, density=True,
                    histtype="step", linewidth=1.6, color=cor, label=nome)
        ax.set_title(f"{alvo}: {coluna.split('__')[1]}", fontsize=9)
        ax.set_yticks([])
    np.ravel(axes)[0].legend(frameon=False, fontsize=8)
    fig.suptitle("Atributos nas janelas negativas e positivas", x=0.01, ha="left", fontsize=11, fontweight="semibold")
    fig.tight_layout()
    plt.show()


def curvas_precisao_sensibilidade(rotulo, escores, pesos, acaso, referencias=(), titulo="Precisão por sensibilidade",
                                  relogio=None):
    """As curvas de precisão por sensibilidade de cada escore (com os pesos), com o desempenho ao acaso.

    `escores` é um dicionário {nome: escore}. Os modelos ficam em linha cheia, nas cores das séries; os nomes em
    `referencias` (os escores clínicos e as regras) ficam tracejados, em cinza, com um marcador diferente em cada corte;
    o nome `relogio`, se dado, fica pontilhado, em preto. Notebooks 08_modelos_sepse (8.7), 09_modelos_choque (9.7) e
    10_avaliacao_no_teste (10.4).
    """
    from sklearn.metrics import precision_recall_curve

    from src.graficos import PRETO
    fig, ax = plt.subplots(figsize=(7, 4.6))
    cores_modelos, estilos_referencias = iter(SERIES), iter([(CINZA, "o"), (MUDO, "s"), ("#6e6d68", "^")])
    for nome, escore in escores.items():
        precisao, sensibilidade, _ = precision_recall_curve(rotulo, escore, sample_weight=pesos)
        if nome in referencias:
            # Um escore com poucos valores tem poucos cortes: só eles, sem o ponto de sensibilidade 0 e precisão 1
            # que a curva acrescenta no fim e que viraria uma reta enganosa até o primeiro corte
            cor, marcador = next(estilos_referencias)
            ax.plot(sensibilidade[:-1], precisao[:-1], color=cor, linewidth=1.2, linestyle="--", marker=marcador,
                    markersize=4, label=nome)
        elif nome == relogio:
            # O relógio também tem poucos valores (um por hora da estadia): sem o ponto acrescentado no fim, pelo mesmo
            # motivo das referências
            ax.plot(sensibilidade[:-1], precisao[:-1], color=PRETO, linewidth=1.4, linestyle=":", label=nome)
        else:
            ax.plot(sensibilidade, precisao, color=next(cores_modelos), linewidth=1.6, label=nome)
    ax.axhline(acaso, color=MUDO, linewidth=1, linestyle=(0, (1, 3)))
    ax.annotate("ao acaso", xy=(1, acaso), xycoords=("axes fraction", "data"), xytext=(-4, 3), textcoords="offset points",
                ha="right", fontsize=8, color=MUDO)
    ax.set_xlabel("sensibilidade (recall)")
    ax.set_ylabel("precisão (valor preditivo positivo)")
    ax.set_title(titulo)
    ax.legend(frameon=False, fontsize=8)
    plt.show()


def metrica_por_faixa(tabela, metrica, referencia=None, titulo=""):
    """Linhas de uma métrica dentro de cada faixa de horas, uma por modelo (colunas de `tabela`).

    `referencia`, se dada, é desenhada como linha pontilhada (por exemplo, 0,5 na AUROC).
    Notebook 08_modelos_sepse, seção 8.8.
    """
    fig, ax = plt.subplots(figsize=(8, 3.4))
    for (nome, serie), cor in zip(tabela.items(), SERIES + [CINZA, MUDO]):
        ax.plot(serie.index.astype(str), serie.values, color=cor, linewidth=1.8, marker="o", markersize=4, label=nome)
    if referencia is not None:
        ax.axhline(referencia, color=MUDO, linewidth=1, linestyle=":")
    ax.set_ylabel(metrica)
    ax.set_xlabel("horas desde a entrada na UTI")
    ax.set_title(titulo)
    ax.legend(frameon=False, fontsize=8)
    plt.show()


def resumo_shap(valores, X, titulo, n=15, importancia=None):
    """O gráfico de resumo do SHAP: os `n` atributos mais importantes, com o valor de cada janela colorido pelo atributo.

    `importancia`, se dada, é a importância de cada coluna de `X` (por exemplo, a média do valor absoluto com os pesos
    das janelas) e define quais atributos aparecem e em que ordem, a mesma da tabela de importância. Sem ela, vale a
    ordem do shap, pela média do valor absoluto sem pesos. Notebooks 08_modelos_sepse e 09_modelos_choque.
    """
    import shap
    if importancia is not None:
        # Os n atributos de maior importância, do mais importante para o menos, sem a ordenação própria do shap
        ordem = np.argsort(np.asarray(importancia))[::-1][:n]
        shap.summary_plot(valores[:, ordem], X.iloc[:, ordem], max_display=n, sort=False, show=False)
    else:
        shap.summary_plot(valores, X, max_display=n, show=False)
    plt.title(titulo, loc="left")
    plt.tight_layout()
    plt.show()


def matrizes_de_confusao(matrizes, titulo):
    """As matrizes de confusão por janela, lado a lado: em cada célula, o número de janelas e a % da linha.

    `matrizes` é {nome: matriz}, com as matrizes de `matriz_de_confusao` (linhas: janela positiva ou negativa;
    colunas: com ou sem alerta). A cor é a % da linha, que é a sensibilidade e a especificidade na diagonal.
    Notebook 10_avaliacao_no_teste, seção 10.7.
    """
    from src.graficos import PRETO, SEQUENCIAL
    fig, axes = plt.subplots(1, len(matrizes), figsize=(3.3 * len(matrizes), 3.1), squeeze=False)
    for ax, (nome, matriz) in zip(axes[0], matrizes.items()):
        valores = matriz.to_numpy(dtype=float)
        linha = valores / valores.sum(axis=1, keepdims=True)
        ax.imshow(linha, cmap=SEQUENCIAL, vmin=0, vmax=1)
        for i in range(2):
            for j in range(2):
                ax.text(j, i, f"{valores[i, j]:,.0f}".replace(",", ".") + f"\n{100 * linha[i, j]:.1f}%".replace(".", ","),
                        ha="center", va="center", fontsize=9, color="white" if linha[i, j] > 0.6 else PRETO)
        ax.set_xticks([0, 1], matriz.columns)
        ax.set_yticks([0, 1], matriz.index, rotation=90, va="center")
        ax.set_xlabel(matriz.columns.name)
        ax.set_ylabel(matriz.index.name)
        ax.tick_params(length=0)
        ax.grid(False)
        ax.set_title(nome, fontsize=10)
    fig.suptitle(titulo, x=0.01, ha="left", fontsize=11, fontweight="semibold")
    fig.tight_layout()
    plt.show()


def calibracao(tabelas, titulo):
    """A proporção observada de positivas contra a probabilidade média prevista, por grupo de escore, em escala log.

    `tabelas` é {nome: tabela de `tabela_de_calibracao`}; a diagonal pontilhada é a calibração perfeita.
    Notebook 10_avaliacao_no_teste, seção 10.8.
    """
    import pandas as pd
    fig, ax = plt.subplots(figsize=(5.4, 4.6))
    todos = pd.concat(tabelas.values())[["prevista", "observada"]].to_numpy().ravel()
    todos = todos[todos > 0]
    limites = (todos.min() / 1.5, min(1.0, todos.max() * 1.5))
    ax.plot(limites, limites, color=MUDO, linewidth=1, linestyle=":")
    for (nome, tabela), cor in zip(tabelas.items(), SERIES):
        ax.plot(tabela.prevista, tabela.observada.where(tabela.observada > 0), color=cor, linewidth=1.6, marker="o",
                markersize=4, label=nome)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(limites)
    ax.set_ylim(limites)
    ax.set_xlabel("probabilidade média prevista (corrigida)")
    ax.set_ylabel("proporção observada de positivas")
    ax.set_title(titulo)
    ax.legend(frameon=False, fontsize=8)
    plt.show()


def custo_do_alerta(curvas, titulo, pontos=(0.5, 0.8)):
    """O menor número de alarmes por dia (nas estadias sem o evento) com que cada regra do alerta alcança cada nível de
    sensibilidade por estadia, uma linha por regra, num painel por início.

    `curvas` é {nome do painel: tabela de `curva_do_alerta`}. As regras com silêncio ficam nas cores das séries; as
    outras, em cinza, com traços diferentes. As linhas verticais marcam os pontos de operação. O eixo dos alarmes é
    logarítmico. Notebook 11_alerta, seção 11.3.
    """
    import pandas as pd
    estilos = {"a cada hora": (CINZA, "-"), "2 horas seguidas": (MUDO, "--"), "média de 3 horas": (MUDO, ":"),
               "silêncio de 6 h": (SERIES[0], "-"), "silêncio de 12 h": (SERIES[1], "-"), "silêncio de 24 h": (SERIES[2], "-")}
    fig, axes = plt.subplots(1, len(curvas), figsize=(4.2 * len(curvas), 3.8), sharey=True, squeeze=False)
    for ax, (nome, curva) in zip(axes[0], curvas.items()):
        for regra, (cor, traco) in estilos.items():
            # O menor número de alarmes por dia com que a regra alcança cada nível de sensibilidade (o critério de
            # `escolher_alerta`): com silêncio longo, a sensibilidade não cresce sempre que o limiar baixa. Entre dois
            # pontos, vale o custo do de maior sensibilidade (os pontos vêm do maior para o menor, daí o steps-post)
            c = curva[curva.regra == regra].sort_values("sensibilidade por estadia", ascending=False)
            menor = c["alarmes por dia, sem o evento"].cummin()
            ax.plot(100 * c["sensibilidade por estadia"], menor, color=cor, linestyle=traco, linewidth=1.5,
                    label=regra, drawstyle="steps-post")
        for p in pontos:
            ax.axvline(100 * p, color=GRADE, linewidth=1.2, zorder=0)
        ax.set_yscale("log")
        ax.set_xlim(30, 100)
        ax.set_xlabel("estadias com o evento alertadas (%)")
        ax.set_title(nome, fontsize=10)
    # O eixo dos alarmes só na faixa dos dados a partir de 30% de sensibilidade, a mostrada
    visiveis = pd.concat(curvas.values())
    visiveis = visiveis.loc[visiveis["sensibilidade por estadia"] >= 0.3, "alarmes por dia, sem o evento"]
    visiveis = visiveis[visiveis > 0]
    axes[0][0].set_ylim(visiveis.min() / 1.5, visiveis.max() * 1.5)
    axes[0][0].set_ylabel("alarmes por dia, sem o evento")
    axes[0][-1].legend(frameon=False, fontsize=7.5)
    fig.suptitle(titulo, x=0.01, ha="left", fontsize=11, fontweight="semibold")
    fig.tight_layout()
    plt.show()


def paineis_da_estadia(paineis, marcas=None, faixas=None, xlim=None, xlabel="horas desde a entrada na UTI"):
    """As séries de uma estadia, um painel por variável, com o eixo em horas desde a entrada na UTI.

    Cada painel é um dicionário com `titulo`, `unidade` e `tipo`:

    - "linha" e "pontos": `x` e `y`; os pontos servem às séries esparsas, sem ligar medições distantes;
    - "degraus": `inicio`, `fim` e `valor` de cada período (a dose do vasopressor); a linha se interrompe entre
      períodos que não se tocam;
    - "barras": `x`, `y` e `largura` (o volume de urina somado por bloco de horas);
    - "periodos": `periodos`, um dicionário {estado: [(início, fim), ...]} (o suporte ventilatório);
    - "grade": `x` e `y` em degraus horários (o SOFA hora a hora); cada valor vale para a hora que termina em `x`.

    `linha_de`, se dado, desenha uma linha horizontal de referência (o lactato de 2 mmol/L, o SOFA de 2). `marcas` é
    {rótulo: hora} das linhas verticais (a suspeita, o SOFA ≥ 2); `faixas`, uma lista de (início, fim, cor, rótulo).
    Notebook 01_exploracao_das_tabelas, seções 1.5 a 1.10.
    """
    from matplotlib.ticker import MaxNLocator

    from src.graficos import CINZA, EIXO, FUNDO
    marcas, faixas = marcas or {}, faixas or []
    alturas = [0.7 + 0.35 * len(p["periodos"]) if p["tipo"] == "periodos" else 1.9 for p in paineis]
    fig, axes = plt.subplots(len(paineis), 1, figsize=(9, sum(alturas) + 0.6), sharex=True, squeeze=False,
                             gridspec_kw={"height_ratios": alturas})
    for ax, p in zip(axes[:, 0], paineis):
        for ini, fim, cor, _ in faixas:
            ax.axvspan(ini, fim, color=cor, alpha=0.7, linewidth=0)
        if p["tipo"] == "linha":
            ax.plot(p["x"], p["y"], color=AZUL, linewidth=1.4)
        elif p["tipo"] == "pontos":
            ax.plot(p["x"], p["y"], color=AZUL, linestyle="none", marker="o", markersize=5.5, markeredgecolor=FUNDO,
                    markeredgewidth=1.2)
        elif p["tipo"] == "grade":
            ax.step(p["x"], p["y"], where="pre", color=AZUL, linewidth=1.4)
            ax.yaxis.set_major_locator(MaxNLocator(integer=True))
        elif p["tipo"] == "barras":
            ax.bar(p["x"], p["y"], width=p["largura"], color=AZUL)
        elif p["tipo"] == "degraus":
            x, y, fim_anterior = [], [], None
            for ini, fim, valor in zip(p["inicio"], p["fim"], p["valor"]):
                if fim_anterior is not None and ini - fim_anterior > 0.05:
                    x.append(np.nan)
                    y.append(np.nan)
                x += [ini, fim]
                y += [valor, valor]
                fim_anterior = fim
            ax.plot(x, y, color=AZUL, linewidth=1.4)
            ax.set_ylim(bottom=0)
        elif p["tipo"] == "periodos":
            for i, (estado, trechos) in enumerate(p["periodos"].items()):
                ax.broken_barh([(a, b - a) for a, b in trechos], (i - 0.2, 0.4), color=AZUL)
            ax.set_ylim(-0.6, len(p["periodos"]) - 0.4)
            ax.set_yticks(range(len(p["periodos"])), list(p["periodos"]))
            ax.grid(axis="y", visible=False)
        if "linha_de" in p:
            ax.axhline(p["linha_de"], color=EIXO, linewidth=1, zorder=1)
        for hora in marcas.values():
            ax.axvline(hora, color=CINZA, linewidth=1, linestyle="--")
        ax.set_title(p["titulo"], fontsize=10)
        ax.set_ylabel(p["unidade"])
    topo = axes[0, 0]
    for rotulo, hora in marcas.items():
        topo.annotate(rotulo, xy=(hora, 1), xycoords=("data", "axes fraction"), xytext=(4, -2),
                      textcoords="offset points", ha="left", va="top", fontsize=8, color=CINZA)
    for ini, fim, _, rotulo in faixas:
        topo.annotate(rotulo, xy=((ini + fim) / 2, 0), xycoords=("data", "axes fraction"), xytext=(0, 3),
                      textcoords="offset points", ha="center", va="bottom", fontsize=8, color=CINZA)
    if xlim is not None:
        axes[-1, 0].set_xlim(xlim)
    axes[-1, 0].set_xlabel(xlabel)
    fig.tight_layout()
    plt.show()


def intervalos_medianos(intervalos):
    """O intervalo mediano entre medições consecutivas de cada variável, em barras horizontais com o valor ao lado.

    `intervalos` é a tabela de `intervalos_entre_medicoes`. Notebook 01_exploracao_das_tabelas, seção 1.12.
    """
    from src.graficos import CINZA
    ordenado = intervalos.sort_values("intervalo_mediano_h")
    fig, ax = plt.subplots(figsize=(8, 3.8))
    ax.barh(ordenado.variavel, ordenado.intervalo_mediano_h, color=AZUL, height=0.6)
    for y, valor in enumerate(ordenado.intervalo_mediano_h):
        ax.annotate(f"{valor:.1f} h".replace(".", ","), xy=(valor, y), xytext=(4, 0), textcoords="offset points",
                    va="center", fontsize=8, color=CINZA)
    ax.invert_yaxis()
    ax.set_title("Intervalo mediano entre medições consecutivas")
    ax.set_xlabel("horas")
    ax.grid(axis="y", visible=False)
    fig.tight_layout()
    plt.show()
