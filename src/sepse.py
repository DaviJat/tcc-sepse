"""A tabela de sepse (Sepsis-3) do projeto, no schema `tcc`.

Segue a `sepsis3` da mimic-code (suspicion_of_infection.sql e sepsis3.sql), passo a passo, e muda só o que
conta como suspeita de infecção (notebook 02, seção 2.3):

- só antibiótico intravenoso e só hemocultura;
- algum antibiótico intravenoso ativo em cada um dos 3 dias a partir do início do antibiótico da suspeita,
  ou em todos os dias até o óbito;
- o antibiótico iniciado antes da UTI (pronto-socorro, enfermaria, entre duas estadias) conta para a
  próxima estadia de UTI da mesma internação.

O resto é igual à mimic-code: a cultura até 72 h antes ou 24 h depois do antibiótico, o momento da suspeita
como o primeiro dos dois, o SOFA >= 2 entre 48 h antes e 24 h depois da suspeita e a suspeita mais antiga
de cada estadia.

Além das colunas da `sepsis3`, a tabela guarda o antibiótico e a amostra da suspeita e duas colunas sobre o
início da sepse, usadas pelo modelo:

- `sofa_onset_time`: o início do episódio contínuo de SOFA >= 2 que contém o `sofa_time`. Só difere do
  `sofa_time` quando o SOFA >= 2 já vinha de antes da janela da suspeita;
- `sepsis_onset_time`: uma hora antes do `sofa_onset_time`. Cada linha do SOFA horário marca o fim da hora,
  e os dados que levam o SOFA a 2 chegam durante ela; o início da sepse é o começo dessa hora.
"""

from src.db import executar, sql

TABELA_SEPSE = "tcc.sepsis3"

VIAS_IV = ("IV", "PB", "IV DRIP", "IV BOLUS", "IV INFUSION")
HEMOCULTURAS = ("BLOOD CULTURE", "BLOOD CULTURE ( MYCO/F LYTIC BOTTLE)")

_VIAS = ", ".join(f"'{v}'" for v in VIAS_IV)
_HEMOCULTURAS = ", ".join(f"'{c}'" for c in HEMOCULTURAS)

# Os passos até a suspeita de infecção, comuns à tabela de sepse e à lista de todas as suspeitas
_SUSPEITAS = f"""
WITH proxima AS (
    -- Para o antibiótico iniciado fora de uma estadia: a próxima estadia de UTI da mesma internação
    SELECT DISTINCT ON (a.hadm_id, a.starttime) a.hadm_id, a.starttime, ie.stay_id
    FROM (SELECT DISTINCT hadm_id, starttime FROM mimiciv_derived.antibiotic WHERE stay_id IS NULL) a
    JOIN mimiciv_icu.icustays ie ON ie.hadm_id = a.hadm_id AND ie.intime > a.starttime
    ORDER BY a.hadm_id, a.starttime, ie.intime
), ab_tbl AS (
    -- Os antibióticos intravenosos, cada um com a sua estadia de UTI
    SELECT abx.subject_id, abx.hadm_id, COALESCE(abx.stay_id, proxima.stay_id) AS stay_id,
           abx.antibiotic, abx.starttime AS antibiotic_time,
           DATE_TRUNC('day', abx.starttime) AS antibiotic_date,
           ROW_NUMBER() OVER (
               PARTITION BY abx.subject_id
               ORDER BY abx.starttime, abx.stoptime, abx.antibiotic, abx.hadm_id, abx.stay_id
           ) AS ab_id
    FROM mimiciv_derived.antibiotic abx
    LEFT JOIN proxima ON abx.stay_id IS NULL AND proxima.hadm_id = abx.hadm_id AND proxima.starttime = abx.starttime
    WHERE abx.route IN ({_VIAS})
), me AS (
    -- As hemoculturas, uma linha por amostra
    SELECT micro_specimen_id,
           MAX(subject_id) AS subject_id,
           CAST(MAX(chartdate) AS DATE) AS chartdate,
           MAX(charttime) AS charttime,
           MAX(spec_type_desc) AS spec_type_desc,
           MAX(CASE WHEN org_name IS NOT NULL AND org_itemid NOT IN (90856, 90760)
                         AND org_name <> '' AND org_name <> 'CANCELLED' THEN 1 ELSE 0 END) AS positiveculture
    FROM mimiciv_hosp.microbiologyevents
    WHERE spec_type_desc IN ({_HEMOCULTURAS})
    GROUP BY micro_specimen_id
), me_then_ab AS (
    -- Cultura antes do antibiótico, com o antibiótico em até 72 h
    SELECT ab_tbl.subject_id, ab_tbl.ab_id,
           COALESCE(me72.charttime, CAST(me72.chartdate AS TIMESTAMP)) AS last72_charttime,
           me72.positiveculture AS last72_positiveculture,
           me72.spec_type_desc AS last72_specimen,
           ROW_NUMBER() OVER (
               PARTITION BY ab_tbl.subject_id, ab_tbl.ab_id
               ORDER BY me72.chartdate NULLS FIRST, me72.charttime, me72.positiveculture DESC NULLS LAST,
                        me72.micro_specimen_id NULLS FIRST
           ) AS micro_seq
    FROM ab_tbl
    LEFT JOIN me me72
      ON ab_tbl.subject_id = me72.subject_id
     AND ((me72.charttime IS NOT NULL
           AND ab_tbl.antibiotic_time > me72.charttime
           AND ab_tbl.antibiotic_time <= me72.charttime + INTERVAL '72' HOUR)
       OR (me72.charttime IS NULL
           AND ab_tbl.antibiotic_date >= me72.chartdate
           AND ab_tbl.antibiotic_date <= me72.chartdate + INTERVAL '3 DAY'))
), ab_then_me AS (
    -- Antibiótico antes da cultura, com a cultura em até 24 h
    SELECT ab_tbl.subject_id, ab_tbl.ab_id,
           COALESCE(me24.charttime, CAST(me24.chartdate AS TIMESTAMP)) AS next24_charttime,
           me24.positiveculture AS next24_positiveculture,
           me24.spec_type_desc AS next24_specimen,
           ROW_NUMBER() OVER (
               PARTITION BY ab_tbl.subject_id, ab_tbl.ab_id
               ORDER BY me24.chartdate NULLS FIRST, me24.charttime, me24.positiveculture DESC NULLS LAST,
                        me24.micro_specimen_id NULLS FIRST
           ) AS micro_seq
    FROM ab_tbl
    LEFT JOIN me me24
      ON ab_tbl.subject_id = me24.subject_id
     AND ((me24.charttime IS NOT NULL
           AND ab_tbl.antibiotic_time >= me24.charttime - INTERVAL '24' HOUR
           AND ab_tbl.antibiotic_time < me24.charttime)
       OR (me24.charttime IS NULL
           AND ab_tbl.antibiotic_date >= me24.chartdate - INTERVAL '1 DAY'
           AND ab_tbl.antibiotic_date <= me24.chartdate))
), soi AS (
    -- O antibiótico com uma hemocultura associada; o momento da suspeita é o primeiro dos dois
    SELECT ab_tbl.subject_id, ab_tbl.hadm_id, ab_tbl.stay_id, ab_tbl.ab_id, ab_tbl.antibiotic,
           ab_tbl.antibiotic_time,
           COALESCE(me2ab.last72_charttime, ab_tbl.antibiotic_time) AS suspected_infection_time,
           COALESCE(me2ab.last72_charttime, ab2me.next24_charttime) AS culture_time,
           COALESCE(me2ab.last72_specimen, ab2me.next24_specimen) AS specimen,
           COALESCE(me2ab.last72_positiveculture, ab2me.next24_positiveculture) AS positive_culture
    FROM ab_tbl
    LEFT JOIN ab_then_me ab2me
      ON ab_tbl.subject_id = ab2me.subject_id AND ab_tbl.ab_id = ab2me.ab_id AND ab2me.micro_seq = 1
    LEFT JOIN me_then_ab me2ab
      ON ab_tbl.subject_id = me2ab.subject_id AND ab_tbl.ab_id = me2ab.ab_id AND me2ab.micro_seq = 1
    WHERE ab_tbl.stay_id IS NOT NULL
      AND (me2ab.last72_specimen IS NOT NULL OR ab2me.next24_specimen IS NOT NULL)
), cobertura AS (
    -- Se há algum antibiótico intravenoso do paciente ativo em cada um dos 3 dias a partir do início
    SELECT soi.subject_id, soi.ab_id, MAX(adm.deathtime) AS deathtime,
           BOOL_OR(iv.starttime < soi.antibiotic_time + INTERVAL '24' HOUR
                   AND iv.stoptime > soi.antibiotic_time) AS dia1,
           BOOL_OR(iv.starttime < soi.antibiotic_time + INTERVAL '48' HOUR
                   AND iv.stoptime > soi.antibiotic_time + INTERVAL '24' HOUR) AS dia2,
           BOOL_OR(iv.starttime < soi.antibiotic_time + INTERVAL '72' HOUR
                   AND iv.stoptime > soi.antibiotic_time + INTERVAL '48' HOUR) AS dia3
    FROM soi
    JOIN mimiciv_hosp.admissions adm ON adm.hadm_id = soi.hadm_id
    LEFT JOIN mimiciv_derived.antibiotic iv
      ON iv.subject_id = soi.subject_id
     AND iv.route IN ({_VIAS})
     AND iv.starttime < soi.antibiotic_time + INTERVAL '72' HOUR
     AND iv.stoptime > soi.antibiotic_time
    GROUP BY soi.subject_id, soi.ab_id
), suspeita AS (
    -- A suspeita de infecção do projeto: o antibiótico continua nos 3 dias, a não ser que o óbito venha antes
    SELECT soi.*
    FROM soi
    JOIN cobertura c ON c.subject_id = soi.subject_id AND c.ab_id = soi.ab_id
    WHERE c.dia1
      AND (c.dia2 OR c.deathtime < soi.antibiotic_time + INTERVAL '24' HOUR)
      AND (c.dia3 OR c.deathtime < soi.antibiotic_time + INTERVAL '48' HOUR)
)"""

_SQL_SEPSE = f"""
CREATE SCHEMA IF NOT EXISTS tcc;
DROP TABLE IF EXISTS {TABELA_SEPSE};
CREATE TABLE {TABELA_SEPSE} AS
""" + _SUSPEITAS + """, sofa AS (
    SELECT stay_id, endtime, sofa_24hours AS sofa_score,
           respiration_24hours AS respiration, coagulation_24hours AS coagulation,
           liver_24hours AS liver, cardiovascular_24hours AS cardiovascular,
           cns_24hours AS cns, renal_24hours AS renal
    FROM mimiciv_derived.sofa
    WHERE sofa_24hours >= 2
), s1 AS (
    -- O SOFA >= 2 entre 48 h antes e 24 h depois da suspeita; fica a suspeita mais antiga da estadia
    SELECT suspeita.*, sofa.endtime, sofa.sofa_score, sofa.respiration, sofa.coagulation, sofa.liver,
           sofa.cardiovascular, sofa.cns, sofa.renal,
           ROW_NUMBER() OVER (
               PARTITION BY suspeita.stay_id
               ORDER BY suspeita.suspected_infection_time, suspeita.antibiotic_time, suspeita.culture_time,
                        sofa.endtime
           ) AS rn_sus
    FROM suspeita
    JOIN sofa
      ON sofa.stay_id = suspeita.stay_id
     AND sofa.endtime >= suspeita.suspected_infection_time - INTERVAL '48' HOUR
     AND sofa.endtime <= suspeita.suspected_infection_time + INTERVAL '24' HOUR
), episodio AS (
    -- Para cada hora com SOFA >= 2, o início do episódio contínuo de SOFA >= 2 a que ela pertence:
    -- as horas com SOFA >= 2 depois da mesma última hora com SOFA < 2 formam um episódio
    SELECT stay_id, endtime, MIN(endtime) OVER (PARTITION BY stay_id, ultima_abaixo_de_2) AS inicio_episodio
    FROM (
        SELECT stay_id, endtime, sofa_24hours,
               MAX(CASE WHEN sofa_24hours < 2 THEN endtime END)
                   OVER (PARTITION BY stay_id ORDER BY endtime) AS ultima_abaixo_de_2
        FROM mimiciv_derived.sofa
    ) h
    WHERE sofa_24hours >= 2
)
SELECT s1.subject_id, s1.stay_id, s1.antibiotic_time, s1.culture_time, s1.suspected_infection_time,
       s1.endtime AS sofa_time, s1.sofa_score, s1.respiration, s1.coagulation, s1.liver, s1.cardiovascular,
       s1.cns, s1.renal, TRUE AS sepsis3, s1.antibiotic, s1.specimen, s1.positive_culture,
       ep.inicio_episodio AS sofa_onset_time,
       ep.inicio_episodio - INTERVAL '1' HOUR AS sepsis_onset_time
FROM s1
JOIN episodio ep ON ep.stay_id = s1.stay_id AND ep.endtime = s1.endtime
WHERE s1.rn_sus = 1;
"""


def criar_tabela_sepse():
    """Cria (ou recria) a tabela de sepse do projeto no schema `tcc` e devolve o nome dela."""
    executar(_SQL_SEPSE)
    return TABELA_SEPSE


def suspeitas_do_projeto():
    """Todas as suspeitas de infecção do projeto, com ou sem SOFA >= 2 por perto, sem gravar tabela.

    Uma linha por antibiótico que caracterizou uma suspeita.
    Notebook 03_tabela_da_sepse, seção 3.2.3.
    """
    return sql(_SUSPEITAS + """
        SELECT subject_id, hadm_id, stay_id, antibiotic, antibiotic_time, culture_time,
               suspected_infection_time, specimen, positive_culture
        FROM suspeita
    """)


COMPONENTES_SOFA = ["respiration", "coagulation", "liver", "cardiovascular", "cns", "renal"]
GRUPOS_DO_INICIO = ["primeira hora de SOFA da estadia", "só pela primeira medida", "misto",
                    "piora de componente já medido"]


def classificar_inicio_das_sepses(horas):
    """O que levou o SOFA a 2 no começo do episódio de cada sepse, pelas horas de `horas_de_sofa_ate_o_inicio`.

    Compara a hora do começo do episódio (`endtime` = `sofa_onset_time`) com a hora anterior. Os componentes que
    subiram são os de valor de 24 h maior no começo do que na hora anterior; um componente conta como **já medido**
    quando teve valor numa hora anterior da tabela, ou quando o valor de 24 h dele já era maior que zero na hora
    anterior. Grupos (`GRUPOS_DO_INICIO`):

    - primeira hora de SOFA da estadia: o episódio começa na primeira hora da tabela, sem hora anterior;
    - só pela primeira medida: nenhum dos componentes que subiram tinha medida antes;
    - misto: subiu um componente já medido e um medido pela primeira vez;
    - piora de componente já medido: todos os que subiram já tinham medida.

    Devolve uma linha por sepse, com o grupo e os componentes que subiram e que foram medidos pela primeira vez.
    """
    import numpy as np
    import pandas as pd
    inicio = horas[horas.endtime == horas.sofa_onset_time].set_index("stay_id")
    anterior = horas[horas.endtime == horas.sofa_onset_time - pd.Timedelta(hours=1)].set_index("stay_id")
    medido_antes = (horas[horas.endtime < horas.sofa_onset_time].groupby("stay_id")[COMPONENTES_SOFA]
                    .agg(lambda s: s.notna().any()))
    linhas = []
    for stay_id, linha in inicio.iterrows():
        if stay_id not in anterior.index:
            linhas.append({"stay_id": stay_id, "grupo": GRUPOS_DO_INICIO[0], "subiram": [], "novos": []})
            continue
        antes = anterior.loc[stay_id]
        ja = (medido_antes.loc[stay_id] if stay_id in medido_antes.index
              else pd.Series(False, index=COMPONENTES_SOFA))
        subiram = [c for c in COMPONENTES_SOFA if linha[f"{c}_24hours"] > antes[f"{c}_24hours"]]
        novos = [c for c in subiram if not ja[c] and antes[f"{c}_24hours"] == 0]
        grupo = ("sem componente que subiu" if not subiram else GRUPOS_DO_INICIO[1] if len(novos) == len(subiram)
                 else GRUPOS_DO_INICIO[2] if novos else GRUPOS_DO_INICIO[3])
        linhas.append({"stay_id": stay_id, "grupo": grupo, "subiram": subiram, "novos": novos})
    return pd.DataFrame(linhas)
