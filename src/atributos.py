"""Atributos das janelas deslizantes: os resumos de cada variável nas horas antes de cada momento da predição.

A janela da hora `h` (horas desde a entrada na UTI) cobre as medições com horário em `[h − J, h)`.
Em vez de cruzar cada janela com cada medição (cada medição entra em J janelas), as medições são
agregadas por hora da estadia e os resumos saem de somas, mínimos e máximos **móveis** de J horas:

- a medição com horário `x` (em horas desde a entrada) cai na faixa horária `k = floor(x) + 1`, que
  cobre `[k − 1, k)`; a janela da hora `h` é a soma das faixas `h − J + 1` a `h`;
- o número de medições, a média e a tendência saem das somas móveis de n, Σy, Σx, Σx² e Σxy; a
  tendência é a inclinação da reta de mínimos quadrados, em unidades por hora;
- o mínimo e o máximo saem do mínimo e do máximo móveis; o último valor é o da faixa mais recente
  com medição, desde que ela ainda esteja na janela.

Todas as estadias de uma parte ficam num único vetor por variável, com J faixas vazias entre uma
estadia e a seguinte, para nenhuma janela misturar estadias.

A grade começa na hora 1, e nas primeiras horas a janela começa antes da entrada na UTI. Nesse trecho entram os
exames de laboratório da mesma internação (ligados pelo `hadm_id`) e as gasometrias do paciente (ligadas pelo
`subject_id`); os sinais vitais, a diurese, o SOFA, o peso e os tratamentos vêm de tabelas da UTI e só existem a
partir da entrada (notebook 07, seção 7.7).
"""

import numpy as np
import pandas as pd

from src.db import executar, sql

RESUMOS = ["n", "media", "min", "max", "ultimo", "tendencia"]

# Faixas válidas de cada variável. Fora delas, a medição é descartada (vira ausente),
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

# Sinais vitais: coluna da mimiciv_derived.vitalsign -> nome no projeto (o Glasgow vem da gcs)
VITAIS = {"heart_rate": "fc", "sbp": "pas", "dbp": "pad", "mbp": "pam", "resp_rate": "fr",
          "temperature": "temp", "spo2": "spo2"}

# Exames de laboratório: tabela da mimic-code -> {coluna da tabela: nome no projeto}
EXAMES = {
    "chemistry": {"creatinine": "creatinina", "bun": "ureia", "sodium": "sodio", "potassium": "potassio",
                  "chloride": "cloreto", "bicarbonate": "bicarbonato", "aniongap": "anion_gap",
                  "glucose": "glicose", "albumin": "albumina"},
    "complete_blood_count": {"platelet": "plaquetas", "wbc": "leucocitos", "hemoglobin": "hemoglobina"},
    "coagulation": {"inr": "inr", "ptt": "ptt"},
    "enzyme": {"bilirubin_total": "bilirrubina", "alt": "alt", "ast": "ast"},
}

# Gasometria (mimiciv_derived.bg): as três primeiras de qualquer amostra; PaO2, PaCO2 e P/F só da arterial
GASOMETRIA = {"ph": "ph", "baseexcess": "excesso_base", "lactate": "lactato"}
GASOMETRIA_ARTERIAL = {"po2": "pao2", "pco2": "paco2", "pao2fio2ratio": "pao2_fio2"}

# O número de gasometrias na janela: o lactato vem quase sempre na mesma amostra, então as contagens dizem
# se (e quantas vezes) o lactato foi medido; ficam fora do modelo de choque, cujo rótulo exige o lactato. Os valores da
# gasometria continuam no modelo, e a ausência deles também mostra que não houve gasometria (notebook 09, seção 9.12)
CONTAGENS_GASOMETRIA = [f"exames__{n}_n" for n in list(GASOMETRIA.values()) + list(GASOMETRIA_ARTERIAL.values())]

# UTI de entrada -> indicador
UTIS = {
    "Medical Intensive Care Unit (MICU)": "uti_clinica",
    "Surgical Intensive Care Unit (SICU)": "uti_cirurgica",
    "Medical/Surgical Intensive Care Unit (MICU/SICU)": "uti_clinica_cirurgica",
    "Cardiac Vascular Intensive Care Unit (CVICU)": "uti_cardiovascular",
    "Coronary Care Unit (CCU)": "uti_coronariana",
    "Trauma SICU (TSICU)": "uti_trauma",
}

BLOCOS = ["vitais", "exames", "urina", "sofa", "demografia", "tratamentos"]

# Os atributos que entregariam ao modelo o próprio critério do evento (notebook 07, seção 7.2): pelo nome da variável
# (`PROIBIDOS`, procurado no nome depois do bloco) e por coluna (`EXCLUIDOS`)
PROIBIDOS = {"sepse": ["antibiot", "cultur"],
             "choque": ["antibiot", "cultur", "lactato", "vasopressor"]}
EXCLUIDOS = {"sepse": [],
             "choque": ["sofa__sofa_cardiovascular", "sofa__sofa_total", "sofa__sofa_total_variacao",
                        *CONTAGENS_GASOMETRIA]}


def atributos_do_alvo(colunas, alvo):
    """Os atributos de `colunas` que o modelo de `alvo` ("sepse" ou "choque") pode usar, na mesma ordem.

    Na sepse, saem os antibióticos e as culturas, que definem a suspeita de infecção. No choque, saem também o lactato
    e o vasopressor (os critérios do choque), o SOFA cardiovascular, o SOFA total e a variação dele (que pontuam o
    vasopressor) e as contagens de gasometria (que dizem se o lactato foi medido). Confere que nenhum sobrou.
    """
    def proibido(c):
        return c in EXCLUIDOS[alvo] or any(p in c.split("__")[1] for p in PROIBIDOS[alvo])
    permitidos = [c for c in colunas if "__" in c and not proibido(c)]
    assert not any(any(p in c for p in PROIBIDOS[alvo]) or c in EXCLUIDOS[alvo] for c in permitidos), \
        "sobrou um atributo proibido"
    return permitidos


def aplicar_limites(medicoes, variaveis):
    """Descarta (troca por ausente) os valores fora das faixas de LIMITES e conta quantos saíram."""
    medicoes = medicoes.copy()
    removidos = {}
    for v in variaveis:
        minimo, maximo = LIMITES[v]
        fora = medicoes[v].notna() & ((medicoes[v] < minimo) | (medicoes[v] > maximo))
        removidos[v] = int(fora.sum())
        medicoes.loc[fora, v] = np.nan
    return medicoes, removidos


class GradeMovel:
    """Posição de cada janela e de cada faixa horária no vetor único de uma parte das estadias.

    `grade` tem `stay_id` e `hora`, com as horas de cada estadia contíguas e em ordem crescente.
    """

    def __init__(self, grade, janela_h):
        self.janela_h = janela_h
        limites = grade.groupby("stay_id", sort=False).hora.agg(["min", "max"])
        self.inicio = limites["min"] - janela_h + 1           # primeira faixa usada por alguma janela
        self.fim = limites["max"]                             # última faixa usada
        tamanho = self.fim - self.inicio + 1 + janela_h       # + J faixas vazias de separação
        self.base = pd.Series(np.concatenate([[0], np.cumsum(tamanho.to_numpy())[:-1]]), index=limites.index)
        self.total = int(tamanho.sum())
        self.pos_grade = self.posicao(grade.stay_id, grade.hora.to_numpy())

    def posicao(self, stay_id, faixa):
        i = self.base.index.get_indexer(pd.Series(stay_id).to_numpy())
        return self.base.to_numpy()[i] + (np.asarray(faixa) - self.inicio.to_numpy()[i])

    def faixas(self, stay_id, x):
        """Posição das medições com horário `x` e a máscara das que caem em alguma janela."""
        i = self.base.index.get_indexer(pd.Series(stay_id).to_numpy())
        k = np.floor(np.asarray(x, dtype=float)).astype(np.int64) + 1
        inicio, fim = self.inicio.to_numpy()[i], self.fim.to_numpy()[i]
        ok = (i >= 0) & (k >= inicio) & (k <= fim)
        pos = np.where(ok, self.base.to_numpy()[i] + (k - inicio), -1)
        return pos, ok

    def soma(self, valores_por_faixa):
        return pd.Series(valores_por_faixa).rolling(self.janela_h, min_periods=1).sum().to_numpy()[self.pos_grade]

    def minimo(self, valores_por_faixa):
        return pd.Series(valores_por_faixa).rolling(self.janela_h, min_periods=1).min().to_numpy()[self.pos_grade]

    def maximo(self, valores_por_faixa):
        return pd.Series(valores_por_faixa).rolling(self.janela_h, min_periods=1).max().to_numpy()[self.pos_grade]

    def ultimo(self, valores_por_faixa):
        return pd.Series(valores_por_faixa).ffill(limit=self.janela_h - 1).to_numpy()[self.pos_grade]


def resumir_movel(medicoes, grade_movel, variaveis):
    """Os seis resumos de cada variável em cada janela da grade.

    `medicoes` tem `stay_id`, `x` (horário em horas desde a entrada da estadia) e uma coluna por
    variável. Devolve `{variavel}_n` (0 sem medição), `_media`, `_min`, `_max`, `_ultimo` (a medição
    mais recente da janela) e `_tendencia` (vazia com menos de 2 medições ou todas no mesmo horário).
    """
    g = grade_movel
    resultado = {}
    for v in variaveis:
        d = medicoes.loc[medicoes[v].notna(), ["stay_id", "x", v]]
        pos, ok = g.faixas(d.stay_id, d.x)
        pos, x, y = pos[ok], d.x.to_numpy(dtype=float)[ok], d[v].to_numpy(dtype=float)[ok]

        def por_faixa(pesos=None):
            return np.bincount(pos, weights=pesos, minlength=g.total).astype(float)

        n, sx, sy, sxx, sxy = (g.soma(por_faixa(p)) for p in (None, x, y, x * x, x * y))
        minimo = np.full(g.total, np.nan)
        maximo = np.full(g.total, np.nan)
        if len(pos):
            menor = np.full(g.total, np.inf)
            np.minimum.at(menor, pos, y)
            maior = np.full(g.total, -np.inf)
            np.maximum.at(maior, pos, y)
            minimo = np.where(np.isfinite(menor), menor, np.nan)
            maximo = np.where(np.isfinite(maior), maior, np.nan)
        # O último valor de cada faixa: a medição de maior horário dentro dela
        ordem = np.lexsort((x, pos))
        ultima = np.r_[pos[ordem][1:] != pos[ordem][:-1], True] if len(pos) else np.array([], dtype=bool)
        ultimo = np.full(g.total, np.nan)
        ultimo[pos[ordem][ultima]] = y[ordem][ultima]

        denominador = n * sxx - sx ** 2
        valida = (n >= 2) & (denominador > 1e-9 * np.maximum(n * sxx, 1))
        with np.errstate(invalid="ignore", divide="ignore"):
            resultado[f"{v}_n"] = n
            resultado[f"{v}_media"] = np.where(n > 0, sy / n, np.nan)
            resultado[f"{v}_min"] = g.minimo(minimo)
            resultado[f"{v}_max"] = g.maximo(maximo)
            resultado[f"{v}_ultimo"] = g.ultimo(ultimo)
            resultado[f"{v}_tendencia"] = np.where(valida, (n * sxy - sx * sy) / denominador, np.nan)
    return pd.DataFrame(resultado).astype("float32")


def _horas(serie, intime):
    return ((serie - intime) / pd.Timedelta(hours=1)).to_numpy(dtype=float)


def _com_horas(tabela, estadias, coluna_tempo, chave="stay_id"):
    """Junta as estadias da parte e calcula `x`, o horário em horas desde a entrada de cada estadia."""
    t = tabela.merge(estadias[[chave, "stay_id", "intime"]] if chave != "stay_id" else estadias[["stay_id", "intime"]],
                     on=chave)
    t["x"] = _horas(t[coluna_tempo], t.intime)
    return t


def bloco_vitais(estadias, grade_movel):
    """Sinais vitais (vitalsign) e Glasgow (gcs), na janela de J horas."""
    ids = estadias.stay_id.tolist()
    colunas = ", ".join(f"{c}::float AS {n}" for c, n in VITAIS.items())
    vitais = sql(f"SELECT stay_id, charttime, {colunas} FROM mimiciv_derived.vitalsign WHERE stay_id = ANY(:ids)",
                 ids=ids)
    gcs = sql("""SELECT stay_id, charttime, gcs::float AS gcs, gcs_unable FROM mimiciv_derived.gcs
                 WHERE stay_id = ANY(:ids)""", ids=ids)
    # Glasgow não avaliável (em geral, o paciente intubado, sem a resposta verbal): a mimic-code registra 15, o valor
    # normal; aqui ele fica ausente, porque a equipe não conseguiu avaliar
    nao_avaliavel = gcs.pop("gcs_unable") == 1
    gcs.loc[nao_avaliavel, "gcs"] = np.nan
    # Pressão diastólica maior ou igual à sistólica na mesma medição: as duas são artefato
    invertida = vitais["pad"] >= vitais["pas"]
    vitais.loc[invertida, ["pas", "pad"]] = np.nan
    medicoes = pd.concat([_com_horas(vitais, estadias, "charttime"), _com_horas(gcs, estadias, "charttime")])
    variaveis = list(VITAIS.values()) + ["gcs"]
    medicoes, removidos = aplicar_limites(medicoes, variaveis)
    removidos["pas/pad invertidas"] = int(invertida.sum())
    removidos["gcs não avaliável"] = int(nao_avaliavel.sum())
    return resumir_movel(medicoes, grade_movel, variaveis), removidos


def criar_tabela_resultado_exames():
    """Cria, uma vez só, a tabela com o horário do resultado de cada amostra de laboratório.

    O horário do resultado é o maior `storetime` da amostra (`specimen_id`) na `labevents`, só para
    as internações com passagem pela UTI, e nunca antes da coleta: se algum `storetime` vier antes do
    `charttime`, vale o `charttime`, para o exame não entrar no modelo antes de ser colhido. A consulta
    lê a `labevents` inteira e leva alguns minutos. A tabela tem o sufixo `_v2` para não reaproveitar a
    versão anterior, que não tinha essa regra.
    """
    executar("""
        CREATE SCHEMA IF NOT EXISTS tcc;
        DROP TABLE IF EXISTS tcc.resultado_exames;
        CREATE TABLE IF NOT EXISTS tcc.resultado_exames_v2 AS
        SELECT specimen_id, GREATEST(MAX(storetime), MAX(charttime)) AS storetime
        FROM mimiciv_hosp.labevents
        WHERE storetime IS NOT NULL
          AND hadm_id IN (SELECT hadm_id FROM mimiciv_icu.icustays)
        GROUP BY specimen_id;
        CREATE INDEX IF NOT EXISTS resultado_exames_v2_specimen ON tcc.resultado_exames_v2 (specimen_id);
    """)
    return "tcc.resultado_exames_v2"


def bloco_exames(estadias, grade, janela_h):
    """Exames de laboratório pelo horário do resultado e gasometria pela coleta, em `janela_h` horas.

    Os exames se ligam à estadia pela internação (`hadm_id`), então entram também os colhidos antes
    da UTI na mesma internação; a gasometria se liga pelo paciente e pelo horário.
    """
    hadms = estadias.hadm_id.unique().tolist()
    medicoes, variaveis = [], []
    for tabela, colunas in EXAMES.items():
        selecao = ", ".join(f"x.{c}::float AS {n}" for c, n in colunas.items())
        exames = sql(f"""
            SELECT x.hadm_id, r.storetime, {selecao}
            FROM mimiciv_derived.{tabela} x
            JOIN tcc.resultado_exames_v2 r USING (specimen_id)
            WHERE x.hadm_id = ANY(:hadms)
        """, hadms=hadms)
        medicoes.append(_com_horas(exames, estadias, "storetime", chave="hadm_id"))
        variaveis += list(colunas.values())

    sujeitos = estadias.subject_id.unique().tolist()
    selecao = ", ".join([f"{c}::float AS {n}" for c, n in GASOMETRIA.items()]
                        + [f"CASE WHEN specimen = 'ART.' THEN {c}::float END AS {n}" for c, n in GASOMETRIA_ARTERIAL.items()])
    gasometria = sql(f"SELECT subject_id, charttime, {selecao} FROM mimiciv_derived.bg WHERE subject_id = ANY(:sujeitos)",
                     sujeitos=sujeitos)
    medicoes.append(_com_horas(gasometria, estadias, "charttime", chave="subject_id"))
    variaveis += list(GASOMETRIA.values()) + list(GASOMETRIA_ARTERIAL.values())

    medicoes = pd.concat(medicoes, ignore_index=True)
    medicoes, removidos = aplicar_limites(medicoes, variaveis)
    return resumir_movel(medicoes, GradeMovel(grade, janela_h), variaveis), removidos


def criar_tabela_pesos():
    """Cria, uma vez só, a tabela com os pesos registrados na UTI, pelo horário do registro.

    São os mesmos itens da `weight_durations` da mimic-code (peso de admissão e peso diário, em kg), mas
    sem o recuo dela, que leva o primeiro peso para 2h antes da entrada mesmo quando ele foi registrado
    depois: com o recuo, as primeiras janelas usariam um peso que ainda não existia. A consulta lê a
    `chartevents` inteira (não há índice por estadia) e leva alguns minutos.
    """
    executar("""
        CREATE SCHEMA IF NOT EXISTS tcc;
        CREATE TABLE IF NOT EXISTS tcc.pesos AS
        SELECT stay_id, charttime, valuenum AS peso
        FROM mimiciv_icu.chartevents
        WHERE itemid IN (226512, 224639)  -- Admission Weight (Kg), Daily Weight
          AND valuenum IS NOT NULL;
        CREATE INDEX IF NOT EXISTS pesos_stay_id ON tcc.pesos (stay_id);
    """)
    return "tcc.pesos"


def _peso_no_tpred(estadias, grade):
    """O último peso registrado até o momento da predição (pesos fora de 25 a 300 kg viram ausentes)."""
    pesos = sql("""SELECT stay_id, charttime, peso::float AS peso FROM tcc.pesos WHERE stay_id = ANY(:ids)""",
                ids=estadias.stay_id.tolist())
    pesos = _com_horas(pesos, estadias, "charttime").sort_values("x")
    pesos.loc[(pesos.peso < 25) | (pesos.peso > 300), "peso"] = np.nan
    pesos = pesos.dropna(subset=["peso"])
    alvo = pd.DataFrame({"stay_id": grade.stay_id.to_numpy(), "x": grade.hora.to_numpy(dtype=float),
                         "ordem": np.arange(len(grade))}).sort_values("x")
    junto = pd.merge_asof(alvo, pesos[["stay_id", "x", "peso"]], on="x", by="stay_id", direction="backward")
    return junto.sort_values("ordem").peso.to_numpy()


def bloco_urina(estadias, grade_movel, peso, hora):
    """Diurese somada na janela: total (mL), número de registros, mL/h e mL/kg/h.

    A diurese só é registrada na UTI. Nas horas 1 a 11, a janela começa antes da entrada, então as taxas (mL/h e
    mL/kg/h) dividem o total pelas horas da janela que estão dentro da UTI, min(`hora`, janela), e não pela janela
    inteira: na hora 1, 60 mL são 60 mL/h, e não 5 mL/h.
    """
    urina = sql("""SELECT stay_id, charttime, urineoutput::float AS volume FROM mimiciv_derived.urine_output
                   WHERE stay_id = ANY(:ids)""", ids=estadias.stay_id.tolist())
    negativos = int((urina.volume < 0).sum())
    urina = _com_horas(urina[urina.volume >= 0], estadias, "charttime")
    g = grade_movel
    pos, ok = g.faixas(urina.stay_id, urina.x)
    n = g.soma(np.bincount(pos[ok], minlength=g.total).astype(float))
    total = g.soma(np.bincount(pos[ok], weights=urina.volume.to_numpy()[ok], minlength=g.total))
    ml = np.where(n > 0, total, np.nan)
    # As horas da janela dentro da UTI: a hora da predição, até o tamanho da janela
    horas_na_uti = np.minimum(np.asarray(hora, dtype=float), g.janela_h)
    resultado = pd.DataFrame({
        "diurese_ml": ml,
        "diurese_n": n,
        "diurese_ml_h": ml / horas_na_uti,
        "diurese_ml_kg_h": ml / horas_na_uti / peso,
    })
    return resultado.astype("float32"), {"volumes negativos": negativos}


COMPONENTES_SOFA = {"respiration_24hours": "sofa_respiratorio", "coagulation_24hours": "sofa_coagulacao",
                    "liver_24hours": "sofa_hepatico", "cardiovascular_24hours": "sofa_cardiovascular",
                    "cns_24hours": "sofa_neurologico", "renal_24hours": "sofa_renal", "sofa_24hours": "sofa_total"}


def bloco_sofa(estadias, grade):
    """O SOFA da última hora completa antes do momento da predição e a variação em 12h."""
    colunas = ", ".join(f"{c}::float AS {n}" for c, n in COMPONENTES_SOFA.items())
    sofa = sql(f"SELECT stay_id, endtime, {colunas} FROM mimiciv_derived.sofa WHERE stay_id = ANY(:ids)",
               ids=estadias.stay_id.tolist())
    sofa = _com_horas(sofa, estadias, "endtime").sort_values("x")
    nomes = list(COMPONENTES_SOFA.values())

    def no_momento(deslocamento):
        alvo = pd.DataFrame({"stay_id": grade.stay_id.to_numpy(), "x": grade.hora.to_numpy(dtype=float) - deslocamento,
                             "ordem": np.arange(len(grade))}).sort_values("x")
        junto = pd.merge_asof(alvo, sofa[["stay_id", "x"] + nomes], on="x", by="stay_id", direction="backward")
        return junto.sort_values("ordem")[nomes].reset_index(drop=True)

    agora, antes = no_momento(0), no_momento(12)
    resultado = agora.copy()
    resultado["sofa_sem_cardio"] = agora.sofa_total - agora.sofa_cardiovascular
    resultado["sofa_total_variacao"] = agora.sofa_total - antes.sofa_total
    resultado["sofa_sem_cardio_variacao"] = resultado.sofa_sem_cardio - (antes.sofa_total - antes.sofa_cardiovascular)
    return resultado.astype("float32"), {}


def bloco_demografia(estadias, grade, peso):
    """Idade, sexo, tempo de internação antes da UTI, UTI de entrada, peso e horas desde a entrada na UTI."""
    detalhe = sql("""SELECT stay_id, admission_age::float AS idade, (gender = 'M')::int AS sexo_masculino,
                            GREATEST(EXTRACT(EPOCH FROM icu_intime - admittime) / 3600, 0) AS horas_hospital_antes_uti
                     FROM mimiciv_derived.icustay_detail WHERE stay_id = ANY(:ids)""", ids=estadias.stay_id.tolist())
    por_estadia = estadias[["stay_id", "first_careunit"]].merge(detalhe, on="stay_id", how="left")
    for unidade, nome in UTIS.items():
        por_estadia[nome] = (por_estadia.first_careunit == unidade).astype(int)
    por_estadia["uti_neurologica"] = por_estadia.first_careunit.str.contains("Neuro", na=False).astype(int)
    por_estadia["uti_outras"] = 1 - por_estadia[list(UTIS.values()) + ["uti_neurologica"]].sum(axis=1).clip(upper=1)
    colunas = ["idade", "sexo_masculino", "horas_hospital_antes_uti"] + list(UTIS.values()) + ["uti_neurologica", "uti_outras"]
    resultado = grade[["stay_id"]].merge(por_estadia[["stay_id"] + colunas], on="stay_id", how="left")[colunas]
    resultado["peso"] = peso
    resultado["horas_na_uti"] = grade.hora.to_numpy(dtype=float)
    return resultado.astype("float32"), {}


def _intervalos_por_faixa(intervalos, grade_movel):
    """Expande períodos (início e fim em horas desde a entrada) nas faixas horárias que eles cobrem.

    Devolve, por faixa, as horas cobertas e o maior valor (dose) entre os períodos da faixa, e a marca
    "em uso" em cada hora inteira `h` coberta por algum período (início <= h < fim).
    """
    g = grade_movel
    horas = np.zeros(g.total)
    maior = np.full(g.total, -np.inf)
    em_uso = np.zeros(g.total, dtype=bool)
    if len(intervalos):
        ini, fim = intervalos.x_ini.to_numpy(), intervalos.x_fim.to_numpy()
        primeiro, ultimo = np.floor(ini).astype(np.int64) + 1, np.ceil(fim).astype(np.int64)
        n = np.maximum(ultimo - primeiro + 1, 0)
        linha = np.repeat(np.arange(len(intervalos)), n)
        k = np.repeat(primeiro, n) + (np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n))
        cobertas = np.minimum(fim[linha], k) - np.maximum(ini[linha], k - 1)
        pos, ok = g.faixas(intervalos.stay_id.to_numpy()[linha], k - 0.5)
        np.add.at(horas, pos[ok], np.clip(cobertas[ok], 0, 1))
        np.maximum.at(maior, pos[ok], intervalos.valor.to_numpy()[linha][ok])
        # Hora inteira h em uso: o período cobre o instante h, ou seja, a faixa h + 1 começa dentro dele
        no_inicio = (k - 1 >= ini[linha]) & (k - 1 < fim[linha])
        pos_h, ok_h = g.faixas(intervalos.stay_id.to_numpy()[linha], k - 1.5)
        em_uso[pos_h[ok_h & no_inicio]] = True
    return horas, np.where(np.isfinite(maior), maior, np.nan), em_uso


def bloco_tratamentos(estadias, grade_movel):
    """Ventilação invasiva, suporte não invasivo e vasopressor na janela e no momento da predição."""
    ids = estadias.stay_id.tolist()
    ventilacao = _com_horas(sql("""SELECT stay_id, starttime, endtime, ventilation_status FROM mimiciv_derived.ventilation
                                   WHERE stay_id = ANY(:ids)""", ids=ids), estadias, "starttime")
    ventilacao["x_ini"], ventilacao["x_fim"] = ventilacao.x, _horas(ventilacao.endtime, ventilacao.intime)
    vasopressor = _com_horas(sql("""SELECT stay_id, starttime, endtime, norepinephrine_equivalent_dose::float AS valor
                                    FROM mimiciv_derived.norepinephrine_equivalent_dose WHERE stay_id = ANY(:ids)""",
                                 ids=ids), estadias, "starttime")
    vasopressor["x_ini"], vasopressor["x_fim"] = vasopressor.x, _horas(vasopressor.endtime, vasopressor.intime)

    g = grade_movel
    vm = ventilacao[ventilacao.ventilation_status.isin(["InvasiveVent", "Tracheostomy"])].assign(valor=1.0)
    vni = ventilacao[ventilacao.ventilation_status.isin(["NonInvasiveVent", "HFNC"])].assign(valor=1.0)
    vm_horas, _, vm_uso = _intervalos_por_faixa(vm, g)
    vni_horas, _, _ = _intervalos_por_faixa(vni, g)
    vaso_horas, vaso_dose, vaso_uso = _intervalos_por_faixa(vasopressor, g)
    resultado = pd.DataFrame({
        "vm_no_tpred": vm_uso[g.pos_grade].astype(float),
        "vm_horas": np.minimum(g.soma(vm_horas), g.janela_h),
        "vni_ou_cateter_alto_fluxo": (g.soma(vni_horas) > 0).astype(float),
        "vasopressor_no_tpred": vaso_uso[g.pos_grade].astype(float),
        "vasopressor_horas": np.minimum(g.soma(vaso_horas), g.janela_h),
        "vasopressor_dose_max": np.nan_to_num(g.maximo(vaso_dose), nan=0.0),
    })
    return resultado.astype("float32"), {}


def calcular_atributos(estadias, grade, janela_h, janela_exames_h):
    """Todos os blocos de atributos para as janelas de uma parte das estadias.

    `estadias` tem `stay_id`, `hadm_id`, `subject_id`, `intime` e `first_careunit`; `grade` tem
    `stay_id` e `hora`, com as horas de cada estadia contíguas. Devolve os atributos (uma linha por
    janela, na ordem da grade, com `stay_id` e `hora`) e as medições descartadas em cada bloco.
    """
    grade = grade.reset_index(drop=True)
    g = GradeMovel(grade, janela_h)
    peso = _peso_no_tpred(estadias, grade)
    partes, removidos = [grade[["stay_id", "hora"]]], {}
    for nome, (atributos, descartes) in {
        "vitais": bloco_vitais(estadias, g),
        "exames": bloco_exames(estadias, grade, janela_exames_h),
        "urina": bloco_urina(estadias, g, peso, grade.hora.to_numpy()),
        "sofa": bloco_sofa(estadias, grade),
        "demografia": bloco_demografia(estadias, grade, peso),
        "tratamentos": bloco_tratamentos(estadias, g),
    }.items():
        partes.append(atributos.add_prefix(f"{nome}__"))
        removidos[nome] = descartes
    return pd.concat(partes, axis=1), removidos
