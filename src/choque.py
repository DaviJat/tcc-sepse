"""Tabela de choque séptico do projeto: sepse + vasopressor + lactato > 2 mmol/L.

A mimic-code não tem uma tabela de choque séptico. A definição segue o Sepsis-3 [Singer et al. 2016;
Shankar-Hari et al. 2016], sem o critério da reposição volêmica (decisão 5): numa estadia com sepse,
o choque começa quando há, ao mesmo tempo, um lactato > 2 mmol/L e um período de vasopressor, com até
`tolerancia_h` horas de diferença entre os dois. O choque é procurado dentro da UTI, de `antes_h` horas
antes do início da sepse até `depois_h` horas depois do t0 da sepse da mimic-code (o primeiro entre a
suspeita de infecção e o SOFA >= 2). O início da busca usa o mais cedo entre a suspeita e o início do
episódio de SOFA >= 2: o episódio pode começar mais de `antes_h` horas antes da suspeita (decisão 23), e
a busca ancorada só na suspeita deixava de fora o lactato desse trecho, com o paciente já em sepse.
O t0 do choque é o mais tardio dos critérios; se houver várias combinações, fica a mais cedo.

O choque séptico é um subconjunto da sepse, então não começa antes dela (decisão 28): o t0 do choque é
no mínimo o início da sepse do modelo de sepse (`inicio_sepse`, decisão 23), e o lactato e o período
de vasopressor precisam estar a até `tolerancia_h` horas desse início, ou depois dele. Sem essa regra,
23% dos choques começavam antes da sepse, quase todos por menos de 1h: o SOFA é horário e marca o fim
da hora, e o vasopressor iniciado no meio da hora vinha antes do início do episódio de SOFA >= 2.

A tabela tem uma linha por estadia com sepse, com o t0 do choque vazio nas sepses sem choque, e as
marcações usadas na decisão 6 (vasopressor e lactato no período de busca).
"""

from src.db import executar

_SQL = """
DROP TABLE IF EXISTS {tabela};
CREATE TABLE {tabela} AS
WITH s AS (
    SELECT s.stay_id, i.subject_id, s.sofa_onset_time, s.inicio_sepse,
           LEAST(s.suspected_infection_time, s.sofa_time) AS t0_sepse_primeiro,
           GREATEST(i.intime, LEAST(s.suspected_infection_time, s.inicio_sepse) - INTERVAL '{antes_h} hours') AS inicio_busca,
           LEAST(i.outtime, LEAST(s.suspected_infection_time, s.sofa_time) + INTERVAL '{depois_h} hours') AS fim_busca
    FROM {tabela_sepse} s
    JOIN mimiciv_icu.icustays i USING (stay_id)
), lactato AS (
    -- todas as medições de lactato dentro da UTI, no período de busca
    SELECT s.stay_id, s.inicio_sepse, b.charttime, b.lactate
    FROM s
    JOIN mimiciv_derived.bg b
      ON b.subject_id = s.subject_id
     AND b.lactate IS NOT NULL
     AND b.charttime BETWEEN s.inicio_busca AND s.fim_busca
), candidatos AS (
    -- para cada lactato alto, o início do primeiro período de vasopressor a até tolerancia_h dele; o lactato
    -- e o vasopressor precisam estar a até tolerancia_h do início da sepse, ou depois dele (decisão 28)
    SELECT l.stay_id, l.inicio_sepse, l.charttime, MIN(n.starttime) AS inicio_vasopressor
    FROM lactato l
    JOIN mimiciv_derived.norepinephrine_equivalent_dose n
      ON n.stay_id = l.stay_id
     AND n.starttime <= l.charttime + INTERVAL '{tolerancia_h} hours'
     AND n.endtime >= l.charttime - INTERVAL '{tolerancia_h} hours'
     AND n.endtime >= l.inicio_sepse - INTERVAL '{tolerancia_h} hours'
    WHERE l.lactate > {lactato_min}
      AND l.charttime >= l.inicio_sepse - INTERVAL '{tolerancia_h} hours'
    GROUP BY l.stay_id, l.inicio_sepse, l.charttime
), choque AS (
    -- o choque começa quando os três critérios estão presentes: a sepse, o lactato alto e o vasopressor
    SELECT stay_id, MIN(GREATEST(charttime, inicio_vasopressor, inicio_sepse)) AS t0_choque
    FROM candidatos
    GROUP BY stay_id
), vasopressor AS (
    SELECT DISTINCT s.stay_id
    FROM s
    JOIN mimiciv_derived.norepinephrine_equivalent_dose n
      ON n.stay_id = s.stay_id AND n.starttime <= s.fim_busca AND n.endtime >= s.inicio_busca
)
SELECT s.stay_id, s.subject_id, s.t0_sepse_primeiro, s.sofa_onset_time, s.inicio_sepse, s.inicio_busca, s.fim_busca,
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
    `t0_sepse_primeiro` (a âncora do fim do período de busca), `sofa_onset_time` (o início do episódio de
    SOFA >= 2), `inicio_sepse` (o t0 do modelo de sepse, o limite inferior do t0 do choque), o início e o
    fim do período de busca, `usou_vasopressor`, `lactato_medido`
    e `lactato_alto` no período de busca, e `t0_choque` (vazio nas sepses sem choque). O `sufixo` cria
    uma tabela à parte (por exemplo, para comparar outros parâmetros sem mexer na tabela principal).
    """
    tabela = tabela_sepse.replace("sepsis3_", "choque_") + sufixo
    executar(_SQL.format(tabela=tabela, tabela_sepse=tabela_sepse, lactato_min=float(lactato_min),
                         tolerancia_h=int(tolerancia_h), antes_h=int(antes_h), depois_h=int(depois_h)))
    return tabela
