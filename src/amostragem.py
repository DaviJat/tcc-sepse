"""Sorteio do momento da predição dos negativos pelo conjunto de risco, compartilhado pelos notebooks."""

import numpy as np


def amostrar_conjunto_de_risco(t_pred_positivos, inicio_negativos, fim_negativos, k, semente):
    """Sorteia, para cada positivo, até k negativos que estavam "em risco" no mesmo momento.

    Um negativo está em risco no momento h se h cabe no seu intervalo válido
    (inicio <= h <= fim). Cada negativo é sorteado no máximo uma vez (sem reposição)
    e recebe o t_pred do positivo para o qual foi sorteado. Assim, a distribuição do
    t_pred dos negativos acompanha a dos positivos por construção.

    Os positivos com menos negativos disponíveis são atendidos primeiro, para que os
    negativos raros (estadias longas) fiquem com quem mais precisa deles.

    Devolve dois arrays:
    - t_pred dos negativos (NaN nos que não foram sorteados);
    - para cada negativo, o índice do positivo ao qual foi pareado (-1 nos não sorteados).
    """
    t_pred_positivos = np.asarray(t_pred_positivos, dtype=float)
    inicio_negativos = np.asarray(inicio_negativos, dtype=float)
    fim_negativos = np.asarray(fim_negativos, dtype=float)
    rng = np.random.default_rng(semente)

    em_risco = lambda h: (inicio_negativos <= h) & (h <= fim_negativos)
    tamanho = np.array([em_risco(h).sum() for h in t_pred_positivos])
    # Empates na ordem são desfeitos por um sorteio, para não depender da ordem das linhas
    ordem = np.lexsort((rng.permutation(len(t_pred_positivos)), tamanho))

    t_pred_negativos = np.full(len(inicio_negativos), np.nan)
    par = np.full(len(inicio_negativos), -1)
    disponivel = np.ones(len(inicio_negativos), dtype=bool)
    for i in ordem:
        candidatos = np.flatnonzero(disponivel & em_risco(t_pred_positivos[i]))
        escolhidos = rng.choice(candidatos, size=min(k, len(candidatos)), replace=False)
        t_pred_negativos[escolhidos] = t_pred_positivos[i]
        par[escolhidos] = i
        disponivel[escolhidos] = False

    return t_pred_negativos, par
