"""A tabela de choque séptico do projeto, no schema `tcc`.

A mimic-code não tem uma tabela de choque séptico. A definição segue o Sepsis-3 (Singer et al., 2016;
Shankar-Hari et al., 2016), sem o critério da reposição volêmica (notebook 04, seção 4.3): numa estadia com
sepse (`tcc.sepsis3`), o choque começa quando há um lactato > `lactato_min` mmol/L na gasometria e um período de
vasopressor, com até `tolerancia_h` horas de diferença entre os dois.

O choque é procurado dentro da UTI, num período ligado ao episódio de sepse: de `antes_h` horas antes do mais cedo
entre a suspeita de infecção e o início da sepse até `depois_h` horas depois do primeiro entre a suspeita e o
`sofa_time`. O choque séptico é um subconjunto da sepse, então não começa antes dela: o lactato e o vasopressor
precisam estar a até `tolerancia_h` horas do início da sepse (`sepsis_onset_time`), ou depois dele, e o início do
choque é no mínimo o início da sepse. O início do choque é o mais tardio dos critérios (o lactato, o começo do
vasopressor e o início da sepse); se houver várias combinações, fica a mais cedo.

A tabela tem uma linha por estadia com sepse, com o `shock_onset_time` vazio nas sepses sem choque, e as marcações
do vasopressor e do lactato no período de busca.
"""

from src.db import executar

TABELA_CHOQUE = "tcc.choque"
TABELA_SEPSE = "tcc.sepsis3"

_SQL = """
CREATE SCHEMA IF NOT EXISTS tcc;
DROP TABLE IF EXISTS {tabela};
CREATE TABLE {tabela} AS
WITH s AS (
    -- O período de busca de cada sepse, dentro da UTI
    SELECT s.stay_id, i.subject_id, s.sofa_onset_time, s.sepsis_onset_time,
           LEAST(s.suspected_infection_time, s.sofa_time) AS first_criterion_time,
           GREATEST(i.intime, LEAST(s.suspected_infection_time, s.sepsis_onset_time) - INTERVAL '{antes_h} hours') AS search_start,
           LEAST(i.outtime, LEAST(s.suspected_infection_time, s.sofa_time) + INTERVAL '{depois_h} hours') AS search_end
    FROM {tabela_sepse} s
    JOIN mimiciv_icu.icustays i USING (stay_id)
), lactato AS (
    -- Todas as medições de lactato da gasometria no período de busca
    SELECT s.stay_id, s.sepsis_onset_time, b.charttime, b.lactate
    FROM s
    JOIN mimiciv_derived.bg b
      ON b.subject_id = s.subject_id
     AND b.lactate IS NOT NULL
     AND b.charttime BETWEEN s.search_start AND s.search_end{uniao_chartevents}
), candidatos AS (
    -- Para cada lactato alto, o começo do primeiro período de vasopressor a até tolerancia_h dele; o lactato e o
    -- vasopressor precisam estar a até tolerancia_h do início da sepse, ou depois dele
    SELECT l.stay_id, l.sepsis_onset_time, l.charttime, MIN(n.starttime) AS inicio_vasopressor
    FROM lactato l
    JOIN mimiciv_derived.norepinephrine_equivalent_dose n
      ON n.stay_id = l.stay_id
     AND n.starttime <= l.charttime + INTERVAL '{tolerancia_h} hours'
     AND n.endtime >= l.charttime - INTERVAL '{tolerancia_h} hours'{vasopressor_perto_da_sepse}
    WHERE l.lactate > {lactato_min}{lactato_perto_da_sepse}
    GROUP BY l.stay_id, l.sepsis_onset_time, l.charttime
), choque AS (
    -- O choque começa quando os três critérios estão presentes: a sepse, o lactato alto e o vasopressor
    SELECT stay_id, MIN(GREATEST(charttime, inicio_vasopressor{e_sepse})) AS shock_onset_time
    FROM candidatos
    GROUP BY stay_id
), vasopressor AS (
    SELECT DISTINCT s.stay_id
    FROM s
    JOIN mimiciv_derived.norepinephrine_equivalent_dose n
      ON n.stay_id = s.stay_id AND n.starttime <= s.search_end AND n.endtime >= s.search_start
)
SELECT s.stay_id, s.subject_id, s.first_criterion_time, s.sofa_onset_time, s.sepsis_onset_time,
       s.search_start, s.search_end,
       v.stay_id IS NOT NULL AS vasopressor_used,
       EXISTS (SELECT 1 FROM lactato l WHERE l.stay_id = s.stay_id) AS lactate_measured,
       EXISTS (SELECT 1 FROM lactato l WHERE l.stay_id = s.stay_id AND l.lactate > {lactato_min}) AS lactate_high,
       c.shock_onset_time
FROM s
LEFT JOIN vasopressor v USING (stay_id)
LEFT JOIN choque c USING (stay_id);
"""


# O lactato anotado pela enfermagem ("Lactic Acid"), só nas comparações: a definição usa o da gasometria
_UNIAO_CHARTEVENTS = """
    UNION ALL
    SELECT s.stay_id, s.sepsis_onset_time, ce.charttime, ce.valuenum
    FROM s
    JOIN mimiciv_icu.chartevents ce
      ON ce.stay_id = s.stay_id
     AND ce.itemid = 225668
     AND ce.valuenum IS NOT NULL
     AND ce.charttime BETWEEN s.search_start AND s.search_end"""


def criar_tabela_choque(lactato_min=2, tolerancia_h=6, antes_h=24, depois_h=72, tabela=TABELA_CHOQUE,
                        lactato_chartevents=False, nunca_antes_da_sepse=True):
    """Cria (ou recria) a tabela de choque séptico a partir da `tcc.sepsis3` e devolve o nome dela.

    Os parâmetros padrão são os da definição do projeto. Os outros servem às comparações do notebook 05 (seção 5.2.4),
    sempre numa `tabela` à parte, sem mexer na principal:
    - `lactato_chartevents=True` soma ao lactato da gasometria o anotado na `chartevents` (item 225668). A consulta lê
      a `chartevents`, e leva alguns minutos;
    - `nunca_antes_da_sepse=False` tira a regra de o choque não começar antes da sepse: o lactato e o vasopressor
      deixam de precisar estar perto do início da sepse, e o início do choque deixa de ser limitado por ele.
    """
    perto = nunca_antes_da_sepse
    executar(_SQL.format(
        tabela=tabela, tabela_sepse=TABELA_SEPSE, lactato_min=float(lactato_min),
        tolerancia_h=int(tolerancia_h), antes_h=int(antes_h), depois_h=int(depois_h),
        uniao_chartevents=_UNIAO_CHARTEVENTS if lactato_chartevents else "",
        vasopressor_perto_da_sepse=f"\n     AND n.endtime >= l.sepsis_onset_time - INTERVAL '{int(tolerancia_h)} hours'" if perto else "",
        lactato_perto_da_sepse=f"\n      AND l.charttime >= l.sepsis_onset_time - INTERVAL '{int(tolerancia_h)} hours'" if perto else "",
        e_sepse=", sepsis_onset_time" if perto else ""))
    return tabela


def apagar_tabela_choque(tabela):
    """Apaga uma tabela de choque criada à parte (nunca a principal)."""
    assert tabela != TABELA_CHOQUE, "a tabela principal não é apagada"
    executar(f"DROP TABLE IF EXISTS {tabela}")
