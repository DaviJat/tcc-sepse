"""Tabela de sepse (Sepsis-3) do projeto, com duas definições da suspeita de infecção.

A lógica segue a `sepsis3` da mimic-code (suspicion_of_infection.sql e sepsis3.sql):
antibiótico iniciado na UTI e cultura com até 72h (cultura antes) ou 24h (antibiótico
antes) de diferença; o momento da suspeita é o primeiro dos dois; a disfunção é a
primeira hora com SOFA >= 2 entre 48h antes e 24h depois da suspeita; fica a suspeita
mais antiga de cada estadia. Só muda o que conta como suspeita:

- "mimic": a definição da mimic-code. Qualquer via (menos tópica, ocular e otológica)
  e qualquer cultura. Reproduz a mimiciv_derived.sepsis3 e serve de conferência e de
  análise de sensibilidade.
- "physionet": no estilo do PhysioNet/CinC Challenge 2019 [Reyna et al. 2020]. Só
  antibiótico intravenoso, só hemocultura, e o antibiótico IV continua por 72h: há um
  antibiótico IV ativo em cada um dos 3 dias a partir do início, ou em todos os dias
  até o óbito [Rockenschaub et al. 2023]. Exclui a profilaxia cirúrgica (curta) e as
  culturas de rastreamento (não são de sangue) sem uma lista de nomes.

A tabela fica no schema `tcc` do banco, com as mesmas colunas da mimiciv_derived.sepsis3,
mais o antibiótico e a amostra que caracterizaram a suspeita e o `sofa_onset_time`: o início do
episódio contínuo de SOFA >= 2 que contém o `sofa_time` (o t0 do modelo de sepse, decisão 23).
Ele só difere do `sofa_time` quando o SOFA >= 2 já vinha de antes da janela da suspeita: aí o
`sofa_time` cai na borda da janela (48h antes da suspeita) e o `sofa_onset_time` recua até a
hora em que o SOFA passou a 2.

O `inicio_sepse` é o t0 dos modelos: o `sofa_onset_time` menos 1h. Cada linha do SOFA horário da
mimic-code marca o fim da hora (`endtime`) e resume os dados da hora que termina nele; os dados que
levam o SOFA a 2 chegam em algum momento dessa hora. Com o t0 no fim da hora, a janela com o momento da
predição dentro dela era positiva e já via parte desses dados; com o t0 no início da hora, essa janela
fica depois do evento e sai do modelo. `criar_tabela_suspeita` guarda,
com os mesmos filtros, todas as suspeitas de infecção, inclusive as sem SOFA >= 2 na janela.
"""

from src.db import executar

VIAS_INTRAVENOSAS = ("IV", "PB", "IV DRIP", "IV BOLUS", "IV INFUSION")
HEMOCULTURAS = ("BLOOD CULTURE", "BLOOD CULTURE ( MYCO/F LYTIC BOTTLE)")

_FILTROS = {
    "mimic": {"antibiotico": "TRUE", "cultura": "TRUE", "duracao": "TRUE"},
    "physionet": {
        "antibiotico": "abx.route IN ({})".format(", ".join(f"'{v}'" for v in VIAS_INTRAVENOSAS)),
        "cultura": "spec_type_desc IN ({})".format(", ".join(f"'{c}'" for c in HEMOCULTURAS)),
        # Cada dia precisa de um antibiótico IV ativo, a não ser que o óbito venha antes do dia começar
        "duracao": """c.dia1
            AND (c.dia2 OR c.deathtime < soi.antibiotic_time + INTERVAL '24' HOUR)
            AND (c.dia3 OR c.deathtime < soi.antibiotic_time + INTERVAL '48' HOUR)""",
    },
}

# Os passos comuns às duas tabelas: antibióticos, culturas, suspeita, cobertura do antibiótico e SOFA
_CTES = """
WITH {cte_proxima}ab_tbl AS (
    SELECT abx.subject_id, abx.hadm_id, {stay_id_antibiotico} AS stay_id, abx.antibiotic, abx.route,
           abx.starttime AS antibiotic_time,
           DATE_TRUNC('day', abx.starttime) AS antibiotic_date,
           ROW_NUMBER() OVER (
               PARTITION BY abx.subject_id
               ORDER BY abx.starttime, abx.stoptime, abx.antibiotic, abx.hadm_id, abx.stay_id
           ) AS ab_id
    FROM mimiciv_derived.antibiotic abx{juncao_proxima}
    WHERE {filtro_antibiotico}
), me AS (
    -- Uma linha por amostra enviada à microbiologia
    SELECT micro_specimen_id,
           MAX(subject_id) AS subject_id,
           CAST(MAX(chartdate) AS DATE) AS chartdate,
           MAX(charttime) AS charttime,
           MAX(spec_type_desc) AS spec_type_desc,
           MAX(CASE WHEN org_name IS NOT NULL AND org_itemid NOT IN (90856, 90760)
                         AND org_name <> '' AND org_name <> 'CANCELLED' THEN 1 ELSE 0 END) AS positiveculture
    FROM mimiciv_hosp.microbiologyevents
    WHERE {filtro_cultura}
    GROUP BY micro_specimen_id
), me_then_ab AS (
    -- Cultura antes do antibiótico, com o antibiótico em até 72h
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
    -- Antibiótico antes da cultura, com a cultura em até 24h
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
    -- Suspeita de infecção: só os antibióticos da UTI com uma cultura associada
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
    -- Para cada suspeita, se há antibiótico IV ativo em cada um dos 3 dias a partir do início
    -- (qualquer antibiótico IV do paciente, porque a troca de antibiótico é comum)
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
     AND iv.route IN ({vias_iv})
     AND iv.starttime < soi.antibiotic_time + INTERVAL '72' HOUR
     AND iv.stoptime > soi.antibiotic_time
    GROUP BY soi.subject_id, soi.ab_id
), sofa AS (
    SELECT stay_id, endtime, sofa_24hours AS sofa_score,
           respiration_24hours AS respiration, coagulation_24hours AS coagulation,
           liver_24hours AS liver, cardiovascular_24hours AS cardiovascular,
           cns_24hours AS cns, renal_24hours AS renal
    FROM mimiciv_derived.sofa
    WHERE sofa_24hours >= 2
)"""

_SQL = """
DROP TABLE IF EXISTS {tabela};
CREATE TABLE {tabela} AS
""" + _CTES + """, s1 AS (
    -- Cruzamento com o SOFA >= 2 entre 48h antes e 24h depois da suspeita
    SELECT soi.*, sofa.endtime, sofa.sofa_score, sofa.respiration, sofa.coagulation, sofa.liver,
           sofa.cardiovascular, sofa.cns, sofa.renal,
           ROW_NUMBER() OVER (
               PARTITION BY soi.stay_id
               ORDER BY soi.suspected_infection_time, soi.antibiotic_time, soi.culture_time, sofa.endtime
           ) AS rn_sus
    FROM soi
    JOIN cobertura c ON c.subject_id = soi.subject_id AND c.ab_id = soi.ab_id
    JOIN sofa
      ON sofa.stay_id = soi.stay_id
     AND sofa.endtime >= soi.suspected_infection_time - INTERVAL '48' HOUR
     AND sofa.endtime <= soi.suspected_infection_time + INTERVAL '24' HOUR
    WHERE {filtro_duracao}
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
       ep.inicio_episodio - INTERVAL '1' HOUR AS inicio_sepse
FROM s1
JOIN episodio ep ON ep.stay_id = s1.stay_id AND ep.endtime = s1.endtime
WHERE s1.rn_sus = 1;
"""

# Todas as suspeitas de infecção da definição, com ou sem SOFA >= 2 por perto (uma linha por antibiótico)
_SQL_SUSPEITA = """
DROP TABLE IF EXISTS {tabela};
CREATE TABLE {tabela} AS
""" + _CTES + """
SELECT soi.subject_id, soi.hadm_id, soi.stay_id, soi.ab_id, soi.antibiotic, soi.antibiotic_time,
       soi.culture_time, soi.suspected_infection_time, soi.specimen, soi.positive_culture
FROM soi
JOIN cobertura c ON c.subject_id = soi.subject_id AND c.ab_id = soi.ab_id
WHERE {filtro_duracao};
"""


# A estadia de cada antibiótico. Como na mimic-code, só conta o antibiótico iniciado durante a estadia
# na UTI; com `ligar_pela_internacao`, qualquer antibiótico iniciado fora de uma estadia (no pronto-socorro,
# na enfermaria ou entre duas estadias), sem limite de antecedência, passa a contar para a próxima
# estadia de UTI da mesma internação. A versão da mimic-code para a MIMIC-III também ligava pela
# internação, mas de outro jeito: cada estadia recebia todas as prescrições da internação
_LIGACAO = {
    False: {"cte_proxima": "", "juncao_proxima": "", "stay_id_antibiotico": "abx.stay_id"},
    True: {
        # A próxima estadia de UTI da mesma internação, uma vez para cada par (internação, início do antibiótico)
        "cte_proxima": """proxima AS (
    SELECT DISTINCT ON (a.hadm_id, a.starttime) a.hadm_id, a.starttime, ie.stay_id
    FROM (SELECT DISTINCT hadm_id, starttime FROM mimiciv_derived.antibiotic WHERE stay_id IS NULL) a
    JOIN mimiciv_icu.icustays ie ON ie.hadm_id = a.hadm_id AND ie.intime > a.starttime
    ORDER BY a.hadm_id, a.starttime, ie.intime
), """,
        "juncao_proxima": """
    LEFT JOIN proxima ON abx.stay_id IS NULL AND proxima.hadm_id = abx.hadm_id AND proxima.starttime = abx.starttime""",
        "stay_id_antibiotico": "COALESCE(abx.stay_id, proxima.stay_id)",
    },
}


def _criar(sql, tabela, definicao, ligar_pela_internacao):
    filtros = _FILTROS[definicao]
    executar("CREATE SCHEMA IF NOT EXISTS tcc;" + sql.format(
        tabela=tabela,
        **_LIGACAO[ligar_pela_internacao],
        filtro_antibiotico=filtros["antibiotico"],
        filtro_cultura=filtros["cultura"],
        filtro_duracao=filtros["duracao"],
        vias_iv=", ".join(f"'{v}'" for v in VIAS_INTRAVENOSAS),
    ))
    return tabela


def _nome(prefixo, definicao, ligar_pela_internacao):
    return f"tcc.{prefixo}_{definicao}" + ("_internacao" if ligar_pela_internacao else "")


def criar_tabela_sepse(definicao, ligar_pela_internacao=False):
    """Cria (ou recria) a tabela de sepse da definição escolhida e devolve o nome dela.

    `definicao` é "physionet" (a principal) ou "mimic" (a da mimic-code). Com
    `ligar_pela_internacao=True`, o antibiótico iniciado antes da UTI conta para a próxima estadia
    da mesma internação, e a tabela ganha o sufixo `_internacao`.
    """
    tabela = _nome("sepsis3", definicao, ligar_pela_internacao)
    return _criar(_SQL, tabela, definicao, ligar_pela_internacao)


def criar_tabela_suspeita(definicao, ligar_pela_internacao=False):
    """Cria (ou recria) a tabela com todas as suspeitas de infecção da definição e devolve o nome dela.

    São os mesmos filtros da tabela de sepse (antibiótico iniciado na UTI, cultura, duração do
    antibiótico), sem exigir o SOFA >= 2: uma linha por antibiótico que caracterizou uma suspeita.
    """
    tabela = _nome("suspeita", definicao, ligar_pela_internacao)
    return _criar(_SQL_SUSPEITA, tabela, definicao, ligar_pela_internacao)
