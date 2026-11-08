"""Estilo dos gráficos dos notebooks: uma cor para os dados, tinta neutra para textos, grade discreta."""

import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

AZUL = "#2a78d6"      # dados (série principal)
LARANJA = "#e8743b"   # segunda série, quando há comparação entre dois grupos
TINTA = "#0b0b0b"     # textos principais
TINTA_2 = "#52514e"   # textos secundários e marcadores de evento
MUDO = "#898781"      # rótulos dos eixos
GRADE = "#e1e0d9"
EIXO = "#c3c2b7"
FUNDO = "#fcfcfb"
JANELA_OBS = "#e1e0d9"   # faixa da janela de observação
HORIZONTE = "#fbe1d6"    # faixa do horizonte de predição

# Séries categóricas, sempre nesta ordem (paleta de referência validada para daltonismo)
SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100"]

plt.rcParams.update({
    "figure.facecolor": FUNDO, "axes.facecolor": FUNDO, "savefig.facecolor": FUNDO,
    "axes.edgecolor": EIXO, "axes.labelcolor": TINTA_2, "axes.titlecolor": TINTA,
    "axes.titlesize": 11, "axes.titleweight": "semibold", "axes.titlelocation": "left",
    "axes.labelsize": 9, "axes.grid": True, "axes.axisbelow": True,
    "axes.spines.top": False, "axes.spines.right": False,
    "grid.color": GRADE, "grid.linewidth": 0.6, "grid.linestyle": "-",
    "xtick.color": MUDO, "ytick.color": MUDO, "xtick.labelsize": 8, "ytick.labelsize": 8,
    "lines.linewidth": 1.5, "font.size": 9, "figure.dpi": 110,
})

SEQUENCIAL = LinearSegmentedColormap.from_list("sequencial", ["#eef4fc", AZUL])   # magnitude: um tom, do claro ao escuro


def desenhar_matriz(ax, matriz, titulo):
    """Matriz de confusão: a cor é a proporção na linha (o rótulo real); o texto, a contagem e essa proporção."""
    proporcao = matriz.div(matriz.sum(axis=1), axis=0)
    ax.pcolormesh(proporcao.to_numpy(), cmap=SEQUENCIAL, vmin=0, vmax=1, edgecolors=FUNDO, linewidth=2)
    for i in range(len(matriz.index)):
        for j in range(len(matriz.columns)):
            p = proporcao.iloc[i, j]
            ax.text(j + 0.5, i + 0.5, f"{matriz.iloc[i, j]:,.0f}\n({100 * p:.1f}% da linha)", ha="center", va="center",
                    color=FUNDO if p > 0.6 else TINTA, fontsize=9)
    ax.set_xticks([j + 0.5 for j in range(len(matriz.columns))], matriz.columns)
    ax.set_yticks([i + 0.5 for i in range(len(matriz.index))], matriz.index)
    ax.set_xlabel(matriz.columns.name)
    ax.set_ylabel(matriz.index.name)
    ax.invert_yaxis()
    ax.grid(False)
    ax.tick_params(length=0)
    for lado in ax.spines.values():
        lado.set_visible(False)
    ax.set_title(titulo)
