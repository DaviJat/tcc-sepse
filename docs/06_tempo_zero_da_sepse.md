# O tempo zero da sepse: revisão da decisão 1

> Continuação dos documentos [04](04_coortes_e_rotulos.md) e [05](05_cenario_do_modelo.md). Registra a **mudança na decisão 1** (o t₀ da sepse), com a literatura que a apoia. **Adotada no modelo de sepse** e implementada no notebook 02 (parâmetro `T0_SEPSE = "sofa"`), que ainda precisa ser executado; o modelo de choque não muda.
>
> Todos os números são **agregados** da MIMIC-IV v3.1. Nenhum registro individual é mostrado.

## 1. O problema

Hoje o t₀ da sepse é o **primeiro** entre a suspeita de infecção e o SOFA ≥ 2 (decisão 1, seguindo Reyna et al. 2020). Na maior parte das sepses, quem define o t₀ é a suspeita:

| O que define o t₀ | `physionet` (principal) | `mimic` |
|---|---:|---:|
| **Suspeita de infecção** | **67,1%** | 78,5% |
|   pela cultura | 63,9% | 71,3% |
|   pelo antibiótico | 3,2% | 7,2% |
| SOFA ≥ 2 | 30,5% | 19,4% |
| Empate | 2,4% | 2,1% |
| Estadias com sepse | 25.188 | 41.296 |

A suspeita é marcada por um **ato do médico**: pedir a cultura ou prescrever o antibiótico. Com esse t₀, o modelo de sepse aprende, em dois terços dos casos, a prever **quando o médico vai suspeitar**. O alerta chegaria quando a equipe já está pensando em infecção, e teria pouco valor clínico.

## 2. As três convenções na literatura

O Sepsis-3 define a sepse (infecção + SOFA ≥ 2), mas **não define quando ela começa** [Singer et al. 2016]. Seymour et al. (2016) definem só o início da **infecção**, como o primeiro entre o antibiótico e a cultura. Por isso, cada trabalho escolhe o seu t₀ [Morrill et al. 2021; Cohen et al. 2024]:

| Convenção | t₀ da sepse | Trabalhos |
|---|---|---|
| **H1: disfunção orgânica** | `t_SOFA` | Desautels et al. 2016; Nemati et al. 2018; Morrill et al. 2021 |
| **H2: suspeita de infecção** | `t_suspeita` | Leitura de Singer et al. 2016, segundo Cohen et al. 2024 |
| **H3: o primeiro dos dois** (a atual) | min(`t_SOFA`, `t_suspeita`) | Futoma et al. 2017; Komorowski et al. 2018; Giannini et al. 2019; Reyna et al. 2020 |

As atribuições de H1 a H3 seguem Cohen et al. (2024).

## 3. O que a literatura mostra

- **A escolha do t₀ pesa mais que a do modelo** [Cohen et al. 2024]. Na MIMIC-III, a AUROC variou de 0 a 6% entre as convenções e de 1 a 5% entre os modelos (LightGBM, LSTM e Cox). H2 foi a mais fácil de prever (AUROC de 0,869 no LightGBM, com 6h de horizonte), seguida de H1 (0,832) e H3 (0,829). Os autores consideram **H1 a mais significativa clinicamente**, porque a sepse é a disfunção orgânica causada pela infecção, e afirmam que o melhor desempenho de H2 não é argumento para adotá-la.
- **Os modelos perdem valor quando avaliados antes da ação do médico** [Kamran et al. 2024]. O Epic Sepsis Model teve AUROC de 0,62 nas predições feitas antes de os critérios de sepse serem preenchidos e de **0,47** nas feitas antes do primeiro sinal de tratamento (cultura, antibiótico, fluidos ou lactato). O desempenho vinha dos pacientes que a equipe já tinha reconhecido. A primeira validação externa do mesmo modelo já tinha mostrado desempenho baixo [Wong et al. 2021].
- **O rótulo não pode estar nos atributos** [Hagmann et al. 2023]. Quando os dados que definem o rótulo também entram como atributos, o modelo aprende a reproduzir a definição em vez de prever a doença. Os autores usam a sepse como exemplo.

## 4. A mudança adotada

| Modelo | t₀ da sepse | Motivo |
|---|---|---|
| **Sepse (complementar)** | **H1: `sofa_time`**, mantendo a suspeita como condição para a estadia ser sepse | O alvo passa a ser o surgimento da disfunção orgânica, que é o que o Sepsis-3 chama de sepse, e não o momento em que o médico suspeita |
| **Choque (principal)** | **H3, sem mudança** | O alvo é o choque (vasopressor + lactato), não a sepse. O t₀ da sepse só marca a partir de quando o paciente pode ser avaliado (decisão 10). Mudar para H1 atrasaria o início da avaliação nos 67% em que a suspeita vem antes |

**Avaliação complementar** [Kamran et al. 2024]: reportar o desempenho do modelo de sepse também só nas predições feitas **antes da suspeita** (antes da primeira cultura ou do primeiro antibiótico da estadia). É o recorte em que o alerta acrescenta algo ao que o médico já sabe.

**Cuidado com os atributos** [Hagmann et al. 2023]: culturas pedidas e antibióticos prescritos não entram como atributos. Os seis blocos atuais (documento 05, M11) já não incluem nenhum dos dois.

**Limitação de H1:** o SOFA basal é assumido como zero, e muitos pacientes já chegam à UTI com SOFA ≥ 2. Com o t₀ no `sofa_time`, parte das sepses passa a começar mais cedo, e a coorte de predição, que exige 18h de UTI antes do t₀ (documento 04, seção 5.1), pode ficar menor. Além disso, o `sofa_time` é a primeira hora com SOFA ≥ 2 **dentro da janela** da suspeita: quando a disfunção começa mais de 48h antes da suspeita, a janela de observação do positivo já pode conter SOFA ≥ 2.

**Como foi implementado** (notebook 02):
- parâmetro `T0_SEPSE`: `"sofa"` (principal) ou `"primeiro_criterio"` (sensibilidade, com o sufixo `_t0primeiro` no arquivo de saída);
- a seção 2 descreve o SOFA ≥ 2 em todas as estadias de adultos, em cinco grupos (nenhum critério, só SOFA ≥ 2, só suspeita, os dois fora da janela, sepse), com a tabela de suspeitas criada por `criar_tabela_suspeita` em `src/sepse.py` (os mesmos filtros da sepse, sem exigir o SOFA ≥ 2);
- um gráfico mostra quando aparecem o primeiro SOFA ≥ 2 das estadias sem sepse, o SOFA ≥ 2 das sepses (o t₀) e a confirmação da sepse (todos os critérios presentes), com a linha das 18h; uma tabela mostra a ordem entre a suspeita e o SOFA ≥ 2 nas sepses;
- a coorte salva ganha `suspeita_h` e `confirmacao_h` dos positivos, para a avaliação só nas predições anteriores à suspeita.

## 5. Questão relacionada: o antibiótico iniciado antes da UTI

Na `sepsis3` da mimic-code para a MIMIC-IV, e na reimplementação em `src/sepse.py`, um antibiótico só forma a suspeita se a prescrição **começou durante a estadia na UTI**. Um antibiótico iniciado no pronto-socorro e mantido na UTI, sem uma prescrição nova, não conta. Essa regra não foi uma decisão do projeto: ela veio da mimic-code. A versão da mimic-code para a MIMIC-III ligava o antibiótico pela internação (`hadm_id`), sem essa exigência, e o estudo de Seymour et al. (2016) usou internações inteiras.

Efeito de ligar o antibiótico de antes da UTI à próxima estadia da mesma internação (definição `physionet`, consultas agregadas):

| | Atual | Ligando pela internação |
|---|---:|---:|
| Estadias com sepse | 25.188 | 25.679 (+491) |
| Mortalidade hospitalar das sepses | 25,0% | 24,9% |
| t₀ da sepse antes da UTI | 56,8% | 60,0% |
| Estadias com choque | 5.956 | 5.987 |
| Positivos do modelo de choque | 1.124 | 1.124 (saem 2, entram 2) |

- Nenhuma sepse sai. As 491 novas têm todas o t₀ antes da entrada na UTI.
- 1.311 sepses ficam com o t₀ mais cedo (mediana de 4,8h).
- O modelo de choque praticamente não muda. No modelo de sepse, parte das 491 estadias pode estar hoje entre os negativos.

## 6. Pendências

| Pendência | Onde |
|---|---|
| Executar o notebook 02 com t₀ = `sofa_time` e registrar os resultados (grupos de critérios, distribuição dos horários, coorte) | Notebook 02 |
| Executar de novo os notebooks 04 (atributos da sepse) e 06, que usam a coorte nova | Notebooks 04 e 06 |
| Atualizar os números da seção 5 do documento 04 com a coorte nova | Documento 04 |
| Decidir se o antibiótico de antes da UTI passa a contar, e medir o efeito no modelo de sepse | `src/sepse.py`; notebook 02 |
| Implementar a avaliação só nas predições anteriores à suspeita (com `suspeita_h`) | Notebook 06 |
| Conferir nos originais as atribuições e os números citados nas seções 2 e 3 (parte veio de resumos e de citações em outros artigos) | Referências |

## Referências citadas
- Cohen, S. N. et al. (2024). Subtle variation in sepsis-III definitions markedly influences predictive performance within and across methods. *Scientific Reports*, 14:1920.
- Desautels, T., Calvert, J., Hoffman, J. et al. (2016). Prediction of sepsis in the intensive care unit with minimal electronic health record data: a machine learning approach. *JMIR Medical Informatics*, 4(3):e28.
- Futoma, J., Hariharan, S., Heller, K. (2017). Learning to detect sepsis with a multitask Gaussian process RNN classifier. *Proceedings of the 34th International Conference on Machine Learning (ICML)*.
- Giannini, H. M., Ginestra, J. C., Chivers, C. et al. (2019). A machine learning algorithm to predict severe sepsis and septic shock: development, implementation, and impact on clinical practice. *Critical Care Medicine*, 47(11):1485–1492.
- Hagmann, M., Schamoni, S., Riezler, S. (2023). Validity problems in clinical machine learning by indirect data labeling using consensus definitions. *Machine Learning for Health (ML4H)*, arXiv:2311.03037.
- Kamran, F., Tjandra, D., Heiler, A. et al. (2024). Evaluation of sepsis prediction models before onset of treatment. *NEJM AI*, 1(3).
- Komorowski, M., Celi, L. A., Badawi, O., Gordon, A. C., Faisal, A. A. (2018). The Artificial Intelligence Clinician learns optimal treatment strategies for sepsis in intensive care. *Nature Medicine*, 24(11):1716–1720.
- Morrill, J., Kidger, P., Yang, L., Lyons, T. (2021). Neural controlled differential equations for online prediction tasks. *arXiv*:2106.11028.
- Nemati, S., Holder, A., Razmi, F., Stanley, M. D., Clifford, G. D., Buchman, T. G. (2018). An interpretable machine learning model for accurate prediction of sepsis in the ICU. *Critical Care Medicine*, 46(4):547–553.
- Reyna, M. A., Josef, C. S., Jeter, R. et al. (2020). Early prediction of sepsis from clinical data: the PhysioNet/Computing in Cardiology Challenge 2019. *Critical Care Medicine*, 48(2):210–217.
- Seymour, C. W., Liu, V. X., Iwashyna, T. J. et al. (2016). Assessment of clinical criteria for sepsis: for the Third International Consensus Definitions for Sepsis and Septic Shock (Sepsis-3). *JAMA*, 315(8):762–774.
- Singer, M. et al. (2016). The third international consensus definitions for sepsis and septic shock (Sepsis-3). *JAMA*, 315(8):801–810.
- Wong, A., Otles, E., Donnelly, J. P. et al. (2021). External validation of a widely implemented proprietary sepsis prediction model in hospitalized patients. *JAMA Internal Medicine*, 181(8):1065–1070.
