# Etapa 2: a definição da sepse

> Continuação dos documentos [02](02_exploracao_das_tabelas.md) e [03](03_variaveis_alvo_e_escores.md). Registra o que foi analisado no notebook [`02_definicao_da_sepse.ipynb`](../notebooks/02_definicao_da_sepse.ipynb): **quais estadias têm sepse** e **quando a sepse começa**. As decisões estão numeradas como no quadro do [documento 00](00_visao_geral.md).
>
> Todos os números são **agregados** da MIMIC-IV v3.1. Nenhum registro individual é mostrado.

## 1. O ponto de partida: a `sepsis3` da mimic-code

A `sepsis3` cruza a **suspeita de infecção** (antibiótico e cultura próximos no tempo) com o **SOFA ≥ 2** entre 48h antes e 24h depois da suspeita, com o SOFA basal assumido como zero. A construção e as limitações estão no [documento 03](03_variaveis_alvo_e_escores.md), seção 3. Na base carregada, são **41.296 estadias (43,7%)**, com mortalidade hospitalar de 18,1%, contra 7,3% sem sepse.

**O problema.** Na `sepsis3`, qualquer antibiótico com qualquer cultura caracteriza suspeita de infecção. Dois procedimentos de rotina entram como suspeita: a **cefazolina** da profilaxia cirúrgica e os **swabs de rastreamento de MRSA** colhidos na admissão. Eles caracterizam a suspeita de **28,3%** das sepses, e a maioria na UTI cardiovascular (55,4% por cefazolina e 59,3% por rastreamento). Um paciente recém-operado, ventilado e com vasopressor, atende Sepsis-3 sem ter infecção.

## 2. A definição no estilo do PhysioNet 2019 (decisões 3 e 12)

**O que a literatura faz.** Os trabalhos que tratam a profilaxia não filtram pelo nome do antibiótico:

| Trabalho | Como trata a profilaxia e o rastreamento |
|---|---|
| Seymour et al. 2016 (validação do Sepsis-3) e a `sepsis3` da mimic-code | Qualquer antibiótico e qualquer cultura, nas janelas de 72h e 24h |
| PhysioNet/CinC Challenge 2019 [Reyna et al. 2020] | Só antibiótico **intravenoso**, administrado por **pelo menos 72h consecutivas**, e só **hemocultura** |
| Rockenschaub et al. 2023 (MIMIC-IV, eICU, HiRID e AUMCdb) | Antibiótico contínuo por **≥ 3 dias** (ou até o óbito), "para excluir antibióticos profiláticos" |
| CDC Adult Sepsis Event [Rhee et al. 2017] | Hemocultura e **pelo menos 4 dias** de antibiótico (menos, em caso de óbito) |
| Johnson et al. 2018 (MIMIC-III) | Exclui os pacientes do serviço de cirurgia cardiotorácica |

**Decisão 3: a definição no estilo do PhysioNet 2019.** A regra da duração elimina a profilaxia, que é curta, qualquer que seja o antibiótico, e mantém a cefazolina usada como tratamento. A regra da hemocultura elimina o rastreamento sem uma lista de amostras.

**Como foi implementado** (`src/sepse.py`). A tabela de sepse é criada pelo projeto, no schema `tcc`, seguindo a lógica da `sepsis3` da mimic-code passo a passo. Só muda o que conta como suspeita:

| | `physionet` (principal) | `mimic` (sensibilidade) |
|---|---|---|
| Antibiótico | Só intravenoso (`IV`, `PB`, `IV DRIP`, `IV BOLUS`, `IV INFUSION`) | Qualquer via, menos tópica, ocular e otológica |
| Duração do antibiótico | Um antibiótico IV ativo em cada um dos 3 dias a partir do início, ou em todos os dias até o óbito | Não exigida |
| Cultura | Só hemocultura (`BLOOD CULTURE` e `BLOOD CULTURE ( MYCO/F LYTIC BOTTLE)`) | Qualquer amostra |
| Janelas, SOFA ≥ 2, antibiótico iniciado na UTI | Iguais | Iguais |

- A duração conta **qualquer antibiótico IV** do paciente, porque a troca de antibiótico é comum.
- A exceção do óbito segue Rhee et al. e Rockenschaub et al.: sem ela, os pacientes mais graves, que morrem nos primeiros dias, sairiam da sepse.
- **Conferência:** a versão `mimic` reproduz a `mimiciv_derived.sepsis3` **exatamente**: as mesmas 41.296 estadias, sem nenhuma diferença nos horários.
- `criar_tabela_suspeita` guarda, com os mesmos filtros, **todas** as suspeitas de infecção, inclusive as sem SOFA ≥ 2 na janela (seção 4).

**O efeito:**

| | `physionet` | `mimic` |
|---|---:|---:|
| Estadias com sepse | **25.188 (26,7%)** | 41.296 (43,7%) |
| Mortalidade hospitalar das sepses | **25,0%** | 18,1% |
| Suspeita por cefazolina ou rastreamento | **2,5%** | 28,3% |
| Estadias com choque séptico | 5.956 (23,6% das sepses) | 9.662 (23,4%) |
| Mortalidade hospitalar dos choques | **46,1%** | 31,1% |

- **A sepse fica mais grave e mais plausível.** A mortalidade dos choques passa dos **40%** do consenso Sepsis-3 [Singer et al. 2016], o que dá validade clínica à definição. O pós-operatório cardíaco perde peso.
- **516 estadias estão na `physionet` e não na `mimic`.** Não é erro: a lógica da mimic-code associa cada antibiótico a **uma** cultura, a primeira dentro da janela. Contando só hemoculturas, a cultura associada pode mudar, e com ela a janela em que se procura o SOFA ≥ 2.

**Decisão 12: a janela do SOFA da mimic-code.** O PhysioNet também muda a janela do SOFA (24h antes a 12h depois da suspeita) e exige um **aumento** de 2 pontos. Ficaram a janela de 48h antes a 24h depois e o SOFA ≥ 2 do estudo de validação do Sepsis-3 [Seymour et al. 2016], por três motivos: a única diferença entre as definições fica sendo a suspeita de infecção; as janelas são as do Sepsis-3; e o choque quase não muda (5.956 choques com a janela atual, 5.599 com a do PhysioNet e 5.546 com a janela e o aumento de 2 pontos).

**Limitações:**
- A duração vem das **prescrições**, não das administrações (`emar`), como na mimic-code.
- Saber que o antibiótico durou 72h exige olhar 72h para frente. Isso vale para o **rótulo**, que é o gabarito, e nunca para os atributos. A população é de **pacientes cuja suspeita se confirmou como sepse**.

## 3. O antibiótico iniciado antes da UTI (decisão 19, pendente)

Nas duas definições, um antibiótico só caracteriza a suspeita se a prescrição **começou durante a estadia na UTI**. A regra **não é do critério de Seymour et al. (2016)**, que usou internações inteiras: é um acréscimo da mimic-code para a MIMIC-IV, que liga a prescrição à estadia pelo horário de início (`antibiotic.sql`). A versão da mimic-code para a MIMIC-III ligava o antibiótico pela internação (`hadm_id`).

Com a regra atual, o paciente que recebe o antibiótico no pronto-socorro e sobe para a UTI com a mesma prescrição, sem uma prescrição nova, fica sem suspeita e sem sepse. A variante `ligar_pela_internacao=True` liga o antibiótico iniciado antes da UTI à **próxima estadia de UTI da mesma internação**. Efeito na definição `physionet` (consultas agregadas de 18/10):

| | Regra atual | Ligando pela internação |
|---|---:|---:|
| Estadias com sepse | 25.188 | 25.679 (+491) |
| Mortalidade hospitalar das sepses | 25,0% | 24,9% |
| Estadias com choque | 5.956 | 5.987 |

- Nenhuma sepse sai. As 491 novas têm todas o t₀ (o primeiro critério) antes da entrada na UTI.
- 1.311 sepses ficam com a suspeita mais cedo (mediana de 4,8h).
- No desenho por estadia, o modelo de choque não mudava (1.124 positivos). No desenho atual, o efeito sobre as janelas é medido no notebook 02, seção 4, e no notebook 04 com `LIGAR_PELA_INTERNACAO = True`.

A decisão fica pendente. O parâmetro `LIGAR_PELA_INTERNACAO`, nos notebooks 02 a 07, troca a tabela usada (sufixo `_internacao`).

## 4. Quando a sepse começa (decisão 1)

### 4.1. O problema

O Sepsis-3 define a sepse (infecção + SOFA ≥ 2), mas **não define quando ela começa** [Singer et al. 2016]. Seymour et al. (2016) definem só o início da **infecção**, como o primeiro entre o antibiótico e a cultura. A primeira escolha do projeto foi o **primeiro** entre a suspeita de infecção e o SOFA ≥ 2, a convenção do PhysioNet 2019. Nessa convenção, quem define o t₀ é, na maior parte das vezes, a suspeita:

| O que define o t₀ | `physionet` | `mimic` |
|---|---:|---:|
| **Suspeita de infecção** | **67,1%** | 78,5% |
|   pela cultura | 63,9% | 71,3% |
|   pelo antibiótico | 3,2% | 7,2% |
| SOFA ≥ 2 | 30,5% | 19,4% |
| Empate | 2,4% | 2,1% |

A suspeita é marcada por um **ato do médico**: pedir a cultura ou prescrever o antibiótico. Com esse t₀, o modelo de sepse aprende, em dois terços dos casos, a prever **quando o médico vai suspeitar**, e o alerta chegaria quando a equipe já está pensando em infecção.

### 4.2. As três convenções na literatura

| Convenção | t₀ da sepse | Trabalhos |
|---|---|---|
| **H1: disfunção orgânica** | `t_SOFA` | Desautels et al. 2016; Nemati et al. 2018; Morrill et al. 2021 |
| **H2: suspeita de infecção** | `t_suspeita` | Leitura de Singer et al. 2016, segundo Cohen et al. 2024 |
| **H3: o primeiro dos dois** | min(`t_SOFA`, `t_suspeita`) | Futoma et al. 2017; Komorowski et al. 2018; Giannini et al. 2019; Reyna et al. 2020 |

As atribuições seguem Cohen et al. (2024).

- **A escolha do t₀ pesa mais que a do modelo** [Cohen et al. 2024]. Na MIMIC-III, a AUROC variou de 0 a 6 pontos entre as convenções e de 1 a 5 entre os modelos (LightGBM, LSTM e Cox). H2 foi a mais fácil de prever (AUROC de 0,869 no LightGBM, com 6h de horizonte), seguida de H1 (0,832) e H3 (0,829); parte da vantagem de H2 vinha das exclusões de pacientes. Os autores consideram **H1 a mais significativa clinicamente**, porque a sepse é a disfunção orgânica causada pela infecção. Eles também mostram que aceitar culturas de qualquer amostra piora todos os modelos, o que apoia a decisão 3.
- **Os modelos perdem valor quando avaliados antes da ação do médico** [Kamran et al. 2024]. O Epic Sepsis Model teve AUROC de 0,62 nas predições feitas antes de os critérios de sepse serem preenchidos e de 0,47 nas feitas antes do primeiro sinal de tratamento (cultura, antibiótico, fluidos ou lactato). A primeira validação externa do mesmo modelo já tinha mostrado desempenho baixo [Wong et al. 2021].
- **O rótulo não pode estar nos atributos** [Hagmann et al. 2023]: quando os dados que definem o rótulo entram como atributos, o modelo reproduz a definição em vez de prever a doença.

### 4.3. O que a análise mostra

O notebook 02 (seção 5) olha para os dois critérios em **todas** as estadias, e não só nas sepses:

- **cinco grupos:** nenhum critério, só SOFA ≥ 2, só suspeita de infecção, os dois fora da janela e sepse. O SOFA ≥ 2 sozinho é comum (o basal é assumido como zero, e uma disfunção crônica já pontua) e não é sepse;
- **quando cada critério aparece:** o primeiro SOFA ≥ 2 das estadias sem sepse, o `sofa_time` das sepses e a **confirmação** da sepse (o momento em que cultura, antibiótico e SOFA ≥ 2 estão presentes);
- **a ordem entre a suspeita e o SOFA ≥ 2** nas sepses e o tempo entre o SOFA ≥ 2 e a confirmação;
- **quantas sepses deixam histórico na UTI** (t₀ depois de 12h) em cada convenção.

Os números são registrados no notebook depois da execução.

### 4.4. A decisão: H1 no modelo de sepse

| Modelo | t₀ da sepse | Motivo |
|---|---|---|
| **Sepse** | **H1: `sofa_time`**, com a suspeita como condição para a estadia ser sepse | O alvo passa a ser o surgimento da disfunção orgânica, que é o que o Sepsis-3 chama de sepse, e não o momento em que o médico suspeita |
| **Choque** | H3, só como âncora | O alvo é o choque, não a sepse: o t₀ da sepse só marca o período em que o choque é procurado (documento 05) |

**Limitações de H1:**
- o `sofa_time` é a primeira hora com SOFA ≥ 2 **dentro da janela** da suspeita: quando a disfunção começa mais de 48h antes da suspeita, as horas anteriores ficam de fora, e a janela de observação do positivo pode já conter SOFA ≥ 2;
- nas sepses em que o SOFA ≥ 2 vem antes da suspeita, o rótulo positivo depende de uma suspeita que ainda vai chegar. Por isso o notebook 06 avalia também só as janelas anteriores a qualquer suspeita de infecção (decisão 22).

## 5. Os negativos do modelo de sepse (decisão 4, pendente)

Os negativos do modelo de sepse incluem as estadias com suspeita de infecção sem SOFA ≥ 2 na janela, que são as mais difíceis de separar dos positivos, e as estadias sem nenhuma suspeita. O padrão é tratá-las juntas; a alternativa é avaliar o grupo com suspeita à parte. Pendente.

## 6. Resumo

- **Definição da sepse (decisão 3):** estilo PhysioNet 2019, com antibiótico IV mantido por 72h e hemocultura. São 25.188 sepses (26,7% das estadias), com mortalidade de 25,0%. A `sepsis3` da mimic-code fica como sensibilidade.
- **Janela do SOFA (decisão 12):** a da mimic-code, 48h antes a 24h depois da suspeita.
- **Antibiótico iniciado antes da UTI (decisão 19):** pendente; ligar pela internação acrescenta 491 sepses.
- **t₀ do modelo de sepse (decisão 1):** o SOFA ≥ 2 (`sofa_time`), porque, com o primeiro dos dois critérios, o modelo previa o pedido da cultura em dois terços dos casos.

## Referências citadas
- Cohen, S. N. et al. (2024). Subtle variation in sepsis-III definitions markedly influences predictive performance within and across methods. *Scientific Reports*, 14:1920.
- Desautels, T., Calvert, J., Hoffman, J. et al. (2016). Prediction of sepsis in the intensive care unit with minimal electronic health record data: a machine learning approach. *JMIR Medical Informatics*, 4(3):e28.
- Futoma, J., Hariharan, S., Heller, K. (2017). Learning to detect sepsis with a multitask Gaussian process RNN classifier. *Proceedings of the 34th International Conference on Machine Learning (ICML)*.
- Giannini, H. M., Ginestra, J. C., Chivers, C. et al. (2019). A machine learning algorithm to predict severe sepsis and septic shock: development, implementation, and impact on clinical practice. *Critical Care Medicine*, 47(11):1485–1492.
- Hagmann, M., Schamoni, S., Riezler, S. (2023). Validity problems in clinical machine learning by indirect data labeling using consensus definitions. *Machine Learning for Health (ML4H)*, arXiv:2311.03037.
- Johnson, A. E. W., Aboab, J., Raffa, J. D. et al. (2018). A comparative analysis of sepsis identification methods in an electronic database. *Critical Care Medicine*, 46(4):494–499.
- Kamran, F., Tjandra, D., Heiler, A. et al. (2024). Evaluation of sepsis prediction models before onset of treatment. *NEJM AI*, 1(3).
- Komorowski, M., Celi, L. A., Badawi, O., Gordon, A. C., Faisal, A. A. (2018). The Artificial Intelligence Clinician learns optimal treatment strategies for sepsis in intensive care. *Nature Medicine*, 24(11):1716–1720.
- Morrill, J., Kidger, P., Yang, L., Lyons, T. (2021). Neural controlled differential equations for online prediction tasks. *arXiv*:2106.11028.
- Nemati, S., Holder, A., Razmi, F., Stanley, M. D., Clifford, G. D., Buchman, T. G. (2018). An interpretable machine learning model for accurate prediction of sepsis in the ICU. *Critical Care Medicine*, 46(4):547–553.
- Reyna, M. A., Josef, C. S., Jeter, R. et al. (2020). Early prediction of sepsis from clinical data: the PhysioNet/Computing in Cardiology Challenge 2019. *Critical Care Medicine*, 48(2):210–217.
- Rhee, C., Dantes, R., Epstein, L. et al. (2017). Incidence and trends of sepsis in US hospitals using clinical vs claims data, 2009-2014. *JAMA*, 318(13):1241–1249.
- Rockenschaub, P., Hilbert, A., Kossen, T. et al. (2023). From single-hospital to multi-centre applications: enhancing the generalisability of deep learning models for adverse event prediction in the ICU. *arXiv*:2303.15354.
- Seymour, C. W., Liu, V. X., Iwashyna, T. J. et al. (2016). Assessment of clinical criteria for sepsis: for the Third International Consensus Definitions for Sepsis and Septic Shock (Sepsis-3). *JAMA*, 315(8):762–774.
- Singer, M. et al. (2016). The third international consensus definitions for sepsis and septic shock (Sepsis-3). *JAMA*, 315(8):801–810.
- Wong, A., Otles, E., Donnelly, J. P. et al. (2021). External validation of a widely implemented proprietary sepsis prediction model in hospitalized patients. *JAMA Internal Medicine*, 181(8):1065–1070.
