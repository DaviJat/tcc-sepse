# Etapa 6: modelagem e avaliação

> Continuação do [documento 07](07_atributos.md). Registra o plano de treino e avaliação dos notebooks [`06_modelos_sepse.ipynb`](../notebooks/06_modelos_sepse.ipynb) e [`07_modelos_choque.ipynb`](../notebooks/07_modelos_choque.ipynb), que têm o mesmo roteiro e só mudam o alvo e os atributos proibidos, a avaliação no teste do notebook [`08_avaliacao_no_teste.ipynb`](../notebooks/08_avaliacao_no_teste.ipynb), com os resultados da execução de 12/11 (seção 5.1), o resultado final do notebook [`09_melhorias.ipynb`](../notebooks/09_melhorias.ipynb) (seção 5.2), os resultados da execução de 04 a 08/11 (seções 5.3 e 5.4) e os do desenho anterior, por estadia. As decisões estão numeradas como no quadro do [documento 00](00_visao_geral.md).

## 1. Os modelos

Regressão Logística, Random Forest, XGBoost e LightGBM ([documento 01](01_coleta_e_validacao_dos_dados.md), seção 2.1):

- a **regressão logística** é a referência clássica em predição clínica e costuma empatar com métodos mais complexos em dados tabulares [Christodoulou et al. 2019]. Ela fica num `Pipeline` com imputação pela mediana, indicador de ausência e padronização, ajustados só nos dados de treino de cada ajuste;
- os **modelos de árvore** são o estado da arte em dados tabulares [Grinsztajn et al. 2022], lidam com valores ausentes e relações não lineares e têm SHAP exato [Lundberg e Lee 2017].

## 2. O treino e a validação

- **Dados de treino:** as partes 1 a 4 da divisão por paciente, com todas as janelas positivas e 5% das negativas (decisão 21); o modelo final da sepse de 08/11, no notebook 09, usava 15%, e o de 12/11 voltou aos 5% (seção 5.2). Cada negativa sorteada tem peso 1 / fração nas métricas; os modelos são treinados sem pesos.
- **Validação cruzada:** cada uma das 4 partes é avaliada por um modelo treinado nas outras três. Todas as janelas de um paciente ficam na mesma parte.
- **Métricas:** **AUPRC** (principal, porque as classes são muito desbalanceadas), comparada com a proporção real de positivos, que é o desempenho ao acaso [Saito e Rehmsmeier 2015]; **AUROC** (secundária). Média e desvio-padrão das partes, com os pesos.
- **Teste:** a parte 0, guardada para o fim (`AVALIAR_TESTE = False` até lá). Ela foi olhada quatro vezes:
  - em 22/10, com o desenho anterior; essa avaliação levou às decisões 23 e 24, e o teste influenciou o desenho;
  - em 30/10, na execução que devia ser a final; a matriz de confusão dela levou à revisão de 04/11 (decisões 28 a 30);
  - em 08/11, com as decisões 28 a 30;
  - em 12/11, depois da revisão do código de 11/11 (decisões 31 a 35). A revisão leu o código, e só num ponto partiu de um resultado do teste: a sensibilidade do alerta no teste acima da da parte 4 (decisão 35).

  Nenhuma dessas mudanças ajusta o modelo ao teste: os limiares e as regras continuam saindo do treino. Mas algumas foram motivadas por ele, e isso fica registrado como limitação. A avaliação de 12/11 é a atual.
- **Registro:** cada execução vai para o **MLflow** (`mlruns/`, fora do Git), com os parâmetros do desenho e as métricas.

## 3. A seleção de atributos e o ajuste (decisão 18)

1. **Linha de base:** os quatro modelos com os hiperparâmetros padrão e todos os atributos permitidos.
2. **Seleção progressiva por blocos:** começa sem nenhum bloco e, a cada passo, acrescenta o que mais aumenta a AUPRC da validação cruzada de um LightGBM padrão, enquanto o ganho for de pelo menos 0,002. Por blocos, e não atributo por atributo, porque cada bloco é um tipo de informação clínica e porque a seleção individual entre ~200 atributos tende a escolher ao acaso.
3. **Busca aleatória de hiperparâmetros:** combinações sorteadas das distribuições de `espacos_de_busca` (8 na regressão logística, 6 no Random Forest, 12 no XGBoost e no LightGBM), cada uma avaliada pela AUPRC média da validação cruzada, com os pesos. A busca aleatória é mais eficiente que a busca em grade quando poucos hiperparâmetros importam [Bergstra e Bengio 2012]. A regressão logística testa a penalidade L1, que zera os coeficientes dos atributos que não ajudam; o Random Forest usa subamostras por árvore, pelo volume de janelas.

Como a seleção de blocos e o ajuste usam as mesmas partes, a AUPRC dos modelos ajustados na validação cruzada é um pouco **otimista**; a estimativa sem esse viés é a do teste.

## 4. As referências clínicas (decisão 8)

Os escores são avaliados **no mesmo momento da predição e com os mesmos dados** que o modelo vê:

- **SOFA** [Vincent et al. 1996]: o total da última hora completa antes do momento da predição. Na sepse, é uma referência **parcialmente circular** (o t₀ é o SOFA passando de menos de 2 para 2 ou mais), e, com o conjunto em risco (decisão 24), o SOFA das janelas de sepse é 0, 1 ou ausente; no choque, o SOFA total inclui o componente cardiovascular, que pontua pelo vasopressor, um dos critérios do rótulo.
- **qSOFA** [Seymour et al. 2016]: um ponto para cada critério no último valor da janela (FR ≥ 22, PAS ≤ 100, Glasgow < 15).
- Os escores das primeiras 24h (SAPS-II, `first_day_sofa`) ficam de fora como referência, porque podem conter dados posteriores ao momento da predição.
- **NEWS ou MEWS** foram sugeridos como comparação mais justa (escores de alerta precoce à beira do leito), mas não foram implementados.

## 5. O alerta e a avaliação (decisão 22)

- **Limiar:** o que alerta 80% das janelas positivas nas predições da validação cruzada, guardado para o teste sem reajuste. Com ele: sensibilidade, especificidade e valor preditivo positivo por janela, com os pesos. **Limitação:** no notebook 08, o limiar sai das predições fora da parte, de modelos treinados em três partes, e é aplicado ao modelo treinado nas quatro, que tem outra escala de escore. Por isso a sensibilidade por janela no teste fica acima dos 80% pedidos (de 82% a 87% em 12/11). No alerta do notebook 09, o limiar e o modelo são os mesmos (decisão 35).
- **SHAP** [Lundberg e Lee 2017] do modelo de árvore ajustado com a maior AUPRC: cada parte explicada pelo modelo treinado nas outras três, numa amostra de janelas. Importância por atributo (a média do valor absoluto), por bloco e por tipo de resumo; o número de medições mede o viés de medição. O sentido é a correlação de Spearman entre o valor do atributo e o SHAP; até 29/10, ela era calculada com as duas séries desalinhadas pelo índice e saía perto de zero para todos os atributos.
- **No teste**, em todas as janelas, sem sorteio:
  - **por janela:** AUPRC e AUROC com intervalos de confiança de 95% por bootstrap de **pacientes** [Efron e Tibshirani 1993], e sensibilidade, especificidade e valor preditivo positivo com o limiar;
  - **por estadia**, como o alerta funcionaria na UTI: a proporção das estadias com o evento que tiveram algum alerta antes dele e dentro do horizonte, a **antecedência do primeiro alerta**, e, nas estadias sem o evento, a proporção com algum alerta e os **alertas por dia**;
  - **sepse, só antes da suspeita de infecção** [Kamran et al. 2024]: as métricas só nas janelas anteriores à primeira suspeita de infecção da estadia, o recorte em que o alerta acrescenta algo ao que a equipe já sabe. Desde 11/11, a primeira suspeita é a de qualquer tipo, na definição da mimic-code: qualquer antibiótico com qualquer cultura, sem os filtros do PhysioNet (decisão 34). Até 08/11, era a do PhysioNet, e uma urocultura com antibiótico, ou um antibiótico IV suspenso em 48h, não contava;
  - **choque, sem os rótulos incertos do lactato** (decisão 6);
  - **sepse, nas estadias com suspeita de infecção e sem sepse** (decisões 4 e 34): os alarmes nessas estadias, contra as estadias sem nenhuma suspeita;
  - **choque, com e sem vasopressor em curso** no momento da predição (decisão 26);
  - **calibração:** a curva e o Brier score, com o escore corrigido da subamostragem das negativas, *p·f / (p·f + 1 − p)*, com *f* = 5% [Dal Pozzolo et al. 2015].
- **A regra do alerta** (notebook 09): escolhida na parte 4 entre seis, a cada hora, 2 horas seguidas, média de 3 horas e o silêncio de 6h, 12h ou 24h depois de cada alarme (até 30/10, só as quatro primeiras; foi escolhido o silêncio de 6h).
- **Os limiares candidatos e o modelo do alerta** (decisão 35, 11/11):
  - **Os candidatos:** a curva de cada regra é avaliada em 80 limiares, os quantis dos escores das janelas positivas da parte 4. Até 08/11, eram 60 quantis de todas as janelas, com o mesmo espaçamento. Como as positivas são de 0,2% a 1% das janelas, os pontos de 80% e de 50% caíam entre os últimos quantis, e cada um era escolhido entre 2 ou 3 limiares. No choque, o ponto de 50% chegava a 65% na parte 4 e a 72% no teste.
  - **O modelo:** o limiar é um valor de escore e só vale para o modelo em que foi escolhido. Desde 11/11, o alerta no teste usa o mesmo modelo, o treinado nas partes 1 a 3. Até 08/11, o limiar era aplicado ao modelo treinado nas partes 1 a 4, e a sensibilidade no teste ficava acima da da parte 4 (no choque, 82,5% na parte 4 e 88,8% no teste).
  - **A discriminação:** a AUPRC e a AUROC do teste continuam sendo as do modelo treinado nas quatro partes.
- **O ponto de operação e o custo em alarmes** (decisão 29, 04/11): até 30/10, o limiar do notebook 09 era o que pegava 80% das estadias com o evento, e o custo era o que saísse disso. Agora são dois pontos, fixados antes de rodar: **alta sensibilidade** (80%) e **menos alarmes** (50%), cada um com a regra que alcança a sensibilidade com menos alarmes por dia na parte 4. O custo é medido por estadia (estadias sem o evento com algum alarme, **VPP por estadia**, alarmes por dia) e **por alarme**: cada alarme é verdadeiro (o evento começa nas 6h seguintes), precoce (a estadia tem o evento, mais de 6h depois) ou falso (a estadia não tem o evento), e saem os **alarmes falsos por alarme verdadeiro**, a unidade de Moor et al. (2023) e do TEW3S (Kim et al. 2024). A **matriz de confusão por estadia** (notebook 09) e a **por janela** (notebook 08) completam a avaliação; a por janela conta horas de paciente, e não alarmes.
- **Os alarmes por dia na sepse** contam só as horas do conjunto em risco (SOFA < 2), que são as que o modelo de sepse avalia. No teste de 12/11, são as horas de 6.123 estadias sem sepse. O pressuposto de uso é o de um alerta que só roda enquanto o paciente não tem disfunção orgânica. No choque, todas as horas contam.
- **O resultado final** (decisões 27, 29 e 35): o LightGBM melhorado do notebook 09, avaliado no teste, com a calibração. A regra do alerta e o limiar de cada ponto de operação são escolhidos na parte 4 do treino, e o alerta no teste usa o modelo das partes 1 a 3. O notebook 08 compara os algoritmos e os escores clínicos.

### 5.1. Os resultados da execução de 12/11 (notebooks 06 a 08)

> Com as decisões 31 a 35, da revisão do código de 11/11. A divisão dos pacientes e o sorteio das negativas são os de 04/11 (decisão 30). As positivas mudaram nos dois alvos pelo t₀ da sepse no início da hora em que o SOFA chega a 2 (decisão 32); no choque, também pela busca desde o início da sepse (decisão 31). A comparação com 04 a 08/11 está no [documento 09](09_resultados_revisao_e_melhorias.md).

**Treino e validação cruzada.**
- **As amostras:** a da sepse tem 45.648 janelas (7.309 positivas; proporção real de 0,944%), e a do choque, 157.597 (6.883 positivas; 0,228%).
- **Os blocos escolhidos:** na sepse, exames → demografia → sinais vitais → tratamentos (205 atributos); no choque, exames → sinais vitais → demografia → tratamentos (191 atributos).
- **Comparação com 04/11:** a sepse tinha também o SOFA (215 atributos), e o choque não tinha a demografia (178). Agora, no quinto passo da sepse, o SOFA fica em 0,0568, contra 0,0569 sem ele. No choque, a demografia e os tratamentos ficam a 0,0001 um do outro no terceiro passo. Os últimos blocos escolhidos ganham menos que o desvio-padrão entre as partes, e **a seleção por blocos depende da amostra e dos rótulos**.

| Validação cruzada (AUPRC ± dp / AUROC) | Sepse | Choque |
|---|---:|---:|
| XGBoost ajustado | 0,061 ± 0,005 / 0,825 | 0,044 ± 0,003 / 0,917 |
| LightGBM ajustado | 0,058 ± 0,008 / 0,821 | 0,045 ± 0,004 / 0,915 |
| Random Forest ajustado | 0,051 / 0,813 | 0,030 / 0,902 |
| Regressão Logística ajustada | 0,049 / 0,799 | 0,031 / 0,904 |
| SOFA no momento da predição | 0,011 / 0,555 | 0,012 / 0,796 |
| qSOFA | 0,011 / 0,563 | 0,004 / 0,647 |
| *Ao acaso* | *0,0094* | *0,0023* |

**Na sepse, a validação cruzada caiu em relação a 04/11:** a AUPRC do LightGBM foi de 0,084 para 0,058, e a AUROC de 0,843 para 0,821. A queda acompanha a decisão 32:
- com o t₀ no fim da hora em que o SOFA chegava a 2, a última janela positiva de cada estadia tinha o momento da predição dentro dessa hora;
- os atributos dela já viam parte dos dados que levavam o SOFA a 2: a PAM baixa, o início do vasopressor, o Glasgow;
- com o t₀ no início da hora, essa janela fica depois do evento e sai do modelo.

A decisão 33 também muda os exames, mas só nas amostras com o resultado registrado antes da coleta. No choque, a AUPRC subiu de 0,041 para 0,045, dentro do desvio-padrão.

**A AUROC da sepse ao longo do projeto:**
- 0,806 na primeira execução (22/10), com o t₀ no `sofa_time`;
- 0,93 numa execução intermediária de 29/10, ainda sem o conjunto em risco e com o antibiótico ligado só pela estadia. A maior parte da diferença para as execuções seguintes vem do conjunto em risco (decisão 24), que tirou as janelas com SOFA ≥ 2, negativas fáceis de separar; a definição da sepse também mudou (decisão 19);
- 0,843 em 04/11 e 0,821 agora.

**O SHAP** [Lundberg e Lee 2017]:
- **Sepse (XGBoost):** no topo, as horas na UTI (8,0% da importância, com sentido negativo), a temperatura máxima (7,7%, positivo), o excesso de base mínimo (4,8%), a FR média (4,6%) e a ventilação mecânica no momento da predição e em horas (4,6% e 4,5%). Por bloco: sinais vitais 40%, exames 36%, demografia 14%, tratamentos 10%.
- **Choque (LightGBM):** no topo, a PAS mínima (6,6%, negativo), as horas na UTI (4,6%), a ventilação mecânica no momento da predição (4,3%), o excesso de base mínimo (2,9%) e a UTI neurológica (2,9%, negativo). Por bloco: exames 46%, sinais vitais 35%, demografia 14%, tratamentos 5,5%.
- **Os números de medições** somam 7,8% da importância na sepse e 4,7% no choque.

**Teste por janela** (notebook 08), com IC de 95% por bootstrap de pacientes:
- **Sepse:** 181.033 janelas, 0,95% positivas, 6.489 estadias.
- **Choque:** 748.314 janelas, 0,22% positivas, 16.013 estadias.

| Teste (AUPRC [IC] / AUROC [IC]) | Sepse | Choque |
|---|---:|---:|
| XGBoost | 0,067 [0,052–0,087] / 0,841 [0,816–0,862] | 0,066 [0,051–0,088] / 0,929 [0,916–0,939] |
| LightGBM | 0,058 [0,048–0,073] / 0,834 [0,809–0,856] | 0,068 [0,053–0,088] / 0,928 [0,915–0,939] |
| Regressão Logística | 0,055 [0,043–0,070] / 0,816 | 0,043 [0,033–0,058] / 0,916 |
| Random Forest | 0,055 [0,043–0,072] / 0,826 | 0,043 [0,034–0,058] / 0,918 |
| SOFA | 0,011 [0,010–0,012] / 0,558 | 0,011 [0,009–0,016] / 0,798 |
| qSOFA | 0,011 [0,010–0,013] / 0,558 | 0,004 [0,003–0,005] / 0,653 |
| *Ao acaso* | *0,0095* | *0,0022* |

- **O limiar do treino por janela:** a sensibilidade por janela no teste ficou entre 82% e 87%, acima dos 80% pedidos (seção 5, limitação do limiar). O LightGBM teve especificidade de 0,67 e valor preditivo positivo de 0,024 na sepse, e 0,84 e 0,012 no choque.
- **A matriz de confusão por janela:** há cerca de 41 janelas negativas com alerta para cada positiva com alerta na sepse e 82 no choque (89 e 235 com o SOFA). São horas de paciente, e não alarmes.
- **Sepse:** a AUPRC do teste fica perto da da validação cruzada (0,055 a 0,067, contra 0,049 a 0,061), e caiu em relação a 08/11 (LightGBM de 0,103 para 0,058), como a da validação cruzada. O XGBoost fica à frente do LightGBM, com os intervalos sobrepostos.
- **Choque:** a AUPRC do teste continua acima da validação cruzada (0,066 a 0,068, contra 0,044 a 0,045), e repete a de 08/11 (0,066).

**Calibração.**
- **A probabilidade média prevista** do LightGBM, com a correção da subamostragem, ficou em 0,83% na sepse (real: 0,95%) e 0,11% no choque (real: 0,22%).
- **O Brier** caiu de 0,031 para 0,0092 na sepse e de 0,0043 para 0,00217 no choque, um pouco abaixo do de prever sempre a proporção de positivos (0,0094 e 0,00223).

**As populações** (notebook 08, seção 3; documento 06, seção 4):
- **Sepse:** o modelo avalia 6.489 das 18.892 estadias do teste, 366 delas com o evento.
- **Choque:** o modelo avalia 16.013 estadias, 321 delas com o evento.
- **O teste tem 1.257 estadias com choque**, contra 1.203 em 08/11: a busca desde o início da sepse (decisão 31) acrescenta choques, quase todos até 12h de UTI (936, contra 872).
- **O cruzamento:** das 321 estadias positivas do choque, 290 tiveram a sepse até 12h de UTI e estão fora do modelo de sepse; só 30 são positivas nos dois.

**Por estadia** (cada hora acima do limiar conta como um alerta, sem a regra de silêncio do notebook 09; na sepse, só as horas com SOFA < 2):

| LightGBM no teste | Sepse | Choque |
|---|---:|---:|
| Estadias com o evento | 366 | 321 |
| Com algum alerta antes do evento | 94,8% | 96,3% |
| Com alerta nas 6h anteriores | 86,6% | 94,1% |
| Antecedência do primeiro alerta, mediana (p25–p75) | 8,6h (3,2–36,2) | 13,3h (4,2–29,3) |
| Estadias sem o evento com algum alerta | 60,9% | 43,0% |
| Alertas por dia, sem o evento | 7,3 | 3,8 |
| Alertas por dia do SOFA (≥ 1 na sepse, ≥ 4 no choque) | 16,9 | 10,6 |

**Recortes.**
- **Sepse antes de qualquer suspeita de infecção** [Kamran et al. 2024; decisão 34]:
  - 99.233 janelas, 0,31% positivas;
  - LightGBM com AUPRC de 0,013 e AUROC de 0,813; XGBoost com 0,013 e 0,821. É cerca de 4 vezes o acaso, contra 0,003 do SOFA;
  - a AUPRC cai para cerca de um quarto da do teste inteiro, e a AUROC cai menos;
  - em 08/11, com a primeira suspeita na definição do PhysioNet, o recorte tinha 150.221 janelas e 0,52% de positivas. Com qualquer suspeita, ele começa mais cedo, fica menor e mais difícil.
- **Choque sem os rótulos incertos do lactato** (decisão 6): as métricas praticamente não mudam (LightGBM: AUPRC 0,070, AUROC 0,929).
- **Sepse nas estadias com suspeita e sem sepse** (decisões 4 e 34): o LightGBM alerta em 70,8% das 2.572 estadias, com 10,2 alertas por dia, contra 53,7% e 4,9 por dia nas 3.547 sem suspeita. Com qualquer suspeita, o grupo passa de 723 para 2.572 estadias.
- **Choque com e sem vasopressor em curso** (decisão 26):
  - sem vasopressor (0,13% positivas): AUPRC de 0,077 e AUROC de 0,937;
  - com vasopressor (1,12% positivas): 0,064 e 0,818.

  O modelo antecipa o choque também em quem ainda não está com vasopressor.

### 5.2. O resultado final (notebook 09, decisões 27, 29 e 35)

> Execução de 12/11, com as decisões 31 a 35. O resultado de 08/11 está na seção 5.4, e o de 30/10, com um único ponto de operação, no [documento 09](09_resultados_revisao_e_melhorias.md), seção 8.

**O modelo melhorado é o próprio ponto de partida.** Na validação cruzada, nenhum passo da decisão 25 foi aceito nos dois alvos. No ponto de partida, a sepse tem AUPRC de 0,0604 e o choque, de 0,0442. Os passos:
- **Os atributos de contexto:** a sepse foi para 0,0590 e o choque, para 0,0429.
- **As limpezas:** na sepse, cada uma perde mais que a tolerância (0,0581, 0,0572 e 0,0577). No choque, não há atributo quase constante, e tirar os redundantes e os sem importância perde (0,0431 e 0,0418).
- **15% das negativas:** a sepse foi para 0,0601; o choque, para 0,0451 (+0,0009, abaixo do ganho mínimo).
- **A busca mais larga de hiperparâmetros:** 0,0588 e 0,0445.

O resultado final é, então, o LightGBM ajustado dos notebooks 06 e 07, com 205 e 191 atributos. Em 08/11, a sepse tinha aceitado as limpezas e as 15% de negativas, e o choque, a limpeza.

**A regra e os limiares, na parte 4:**
- **A regra:** o silêncio de 6h foi escolhido nos dois alvos e nos dois pontos de operação, entre os limiares candidatos da decisão 35.
- **Os limiares:** na sepse, 0,155 (sensibilidade de 81,2% na parte 4) e 0,292 (51,1%); no choque, 0,043 (80,5%) e 0,167 (51,3%).
- **Os silêncios mais longos:** o de 12h e o de 24h não chegam aos 80%. No ponto de 50% da sepse, o silêncio de 12h chega lá com o dobro de alarmes por dia (0,82 contra 0,38).
- **A regra contra o alarme a cada hora:** com a mesma sensibilidade de 80% na parte 4, o silêncio de 6h dá 1,21 alarme por dia na sepse e 0,37 no choque, contra 4,68 e 1,42 com o alarme a cada hora.

| Teste, LightGBM final | Sepse | Choque |
|---|---:|---:|
| AUPRC (ao acaso) | 0,058 (0,0095) | 0,068 (0,0022) |
| AUROC | 0,834 | 0,928 |
| Brier (prever sempre a proporção) | 0,00921 (0,00943) | 0,00217 (0,00223) |

| Alerta no teste (silêncio de 6h, modelo das partes 1 a 3) | Sepse, 80% | Sepse, 50% | Choque, 80% | Choque, 50% |
|---|---:|---:|---:|---:|
| Estadias com o evento alertadas nas 6h anteriores | 78,7% (288 de 366) | 53,6% (196) | 84,1% (270 de 321) | 54,5% (175) |
| Estadias sem o evento com algum alarme | 51,0% | 23,4% | 25,3% | 9,3% |
| VPP por estadia | 8,5% | 12,0% | 6,4% | 10,7% |
| Alarmes por dia nas estadias sem o evento | 1,19 (horas com SOFA < 2) | 0,40 | 0,40 | 0,10 |
| Alarmes falsos por alarme verdadeiro | 29,2 | 14,4 | 45,7 | 17,9 |
| Alarmes precoces por alarme verdadeiro | 4,0 | 2,8 | 2,1 | 1,3 |

- **Com o limiar e o alerta no mesmo modelo (decisão 35), a sensibilidade no teste fica perto da da parte 4.** Na sepse, foi 78,7% contra 81,2%; no choque, 84,1% contra 80,5%. Em 08/11, ela ficava acima, de 82,6% a 87,6% no ponto de 80% e de 55% a 61% no de 50%.
- **A sepse ficou mais cara que em 08/11** (29,2 alarmes falsos por verdadeiro no ponto de 80%, contra 19,8). Isso acompanha a queda da discriminação com a decisão 32. O choque ficou parecido (45,7, contra 50,9).
- **O ponto de operação pesa mais no custo que o modelo:** de 80% para 50%, os alarmes falsos por verdadeiro caem de 29,2 para 14,4 na sepse e de 45,7 para 17,9 no choque. As estadias sem o evento com alarme caem de 51% para 23% e de 25% para 9%. Em troca, o alerta deixa de pegar cerca de um terço das sepses e dos choques que pegava.
- **Os alarmes "falsos" se concentram em pacientes já investigados:**
  - **Sepse, ponto de 80%:** 62,0% das 2.576 estadias com alguma suspeita de infecção e sem sepse têm algum alarme (decisão 34; são 2.572 no notebook 08, que separa pelo t₀ da sepse: o notebook 09 separa pela janela positiva, e entram 4 estadias com sepse cujas janelas das 6h anteriores têm todas SOFA ≥ 2), contra 43,0% das 3.547 sem suspeita. No ponto de 50%, 33,2% e 16,3%.
  - **Choque, ponto de 80%:** 51,5% das 3.820 estadias com sepse sem choque têm algum alarme de choque, contra 16,9% das 11.872 sem sepse. No ponto de 50%, 22,6% e 5,0%.
- **Recortes da sepse:**
  - sem as 88 estadias de teste com o `sofa_time` na borda da janela (decisão 23): AUPRC de 0,058 e AUROC de 0,862;
  - antes de qualquer suspeita de infecção (decisão 34): 0,013 e 0,813.
- **Calibração:** a probabilidade média prevista fica abaixo da real (0,83% contra 0,95% na sepse; 0,11% contra 0,22% no choque). O escore serve para ordenar e disparar o alerta, e não como probabilidade.
- **Atributos mais importantes (ganho):**
  - **Sepse:** a temperatura máxima (8,2%), as horas na UTI (6,3%), o excesso de base mínimo e médio (5,8% e 5,4%) e a ventilação mecânica (3,9% e 3,6%).
  - **Choque:** a PAS mínima (6,6%), o excesso de base mínimo e último (3,9% e 3,4%) e o pH (2,9%), seguidos da FR média e do ânion gap.

### 5.3. Os resultados da execução de 04 e 05/11 (notebooks 06 a 08, histórico)

> Antes das decisões 31 a 35. Com as decisões 28 a 30. As positivas e o teste da sepse são os mesmos da execução de 29/10; as negativas do treino mudaram pelo sorteio novo (decisão 30), e o choque mudou um pouco pela decisão 28. A comparação com 29/10 está no [documento 09](09_resultados_revisao_e_melhorias.md), seção 10.

**Treino e validação cruzada.** A amostra de treino da sepse tem 46.438 janelas (8.054 positivas; proporção real de 1,04%) e a do choque, 160.274 (7.134 positivas; 0,232%). Na sepse, a seleção progressiva escolheu exames → sinais vitais → demografia → tratamentos → SOFA (215 atributos); no choque, exames → sinais vitais → tratamentos (178 atributos). Em 29/10, com outra amostra de negativas, os dois tinham ficado com exames → sinais vitais → demografia: os últimos blocos escolhidos ganham perto do desvio-padrão entre as partes, e **a seleção por blocos depende da amostra**.

| Validação cruzada (AUPRC ± dp / AUROC) | Sepse | Choque |
|---|---:|---:|
| XGBoost ajustado | 0,085 ± 0,007 / 0,843 | 0,039 ± 0,003 / 0,915 |
| LightGBM ajustado | 0,084 ± 0,006 / 0,843 | 0,041 ± 0,006 / 0,914 |
| Random Forest ajustado | 0,065 / 0,824 | 0,030 / 0,903 |
| Regressão Logística ajustada | 0,066 / 0,817 | 0,029 / 0,904 |
| SOFA no momento da predição | 0,012 / 0,562 | 0,013 / 0,809 |
| qSOFA | 0,013 / 0,572 | 0,004 / 0,644 |
| *Ao acaso* | *0,0104* | *0,0023* |

Na sepse, a AUROC ficou perto de 0,84. Uma execução intermediária de 29/10, ainda sem o conjunto em risco e com o antibiótico ligado só pela estadia, tinha AUROC de 0,93 na validação cruzada: a maior parte da diferença vem do conjunto em risco (decisão 24), que tirou as janelas com SOFA ≥ 2, negativas fáceis de separar, mas a definição da sepse também mudou entre as duas (decisão 19). Na primeira execução (22/10), com o t₀ no `sofa_time`, a AUROC era de 0,806. O SHAP da sepse (XGBoost) tem no topo as horas na UTI, a temperatura máxima, a ventilação mecânica (as horas de ventilação e a ventilação no momento da predição) e a FR média (sinais vitais 37%, exames 36%, demografia 13%, tratamentos 8%, SOFA 5%); o do choque (LightGBM), a PAS mínima, o excesso de base mínimo, a ventilação mecânica no momento da predição e a PAS média (exames 51%, sinais vitais 42%, tratamentos 7%). Os números de medições somam 6,5% da importância na sepse e 5,4% no choque. A ventilação mecânica entra nos dois modelos como sinal de gravidade, como já tinha entrado na sensibilidade do choque sem a gasometria (seção 6).

**Teste por janela** (notebook 08; sepse: 181.463 janelas, 1,06% positivas, 6.549 estadias; choque: 758.945 janelas, 0,23% positivas, 16.076 estadias), com IC de 95% por bootstrap de pacientes:

| Teste (AUPRC [IC] / AUROC [IC]) | Sepse | Choque |
|---|---:|---:|
| XGBoost | 0,098 [0,082–0,121] / 0,857 [0,837–0,875] | 0,067 [0,052–0,088] / 0,929 [0,918–0,940] |
| LightGBM | 0,103 [0,086–0,126] / 0,860 [0,842–0,878] | 0,066 [0,050–0,087] / 0,927 [0,915–0,938] |
| Regressão Logística | 0,080 [0,066–0,099] / 0,832 | 0,041 [0,032–0,055] / 0,914 |
| Random Forest | 0,070 [0,058–0,087] / 0,839 | 0,044 [0,034–0,062] / 0,918 |
| SOFA | 0,012 [0,011–0,013] / 0,564 | 0,011 [0,008–0,015] / 0,802 |
| qSOFA | 0,013 [0,012–0,015] / 0,566 | 0,004 [0,003–0,004] / 0,652 |
| *Ao acaso* | *0,0106* | *0,0023* |

Com o limiar do treino, a sensibilidade por janela no teste ficou entre 82% e 86%; o LightGBM teve especificidade de 0,70 e valor preditivo positivo de 0,030 na sepse, e 0,85 e 0,013 no choque. Na matriz de confusão por janela, há cerca de 33 janelas negativas com alerta para cada positiva com alerta na sepse e 75 no choque (79 e 229 com o SOFA); são horas de paciente, e não alarmes.

**O teste ficou acima da validação cruzada nos dois alvos** (sepse: 0,098 a 0,103 contra 0,084 a 0,085; choque: 0,066 a 0,067 contra 0,039 a 0,041) e acima da execução de 29/10 (0,094 e 0,054), dentro dos intervalos de confiança. Na sepse, as janelas de teste são as mesmas de 29/10, e a diferença vem só do modelo (os blocos de tratamentos e do SOFA).

**Calibração.** Com a correção da subamostragem, a probabilidade média prevista do LightGBM ficou em 0,73% na sepse (real: 1,06%) e 0,17% no choque (real: 0,23%), e o Brier caiu de 0,030 para 0,0100 na sepse e de 0,0061 para 0,00222 no choque, um pouco abaixo do de prever sempre a proporção de positivos (0,0105 e 0,00229). O Random Forest da sepse, que em 29/10 usava `class_weight="balanced_subsample"`, agora usa os pesos padrão, e a correção vale também para ele (probabilidade média de 0,91%).

**As populações** (notebook 08, seção 3; documento 06, seção 4): o modelo de sepse avalia 6.549 das 18.892 estadias do teste, e o de choque, 16.076. Das 331 estadias positivas do choque, 299 tiveram a sepse até 12h de UTI e estão fora do modelo de sepse; só 32 são positivas nos dois.

**Por estadia** (cada hora acima do limiar conta como um alerta, sem a regra de silêncio do notebook 09; na sepse, só as horas com SOFA < 2):

| LightGBM no teste | Sepse | Choque |
|---|---:|---:|
| Estadias com o evento | 430 | 331 |
| Com algum alerta antes do evento | 96,5% | 97,0% |
| Com alerta nas 6h anteriores | 91,6% | 94,6% |
| Antecedência do primeiro alerta, mediana (p25–p75) | 7,0h (2,2–29,6) | 13,3h (4,4–31,0) |
| Estadias sem o evento com algum alerta | 62,2% | 38,1% |
| Alertas por dia, sem o evento | 6,6 | 3,4 |
| Alertas por dia do SOFA (≥ 1 na sepse, ≥ 4 no choque) | 16,9 | 10,8 |

**Recortes.**
- **Sepse antes da suspeita de infecção** [Kamran et al. 2024]: 150.221 janelas, 0,52% positivas; AUPRC de 0,031 e AUROC de 0,829 no LightGBM (cerca de 6 vezes o acaso, contra 0,006 do SOFA). A AUPRC cai para cerca de 30% da do teste inteiro; a AUROC cai menos.
- **Choque sem os rótulos incertos do lactato** (decisão 6): as métricas praticamente não mudam (LightGBM: AUPRC 0,067, AUROC 0,927).
- **Sepse nas estadias com suspeita e sem sepse** (decisão 4): o LightGBM alerta em 83,4% das 723 estadias, com 11,1 alertas por dia, contra 59,3% e 5,8 por dia nas 5.396 estadias sem suspeita.
- **Choque com e sem vasopressor em curso** (decisão 26): sem vasopressor (0,13% positivas), AUPRC de 0,067 e AUROC de 0,930; com vasopressor (1,16% positivas), 0,069 e 0,818. O modelo antecipa o choque também em quem ainda não está com vasopressor.

### 5.4. O resultado final de 08/11 (notebook 09, histórico)

> Execução de 04 a 08/11, com as decisões 28 a 30, antes das decisões 31 a 35. O resultado de 30/10, com um único ponto de operação, está no [documento 09](09_resultados_revisao_e_melhorias.md), seção 8.

**O modelo melhorado.** Na validação cruzada, a sepse recusou os atributos de contexto (0,0829 para 0,0837, abaixo do ganho mínimo), aceitou as três limpezas (136 atributos, AUPRC de 0,0828) e o treino com 15% das negativas (0,0867). O choque recusou o contexto e as 15% de negativas e aceitou a limpeza: 124 atributos, AUPRC de 0,0413 (0,0404 no ponto de partida). A busca mais larga de hiperparâmetros não melhorou nenhum dos dois. Na parte 4, a regra escolhida foi o silêncio de 6h nos dois alvos e nos dois pontos de operação, com os limiares de 0,061 (80%) e 0,164 (50%) na sepse e de 0,070 e 0,252 no choque. O silêncio de 12h e o de 24h não alcançaram 80% das estadias: o alarme silenciado cai muitas vezes nas 6h antes do evento.

| Teste, LightGBM melhorado | Sepse | Choque |
|---|---:|---:|
| AUPRC (ponto de partida → melhorado) | 0,103 → 0,101 | 0,066 → 0,065 |
| Diferença da AUPRC, IC 95% | −0,009 a +0,006 | −0,006 a +0,006 |
| AUROC (ponto de partida → melhorado) | 0,860 → 0,859 | 0,927 → 0,927 |
| Diferença da AUROC, IC 95% | −0,005 a +0,002 | −0,002 a +0,001 |
| Brier (prever sempre a proporção) | 0,01001 (0,01051) | 0,00222 (0,00229) |

| Alerta no teste (silêncio de 6h) | Sepse, 80% | Sepse, 50% | Choque, 80% | Choque, 50% |
|---|---:|---:|---:|---:|
| Estadias com o evento alertadas nas 6h anteriores | 82,6% (355 de 430) | 60,9% (262) | 87,6% (290 de 331) | 55,0% (182) |
| Estadias sem o evento com algum alarme | 46,4% | 21,2% | 26,9% | 9,1% |
| VPP por estadia | 11,1% | 16,8% | 6,4% | 11,2% |
| Alarmes por dia nas estadias sem o evento | 1,00 (horas com SOFA < 2) | 0,33 | 0,47 | 0,11 |
| Alarmes falsos por alarme verdadeiro | 19,8 | 8,8 | 50,9 | 19,1 |
| Alarmes precoces por alarme verdadeiro | 3,1 | 1,8 | 2,7 | 1,8 |

- **O modelo melhorado empata com o ponto de partida no teste:** a diferença da AUPRC contém o zero nos dois alvos. O ganho da validação cruzada não se repete, porque as escolhas feitas nas mesmas partes deixam a validação cruzada otimista. O que o notebook 09 acrescenta é a simplicidade (37% e 30% menos atributos) e o alerta.
- **O ponto de operação pesa mais no custo que o modelo:** de 80% para 50%, os alarmes falsos por verdadeiro caem de 19,8 para 8,8 na sepse e de 50,9 para 19,1 no choque, e as estadias sem o evento com alarme, de 46% para 21% e de 27% para 9%. Em troca, o alerta deixa de pegar cerca de um quarto das sepses e mais de um terço dos choques que pegava. Mesmo no ponto de 50%, o valor preditivo continua baixo.
- **Os alarmes "falsos" se concentram em pacientes já investigados:** no ponto de 80%, 73,6% das estadias com suspeita de infecção sem sepse têm algum alarme de sepse, contra 42,7% das sem suspeita; 52,9% das estadias com sepse sem choque têm algum alarme de choque, contra 18,4% das sem sepse (5,0% no ponto de 50%).
- **A regra do alerta:** com a mesma sensibilidade de 80% na parte 4, o silêncio de 6h dá 0,9 alarme por dia na sepse e 0,4 no choque, contra 3,4 e 1,4 com o alarme a cada hora.
- **Recortes da sepse:** sem as 102 estadias de teste com o `sofa_time` na borda da janela (decisão 23), AUPRC de 0,105 e AUROC de 0,887; antes de qualquer suspeita de infecção, 0,030 e 0,824.
- **Calibração:** a probabilidade média prevista fica abaixo da real (0,82% contra 1,06% na sepse; 0,18% contra 0,23% no choque); o escore serve para ordenar e disparar o alerta, e não como probabilidade.
- **Atributos mais importantes:** na sepse, a temperatura máxima, as horas na UTI, o excesso de base, os leucócitos e a ventilação mecânica; no choque, a PAS mínima e o excesso de base, seguidos do pH e do ânion gap.

## 6. Análises de sensibilidade

| Análise | Como | Decisão |
|---|---|---|
| Sepse pela definição da mimic-code | `DEFINICAO_SEPSE = "mimic"` nos notebooks 02 a 07 | 3 |
| Só o antibiótico iniciado na UTI (regra da mimic-code) | `LIGAR_PELA_INTERNACAO = False` | 19 |
| Choque sem os rótulos incertos do lactato | `SENSIBILIDADE_LACTATO = True` no notebook 07 | 6 |
| Choque sem a gasometria e sem os marcadores de acidose | `SENSIBILIDADE_GASOMETRIA = True` no notebook 07: tira `ph`, `excesso_base`, `pao2`, `paco2`, `pao2_fio2`, `bicarbonato` e `anion_gap`. **Resultado (01/11):** LightGBM com AUPRC de 0,036 e AUROC de 0,907 na validação cruzada (0,037 e 0,912 no principal da mesma data); entram os tratamentos (ventilação mecânica) | 14 |
| Horizonte de 12h | Notebook 10, seção 3: o modelo de 6h contado com o alarme verdadeiro até 12h antes do evento, e um modelo treinado com o horizonte de 12h (mesmos blocos e hiperparâmetros, mesma divisão). Desde 11/11, as três variantes são medidas nas mesmas janelas, as do horizonte de 12h, e o alerta no teste usa o modelo das partes 1 a 3 (decisão 35). **Resultado (12/11):** no ponto de 80%, os alarmes falsos por verdadeiro caem de 26,2 para 14,5 na sepse e de 42,3 para 25,1 no choque, com a mesma sensibilidade (no de 50%, de 13,1 para 7,8 e de 16,4 para 9,8); o modelo treinado para 12h dá um pouco mais (15,2 e 26,5). A AUROC cai (0,827 para 0,807; 0,926 para 0,905). Em 08/11, antes das decisões 31 a 35, a queda no ponto de 80% era de 22,2 para 13,2 e de 51,0 para 26,9 ([documento 09](09_resultados_revisao_e_melhorias.md), seções 11 e 12.4) | 29, 35 |
| Portão do alerta de choque | Notebook 10, seção 4: o alerta de choque só depois do primeiro antibiótico IV ou da primeira hemocultura, informação disponível no momento da predição. **Resultado (12/11):** não funciona; o portão abre em 76,5% das estadias sem choque, e os alarmes falsos por verdadeiro vão de 45,7 para 59,0 no ponto de 80% e de 17,9 para 18,5 no de 50%. Em 08/11, o pequeno ganho no ponto de 50% (27,4 para 23,7) comparava sensibilidades diferentes | 29, 35 |
| Horizonte de 4h | `HORIZONTE_H` nos notebooks 04, 06 e 07 | — |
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

1. **A proporção de positivos por janela é baixa**, e a AUPRC deve ser lida contra ela. O valor preditivo positivo por janela é o da prática (com os pesos), mas o que importa na UTI é a avaliação por estadia e por alarme: quantos eventos o alerta pega a tempo, quantos alarmes falsos dá por dia e quantos alarmes falsos vêm para cada verdadeiro. Com um evento raro, nenhum limiar dá ao mesmo tempo sensibilidade alta e poucos alarmes falsos: o ponto de operação escolhe a troca (decisão 29), e a AUPRC resume todas as trocas possíveis.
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
- Kim, G., Lee, S. W., Kim, S. J. et al. (2024). Development of continuous warning system for timely prediction of septic shock. *Frontiers in Physiology*, 15:1389693.
- Lundberg, S. M., Lee, S.-I. (2017). A unified approach to interpreting model predictions. *Advances in Neural Information Processing Systems (NIPS) 30*, p. 4765–4774.
- Moor, M., Bennett, N., Plečko, D. et al. (2023). Predicting sepsis using deep learning across international sites: a retrospective development and validation study. *eClinicalMedicine*, 62:102124.
- Saito, T., Rehmsmeier, M. (2015). The precision-recall plot is more informative than the ROC plot when evaluating binary classifiers on imbalanced datasets. *PLoS ONE*, 10(3):e0118432.
- Seymour, C. W., Liu, V. X., Iwashyna, T. J. et al. (2016). Assessment of clinical criteria for sepsis: for the Third International Consensus Definitions for Sepsis and Septic Shock (Sepsis-3). *JAMA*, 315(8):762–774.
- Vincent, J.-L., Moreno, R., Takala, J. et al. (1996). The SOFA (Sepsis-related Organ Failure Assessment) score to describe organ dysfunction/failure. *Intensive Care Medicine*, 22(7):707–710.
