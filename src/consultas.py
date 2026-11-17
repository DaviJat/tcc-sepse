"""Consultas ao banco usadas pelos notebooks.

Cada função devolve um DataFrame e indica, na docstring, o notebook e a seção que a usam.

| Função                   | Notebook                       | Seção |
|--------------------------|--------------------------------|-------|
| `contagens_da_mimic`     | 01_exploracao_das_tabelas      | 1.1   |
| `estadias_por_paciente`  | 01_exploracao_das_tabelas      | 1.1   |
| `estadia_de_exemplo`     | 01_exploracao_das_tabelas      | 1.3   |
| `tabelas_da_estadia`     | 01_exploracao_das_tabelas      | 1.4 a 1.9 |
| `intervalos_entre_medicoes` | 01_exploracao_das_tabelas   | 1.12  |
| `sepsis3_mimic`          | 02_definicao_da_sepse          | 2.1.2 |
| `estadias_uti`           | 02_definicao_da_sepse          | 2.1.3 |
| `estadias_com_suspeita`  | 02_definicao_da_sepse          | 2.1.4 |
| `primeira_suspeita`      | 02_definicao_da_sepse          | 2.2   |
| `suspeita_das_sepses`    | 02_definicao_da_sepse          | 2.2.3 |
| `mortalidade_sem_sepse`  | 02_definicao_da_sepse          | 2.2.3 |
| `suspeita_das_sepses_por_uti` | 02_definicao_da_sepse     | 2.2.1 |
| `antibiotico_antes_da_uti` | 02_definicao_da_sepse        | 2.2.4 |
| `sepse_do_projeto`       | 03_tabela_da_sepse             | 3.1   |
| `estadias_com_desfecho`  | 03_tabela_da_sepse             | 3.2.1 |
| `primeiro_sofa`          | 03_tabela_da_sepse             | 3.2.3 |
| `criterios_do_choque_nas_sepses` | 04_definicao_do_choque   | 4.1.2 |
| `distancia_lactato_vasopressor` | 04_definicao_do_choque    | 4.2.1 |
| `primeiro_par_lactato_vasopressor` | 04_definicao_do_choque | 4.2.2 |
| `estadias_com_choque`    | 05_tabela_do_choque            | 5.1   |
| `choques_com_desfecho`   | 05_tabela_do_choque            | 5.2.4 |
| `vasopressor_antes_do_choque` | 05_tabela_do_choque       | 5.3.2 |
| `estadias_para_janelas`  | 06_janelas_e_rotulos           | 6.2   |
| `atraso_dos_exames`      | 07_atributos_das_janelas       | 7.3   |
| `registros_do_glasgow`   | 07_atributos_das_janelas       | 7.6   |
| `sepses_com_inicio_recuado` | 10_avaliacao_no_teste       | 10.9  |
| `horas_de_sofa_ate_o_inicio` | 12_sensibilidades_do_alerta | 12.2  |
"""

import pandas as pd

from src.db import sql
from src.choque import TABELA_CHOQUE
from src.sepse import HEMOCULTURAS, TABELA_SEPSE, VIAS_IV


def sepsis3_mimic():
    """A tabela `sepsis3` da mimic-code, uma linha por estadia com sepse.

    Notebook 02_definicao_da_sepse, seção 2.1.2.
    """
    return sql("SELECT * FROM mimiciv_derived.sepsis3 ORDER BY subject_id, stay_id")


def estadias_uti():
    """Todas as estadias de UTI, com o paciente.

    Notebook 02_definicao_da_sepse, seção 2.1.3.
    """
    return sql("SELECT stay_id, subject_id FROM mimiciv_icu.icustays")


def estadias_com_suspeita():
    """As estadias com pelo menos uma suspeita de infecção da mimic-code (antibiótico iniciado na UTI).

    Notebook 02_definicao_da_sepse, seção 2.1.4.
    """
    return sql("""SELECT DISTINCT stay_id FROM mimiciv_derived.suspicion_of_infection
                  WHERE suspected_infection = 1 AND stay_id IS NOT NULL""")


def primeira_suspeita():
    """A primeira suspeita de infecção de cada estadia: o antibiótico e a cultura que a caracterizaram.

    O nome do antibiótico vai para minúsculas, para juntar as grafias do mesmo nome.
    Notebook 02_definicao_da_sepse, seção 2.2.
    """
    tabela = sql("""
        SELECT DISTINCT ON (stay_id) stay_id, antibiotic, specimen, positive_culture
        FROM mimiciv_derived.suspicion_of_infection
        WHERE suspected_infection = 1 AND stay_id IS NOT NULL
        ORDER BY stay_id, suspected_infection_time, ab_id
    """)
    tabela["antibiotic"] = tabela.antibiotic.str.strip().str.lower()
    return tabela


def suspeita_das_sepses():
    """Para cada sepse da `sepsis3`, a cultura da suspeita, se o antibiótico IV continua e o óbito.

    `iv_3_dias` diz se há algum antibiótico intravenoso ativo em cada um dos 3 dias a partir do
    início da suspeita, ou em todos os dias até o óbito (a regra de duração do PhysioNet, no estilo
    do projeto); `hemocultura`, se a cultura é de sangue; `obito_72h`, se o óbito veio nas 72 h a partir
    do início do antibiótico, quando a exceção do óbito conta o antibiótico como mantido.
    Notebook 02_definicao_da_sepse, seção 2.2.3.
    """
    vias = ", ".join(f"'{v}'" for v in VIAS_IV)
    tabela = sql(f"""
        WITH s AS (
            -- O antibiótico e a cultura da suspeita que deu cada sepse
            SELECT DISTINCT ON (s.stay_id) s.stay_id, s.subject_id, soi.hadm_id, s.antibiotic_time,
                   soi.specimen AS cultura
            FROM mimiciv_derived.sepsis3 s
            JOIN mimiciv_derived.suspicion_of_infection soi
              ON soi.stay_id = s.stay_id
             AND soi.suspected_infection_time = s.suspected_infection_time
             AND soi.antibiotic_time = s.antibiotic_time
            ORDER BY s.stay_id, soi.ab_id
        ), cobertura AS (
            -- Se há algum antibiótico IV ativo em cada um dos 3 dias a partir do início
            SELECT s.stay_id,
                   BOOL_OR(iv.starttime < s.antibiotic_time + INTERVAL '24' HOUR
                           AND iv.stoptime > s.antibiotic_time) AS dia1,
                   BOOL_OR(iv.starttime < s.antibiotic_time + INTERVAL '48' HOUR
                           AND iv.stoptime > s.antibiotic_time + INTERVAL '24' HOUR) AS dia2,
                   BOOL_OR(iv.starttime < s.antibiotic_time + INTERVAL '72' HOUR
                           AND iv.stoptime > s.antibiotic_time + INTERVAL '48' HOUR) AS dia3
            FROM s
            LEFT JOIN mimiciv_derived.antibiotic iv
              ON iv.subject_id = s.subject_id
             AND iv.route IN ({vias})
             AND iv.starttime < s.antibiotic_time + INTERVAL '72' HOUR
             AND iv.stoptime > s.antibiotic_time
            GROUP BY s.stay_id
        )
        SELECT s.stay_id, s.cultura,
               COALESCE(c.dia1
                        AND (c.dia2 OR a.deathtime < s.antibiotic_time + INTERVAL '24' HOUR)
                        AND (c.dia3 OR a.deathtime < s.antibiotic_time + INTERVAL '48' HOUR), FALSE) AS iv_3_dias,
               d.hospital_expire_flag AS obito,
               COALESCE(a.deathtime < s.antibiotic_time + INTERVAL '72' HOUR, FALSE) AS obito_72h
        FROM s
        JOIN cobertura c USING (stay_id)
        JOIN mimiciv_derived.icustay_detail d USING (stay_id)
        JOIN mimiciv_hosp.admissions a ON a.hadm_id = s.hadm_id
    """)
    tabela["hemocultura"] = tabela.cultura.isin(HEMOCULTURAS)
    return tabela


def mortalidade_sem_sepse():
    """A mortalidade hospitalar (fração) das estadias de UTI sem sepse na `sepsis3`.

    Notebook 02_definicao_da_sepse, seção 2.2.3.
    """
    return sql("""SELECT AVG(hospital_expire_flag) AS mortalidade FROM mimiciv_derived.icustay_detail
                  WHERE stay_id NOT IN (SELECT stay_id FROM mimiciv_derived.sepsis3)""").mortalidade.iloc[0]


def antibiotico_antes_da_uti():
    """Para cada estadia de UTI, os antibióticos iniciados antes dela na mesma internação e os iniciados nela.

    Um antibiótico iniciado fora de uma estadia (no pronto-socorro, na enfermaria ou entre duas estadias)
    fica com a próxima estadia de UTI da mesma internação. `antibiotico_antes` diz se há algum;
    `ativo_na_entrada`, se algum deles continua ativo na entrada da UTI; `ultimo_inicio`, o início do
    mais recente; `antibiotico_na_uti`, se há algum antibiótico iniciado durante a estadia, o único que a
    mimic-code aceita na suspeita de infecção.
    Notebook 02_definicao_da_sepse, seção 2.2.4.
    """
    return sql("""
        WITH estadias AS (
            SELECT stay_id, hadm_id, intime,
                   LAG(intime) OVER (PARTITION BY hadm_id ORDER BY intime) AS intime_anterior
            FROM mimiciv_icu.icustays
        ), antes AS (
            -- Os antibióticos iniciados fora de uma estadia, depois da estadia anterior da internação
            SELECT e.stay_id, MAX(abx.starttime) AS ultimo_inicio,
                   BOOL_OR(abx.stoptime > e.intime) AS ativo_na_entrada
            FROM estadias e
            JOIN mimiciv_derived.antibiotic abx
              ON abx.hadm_id = e.hadm_id
             AND abx.stay_id IS NULL
             AND abx.starttime < e.intime
             AND (e.intime_anterior IS NULL OR abx.starttime > e.intime_anterior)
            GROUP BY e.stay_id
        ), na_uti AS (
            SELECT DISTINCT stay_id FROM mimiciv_derived.antibiotic WHERE stay_id IS NOT NULL
        )
        SELECT e.stay_id, e.intime, a.stay_id IS NOT NULL AS antibiotico_antes,
               COALESCE(a.ativo_na_entrada, FALSE) AS ativo_na_entrada, a.ultimo_inicio,
               u.stay_id IS NOT NULL AS antibiotico_na_uti, d.hospital_expire_flag AS obito
        FROM estadias e
        JOIN mimiciv_derived.icustay_detail d ON d.stay_id = e.stay_id
        LEFT JOIN antes a ON a.stay_id = e.stay_id
        LEFT JOIN na_uti u ON u.stay_id = e.stay_id
    """)


def suspeita_das_sepses_por_uti():
    """Para cada sepse da `sepsis3`, a UTI de entrada e o antibiótico e a amostra da suspeita que a deu.

    Notebook 02_definicao_da_sepse, seção 2.2.1.
    """
    return sql("""
        SELECT DISTINCT ON (s.stay_id) s.stay_id, i.first_careunit, soi.antibiotic, soi.specimen
        FROM mimiciv_derived.sepsis3 s
        JOIN mimiciv_icu.icustays i ON i.stay_id = s.stay_id
        JOIN mimiciv_derived.suspicion_of_infection soi
          ON soi.stay_id = s.stay_id
         AND soi.suspected_infection_time = s.suspected_infection_time
         AND soi.antibiotic_time = s.antibiotic_time
        ORDER BY s.stay_id, soi.ab_id
    """)


def sepse_do_projeto():
    """A tabela de sepse do projeto (`src/sepse.py`), uma linha por estadia com sepse.

    Notebook 03_tabela_da_sepse, seção 3.1.
    """
    return sql(f"SELECT * FROM {TABELA_SEPSE} ORDER BY subject_id, stay_id")


def estadias_com_desfecho():
    """Todas as estadias de UTI, com o horário de entrada e o óbito hospitalar.

    Notebook 03_tabela_da_sepse, seção 3.2.1.
    """
    return sql("""
        SELECT i.stay_id, i.subject_id, i.intime, d.hospital_expire_flag AS obito
        FROM mimiciv_icu.icustays i
        JOIN mimiciv_derived.icustay_detail d USING (stay_id)
    """)


def primeiro_sofa():
    """A primeira hora com SOFA >= 2 de cada estadia que chega a ele (o `endtime` da hora).

    Notebook 03_tabela_da_sepse, seção 3.2.3.
    """
    return sql("""SELECT stay_id, MIN(endtime) AS primeiro_sofa FROM mimiciv_derived.sofa
                  WHERE sofa_24hours >= 2 GROUP BY stay_id""")


def criterios_do_choque_nas_sepses():
    """Para cada sepse da `tcc.sepsis3`: se houve vasopressor, lactato medido e lactato > 2 em algum momento da estadia na UTI.

    Notebook 04_definicao_do_choque, seção 4.1.2.
    """
    return sql(f"""
        WITH s AS (
            SELECT s.stay_id, i.subject_id, i.intime, i.outtime
            FROM {TABELA_SEPSE} s JOIN mimiciv_icu.icustays i USING (stay_id)
        ), vasopressor AS (
            SELECT DISTINCT n.stay_id FROM mimiciv_derived.norepinephrine_equivalent_dose n JOIN s USING (stay_id)
        ), lactato AS (
            SELECT s.stay_id, MAX(b.lactate) AS lactato_max
            FROM s
            JOIN mimiciv_derived.bg b
              ON b.subject_id = s.subject_id AND b.lactate IS NOT NULL AND b.charttime BETWEEN s.intime AND s.outtime
            GROUP BY s.stay_id
        )
        SELECT s.stay_id, v.stay_id IS NOT NULL AS vasopressor, l.stay_id IS NOT NULL AS lactato_medido,
               COALESCE(l.lactato_max > 2, FALSE) AS lactato_alto
        FROM s
        LEFT JOIN vasopressor v USING (stay_id)
        LEFT JOIN lactato l USING (stay_id)
    """)


def distancia_lactato_vasopressor():
    """Para cada sepse com lactato > 2 e vasopressor na estadia, a menor distância (h) entre um lactato alto e um período
    de vasopressor: 0 quando o lactato foi medido durante o vasopressor.

    Notebook 04_definicao_do_choque, seção 4.2.1.
    """
    return sql(f"""
        WITH s AS (
            SELECT s.stay_id, i.subject_id, i.intime, i.outtime
            FROM {TABELA_SEPSE} s JOIN mimiciv_icu.icustays i USING (stay_id)
        ), alto AS (
            SELECT s.stay_id, b.charttime
            FROM s
            JOIN mimiciv_derived.bg b
              ON b.subject_id = s.subject_id AND b.lactate > 2 AND b.charttime BETWEEN s.intime AND s.outtime
        )
        SELECT a.stay_id,
               MIN(GREATEST(0, EXTRACT(EPOCH FROM n.starttime - a.charttime),
                               EXTRACT(EPOCH FROM a.charttime - n.endtime)) / 3600) AS distancia_h
        FROM alto a
        JOIN mimiciv_derived.norepinephrine_equivalent_dose n ON n.stay_id = a.stay_id
        GROUP BY a.stay_id
    """)


def primeiro_par_lactato_vasopressor(tolerancia_h=6, antes_h=24, depois_h=72):
    """Para cada sepse: o início da sepse, o período de busca do choque e o primeiro momento da estadia na UTI com um
    lactato > 2 e um vasopressor a até `tolerancia_h` horas um do outro (`primeiro_par`, vazio se não houver).

    O período de busca é o mesmo da tabela de choque (`src/choque.py`), mas o par é procurado na estadia inteira.
    Notebook 04_definicao_do_choque, seção 4.2.2.
    """
    return sql(f"""
        WITH s AS (
            SELECT s.stay_id, i.subject_id, i.intime, i.outtime, s.sepsis_onset_time,
                   GREATEST(i.intime, LEAST(s.suspected_infection_time, s.sepsis_onset_time) - INTERVAL '{int(antes_h)} hours') AS search_start,
                   LEAST(i.outtime, LEAST(s.suspected_infection_time, s.sofa_time) + INTERVAL '{int(depois_h)} hours') AS search_end
            FROM {TABELA_SEPSE} s JOIN mimiciv_icu.icustays i USING (stay_id)
        ), pares AS (
            SELECT s.stay_id, GREATEST(b.charttime, n.starttime) AS momento
            FROM s
            JOIN mimiciv_derived.bg b
              ON b.subject_id = s.subject_id AND b.lactate > 2 AND b.charttime BETWEEN s.intime AND s.outtime
            JOIN mimiciv_derived.norepinephrine_equivalent_dose n
              ON n.stay_id = s.stay_id
             AND n.starttime <= b.charttime + INTERVAL '{int(tolerancia_h)} hours'
             AND n.endtime >= b.charttime - INTERVAL '{int(tolerancia_h)} hours'
        )
        SELECT s.stay_id, s.intime, s.sepsis_onset_time, s.search_start, s.search_end, MIN(p.momento) AS primeiro_par
        FROM s
        LEFT JOIN pares p USING (stay_id)
        GROUP BY s.stay_id, s.intime, s.sepsis_onset_time, s.search_start, s.search_end
    """)


def estadias_com_choque():
    """Todas as estadias de UTI com a UTI de entrada, a entrada, o óbito hospitalar e as colunas da `tcc.choque`
    (vazias nas estadias sem sepse).

    Notebook 05_tabela_do_choque, seção 5.1.
    """
    return sql(f"""
        SELECT i.stay_id, i.subject_id, i.first_careunit, i.intime, i.outtime, d.hospital_expire_flag AS obito,
               c.first_criterion_time, c.sepsis_onset_time, c.search_start, c.search_end,
               c.vasopressor_used, c.lactate_measured, c.lactate_high, c.shock_onset_time
        FROM mimiciv_icu.icustays i
        JOIN mimiciv_derived.icustay_detail d USING (stay_id)
        LEFT JOIN {TABELA_CHOQUE} c USING (stay_id)
    """)


def choques_com_desfecho(tabela):
    """Os choques de uma tabela de choque (a principal ou uma criada à parte), com a entrada na UTI e o óbito hospitalar.

    Notebook 05_tabela_do_choque, seção 5.2.4.
    """
    return sql(f"""
        SELECT c.stay_id, c.shock_onset_time, c.sepsis_onset_time, i.intime, d.hospital_expire_flag AS obito
        FROM {tabela} c
        JOIN mimiciv_icu.icustays i USING (stay_id)
        JOIN mimiciv_derived.icustay_detail d USING (stay_id)
        WHERE c.shock_onset_time IS NOT NULL
    """)


def vasopressor_antes_do_choque():
    """Para cada choque da `tcc.choque`, o começo do primeiro vasopressor no período de busca até o início do choque.

    `primeiro_vasopressor` é o começo do primeiro período de vasopressor que está ativo em algum momento entre o início
    do período de busca e o início do choque (nunca antes do início da busca).
    Notebook 05_tabela_do_choque, seção 5.3.2.
    """
    return sql(f"""
        SELECT c.stay_id, c.shock_onset_time,
               GREATEST(MIN(n.starttime), c.search_start) AS primeiro_vasopressor
        FROM {TABELA_CHOQUE} c
        JOIN mimiciv_derived.norepinephrine_equivalent_dose n
          ON n.stay_id = c.stay_id AND n.starttime <= c.shock_onset_time AND n.endtime >= c.search_start
        WHERE c.shock_onset_time IS NOT NULL
        GROUP BY c.stay_id, c.shock_onset_time, c.search_start
    """)


def estadias_para_janelas():
    """Todas as estadias de UTI de adultos, com os horários de que as janelas precisam.

    - `sepsis_onset_time` e `shock_onset_time`: os inícios da sepse e do choque (`tcc.sepsis3` e `tcc.choque`);
    - `confirmacao_sepse`: o momento em que a cultura, o antibiótico e o SOFA >= 2 da sepse já estão presentes;
    - `search_end`: o fim do período em que o choque foi procurado (só nas estadias com sepse);
    - `vasopressor_sem_lactato_medido`: sepse sem choque com vasopressor e nenhum lactato medido no período de busca;
    - `primeira_suspeita`: a primeira suspeita de infecção de qualquer tipo, pela `suspicion_of_infection` da
      mimic-code (qualquer antibiótico com qualquer cultura). O antibiótico iniciado fora de uma estadia conta para a
      próxima estadia de UTI da mesma internação, como na sepse do projeto.
    Notebook 06_janelas_e_rotulos, seção 6.2.
    """
    return sql(f"""
        WITH proxima AS (
            -- Para a suspeita com o antibiótico fora de uma estadia: a próxima estadia de UTI da mesma internação
            SELECT DISTINCT ON (a.hadm_id, a.antibiotic_time) a.hadm_id, a.antibiotic_time, ie.stay_id
            FROM (SELECT DISTINCT hadm_id, antibiotic_time FROM mimiciv_derived.suspicion_of_infection
                  WHERE suspected_infection = 1 AND stay_id IS NULL) a
            JOIN mimiciv_icu.icustays ie ON ie.hadm_id = a.hadm_id AND ie.intime > a.antibiotic_time
            ORDER BY a.hadm_id, a.antibiotic_time, ie.intime
        ), suspeita AS (
            SELECT COALESCE(soi.stay_id, p.stay_id) AS stay_id, MIN(soi.suspected_infection_time) AS primeira_suspeita
            FROM mimiciv_derived.suspicion_of_infection soi
            LEFT JOIN proxima p
              ON soi.stay_id IS NULL AND p.hadm_id = soi.hadm_id AND p.antibiotic_time = soi.antibiotic_time
            WHERE soi.suspected_infection = 1
            GROUP BY 1
        )
        SELECT i.stay_id, i.subject_id, i.hadm_id, i.first_careunit, i.intime, i.outtime,
               d.hospital_expire_flag AS obito,
               s.sepsis_onset_time, GREATEST(s.culture_time, s.antibiotic_time, s.sofa_time) AS confirmacao_sepse,
               c.shock_onset_time, c.search_end,
               COALESCE(c.shock_onset_time IS NULL AND c.vasopressor_used AND NOT c.lactate_measured, FALSE)
                   AS vasopressor_sem_lactato_medido,
               su.primeira_suspeita
        FROM mimiciv_icu.icustays i
        JOIN mimiciv_derived.icustay_detail d USING (stay_id)
        LEFT JOIN {TABELA_SEPSE} s USING (stay_id)
        LEFT JOIN {TABELA_CHOQUE} c USING (stay_id)
        LEFT JOIN suspeita su USING (stay_id)
        WHERE d.admission_age >= 18
        ORDER BY i.stay_id
    """)


# Os exames da seção 7.3: o nome no projeto, a tabela da mimic-code e a coluna
_EXAMES_DO_ATRASO = {
    "creatinina": ("chemistry", "creatinine"), "ureia": ("chemistry", "bun"), "sódio": ("chemistry", "sodium"),
    "potássio": ("chemistry", "potassium"), "plaquetas": ("complete_blood_count", "platelet"),
    "leucócitos": ("complete_blood_count", "wbc"), "hemoglobina": ("complete_blood_count", "hemoglobin"),
    "INR": ("coagulation", "inr"), "bilirrubina": ("enzyme", "bilirubin_total"), "ALT": ("enzyme", "alt"),
}


def atraso_dos_exames():
    """Para alguns exames de laboratório, o atraso (min) entre a coleta (`charttime`) e o resultado (`tcc.resultado_exames_v2`):
    o número de amostras, a mediana e os percentis 75 e 90.

    Só as internações com passagem pela UTI, que são as da tabela de resultados.
    Notebook 07_atributos_das_janelas, seção 7.3.
    """
    partes = [f"""
        SELECT '{nome}' AS exame, COUNT(*) AS amostras,
               percentile_cont(0.5) WITHIN GROUP (ORDER BY atraso) AS mediana_min,
               percentile_cont(0.75) WITHIN GROUP (ORDER BY atraso) AS p75_min,
               percentile_cont(0.9) WITHIN GROUP (ORDER BY atraso) AS p90_min
        FROM (SELECT EXTRACT(EPOCH FROM r.storetime - x.charttime) / 60 AS atraso
              FROM mimiciv_derived.{tabela} x
              JOIN tcc.resultado_exames_v2 r USING (specimen_id)
              WHERE x.{coluna} IS NOT NULL) a""" for nome, (tabela, coluna) in _EXAMES_DO_ATRASO.items()]
    return sql(" UNION ALL ".join(partes))


def registros_do_glasgow(ids):
    """Quantos registros de Glasgow (`mimiciv_derived.gcs`) as estadias têm e quantos são de paciente não avaliável
    (`gcs_unable` = 1), que o bloco dos sinais vitais deixa ausentes.

    Notebook 07_atributos_das_janelas, seção 7.6.
    """
    return sql("""SELECT COUNT(*) AS registros, COUNT(*) FILTER (WHERE gcs_unable = 1) AS nao_avaliaveis
                  FROM mimiciv_derived.gcs WHERE stay_id = ANY(:ids)""", ids=list(ids))


def sepses_com_inicio_recuado():
    """As sepses do projeto com o início recuado para o começo do episódio de SOFA ≥ 2 (`sofa_onset_time` antes do
    `sofa_time`, notebook 03, seção 3.2.5), uma linha por estadia.

    Notebook 10_avaliacao_no_teste, seção 10.9.
    """
    return sql(f"SELECT stay_id FROM {TABELA_SEPSE} WHERE sofa_onset_time < sofa_time ORDER BY stay_id")


def horas_de_sofa_ate_o_inicio():
    """Para cada sepse do projeto, as horas do SOFA horário da mimic-code até o começo do episódio de SOFA ≥ 2
    (`sofa_onset_time`, o fim da hora), com os componentes da própria hora (vazios sem medida) e os de 24 h.

    Notebook 12_sensibilidades_do_alerta, seção 12.2.
    """
    componentes = ["respiration", "coagulation", "liver", "cardiovascular", "cns", "renal"]
    colunas = ", ".join([f"so.{c}" for c in componentes] + [f"so.{c}_24hours" for c in componentes])
    return sql(f"""SELECT s.stay_id, s.sofa_onset_time, so.endtime, {colunas}
                   FROM {TABELA_SEPSE} s
                   JOIN mimiciv_derived.sofa so ON so.stay_id = s.stay_id AND so.endtime <= s.sofa_onset_time
                   ORDER BY s.stay_id, so.endtime""")


def contagens_da_mimic():
    """Quantos pacientes, internações e estadias de UTI a MIMIC-IV tem, e quantos pacientes passaram pela UTI.

    Notebook 01_exploracao_das_tabelas, seção 1.1.
    """
    return sql("""SELECT (SELECT count(*) FROM mimiciv_hosp.patients) AS pacientes,
                         (SELECT count(*) FROM mimiciv_hosp.admissions) AS internacoes,
                         (SELECT count(*) FROM mimiciv_icu.icustays) AS estadias_de_uti,
                         (SELECT count(DISTINCT subject_id) FROM mimiciv_icu.icustays) AS pacientes_com_uti""")


def estadias_por_paciente():
    """Quantos pacientes têm 1, 2, 3... estadias de UTI.

    Notebook 01_exploracao_das_tabelas, seção 1.1.
    """
    return sql("""SELECT n_estadias, count(*) AS pacientes
                  FROM (SELECT subject_id, count(*) AS n_estadias FROM mimiciv_icu.icustays GROUP BY subject_id) t
                  GROUP BY n_estadias ORDER BY n_estadias""")


def estadia_de_exemplo():
    """A estadia que o notebook 01 acompanha, escolhida por critérios, e não por um identificador fixo.

    Entre as estadias com sepse na `sepsis3` da mimic-code: o primeiro dos critérios (a suspeita ou o SOFA ≥ 2) entre
    24 h e 72 h depois da entrada, para haver histórico antes dele; de 4 a 10 dias de UTI; com vasopressor e
    ventilação mecânica invasiva. Fica a de menor `stay_id`.

    Notebook 01_exploracao_das_tabelas, seção 1.3.
    """
    return sql("""SELECT i.subject_id, i.hadm_id, i.stay_id, i.intime, i.outtime, i.los,
                         s.suspected_infection_time, s.sofa_time, s.sofa_score
                  FROM mimiciv_derived.sepsis3 s
                  JOIN mimiciv_icu.icustays i USING (stay_id)
                  WHERE LEAST(s.suspected_infection_time, s.sofa_time)
                        BETWEEN i.intime + INTERVAL '24 hours' AND i.intime + INTERVAL '72 hours'
                    AND i.los BETWEEN 4 AND 10
                    AND EXISTS (SELECT 1 FROM mimiciv_derived.norepinephrine_equivalent_dose n
                                WHERE n.stay_id = s.stay_id)
                    AND EXISTS (SELECT 1 FROM mimiciv_derived.ventilation v
                                WHERE v.stay_id = s.stay_id AND v.ventilation_status = 'InvasiveVent')
                  ORDER BY i.stay_id LIMIT 1""").iloc[0]


def tabelas_da_estadia(estadia):
    """As linhas de cada tabela da mimic-code que pertencem a uma estadia, para os gráficos do notebook 01.

    `estadia` é a linha de `estadia_de_exemplo`. Os exames não têm `stay_id`: são ligados à internação (`hadm_id`) ou
    ao paciente (`subject_id`, na gasometria) e filtrados das 24 h antes da entrada até a saída da UTI, pelo horário
    da coleta (`charttime`). Devolve um dicionário de tabelas.

    Notebook 01_exploracao_das_tabelas, seções 1.4 a 1.9.
    """
    stay, hadm, subject = int(estadia.stay_id), int(estadia.hadm_id), int(estadia.subject_id)
    ini, fim = estadia.intime - pd.Timedelta(hours=24), estadia.outtime
    exames = dict(hadm=hadm, subject=subject, ini=ini, fim=fim)
    return {
        "detalhe": sql("""SELECT d.gender, d.admission_age, i.first_careunit, d.los_icu, d.first_icu_stay,
                                 d.hospital_expire_flag, c.charlson_comorbidity_index
                          FROM mimiciv_derived.icustay_detail d
                          JOIN mimiciv_icu.icustays i USING (stay_id)
                          JOIN mimiciv_derived.charlson c ON c.hadm_id = d.hadm_id
                          WHERE d.stay_id = :stay""", stay=stay),
        "vitais": sql("""SELECT charttime, heart_rate, sbp, mbp, resp_rate, temperature, spo2
                         FROM mimiciv_derived.vitalsign
                         WHERE stay_id = :stay AND COALESCE(heart_rate, sbp, mbp, resp_rate, temperature, spo2) IS NOT NULL
                         ORDER BY charttime""", stay=stay),
        "gcs": sql("SELECT charttime, gcs, gcs_unable FROM mimiciv_derived.gcs WHERE stay_id = :stay ORDER BY charttime",
                   stay=stay),
        "lactato": sql("""SELECT charttime, lactate FROM mimiciv_derived.bg
                          WHERE subject_id = :subject AND charttime BETWEEN :ini AND :fim AND lactate IS NOT NULL
                          ORDER BY charttime""", **exames),
        "creatinina": sql("""SELECT charttime, creatinine FROM mimiciv_derived.chemistry
                             WHERE hadm_id = :hadm AND charttime BETWEEN :ini AND :fim AND creatinine IS NOT NULL
                             ORDER BY charttime""", **exames),
        "hemograma": sql("""SELECT charttime, platelet, wbc FROM mimiciv_derived.complete_blood_count
                            WHERE hadm_id = :hadm AND charttime BETWEEN :ini AND :fim ORDER BY charttime""", **exames),
        "urina": sql("SELECT charttime, urineoutput FROM mimiciv_derived.urine_output WHERE stay_id = :stay ORDER BY charttime",
                     stay=stay),
        "vasopressor": sql("""SELECT starttime, endtime, norepinephrine_equivalent_dose AS dose
                              FROM mimiciv_derived.norepinephrine_equivalent_dose WHERE stay_id = :stay
                              ORDER BY starttime""", stay=stay),
        "ventilacao": sql("""SELECT starttime, endtime, ventilation_status FROM mimiciv_derived.ventilation
                             WHERE stay_id = :stay ORDER BY starttime""", stay=stay),
        "sofa": sql("""SELECT hr, endtime, respiration_24hours, coagulation_24hours, liver_24hours,
                              cardiovascular_24hours, cns_24hours, renal_24hours, sofa_24hours
                       FROM mimiciv_derived.sofa WHERE stay_id = :stay ORDER BY hr""", stay=stay),
    }


def intervalos_entre_medicoes(divisor=50):
    """Numa amostra das estadias (as de `stay_id` múltiplo de `divisor`), o intervalo mediano entre duas medições
    consecutivas de cada variável e a porcentagem das estadias com pelo menos uma medição.

    Os exames, sem `stay_id`, contam do horário da coleta e só dentro da estadia. Notebook 01_exploracao_das_tabelas,
    seção 1.12.
    """
    return sql("""
        WITH amostra AS (
            SELECT stay_id, hadm_id, subject_id, intime, outtime FROM mimiciv_icu.icustays WHERE stay_id % :divisor = 0
        ),
        medidas AS (
            SELECT v.stay_id, m.variavel, v.charttime
            FROM mimiciv_derived.vitalsign v
            JOIN amostra a USING (stay_id)
            CROSS JOIN LATERAL (VALUES ('Frequência cardíaca', v.heart_rate), ('Pressão arterial média', v.mbp),
                                       ('Frequência respiratória', v.resp_rate), ('Saturação de O₂', v.spo2),
                                       ('Temperatura', v.temperature)) AS m(variavel, valor)
            WHERE m.valor IS NOT NULL
            UNION ALL
            SELECT g.stay_id, 'Glasgow', g.charttime
            FROM mimiciv_derived.gcs g JOIN amostra a USING (stay_id) WHERE g.gcs IS NOT NULL
            UNION ALL
            SELECT u.stay_id, 'Débito urinário', u.charttime
            FROM mimiciv_derived.urine_output u JOIN amostra a USING (stay_id)
            UNION ALL
            SELECT a.stay_id, 'Lactato', b.charttime
            FROM mimiciv_derived.bg b
            JOIN amostra a ON a.subject_id = b.subject_id AND b.charttime BETWEEN a.intime AND a.outtime
            WHERE b.lactate IS NOT NULL
            UNION ALL
            SELECT a.stay_id, 'Creatinina', c.charttime
            FROM mimiciv_derived.chemistry c
            JOIN amostra a ON a.hadm_id = c.hadm_id AND c.charttime BETWEEN a.intime AND a.outtime
            WHERE c.creatinine IS NOT NULL
            UNION ALL
            SELECT a.stay_id, 'Plaquetas', h.charttime
            FROM mimiciv_derived.complete_blood_count h
            JOIN amostra a ON a.hadm_id = h.hadm_id AND h.charttime BETWEEN a.intime AND a.outtime
            WHERE h.platelet IS NOT NULL
        ),
        intervalos AS (
            SELECT variavel, stay_id,
                   extract(epoch FROM charttime - lag(charttime) OVER (PARTITION BY variavel, stay_id ORDER BY charttime))
                   / 3600 AS intervalo_h
            FROM medidas
        )
        SELECT variavel,
               percentile_cont(0.5) WITHIN GROUP (ORDER BY intervalo_h) AS intervalo_mediano_h,
               100.0 * count(DISTINCT stay_id) / (SELECT count(*) FROM amostra) AS estadias_com_medicao
        FROM intervalos
        WHERE intervalo_h > 0 OR intervalo_h IS NULL
        GROUP BY variavel ORDER BY intervalo_mediano_h""", divisor=divisor)
