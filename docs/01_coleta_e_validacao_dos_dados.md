# Etapa 1: coleta e validação dos dados

> Documentação da primeira etapa do TCC *Predição de Sepse e Choque Séptico utilizando Aprendizado de Máquina na Base de Dados MIMIC-IV*.
> O passo a passo para reproduzir o ambiente e executar os scripts está no [README](../README.md). Este documento explica **o que** foi feito em cada parte e **por quê**.

## 1. Contexto do projeto

A **sepse** é uma disfunção orgânica potencialmente fatal causada por uma resposta desregulada do organismo a uma infecção. É a principal causa de morte por infecção no mundo: são cerca de 48,9 milhões de casos e 11 milhões de mortes por ano, o equivalente a 20% dos óbitos mundiais em 2017 [Rudd et al. 2020]. No Brasil, a mortalidade chega a 65% dos casos, contra 30% a 40% na média mundial [da Silva et al. 2024]. O **choque séptico** é o subconjunto mais grave da sepse, com mortalidade hospitalar acima de 40% [Singer et al. 2016]. Nos dois casos, **reconhecer cedo e intervir rápido** é o que mais pesa na sobrevivência do paciente.

Desde 2016, o consenso **Sepsis-3** define a sepse pela disfunção orgânica medida pelo escore **SOFA** (aumento ≥ 2 pontos) na presença de infecção. O choque séptico exige, além da sepse, vasopressor para manter a PAM ≥ 65 mmHg e lactato > 2 mmol/L [Singer et al. 2016]. Esses critérios, porém, só **confirmam** o quadro depois que a disfunção já está instalada.

**Objetivo do TCC:** desenvolver modelos de aprendizado de máquina (Regressão Logística, Random Forest, XGBoost e LightGBM) que **antecipem** a sepse e o choque séptico em pacientes de UTI. A ideia é identificar alterações precoces nas séries temporais de sinais vitais e exames em janelas de horas antes de os critérios clínicos serem atingidos. Os modelos serão comparados com escores estáticos tradicionais (SOFA, qSOFA e SAPS-II), priorizando sensibilidade e AUPRC, por serem dados desbalanceados.

## 2. Organização do projeto

O projeto segue o pipeline padrão de um projeto de aprendizado de máquina:

```
┌─────────────────┐   ┌─────────────┐   ┌──────────────────┐   ┌──────────────┐   ┌─────────────┐   ┌────────────┐
│ 1. Coleta e     │──▶│ 2. Validação│──▶│ 3. Pré-          │──▶│ 4. Engenharia│──▶│ 5. Treino   │──▶│ 6. Avaliação│
│ seleção da base │   │ dos dados   │   │ processamento    │   │ de atributos │   │ dos modelos │   │ dos modelos │
└─────────────────┘   └─────────────┘   └──────────────────┘   └──────────────┘   └─────────────┘   └────────────┘
   MIMIC-IV v3.1        mimic-code        parte adiantada
                                          pela mimic-code
◀──────────── este documento ────────────▶
```

| Etapa | O que envolve | Situação |
|---|---|---|
| **1. Coleta e seleção da base** | Escolha da base, obtenção do acesso, download e carga em banco de dados | Concluída |
| **2. Validação dos dados** | Conferir se a carga está íntegra e completa | Concluída |
| **3. Pré-processamento** | Limpeza, padronização, definição clínica dos eventos, coorte | **Parcialmente adiantada** pela mimic-code |
| **4. Engenharia de atributos** | Janelas temporais, agregações, variável alvo | Próxima etapa |
| **5. Treinamento** | Regressão Logística, Random Forest, XGBoost e LightGBM, rastreados no MLflow (ver [seção 2.1](#21-escolha-dos-algoritmos)) | A fazer |
| **6. Avaliação** | Sensibilidade, especificidade, F1, AUROC, AUPRC; comparação com SOFA, qSOFA e SAPS-II | A fazer |

Este documento cobre as etapas 1 e 2, a parte da etapa 3 que já foi resolvida pela mimic-code e o ambiente de desenvolvimento montado para isso.

### 2.1. Escolha dos algoritmos
O relatório parcial previa três algoritmos: Random Forest, XGBoost e Redes Neurais Artificiais (PyTorch). **As redes neurais foram retiradas do escopo por enquanto.** O projeto vai usar algoritmos clássicos de classificação: principalmente modelos baseados em árvores, mais uma regressão logística como referência. Os motivos para deixar as redes neurais de lado:

**1. Os dados do projeto são tabulares.** Cada janela de predição é resumida em atributos agregados: média, mínimo, máximo, último valor e tendência de cada sinal vital e exame nas horas anteriores. Cada janela vira uma linha de tabela. Nesse tipo de dado, *ensembles* de árvores continuam igualando ou superando as redes neurais, com muito menos custo de ajuste [Grinsztajn et al. 2022; Shwartz-Ziv e Armon 2022]. A vantagem das redes neurais aparece em dados com estrutura espacial ou sequencial rica, como imagens, texto e sinais de alta frequência, que não são o caso aqui.

**2. A dinâmica temporal é capturada pelos atributos.** O argumento do relatório para as redes era captar tendências nas séries temporais. Atributos como a variação da frequência cardíaca, a queda da pressão ou a tendência do lactato na janela levam essa informação para o modelo de forma explícita. Isso é o padrão na predição de sepse: no *PhysioNet/Computing in Cardiology Challenge 2019*, dedicado justamente à predição precoce de sepse em UTI, boa parte das equipes mais bem colocadas usou *gradient boosting* com engenharia de atributos temporais [Reyna et al. 2020]. Na MIMIC, o XGBoost também é recorrente em trabalhos sobre sepse [Hou et al. 2020].

**3. Os dados da UTI são irregulares e têm muitas lacunas.** Exames são colhidos em horários diferentes e muitas variáveis faltam em várias janelas. O XGBoost trata valores ausentes nativamente, aprendendo para que lado da árvore enviar cada um. As redes neurais exigem imputação, normalização e, muitas vezes, máscaras de ausência. São decisões extras que podem introduzir vieses.

**4. Interpretabilidade.** Em um contexto clínico, é preciso explicar **por que** o modelo emitiu um alerta. Os modelos de árvore têm importância de atributos nativa e cálculo exato e rápido de valores SHAP (o SHAP já está no ambiente). Isso atende diretamente ao resultado esperado no relatório: uma curva de importância que valide o papel do lactato, do débito urinário e da frequência cardíaca.

**5. Evidência em predição clínica.** Uma revisão sistemática de modelos de predição clínica não encontrou ganho de desempenho de métodos mais complexos sobre modelos mais simples quando a comparação é feita de forma justa [Christodoulou et al. 2019]. Em dados clínicos tabulares, a qualidade da definição da coorte, do alvo e dos atributos pesa mais que a complexidade do algoritmo.

**6. Escopo e custo do TCC.** As redes neurais exigem mais dados, mais ajuste de hiperparâmetros e, na prática, GPU. Os modelos de árvore treinam rápido em CPU, o que permite testar várias janelas (4, 6 e 12h), os dois desfechos (sepse e choque séptico) e várias configurações no MLflow. Assim, o esforço fica concentrado nas partes mais difíceis e mais importantes do trabalho: a definição do evento, a prevenção de vazamento de dados e a comparação com os escores clínicos.

#### Algoritmos comparados

| Algoritmo | Família | Papel na comparação |
|---|---|---|
| **Regressão Logística** | Modelo linear | **Referência simples.** É o modelo clássico de predição clínica e mostra se os modelos mais complexos realmente trazem ganho |
| **Random Forest** | *Ensemble* de árvores por *bagging* | Árvores independentes treinadas em subamostras e combinadas por votação [Breiman 2001]. Robusto a *overfitting* |
| **XGBoost** | *Ensemble* de árvores por *boosting* | Árvores sequenciais, cada uma corrigindo os erros das anteriores, com regularização L1 e L2 [Chen e Guestrin 2016] |
| **LightGBM** | *Ensemble* de árvores por *boosting* | Mesma ideia do XGBoost, mas com árvores que crescem folha a folha e atributos agrupados em faixas (histogramas). Costuma treinar bem mais rápido em bases grandes [Ke et al. 2017] |

Essa composição responde a duas perguntas:
1. **Os modelos complexos valem a pena?** Se os modelos de árvore não superarem a regressão logística de forma clara, o ganho de complexidade não se justifica. Na literatura de predição clínica, isso acontece com frequência [Christodoulou et al. 2019]. Por isso, a comparação precisa estar no trabalho.
2. ***Bagging* ou *boosting*?** O Random Forest representa o *bagging*. O XGBoost e o LightGBM representam o *boosting* em duas implementações, o que permite ver se a diferença vem da estratégia ou da implementação.

A regressão logística exige um pré-processamento que os modelos de árvore dispensam. Ela não aceita valores ausentes, então precisa de **imputação**, de preferência com um indicador de ausência por variável. Também precisa de **padronização** dos atributos, porque é sensível à escala. Para uma comparação justa, esse pré-processamento deve ficar dentro de um `Pipeline` do scikit-learn, ajustado **só nos dados de treino**, para evitar vazamento de dados. Em troca, os coeficientes da regressão são diretamente interpretáveis (razões de chance).

Todos os algoritmos já estão no ambiente: `scikit-learn` (Regressão Logística e Random Forest), `xgboost` e `lightgbm`.

As redes neurais podem voltar como **trabalho futuro**, por exemplo uma LSTM ou GRU aplicada direto às séries temporais, para comparar com os modelos de árvore.

## 3. Coleta e seleção da base: MIMIC-IV

### 3.1. O que é a MIMIC-IV
A **Medical Information Mart for Intensive Care IV (MIMIC-IV)** é uma base pública de registros eletrônicos de saúde de pacientes internados no **Beth Israel Deaconess Medical Center (BIDMC)**, em Boston, entre **2008 e 2019** [Johnson et al. 2023]. Ela é mantida pelo MIT Laboratory for Computational Physiology e distribuída pela **PhysioNet**. A versão usada neste projeto é a **3.1** [Johnson et al. 2024].

- **Acesso controlado:** é preciso ter credenciamento na PhysioNet, curso de ética em pesquisa com humanos (CITI) e assinatura do termo de uso (*Data Use Agreement*). Os dados **não podem ser redistribuídos**.
- **Desidentificação:** os identificadores protegidos foram removidos segundo o HIPAA. Por isso as **datas são deslocadas** para o futuro de forma diferente para cada paciente (anos como 2136 são normais). Os intervalos dentro de um mesmo paciente são preservados.

### 3.2. Estrutura
A base é dividida em módulos. Dois deles interessam a este projeto:

| Módulo | Conteúdo | Exemplos de tabelas |
|---|---|---|
| **`hosp`** | Dados do hospital como um todo: pacientes, internações, transferências, exames laboratoriais, microbiologia, prescrições, diagnósticos e procedimentos (CID) | `patients`, `admissions`, `labevents`, `microbiologyevents`, `diagnoses_icd` |
| **`icu`** | Dados da UTI registrados à beira do leito: sinais vitais, infusões, débitos, procedimentos | `icustays`, `chartevents`, `inputevents`, `outputevents` |

Os registros se ligam por três identificadores, do mais geral para o mais específico:

```
subject_id (paciente) ──▶ hadm_id (internação hospitalar) ──▶ stay_id (estadia na UTI)
```

Como a predição acontece dentro da UTI, a unidade de análise natural do projeto é o **`stay_id`**.

### 3.3. Por que a MIMIC-IV e não a MIMIC-III
A MIMIC-III (2001–2012) é a versão anterior e foi a base de boa parte da literatura sobre predição de sepse. A escolha da MIMIC-IV se apoia em:

| Aspecto | MIMIC-III | MIMIC-IV |
|---|---|---|
| **Período** | 2001–2012, anterior ao Sepsis-3 (2016) | 2008–2019, inclui a prática clínica posterior ao Sepsis-3 |
| **Alinhamento clínico** | Registros de uma época guiada pelos critérios SIRS (Sepsis-1/2) | Alinhada às definições clínicas atuais |
| **Volume (UTI)** | ~61 mil estadias | 94.458 estadias na v3.1 |
| **Codificação diagnóstica** | Só CID-9 (~13 mil códigos) | CID-9 e **CID-10** (~68 mil códigos), cobrindo a transição de 2015 nos EUA |
| **Sistema de registro da UTI** | Dois sistemas (CareVue e MetaVision), com formatos diferentes | Só MetaVision, com dados mais homogêneos |
| **Organização** | Tabelas em um único bloco | Módulos (`hosp`, `icu`...), mais fácil de navegar |
| **Manutenção** | Congelada | Versões ativas (a 3.1 é de 2024) e conceitos atualizados na mimic-code |

A estrutura **longitudinal e de alta densidade** da MIMIC-IV, com medições registradas ao longo do tempo, fornece as séries temporais de que os modelos precisam para aprender as deteriorações que antecedem a sepse.

> **Nota para a escrita e a defesa:** os critérios do Sepsis-3 são calculados **retrospectivamente** a partir dos dados, então também podem ser aplicados à MIMIC-III, e vários trabalhos fazem isso (por exemplo, [Hou et al. 2020], citado no relatório). O argumento mais forte não é que "a MIMIC-III não permite Sepsis-3". É que a MIMIC-IV cobre um período de prática clínica mais recente, é maior, tem CID-10 e dados de UTI mais homogêneos.
>
> **Sobre o número de admissões:** o relatório parcial cita 73.181 admissões em UTI, número de uma versão anterior da base. A v3.1 carregada neste projeto tem **94.458 estadias em UTI** (tabela `icustays`) e **65.366 pacientes** com passagem pela UTI. Vale atualizar no texto final.

### 3.4. Coleta
Os arquivos da MIMIC-IV v3.1 foram baixados da PhysioNet: CSVs compactados (`.csv.gz`) nas pastas `hosp/` e `icu/`, com ~10 GB compactados. Eles foram carregados em um banco **PostgreSQL**, pelos scripts da mimic-code (seção 4) e pelo ambiente descrito na seção 5. Carregada e com índices e conceitos derivados, a base ocupa cerca de **130 GB**.

Um banco relacional, em vez de ler os CSVs diretamente no Python, se justifica pelo tamanho da base. A tabela `chartevents` tem **433 milhões de linhas** e a `labevents` tem **158 milhões**. O banco permite filtrar e agregar com índices e trazer para o Python só o recorte necessário.

| Tabela | Linhas |
|---|---:|
| `hosp.patients` | 364.627 |
| `hosp.admissions` | 546.028 |
| `icu.icustays` | 94.458 |
| `hosp.labevents` | 158.374.764 |
| `icu.chartevents` | 432.997.491 |

## 4. Validação e pré-processamento adiantados pela mimic-code

### 4.1. A dificuldade dos dados médicos brutos
Ter a base carregada não significa ter dados prontos para modelagem. A principal dificuldade da MIMIC é **entender o que os dados significam clinicamente**:

- **A mesma variável aparece com vários códigos:** cada medição na `chartevents` ou na `labevents` é identificada por um `itemid`. Pressão arterial, frequência respiratória ou FiO₂ aparecem com vários `itemid` diferentes (invasiva ou não invasiva, equipamentos diferentes), e é preciso consultar os dicionários (`d_items`, `d_labitems`) e saber quais juntar.
- **Unidades e valores inconsistentes:** há temperaturas em °F e °C, FiO₂ em fração ou em porcentagem, valores fisiologicamente impossíveis, e doses de vasopressores em unidades e taxas diferentes.
- **Definições clínicas exigem conhecimento médico:** calcular o SOFA hora a hora envolve combinar gasometria, ventilação, plaquetas, bilirrubina, vasopressores ponderados por dose, Glasgow, creatinina e débito urinário em janelas de 24h. A suspeita de infecção exige cruzar antibióticos com culturas em janelas de tempo.
- **Escolher as tabelas:** são dezenas de tabelas brutas, e saber quais são relevantes para sepse exige conhecer tanto a base quanto a clínica.

Implementar tudo isso do zero exigiria conhecimento clínico aprofundado, levaria muito tempo e correria o risco de introduzir erros difíceis de detectar.

### 4.2. O que é a mimic-code
A [**mimic-code**](https://github.com/MIT-LCP/mimic-code) é o repositório oficial de código da MIMIC. Ela foi criada e é mantida pelo **MIT Laboratory for Computational Physiology (MIT-LCP)**, o mesmo grupo que publica a base, e recebe contribuições da comunidade de pesquisadores que usam a MIMIC. O objetivo declarado é **permitir a reprodutibilidade** da pesquisa em terapia intensiva: com o mesmo código disponível para todos, diferentes trabalhos podem partir das mesmas definições [Johnson et al. 2018].

Para a MIMIC-IV, o repositório tem duas partes usadas neste projeto:

| Parte | Função |
|---|---|
| `mimic-iv/buildmimic/postgres/` | **Construção e validação da base:** cria as tabelas, carrega os CSVs, adiciona chaves e índices, e confere as contagens de linhas |
| `mimic-iv/concepts_postgres/` | **Conceitos:** 65 scripts SQL que transformam os dados brutos em tabelas derivadas com definições clínicas prontas, no schema `mimiciv_derived` |

Os conceitos são escritos originalmente em SQL do BigQuery (pasta `concepts/`). A pasta `concepts_postgres/` é gerada a partir dela por transpilação e é a que roda no PostgreSQL. O repositório fica clonado em `mimic-code/`, fora do Git do projeto. A versão usada é o commit `303d26c6`, de 01/09/2026.

### 4.3. Como ela adianta a validação
A validação foi feita em três níveis: a integridade do download, a integridade da carga e a completude da carga. Os dois últimos são resolvidos pela mimic-code.

- **Download:** a PhysioNet publica, junto com os dados, o arquivo `SHA256SUMS.txt`, com o *hash* SHA-256 de cada arquivo. O comando `sha256sum -c SHA256SUMS.txt` recalcula os *hashes* dos arquivos baixados e compara com os publicados. **Os 33 arquivos conferiram** (31 CSVs e 2 arquivos de texto), ou seja, nenhum arquivo foi corrompido ou baixado pela metade.

- **Integridade:** os scripts `constraint.sql` e `index.sql` criam as chaves primárias e estrangeiras. Se algum registro estiver inconsistente ou duplicado, a criação falha.
- **Completude:** o script `validate.sql` compara a contagem de linhas de cada tabela com os valores esperados para a v3.1. **As 28 tabelas verificadas passaram**, com contagem idêntica à esperada, inclusive as maiores:

| Tabela | Esperado | Observado | Resultado |
|---|---:|---:|---|
| `chartevents` | 432.997.491 | 432.997.491 | PASSED |
| `labevents` | 158.374.764 | 158.374.764 | PASSED |
| `emar_detail` | 87.371.064 | 87.371.064 | PASSED |
| `admissions` | 546.028 | 546.028 | PASSED |
| `patients` | 364.627 | 364.627 | PASSED |
| `icustays` | 94.458 | 94.458 | PASSED |
| *demais 22 tabelas* | | | PASSED |

  O `validate.sql` confere 28 das 31 tabelas. Ficam de fora `ingredientevents`, `provider` e `caregiver`. Pelo histórico do repositório, é um **descuido de manutenção, não uma escolha**: a `ingredientevents` já existia quando o script foi criado, em 2022, e a `provider` e a `caregiver` entraram na MIMIC-IV v2.2, em 2023. Nas atualizações seguintes do script, só as contagens foram revisadas e as tabelas novas não foram incluídas. As três foram conferidas à parte, comparando o número de linhas de cada CSV (sem o cabeçalho) com o número de linhas carregadas no banco:

| Tabela | Linhas no CSV | Linhas no banco | Resultado |
|---|---:|---:|---|
| `ingredientevents` | 14.253.480 | 14.253.480 | OK |
| `provider` | 42.244 | 42.244 | OK |
| `caregiver` | 17.984 | 17.984 | OK |

  Com isso, **as 31 tabelas da base estão validadas**.

A geração bem-sucedida dos 65 conceitos também funciona como validação. Eles dependem de praticamente todas as tabelas brutas, então uma tabela ausente ou mal carregada faria os scripts falharem.

### 4.4. Como ela adianta o pré-processamento
Os conceitos já fazem boa parte do pré-processamento previsto no relatório: **selecionam os `itemid` corretos, padronizam as unidades, removem valores impossíveis e aplicam as definições clínicas**. O que antes seria um trabalho de meses virou uma consulta SQL. A tabela abaixo compara o que estava previsto com o que a mimic-code já entrega:

| Previsto no pré-processamento | O que a mimic-code já entrega | O que ainda falta |
|---|---|---|
| Recalcular o SOFA ao longo do tempo | `sofa`: SOFA **hora a hora** por estadia, por sistema orgânico e total | — |
| Identificar pacientes com sepse | `sepsis3`: estadias que atendem Sepsis-3, com o horário do evento | Decidir o "tempo zero" do evento |
| Identificar suspeita de infecção | `suspicion_of_infection`: antibiótico + cultura em janela | — |
| Vasopressores para o choque séptico | `norepinephrine_equivalent_dose`, `vasoactive_agent` e doses por droga | Combinar com sepse e lactato para definir o choque |
| Sinais vitais e exames padronizados | `vitalsign`, `gcs`, `bg`, `chemistry`, `complete_blood_count` etc. | Agregar nas janelas de predição |
| Escores de comparação | `sofa`, `first_day_sofa`, `sapsii`, `sirs`, `apsiii`, `oasis`, `lods` | **qSOFA**, que não existe pronto |
| Harmonizar CID-9 e CID-10 | Não cobre diretamente (há só `charlson`, para comorbidades) | Só se o CID for usado na coorte |

Resultado na base carregada: **41.296 estadias em UTI atendem Sepsis-3**, de 31.911 pacientes, o que corresponde a ~44% das estadias.

A contrapartida é que **as decisões da mimic-code passam a fazer parte da metodologia**. É preciso conhecer as hipóteses de cada conceito usado e citá-las no texto.

### 4.5. Como a mimic-code define Sepsis-3
Pelo script `concepts_postgres/sepsis/sepsis3.sql`:

- **Suspeita de infecção:** antibiótico combinado com coleta de cultura em uma janela próxima (tabela `suspicion_of_infection`).
- **Disfunção orgânica:** SOFA (pior valor em 24h) **≥ 2** medido entre **48h antes e 24h depois** da suspeita de infecção.
- **SOFA basal assumido como 0:** o script não tenta estimar disfunção prévia, então qualquer SOFA ≥ 2 conta. É a mesma simplificação do consenso para quando o basal é desconhecido, e explica a prevalência alta (~44%).
- **Só dentro da UTI:** vários componentes do SOFA só são medidos na UTI, então a definição só identifica sepse **durante a estadia na UTI**.
- **Uma linha por estadia:** fica o primeiro evento de suspeita de infecção associado a SOFA ≥ 2.
- **Momento do evento:** `suspected_infection_time` e `sofa_time` são os candidatos naturais a "tempo zero" (t₀) para montar as janelas de predição (4, 6, 12h antes). Uma convenção comum é usar **o primeiro dos dois**, que é o momento em que os critérios de sepse começam a ser preenchidos. A escolha precisa ser justificada na metodologia.
- **`sofa_time` não é o primeiro SOFA ≥ 2 da estadia:** é a primeira hora com SOFA ≥ 2 **dentro da janela** de 48h antes a 24h depois da suspeita de infecção. Se o SOFA já estava alto antes dessa janela, essa disfunção anterior não conta. O notebook `01_exploracao_das_tabelas` mostra um caso assim.
- **A sepse costuma começar cedo:** com o t₀ como o primeiro dos dois horários, **56%** das estadias com sepse têm o t₀ antes da entrada na UTI e **36%** nas primeiras 6h. Só cerca de **8%** têm t₀ depois de 6h de UTI, com histórico suficiente para uma janela de observação dentro da UTI. Essa é uma das decisões mais importantes da próxima etapa: excluir esses casos, usar dados de antes da UTI ou tratá-los à parte.

### 4.6. Tabelas úteis para o projeto

#### Coorte e demografia
| Tabela | Conteúdo |
|---|---|
| `mimiciv_icu.icustays` | Uma linha por estadia na UTI: `intime`, `outtime`, `los`, unidade |
| `mimiciv_derived.icustay_detail` | Estadia + idade, sexo, tempo de internação, óbito hospitalar, se é a primeira estadia |
| `mimiciv_derived.age` | Idade na internação |
| `mimiciv_derived.icustay_hourly` | Grade horária de cada estadia (`hr` = horas desde a entrada), base para janelas temporais |
| `mimiciv_derived.charlson` | Índice de comorbidade de Charlson |

#### Sepse (definição do alvo)
| Tabela | Conteúdo |
|---|---|
| `mimiciv_derived.sepsis3` | Uma linha por estadia que atende Sepsis-3, com `suspected_infection_time` e `sofa_time` |
| `mimiciv_derived.suspicion_of_infection` | Eventos de antibiótico + cultura que caracterizam a suspeita de infecção |
| `mimiciv_derived.sofa` | **SOFA hora a hora** por estadia, por sistema orgânico e total (`sofa_24hours`, pior valor em 24h) |
| `mimiciv_derived.antibiotic` | Antibióticos administrados |

#### Choque séptico (componentes)
Não existe tabela pronta de choque séptico na mimic-code. Ele será derivado combinando:

| Tabela | Uso |
|---|---|
| `mimiciv_derived.sepsis3` | Presença de sepse |
| `mimiciv_derived.norepinephrine_equivalent_dose` | Dose de vasopressor normalizada em equivalente de noradrenalina |
| `mimiciv_derived.vasoactive_agent` | Intervalos de uso de cada droga vasoativa |
| `mimiciv_derived.norepinephrine`, `epinephrine`, `dopamine`, `vasopressin`, `phenylephrine` | Doses por droga |
| `mimiciv_derived.bg` | **Lactato** (coluna `lactate`) e gasometria |
| `mimiciv_derived.vitalsign` | PAM (`mbp`) |

#### Variáveis preditoras (séries temporais)
| Tabela | Variáveis |
|---|---|
| `mimiciv_derived.vitalsign` | FC, PAS, PAD, PAM, FR, temperatura, SpO₂, glicose |
| `mimiciv_derived.gcs` | Escala de Coma de Glasgow (total e componentes) |
| `mimiciv_derived.bg` | pH, PaO₂, PaCO₂, FiO₂, PaO₂/FiO₂, lactato, bicarbonato, eletrólitos |
| `mimiciv_derived.chemistry` | Creatinina, ureia, sódio, potássio, bicarbonato, glicose |
| `mimiciv_derived.complete_blood_count` | Hemoglobina, plaquetas, leucócitos |
| `mimiciv_derived.blood_differential` | Contagem diferencial de leucócitos |
| `mimiciv_derived.coagulation` | INR, TP, TTPa |
| `mimiciv_derived.enzyme` | Bilirrubina, enzimas hepáticas |
| `mimiciv_derived.inflammation` | PCR |
| `mimiciv_derived.urine_output`, `urine_output_rate` | Débito urinário |
| `mimiciv_derived.ventilation`, `ventilator_setting`, `oxygen_delivery` | Ventilação mecânica e suporte de O₂ |
| `mimiciv_derived.kdigo_stages` | Lesão renal aguda (KDIGO) |

> **Atenção às chaves:** as tabelas de exames laboratoriais (`chemistry`, `complete_blood_count`, `coagulation`, `enzyme`, `inflammation`, `blood_differential`) e a `bg` usam `subject_id`/`hadm_id` + `charttime`, **sem `stay_id`**, porque os exames também são colhidos fora da UTI. Para associá-las a uma estadia, é preciso juntar pelo `hadm_id` e filtrar `charttime` entre o `intime` e o `outtime` da estadia (ou uma janela antes dela). Já `vitalsign`, `gcs`, `sofa` e os vasopressores têm `stay_id`.

#### Escores de referência (comparação na avaliação)
| Tabela | Conteúdo |
|---|---|
| `mimiciv_derived.sofa` | SOFA hora a hora |
| `mimiciv_derived.first_day_sofa` | SOFA das primeiras 24h de UTI |
| `mimiciv_derived.sapsii` | SAPS-II das primeiras 24h de UTI |
| `mimiciv_derived.sirs` | Critérios SIRS nas primeiras 24h (a definição antiga de sepse) |
| `mimiciv_derived.apsiii`, `oasis`, `lods` | Outros escores de gravidade das primeiras 24h |
| qSOFA | Não existe na mimic-code; será calculado a partir de `vitalsign` (`resp_rate`, `sbp`) e `gcs` |

#### Tabelas brutas que podem ser necessárias
| Tabela | Quando usar |
|---|---|
| `mimiciv_hosp.diagnoses_icd` + `d_icd_diagnoses` | Diagnósticos CID-9/CID-10 (ex.: validar sepse por código) |
| `mimiciv_hosp.procedures_icd` + `d_icd_procedures` | Procedimentos (ICD-PCS) |
| `mimiciv_hosp.microbiologyevents` | Culturas (base da suspeita de infecção) |
| `mimiciv_icu.chartevents` + `d_items` | Qualquer sinal registrado na UTI que não esteja nos conceitos |
| `mimiciv_hosp.labevents` + `d_labitems` | Qualquer exame laboratorial que não esteja nos conceitos |
| `mimiciv_icu.inputevents` | Infusões (fluidos, medicamentos) |

### 4.7. Comandos úteis
Todos rodam da raiz do projeto, com o container em execução. O passo a passo completo da construção está no README.

```bash
# Abrir um console SQL interativo no banco
docker exec -it postgres-mimic psql -U postgres -d mimiciv

# Rodar uma consulta avulsa
docker exec -i postgres-mimic psql -U postgres -d mimiciv -c "SELECT count(*) FROM mimiciv_derived.sepsis3;"

# Rodar um arquivo .sql do host
docker exec -i postgres-mimic psql -U postgres -d mimiciv < arquivo.sql

# Construção da base (dentro de mimic-code/mimic-iv/buildmimic/postgres)
docker exec -i postgres-mimic psql -U postgres -d mimiciv < create.sql
docker exec -i postgres-mimic psql -U postgres -d mimiciv -v mimic_data_dir='/mimic_data' < load_gz.sql
docker exec -i postgres-mimic psql -U postgres -d mimiciv < constraint.sql
docker exec -i postgres-mimic psql -U postgres -d mimiciv < index.sql

# Validação do download (dentro de data/01_raw/mimiciv/3.1)
sha256sum -c SHA256SUMS.txt

# Validação das contagens de linhas (dentro de mimic-code/mimic-iv/buildmimic/postgres)
docker exec -i postgres-mimic psql -U postgres -d mimiciv < validate.sql

# Geração dos conceitos (-w: o script inclui os outros arquivos por caminho relativo)
docker cp mimic-code/mimic-iv/concepts_postgres postgres-mimic:/concepts_postgres
docker exec -i -w /concepts_postgres postgres-mimic psql -U postgres -d mimiciv -v ON_ERROR_STOP=1 -f postgres-make-concepts.sql

# Gerar um conceito específico
docker exec -i -w /concepts_postgres postgres-mimic psql -U postgres -d mimiciv -v ON_ERROR_STOP=1 -f score/sofa.sql

# Conferir se todos os conceitos foram criados (deve dar 65)
docker exec -i postgres-mimic psql -U postgres -d mimiciv -c "SELECT count(*) FROM information_schema.tables WHERE table_schema = 'mimiciv_derived';"
```

Comandos do `psql` para explorar a base:

| Comando | O que faz |
|---|---|
| `\dn` | Lista os schemas |
| `\dt mimiciv_derived.*` | Lista as tabelas de um schema |
| `\d+ mimiciv_derived.sofa` | Mostra as colunas e os índices de uma tabela |
| `\x` | Alterna a exibição vertical (útil para tabelas largas) |
| `\timing` | Mostra o tempo de cada consulta |
| `\q` | Sai |

## 5. Ambiente de desenvolvimento

### 5.1. Visão geral

```
 PhysioNet                    Docker                              Python
┌──────────────┐   carga   ┌──────────────────────────────┐   SQL   ┌──────────────┐
│ CSVs .csv.gz │ ────────▶ │ PostgreSQL 15                │ ◀────── │ Notebooks    │
│ hosp/ + icu/ │           │  mimiciv_hosp  (dados brutos)│         │ (pandas +    │
│ (~10 GB)     │           │  mimiciv_icu   (dados brutos)│         │  SQLAlchemy) │
└──────────────┘           │  mimiciv_derived (conceitos) │         └──────────────┘
                           └──────────────────────────────┘
                                   ▲               ▲
                   buildmimic/postgres     concepts_postgres
                        (mimic-code)          (mimic-code)
```

| Componente | Papel |
|---|---|
| **PostgreSQL 15 em Docker** | Armazena a base e permite consultas SQL |
| **mimic-code** | Scripts que constroem, validam e enriquecem a base |
| **Conda (`tcc-sepse`)** | Ambiente Python isolado e reprodutível (`environment.yml`) |
| **VS Code + Jupyter** | Ambiente de desenvolvimento dos notebooks |
| **MLflow** | Rastreamento dos experimentos (já instalado; será usado no treinamento) |
| **`.env`** | Credenciais e configurações da máquina, fora do Git |

### 5.2. Ambiente Python
- Ambiente Conda definido em `environment.yml`, com Python 3.10 e:
  - **dados:** pandas, polars, NumPy;
  - **banco:** SQLAlchemy e psycopg2, para acessar o PostgreSQL; python-dotenv, para ler as credenciais do `.env`;
  - **modelagem:** scikit-learn (Regressão Logística, Random Forest, pré-processamento e métricas), XGBoost, LightGBM e SHAP, para interpretabilidade;
  - **experimentos:** MLflow.

  O PyTorch, que o relatório parcial previa para as redes neurais, não faz parte do ambiente, porque as redes neurais saíram do escopo (ver [seção 2.1](#21-escolha-dos-algoritmos)).
- Kernel Jupyter `tcc-sepse` registrado para uso nos notebooks.
- `.vscode/extensions.json` recomenda as extensões Python e Jupyter.
- `.vscode/settings.json` esconde o repositório aninhado `mimic-code/` do painel de Git do VS Code.

### 5.3. Banco de dados em Docker
O PostgreSQL roda em um container definido no `docker-compose.yml` (serviço `postgres-mimic`, imagem `postgres:15`). Com o Docker, qualquer pessoa sobe o mesmo banco, na mesma versão, sem instalar o PostgreSQL na máquina.

- **Configuração pelo `.env`:** usuário, senha, banco, porta, diretório de dados (`PG_DATA_DIR`) e tuning de memória (`PG_SHARED_BUFFERS`, `PG_WORK_MEM`) vêm do `.env`. O `docker-compose.yml` versionado não tem nada específico de uma máquina, e o `.env.example` documenta as variáveis.
- **Dados fora do container:** o banco fica em um diretório do host (*bind mount*) e sobrevive à recriação do container. `create_host_path: false` faz o container falhar se esse diretório não existir, em vez de iniciar um banco vazio sem aviso.
- **CSVs só para leitura:** montados em `/mimic_data`, para a carga rodar dentro do próprio container, sem precisar do cliente `psql` no host.
- **Memória:** `shared_buffers=4GB` e `work_mem=64MB` aceleram a carga e as consultas. `shm_size: 2g` aumenta a memória compartilhada usada pelas consultas paralelas. O padrão do Docker, de 64 MB, não basta para gerar os conceitos mais pesados.

### 5.4. Construção da base
Tudo foi executado dentro do container com `docker exec`, usando os scripts da mimic-code:

1. `create.sql`: cria os schemas `mimiciv_hosp` e `mimiciv_icu` e as tabelas vazias.
2. `load_gz.sql`: carrega os CSVs compactados (etapa mais longa, principalmente a `chartevents`).
3. `constraint.sql` e `index.sql`: chaves e índices.
4. `postgres-make-concepts.sql`: gera os 65 conceitos no schema `mimiciv_derived`.

### 5.5. Acesso pelos notebooks
Os notebooks conectam ao banco com SQLAlchemy, usando as credenciais do `.env`: as consultas SQL fazem o recorte no banco, e o resultado chega ao Python como DataFrame do pandas. O primeiro, `notebooks/01_exploracao_das_tabelas.ipynb`, apresenta as tabelas do projeto e como os dados estão dispostos no tempo em cada uma delas (estáticas, eventos pontuais, intervalos e grade horária), acompanhando uma estadia de exemplo e ilustrando as janelas de observação e o horizonte de predição.

### 5.6. Cuidados com os dados
Pelo termo de uso da PhysioNet, **nenhum dado de paciente pode ir para o repositório**. Isso vale para CSVs, dumps e também para **saídas de notebook** que mostrem linhas da base. O `.gitignore` cobre `data/`, `.env` e dumps. As saídas dos notebooks precisam ser limpas antes de cada commit.

## 6. Observações sobre a base para as próximas etapas
- **Só adultos:** a MIMIC-IV só inclui pacientes com 18 anos ou mais (`anchor_age` mínimo = 18), então o critério de idade da coorte já é atendido pela própria base. Ainda assim, vale aplicar o filtro explicitamente para deixar a metodologia clara.
- **Várias estadias por paciente:** 94.458 estadias para 65.366 pacientes. Ao dividir treino e teste, separar **por paciente** (`subject_id`) para evitar vazamento de dados.
- **Prevalência alta de sepse (~44%):** consequência da definição sensível da mimic-code (seção 4.5). Isso afeta o desbalanceamento das classes e deve ser discutido junto com a definição do alvo.
- **Datas deslocadas:** dá para calcular intervalos dentro de um paciente, mas não para comparar datas entre pacientes nem inferir sazonalidade.

## 7. Próximas etapas
- **Pré-processamento:** definir a coorte final e o "tempo zero" do evento de sepse; derivar a variável de choque séptico (sepse + vasopressor + lactato > 2 mmol/L); calcular o qSOFA.
- **Engenharia de atributos:** montar as janelas temporais de predição (4, 6 e 12h antes do evento) e a variável alvo.

## Referências citadas
- Johnson, A. E. W., Stone, D. J., Celi, L. A., Pollard, T. J. (2018). The MIMIC Code Repository: enabling reproducibility in critical care research. *Journal of the American Medical Informatics Association*, 25(1):32–39.
- Johnson, A. E. W. et al. (2023). MIMIC-IV, a freely accessible electronic health record dataset. *Scientific Data*, 10(1):1.
- Johnson, A. et al. (2024). MIMIC-IV (versão 3.1). PhysioNet.
- Christodoulou, E., Ma, J., Collins, G. S., Steyerberg, E. W., Verbakel, J. Y., Van Calster, B. (2019). A systematic review shows no performance benefit of machine learning over logistic regression for clinical prediction models. *Journal of Clinical Epidemiology*, 110:12–22.
- Breiman, L. (2001). Random forests. *Machine Learning*, 45:5–32.
- Chen, T., Guestrin, C. (2016). XGBoost: a scalable tree boosting system. In *Proceedings of the 22nd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining*, p. 785–794.
- Grinsztajn, L., Oyallon, E., Varoquaux, G. (2022). Why do tree-based models still outperform deep learning on typical tabular data? *Advances in Neural Information Processing Systems (NeurIPS) 35, Datasets and Benchmarks Track*.
- Ke, G., Meng, Q., Finley, T., Wang, T., Chen, W., Ma, W., Ye, Q., Liu, T.-Y. (2017). LightGBM: a highly efficient gradient boosting decision tree. *Advances in Neural Information Processing Systems (NIPS) 30*, p. 3146–3154.
- Reyna, M. A. et al. (2020). Early prediction of sepsis from clinical data: the PhysioNet/Computing in Cardiology Challenge 2019. *Critical Care Medicine*, 48(2):210–218.
- Shwartz-Ziv, R., Armon, A. (2022). Tabular data: deep learning is not all you need. *Information Fusion*, 81:84–90.
- As demais (Singer et al. 2016, Rudd et al. 2020, da Silva et al. 2024, Hou et al. 2020) estão no relatório parcial.
