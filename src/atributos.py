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


# Faixas válidas de cada variável (decisão 15). Fora delas, a medição é descartada (vira ausente),
# e não cortada no limite. Fontes: máximos e faixas de laboratório do ricu [van de Water et al. 2024];
# faixas válidas do benchmark de Harutyunyan et al. (2019); os mínimos dos sinais vitais e as faixas
# marcadas com "projeto" são escolhas do projeto, para separar artefato de paciente grave.
LIMITES = {
    # sinais vitais
    "fc": (20, 300),             # ricu (máx); projeto (mín)
    "pas": (30, 300),            # ricu (máx); projeto (mín)
    "pad": (10, 200),            # ricu (máx); projeto (mín)
    "pam": (20, 250),            # ricu (máx); projeto (mín)
    "fr": (4, 120),              # ricu (máx); projeto (mín)
    "temp": (32, 42),            # ricu
    "spo2": (50, 100),           # ricu
    "gcs": (3, 15),              # definição da escala
    # química
    "creatinina": (0.1, 15),     # ricu (máx); Harutyunyan (mín)
    "ureia": (1, 200),           # ricu (máx); projeto (mín)
    "sodio": (110, 165),         # ricu
    "potassio": (1.5, 10),       # ricu (máx); projeto (mín)
    "cloreto": (50, 175),        # Harutyunyan
    "bicarbonato": (5, 50),      # ricu
    "anion_gap": (5, 50),        # Harutyunyan
    "glicose": (20, 1000),       # ricu (máx); projeto (mín)
    "albumina": (0.6, 6),        # ricu (máx); Harutyunyan (mín)
    # hemograma
    "plaquetas": (5, 1200),      # ricu
    "leucocitos": (0.1, 500),    # projeto
    "hemoglobina": (4, 18),      # ricu
    # coagulação e enzimas
    "inr": (0.5, 20),            # projeto
    "ptt": (18.8, 150),          # Harutyunyan
    "bilirrubina": (0.1, 60),    # Harutyunyan
    "alt": (2, 10000),           # Harutyunyan
    "ast": (6, 20000),           # Harutyunyan
    # gasometria
    "ph": (6.8, 8),              # ricu
    "pao2": (40, 600),           # ricu
    "paco2": (10, 150),          # ricu
    "excesso_base": (-40, 40),   # projeto
    "pao2_fio2": (20, 800),      # projeto
    "lactato": (0.1, 30),        # Harutyunyan
}


def aplicar_limites(medicoes, variaveis):
    """Descarta (troca por ausente) os valores fora das faixas de LIMITES e conta quantos saíram."""
    medicoes = medicoes.copy()
    removidos = {}
    for v in variaveis:
        minimo, maximo = LIMITES[v]
        fora = medicoes[v].notna() & ((medicoes[v] < minimo) | (medicoes[v] > maximo))
        removidos[v] = int(fora.sum())
        medicoes.loc[fora, v] = np.nan
    total = medicoes[variaveis].notna().sum() + pd.Series(removidos)
    return medicoes, pd.DataFrame({"medições": total, "removidas": pd.Series(removidos)})


# Exames de laboratório: tabela da mimic-code -> {coluna da tabela: nome no projeto}
EXAMES = {
    "chemistry": {"creatinine": "creatinina", "bun": "ureia", "sodium": "sodio", "potassium": "potassio",
                  "chloride": "cloreto", "bicarbonate": "bicarbonato", "aniongap": "anion_gap",
                  "glucose": "glicose", "albumin": "albumina"},
    "complete_blood_count": {"platelet": "plaquetas", "wbc": "leucocitos", "hemoglobin": "hemoglobina"},
    "coagulation": {"inr": "inr", "ptt": "ptt"},
    "enzyme": {"bilirubin_total": "bilirrubina", "alt": "alt", "ast": "ast"},
}


def consultar_exames(sql, tabela_janelas, tabela, colunas, horas_antes):
    """Exames de uma tabela da mimic-code cujo **resultado** saiu antes do t_pred (decisão 13).

    A coleta (`charttime`) precisa estar nas `horas_antes` anteriores ao t_pred, e o resultado
    (o maior `storetime` da amostra na `labevents`, ligado pelo `specimen_id`) precisa ter saído
    antes do t_pred. A coluna `horas` é o horário do resultado em relação ao t_pred.
    """
    selecao = ", ".join(f"x.{c} AS {n}" for c, n in colunas.items())
    return sql(f"""
        WITH ex AS (
            SELECT j.janela_id, j.t_pred, x.specimen_id, {selecao}
            FROM {tabela_janelas} j
            JOIN mimiciv_derived.{tabela} x
              ON x.hadm_id = j.hadm_id
             AND x.charttime >= j.t_pred - make_interval(hours => :horas)
             AND x.charttime <  j.t_pred
        ), resultado AS (
            SELECT specimen_id, max(storetime) AS storetime
            FROM mimiciv_hosp.labevents
            WHERE specimen_id IN (SELECT specimen_id FROM ex)
            GROUP BY specimen_id
        )
        SELECT ex.janela_id, extract(epoch FROM r.storetime - ex.t_pred) / 3600 AS horas, {", ".join(colunas.values())}
        FROM ex JOIN resultado r USING (specimen_id)
        WHERE r.storetime < ex.t_pred
    """, horas=horas_antes)
