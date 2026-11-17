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

    O modelo é treinado sem pesos; os pesos (1 / fração nas negativas sorteadas) só entram nas métricas, para elas
    valerem para a proporção real de positivos.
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


def carregar_amostra(arquivo_janelas, pasta_atributos, alvo, partes, fracao_negativos, primeira_hora=1):
    """As janelas de treino de um alvo: todas as positivas e a fração sorteada das negativas, com os atributos.

    `alvo` é "sepse" ou "choque"; `partes` são as partes da divisão por paciente que entram; `primeira_hora` é a
    hora da primeira predição (as janelas antes dela ficam de fora). Usa a coluna `sorteio` (um número uniforme
    fixo por janela): a negativa entra se `sorteio < fracao`. Como o sorteio só depende da estadia e da hora, a
    amostra de um início mais tarde é exatamente a de um início mais cedo, sem as horas antes dele.
    Devolve as janelas com `stay_id`, `subject_id`, `hora`, `parte`, `rotulo`, `peso` e os atributos.
    """
    from pathlib import Path
    janelas = pd.read_parquet(arquivo_janelas, columns=["stay_id", "subject_id", "hora", "parte", "sorteio",
                                                        f"rotulo_{alvo}"]).rename(columns={f"rotulo_{alvo}": "rotulo"})
    janelas = janelas[janelas.rotulo.notna() & janelas.parte.isin(partes) & (janelas.hora >= primeira_hora)]
    janelas = janelas[(janelas.rotulo == 1) | (janelas.sorteio < fracao_negativos)].copy()
    janelas["rotulo"] = janelas.rotulo.astype(int)
    janelas["peso"] = np.where(janelas.rotulo == 1, 1.0, 1.0 / fracao_negativos)
    pedacos = []
    for arquivo in sorted(Path(pasta_atributos).glob("parte_*.parquet")):
        atributos = pd.read_parquet(arquivo)
        pedacos.append(janelas.drop(columns="sorteio").merge(atributos, on=["stay_id", "hora"]))
    return pd.concat(pedacos, ignore_index=True)


# O alerta: regras, alarmes um a um e matriz de confusão por estadia

REGRAS_DO_ALERTA = ["a cada hora", "2 horas seguidas", "média de 3 horas",
                    "silêncio de 6 h", "silêncio de 12 h", "silêncio de 24 h"]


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
    - silêncio de N h: o escore passa do limiar e o último alarme da estadia foi há N horas ou mais.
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
        n_horas = int(regra.removeprefix("silêncio de ").removesuffix("h").strip())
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


# As métricas dentro de cada faixa de horas da estadia, em que a hora quase não muda

FAIXAS_DE_HORA = [(1, 6, "1 a 5 h"), (6, 12, "6 a 11 h"), (12, 24, "12 a 23 h"), (24, 72, "24 a 71 h"),
                  (72, np.inf, "72 h ou mais")]


def metricas_por_grupo(rotulo, escore, peso, grupo):
    """AUPRC, AUROC e o desempenho ao acaso dentro de cada grupo de janelas, na ordem em que os grupos aparecem.

    `grupo` é o nome do grupo de cada janela (por exemplo, com ou sem vasopressor no momento da predição). Os grupos
    sem positivas ou sem negativas ficam de fora.
    """
    rotulo, escore, peso, grupo = map(np.asarray, (rotulo, escore, peso, grupo))
    linhas = []
    for nome in pd.unique(grupo):
        f = grupo == nome
        if rotulo[f].min() == rotulo[f].max():
            continue
        m = metricas(rotulo[f], escore[f], peso[f])
        acaso = np.average(rotulo[f], weights=peso[f])
        linhas.append({"grupo": nome, "janelas": int(f.sum()), "positivas": int(rotulo[f].sum()), "acaso": acaso,
                       "AUPRC": m["AUPRC"], "AUPRC / acaso": m["AUPRC"] / acaso, "AUROC": m["AUROC"]})
    return pd.DataFrame(linhas).set_index("grupo")


def metricas_por_faixa(rotulo, escore, peso, hora, faixas=FAIXAS_DE_HORA):
    """AUPRC, AUROC e o desempenho ao acaso (a proporção de positivas com os pesos) dentro de cada faixa de horas.

    Dentro de uma faixa, a hora da estadia quase não varia: um modelo que só soubesse a hora teria AUROC perto de
    0,5. É a medida de quanto o modelo separa as janelas pelo estado do paciente, e não pelo momento da estadia.
    """
    rotulo, escore, peso, hora = map(np.asarray, (rotulo, escore, peso, hora))
    linhas = []
    for inicio, fim, nome in faixas:
        f = (hora >= inicio) & (hora < fim)
        if f.sum() == 0 or rotulo[f].min() == rotulo[f].max():
            continue
        m = metricas(rotulo[f], escore[f], peso[f])
        acaso = np.average(rotulo[f], weights=peso[f])
        linhas.append({"faixa": nome, "janelas": int(f.sum()), "positivas": int(rotulo[f].sum()), "acaso": acaso,
                       "AUPRC": m["AUPRC"], "AUPRC / acaso": m["AUPRC"] / acaso, "AUROC": m["AUROC"]})
    return pd.DataFrame(linhas).set_index("faixa")


# A avaliação no teste: os modelos escolhidos no MLflow, a reconstrução, as predições de vários modelos de uma vez e o
# bootstrap pareado por paciente

def _valor_do_parametro(texto):
    """O valor de um parâmetro gravado como texto no MLflow: número, None ou o próprio texto ("sqrt", "l1")."""
    import ast
    try:
        return ast.literal_eval(texto)
    except (ValueError, SyntaxError):
        return texto


def escolhidos_do_mlflow(alvo, inicios, cliente=None):
    """O modelo com a marca `escolhido` de cada início, no experimento `{alvo}_h{inicio}` do MLflow.

    Devolve {início: {"modelo", "blocos", "hiperparametros", "cv_auprc", "cv_auroc", "run_id"}}. Os hiperparâmetros
    voltam do texto para os valores (`hp_*` nos parâmetros). Confere que cada experimento tem um só escolhido.
    """
    import mlflow
    cliente = cliente or mlflow.MlflowClient()
    escolhidos = {}
    for inicio in inicios:
        experimento = cliente.get_experiment_by_name(f"{alvo}_h{inicio}")
        assert experimento is not None, f"o experimento {alvo}_h{inicio} não existe"
        execucoes = cliente.search_runs([experimento.experiment_id], "tags.escolhido = 'sim'")
        assert len(execucoes) == 1, f"{alvo}_h{inicio}: {len(execucoes)} execuções marcadas como escolhidas"
        p, m = execucoes[0].data.params, execucoes[0].data.metrics
        assert p["alvo"] == alvo and int(p["primeira_hora"]) == inicio, f"{alvo}_h{inicio}: alvo ou início trocado"
        escolhidos[inicio] = {
            "modelo": p["modelo"], "blocos": p["blocos"].split("+"),
            "hiperparametros": {k.removeprefix("hp_"): _valor_do_parametro(v) for k, v in p.items() if k.startswith("hp_")},
            "cv_auprc": m["cv_auprc_media"], "cv_auroc": m["cv_auroc_media"], "run_id": execucoes[0].info.run_id,
        }
    return escolhidos


def reconstruir_modelo(nome, hiperparametros, semente):
    """O modelo `nome` da busca (`espacos_de_busca`, com as configurações fixas dela) com os hiperparâmetros dados,
    ainda sem treinar."""
    from sklearn.base import clone
    modelo, _ = espacos_de_busca(semente)[nome]
    return clone(modelo).set_params(**hiperparametros)


def prever_varios(modelos, pasta_atributos, chaves, manter=(), tamanho_lote=200_000):
    """O escore de vários modelos em todas as janelas de `chaves` (com `stay_id` e `hora`), lendo cada arquivo de
    atributos uma vez só.

    `modelos` é {nome: (modelo treinado, colunas)}; cada modelo vira uma coluna com o seu nome. `manter` são colunas
    de atributos que voltam junto (as das referências, por exemplo).
    """
    from pathlib import Path
    pedacos = []
    for arquivo in sorted(Path(pasta_atributos).glob("parte_*.parquet")):
        colunas = list(dict.fromkeys(["stay_id", "hora", *manter, *(c for _, cs in modelos.values() for c in cs)]))
        atributos = pd.read_parquet(arquivo, columns=colunas)
        junto = chaves.merge(atributos[atributos.stay_id.isin(chaves.stay_id.unique())], on=["stay_id", "hora"])
        saida = junto[chaves.columns.tolist() + list(manter)].copy()
        for nome, (modelo, cs) in modelos.items():
            saida[nome] = (np.concatenate([modelo.predict_proba(junto[cs].iloc[i:i + tamanho_lote])[:, 1]
                                           for i in range(0, len(junto), tamanho_lote)]) if len(junto) else np.array([]))
        pedacos.append(saida)
    return pd.concat(pedacos, ignore_index=True)


def auprc_auroc(rotulo, escore):
    """AUPRC e AUROC sem pesos, com uma ordenação só; dão os mesmos valores do scikit-learn (empates incluídos).

    A AUPRC é a precisão média (a soma, em cada corte distinto, do ganho de sensibilidade vezes a precisão) e a
    AUROC, a área pela regra do trapézio. É a versão rápida usada nos sorteios do bootstrap.
    """
    rotulo, escore = np.asarray(rotulo, dtype=float), np.asarray(escore, dtype=float)
    ordem = np.argsort(-escore, kind="mergesort")
    escore, rotulo = escore[ordem], rotulo[ordem]
    cortes = np.r_[np.flatnonzero(np.diff(escore)), len(escore) - 1]   # o último índice de cada valor distinto
    vp = np.cumsum(rotulo)[cortes]
    fp = cortes + 1 - vp
    sensibilidade, taxa_fp = vp / vp[-1], fp / fp[-1]
    auprc = np.sum(np.diff(np.r_[0.0, sensibilidade]) * vp / (vp + fp))
    tpr, fpr = np.r_[0.0, sensibilidade], np.r_[0.0, taxa_fp]
    auroc = np.sum(np.diff(fpr) * (tpr[1:] + tpr[:-1]) / 2)
    return {"AUPRC": auprc, "AUROC": auroc}


def bootstrap_comparacao(rotulo, escores, paciente, pares=(), n=200, semente=0):
    """AUPRC e AUROC de vários escores nas mesmas janelas, com o intervalo de confiança de 95% por bootstrap de
    pacientes, e as diferenças pareadas entre escores.

    `escores` é {nome: escore}; `pares` é uma lista de (a, b), e cada par dá a diferença a − b. Em cada sorteio, os
    mesmos pacientes valem para todos os escores: as diferenças são pareadas, e o intervalo delas desconta o que os
    escores têm em comum. Devolve uma tabela com o valor e o intervalo, indexada pelo escore (ou "a − b") e pela métrica.
    """
    rotulo, paciente = np.asarray(rotulo), np.asarray(paciente)
    escores = {nome: np.asarray(e, dtype=float) for nome, e in escores.items()}
    codigo = pd.factorize(paciente)[0]
    ordem = np.argsort(codigo, kind="stable")
    tamanho = np.bincount(codigo)
    comeco = np.r_[0, np.cumsum(tamanho)[:-1]]

    def medir(indices):
        valores = {nome: auprc_auroc(rotulo[indices], e[indices]) for nome, e in escores.items()}
        for a, b in pares:
            valores[f"{a} − {b}"] = {m: valores[a][m] - valores[b][m] for m in ("AUPRC", "AUROC")}
        return {(nome, m): v for nome, d in valores.items() for m, v in d.items()}

    rng = np.random.default_rng(semente)
    amostras = []
    for _ in range(n):
        sorteados = rng.integers(0, len(tamanho), len(tamanho))
        t = tamanho[sorteados]
        # As janelas dos pacientes sorteados: para cada um, as posições do começo dele em diante, na ordem por paciente
        indices = ordem[np.arange(t.sum()) + np.repeat(comeco[sorteados] - np.r_[0, np.cumsum(t)[:-1]], t)]
        if rotulo[indices].min() == rotulo[indices].max():
            continue
        amostras.append(medir(indices))
    amostras = pd.DataFrame(amostras)
    tabela = pd.DataFrame({"valor": pd.Series(medir(np.arange(len(rotulo)))),
                           "IC 2,5%": amostras.quantile(0.025), "IC 97,5%": amostras.quantile(0.975)})
    tabela.index.names = ["escore", "métrica"]
    return tabela


def corrigir_subamostragem(escore, fracao_negativos):
    """O escore de um modelo treinado com só uma fração das negativas, levado de volta à proporção real de positivas.

    Sorteando só uma fração f das negativas, a chance (p / (1 − p)) de ser positiva fica dividida por f; a correção
    multiplica a chance de volta por f: p · f / (p · f + 1 − p). Vale para modelos treinados sem pesos de classe.
    """
    p = np.asarray(escore, dtype=float)
    return p * fracao_negativos / (p * fracao_negativos + 1 - p)


def tabela_de_calibracao(rotulo, probabilidade, n_grupos=10):
    """A probabilidade média prevista e a proporção observada de positivas em `n_grupos` grupos com o mesmo número de
    janelas, do menor escore para o maior."""
    grupo = pd.qcut(pd.Series(probabilidade).rank(method="first"), n_grupos, labels=False)
    return (pd.DataFrame({"grupo": grupo + 1, "prevista": probabilidade, "observada": np.asarray(rotulo, dtype=float)})
            .groupby("grupo").agg(janelas=("prevista", "size"), prevista=("prevista", "mean"), observada=("observada", "mean")))


# O alerta por estadia: a varredura das regras e dos limiares, a escolha do ponto de operação, a antecedência e os
# alarmes falsos por grupo de estadias

def curva_do_alerta(predicoes, regras=REGRAS_DO_ALERTA, limiares=None):
    """O desempenho do alerta (`desempenho_alerta`) de cada regra em cada limiar.

    `predicoes` tem `stay_id`, `hora`, `rotulo` e `escore`, em ordem de estadia e hora. Sem `limiares`, usa os de
    `limiares_candidatos`. Devolve uma linha por regra e limiar.
    """
    limiares = limiares_candidatos(predicoes) if limiares is None else limiares
    linhas = []
    for regra in regras:
        for limiar in limiares:
            linhas.append({"regra": regra, "limiar": limiar, **desempenho_alerta(predicoes, alarmes(predicoes, limiar, regra))})
    return pd.DataFrame(linhas)


def escolher_alerta(curva, sensibilidade):
    """A regra e o limiar do alerta que alcança a sensibilidade por estadia pedida com menos alarmes por dia.

    Em cada regra, entre os limiares de `curva` (de `curva_do_alerta`) que alcançam a sensibilidade, fica o de menos
    alarmes por dia nas estadias sem o evento (no empate, o limiar mais alto). Depois, entre as regras, a de menos
    alarmes por dia. Devolve a regra escolhida e a tabela com o melhor limiar de cada regra (as regras que não alcançam
    a sensibilidade ficam de fora).
    """
    alcancam = curva[curva["sensibilidade por estadia"] >= sensibilidade]
    por_regra = (alcancam.sort_values(["alarmes por dia, sem o evento", "limiar"], ascending=[True, False])
                 .groupby("regra", sort=False).head(1).set_index("regra"))
    por_regra = por_regra.reindex([r for r in REGRAS_DO_ALERTA if r in por_regra.index])
    return por_regra["alarmes por dia, sem o evento"].idxmin(), por_regra


def antecedencia_do_primeiro_alarme(predicoes, alarme, t0):
    """Nas estadias com o evento alertadas a tempo (algum alarme nas 6h antes dele), as horas entre o primeiro alarme da
    estadia e o evento.

    `t0` é a hora do evento de cada estadia (Series indexada por `stay_id`, em horas desde a entrada na UTI). O primeiro
    alarme pode ter vindo antes das 6h (um alarme precoce): é quando a equipe foi avisada pela primeira vez.
    """
    alarme = np.asarray(alarme)
    com_alarme = predicoes[alarme]
    a_tempo = com_alarme.stay_id[com_alarme.rotulo == 1].unique()
    primeiro = com_alarme[com_alarme.stay_id.isin(a_tempo)].groupby("stay_id").hora.min()
    return (t0.reindex(primeiro.index) - primeiro).rename("horas antes do evento")


def estadias_sem_evento_com_alarme(predicoes, alarme, grupo):
    """Nas estadias sem o evento, quantas tiveram algum alarme, em cada grupo de estadias.

    `grupo` é o nome do grupo de cada estadia (Series indexada por `stay_id`).
    """
    por_estadia = pd.DataFrame({"stay_id": predicoes.stay_id.to_numpy(), "evento": predicoes.rotulo.to_numpy() == 1,
                                "alarme": np.asarray(alarme)}).groupby("stay_id").max()
    sem_evento = por_estadia[~por_estadia.evento]
    tabela = sem_evento.groupby(grupo.reindex(sem_evento.index).to_numpy()).alarme.agg(["size", "sum"])
    tabela.columns = ["estadias sem o evento", "com algum alarme"]
    tabela["% com algum alarme"] = 100 * tabela["com algum alarme"] / tabela["estadias sem o evento"]
    return tabela.rename_axis("grupo")


def janelas_do_alerta(tabela, t0, inicio, escore, rotulo="rotulo"):
    """As janelas de um alerta a partir do início, com `rotulo` e `escore`, em ordem de estadia e hora.

    `t0` é a hora do evento de cada estadia (Series por `stay_id`). Como no notebook 11, ficam de fora as estadias
    com o evento sem nenhuma janela positiva a partir do início: os alarmes delas não seriam falsos, mas o modelo
    não tem janela em que avisá-lo a tempo.
    """
    j = tabela[tabela.hora >= inicio]
    j = pd.DataFrame({"stay_id": j.stay_id.to_numpy(), "hora": j.hora.to_numpy(),
                      "rotulo": j[rotulo].to_numpy(), "escore": j[escore].to_numpy()})
    j = j[j.rotulo.notna()].astype({"rotulo": int})
    sem_positiva = j.groupby("stay_id").rotulo.transform("max") == 0
    j = j[~(sem_positiva & j.stay_id.map(t0).notna())]
    return j.sort_values(["stay_id", "hora"]).reset_index(drop=True)


def disfuncao_a_frente(pasta_atributos, estadias, horas=7):
    """Se o SOFA total chega a 2 ou mais em alguma das `horas` seguintes da grade, para cada janela das estadias.

    O SOFA de cada hora só entra na grade quando a hora termina; por isso, um início de sepse nas 6 h seguintes
    aparece até a 7ª hora. Devolve `stay_id`, `hora` e `disfuncao` (0 ou 1).
    """
    from pathlib import Path
    estadias = set(np.asarray(estadias).tolist())
    sofa = pd.concat([pd.read_parquet(a, columns=["stay_id", "hora", "sofa__sofa_total"])
                      for a in sorted(Path(pasta_atributos).glob("parte_*.parquet"))], ignore_index=True)
    sofa = sofa[sofa.stay_id.isin(estadias)].sort_values(["stay_id", "hora"]).reset_index(drop=True)
    # As horas de cada estadia são contíguas na grade: deslocar k linhas dentro da estadia é olhar k horas à frente
    grupo = sofa.groupby("stay_id").sofa__sofa_total
    maximo = grupo.shift(-1)
    for k in range(2, horas + 1):
        maximo = np.fmax(maximo, grupo.shift(-k))
    return pd.DataFrame({"stay_id": sofa.stay_id, "hora": sofa.hora, "disfuncao": (maximo >= 2).astype(int)})


def unidades_da_literatura(predicoes, alarme, proporcao_referencia):
    """O alerta por estadia nas unidades dos trabalhos de referência, com as razões de custo também ajustadas à
    proporção de estadias com o evento da referência.

    As razões (estadias sem o evento alertadas por estadia com o evento alertada e alarmes falsos por verdadeiro)
    crescem com (1 − p) / p, em que p é a proporção de estadias com o evento; o ajuste as multiplica por
    [(1 − p_ref) / p_ref] / [(1 − p) / p]. É aproximado: supõe que a sensibilidade e a especificidade não mudam com
    a população.
    """
    alarme = np.asarray(alarme)
    positiva = predicoes.rotulo.to_numpy() == 1
    e = pd.DataFrame({"evento": positiva, "pegou": alarme & positiva, "alarme": alarme}).groupby(
        predicoes.stay_id.to_numpy()).any()
    com, sem = e[e.evento], e[~e.evento]
    p = e.evento.mean()
    ajuste = ((1 - proporcao_referencia) / proporcao_referencia) / ((1 - p) / p)
    t = tipos_de_alarme(predicoes, alarme)
    por_estadia = sem.alarme.sum() / com.pegou.sum()
    por_alarme = t["falsos"] / t["verdadeiros"]
    return {"estadias com o evento (%)": 100 * p, "sensibilidade por estadia (%)": 100 * com.pegou.mean(),
            "especificidade por estadia (%)": 100 * (1 - sem.alarme.mean()),
            "estadias com algum alarme (%)": 100 * e.alarme.mean(),
            "sem o evento alertadas por com o evento alertada": por_estadia,
            "  ajustado à referência": por_estadia * ajuste,
            "alarmes falsos por verdadeiro": por_alarme, "  ajustados à referência": por_alarme * ajuste}
