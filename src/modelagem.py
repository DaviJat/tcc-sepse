"""Divisão por paciente, modelos de referência e métricas, compartilhados pelos notebooks de modelagem."""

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


def metricas(rotulo, escore):
    """AUPRC (métrica principal) e AUROC de um escore contínuo."""
    return {"AUPRC": average_precision_score(rotulo, escore), "AUROC": roc_auc_score(rotulo, escore)}


def limiar_para_sensibilidade(rotulo, escore, sensibilidade):
    """O maior limiar com o qual pelo menos a sensibilidade pedida é atingida."""
    positivos = np.sort(np.asarray(escore)[np.asarray(rotulo) == 1])[::-1]
    k = int(np.ceil(sensibilidade * len(positivos)))
    return positivos[k - 1]


def sensibilidade_especificidade(rotulo, escore, limiar):
    """Sensibilidade, especificidade e valor preditivo positivo com o limiar dado."""
    rotulo = np.asarray(rotulo)
    alerta = np.asarray(escore) >= limiar
    vp = (alerta & (rotulo == 1)).sum()
    return {
        "sensibilidade": vp / (rotulo == 1).sum(),
        "especificidade": (~alerta & (rotulo == 0)).sum() / (rotulo == 0).sum(),
        "VPP": vp / alerta.sum() if alerta.sum() else np.nan,
    }


def bootstrap_por_paciente(rotulo, escore, paciente, funcao, n=1000, semente=0):
    """Intervalo de confiança de 95% por bootstrap, sorteando pacientes com reposição.

    `funcao(rotulo, escore)` devolve um dicionário de métricas. Sorteia pacientes, e não
    linhas, porque as estadias de um paciente não são independentes.
    """
    rotulo, escore, paciente = map(np.asarray, (rotulo, escore, paciente))
    rng = np.random.default_rng(semente)
    pacientes, inverso = np.unique(paciente, return_inverse=True)
    linhas = [np.flatnonzero(inverso == i) for i in range(len(pacientes))]

    amostras = []
    for _ in range(n):
        indices = np.concatenate([linhas[i] for i in rng.integers(0, len(pacientes), len(pacientes))])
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


def validacao_cruzada(modelo, X, y, partes):
    """Predição fora da parte (out-of-fold) de cada exemplo e as métricas de cada parte."""
    from sklearn.base import clone
    oof = np.zeros(len(y))
    por_parte = []
    for k in np.unique(partes):
        ajuste, validacao = partes != k, partes == k
        m = clone(modelo).fit(X[ajuste], y[ajuste])
        oof[validacao] = m.predict_proba(X[validacao])[:, 1]
        por_parte.append({"parte": int(k), **metricas(y[validacao], oof[validacao])})
    return oof, pd.DataFrame(por_parte)


def selecionar_blocos(blocos, X, y, partes, semente, min_ganho=0.002):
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
            _, por_parte = validacao_cruzada(modelo, X[colunas], y, partes)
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
            RandomForestClassifier(n_estimators=300, random_state=semente, n_jobs=-1),
            {"max_depth": [None, 6, 8, 12, 16],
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


def ajustar_hiperparametros(modelo, distribuicoes, X, y, partes, n_iter, semente):
    """Busca aleatória de hiperparâmetros, com as partes por paciente e a AUPRC como critério.

    Devolve o modelo com os melhores hiperparâmetros (ainda sem treinar), os hiperparâmetros
    e a tabela de todas as combinações testadas.
    """
    from sklearn.base import clone
    from sklearn.model_selection import RandomizedSearchCV
    divisoes = [(np.flatnonzero(partes != k), np.flatnonzero(partes == k)) for k in np.unique(partes)]
    busca = RandomizedSearchCV(modelo, distribuicoes, n_iter=n_iter, scoring="average_precision",
                               cv=divisoes, refit=False, random_state=semente, n_jobs=1)
    busca.fit(X, y)
    resultados = (pd.DataFrame(busca.cv_results_)
                  .sort_values("rank_test_score")[["params", "mean_test_score", "std_test_score"]])
    return clone(modelo).set_params(**busca.best_params_), busca.best_params_, resultados
