# Etapa 6: modelagem e avaliação

> Continuação do [documento 07](07_atributos.md). Registra o plano de treino e avaliação dos notebooks [`06_modelos_sepse.ipynb`](../notebooks/06_modelos_sepse.ipynb) e [`07_modelos_choque.ipynb`](../notebooks/07_modelos_choque.ipynb), que têm o mesmo roteiro e só mudam o alvo e os atributos proibidos, e os resultados do desenho anterior, por estadia. As decisões estão numeradas como no quadro do [documento 00](00_visao_geral.md).

## 1. Os modelos

Regressão Logística, Random Forest, XGBoost e LightGBM ([documento 01](01_coleta_e_validacao_dos_dados.md), seção 2.1):

- a **regressão logística** é a referência clássica em predição clínica e costuma empatar com métodos mais complexos em dados tabulares [Christodoulou et al. 2019]. Ela fica num `Pipeline` com imputação pela mediana, indicador de ausência e padronização, ajustados só nos dados de treino de cada ajuste;
- os **modelos de árvore** são o estado da arte em dados tabulares [Grinsztajn et al. 2022], lidam com valores ausentes e relações não lineares e têm SHAP exato.

## 2. O treino e a validação

- **Dados de treino:** as partes 1 a 4 da divisão por paciente, com todas as janelas positivas e 5% das negativas (decisão 21). Cada negativa sorteada tem peso 1 / fração nas métricas; os modelos são treinados sem pesos.
- **Validação cruzada:** cada uma das 4 partes é avaliada por um modelo treinado nas outras três. Todas as janelas de um paciente ficam na mesma parte.
- **Métricas:** **AUPRC** (principal, porque as classes são muito desbalanceadas), comparada com a proporção real de positivos, que é o desempenho ao acaso [Saito e Rehmsmeier 2015]; **AUROC** (secundária). Média e desvio-padrão das partes, com os pesos.
- **Teste:** a parte 0, usada **uma vez só**, no fim (`AVALIAR_TESTE = False` até lá).
- **Registro:** cada execução vai para o **MLflow** (`mlruns/`, fora do Git), com os parâmetros do desenho e as métricas.

## 3. A seleção de atributos e o ajuste (decisão 18)

1. **Linha de base:** os quatro modelos com os hiperparâmetros padrão e todos os atributos permitidos.
2. **Seleção progressiva por blocos:** começa sem nenhum bloco e, a cada passo, acrescenta o que mais aumenta a AUPRC da validação cruzada de um LightGBM padrão, enquanto o ganho for de pelo menos 0,002. Por blocos, e não atributo por atributo, porque cada bloco é um tipo de informação clínica e porque a seleção individual entre ~200 atributos tende a escolher ao acaso.
3. **Busca aleatória de hiperparâmetros:** combinações sorteadas das distribuições de `espacos_de_busca` (8 na regressão logística, 6 no Random Forest, 12 no XGBoost e no LightGBM), cada uma avaliada pela AUPRC média da validação cruzada, com os pesos. A busca aleatória é mais eficiente que a busca em grade quando poucos hiperparâmetros importam [Bergstra e Bengio 2012]. A regressão logística testa a penalidade L1, que zera os coeficientes dos atributos que não ajudam; o Random Forest usa subamostras por árvore, pelo volume de janelas.

Como a seleção de blocos e o ajuste usam as mesmas partes, a AUPRC dos modelos ajustados na validação cruzada é um pouco **otimista**; a estimativa sem esse viés é a do teste.

## 4. As referências clínicas (decisão 8)

Os escores são avaliados **no mesmo momento da predição e com os mesmos dados** que o modelo vê:

- **SOFA:** o total da última hora completa antes do momento da predição. Na sepse, é uma referência **parcialmente circular** (o t₀ é o SOFA chegando a 2); no choque, o SOFA total inclui o componente cardiovascular, que pontua pelo vasopressor, um dos critérios do rótulo.
- **qSOFA:** um ponto para cada critério no último valor da janela (FR ≥ 22, PAS ≤ 100, Glasgow < 15).
- Os escores das primeiras 24h (SAPS-II, `first_day_sofa`) ficam de fora como referência, porque podem conter dados posteriores ao momento da predição.
- **NEWS ou MEWS** foram sugeridos como comparação mais justa (escores de alerta precoce à beira do leito), mas não foram implementados.

## 5. O alerta e a avaliação (decisão 22)

- **Limiar:** o que alerta 80% das janelas positivas nas predições da validação cruzada, guardado para o teste sem reajuste. Com ele: sensibilidade, especificidade e valor preditivo positivo por janela, com os pesos.
- **SHAP** do modelo de árvore ajustado com a maior AUPRC: cada parte explicada pelo modelo treinado nas outras três, numa amostra de janelas. Importância por atributo, por bloco e por tipo de resumo; o número de medições mede o viés de medição.
- **No teste**, em todas as janelas, sem sorteio:
  - **por janela:** AUPRC e AUROC com intervalos de confiança de 95% por bootstrap de **pacientes** [Efron e Tibshirani 1993], e sensibilidade, especificidade e valor preditivo positivo com o limiar;
  - **por estadia**, como o alerta funcionaria na UTI: a proporção das estadias com o evento que tiveram algum alerta antes dele e dentro do horizonte, a **antecedência do primeiro alerta**, e, nas estadias sem o evento, a proporção com algum alerta e os **alertas por dia**;
  - **sepse, só antes da suspeita de infecção** [Kamran et al. 2024]: as métricas só nas janelas anteriores à primeira suspeita de infecção da estadia, o recorte em que o alerta acrescenta algo ao que a equipe já sabe;
  - **choque, sem os rótulos incertos do lactato** (decisão 6).

## 6. Análises de sensibilidade

| Análise | Como | Decisão |
|---|---|---|
| Sepse pela definição da mimic-code | `DEFINICAO_SEPSE = "mimic"` nos notebooks 02 a 07 | 3 |
| Antibiótico iniciado antes da UTI | `LIGAR_PELA_INTERNACAO = True` | 19 |
| Choque sem os rótulos incertos do lactato | `SENSIBILIDADE_LACTATO = True` no notebook 07 | 6 |
| Choque sem a gasometria e sem os marcadores de acidose | A fazer: retirar `ph`, `excesso_base`, `bicarbonato`, `anion_gap` | 14 |
| Outros horizontes (4h e 12h) | `HORIZONTE_H` nos notebooks 04, 06 e 07 | — |
| Outros parâmetros do choque | `TOLERANCIA_H`, `ANTES_SEPSE_H`, `DEPOIS_SEPSE_H` no notebook 03 | 11 |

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
2. **A população é selecionada pelo futuro:** a confirmação da sepse depende do antibiótico mantido por 72h, posterior ao momento da predição.
3. **Um único hospital**, sem validação externa.
4. **Rótulos com ruído conhecido:** a reposição volêmica não é verificada; as sepses com vasopressor e sem lactato medido ficam "sem choque".
5. **O viés de medição:** o modelo pode reconhecer a preocupação da equipe (exames pedidos, gasometria colhida) em vez da fisiologia. O SHAP do número de medições e o recorte antes da suspeita medem isso.

## Referências citadas
- Bergstra, J., Bengio, Y. (2012). Random search for hyper-parameter optimization. *Journal of Machine Learning Research*, 13:281–305.
- Christodoulou, E., Ma, J., Collins, G. S., Steyerberg, E. W., Verbakel, J. Y., Van Calster, B. (2019). A systematic review shows no performance benefit of machine learning over logistic regression for clinical prediction models. *Journal of Clinical Epidemiology*, 110:12–22.
- Efron, B., Tibshirani, R. J. (1993). *An Introduction to the Bootstrap*. Chapman & Hall.
- Grinsztajn, L., Oyallon, E., Varoquaux, G. (2022). Why do tree-based models still outperform deep learning on typical tabular data? *Advances in Neural Information Processing Systems (NeurIPS) 35, Datasets and Benchmarks Track*.
- Kamran, F., Tjandra, D., Heiler, A. et al. (2024). Evaluation of sepsis prediction models before onset of treatment. *NEJM AI*, 1(3).
- Lundberg, S. M., Lee, S.-I. (2017). A unified approach to interpreting model predictions. *Advances in Neural Information Processing Systems (NIPS) 30*, p. 4765–4774.
- Saito, T., Rehmsmeier, M. (2015). The precision-recall plot is more informative than the ROC plot when evaluating binary classifiers on imbalanced datasets. *PLoS ONE*, 10(3):e0118432.
- Seymour, C. W., Liu, V. X., Iwashyna, T. J. et al. (2016). Assessment of clinical criteria for sepsis: for the Third International Consensus Definitions for Sepsis and Septic Shock (Sepsis-3). *JAMA*, 315(8):762–774.
- Vincent, J.-L., Moreno, R., Takala, J. et al. (1996). The SOFA (Sepsis-related Organ Failure Assessment) score to describe organ dysfunction/failure. *Intensive Care Medicine*, 22(7):707–710.
