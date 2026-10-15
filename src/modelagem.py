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
