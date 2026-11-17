"""Gera janelas_sepsis3.png: as duas janelas da sepsis3 da mimic-code (python -m notebooks.figuras.janelas_sepsis3, na raiz do projeto)."""

from pathlib import Path

import matplotlib.pyplot as plt

from src.graficos import AZUL, CINZA, EIXO, LARANJA, MUDO, PRETO

fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9, 4.4))


def eixo_do_tempo(ax, inicio, fim, marcas, rotulo):
    ax.set_xlim(inicio, fim)
    ax.set_ylim(0, 1)
    ax.axhline(0.35, color=EIXO, linewidth=1.2)
    ax.set_xticks(marcas)
    ax.set_xticklabels([f"{m:+d} h" if m else "0" for m in marcas])
    ax.set_yticks([])
    ax.grid(False)
    for lado in ("left", "bottom"):
        ax.spines[lado].set_visible(False)
    ax.tick_params(axis="x", length=0, pad=2)
    ax.set_xlabel(rotulo, color=MUDO, fontsize=8)


def faixa(ax, a, b, cor, texto):
    ax.axvspan(a, b, ymin=0.2, ymax=0.5, color=cor, alpha=0.18, linewidth=0)
    ax.annotate("", xy=(a, 0.58), xytext=(b, 0.58), arrowprops=dict(arrowstyle="<->", color=cor, linewidth=1.2))
    ax.text((a + b) / 2, 0.64, texto, ha="center", va="bottom", fontsize=8.5, color=cor)


def marco(ax, x, cor, texto):
    ax.plot([x, x], [0.2, 0.5], color=cor, linewidth=2)
    ax.plot(x, 0.35, "o", color=cor, markersize=6, zorder=3)
    ax.text(x, 0.08, texto, ha="center", va="center", fontsize=8, color=cor)


# 1. Suspeita de infecção: a cultura em volta do antibiótico
eixo_do_tempo(ax1, -84, 36, [-72, -48, -24, 0, 24], "horas em relação ao início do antibiótico")
faixa(ax1, -72, 24, LARANJA, "cultura aceita: até 72 h antes ou 24 h depois do antibiótico")
marco(ax1, 0, PRETO, "antibiótico")
marco(ax1, -30, LARANJA, "cultura")
ax1.text(-30, 0.93, "suspeita = o mais cedo dos dois", ha="center", va="top", fontsize=8, color=CINZA)
ax1.set_title("1. Suspeita de infecção (suspicion_of_infection)")

# 2. Sepse: SOFA ≥ 2 em volta da suspeita
eixo_do_tempo(ax2, -60, 36, [-48, -24, 0, 24], "horas em relação à suspeita de infecção")
faixa(ax2, -48, 24, AZUL, "SOFA ≥ 2 aceito: de 48 h antes a 24 h depois da suspeita")
marco(ax2, 0, LARANJA, "suspeita")
marco(ax2, -10, AZUL, "sofa_time")
ax2.text(-10, 0.93, "sofa_time = a primeira hora com SOFA ≥ 2 na janela", ha="center", va="top", fontsize=8, color=CINZA)
ax2.set_title("2. Sepse (sepsis3)")

fig.tight_layout(h_pad=1.5)
fig.savefig(Path(__file__).with_suffix(".png"), dpi=150)
