"""Tabela de choque séptico do projeto: sepse + vasopressor + lactato > 2 mmol/L.

A mimic-code não tem uma tabela de choque séptico. A definição segue o Sepsis-3 [Singer et al. 2016;
Shankar-Hari et al. 2016], sem o critério da reposição volêmica (decisão 5): numa estadia com sepse,
o choque começa quando há, ao mesmo tempo, um lactato > 2 mmol/L e um período de vasopressor, com até
`tolerancia_h` horas de diferença entre os dois. O choque é procurado dentro da UTI, de `antes_h` horas
antes a `depois_h` horas depois do t0 da sepse (o primeiro entre a suspeita de infecção e o SOFA >= 2).
O t0 do choque é o mais tardio dos dois critérios; se houver várias combinações, fica a mais cedo.

A tabela tem uma linha por estadia com sepse, com o t0 do choque vazio nas sepses sem choque, e as
marcações usadas na decisão 6 (vasopressor e lactato no período de busca).
"""

from src.db import executar

_SQL = """
DROP TABLE IF EXISTS {tabela};
CREATE TABLE {tabela} AS
WITH s AS (
    SELECT s.stay_id, i.subject_id,
           LEAST(s.suspected_infection_time, s.sofa_time) AS t0_sepse_primeiro,
           GREATEST(i.intime, LEAST(s.suspected_infection_time, s.sofa_time) - INTERVAL '{antes_h} hours') AS inicio_busca,
           LEAST(i.outtime, LEAST(s.suspected_infection_time, s.sofa_time) + INTERVAL '{depois_h} hours') AS fim_busca
    FROM {tabela_sepse} s
    JOIN mimiciv_icu.icustays i USING (stay_id)
), lactato AS (
    -- todas as medições de lactato dentro da UTI, no período de busca
    SELECT s.stay_id, b.charttime, b.lactate
    FROM s
    JOIN mimiciv_derived.bg b
      ON b.subject_id = s.subject_id
     AND b.lactate IS NOT NULL
     AND b.charttime BETWEEN s.inicio_busca AND s.fim_busca
), candidatos AS (
    -- para cada lactato alto, o início do primeiro período de vasopressor a até tolerancia_h dele
    SELECT l.stay_id, l.charttime, MIN(n.starttime) AS inicio_vasopressor
    FROM lactato l
    JOIN mimiciv_derived.norepinephrine_equivalent_dose n
      ON n.stay_id = l.stay_id
     AND n.starttime <= l.charttime + INTERVAL '{tolerancia_h} hours'
     AND n.endtime >= l.charttime - INTERVAL '{tolerancia_h} hours'
    WHERE l.lactate > {lactato_min}
    GROUP BY l.stay_id, l.charttime
), choque AS (
    SELECT stay_id, MIN(GREATEST(charttime, inicio_vasopressor)) AS t0_choque
    FROM candidatos
    GROUP BY stay_id
), vasopressor AS (
    SELECT DISTINCT s.stay_id
    FROM s
    JOIN mimiciv_derived.norepinephrine_equivalent_dose n
      ON n.stay_id = s.stay_id AND n.starttime <= s.fim_busca AND n.endtime >= s.inicio_busca
)
SELECT s.stay_id, s.subject_id, s.t0_sepse_primeiro, s.inicio_busca, s.fim_busca,
       v.stay_id IS NOT NULL AS usou_vasopressor,
       EXISTS (SELECT 1 FROM lactato l WHERE l.stay_id = s.stay_id) AS lactato_medido,
       EXISTS (SELECT 1 FROM lactato l WHERE l.stay_id = s.stay_id AND l.lactate > {lactato_min}) AS lactato_alto,
       c.t0_choque
FROM s
LEFT JOIN vasopressor v USING (stay_id)
LEFT JOIN choque c USING (stay_id);
"""


def criar_tabela_choque(tabela_sepse, lactato_min=2, tolerancia_h=6, antes_h=24, depois_h=72, sufixo=""):
    """Cria (ou recria) a tabela de choque a partir de uma tabela de sepse e devolve o nome dela.

    O nome segue o da tabela de sepse: `tcc.sepsis3_physionet` gera `tcc.choque_physionet`. Colunas:
    `t0_sepse_primeiro`, o início e o fim do período de busca, `usou_vasopressor`, `lactato_medido`
    e `lactato_alto` no período de busca, e `t0_choque` (vazio nas sepses sem choque). O `sufixo` cria
    uma tabela à parte (por exemplo, para comparar outros parâmetros sem mexer na tabela principal).
    """
    tabela = tabela_sepse.replace("sepsis3_", "choque_") + sufixo
    executar(_SQL.format(tabela=tabela, tabela_sepse=tabela_sepse, lactato_min=float(lactato_min),
                         tolerancia_h=int(tolerancia_h), antes_h=int(antes_h), depois_h=int(depois_h)))
    return tabela
