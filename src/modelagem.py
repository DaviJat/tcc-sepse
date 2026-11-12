"""Divisão por paciente, leitura das janelas, modelos, métricas e avaliação por estadia.

Nas janelas deslizantes, o treino usa todas as janelas positivas e uma fração sorteada das negativas
(o sorteio é uniforme, então não muda a distribuição das horas). Para as métricas continuarem valendo
para a proporção real de positivos, cada negativa sorteada recebe o peso 1 / fração.
"""

import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier


def partes_por_paciente(rotulo, paciente, n_partes, semente):
    """Divide os exemplos em n_partes por paciente, estratificadas pelo rótulo.

    Devolve, para cada exemplo, o número da parte (0 a n_partes − 1). Todas as linhas de
    um paciente ficam na mesma parte. O shuffle=True do StratifiedGroupKFold embaralha as
    contagens de classe sem embaralhar os grupos junto (bug do scikit-learn 1.7) e desfaz
    a estratificação; por isso, os pacientes são renumerados em ordem aleatória antes, e
    a divisão roda sem shuffle.
    """
    rng = np.random.default_rng(semente)
    pacientes = pd.unique(paciente)
    grupo = pd.Series(paciente).map(dict(zip(pacientes, rng.permutation(len(pacientes))))).to_numpy()

    parte = np.empty(len(rotulo), dtype=int)
    divisao = StratifiedGroupKFold(n_splits=n_partes)
    for i, (_, indices) in enumerate(divisao.split(np.zeros(len(rotulo)), rotulo, groups=grupo)):
        parte[indices] = i
    return parte


def criar_modelos(semente):
    """Os quatro modelos de referência, com os hiperparâmetros padrão das bibliotecas.

    A regressão logística fica num Pipeline com imputação pela mediana, indicador de
    ausência e padronização, ajustados só nos dados de treino de cada ajuste. Os modelos
    de árvore lidam com valores ausentes por conta própria.
    """
    return {
        "Regressão Logística": make_pipeline(
            SimpleImputer(strategy="median", add_indicator=True),
            StandardScaler(),
            LogisticRegression(max_iter=5000),
        ),
        "Random Forest": RandomForestClassifier(random_state=semente, n_jobs=-1),
        "XGBoost": XGBClassifier(random_state=semente, n_jobs=-1),
        "LightGBM": LGBMClassifier(random_state=semente, n_jobs=-1, verbose=-1),
    }


def metricas(rotulo, escore, pesos=None):
    """AUPRC (métrica principal) e AUROC de um escore contínuo, com o peso de cada janela."""
    return {"AUPRC": average_precision_score(rotulo, escore, sample_weight=pesos),
            "AUROC": roc_auc_score(rotulo, escore, sample_weight=pesos)}


def limiar_para_sensibilidade(rotulo, escore, sensibilidade):
    """O maior limiar com o qual pelo menos a sensibilidade pedida é atingida."""
    positivos = np.sort(np.asarray(escore)[np.asarray(rotulo) == 1])[::-1]
    k = int(np.ceil(sensibilidade * len(positivos)))
    return positivos[k - 1]


def sensibilidade_especificidade(rotulo, escore, limiar, pesos=None):
    """Sensibilidade, especificidade e valor preditivo positivo por janela, com o limiar dado."""
    rotulo = np.asarray(rotulo)
    pesos = np.ones(len(rotulo)) if pesos is None else np.asarray(pesos)
    alerta = np.asarray(escore) >= limiar
    vp = pesos[alerta & (rotulo == 1)].sum()
    fp = pesos[alerta & (rotulo == 0)].sum()
    return {
        "sensibilidade": vp / pesos[rotulo == 1].sum(),
        "especificidade": pesos[~alerta & (rotulo == 0)].sum() / pesos[rotulo == 0].sum(),
        "VPP": vp / (vp + fp) if vp + fp else np.nan,
    }


def matriz_de_confusao(rotulo, escore, limiar, pesos=None):
    """Matriz de confusão por janela com o limiar dado: linhas são o rótulo real, colunas o alerta."""
    rotulo = np.asarray(rotulo)
    pesos = np.ones(len(rotulo)) if pesos is None else np.asarray(pesos)
    alerta = np.asarray(escore) >= limiar
    contagem = [[pesos[(rotulo == r) & (alerta == a)].sum() for a in (True, False)] for r in (1, 0)]
    return pd.DataFrame(contagem, index=pd.Index(["positiva", "negativa"], name="janela"),
                        columns=pd.Index(["com alerta", "sem alerta"], name="alerta"))


def bootstrap_por_paciente(rotulo, escore, paciente, funcao, n=200, semente=0):
    """Intervalo de confiança de 95% por bootstrap, sorteando pacientes com reposição.

    `funcao(rotulo, escore)` devolve um dicionário de métricas. Sorteia pacientes, e não janelas,
    porque as janelas de um paciente não são independentes.
    """
    rotulo, escore, paciente = map(np.asarray, (rotulo, escore, paciente))
    rng = np.random.default_rng(semente)
    ordem = np.argsort(paciente, kind="stable")
    _, inicio, tamanho = np.unique(paciente[ordem], return_index=True, return_counts=True)

    amostras = []
    for _ in range(n):
        sorteados = rng.integers(0, len(inicio), len(inicio))
        indices = ordem[np.concatenate([np.arange(inicio[i], inicio[i] + tamanho[i]) for i in sorteados])]
        if rotulo[indices].min() == rotulo[indices].max():
            continue
        amostras.append(funcao(rotulo[indices], escore[indices]))
    amostras = pd.DataFrame(amostras)
    return pd.DataFrame({
        "valor": pd.Series(funcao(rotulo, escore)),
        "IC 2,5%": amostras.quantile(0.025),
        "IC 97,5%": amostras.quantile(0.975),
    })


def valores_shap(modelo, X):
    """Valores SHAP (TreeSHAP) de um modelo de árvore: uma linha por exemplo, uma coluna por atributo.

    O XGBoost e o LightGBM calculam os valores nativamente (na escala do log da razão de
    chances); o shap 0.48 não lê os modelos do XGBoost 3. No Random Forest, o TreeExplainer
    do shap dá os valores na escala da probabilidade da classe positiva.
    """
    if isinstance(modelo, XGBClassifier):
        from xgboost import DMatrix
        return modelo.get_booster().predict(DMatrix(X, missing=np.nan), pred_contribs=True)[:, :-1]
    if isinstance(modelo, LGBMClassifier):
        return modelo.predict(X, pred_contrib=True)[:, :-1]
    import shap
    valores = shap.TreeExplainer(modelo)(X).values
    return valores[:, :, 1] if valores.ndim == 3 else valores


def validacao_cruzada(modelo, X, y, partes, pesos=None):
    """Predição fora da parte (out-of-fold) de cada janela e as métricas de cada parte.

    O modelo é treinado sem pesos; os pesos (1 / fração nas negativas sorteadas) só entram nas
    métricas, para elas valerem para a proporção real de positivos.
    """
    from sklearn.base import clone
    pesos = np.ones(len(y)) if pesos is None else np.asarray(pesos)
    oof = np.zeros(len(y))
    por_parte = []
    for k in np.unique(partes):
        ajuste, validacao = np.flatnonzero(partes != k), np.flatnonzero(partes == k)
        m = clone(modelo).fit(X.iloc[ajuste], y[ajuste])
        oof[validacao] = m.predict_proba(X.iloc[validacao])[:, 1]
        por_parte.append({"parte": int(k), **metricas(y[validacao], oof[validacao], pesos[validacao])})
    return oof, pd.DataFrame(por_parte)


def selecionar_blocos(blocos, X, y, partes, semente, min_ganho=0.002, pesos=None):
    """Seleção progressiva (forward) de blocos de atributos pela AUPRC média da validação cruzada.

    Começa sem nenhum bloco e, a cada passo, acrescenta o bloco que mais aumenta a AUPRC de um
    LightGBM com os hiperparâmetros padrão. Para quando nenhum bloco aumenta a AUPRC em pelo
    menos `min_ganho`. Devolve os blocos escolhidos, na ordem, e o histórico de cada passo.
    """
    escolhidos, historico, melhor = [], [], 0.0
    while True:
        candidatos = {}
        for bloco in [b for b in blocos if b not in escolhidos]:
            colunas = list(dict.fromkeys(c for b in escolhidos + [bloco] for c in blocos[b]))
            modelo = LGBMClassifier(random_state=semente, n_jobs=-1, verbose=-1)
            _, por_parte = validacao_cruzada(modelo, X[colunas], y, partes, pesos)
            candidatos[bloco] = por_parte.AUPRC.mean()
            historico.append({"passo": len(escolhidos) + 1, "blocos": " + ".join(escolhidos + [bloco]),
                              "AUPRC": candidatos[bloco]})
        if not candidatos:
            break
        bloco, auprc = max(candidatos.items(), key=lambda kv: kv[1])
        if auprc - melhor < min_ganho:
            break
        escolhidos.append(bloco)
        melhor = auprc
    return escolhidos, pd.DataFrame(historico)


def espacos_de_busca(semente):
    """Os modelos e as distribuições de hiperparâmetros da busca aleatória."""
    from scipy.stats import loguniform, randint, uniform
    return {
        "Regressão Logística": (
            make_pipeline(SimpleImputer(strategy="median", add_indicator=True), StandardScaler(),
                          LogisticRegression(solver="liblinear", max_iter=5000)),
            {"logisticregression__C": loguniform(1e-3, 10),
             "logisticregression__penalty": ["l1", "l2"],
             "logisticregression__class_weight": [None, "balanced"]},
        ),
        "Random Forest": (
            RandomForestClassifier(n_estimators=200, random_state=semente, n_jobs=-1),
            {"max_depth": [None, 6, 8, 12, 16],
             "max_samples": [0.2, 0.4, None],
             "min_samples_leaf": randint(1, 50),
             "max_features": ["sqrt", 0.1, 0.2, 0.3],
             "class_weight": [None, "balanced_subsample"]},
        ),
        "XGBoost": (
            XGBClassifier(random_state=semente, n_jobs=-1, tree_method="hist"),
            {"n_estimators": randint(100, 800),
             "learning_rate": loguniform(0.01, 0.2),
             "max_depth": randint(2, 8),
             "min_child_weight": randint(1, 20),
             "subsample": uniform(0.6, 0.4),
             "colsample_bytree": uniform(0.3, 0.7),
             "reg_lambda": loguniform(0.1, 20)},
        ),
        "LightGBM": (
            LGBMClassifier(random_state=semente, n_jobs=-1, verbose=-1, subsample_freq=1),
            {"n_estimators": randint(100, 800),
             "learning_rate": loguniform(0.01, 0.2),
             "num_leaves": randint(7, 63),
             "min_child_samples": randint(10, 120),
             "subsample": uniform(0.6, 0.4),
             "colsample_bytree": uniform(0.3, 0.7),
             "reg_lambda": loguniform(0.1, 20)},
        ),
    }


def ajustar_hiperparametros(modelo, distribuicoes, X, y, partes, n_iter, semente, pesos=None):
    """Busca aleatória de hiperparâmetros, com as partes por paciente e a AUPRC (com pesos) como critério.

    Sorteia `n_iter` combinações e avalia cada uma na validação cruzada. Devolve o modelo com os
    melhores hiperparâmetros (ainda sem treinar), os hiperparâmetros e a tabela das combinações.
    """
    from sklearn.base import clone
    from sklearn.model_selection import ParameterSampler
    resultados = []
    for parametros in ParameterSampler(distribuicoes, n_iter=n_iter, random_state=semente):
        _, por_parte = validacao_cruzada(clone(modelo).set_params(**parametros), X, y, partes, pesos)
        resultados.append({"params": parametros, "AUPRC média": por_parte.AUPRC.mean(),
                           "desvio": por_parte.AUPRC.std(), "AUROC média": por_parte.AUROC.mean()})
    resultados = pd.DataFrame(resultados).sort_values("AUPRC média", ascending=False).reset_index(drop=True)
    melhores = resultados.params.iloc[0]
    return clone(modelo).set_params(**melhores), melhores, resultados


def carregar_amostra(arquivo_janelas, pasta_atributos, alvo, partes, fracao_negativos):
    """As janelas de treino de um alvo: todas as positivas e a fração sorteada das negativas, com os atributos.

    `alvo` é "sepse" ou "choque"; `partes` são as partes da divisão por paciente que entram. Usa a
    coluna `sorteio` (um número uniforme fixo por janela): a negativa entra se `sorteio < fracao`.
    Devolve as janelas com `stay_id`, `subject_id`, `hora`, `parte`, `rotulo`, `peso` e os atributos.
    """
    import pyarrow.parquet as pq
    from pathlib import Path
    janelas = pd.read_parquet(arquivo_janelas, columns=["stay_id", "subject_id", "hora", "parte", "sorteio",
                                                        f"rotulo_{alvo}"]).rename(columns={f"rotulo_{alvo}": "rotulo"})
    janelas = janelas[janelas.rotulo.notna() & janelas.parte.isin(partes)]
    janelas = janelas[(janelas.rotulo == 1) | (janelas.sorteio < fracao_negativos)].copy()
    janelas["rotulo"] = janelas.rotulo.astype(int)
    janelas["peso"] = np.where(janelas.rotulo == 1, 1.0, 1.0 / fracao_negativos)
    pedacos = []
    for arquivo in sorted(Path(pasta_atributos).glob("parte_*.parquet")):
        atributos = pq.read_table(arquivo).to_pandas()
        pedacos.append(janelas.drop(columns="sorteio").merge(atributos, on=["stay_id", "hora"]))
    return pd.concat(pedacos, ignore_index=True)


def prever_janelas(modelo, colunas, pasta_atributos, chaves, tamanho_lote=200_000):
    """Escore do modelo em todas as janelas de `chaves` (com `stay_id` e `hora`), lendo os atributos por partes."""
    import pyarrow.parquet as pq
    from pathlib import Path
    pedacos = []
    for arquivo in sorted(Path(pasta_atributos).glob("parte_*.parquet")):
        atributos = pq.read_table(arquivo).to_pandas()
        junto = chaves.merge(atributos, on=["stay_id", "hora"])
        escore = np.concatenate([modelo.predict_proba(junto[colunas].iloc[i:i + tamanho_lote])[:, 1]
                                 for i in range(0, len(junto), tamanho_lote)]) if len(junto) else np.array([])
        pedacos.append(junto[chaves.columns.tolist()].assign(escore=escore))
    return pd.concat(pedacos, ignore_index=True)


def avaliar_por_estadia(predicoes, limiar):
    """Métricas por estadia de um alerta que dispara quando o escore passa do limiar.

    `predicoes` tem `stay_id`, `hora`, `rotulo`, `escore` e `horas_ate_evento` (o t0 do evento menos a
    hora da janela; vazio nas estadias sem o evento). Nas estadias com o evento: a proporção com algum
    alerta antes dele, com alerta dentro do horizonte e a antecedência do primeiro alerta. Nas estadias
    sem o evento: a proporção com algum alerta e os alertas por dia de UTI avaliado.
    """
    p = predicoes.assign(alerta=predicoes.escore >= limiar)
    com_evento = p.groupby("stay_id").rotulo.max() == 1
    e = p[p.stay_id.isin(com_evento.index[com_evento])]
    s = p[p.stay_id.isin(com_evento.index[~com_evento])]
    primeiro = e[e.alerta].sort_values("hora").groupby("stay_id").horas_ate_evento.first()
    return pd.Series({
        "estadias com o evento": int(com_evento.sum()),
        "com algum alerta antes do evento (%)": 100 * e.groupby("stay_id").alerta.any().mean(),
        "com alerta dentro do horizonte (%)": 100 * e[e.rotulo == 1].groupby("stay_id").alerta.any().mean(),
        "antecedência do primeiro alerta, mediana (h)": primeiro.median(),
        "antecedência do primeiro alerta, percentil 25 (h)": primeiro.quantile(0.25),
        "antecedência do primeiro alerta, percentil 75 (h)": primeiro.quantile(0.75),
        "estadias sem o evento": int((~com_evento).sum()),
        "sem o evento com algum alerta (%)": 100 * s.groupby("stay_id").alerta.any().mean(),
        "alertas por dia, sem o evento": s.alerta.sum() / (len(s) / 24) if len(s) else np.nan,
    })


# O alerta: regras, alarmes um a um e matriz de confusão por estadia (notebook 09)

REGRAS_DO_ALERTA = ["a cada hora", "2 horas seguidas", "média de 3 horas",
                    "silêncio de 6h", "silêncio de 12h", "silêncio de 24h"]


def limiares_candidatos(predicoes, n=80):
    """Os limiares avaliados nas curvas do alerta: `n` quantis dos escores das janelas positivas.

    Uma grade nos quantis de todas as janelas fica grossa justamente onde estão os pontos de operação: as
    positivas são de 0,2% a 1% das janelas, e os limiares que pegam 50% a 80% das estadias com o evento
    ficam entre os últimos quantis. Os escores negativos (janelas bloqueadas por um portão) ficam de fora.
    """
    escore = predicoes.escore.to_numpy()
    escore = escore[(predicoes.rotulo.to_numpy() == 1) & (escore >= 0)]
    return np.unique(np.quantile(escore, np.linspace(0, 0.995, n)))


def alarmes(predicoes, limiar, regra):
    """Os alarmes de cada janela pela regra; as janelas precisam estar em ordem de estadia e hora.

    - a cada hora: o escore da hora passa do limiar;
    - 2 horas seguidas: o escore da hora e o da hora anterior passam do limiar;
    - média de 3 horas: a média dos escores das últimas 3 horas passa do limiar;
    - silêncio de Nh: o escore passa do limiar e o último alarme da estadia foi há N horas ou mais.
    """
    escore = predicoes.escore.to_numpy()
    stays, horas = predicoes.stay_id.to_numpy(), predicoes.hora.to_numpy().astype(np.int64)
    acima = escore >= limiar
    mesma = (stays[1:] == stays[:-1]) & (horas[1:] == horas[:-1] + 1)   # a janela anterior é a hora anterior da estadia
    if regra == "a cada hora":
        return acima
    if regra == "2 horas seguidas":
        return acima & np.r_[False, acima[:-1] & mesma]
    if regra == "média de 3 horas":
        um = np.r_[False, mesma]                                   # a janela anterior é da mesma estadia
        dois = np.r_[False, False, mesma[1:] & mesma[:-1]]         # e a de duas horas antes também
        soma = escore + np.r_[0, escore[:-1]] * um + np.r_[0, 0, escore[:-2]] * dois
        return soma / (1 + um + dois) >= limiar
    if regra.startswith("silêncio de "):
        n_horas = int(regra.removeprefix("silêncio de ").removesuffix("h"))
        # Cada janela acima do limiar recebe uma chave crescente (estadia, hora). Depois de um alarme, o próximo é a
        # primeira janela acima do limiar com chave >= a do alarme + N: da mesma estadia, N horas depois ou mais, ou
        # de uma estadia seguinte (as chaves de estadias diferentes ficam a 1 milhão de horas umas das outras)
        candidatos = np.flatnonzero(acima)
        chave = (pd.factorize(stays)[0].astype(np.int64) * 1_000_000 + horas)[candidatos]
        saida = np.zeros(len(escore), dtype=bool)
        j = 0
        while j < len(candidatos):
            saida[candidatos[j]] = True
            j = np.searchsorted(chave, chave[j] + n_horas)
        return saida
    raise ValueError(regra)


def _por_estadia(predicoes, alarme):
    """Por estadia: se tem o evento (alguma janela positiva), se teve alarme numa janela positiva e se teve algum alarme."""
    codigo = pd.factorize(predicoes.stay_id.to_numpy())[0]
    positiva = predicoes.rotulo.to_numpy() == 1
    evento = np.bincount(codigo, weights=positiva.astype(float)) > 0
    pegou = np.bincount(codigo, weights=(alarme & positiva).astype(float)) > 0
    algum = np.bincount(codigo, weights=np.asarray(alarme, dtype=float)) > 0
    return codigo, positiva, evento, pegou, algum


def tipos_de_alarme(predicoes, alarme):
    """Cada alarme é verdadeiro (numa janela positiva: o evento começa nas 6h seguintes), precoce (numa janela
    negativa de uma estadia com o evento, que vem mais de 6h depois) ou falso (numa estadia sem o evento)."""
    codigo, positiva, evento, _, _ = _por_estadia(predicoes, alarme)
    com_evento = evento[codigo]
    return {"verdadeiros": int((alarme & positiva).sum()),
            "precoces": int((alarme & ~positiva & com_evento).sum()),
            "falsos": int((alarme & ~com_evento).sum())}


def desempenho_alerta(predicoes, alarme):
    """O alerta por estadia e por alarme; as janelas precisam estar em ordem de estadia e hora.

    Por estadia: a sensibilidade (estadias com o evento com algum alarme nas 6h anteriores a ele), a proporção
    das estadias sem o evento com algum alarme, o valor preditivo positivo (VPP) por estadia e os alarmes por
    dia nas estadias sem o evento. Por alarme (`tipos_de_alarme`): os alarmes falsos e os precoces para cada
    alarme verdadeiro.
    """
    codigo, _, evento, pegou, algum = _por_estadia(predicoes, alarme)
    vp, fp = int((pegou & evento).sum()), int((algum & ~evento).sum())
    sem_evento = ~evento[codigo]
    t = tipos_de_alarme(predicoes, alarme)
    return {
        "sensibilidade por estadia": vp / evento.sum(),
        "estadias sem o evento com alarme (%)": 100 * fp / (~evento).sum(),
        "VPP por estadia (%)": 100 * vp / (vp + fp) if vp + fp else np.nan,
        "alarmes por dia, sem o evento": alarme[sem_evento].sum() / (sem_evento.sum() / 24),
        "alarmes falsos por verdadeiro": t["falsos"] / t["verdadeiros"] if t["verdadeiros"] else np.nan,
        "alarmes precoces por verdadeiro": t["precoces"] / t["verdadeiros"] if t["verdadeiros"] else np.nan,
    }


def matriz_por_estadia(predicoes, alarme):
    """Matriz de confusão por estadia, com as definições de `desempenho_alerta`: uma estadia com o evento conta
    como com alarme quando teve alarme nas 6h anteriores a ele; uma sem o evento, quando teve algum alarme."""
    _, _, evento, pegou, algum = _por_estadia(predicoes, alarme)
    alertou = np.where(evento, pegou, algum)
    return pd.DataFrame([[(alertou & evento).sum(), (~alertou & evento).sum()],
                         [(alertou & ~evento).sum(), (~alertou & ~evento).sum()]],
                        index=pd.Index(["com o evento", "sem o evento"], name="estadia"),
                        columns=pd.Index(["com alarme", "sem alarme"], name="alarme"))
