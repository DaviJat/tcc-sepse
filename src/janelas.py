"""Janelas deslizantes: a grade horária de cada estadia, com os rótulos dos dois alvos.

Cada estadia gera uma janela por hora. Na hora `h` (horas inteiras desde a entrada na UTI), o momento
da predição é `t_pred = entrada + h`, e a janela de observação vai de `t_pred − janela_h` até `t_pred`.
A primeira janela é a de `h = janela_h`, para a janela caber inteira na UTI. As estadias sem horário de
saída (14 na MIMIC-IV v3.1) não geram janelas.

Para cada alvo (sepse e choque), a janela recebe:
- rótulo 1 se o evento começa nas próximas `horizonte_h` horas: `t_pred < t0 <= t_pred + horizonte_h`;
- rótulo 0 se o evento não começa nesse intervalo e o intervalo inteiro foi observado: o horizonte
  termina dentro da UTI e, no choque das estadias com sepse, antes do fim do período em que o choque
  foi procurado (as janelas anteriores ao início da busca também são negativas: antes do episódio de
  sepse não há choque séptico);
- vazio (a janela não entra no modelo daquele alvo) depois do início do evento, quando o paciente já
  tem o evento, ou quando o horizonte não foi observado.

Na sepse, a janela também fica vazia quando o SOFA total no momento da predição já é 2 ou mais: o t0 é
o início de um episódio de SOFA >= 2, e o paciente que já está num episódio não pode começar outro
(fora do conjunto em risco, decisão 24).
"""

import numpy as np
import pandas as pd


def _horas(estadias, coluna):
    return ((estadias[coluna] - estadias.intime) / pd.Timedelta(hours=1)).to_numpy(dtype=float)


def _janelas_por_estadia(estadias, janela_h):
    """Número de janelas de cada estadia; a estadia sem horário de saída não gera janelas."""
    duracao = np.nan_to_num(_horas(estadias, "outtime"), nan=0.0)
    return np.maximum(np.floor(duracao).astype(int) - janela_h + 1, 0)


def gerar_grade(estadias, janela_h):
    """Uma linha por estadia e hora: `stay_id` e `hora`, de `janela_h` até a última hora inteira na UTI."""
    n = _janelas_por_estadia(estadias, janela_h)
    stay = np.repeat(estadias.stay_id.to_numpy(), n)
    inicio = np.repeat(np.cumsum(n) - n, n)
    hora = np.arange(n.sum()) - inicio + janela_h
    return pd.DataFrame({"stay_id": stay, "hora": hora.astype(np.int32)})


def _rotulo(t_pred_h, t0_h, fim_observado_h, horizonte_h):
    """Rótulo de um alvo em cada janela (1, 0 ou vazio), com os horários em horas desde a entrada."""
    t0 = np.where(np.isnan(t0_h), np.inf, t0_h)
    positivo = (t_pred_h < t0) & (t0 <= t_pred_h + horizonte_h)
    negativo = (t0 > t_pred_h + horizonte_h) & (t_pred_h + horizonte_h <= fim_observado_h)
    rotulo = pd.array(np.where(positivo, 1, 0), dtype="Int8")
    rotulo[~(positivo | negativo)] = pd.NA
    return rotulo


def rotular_janelas(estadias, janela_h, horizonte_h, sofa_no_tpred=None):
    """A grade de janelas com os rótulos `rotulo_sepse` e `rotulo_choque`.

    `estadias` precisa das colunas `stay_id`, `subject_id`, `intime`, `outtime`, `t0_sepse` (o início
    da sepse para o modelo de sepse), `t0_choque` e `fim_busca_choque` (o fim do período em que o choque
    foi procurado, só nas estadias com sepse). Os horários vazios indicam que a estadia não tem o evento.
    `sofa_no_tpred` é o SOFA total no momento da predição de cada janela, na ordem de `gerar_grade`; com
    ele, as janelas com SOFA >= 2 ficam sem rótulo de sepse (decisão 24). O SOFA ausente não tira a janela.
    """
    n = _janelas_por_estadia(estadias, janela_h)
    grade = gerar_grade(estadias, janela_h)

    duracao_h = _horas(estadias, "outtime")
    fim_busca_h = _horas(estadias, "fim_busca_choque")
    fim_choque_h = np.fmin(duracao_h, np.where(np.isnan(fim_busca_h), np.inf, fim_busca_h))

    def repetir(valores):
        return np.repeat(valores, n)

    t_pred_h = grade.hora.to_numpy(dtype=float)
    grade["subject_id"] = repetir(estadias.subject_id.to_numpy())
    grade["rotulo_sepse"] = _rotulo(t_pred_h, repetir(_horas(estadias, "t0_sepse")), repetir(duracao_h), horizonte_h)
    if sofa_no_tpred is not None:
        grade.loc[np.asarray(sofa_no_tpred) >= 2, "rotulo_sepse"] = pd.NA
    grade["rotulo_choque"] = _rotulo(t_pred_h, repetir(_horas(estadias, "t0_choque")), repetir(fim_choque_h),
                                     horizonte_h)
    return grade[["stay_id", "subject_id", "hora", "rotulo_sepse", "rotulo_choque"]]
