# Etapa 6: modelagem e avaliação

> Continuação do [documento 07](07_atributos.md). Registra o plano de treino e avaliação dos notebooks [`06_modelos_sepse.ipynb`](../notebooks/06_modelos_sepse.ipynb) e [`07_modelos_choque.ipynb`](../notebooks/07_modelos_choque.ipynb), que têm o mesmo roteiro e só mudam o alvo e os atributos proibidos, a avaliação no teste do notebook [`08_avaliacao_no_teste.ipynb`](../notebooks/08_avaliacao_no_teste.ipynb), com os resultados da execução de 29/10 (seção 5.1), o resultado final do notebook [`09_melhorias.ipynb`](../notebooks/09_melhorias.ipynb) (seção 5.2), e os resultados do desenho anterior, por estadia. As decisões estão numeradas como no quadro do [documento 00](00_visao_geral.md).

## 1. Os modelos

Regressão Logística, Random Forest, XGBoost e LightGBM ([documento 01](01_coleta_e_validacao_dos_dados.md), seção 2.1):

- a **regressão logística** é a referência clássica em predição clínica e costuma empatar com métodos mais complexos em dados tabulares [Christodoulou et al. 2019]. Ela fica num `Pipeline` com imputação pela mediana, indicador de ausência e padronização, ajustados só nos dados de treino de cada ajuste;
- os **modelos de árvore** são o estado da arte em dados tabulares [Grinsztajn et al. 2022], lidam com valores ausentes e relações não lineares e têm SHAP exato.

## 2. O treino e a validação

- **Dados de treino:** as partes 1 a 4 da divisão por paciente, com todas as janelas positivas e 5% das negativas (decisão 21); o modelo final da sepse, no notebook 09, usa 15%. Cada negativa sorteada tem peso 1 / fração nas métricas; os modelos são treinados sem pesos.
- **Validação cruzada:** cada uma das 4 partes é avaliada por um modelo treinado nas outras três. Todas as janelas de um paciente ficam na mesma parte.
- **Métricas:** **AUPRC** (principal, porque as classes são muito desbalanceadas), comparada com a proporção real de positivos, que é o desempenho ao acaso [Saito e Rehmsmeier 2015]; **AUROC** (secundária). Média e desvio-padrão das partes, com os pesos.
- **Teste:** a parte 0, guardada para o fim (`AVALIAR_TESTE = False` até lá). Ela foi olhada duas vezes: a primeira avaliação, de 22/10, com o desenho anterior, levou às decisões 23 e 24 (e, portanto, o teste influenciou o desenho uma vez); a de 29 e 30/10 (notebooks 08 e 09) é a final, e depois dela o desenho fica congelado.
- **Registro:** cada execução vai para o **MLflow** (`mlruns/`, fora do Git), com os parâmetros do desenho e as métricas.

## 3. A seleção de atributos e o ajuste (decisão 18)

1. **Linha de base:** os quatro modelos com os hiperparâmetros padrão e todos os atributos permitidos.
2. **Seleção progressiva por blocos:** começa sem nenhum bloco e, a cada passo, acrescenta o que mais aumenta a AUPRC da validação cruzada de um LightGBM padrão, enquanto o ganho for de pelo menos 0,002. Por blocos, e não atributo por atributo, porque cada bloco é um tipo de informação clínica e porque a seleção individual entre ~200 atributos tende a escolher ao acaso.
3. **Busca aleatória de hiperparâmetros:** combinações sorteadas das distribuições de `espacos_de_busca` (8 na regressão logística, 6 no Random Forest, 12 no XGBoost e no LightGBM), cada uma avaliada pela AUPRC média da validação cruzada, com os pesos. A busca aleatória é mais eficiente que a busca em grade quando poucos hiperparâmetros importam [Bergstra e Bengio 2012]. A regressão logística testa a penalidade L1, que zera os coeficientes dos atributos que não ajudam; o Random Forest usa subamostras por árvore, pelo volume de janelas.

Como a seleção de blocos e o ajuste usam as mesmas partes, a AUPRC dos modelos ajustados na validação cruzada é um pouco **otimista**; a estimativa sem esse viés é a do teste.

## 4. As referências clínicas (decisão 8)

Os escores são avaliados **no mesmo momento da predição e com os mesmos dados** que o modelo vê:

- **SOFA:** o total da última hora completa antes do momento da predição. Na sepse, é uma referência **parcialmente circular** (o t₀ é o SOFA passando de menos de 2 para 2 ou mais), e, com o conjunto em risco (decisão 24), o SOFA das janelas de sepse é 0, 1 ou ausente; no choque, o SOFA total inclui o componente cardiovascular, que pontua pelo vasopressor, um dos critérios do rótulo.
- **qSOFA:** um ponto para cada critério no último valor da janela (FR ≥ 22, PAS ≤ 100, Glasgow < 15).
- Os escores das primeiras 24h (SAPS-II, `first_day_sofa`) ficam de fora como referência, porque podem conter dados posteriores ao momento da predição.
- **NEWS ou MEWS** foram sugeridos como comparação mais justa (escores de alerta precoce à beira do leito), mas não foram implementados.

## 5. O alerta e a avaliação (decisão 22)

- **Limiar:** o que alerta 80% das janelas positivas nas predições da validação cruzada, guardado para o teste sem reajuste. Com ele: sensibilidade, especificidade e valor preditivo positivo por janela, com os pesos.
- **SHAP** do modelo de árvore ajustado com a maior AUPRC: cada parte explicada pelo modelo treinado nas outras três, numa amostra de janelas. Importância por atributo (a média do valor absoluto), por bloco e por tipo de resumo; o número de medições mede o viés de medição. O sentido é a correlação de Spearman entre o valor do atributo e o SHAP; até 29/10, ela era calculada com as duas séries desalinhadas pelo índice e saía perto de zero para todos os atributos.
- **No teste**, em todas as janelas, sem sorteio:
  - **por janela:** AUPRC e AUROC com intervalos de confiança de 95% por bootstrap de **pacientes** [Efron e Tibshirani 1993], e sensibilidade, especificidade e valor preditivo positivo com o limiar;
  - **por estadia**, como o alerta funcionaria na UTI: a proporção das estadias com o evento que tiveram algum alerta antes dele e dentro do horizonte, a **antecedência do primeiro alerta**, e, nas estadias sem o evento, a proporção com algum alerta e os **alertas por dia**;
  - **sepse, só antes da suspeita de infecção** [Kamran et al. 2024]: as métricas só nas janelas anteriores à primeira suspeita de infecção da estadia, o recorte em que o alerta acrescenta algo ao que a equipe já sabe;
  - **choque, sem os rótulos incertos do lactato** (decisão 6);
  - **sepse, nas estadias com suspeita de infecção e sem sepse** (decisão 4): os alarmes nessas estadias, contra as estadias sem nenhuma suspeita;
  - **choque, com e sem vasopressor em curso** no momento da predição (decisão 26);
  - **calibração:** a curva e o Brier score, com o escore corrigido da subamostragem das negativas, *p·f / (p·f + 1 − p)*, com *f* = 5% [Dal Pozzolo et al. 2015].
- **A regra do alerta** (notebook 09): depois de cada alarme, o próximo só pode vir 6h depois.
- **Os alarmes por dia na sepse** contam só as horas do conjunto em risco (SOFA < 2), que são as que o modelo de sepse avalia: no teste, 30,9% das horas das estadias sem sepse, em 6.119 das 11.872 estadias sem sepse. O pressuposto de uso é o de um alerta que só roda enquanto o paciente não tem disfunção orgânica. No choque, todas as horas contam.
- **O resultado final** (decisão 27): o LightGBM melhorado do notebook 09, com a regra do alerta e o limiar escolhidos na parte 4 do treino, avaliado uma vez no teste, com a calibração. O notebook 08 compara os algoritmos e os escores clínicos.

### 5.1. Os resultados da execução de 29/10 (notebooks 06 a 08)

**Treino e validação cruzada.** A amostra de treino da sepse tem 46.224 janelas (8.054 positivas; proporção real de 1,04%) e a do choque, 159.504 (7.121 positivas; 0,233%). Nos dois alvos, a seleção progressiva escolheu exames → sinais vitais → demografia (199 atributos na sepse, 188 no choque); o SOFA, a diurese e os tratamentos não entraram.

| Validação cruzada (AUPRC ± dp / AUROC) | Sepse | Choque |
|---|---:|---:|
| XGBoost ajustado | 0,079 ± 0,008 / 0,831 | 0,037 ± 0,005 / 0,912 |
| LightGBM ajustado | 0,078 ± 0,008 / 0,830 | 0,037 ± 0,005 / 0,912 |
| Random Forest ajustado | 0,059 / 0,811 | 0,030 / 0,901 |
| Regressão Logística ajustada | 0,055 / 0,796 | 0,029 / 0,901 |
| SOFA no momento da predição | 0,012 / 0,564 | 0,013 / 0,809 |
| qSOFA | 0,013 / 0,575 | 0,004 / 0,644 |
| *Ao acaso* | *0,0104* | *0,0023* |

Na sepse, a AUROC ficou perto de 0,83. Uma execução intermediária de 29/10, ainda sem o conjunto em risco e com o antibiótico ligado só pela estadia, tinha AUROC de 0,93 na validação cruzada: a maior parte da diferença vem do conjunto em risco (decisão 24), que tirou as janelas com SOFA ≥ 2, negativas fáceis de separar, mas a definição da sepse também mudou entre as duas (decisão 19). Na primeira execução (22/10), com o t₀ no `sofa_time`, a AUROC era de 0,806. O SHAP da sepse (XGBoost) tem no topo as horas na UTI, a temperatura máxima, o excesso de base mínimo e a FR média (sinais vitais 45%, exames 40%, demografia 15%); o do choque (LightGBM), a PAS mínima, o excesso de base mínimo, as horas na UTI e a FR média (exames 50%, sinais vitais 40%, demografia 10%). Os números de medições somam 8% da importância na sepse e 4,6% no choque.

**Teste por janela** (notebook 08; sepse: 181.463 janelas, 1,06% positivas, 6.549 estadias; choque: 758.572 janelas, 0,23% positivas, 16.071 estadias), com IC de 95% por bootstrap de pacientes:

| Teste (AUPRC [IC] / AUROC [IC]) | Sepse | Choque |
|---|---:|---:|
| XGBoost | 0,095 [0,079–0,117] / 0,845 [0,822–0,864] | 0,054 [0,037–0,074] / 0,923 [0,912–0,935] |
| LightGBM | 0,094 [0,077–0,117] / 0,846 [0,824–0,864] | 0,054 [0,039–0,074] / 0,926 [0,914–0,937] |
| Regressão Logística | 0,068 [0,056–0,085] / 0,817 | 0,035 [0,027–0,047] / 0,910 |
| Random Forest | 0,062 [0,052–0,077] / 0,828 | 0,045 [0,032–0,061] / 0,916 |
| SOFA | 0,012 [0,011–0,013] / 0,564 | 0,011 [0,009–0,016] / 0,799 |
| qSOFA | 0,013 [0,012–0,015] / 0,566 | 0,004 [0,003–0,004] / 0,652 |
| *Ao acaso* | *0,0106* | *0,0023* |

Com o limiar do treino, a sensibilidade por janela no teste ficou entre 82% e 86%; o LightGBM teve especificidade de 0,67 e valor preditivo positivo de 0,027 na sepse, e 0,85 e 0,013 no choque.

**Calibração.** Com a correção da subamostragem, a probabilidade média prevista do LightGBM ficou em 0,73% na sepse (real: 1,06%) e 0,16% no choque (real: 0,23%), e o Brier caiu de 0,030 para 0,0101 na sepse e de 0,0058 para 0,00223 no choque, um pouco abaixo do de prever sempre a proporção de positivos (0,0105 e 0,00229). O Random Forest da sepse foi ajustado com `class_weight="balanced_subsample"`, e a correção não vale para ele (probabilidade média de 2,07%).

**Por estadia** (cada hora acima do limiar conta como um alerta, sem a regra de silêncio do notebook 09; na sepse, só as horas com SOFA < 2):

| LightGBM no teste | Sepse | Choque |
|---|---:|---:|
| Estadias com o evento | 430 | 332 |
| Com algum alerta antes do evento | 97,7% | 97,6% |
| Com alerta nas 6h anteriores | 93,5% | 94,6% |
| Antecedência do primeiro alerta, mediana (p25–p75) | 7,0h (2,2–30,0) | 13,3h (4,4–34,1) |
| Estadias sem o evento com algum alerta | 69,9% | 40,3% |
| Alertas por dia, sem o evento | 7,3 | 3,6 |
| Alertas por dia do SOFA (≥ 1 na sepse, ≥ 4 no choque) | 16,9 | 10,8 |

**Recortes.**
- **Sepse antes da suspeita de infecção** [Kamran et al. 2024]: 150.221 janelas, 0,52% positivas; AUPRC de 0,025 e AUROC de 0,813 no LightGBM (cerca de 5 vezes o acaso, contra 0,006 do SOFA). A AUPRC cai para cerca de um quarto da do teste inteiro; a AUROC cai menos.
- **Choque sem os rótulos incertos do lactato** (decisão 6): as métricas praticamente não mudam (LightGBM: AUPRC 0,055, AUROC 0,927).
- **Sepse nas estadias com suspeita e sem sepse** (decisão 4): o LightGBM alerta em 88,8% das 723 estadias, com 11,7 alertas por dia, contra 67,3% e 6,5 por dia nas 5.396 estadias sem suspeita.
- **Choque com e sem vasopressor em curso** (decisão 26): sem vasopressor (0,13% positivas), AUPRC de 0,054 e AUROC de 0,933; com vasopressor (1,16% positivas), 0,060 e 0,814. O modelo antecipa o choque também em quem ainda não está com vasopressor.

### 5.2. O resultado final (notebook 09, decisão 27)

**O modelo melhorado.** Na validação cruzada, a sepse aceitou os atributos de contexto (AUPRC de 0,0777 para 0,0805) e o treino com 15% das negativas (0,0830), e recusou tirar os redundantes e os sem importância; ficou com 216 atributos. O choque recusou os atributos de contexto e as 15% de negativas e aceitou a limpeza: 133 atributos, AUPRC de 0,0379 (0,0371 no ponto de partida). A busca mais larga de hiperparâmetros não melhorou nenhum dos dois. Na parte 4, a regra escolhida foi o silêncio de 6h nos dois alvos, com os limiares de 0,047 (sepse) e 0,061 (choque).

| Teste, LightGBM melhorado com o silêncio de 6h | Sepse | Choque |
|---|---:|---:|
| AUPRC (ponto de partida → melhorado) | 0,094 → 0,095 | 0,054 → 0,057 |
| Diferença da AUPRC, IC 95% | −0,008 a +0,007 | −0,005 a +0,011 |
| AUROC (ponto de partida → melhorado) | 0,846 → 0,851 | 0,926 → 0,925 |
| Diferença da AUROC, IC 95% | +0,000 a +0,009 | −0,003 a +0,003 |
| Estadias com o evento alertadas nas 6h anteriores | 85,8% | 88,3% |
| Alarmes por dia nas estadias sem o evento | 1,25 (horas com SOFA < 2) | 0,50 |
| Estadias sem o evento com algum alarme | 55,8% (das que têm horas com SOFA < 2) | 29,5% |
| Brier (prever sempre a proporção) | 0,01006 (0,01051) | 0,00223 (0,00229) |

- **O modelo melhorado empata com o ponto de partida no teste:** a diferença da AUPRC contém o zero nos dois alvos. O ganho da validação cruzada não se repete, porque as escolhas feitas nas mesmas partes deixam a validação cruzada otimista. No choque, o modelo final faz o mesmo com 30% menos atributos.
- **A regra do alerta é a melhoria que importa:** com o silêncio de 6h, o alerta pega 86% das sepses e 88% dos choques com 1,25 e 0,50 alarmes por dia nas estadias sem o evento. Na parte 4, o alarme a cada hora precisava de cerca de 4,1 e 1,8 alarmes por dia para a mesma sensibilidade por estadia.
- **Recortes da sepse:** sem as 102 estadias de teste com o `sofa_time` na borda da janela (decisão 23), AUPRC de 0,100 e AUROC de 0,881; antes de qualquer suspeita de infecção, 0,025 e 0,815.
- **Calibração:** a probabilidade média prevista fica abaixo da real (0,81% contra 1,06% na sepse; 0,16% contra 0,23% no choque); o escore serve para ordenar e disparar o alerta, e não como probabilidade.
- **Atributos mais importantes:** na sepse, a temperatura máxima, o excesso de base, as horas na UTI e no hospital antes dela e o pior SOFA desde a entrada; no choque, a PAS mínima e o excesso de base mínimo, seguidos do pH e do ânion gap.

## 6. Análises de sensibilidade

| Análise | Como | Decisão |
|---|---|---|
| Sepse pela definição da mimic-code | `DEFINICAO_SEPSE = "mimic"` nos notebooks 02 a 07 | 3 |
| Só o antibiótico iniciado na UTI (regra da mimic-code) | `LIGAR_PELA_INTERNACAO = False` | 19 |
| Choque sem os rótulos incertos do lactato | `SENSIBILIDADE_LACTATO = True` no notebook 07 | 6 |
| Choque sem a gasometria e sem os marcadores de acidose | `SENSIBILIDADE_GASOMETRIA = True` no notebook 07: tira `ph`, `excesso_base`, `pao2`, `paco2`, `pao2_fio2`, `bicarbonato` e `anion_gap`. **Resultado (01/11):** LightGBM com AUPRC de 0,036 e AUROC de 0,907 na validação cruzada (0,037 e 0,912 no principal); entram os tratamentos (ventilação mecânica) | 14 |
| Outros horizontes (4h e 12h) | `HORIZONTE_H` nos notebooks 04, 06 e 07 | — |
| Outros parâmetros do choque | Notebook 03, seção 7: tolerância de 3h e 12h; buscas de 12h antes a 48h depois e de 48h antes a 96h depois | 11 |

## 7. Os resultados do desenho anterior (um exemplo por estadia, choque entre as sepses)

O modelo de choque foi treinado, em 15/10, no desenho por estadia (documento 06, seção 2.1): 9.891 estadias de treino, 899 com choque, proporção de positivos de 9,1% definida pelo desenho. Validação cruzada em 5 partes; o teste não foi usado.

**Primeira execução, só com sinais vitais e sem limites fisiológicos** ([resultado 01](resultados/01_linha_de_base_sinais_vitais.md)):

| | AUPRC | AUROC |
|---|---:|---:|
| Random Forest | 0,236 | 0,739 |
| Regressão Logística | 0,234 | 0,742 |
| LightGBM | 0,227 | 0,729 |
| SOFA no momento da predição | 0,216 | 0,715 |
| XGBoost | 0,188 | 0,691 |
| qSOFA | 0,123 | 0,602 |
| *Ao acaso* | *0,091* | *0,500* |

Os modelos superavam o SOFA por pouco: faltavam os exames e a disfunção orgânica. O SHAP mostrou a PAS dominando e os valores impossíveis usados como sinal de gravidade, o que motivou os seis blocos de atributos e a decisão 15.

**Segunda execução, com os seis blocos (206 atributos permitidos), seleção de blocos e ajuste:**

| | AUPRC | AUROC |
|---|---:|---:|
| LightGBM ajustado | **0,358** ± 0,034 | **0,821** |
| XGBoost ajustado | 0,351 | 0,820 |
| Regressão Logística ajustada | 0,322 | 0,807 |
| Random Forest ajustado | 0,315 | 0,804 |
| SOFA no momento da predição | 0,216 | 0,715 |

- **Blocos escolhidos:** exames → sinais vitais → demografia → diurese; o SOFA (sem o cardiovascular) e os tratamentos não entraram.
- **Com 80% de sensibilidade:** especificidade de ~0,68 e valor preditivo positivo de ~0,20 no LightGBM, contra 0,36 e 0,12 do SOFA ≥ 4.
- **SHAP:** a PAS mínima e média no topo, depois a tendência da FC, a diurese, o ânion gap e o excesso de base; os exames somaram 51% da importância e os sinais vitais, 38%. O ânion gap e o excesso de base funcionam em parte como substitutos do lactato (decisão 14).

Esses resultados não são comparáveis com os das janelas deslizantes: a população, os exemplos, a proporção de positivos e o t₀ da sepse mudaram.

## 8. O que se espera e os cuidados na interpretação

1. **A proporção de positivos por janela é baixa**, e a AUPRC deve ser lida contra ela. O valor preditivo positivo por janela é o da prática (com os pesos), mas o que importa na UTI é a avaliação por estadia: quantos eventos o alerta pega a tempo e quantos alarmes falsos dá por dia.
2. **A população é selecionada pelo futuro:** a confirmação da sepse depende do antibiótico ativo nos 3 dias seguintes à suspeita, posterior ao momento da predição.
3. **Um único hospital**, sem validação externa.
4. **Rótulos com ruído conhecido:** a reposição volêmica não é verificada; as sepses com vasopressor e sem lactato medido ficam "sem choque".
5. **O viés de medição:** o modelo pode reconhecer a preocupação da equipe (exames pedidos, gasometria colhida) em vez da fisiologia. O SHAP do número de medições e o recorte antes da suspeita medem isso.

## Referências citadas
- Bergstra, J., Bengio, Y. (2012). Random search for hyper-parameter optimization. *Journal of Machine Learning Research*, 13:281–305.
- Christodoulou, E., Ma, J., Collins, G. S., Steyerberg, E. W., Verbakel, J. Y., Van Calster, B. (2019). A systematic review shows no performance benefit of machine learning over logistic regression for clinical prediction models. *Journal of Clinical Epidemiology*, 110:12–22.
- Dal Pozzolo, A., Caelen, O., Johnson, R. A., Bontempi, G. (2015). Calibrating probability with undersampling for unbalanced classification. *IEEE Symposium Series on Computational Intelligence (SSCI)*.
- Efron, B., Tibshirani, R. J. (1993). *An Introduction to the Bootstrap*. Chapman & Hall.
- Grinsztajn, L., Oyallon, E., Varoquaux, G. (2022). Why do tree-based models still outperform deep learning on typical tabular data? *Advances in Neural Information Processing Systems (NeurIPS) 35, Datasets and Benchmarks Track*.
- Kamran, F., Tjandra, D., Heiler, A. et al. (2024). Evaluation of sepsis prediction models before onset of treatment. *NEJM AI*, 1(3).
- Lundberg, S. M., Lee, S.-I. (2017). A unified approach to interpreting model predictions. *Advances in Neural Information Processing Systems (NIPS) 30*, p. 4765–4774.
- Saito, T., Rehmsmeier, M. (2015). The precision-recall plot is more informative than the ROC plot when evaluating binary classifiers on imbalanced datasets. *PLoS ONE*, 10(3):e0118432.
- Seymour, C. W., Liu, V. X., Iwashyna, T. J. et al. (2016). Assessment of clinical criteria for sepsis: for the Third International Consensus Definitions for Sepsis and Septic Shock (Sepsis-3). *JAMA*, 315(8):762–774.
- Vincent, J.-L., Moreno, R., Takala, J. et al. (1996). The SOFA (Sepsis-related Organ Failure Assessment) score to describe organ dysfunction/failure. *Intensive Care Medicine*, 22(7):707–710.
