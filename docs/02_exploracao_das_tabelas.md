# Etapa 1 (parte 2): exploração das tabelas

> Continuação do [documento 01](01_coleta_e_validacao_dos_dados.md). Registra o que foi aprendido explorando as tabelas da MIMIC-IV no notebook [`01_exploracao_das_tabelas.ipynb`](../notebooks/01_exploracao_das_tabelas.ipynb): como os dados estão dispostos no tempo, como cada tipo de tabela entra no modelo e quais **vazamentos de dados** foram identificados.
>
> **Sobre os dados deste documento:** os números da coorte (seções 2, 5 e 6) são agregados da base real. A paciente da seção 4 é **fictícia**: os valores foram inventados para ilustrar os padrões observados nas estadias reais, sem expor nenhum registro individual da MIMIC-IV.

## 1. Objetivo

Antes de montar os atributos e os modelos, é preciso entender **como os dados estão organizados**:

- quais tabelas têm uma linha por paciente (dados fixos) e quais têm muitas linhas ao longo do tempo (séries temporais);
- com que frequência cada variável é medida e quantas lacunas existem;
- como tudo isso se encaixa nas **janelas de observação** e no **horizonte de predição**;
- que informações **parecem úteis, mas não podem entrar no modelo**, porque não estariam disponíveis no momento da predição.

A exploração acompanha **uma paciente fictícia** do começo ao fim e depois olha para a coorte inteira.

## 2. Como os dados se ligam

Tudo na MIMIC-IV se liga por três identificadores:

```
subject_id  ──▶  hadm_id  ──▶  stay_id
(paciente)       (internação      (estadia
                  hospitalar)      na UTI)
```

A unidade de análise do projeto é a **estadia na UTI** (`stay_id`), porque é nela que a predição acontece.

| Item | Quantidade |
|---|---:|
| Pacientes | 364.627 |
| Internações hospitalares | 546.028 |
| Estadias em UTI | 94.458 |
| Pacientes com passagem pela UTI | 65.366 |

**75,2%** dos pacientes com passagem pela UTI têm uma única estadia, mas os outros 24,8% voltam, alguns várias vezes. Por isso, **48% das estadias (45.334) são de pacientes com mais de uma estadia**. Esse número importa para a divisão entre treino e teste (seção 6.6).

## 3. As tabelas e o tempo

Nem toda tabela é uma série temporal. Quanto ao tempo, as tabelas do projeto se dividem em cinco tipos, mais as tabelas que definem o evento:

| Tipo | Como o tempo aparece | Tabelas | É série temporal? | Como entra no modelo |
|---|---|---|---|---|
| **Estática** | Não aparece, ou só como datas de entrada e saída | `patients`, `admissions`, `icustays`, `icustay_detail`, `age`, `charlson` | Não | Atributos fixos: idade, sexo, comorbidades |
| **Resumo de janela fixa** | Já agregada nas primeiras 24h de UTI | `first_day_sofa`, `first_day_vitalsign`, `sapsii` | Não | Escores de referência para comparação |
| **Evento pontual** | Uma linha por medição (`charttime`) | `vitalsign`, `gcs`, `bg`, `chemistry`, `complete_blood_count`, `urine_output` | **Sim, irregular** | Resumos na janela: média, mínimo, máximo, último valor, tendência |
| **Intervalo** | Uma linha por período (`starttime`, `endtime`) | `norepinephrine_equivalent_dose`, `vasoactive_agent`, `ventilation`, `antibiotic` | **Sim, como estado** | "Estava em uso na janela?", dose máxima, tempo de uso |
| **Grade horária** | Uma linha por hora da estadia (`hr`) | `icustay_hourly`, `sofa` | **Sim, regular** | Valor em cada hora ou resumo na janela |
| **Evento-alvo** | O horário do evento | `sepsis3`, `suspicion_of_infection` | — | Define o **t₀** e o rótulo; **nunca** entra como atributo |

## 4. Um paciente do começo ao fim

Para mostrar como tudo se encaixa, esta seção acompanha **uma paciente fictícia**, a "Paciente A", por todas as tabelas. Os valores são inventados, mas reproduzem os padrões observados nas estadias reais exploradas no notebook: o ritmo de cada variável, as lacunas, a forma como a `sepsis3` define o evento e as armadilhas de vazamento de dados. No notebook, o mesmo roteiro é feito com uma estadia real, escolhida por critérios na consulta.

### 4.1. Quem é a paciente (tabelas estáticas)

| Informação | Valor | Tabela | Pode entrar no modelo? |
|---|---|---|---|
| Sexo | feminino | `icustay_detail` | Sim |
| Idade na internação | 67 anos | `icustay_detail` / `age` | Sim |
| Tipo de internação | emergência | `admissions` | Sim |
| Unidade | UTI clínica (MICU) | `icustays` | Sim |
| Tempo da internação até a UTI | 6 h (veio do pronto-socorro) | `admissions` + `icustays` | Sim |
| Primeira estadia em UTI? | sim | `icustay_detail` | Sim |
| Internações anteriores | 1 (8 meses antes) | `admissions` | Sim |
| Tempo total de UTI | 7 dias | `icustay_detail` | **Não**: só se sabe no fim |
| Óbito no hospital | não (alta para a enfermaria) | `icustay_detail` | **Não**: é o desfecho |
| Índice de Charlson | 5 | `charlson` | **Com cuidado** (seção 4.2) |

Essas informações são **iguais em todas as janelas da estadia**. Algumas descrevem a paciente no momento da entrada e podem ser usadas. Outras (tempo de UTI, óbito) só existem **depois** que a estadia termina e não podem ser usadas.

### 4.2. O índice de Charlson

#### O que é
O **Índice de Comorbidade de Charlson** (*Charlson Comorbidity Index*, CCI) resume, num número, o peso das **doenças crônicas** de um paciente. Foi criado por Mary Charlson e colegas em 1987 para prever a **mortalidade em 1 ano** de pacientes internados, e é hoje um dos índices de comorbidade mais usados em pesquisa clínica. Em estudos de sepse, ele serve para **ajustar o risco de base**: dois pacientes com a mesma sepse têm prognósticos diferentes se um deles tem câncer metastático e o outro é saudável.

#### Como é calculado
Cada doença crônica recebe um peso proporcional ao aumento de risco de morte que ela traz. O índice é a soma dos pesos:

| Peso | Condições |
|---:|---|
| **1** | Infarto do miocárdio (prévio), insuficiência cardíaca congestiva, doença vascular periférica, doença cerebrovascular, demência, doença pulmonar crônica, doença reumatológica, úlcera péptica, doença hepática leve, diabetes sem complicações |
| **2** | Diabetes com complicações, hemiplegia ou paraplegia, doença renal (moderada a grave), câncer (tumor, leucemia, linfoma) |
| **3** | Doença hepática moderada a grave |
| **6** | Tumor sólido metastático, AIDS |

Três pares são **hierárquicos**, e só conta o mais grave: doença hepática leve ou grave, diabetes sem ou com complicações, câncer ou câncer metastático.

A versão usada pela mimic-code também soma **pontos por idade**, seguindo a adaptação de Charlson et al. (1994):

| Idade | < 50 | 50–59 | 60–69 | 70–79 | ≥ 80 |
|---|---:|---:|---:|---:|---:|
| Pontos | 0 | 1 | 2 | 3 | 4 |

#### Como a mimic-code obtém as doenças
A tabela `charlson` identifica cada condição pelos **códigos CID** (CID-9 e CID-10) registrados na tabela `diagnoses_icd` da internação, usando o mapeamento de Quan et al. (2005). Ou seja, o Charlson é calculado **por internação** (`hadm_id`), com **todos os diagnósticos codificados nela**.

#### Na Paciente A

| Componente | Internação anterior | Internação atual |
|---|---:|---:|
| Idade (66 e 67 anos) | 2 | 2 |
| Doença pulmonar crônica (DPOC) | 1 | 1 |
| Diabetes sem complicações | 1 | — |
| Diabetes com complicações (nefropatia diabética) | — | 2 |
| **Índice de Charlson** | **4** | **5** |

O índice subiu de 4 para 5 porque, na internação atual, o diabetes foi codificado **com complicação** (nefropatia). Pela regra hierárquica, o diabetes com complicações (peso 2) substitui o sem complicações (peso 1). Mas a nefropatia só foi codificada porque a creatinina subiu **durante** a estadia na UTI. A diferença mostra o problema descrito a seguir.

#### O problema: os códigos CID são atribuídos na alta
Os códigos CID da `diagnoses_icd` são atribuídos **no fim da internação**, para faturamento, a partir de tudo o que aconteceu nela. No momento da predição, horas depois da entrada na UTI, esses códigos ainda não existem. Além disso, parte deles descreve **consequências** da própria estadia, não o estado prévio do paciente. Na internação atual da Paciente A, estão codificados, por exemplo:

- **lesão renal aguda** e **nefropatia diabética**: identificadas pela piora da creatinina na UTI;
- **polineuropatia do doente crítico**: uma complicação que surge **durante** a UTI;
- **insuficiência respiratória aguda** e **pneumonia**: o próprio quadro agudo que levou à UTI.

Nas estadias reais exploradas, aparecem também códigos como "atendimento em cuidados paliativos", uma decisão tomada perto do fim e fortemente ligada ao óbito.

Usar o Charlson (ou qualquer código CID) da internação atual como atributo é, portanto, um **vazamento de dados**. Alternativas, da mais rigorosa para a mais simples:

1. calcular o Charlson só com as **internações anteriores** do paciente (quando existirem);
2. usar o Charlson da internação atual só para **descrever** a coorte (tabelas de caracterização), não como atributo;
3. se for usado como atributo, **declarar a limitação** na metodologia.

### 4.3. O evento (`sepsis3`)

| Evento | Horas desde a entrada na UTI |
|---|---:|
| Primeira hora com SOFA ≥ 2 na estadia | 10 |
| **`sofa_time`** (SOFA ≥ 2 considerado pela `sepsis3`) | **22** |
| Coleta de cultura | 70 |
| **`suspected_infection_time`** (suspeita de infecção) | **70** |
| Início do antibiótico | 71 |
| Alta da UTI | 168 |

**Tempo zero.** Uma convenção comum é usar como t₀ o **primeiro** entre a suspeita de infecção e o SOFA ≥ 2, porque é quando os critérios de sepse começam a ser preenchidos. Aqui, **t₀ = 22h**.

**`sofa_time` não é o primeiro SOFA ≥ 2 da estadia.** O SOFA da Paciente A já era ≥ 2 desde a hora 10. A `sepsis3` só procura o SOFA ≥ 2 **dentro da janela de 48h antes a 24h depois da suspeita de infecção** (de 22h a 94h, neste caso), e a primeira hora com SOFA ≥ 2 nessa janela é 22h. A disfunção orgânica anterior fica fora da janela e não conta. Isso aconteceu também na estadia real do notebook. É uma consequência da definição, e precisa ser lembrada ao interpretar o t₀.

**O evento nem sempre aparece nos códigos CID.** Na coorte, só **32,2%** das estadias que atendem Sepsis-3 têm um código CID de sepse (CID-9 038, 995.91, 995.92, 785.52; CID-10 A40, A41, R65.2). Os códigos CID subestimam muito a sepse, o que reforça a escolha da definição clínica (Sepsis-3) em vez da administrativa.

### 4.4. Sinais vitais (eventos pontuais)

A `vitalsign` tem uma linha por horário de registro, com uma coluna por sinal. Em cada horário, só alguns sinais são registrados, e o resto fica vazio (`NaN`). Na estadia da Paciente A:

| Sinal | Medições | Por dia de UTI |
|---|---:|---:|
| Frequência cardíaca | 180 | 26 |
| Pressão arterial (sistólica, média) | 172 | 25 |
| Frequência respiratória | 168 | 24 |
| Saturação de O₂ | 170 | 24 |
| Temperatura | 42 | 6 |

Cada variável tem **o seu próprio ritmo**, mesmo dentro da mesma tabela: a frequência cardíaca é registrada a cada ~1h; a temperatura, a cada ~4h. A Escala de Coma de Glasgow (`gcs`) segue o mesmo formato, a cada ~4h. Esses ritmos são os mesmos observados na coorte (seção 5.1).

### 4.5. Exames laboratoriais (eventos pontuais esparsos)

| Exame | Medições na estadia | Tabela |
|---|---:|---|
| Lactato | 3 | `bg` |
| Creatinina | 8 | `chemistry` |
| Plaquetas | 7 | `complete_blood_count` |
| Leucócitos | 7 | `complete_blood_count` |

Duas diferenças em relação aos sinais vitais:

- **São esparsos.** O lactato foi medido só três vezes: 3h **antes** da entrada na UTI (2,4 mmol/L, no pronto-socorro), com 30h (3,1 mmol/L) e com 72h (1,8 mmol/L). **Nenhuma medição caiu antes do t₀ dentro da UTI.**
- **Não têm `stay_id`.** Exames também são colhidos fora da UTI, então se ligam à internação (`hadm_id`) ou ao paciente (`subject_id`). Para associá-los a uma estadia, é preciso **filtrar pelo horário** (por exemplo, das 24h antes da entrada até a saída da UTI). O lactato do pronto-socorro só aparece por causa desse filtro.

### 4.6. Débito urinário (volume por registro)

A `urine_output` também registra eventos, mas cada linha é um **volume** (mL) coletado desde o registro anterior, não uma medida instantânea. Por isso se **soma** por período, em vez de tirar a média. O SOFA renal usa o volume das últimas 24h. Na Paciente A, o volume em blocos de 6h caiu de ~600 mL no primeiro dia para ~120 mL entre 30h e 48h, junto com a piora da creatinina, e depois se recuperou.

### 4.7. Vasopressores e ventilação (intervalos)

Essas tabelas registram **períodos**, com início e fim:

- **Vasopressores** (`norepinephrine_equivalent_dose`): dose total convertida em equivalente de noradrenalina (µg/kg/min). A Paciente A começou a receber vasopressor com 24h, logo depois da intubação, chegou a 0,25 µg/kg/min com 40h e foi desmamada até 72h.
- **Ventilação** (`ventilation`): tipo de suporte em cada período. A paciente ficou em **ventilação não invasiva** de 2h a 20h e em **ventilação mecânica invasiva** de 20h a 110h.

Nessas tabelas, a pergunta na janela é "**estava em uso?**" e "**qual a dose máxima?**".

### 4.8. O escore SOFA (grade horária)

#### O que é
O **SOFA** (*Sequential Organ Failure Assessment*, originalmente *Sepsis-related Organ Failure Assessment*) mede o **grau de disfunção dos órgãos** de um paciente grave. Foi criado em 1994 por um grupo da Sociedade Europeia de Medicina Intensiva e publicado por Vincent et al. (1996), para **descrever** a falência orgânica ao longo da internação na UTI, e não para prever a morte. Na prática, porém, um SOFA alto ou em piora está fortemente associado à mortalidade.

Ele é central neste projeto porque, desde o **Sepsis-3** (2016), é o SOFA que define a sepse. Sepse é uma **disfunção orgânica** causada por infecção, e essa disfunção é operacionalizada como um **aumento de 2 ou mais pontos no SOFA**.

#### Como é calculado
O SOFA avalia **seis sistemas orgânicos**. Cada um recebe de **0** (função normal) a **4** (disfunção grave), e o escore total é a soma, de **0 a 24**:

| Sistema | Parâmetro | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| **Respiratório** | PaO₂/FiO₂ (mmHg) | < 400 | < 300 | < 200 com suporte ventilatório | < 100 com suporte ventilatório |
| **Coagulação** | Plaquetas (×10³/µL) | < 150 | < 100 | < 50 | < 20 |
| **Hepático** | Bilirrubina (mg/dL) | 1,2–1,9 | 2,0–5,9 | 6,0–11,9 | ≥ 12,0 |
| **Cardiovascular** | PAM ou vasopressores (µg/kg/min) | PAM < 70 mmHg | Dopamina ≤ 5 ou dobutamina (qualquer dose) | Dopamina > 5, ou adrenalina ≤ 0,1, ou noradrenalina ≤ 0,1 | Dopamina > 15, ou adrenalina > 0,1, ou noradrenalina > 0,1 |
| **Neurológico** | Escala de Coma de Glasgow | 13–14 | 10–12 | 6–9 | < 6 |
| **Renal** | Creatinina (mg/dL) ou débito urinário | 1,2–1,9 | 2,0–3,4 | 3,5–4,9 ou < 500 mL/dia | ≥ 5,0 ou < 200 mL/dia |

Dois detalhes da tabela:
- **No respiratório,** as pontuações 3 e 4 exigem que o paciente esteja em **suporte ventilatório**. Um PaO₂/FiO₂ de 150 vale 3 pontos num paciente ventilado, mas só 2 num paciente sem suporte.
- **No cardiovascular,** as doses de vasopressor precisam ter sido mantidas **por pelo menos 1 hora**. É o único sistema em que o **tratamento**, e não uma medida fisiológica, define a pontuação: o vasopressor é dado justamente porque a pressão não se sustenta sozinha.

#### Como o Sepsis-3 usa o SOFA
O critério é um **aumento agudo ≥ 2 pontos** em relação ao SOFA **basal**, ou seja, o de antes da infecção. Como o basal quase nunca é conhecido, o consenso recomenda **assumir basal zero**, a não ser que o paciente tenha disfunção prévia conhecida. Na prática, então, o critério vira "**SOFA ≥ 2**". A `sepsis3` da mimic-code faz exatamente isso (seção 4.3).

O **qSOFA** (*quick SOFA*) é outra coisa: uma triagem rápida à beira do leito, sem exames, com três critérios (frequência respiratória ≥ 22, alteração mental e PAS ≤ 100 mmHg). Ele não define sepse; só sinaliza quem tem mais risco. No projeto, será calculado à parte e usado como referência para comparação.

#### Como a mimic-code calcula o SOFA
A tabela `sofa` tem **uma linha por hora da estadia** (`hr` = horas desde a entrada), montada sobre a grade da `icustay_hourly`. Para cada hora:

1. **Busca os parâmetros daquela hora:** o pior PaO₂/FiO₂ (separado em "ventilado" e "não ventilado"), a menor PAM, as doses de cada vasopressor, o menor Glasgow, a maior bilirrubina, a maior creatinina, as menores plaquetas e o débito urinário das 24h.
2. **Pontua cada sistema** pela tabela acima (colunas `respiration`, `coagulation`, `liver`, `cardiovascular`, `cns`, `renal`).
3. **Pega o pior valor das últimas 24h** de cada sistema (colunas `*_24hours`) e soma. O resultado é o **`sofa_24hours`**, a forma usada no Sepsis-3.

É a única série **regular** do conjunto: a mimic-code já alinhou as medições irregulares, vindas de várias tabelas, numa grade de horas.

A tabela `first_day_sofa` é um resumo à parte: uma linha por estadia, com o pior SOFA das **primeiras 24h** de UTI.

#### Onde o SOFA aparece no projeto
O SOFA tem **três papéis diferentes**, e é importante não misturá-los:

| Papel | Como | Cuidado |
|---|---|---|
| **Define o evento** | SOFA ≥ 2 junto com a suspeita de infecção dá o t₀ e o rótulo (`sepsis3`) | É parte da definição do alvo |
| **Atributo preditor** | O SOFA (e seus componentes) **dentro da janela de observação**, que é informação do passado | Válido, mas mostra que parte da "predição" é reconhecer uma disfunção que já existe (seção 6.8) |
| **Referência para comparação** | O SOFA como "modelo" concorrente: quanto ele, sozinho, antecipa a sepse? | O `first_day_sofa` resume as primeiras 24h, e pode conter dados posteriores ao momento da predição (seção 6.4) |

#### Na Paciente A

| Momento | Respiratório | Coagulação | Hepático | Cardiovascular | Neurológico | Renal | **SOFA** |
|---|---:|---:|---:|---:|---:|---:|---:|
| Hora 6 (em VNI) | 1 | 0 | 0 | 0 | 0 | 0 | **1** |
| Hora 10 | 2 | 0 | 0 | 0 | 0 | 0 | **2** |
| Hora 40 (intubada, com vasopressor) | 3 | 0 | 0 | 4 | 0 | 1 | **8** |

- Na **hora 10**, o PaO₂/FiO₂ caiu abaixo de 300, e o SOFA chegou a 2 só pelo componente respiratório.
- Na **hora 40**, a paciente estava intubada com PaO₂/FiO₂ abaixo de 200 (3 pontos), recebia 0,25 µg/kg/min de noradrenalina (acima de 0,1, então 4 pontos) e tinha creatinina de 1,6 mg/dL (1 ponto).
- O **hepático** ficou em 0 o tempo todo porque **a bilirrubina não foi medida** nesse período, e não porque o fígado estivesse normal. É a principal limitação do cálculo, descrita a seguir.

#### Limitações
- **Parâmetro ausente vale zero.** Quando um exame não foi feito, a mimic-code considera o sistema **normal**. Na coorte, nas primeiras 24h de UTI, **57,1%** das estadias não têm nenhuma bilirrubina e **67,9%** não têm nenhum PaO₂/FiO₂, porque a gasometria arterial não é feita em todos os pacientes. Nesses casos, os componentes hepático e respiratório entram como 0, e o SOFA tende a **subestimar** a disfunção. Os outros sistemas quase sempre têm dados: faltam as plaquetas em 5,3% das estadias, o renal em 4,1%, o Glasgow em 0,8% e o cardiovascular em 0,2%.
- **Basal assumido como zero.** Pacientes com doença crônica (uma doença renal crônica, por exemplo) já pontuam antes de qualquer infecção, e podem "atender" o critério de sepse sem piora aguda. É uma das razões da prevalência alta de sepse na coorte (~44%).
- **Primeiras horas.** Nas primeiras 24h, a janela do "pior valor das últimas 24h" ainda está incompleta, e o SOFA reflete só as horas já observadas.
- **Sedação.** Em pacientes sedados, o Glasgow reflete a sedação, e não necessariamente uma disfunção neurológica.

### 4.9. A linha do tempo completa

```
 horas desde a
 entrada na UTI
    −3     lactato 2,4 mmol/L, no pronto-socorro (antes da UTI)
     0     entrada na UTI
     2     início da ventilação não invasiva
     4   ┐ início da janela de observação ────────┐
    10   │ SOFA ≥ 2 pela primeira vez              │ 12h que o modelo enxerga
    16   ┘ MOMENTO DA PREDIÇÃO ───────────────────┘ ┐
                                                    │ horizonte: 6h de antecedência
    20     intubação: ventilação mecânica invasiva  │
    22     t₀: sofa_time ───────────────────────────┘
    24     início do vasopressor
    30     lactato 3,1 mmol/L
    40     pico do vasopressor (0,25 µg/kg/min) e do SOFA (8)
    70     coleta de cultura = suspeita de infecção
    71     início do antibiótico
    72     lactato 1,8 mmol/L; fim do vasopressor
   110     extubação
   168     alta da UTI
```

Com **horizonte de 6h** e **janela de observação de 12h**, o momento da predição é 16h (6h antes do t₀), e o modelo enxerga só as medições de 4h a 16h. A intubação (20h) acontece dentro do horizonte, e o modelo não pode vê-la.

### 4.10. Da janela para uma linha de tabela

Os modelos do projeto recebem uma **tabela**: uma linha por exemplo, uma coluna por atributo. A janela de observação vira **uma linha** com resumos de cada variável:

| Atributo | Valor | Atributo | Valor |
|---|---:|---|---:|
| `fc_n` (medições) | 14 | `pam_n` | 14 |
| `fc_media` | 104 bpm | `pam_media` | 74 mmHg |
| `fc_min` / `fc_max` | 96 / 118 | `pam_min` / `pam_max` | 66 / 82 |
| `fc_ultimo` | 115 | `pam_ultimo` | 68 |
| `fc_tendencia` | +1,4 bpm/h | `pam_tendencia` | −0,9 mmHg/h |
| `fr_media` | 27 irpm | `fr_tendencia` | +0,8 irpm/h |
| `lactato_n` | **0** | `lactato_media` | **vazio** |
| `vasopressor_em_uso` | não | `rotulo_sepse` | 1 |

Dois pontos:

- A **tendência** (inclinação da reta ajustada na janela) leva para a tabela a informação de que a variável estava subindo ou caindo. Aqui, a frequência cardíaca e a respiratória subindo e a pressão caindo são exatamente os sinais de deterioração que o modelo precisa aprender. É assim que modelos para dados tabulares aproveitam as séries temporais.
- **Não houve lactato na janela**, então os atributos do lactato ficam vazios. É o caso mais comum, não a exceção (seção 5). Os modelos de árvore lidam com isso sozinhos; a regressão logística precisa de imputação. A própria ausência é informativa: um atributo "foi medido na janela?" costuma ajudar.

### 4.11. Duas formas de montar os exemplos

A seção anterior transformou **uma** janela em uma linha. Falta decidir **quantas janelas** tirar de cada estadia e **onde** colocá-las. Há duas formas clássicas de fazer isso, e **o projeto vai usar as duas**.

#### a) Um exemplo por estadia

Cada estadia gera **uma única linha**:

- **Estadias com sepse (positivos):** a janela termina no momento da predição, **um horizonte antes do t₀**. É o que foi feito com a Paciente A.
- **Estadias sem sepse (negativos):** não têm t₀, então é preciso **escolher um momento de referência** para posicionar a janela.

```
com sepse:   entrada ──────[ janela 12h ][ horizonte 6h ]t₀──────── saída      → rótulo 1
sem sepse:   entrada ─────────[ janela 12h ]ref ─────────────────── saída      → rótulo 0
                                              ▲
                              momento de referência (escolhido)
```

A escolha do momento de referência dos negativos é **a decisão mais delicada** dessa forma. Se for feita de um jeito diferente da dos positivos, o modelo aprende a diferença de posição na estadia, e não a sepse. Por exemplo, se a referência dos negativos for perto da alta, quando os pacientes já estão melhores, o modelo vai "prever a sepse" só por reconhecer quem está prestes a ter alta. As opções mais comuns:

- **pareamento pelo tempo de UTI:** sortear, para os negativos, momentos com a mesma distribuição de "horas desde a entrada" dos t₀ dos positivos. É a opção mais justa;
- **momento aleatório** dentro da estadia, com semente fixa para ser reprodutível;
- **momento fixo**, por exemplo 24h após a entrada. É simples, mas fica bem diferente dos positivos.

> **Atualização ([documento 04](04_coortes_e_rotulos.md), seção 6.1):** o pareamento pelo tempo de UTI, feito como descrito acima (sortear para cada negativo um momento com a distribuição dos positivos), **não funcionou**. O momento sorteado precisa caber na estadia, e as estadias sem sepse são curtas, então os negativos ficaram concentrados no começo da estadia (mediana de 18,8h, contra 46,3h nos positivos). A solução adotada inverte o sorteio: para cada positivo, são sorteadas estadias sem o evento que **ainda estavam na UTI no mesmo momento**, e elas recebem o mesmo momento de predição (amostragem pelo conjunto de risco).

Na coorte, com janela de 12h e horizonte de 6h, o t₀ precisa estar a pelo menos 18h da entrada na UTI. Isso dá **2.316 estadias positivas e 44.932 negativas** (4,9% de positivos). Os números consideram só os dados de dentro da UTI.

#### b) Janelas deslizantes, hora a hora

Cada estadia gera **uma linha por hora**. Em cada hora *h*, o modelo responde: "com o que se sabe até agora, a sepse vai começar nas próximas 6 horas?".

- A janela de observação são as 12h anteriores a *h*.
- O **rótulo** é 1 se o t₀ cai nas próximas 6h (o horizonte), e 0 caso contrário.
- Depois do t₀, a estadia **para de gerar janelas**, porque o evento já aconteceu.

```
entrada                                                     t₀
  │                                                          │
  [ janela 12h ]h₁                                           │   rótulo 0
   [ janela 12h ]h₂                                          │   rótulo 0
    ...                                                      │
                            [ janela 12h ]hₖ   (t₀ − hₖ > 6h)│   rótulo 0
                                 [ janela 12h ]hₖ₊₁ ── 6h ──▶│   rótulo 1
                                  ...                        │   rótulo 1
                                       [ janela 12h ]hₙ ─ 1h▶│   rótulo 1
                                                             └─ fim: a estadia para aqui
```

Essa forma **imita o uso real**: na UTI, o modelo reavaliaria cada paciente a cada hora e emitiria um alerta quando o risco passasse de um limiar. É o formato do *PhysioNet/Computing in Cardiology Challenge 2019*, dedicado à predição precoce de sepse. A mimic-code já oferece a grade de horas de cada estadia, na tabela `icustay_hourly`.

Na coorte, com os mesmos parâmetros, são **2,27 milhões de janelas**, das quais **15.002 positivas (0,66%)**.

#### Comparação

| | Um exemplo por estadia | Janelas deslizantes |
|---|---|---|
| **Linhas geradas** | ~47 mil | ~2,27 milhões |
| **Proporção de positivos** | 4,9% | 0,66% |
| **Pergunta respondida** | "Esta estadia vai ter sepse daqui a *X* horas?" | "A sepse vai começar nas próximas *X* horas?", a cada hora |
| **Semelhança com o uso real** | Menor: avalia um momento só | Maior: monitoramento contínuo |
| **Momento de referência dos negativos** | Precisa ser escolhido (risco de viés) | Não precisa: todas as horas entram |
| **Independência entre exemplos** | Alta: uma linha por estadia | Baixa: janelas vizinhas compartilham 11 de 12 horas |
| **Custo computacional** | Baixo | Alto |
| **Métricas** | Por estadia (AUROC, AUPRC, sensibilidade...) | Por janela, e também por estadia: quanto antes veio o primeiro alerta, quantos alarmes falsos por dia |
| **Comparação com SOFA, qSOFA e SAPS-II** | Direta: os escores também avaliam um momento | Exige calcular os escores a cada hora |

#### Por que fazer as duas

As duas formas se complementam:

- **Por estadia** é a forma mais simples, com exemplos independentes. A comparação com os escores clínicos, que também são "fotografias" de um momento, é direta. Serve como **ponto de partida**.
- **Janelas deslizantes** respondem à pergunta que importa na prática: o modelo daria o alerta **a tempo**, sem soar o tempo todo? Permite medir **quanto antes** do evento vem o primeiro alerta e **quantos alarmes falsos** o modelo gera, o que se liga à preocupação com a fadiga de alarmes do relatório.

Fazer as duas custa pouco a mais, porque os **atributos são calculados da mesma forma** (a função que transforma uma janela em uma linha, da seção 4.10). Só muda **quais janelas** são geradas. Comparar os resultados também é informativo em si: se o modelo vai bem por estadia e mal nas janelas deslizantes, ele funciona como "fotografia", mas não como monitor.

Nas janelas deslizantes, três cuidados ficam ainda mais importantes:
- a divisão treino/teste **por paciente** (seção 6.6), porque as janelas vizinhas são quase idênticas;
- o **desbalanceamento extremo** (0,66% de positivos), o que torna a AUPRC a métrica principal e pede atenção ao limiar de alerta;
- o **custo**: milhões de linhas pedem que os atributos sejam calculados em SQL ou com bibliotecas eficientes (o `polars` já está no ambiente);
- a **subamostragem dos negativos**, se for usada para aliviar o desbalanceamento: ela precisa ser uniforme ao longo da estadia. Se descartar, por exemplo, mais janelas das estadias longas, a distribuição das horas volta a ficar diferente entre os grupos, e reaparece o viés do momento de referência da forma "a". A alternativa mais segura é manter todas as janelas e dar pesos às classes no treino.

## 5. O que a coorte mostra

### 5.1. Frequência das medições
Numa amostra de ~2% das estadias, o intervalo mediano entre duas medições consecutivas de cada variável:

| Variável | Intervalo mediano | Estadias com pelo menos uma medição |
|---|---:|---:|
| Frequência cardíaca, pressão arterial média, frequência respiratória, SpO₂ | 1,0 h | ~100% |
| Débito urinário | 1,0 h | 96,5% |
| Temperatura | 4,0 h | 99,3% |
| Glasgow | 4,0 h | 99,3% |
| Lactato | 5,1 h | **51,6%** |
| Creatinina | 11,6 h | 96,0% |
| Plaquetas | 12,6 h | 95,8% |

Uma janela de observação curta tem muitos sinais vitais e poucos ou nenhum exame. **Metade das estadias nunca tem lactato medido na UTI.** O tratamento de valores ausentes é inevitável, e o tamanho da janela precisa levar em conta o ritmo dos exames.

### 5.2. Quando a sepse começa
Com o t₀ definido como o primeiro entre a suspeita de infecção e o SOFA ≥ 2:

| t₀ em relação à entrada na UTI | Estadias | % |
|---|---:|---:|
| Antes da entrada | 23.133 | 56,0 |
| 0 a 6h | 14.776 | 35,8 |
| 6 a 24h | 1.371 | 3,3 |
| 24 a 72h | 1.217 | 2,9 |
| Mais de 72h | 799 | 1,9 |

A maior parte das sepses começa **antes ou logo no início** da UTI: muitos pacientes já chegam infectados e graves. Só **~8%** das estadias com sepse têm mais de 6h de UTI antes do t₀, ou seja, histórico suficiente para uma janela de observação dentro da UTI.

Essa é provavelmente a **decisão metodológica mais importante da próxima etapa**. As opções:
- **excluir** as estadias com t₀ nas primeiras horas, e aceitar uma coorte de casos bem menor;
- **usar dados de antes da UTI** (pronto-socorro, enfermaria), que a MIMIC-IV tem para exames, mas não para os sinais vitais de alta frequência;
- **mudar a pergunta**: em vez de prever o início da sepse, prever a **piora** (por exemplo, a evolução para choque séptico) em quem já está com sepse.

## 6. Vazamentos de dados identificados

**Vazamento de dados** (*data leakage*) é quando o modelo usa, no treino ou na avaliação, informações que **não estariam disponíveis no momento real da predição**. O resultado é um desempenho que parece ótimo no teste e desaba na prática. Em dados clínicos retrospectivos, é o erro mais comum e mais grave. A exploração identificou os seguintes:

| # | Vazamento | Onde aparece | Por que é vazamento | Como evitar |
|---|---|---|---|---|
| 1 | **Informações do desfecho** | `hospital_expire_flag`, `deathtime`, `dod`, `los_icu`, `los_hospital`, `outtime`, `dischtime`, `discharge_location` | Só se sabe no fim da estadia ou da internação | Nunca usar como atributo |
| 2 | **Códigos CID da internação atual** | `diagnoses_icd`, `procedures_icd`, `drgcodes` e o `charlson` derivado deles | São atribuídos na alta e incluem complicações da própria estadia | Charlson das internações anteriores, ou só para descrever a coorte |
| 3 | **Componentes do rótulo** | `antibiotic`, `microbiologyevents`, `suspicion_of_infection`; para o choque séptico, vasopressor e lactato | Definem o evento: o modelo "descobriria" o rótulo em vez de prevê-lo | Não usar como atributos do modelo cujo rótulo eles definem |
| 4 | **Dados posteriores ao momento da predição** | Qualquer medição com horário ≥ momento da predição; `first_day_*` e `sapsii`, que resumem as primeiras 24h | O modelo veria o futuro | Cortar a janela no momento da predição; usar os resumos de 24h só como referência para comparação |
| 5 | **Atraso do resultado dos exames** | `charttime` dos exames é a **coleta**, não a liberação do resultado | Um exame colhido às 10h só fica pronto horas depois | Usar o horário de liberação (`storetime` da `labevents`) ou aplicar uma defasagem |
| 6 | **Mesmo paciente no treino e no teste** | 48% das estadias são de pacientes com mais de uma; janelas deslizantes da mesma estadia são quase iguais | O modelo reconhece o paciente em vez de aprender a sepse | Dividir **por paciente** (`subject_id`) |
| 7 | **Pré-processamento com todos os dados** | Imputação, padronização e seleção de atributos | Estatísticas do teste contaminam o treino | Ajustar tudo **só no treino**, dentro de um `Pipeline` |

### 6.1. Informações do desfecho
O caso mais óbvio. O `hospital_expire_flag` (óbito no hospital) está numa tabela "estática", ao lado de sexo e idade. Na tabela parece só mais uma coluna, mas é informação do futuro. O mesmo vale para o tempo total de UTI: uma estadia longa está associada a pacientes graves, e o modelo aprenderia essa associação sem ter como usá-la na prática.

### 6.2. Códigos CID e o Charlson
Detalhado na seção 4.2. É um vazamento sutil, porque o Charlson **parece** descrever o paciente antes da doença, mas é calculado com códigos atribuídos na alta, que podem incluir consequências da estadia.

### 6.3. Componentes do rótulo
A suspeita de infecção é definida por **antibiótico + cultura**. Se o modelo recebe "recebeu antibiótico na janela" como atributo, ele não está prevendo a sepse: está vendo parte da definição. Para o modelo de **choque séptico**, vale o mesmo para vasopressores e lactato, que fazem parte da definição do choque. O cuidado precisa ser pensado **por modelo**: o lactato pode ser um bom atributo para prever a sepse, mas não para prever o choque.

### 6.4. Dados posteriores ao momento da predição
Toda janela precisa terminar **no momento da predição**, e nenhuma medição posterior pode entrar. As tabelas `first_day_sofa`, `first_day_vitalsign` e `sapsii` resumem as **primeiras 24h de UTI**. Se a predição acontece antes de 24h, elas contêm dados do futuro. No projeto, elas servem como **escores de referência**, para comparar com os modelos, e não como atributos.

### 6.5. Atraso do resultado dos exames
Nos exames, o `charttime` é o horário da **coleta**. O resultado só fica disponível depois, no horário registrado como `storetime` na tabela bruta `labevents`. Numa amostra de 2% da `labevents`:

| Exame | Atraso mediano | 90% dos exames em até |
|---|---:|---:|
| Lactato (gasometria) | 3 min | 17 min |
| Plaquetas | 50 min | 3,6 h |
| Leucócitos | 50 min | 3,6 h |
| Creatinina | 82 min | 4,6 h |
| Bilirrubina total | 87 min | 5,6 h |

Com o `charttime`, uma creatinina colhida no fim da janela entraria no modelo antes de existir para o médico. As tabelas da mimic-code (`chemistry`, `complete_blood_count`...) não trazem o `storetime`. Para corrigir, seria preciso buscá-lo na `labevents` ou aplicar uma defasagem fixa (por exemplo, considerar só exames colhidos até algumas horas antes do momento da predição). O lactato, medido na gasometria à beira do leito, quase não tem atraso. Vale discutir na metodologia, mesmo que a correção seja simplificada.

### 6.6. Mesmo paciente no treino e no teste
Estadias do mesmo paciente compartilham idade, comorbidades e condições crônicas (uma creatinina sempre alta na doença renal crônica, por exemplo). Se uma estadia fica no treino e a outra no teste, o modelo acerta por **reconhecer o paciente**, não os sinais de sepse. Com 48% das estadias vindo de pacientes com mais de uma estadia, o efeito não é pequeno. Com janelas deslizantes, piora: a janela das 10h e a das 11h compartilham 11 das 12 horas.

A solução é dividir **por paciente**: todas as estadias e janelas de um `subject_id` vão para o mesmo lado. No scikit-learn, `GroupShuffleSplit` para a divisão treino/teste e `StratifiedGroupKFold` para a validação cruzada, que também mantém a proporção de casos de sepse. Uma validação ainda mais realista é **temporal**: treinar com os pacientes mais antigos e testar com os mais recentes, usando a coluna `anchor_year_group` da `patients`.

### 6.7. Pré-processamento com todos os dados
Imputar valores ausentes com a média, padronizar atributos ou selecionar as "melhores" variáveis usando **todos** os dados deixa estatísticas do teste passarem para o treino. Tudo isso precisa ser ajustado **só no treino**, dentro de um `Pipeline` do scikit-learn, que aplica ao teste as transformações aprendidas no treino.

### 6.8. Um cuidado que não é vazamento: o SOFA já alto na janela
Na Paciente A, o SOFA já era ≥ 2 a partir da hora 10, dentro da janela de observação (seções 4.3 e 4.8), porque a `sepsis3` ignora a disfunção orgânica anterior à janela da suspeita de infecção. O mesmo aconteceu na estadia real do notebook. Usar o SOFA da janela como atributo **não é vazamento**, porque é informação do passado. Mas mostra que, para parte dos pacientes, "prever a sepse" é, na prática, reconhecer uma disfunção orgânica que já existe. Isso precisa ser discutido junto com a definição do t₀.

## 7. Resumo e próximos passos

- As tabelas do projeto têm **cinco formas de lidar com o tempo**. Cada uma entra no modelo de um jeito: atributos fixos, resumos na janela, "em uso na janela" ou valor por hora.
- Os sinais vitais chegam a cada ~1h; os exames, a cada várias horas, e metade das estadias não tem lactato. **Lacunas são a regra.**
- A janela de observação vira **uma linha de tabela** por engenharia de atributos, e a tendência carrega a dinâmica temporal.
- Os exemplos vão ser montados de **duas formas**: um por estadia (~47 mil linhas, 4,9% de positivos) e janelas deslizantes hora a hora (~2,27 milhões de linhas, 0,66% de positivos). A primeira é a mais simples e comparável com os escores clínicos; a segunda imita o monitoramento contínuo na UTI.
- **56% das sepses começam antes da UTI** e 36% nas primeiras 6h. Só ~8% têm histórico dentro da UTI antes do evento.
- Foram identificados **sete vazamentos de dados**, dos óbvios (óbito, tempo de UTI) aos sutis (Charlson pelos códigos da alta, atraso dos exames, mesmo paciente no treino e no teste).

Próximas decisões, na etapa de pré-processamento e engenharia de atributos:
1. definir o **t₀** e o tratamento das sepses que começam antes ou logo no início da UTI;
2. definir o **choque séptico** (sepse + vasopressor + lactato > 2 mmol/L) e o seu t₀;
3. montar os exemplos das **duas formas** (seção 4.11): **um por estadia**, definindo o momento de referência dos pacientes sem sepse, e **janelas deslizantes** hora a hora;
4. definir o tratamento do Charlson e do atraso dos exames;
5. construir a tabela de atributos para a coorte inteira, com a divisão treino/teste **por paciente**.

## Referências citadas
- Vincent, J.-L., Moreno, R., Takala, J. et al. (1996). The SOFA (Sepsis-related Organ Failure Assessment) score to describe organ dysfunction/failure. *Intensive Care Medicine*, 22(7):707–710.
- Singer, M. et al. (2016). The third international consensus definitions for sepsis and septic shock (Sepsis-3). *JAMA*, 315(8):801–810.
- Charlson, M. E., Pompei, P., Ales, K. L., MacKenzie, C. R. (1987). A new method of classifying prognostic comorbidity in longitudinal studies: development and validation. *Journal of Chronic Diseases*, 40(5):373–383.
- Charlson, M., Szatrowski, T. P., Peterson, J., Gold, J. (1994). Validation of a combined comorbidity index. *Journal of Clinical Epidemiology*, 47(11):1245–1251.
- Quan, H., Sundararajan, V., Halfon, P. et al. (2005). Coding algorithms for defining comorbidities in ICD-9-CM and ICD-10 administrative data. *Medical Care*, 43(11):1130–1139.
- As demais estão no documento 01 e no relatório parcial.
