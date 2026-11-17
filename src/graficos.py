"""Estilo dos gráficos dos notebooks: uma cor para os dados, tinta neutra para textos, grade discreta."""

import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

AZUL = "#2a78d6"      # dados (série principal)
LARANJA = "#e8743b"   # segunda série, quando há comparação entre dois grupos
PRETO = "#0b0b0b"     # textos principais
CINZA = "#52514e"   # textos secundários e marcadores de evento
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
    "axes.edgecolor": EIXO, "axes.labelcolor": CINZA, "axes.titlecolor": PRETO,
    "axes.titlesize": 11, "axes.titleweight": "semibold", "axes.titlelocation": "left",
    "axes.labelsize": 9, "axes.grid": True, "axes.axisbelow": True,
    "axes.spines.top": False, "axes.spines.right": False,
    "grid.color": GRADE, "grid.linewidth": 0.6, "grid.linestyle": "-",
    "xtick.color": MUDO, "ytick.color": MUDO, "xtick.labelsize": 8, "ytick.labelsize": 8,
    "lines.linewidth": 1.5, "font.size": 9, "figure.dpi": 110,
})

SEQUENCIAL = LinearSegmentedColormap.from_list("sequencial", ["#eef4fc", AZUL])   # magnitude: um tom, do claro ao escuro
