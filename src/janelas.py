"""Janelas deslizantes: a grade horária de cada estadia, com os rótulos da sepse e do choque.

Cada estadia gera uma janela por hora inteira de UTI, da hora `primeira_hora` até a última hora inteira na UTI.
Na hora `h` (horas desde a entrada), o momento da predição é `t_pred = entrada + h`. Os rótulos não dependem da
primeira hora: a grade é gerada uma vez, desde a hora 1, e cada modelo usa as janelas a partir da sua primeira
predição (1 h, 6 h ou 12 h; notebook 03, seção 3.2.7).

Para cada alvo, a janela recebe:
- rótulo 1 se o evento começa nas próximas `horizonte_h` horas: `t_pred < t0 <= t_pred + horizonte_h`;
- rótulo 0 se o evento não começa nesse intervalo e o intervalo inteiro foi observado: o horizonte termina dentro
  da UTI e, no choque das estadias com sepse, antes do fim do período em que o choque foi procurado;
- vazio (a janela não entra no modelo daquele alvo) depois do início do evento ou com o horizonte não observado.

Na sepse, a janela também fica vazia quando o SOFA no momento da predição já é 2 ou mais: o início da sepse é o
começo de um episódio de SOFA >= 2, e o paciente que já está num episódio não pode começar outro (o conjunto em
risco). O SOFA ausente não tira a janela.
"""

import numpy as np
import pandas as pd

from src.db import sql


def _horas(estadias, coluna):
    return ((estadias[coluna] - estadias.intime) / pd.Timedelta(hours=1)).to_numpy(dtype=float)


def _janelas_por_estadia(estadias, primeira_hora):
    """Número de janelas de cada estadia; a estadia sem horário de saída não gera janelas."""
    duracao = np.nan_to_num(_horas(estadias, "outtime"), nan=0.0)
    return np.maximum(np.floor(duracao).astype(int) - primeira_hora + 1, 0)


def gerar_grade(estadias, primeira_hora):
    """Uma linha por estadia e hora: `stay_id` e `hora`, de `primeira_hora` até a última hora inteira na UTI."""
    n = _janelas_por_estadia(estadias, primeira_hora)
    stay = np.repeat(estadias.stay_id.to_numpy(), n)
    inicio = np.repeat(np.cumsum(n) - n, n)
    hora = np.arange(n.sum()) - inicio + primeira_hora
    return pd.DataFrame({"stay_id": stay, "hora": hora.astype(np.int32)})


def sofa_no_tpred(estadias, grade):
    """O SOFA total no momento da predição de cada janela da grade, na ordem da grade.

    É o `sofa_24hours` da última hora completa do SOFA horário da mimic-code (`endtime` até o momento da predição).
    Vazio quando a estadia ainda não tem nenhuma hora de SOFA.
    """
    sofa = sql("""SELECT stay_id, endtime, sofa_24hours::float AS sofa FROM mimiciv_derived.sofa
                  WHERE stay_id = ANY(:ids)""", ids=estadias.stay_id.tolist())
    sofa = sofa.merge(estadias[["stay_id", "intime"]], on="stay_id")
    sofa["x"] = (sofa.endtime - sofa.intime) / pd.Timedelta(hours=1)
    alvo = pd.DataFrame({"stay_id": grade.stay_id.to_numpy(), "x": grade.hora.to_numpy(dtype=float),
                         "ordem": np.arange(len(grade))}).sort_values("x")
    junto = pd.merge_asof(alvo, sofa[["stay_id", "x", "sofa"]].sort_values("x"), on="x", by="stay_id",
                          direction="backward")
    return junto.sort_values("ordem").sofa.to_numpy()


def _rotulo(t_pred_h, t0_h, fim_observado_h, horizonte_h):
    """Rótulo de um alvo em cada janela (1, 0 ou vazio), com os horários em horas desde a entrada."""
    t0 = np.where(np.isnan(t0_h), np.inf, t0_h)
    positivo = (t_pred_h < t0) & (t0 <= t_pred_h + horizonte_h)
    negativo = (t0 > t_pred_h + horizonte_h) & (t_pred_h + horizonte_h <= fim_observado_h)
    rotulo = pd.array(np.where(positivo, 1, 0), dtype="Int8")
    rotulo[~(positivo | negativo)] = pd.NA
    return rotulo


def rotular_janelas(estadias, primeira_hora, horizonte_h, sofa=None):
    """A grade de janelas com os rótulos `rotulo_sepse` e `rotulo_choque`.

    `estadias` precisa das colunas `stay_id`, `subject_id`, `intime`, `outtime`, `t0_sepse`, `t0_choque` e
    `fim_busca_choque` (o fim do período em que o choque foi procurado, só nas estadias com sepse); os horários vazios
    indicam que a estadia não tem o evento. `sofa` é o SOFA no momento da predição de cada janela, na ordem de
    `gerar_grade`; com ele, as janelas com SOFA >= 2 ficam sem rótulo de sepse.
    """
    n = _janelas_por_estadia(estadias, primeira_hora)
    grade = gerar_grade(estadias, primeira_hora)

    duracao_h = _horas(estadias, "outtime")
    fim_busca_h = _horas(estadias, "fim_busca_choque")
    fim_choque_h = np.fmin(duracao_h, np.where(np.isnan(fim_busca_h), np.inf, fim_busca_h))

    def repetir(valores):
        return np.repeat(valores, n)

    t_pred_h = grade.hora.to_numpy(dtype=float)
    grade["subject_id"] = repetir(estadias.subject_id.to_numpy())
    grade["rotulo_sepse"] = _rotulo(t_pred_h, repetir(_horas(estadias, "t0_sepse")), repetir(duracao_h), horizonte_h)
    if sofa is not None:
        grade.loc[np.asarray(sofa) >= 2, "rotulo_sepse"] = pd.NA
    grade["rotulo_choque"] = _rotulo(t_pred_h, repetir(_horas(estadias, "t0_choque")), repetir(fim_choque_h), horizonte_h)
    return grade[["stay_id", "subject_id", "hora", "rotulo_sepse", "rotulo_choque"]]


def rotular_com_horizonte(estadias, horizonte_h, sofa_por_hora, primeira_hora=1):
    """A grade com os rótulos de outro horizonte, a partir das estadias gravadas no notebook 06 (horários em horas).

    `estadias` tem `stay_id`, `subject_id`, `intime`, `outtime`, `t0_sepse_h`, `t0_choque_h` e `fim_busca_choque_h`;
    `sofa_por_hora` tem `stay_id`, `hora` e `sofa` (o SOFA total no momento da predição, o atributo
    `sofa__sofa_total`), que define o conjunto em risco da sepse sem consultar o banco.
    """
    e = estadias.copy()
    for coluna in ["t0_sepse", "t0_choque", "fim_busca_choque"]:
        e[coluna] = e.intime + pd.to_timedelta(e[f"{coluna}_h"], unit="h")
    grade = gerar_grade(e, primeira_hora)
    sofa = grade.merge(sofa_por_hora, on=["stay_id", "hora"], how="left").sofa.to_numpy()
    return rotular_janelas(e, primeira_hora, horizonte_h, sofa)
