"""Resumos das medições na janela de observação, compartilhados pelos notebooks de atributos."""

import numpy as np
import pandas as pd

RESUMOS = ["n", "media", "min", "max", "ultimo", "tendencia"]


def resumir_janela(medicoes, janelas, variaveis):
    """Transforma as medições de cada janela de observação em uma linha de atributos.

    - medicoes: uma linha por medição, com `janela_id`, `horas` (horário em relação ao
      t_pred, negativo: -3 = 3h antes) e uma coluna por variável (vazia quando aquela
      variável não foi medida naquele horário);
    - janelas: as janelas que precisam aparecer no resultado (coluna `janela_id`),
      inclusive as que não têm nenhuma medição;
    - variaveis: as colunas de `medicoes` a resumir.

    Para cada variável, devolve as colunas `{variavel}_n` (número de medições, 0 se nenhuma),
    `_media`, `_min`, `_max`, `_ultimo` (a medição mais próxima do t_pred) e `_tendencia`
    (inclinação da reta de mínimos quadrados, em unidades por hora; vazia com menos de
    2 medições ou com todas no mesmo horário).
    """
    resultado = janelas[["janela_id"]].drop_duplicates().set_index("janela_id")

    for v in variaveis:
        d = medicoes.loc[medicoes[v].notna(), ["janela_id", "horas", v]].sort_values(["janela_id", "horas"])
        d = d.assign(x=d.horas, y=d[v].astype(float))
        d = d.assign(xx=d.x * d.x, xy=d.x * d.y)

        g = d.groupby("janela_id")
        soma = g[["x", "y", "xx", "xy"]].sum()
        n = g.size()
        denominador = n * soma.xx - soma.x ** 2
        tendencia = (n * soma.xy - soma.x * soma.y) / denominador.where((n >= 2) & (denominador > 1e-12))

        resumo = pd.DataFrame({
            f"{v}_n": n,
            f"{v}_media": g.y.mean(),
            f"{v}_min": g.y.min(),
            f"{v}_max": g.y.max(),
            f"{v}_ultimo": g.y.last(),
            f"{v}_tendencia": tendencia,
        })
        resultado = resultado.join(resumo)
        resultado[f"{v}_n"] = resultado[f"{v}_n"].fillna(0).astype(int)

    return resultado.reset_index()


def conferir_janela(medicoes, janela_h):
    """Para a execução se alguma medição cair fora da janela [t_pred − janela_h, t_pred)."""
    fora = medicoes[(medicoes.horas >= 0) | (medicoes.horas < -janela_h)]
    assert fora.empty, f"{len(fora)} medições fora da janela de observação (vazamento ou recorte errado)"
    return np.round(medicoes.horas.agg(["min", "max"]), 3).to_dict()
