# Etapa 1 (parte 3): escores clínicos, a tabela `sepsis3` e as variáveis alvo

> Continuação dos documentos [01](01_coleta_e_validacao_dos_dados.md) e [02](02_exploracao_das_tabelas.md). Este documento reúne três assuntos que se apoiam um no outro:
>
> 1. as **definições clínicas** (SOFA, sepse, choque séptico) e os **outros escores** (qSOFA, SIRS, SAPS-II, APS III, OASIS, LODS): o que são, como são calculados, quais variáveis usam e como entram no projeto;
> 2. a **tabela `sepsis3`** da mimic-code: de onde vem a definição, como é construída e o que mostra sobre a coorte;
> 3. as **variáveis alvo** do projeto, **sepse** e **choque séptico**: como são definidas nos dados e quais ponderações precisam ser feitas.
>
> Todos os números são **agregados** da MIMIC-IV v3.1 carregada no projeto. Nenhum registro individual é mostrado.

## 1. Por que estes assuntos importam

A **variável alvo** é o que o modelo aprende a prever. Neste projeto, são duas: **sepse** e **choque séptico**, cada uma num modelo separado. Para cada exemplo, o alvo diz se o evento **vai acontecer** dentro do horizonte de predição (1) ou não (0).

A definição do alvo depende dos **escores clínicos**: a sepse é definida pelo SOFA, e o choque séptico, pela sepse mais critérios hemodinâmicos. Os mesmos escores voltam no fim do projeto, como **referências de comparação** para os modelos.

A tabela `sepsis3` é onde essas definições viram dados. Se ela estiver distorcida, o modelo vai aprender a prever a distorção. Por isso, é preciso entender exatamente o que ela considera sepse, e o que deixa de fora.

## 2. Definições clínicas e escores

Esta seção define os três conceitos centrais do projeto (**SOFA**, **sepse** e **choque séptico**) e os escores usados como referência. Para cada um: o que é, como é calculado e **de onde vêm as variáveis** na MIMIC-IV.

Escores clínicos são **regras fixas** que transformam alguns sinais vitais e exames em um número, para medir a gravidade do paciente ou a disfunção dos órgãos. São fáceis de calcular à beira do leito e amplamente validados, mas são **estáticos**: usam limiares fixos e não olham a tendência das variáveis. É justamente esse o espaço que os modelos de aprendizado de máquina pretendem ocupar.

### 2.1. SOFA (*Sequential Organ Failure Assessment*)

**O que é.** Mede o **grau de disfunção de seis sistemas orgânicos**. Foi criado por um grupo da Sociedade Europeia de Medicina Intensiva e publicado por Vincent et al. (1996), originalmente com o nome *Sepsis-related Organ Failure Assessment*, para descrever a falência orgânica ao longo da internação na UTI. Desde o Sepsis-3 (2016), é o escore que **define a sepse**.

**Como é calculado.** Cada sistema recebe de **0** (normal) a **4** (disfunção grave); o total vai de **0 a 24**:

| Sistema | Parâmetro | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| **Respiratório** | PaO₂/FiO₂ (mmHg) | < 400 | < 300 | < 200 com suporte ventilatório | < 100 com suporte ventilatório |
| **Coagulação** | Plaquetas (×10³/µL) | < 150 | < 100 | < 50 | < 20 |
| **Hepático** | Bilirrubina (mg/dL) | 1,2–1,9 | 2,0–5,9 | 6,0–11,9 | ≥ 12,0 |
| **Cardiovascular** | PAM ou vasopressores (µg/kg/min, por ≥ 1h) | PAM < 70 mmHg | Dopamina ≤ 5 ou dobutamina (qualquer dose) | Dopamina > 5, ou adrenalina ≤ 0,1, ou noradrenalina ≤ 0,1 | Dopamina > 15, ou adrenalina > 0,1, ou noradrenalina > 0,1 |
| **Neurológico** | Escala de Coma de Glasgow | 13–14 | 10–12 | 6–9 | < 6 |
| **Renal** | Creatinina (mg/dL) ou débito urinário | 1,2–1,9 | 2,0–3,4 | 3,5–4,9 ou < 500 mL/dia | ≥ 5,0 ou < 200 mL/dia |

**Variáveis e de onde vêm:**

| Sistema | Variável | Tabela (mimic-code) |
|---|---|---|
| Respiratório | PaO₂/FiO₂; se o paciente está ventilado | `bg` (`pao2fio2ratio`); `ventilation` |
| Coagulação | Plaquetas | `complete_blood_count` (`platelet`) |
| Hepático | Bilirrubina total | `enzyme` (`bilirubin_total`) |
| Cardiovascular | PAM; doses de dopamina, dobutamina, adrenalina e noradrenalina | `vitalsign` (`mbp`); `dopamine`, `dobutamine`, `epinephrine`, `norepinephrine` |
| Neurológico | Glasgow | `gcs` (`gcs`) |
| Renal | Creatinina; débito urinário de 24h | `chemistry` (`creatinine`); `urine_output_rate` |

**Na mimic-code.** A tabela `sofa` calcula o SOFA **hora a hora**, usando o pior valor das últimas 24h (`sofa_24hours`); a `first_day_sofa` resume as primeiras 24h de UTI. Um parâmetro não medido faz o sistema valer **zero**: nas primeiras 24h, 57,1% das estadias não têm nenhuma bilirrubina e 67,9% não têm PaO₂/FiO₂. Detalhes do cálculo e das limitações estão no [documento 02](02_exploracao_das_tabelas.md), seção 4.8.

### 2.2. Sepse

**O que é.** Pelo consenso **Sepsis-3** [Singer et al. 2016], sepse é uma **disfunção orgânica ameaçadora à vida, causada por uma resposta desregulada do hospedeiro à infecção**. A definição mudou ao longo do tempo:

| Consenso | Sepse era... | Problema |
|---|---|---|
| **Sepsis-1** (1991) e **Sepsis-2** (2001) | **Infecção + SIRS** (seção 2.5). "Sepse grave" era a sepse com disfunção orgânica | A SIRS aparece em muitos pacientes internados sem infecção e sem desfecho ruim: **pouco específica** |
| **Sepsis-3** (2016) | **Infecção + disfunção orgânica** (SOFA). O termo "sepse grave" foi abolido | Aplicado retrospectivamente, ainda é muito sensível (seção 3.5) |

**Como é calculada.** São necessárias as duas condições ao mesmo tempo:
1. **infecção**, suspeita ou confirmada;
2. **disfunção orgânica**: aumento agudo **≥ 2 pontos no SOFA** em relação ao basal. Como o SOFA basal quase nunca é conhecido, ele é assumido como **zero**, e o critério vira "SOFA ≥ 2". Esse limiar corresponde a uma mortalidade hospitalar acima de 10% entre pacientes com suspeita de infecção.

Não é um escore: é um **critério lógico** (tem ou não tem sepse), com um **momento** de início.

**Variáveis e de onde vêm:**

| Componente | Variável | Tabela (mimic-code) |
|---|---|---|
| Suspeita de infecção | Início de antibiótico (prescrição iniciada na UTI) | `antibiotic` (derivada de `prescriptions`) |
| Suspeita de infecção | Coleta de cultura (qualquer amostra, positiva ou não) | `microbiologyevents` |
| Suspeita de infecção | Antibiótico + cultura dentro das janelas de 72h e 24h | `suspicion_of_infection` |
| Disfunção orgânica | SOFA ≥ 2 entre 48h antes e 24h depois da suspeita | `sofa` |
| **Resultado** | Estadias com sepse e os horários do evento | **`sepsis3`** (seção 3) |

As regras que transformam "suspeita de infecção" em dados, e o funcionamento da `sepsis3`, estão na seção 3.

### 2.3. Choque séptico

**O que é.** Pelo Sepsis-3 [Singer et al. 2016; Shankar-Hari et al. 2016], choque séptico é o **subconjunto da sepse** em que as alterações circulatórias, celulares e metabólicas são profundas o bastante para aumentar substancialmente a mortalidade, para **mais de 40%**. Nos consensos antigos, era definido só pela hipotensão refratária; o Sepsis-3 acrescentou o **lactato**, um marcador de sofrimento celular.

**Como é calculado.** Também não é uma soma de pontos: é a verificação **simultânea** de condições:
1. **sepse** (seção 2.2);
2. **vasopressor** necessário para manter a pressão arterial média **≥ 65 mmHg**;
3. **lactato sérico > 2 mmol/L** (18 mg/dL);
4. **apesar de reposição volêmica adequada**, ou seja, a hipotensão persiste mesmo depois de repor fluidos.

**Variáveis e de onde vêm:**

| Condição | Variável | Tabela (mimic-code) |
|---|---|---|
| Sepse | Estadia e t₀ da sepse | `sepsis3` |
| Vasopressor | Dose total em equivalente de noradrenalina (µg/kg/min), por período | `norepinephrine_equivalent_dose` (ou `vasoactive_agent`) |
| PAM ≥ 65 mmHg | Pressão arterial média | `vitalsign` (`mbp`) |
| Lactato > 2 mmol/L | Lactato da gasometria | `bg` (`lactate`) |
| Reposição volêmica | Volume de cristaloides infundido | `inputevents` (não há conceito pronto) |

**A mimic-code não tem uma tabela de choque séptico.** Ele precisa ser derivado, e a definição operacional adotada, com as suas ponderações, está na seção 4.3.

### 2.4. qSOFA (*quick SOFA*)

**O que é.** Uma triagem rápida, **sem exames de laboratório**, proposta junto com o Sepsis-3 [Seymour et al. 2016; Singer et al. 2016] para identificar, **fora da UTI** (pronto-socorro, enfermaria), pacientes com suspeita de infecção e maior risco de desfecho ruim.

**Como é calculado.** Um ponto para cada critério, de **0 a 3**:

| Critério | Limiar | Variável e tabela |
|---|---|---|
| Frequência respiratória | ≥ 22 irpm | `vitalsign` (`resp_rate`) |
| Alteração do estado mental | Glasgow < 15 | `gcs` (`gcs`) |
| Pressão arterial sistólica | ≤ 100 mmHg | `vitalsign` (`sbp`) |

**qSOFA ≥ 2** indica maior risco. O qSOFA **não define** sepse: é só um alerta para investigar.

**Na mimic-code.** **Não existe** tabela pronta. O qSOFA será calculado a partir da `vitalsign` (`resp_rate`, `sbp`) e da `gcs`. Como só usa sinais vitais, pode ser calculado **a qualquer hora**, inclusive no momento da predição.

### 2.5. SIRS (Síndrome da Resposta Inflamatória Sistêmica)

**O que é.** Critérios definidos na conferência de consenso da ACCP/SCCM de 1991 [Bone et al. 1992], a base das definições antigas de sepse (Sepsis-1 e Sepsis-2): **sepse era SIRS + infecção**. O Sepsis-3 abandonou esses critérios por serem **pouco específicos**.

**Como é calculado.** Um ponto para cada critério, de **0 a 4**; **SIRS ≥ 2** caracteriza a síndrome:

| Critério | Limiar | Variável e tabela |
|---|---|---|
| Temperatura | > 38 °C ou < 36 °C | `vitalsign` (`temperature`) |
| Frequência cardíaca | > 90 bpm | `vitalsign` (`heart_rate`) |
| Frequência respiratória ou PaCO₂ | > 20 irpm ou PaCO₂ < 32 mmHg | `vitalsign` (`resp_rate`); `bg` (`pco2`) |
| Leucócitos | > 12.000/µL, < 4.000/µL ou > 10% de formas jovens (bastões) | `complete_blood_count` (`wbc`); `blood_differential` (`bands`) |

**Na mimic-code.** A tabela `sirs` calcula os critérios nas **primeiras 24h** de UTI. A coorte ilustra bem a falta de especificidade: **78,5% das estadias sem sepse** têm SIRS ≥ 2 no primeiro dia, contra 91,3% das estadias com sepse.

### 2.6. SAPS-II (*Simplified Acute Physiology Score II*)

**O que é.** Um escore de **gravidade geral** para prever a **mortalidade hospitalar** de pacientes de UTI [Le Gall et al. 1993]. Não é específico de sepse: mede o quão grave o paciente está, qualquer que seja a causa.

**Como é calculado.** Soma pontos de **17 variáveis**, usando o pior valor das **primeiras 24h** de UTI, com total de **0 a 163**:
- **12 fisiológicas:** frequência cardíaca, pressão sistólica, temperatura, PaO₂/FiO₂ (se ventilado), débito urinário, ureia, leucócitos, potássio, sódio, bicarbonato, bilirrubina e Glasgow;
- **idade**;
- **tipo de internação:** cirurgia eletiva, cirurgia de urgência ou clínica;
- **3 doenças crônicas:** AIDS, câncer metastático e neoplasia hematológica.

Pontos de cada variável (conferidos no código da mimic-code) e tabela de origem:

| Variável | Pontos por faixa | Tabela (mimic-code) |
|---|---|---|
| Idade (anos) | < 40: 0 · 40–59: 7 · 60–69: 12 · 70–74: 15 · 75–79: 16 · ≥ 80: 18 | `age` |
| Frequência cardíaca (bpm) | < 40: 11 · 40–69: 2 · 70–119: 0 · 120–159: 4 · ≥ 160: 7 | `vitalsign` |
| PA sistólica (mmHg) | < 70: 13 · 70–99: 5 · 100–199: 0 · ≥ 200: 2 | `vitalsign` |
| Temperatura (°C) | < 39: 0 · ≥ 39: 3 | `vitalsign` |
| PaO₂/FiO₂, **só se ventilado** | < 100: 11 · 100–199: 9 · ≥ 200: 6 | `bg`, `ventilation` |
| Débito urinário (mL/24h) | < 500: 11 · 500–999: 4 · ≥ 1000: 0 | `urine_output` |
| Ureia (BUN, mg/dL) | < 28: 0 · 28–83: 6 · ≥ 84: 10 | `chemistry` |
| Leucócitos (×10³/µL) | < 1: 12 · 1–19,9: 0 · ≥ 20: 3 | `complete_blood_count` |
| Potássio (mEq/L) | < 3: 3 · 3–4,9: 0 · ≥ 5: 3 | `chemistry` |
| Sódio (mEq/L) | < 125: 5 · 125–144: 0 · ≥ 145: 1 | `chemistry` |
| Bicarbonato (mEq/L) | < 15: 6 · 15–19: 3 · ≥ 20: 0 | `chemistry` |
| Bilirrubina (mg/dL) | < 4: 0 · 4–5,9: 4 · ≥ 6: 9 | `enzyme` |
| Glasgow | < 6: 26 · 6–8: 13 · 9–10: 7 · 11–13: 5 · 14–15: 0 | `gcs` |
| Doença crônica | câncer metastático: 9 · neoplasia hematológica: 10 · AIDS: 17 | `diagnoses_icd` |
| Tipo de internação | cirurgia eletiva: 0 · clínica: 6 · cirurgia de urgência: 8 | `admissions`, `services` |

O **Glasgow** é, de longe, a variável de maior peso: até 26 pontos. Uma equação logística converte o total numa **probabilidade de morte hospitalar**:

```
logit = −7,7631 + 0,0737 × SAPS-II + 0,9971 × ln(SAPS-II + 1)
probabilidade = 1 / (1 + e^(−logit))
```

**Na mimic-code.** Tabela `sapsii`, com a pontuação de cada variável, o total (`sapsii`) e a probabilidade (`sapsii_prob`). Assim como no Charlson, as **doenças crônicas vêm dos códigos CID** da internação, atribuídos na alta ([documento 02](02_exploracao_das_tabelas.md), seção 4.2). Isso não é problema quando o SAPS-II é usado como referência, mas é quando ele é usado como atributo.

### 2.7. Outros escores disponíveis na mimic-code

| Escore | O que mede | Variáveis | Tabela |
|---|---|---|---|
| **APS III** (parte fisiológica do APACHE III) [Knaus et al. 1991] | Gravidade geral; prediz mortalidade | Primeiras 24h: FC, PAM, temperatura, FR, Glasgow, PaO₂ ou gradiente A-a, hematócrito, leucócitos, creatinina, ureia, sódio, albumina, bilirrubina, glicose, pH e PaCO₂, débito urinário, ventilação, diálise crônica | `apsiii` |
| **OASIS** (*Oxford Acute Severity of Illness Score*) [Johnson et al. 2013] | Gravidade geral, **sem exames de laboratório** | 10: idade, tempo antes da UTI, Glasgow, FC, PAM, FR, temperatura, débito urinário, ventilação mecânica, cirurgia eletiva | `oasis` |
| **LODS** (*Logistic Organ Dysfunction System*) [Le Gall et al. 1996] | Disfunção de órgãos, como o SOFA, com pesos logísticos | 6 sistemas (neurológico, cardiovascular e renal até 5 pontos; pulmonar e hematológico até 3; hepático até 1), total de 0 a 22. Variáveis das primeiras 24h: Glasgow, FC, PAS, PaO₂/FiO₂ e ventilação, ureia, creatinina, débito urinário, leucócitos, plaquetas, tempo de protrombina, bilirrubina | `lods` |
| **Charlson** | Comorbidades crônicas | Doenças pelos códigos CID da internação | `charlson` ([documento 02](02_exploracao_das_tabelas.md), seção 4.2) |

O OASIS tem como primeiro autor Alistair Johnson, um dos mantenedores da MIMIC e da mimic-code, e foi pensado para funcionar sem exames de laboratório.

### 2.8. Os escores na coorte

Mediana de cada escore nas **primeiras 24h de UTI**:

| Escore (faixa) | Estadias sem sepse | Estadias com Sepsis-3 |
|---|---:|---:|
| SOFA do primeiro dia (0–24) | 2 | 5 |
| SAPS-II (0–163) | 30 | 39 |
| SIRS (0–4) | 2 | 3 |
| OASIS | 27 | 33 |
| APS III | 34 | 48 |
| LODS (0–22) | 3 | 5 |

Todos os escores são mais altos nas estadias com sepse, como esperado. Mas as distribuições se sobrepõem bastante, sobretudo no SIRS.

### 2.9. Como os escores entram no projeto

| Escore | Papel | Cuidado |
|---|---|---|
| **SOFA** | **Define** a sepse (seção 3); **atributo** (o SOFA dentro da janela de observação); **referência** para comparação | Como referência, o SOFA prevendo a sepse é parcialmente circular: a sepse é definida por ele. É uma comparação legítima ("o SOFA atual antecipa o critério futuro?"), mas precisa ser interpretada com isso em mente |
| **qSOFA** | **Referência** para comparação (previsto no relatório parcial) | Precisa ser calculado; pode ser calculado no momento exato da predição |
| **SAPS-II** | **Referência** para comparação (previsto no relatório parcial) | Resume as primeiras 24h. Se a predição acontece antes de 24h, ele contém **dados do futuro**. Para uma comparação justa, calcular sobre a janela de observação ou comparar só predições feitas depois de 24h |
| **SIRS** | Referência histórica (opcional): mostra a diferença entre a definição antiga e a atual | Mesmo cuidado das 24h |
| **APS III, OASIS, LODS** | Não previstos; podem enriquecer a comparação | Mesmo cuidado das 24h |
| **Charlson** | Atributo, com cuidado | Calculado com códigos CID da alta: **vazamento** se usado com a internação atual ([documento 02](02_exploracao_das_tabelas.md), seção 6.2) |

Para comparar os modelos com os escores de forma justa, **cada escore deve ser avaliado no mesmo momento da predição e com os mesmos dados** que o modelo tem. O SOFA (hora a hora) e o qSOFA (sinais vitais) permitem isso diretamente; os escores das primeiras 24h, não.

## 3. A tabela `sepsis3`

### 3.1. A definição por trás da tabela
A sepse exige **infecção** e **disfunção orgânica** (SOFA ≥ 2), como visto na seção 2.2. O consenso não diz como identificar "suspeita de infecção" num prontuário eletrônico. A operacionalização usada pela mimic-code vem do estudo de validação do próprio Sepsis-3 [Seymour et al. 2016], que definiu a suspeita como **antibiótico e coleta de cultura** próximos no tempo:

- se a **cultura veio antes**, o antibiótico precisa começar em até **72 horas**;
- se o **antibiótico veio antes**, a cultura precisa ser colhida em até **24 horas**.

O **momento da suspeita** é o que veio primeiro. A **disfunção orgânica** é procurada numa janela de **48 horas antes a 24 horas depois** da suspeita.

```
                         suspeita de infecção
                                  │
      ◀──────── 48h ───────────── │ ── 24h ──▶
      ├───────────────────────────┼──────────┤
         janela em que se procura o SOFA ≥ 2
```

### 3.2. As colunas

A tabela tem **uma linha por estadia de UTI** que atende Sepsis-3.

| Coluna | Significado |
|---|---|
| `subject_id`, `stay_id` | Paciente e estadia na UTI |
| `antibiotic_time` | Início do antibiótico que caracterizou a suspeita |
| `culture_time` | Coleta da cultura associada (às vezes só a data é conhecida) |
| `suspected_infection_time` | Momento da suspeita: o primeiro entre cultura e antibiótico |
| `sofa_time` | Fim da primeira hora com SOFA ≥ 2 **dentro da janela** ao redor da suspeita |
| `sofa_score` | SOFA total (pior valor das 24h) nessa hora |
| `respiration`, `coagulation`, `liver`, `cardiovascular`, `cns`, `renal` | Componentes do SOFA nessa hora |
| `sepsis3` | Sempre verdadeiro: todas as linhas atendem o critério |

A tabela **só contém** as estadias com sepse; as estadias sem sepse são as que não aparecem nela. Não há coluna de "início da sepse": o t₀ precisa ser definido (seção 4.2).

### 3.3. Como é construída

A `sepsis3` é o último passo de uma cadeia de conceitos da mimic-code:

```
prescriptions ──▶ antibiotic ─┐
                              ├──▶ suspicion_of_infection ──┐
microbiologyevents ───────────┘                             ├──▶ sepsis3
                                                            │
(várias tabelas) ──▶ ... ──▶ sofa (hora a hora) ────────────┘
```

1. **Antibióticos (`antibiotic`).** Vêm das **prescrições** (`mimiciv_hosp.prescriptions`), selecionadas por uma lista de nomes, sem as vias tópica, ocular e otológica. A prescrição só recebe o `stay_id` se **começou durante a estadia na UTI**. A prescrição é a ordem médica, não a administração (que fica na `emar`).
2. **Culturas (`microbiologyevents`).** Cada amostra enviada à microbiologia vira uma linha, marcada como positiva se cresceu algum organismo. **A cultura não precisa ser positiva**: o que importa é que foi pedida.
3. **Suspeita de infecção (`suspicion_of_infection`).** Para cada antibiótico, procura uma cultura do mesmo paciente que satisfaça as regras de 72h e 24h. São 949.901 linhas (uma por antibiótico), 771.586 delas com suspeita.
4. **Cruzamento com o SOFA.** Para cada suspeita com `stay_id`, procura as horas com `sofa_24hours` ≥ 2 cujo fim cai na janela de 48h antes a 24h depois.
5. **Uma linha por estadia.** Fica a combinação da **suspeita mais antiga** com a **primeira hora** de SOFA ≥ 2 na janela. A tabela guarda só o **primeiro episódio**.

### 3.4. O que a tabela mostra sobre a coorte

**Do total de estadias à sepse:**

| Etapa | Estadias | % do total |
|---|---:|---:|
| Estadias de UTI | 94.458 | 100% |
| Com suspeita de infecção (antibiótico iniciado na UTI + cultura) | 53.297 | 56,4% |
| **Com Sepsis-3** (suspeita + SOFA ≥ 2 na janela) | **41.296** | **43,7%** |

77,5% das estadias com suspeita atendem Sepsis-3; as 12.001 restantes tiveram suspeita, mas SOFA < 2. São 31.911 pacientes distintos.

**Perfil:**

| | Sem sepse | Sepsis-3 |
|---|---:|---:|
| Estadias | 53.162 | 41.296 |
| Idade mediana | 65 anos | 68 anos |
| Tempo mediano de UTI | 1,5 dia | 3,0 dias |
| **Mortalidade hospitalar** | **7,3%** | **18,1%** |

A mortalidade é 2,5 vezes maior com sepse, mas bem abaixo dos 30% a 40% citados na literatura: a definição inclui muitos casos leves (seção 3.5).

**Por tipo de UTI:**

| UTI de entrada | Estadias | % com Sepsis-3 |
|---|---:|---:|
| Clínica (MICU) | 20.703 | 54,9% |
| Clínica/cirúrgica (MICU/SICU) | 15.449 | 49,8% |
| **Cardiovascular (CVICU)** | 14.771 | **46,5%** |
| Cirúrgica (SICU) | 13.009 | 40,8% |
| Trauma (TSICU) | 10.474 | 39,0% |
| Neurocirúrgica (Neuro SICU) | 1.751 | 36,3% |
| Coronariana (CCU) | 10.775 | 35,1% |
| Neurológicas intermediárias | 7.197 | ~19% |

A UTI cardiovascular, que recebe principalmente **cirurgia cardíaca**, aparece quase no nível da clínica. A seção 3.5 explica por quê.

**O SOFA no momento do critério:** mediana **3** (intervalo interquartil de 2 a 4); **36,6%** das estadias entram com o mínimo, 2 pontos. Os sistemas que mais pontuam são o cardiovascular (64,1%), o renal (40,1%) e a coagulação (32,3%), seguidos do neurológico (28,8%), respiratório (27,2%) e hepático (15,1%). Em 23,5% das estadias, **um único sistema** pontua.

**A ordem dos acontecimentos:**

| Aspecto | Resultado |
|---|---|
| Cultura colhida **antes** do antibiótico | 86,7% |
| Tempo mediano da cultura até o antibiótico | 9,5 h |
| SOFA ≥ 2 (`sofa_time`) **antes** da suspeita | 19,4% |
| Suspeita de infecção **antes da entrada na UTI** | 55,8% |
| Antibiótico iniciado antes da UTI | 0% (por construção) |

**Culturas e antibióticos:** as culturas associadas à suspeita são hemocultura (48,4%), **rastreamento de MRSA (21,6%)**, urina (17,8%), escarro (3,0%) e swabs (2,9%); só **17,1%** foram positivas, o que é esperado para infecção *suspeita*. Os antibióticos mais frequentes, somando as grafias do nome no banco, são vancomicina (24,3%), **cefazolina (14,9%)**, piperacilina-tazobactam (10,6%), ceftriaxona (10,4%) e cefepime (10,1%).

**Sepse clínica × códigos CID:** só **32,2%** das estadias com Sepsis-3 têm algum código CID de sepse (CID-9 038, 995.91, 995.92, 785.52; CID-10 A40, A41, R65.2). A codificação administrativa subestima muito a sepse, o que justifica a definição clínica.

### 3.5. Limitações da tabela

1. **Uma definição sensível.** Quase 44% das estadias atendem Sepsis-3, por três escolhas: SOFA basal assumido como zero (doentes crônicos pontuam sem piora aguda), limiar baixo (36,6% entram com 2 pontos, e uma PAM < 70 já vale 1) e qualquer antibiótico com qualquer cultura caracterizando suspeita.
2. **Profilaxia cirúrgica e culturas de rastreamento.** Dois procedimentos de **rotina**, sem relação com infecção, geram "suspeita de infecção": a **cefazolina**, antibiótico padrão de profilaxia cirúrgica, e o **rastreamento de MRSA**, swab colhido na admissão de muitas UTIs. Um paciente recém-operado, ventilado e com vasopressor, que recebe cefazolina e tem o swab colhido, atende Sepsis-3 **sem ter infecção**:

   | UTI de entrada | Estadias com Sepsis-3 | Suspeita por **cefazolina** | Suspeita por **cultura de rastreamento** | t₀ nas primeiras 6h |
   |---|---:|---:|---:|---:|
   | **Cardiovascular (CVICU)** | 6.866 | **55,4%** | **59,3%** | 91,5% |
   | Cirúrgica (SICU) | 5.308 | 14,4% | 25,6% | 89,7% |
   | Clínica (MICU) | 11.362 | 0,9% | 11,3% | 95,7% |

   Na coorte inteira, **28,6%** das estadias com Sepsis-3 têm a suspeita caracterizada por cefazolina ou por cultura de rastreamento; na UTI cardiovascular, é a maioria.
3. **Só antibióticos iniciados na UTI.** Quem começou o antibiótico antes da UTI e não recebeu nova prescrição nela não aparece: é uma fonte de **falsos negativos**.
4. **Só dentro da UTI, só o primeiro episódio.** Sepses na enfermaria que não levaram à UTI não aparecem, e uma segunda sepse na mesma estadia não é registrada.
5. **O `sofa_time` depende da suspeita.** É a primeira hora com SOFA ≥ 2 **dentro da janela** ao redor da suspeita, não a primeira da estadia ([documento 02](02_exploracao_das_tabelas.md), seções 4.3 e 6.8).
6. **Componentes ausentes do SOFA valem zero**, o que pode atrasar o critério ou impedir que ele seja atingido por falta de exames.
7. **Prescrição não é administração.** O efeito no t₀ é pequeno, porque a suspeita é marcada pela cultura em 86,7% dos casos.

## 4. As variáveis alvo

### 4.1. Visão geral

O projeto tem **dois alvos**, em **modelos separados**:

| | Alvo 1: sepse | Alvo 2: choque séptico |
|---|---|---|
| **Definição clínica** | Infecção + disfunção orgânica (SOFA ≥ 2) | Sepse + vasopressor para manter PAM ≥ 65 mmHg + lactato > 2 mmol/L, apesar de reposição volêmica adequada |
| **Fonte nos dados** | Tabela `sepsis3` (pronta) | **Não existe pronta**: precisa ser derivada |
| **Tempo zero (t₀)** | O primeiro entre `suspected_infection_time` e `sofa_time` | O momento em que vasopressor e lactato > 2 estão presentes ao mesmo tempo |
| **Estadias com o evento** | 41.296 (43,7% das estadias) | ~9.662 (23,4% das sepses; estimativa exploratória) |
| **Mortalidade hospitalar** | 18,1% | 31,1% |
| **Utilizáveis** (janela de 12h + horizonte de 6h dentro da UTI) | 2.316 | ~1.416 |

Em ambos, o rótulo de cada exemplo é **binário**: **1** se o evento acontece **dentro do horizonte** (4, 6 ou 12 horas depois do momento da predição), **0** caso contrário. Os exemplos são montados das duas formas descritas no [documento 02](02_exploracao_das_tabelas.md), seção 4.11: **um por estadia** e **janelas deslizantes hora a hora**.

### 4.2. Alvo 1: sepse

#### Definição operacional
- **Evento:** a estadia está na `sepsis3`.
- **t₀:** o **primeiro** entre `suspected_infection_time` e `sofa_time`, que é quando os critérios de sepse começam a ser preenchidos. Na coorte, a suspeita vem primeiro em 80,6% das estadias.
- **Positivos:** estadias da `sepsis3` com o t₀ **depois** de *janela + horizonte* horas de UTI, para que haja uma janela de observação completa dentro da UTI antes do evento.
- **Negativos:** estadias que não estão na `sepsis3`.

#### Por que o t₀ é o primeiro dos dois critérios

Todas as estadias da `sepsis3` cumprem os dois critérios. O t₀ não decide **se** houve sepse, só **a partir de quando** ela é contada. Com o primeiro dos dois, a sepse é datada no primeiro sinal, quase sempre a coleta da cultura, antes de a confirmação existir. A escolha tem dois argumentos:

- **É conservadora para a predição.** A janela de observação termina antes de qualquer um dos dois critérios aparecer. Com um t₀ mais tardio, a janela poderia conter o primeiro critério, e o modelo aprenderia a reconhecer uma sepse que já está começando, e não a antecipá-la.
- **É clinicamente defensável.** O momento em que o médico pede a cultura é quando ele **passou a desconfiar** de infecção. Prever antes disso é o que um alerta precoce deveria fazer.

O ponto fraco não é o t₀; é a **suspeita frouxa** que ele herda da mimic-code:

- **qualquer** cultura vale, inclusive o swab de MRSA colhido por rotina na admissão (ponderação S2);
- a cefazolina da profilaxia cirúrgica vale como antibiótico (ponderação S2);
- o SOFA basal é assumido como zero (ponderação S3).

**Quanto a escolha custa.** As outras definições dariam mais positivos, mas a conclusão de que a maioria das sepses se define logo no começo da UTI vale em todas (consulta na seção 6):

| Definição do t₀ | Positivos (t₀ ≥ 18h de UTI) | % das sepses com t₀ antes da UTI ou nas primeiras 6h |
|---|---:|---:|
| **O primeiro dos dois** (adotada) | **2.316** | **91,8** |
| Só a suspeita (`suspected_infection_time`) | 3.810 | 86,6 |
| Só o `sofa_time` | 3.062 | 77,6 |
| O último dos dois | 4.556 | 72,4 |

- A definição adotada é a que **menos aproveita** as sepses: as outras dariam de 32% a 97% mais positivos. É o custo de a janela de observação nunca conter um dos critérios.
- Mesmo na definição mais tardia, **72,4%** das sepses estão completas antes da UTI ou nas primeiras 6h. Exigindo também o antibiótico já prescrito, são 50,3%.
- **"Antes da UTI" depende de onde cada critério é registrado.** A cultura vem da `microbiologyevents`, que cobre o hospital todo; o antibiótico só conta se foi prescrito na UTI; o SOFA usa sobretudo dados da UTI. Por isso o t₀ antes da entrada é quase sempre a cultura, e só **0,6%** das sepses têm os dois critérios antes da entrada.

#### Quantos positivos sobram

Com janela de observação de 12h, o t₀ precisa estar a pelo menos *12h + horizonte* da entrada na UTI:

| Horizonte | t₀ mínimo | Estadias positivas (um exemplo por estadia) |
|---:|---:|---:|
| 4 h | 16 h | 2.422 |
| 6 h | 18 h | 2.316 |
| 12 h | 24 h | 2.016 |

São **só ~5% das 41.296 sepses**. O motivo é a ponderação S1, a seguir.

#### Ponderações

**S1. A sepse costuma começar antes ou logo no início da UTI.** Em **56,0%** das estadias com sepse, o t₀ (o **primeiro** critério) é **antes** da entrada na UTI; em **35,8%**, nas primeiras 6h. Isso acontece porque a suspeita costuma ser marcada por uma cultura colhida no pronto-socorro ou na enfermaria. Exigindo os dois critérios, a proporção nas primeiras 6h cai de 92% para 72%, mas continua sendo a maioria (veja "Quanto a escolha custa", acima). Para esses casos, não há histórico **dentro da UTI** antes do evento.
- *Opções:* (a) **excluir** esses casos e aceitar uma coorte de positivos bem menor; (b) **usar dados de antes da UTI**, que a MIMIC-IV tem para exames, mas não para sinais vitais de alta frequência; (c) **mudar a pergunta** para quem já está na UTI, por exemplo prever o **choque séptico** em pacientes com sepse (seção 4.3).
- *Impacto:* é a decisão que mais muda o tamanho da coorte e o tipo de paciente estudado. Na opção (a), a coorte passa a representar sepses que surgem **durante** a UTI, um grupo diferente (em geral infecções adquiridas na própria UTI).

**S2. Profilaxia cirúrgica e culturas de rastreamento.** **28,6%** das sepses são caracterizadas por cefazolina ou por cultura de rastreamento, e na UTI cardiovascular isso é a maioria (seção 3.5). Parte relevante dos positivos provavelmente **não é sepse**.
- *Opções:* (a) **recalcular a suspeita** sem a cefazolina e sem as culturas de rastreamento; (b) **excluir ou analisar à parte** o pós-operatório (por exemplo, a UTI cardiovascular); (c) manter a definição original e fazer uma **análise de sensibilidade** com a mais restrita.
- *Impacto:* rótulos errados ensinam o modelo a reconhecer **pós-operatório**, e não sepse.
- *Decisão:* uma variante da opção (a). A suspeita foi recalculada no estilo do PhysioNet 2019, exigindo antibiótico intravenoso mantido por 72h e hemocultura, em vez de filtrar a cefazolina e o rastreamento pelo nome. A definição original fica como análise de sensibilidade ([documento 04](04_coortes_e_rotulos.md), seção 6.5).

**S3. Uma definição sensível.** SOFA basal zero, limiar de 2 pontos e qualquer antibiótico com qualquer cultura. A prevalência de 44% e a mortalidade de 18,1% (contra 30% a 40% na literatura) mostram que muitos casos são leves.
- *Opções:* manter o critério do consenso (a escolha mais defensável) e **discutir a limitação**; opcionalmente, analisar um subgrupo mais grave (por exemplo, SOFA ≥ 3 ou dois sistemas).

**S4. Os negativos não são homogêneos.** As estadias fora da `sepsis3` incluem **12.001** com suspeita de infecção, mas SOFA < 2, e **41.161** sem nenhuma suspeita na UTI.
- *Opções:* tratar todos como negativos (o padrão), ou **avaliar à parte** o grupo com suspeita sem disfunção, que é o mais difícil de separar dos positivos, e onde o modelo mostra se realmente reconhece a disfunção orgânica.

**S5. Só o primeiro episódio e só antibióticos iniciados na UTI.** Sepses posteriores na mesma estadia não são registradas; quem não recebeu nova prescrição na UTI não é identificado.
- *Consequência:* alguns negativos são, na verdade, sepses não detectadas (falsos negativos no rótulo). Nas janelas deslizantes, a estadia **para de gerar exemplos no primeiro t₀**, então os episódios seguintes não entram de qualquer forma.

**S6. O t₀ depende de como o SOFA e a suspeita são medidos.** O `sofa_time` só considera a janela ao redor da suspeita, e componentes do SOFA sem exame valem zero. O t₀ pode ficar **atrasado** em relação ao início real da disfunção.
- *Consequência:* parte da "predição antecipada" pode ser, na prática, o reconhecimento de uma disfunção que já existia. Isso precisa ser discutido ao interpretar a antecedência dos alertas.

**S7. O que não pode virar atributo.** Tudo o que **define** a sepse: antibióticos, culturas, a `suspicion_of_infection` e as colunas da própria `sepsis3` ([documento 02](02_exploracao_das_tabelas.md), seção 6.3). O SOFA **dentro da janela de observação** pode ser usado, porque é passado.

### 4.3. Alvo 2: choque séptico

#### Definição clínica
Sepse + **vasopressor** para manter a PAM ≥ 65 mmHg + **lactato > 2 mmol/L**, apesar de **reposição volêmica adequada**, presentes ao mesmo tempo (seção 2.3).

#### Operacionalização proposta (exploratória)
A mimic-code não tem tabela de choque séptico. Uma primeira versão, usada para estimar o tamanho da coorte:
- **sepse:** a estadia está na `sepsis3`;
- **vasopressor:** algum período na `norepinephrine_equivalent_dose`;
- **lactato > 2 mmol/L:** uma medição na `bg`;
- **simultaneidade:** o lactato > 2 e um período de vasopressor com **até 6h** de diferença, entre **24h antes e 72h depois** do t₀ da sepse, dentro da UTI;
- **t₀ do choque:** o **mais tardio** entre a medição do lactato e o início do vasopressor, ou seja, o momento em que os dois critérios passam a estar presentes.

A reposição volêmica **não** foi operacionalizada (ponderação C1).

#### O que a estimativa mostra

| | Estadias | Mortalidade hospitalar |
|---|---:|---:|
| Sem sepse | 53.162 | 7,3% |
| Sepse sem choque | 31.634 | 14,1% |
| **Choque séptico** | **9.662** | **31,1%** |

- O choque aparece em **23,4%** das sepses (10,2% de todas as estadias).
- A mortalidade é mais que o dobro da sepse sem choque, o que dá **validade** à definição, mas ainda abaixo dos > 40% relatados no consenso.
- O t₀ do choque vem, na mediana, **6,3h depois** do t₀ da sepse; mas **65,6%** dos choques começam nas primeiras 6h de UTI.
- Com janela de 12h, sobram **1.538** (horizonte de 4h), **1.416** (6h) e **1.090** (12h) estadias positivas.
- **36,2%** dos choques são da **UTI cardiovascular** (ponderação C2).

#### Ponderações

**C1. A reposição volêmica não é verificada.** O critério "apesar de reposição volêmica adequada" é difícil de operacionalizar: não há um volume universal (as diretrizes citam 30 mL/kg de cristaloide nas primeiras horas), e a MIMIC só registra os fluidos dados na UTI (`inputevents`), não os do pronto-socorro.
- *Opções:* (a) omitir o critério, como a maioria dos estudos retrospectivos, e **declarar a limitação**; (b) exigir um volume mínimo de fluidos na `inputevents` antes do vasopressor, sabendo que isso perde os pacientes ressuscitados antes da UTI.

**C2. Vasopressor e lactato alto por outras causas.** No pós-operatório de cirurgia cardíaca, a **vasoplegia** (perda do tônus vascular depois da circulação extracorpórea) exige vasopressor, e o lactato costuma subir pela própria cirurgia. Somado à falsa suspeita de infecção (S2), isso cria "choques sépticos" sem infecção: **36,2%** dos choques estimados vêm da UTI cardiovascular.
- *Opções:* as mesmas de S2. A decisão deve ser **coerente** entre os dois alvos.

**C3. O lactato é esparso.** Só **51,6%** das estadias têm alguma medição de lactato na UTI, e o intervalo mediano entre medições é de ~5h. Sem lactato, não há como atender o critério.
- *Consequência:* há **choques não detectados** entre os negativos, e o t₀ do choque fica preso ao horário em que o lactato foi pedido. Uma alternativa, usada em alguns estudos, é uma definição **sem lactato** (sepse + vasopressor), a ser testada como análise de sensibilidade.

**C4. A população do modelo.** Há duas perguntas possíveis:
- (a) **entre todos os pacientes de UTI:** "este paciente vai entrar em choque séptico?". Os negativos incluem quem nem tem sepse;
- (b) **entre os pacientes com sepse:** "este paciente com sepse vai evoluir para choque?". Os negativos são as **sepses sem choque**.
- *Recomendação inicial:* **(b)**. É a pergunta clinicamente mais útil (a piora de quem já está em tratamento), conversa com a "evolução combinada de sepse e choque séptico" do relatório parcial e contorna parte do problema S1: o modelo começa a avaliar o paciente **a partir do t₀ da sepse**, já dentro da UTI.

**C5. O que não pode virar atributo.** No modelo de choque, **vasopressores e lactato fazem parte da definição** e não podem entrar como atributos, ao contrário do modelo de sepse, em que o lactato é um bom preditor. A PAM pode ser usada: a hipotensão é o que leva ao vasopressor, mas não é critério do rótulo. Os cuidados de vazamento precisam ser pensados **por modelo**.

**C6. Parâmetros a justificar.** A tolerância de 6h entre lactato e vasopressor e a janela de 24h antes a 72h depois do t₀ da sepse são escolhas exploratórias. A versão final deve **justificar** esses valores (idealmente com base na literatura) e testar se os resultados mudam com valores diferentes.

### 4.4. O rótulo nas duas formas de montar os exemplos

| | Um exemplo por estadia | Janelas deslizantes |
|---|---|---|
| **Positivo** | Estadia com o evento; janela terminando um horizonte antes do t₀ | Janela cujo momento da predição está a até um horizonte antes do t₀ |
| **Negativo** | Estadia sem o evento; janela num momento de referência escolhido | Todas as outras janelas |
| **Depois do evento** | — | A estadia para de gerar janelas |
| **Sepse** | ~2,3 mil positivos e ~45 mil negativos (horizonte de 6h) | ~15 mil janelas positivas em ~2,27 milhões |
| **Choque (entre as sepses)** | ~1,4 mil positivos; negativos = sepses sem choque | As janelas começam no t₀ da sepse |

### 4.5. Quadro de decisões

| # | Decisão | Opções | Recomendação inicial |
|---|---|---|---|
| 1 | t₀ da sepse | Suspeita; `sofa_time`; o primeiro dos dois | **O primeiro dos dois** |
| 2 | Sepses que começam antes ou no início da UTI (S1) | Excluir; usar dados pré-UTI; mudar a pergunta | Excluir no modelo de sepse e **priorizar o modelo de choque entre as sepses**, que não depende disso |
| 3 | Profilaxia e rastreamento (S2, C2) | Recalcular a suspeita sem eles; excluir o pós-operatório; análise de sensibilidade | **Recalcular a suspeita** sem cefazolina e sem culturas de rastreamento, com a definição original como análise de sensibilidade. **Adotada** no estilo do PhysioNet 2019: antibiótico IV por 72h e hemocultura (documento 04, seção 6.5) |
| 4 | Negativos com suspeita sem disfunção (S4) | Juntos com os demais; avaliar à parte | Juntos no treino; **avaliar à parte** no teste |
| 5 | Reposição volêmica (C1) | Omitir; exigir volume mínimo | **Omitir** e declarar a limitação |
| 6 | Lactato no choque (C3) | Exigir; análise sem lactato | **Exigir**, com a versão sem lactato como sensibilidade |
| 7 | População do modelo de choque (C4) | Toda a UTI; só as sepses | **Só as sepses** |
| 8 | Escores de referência (seção 2.9) | Primeiras 24h; no momento da predição | **No momento da predição** (SOFA, qSOFA); SAPS-II só para predições depois de 24h, ou recalculado na janela |

## 5. Resumo

- **Escores clínicos:** o **SOFA** mede a disfunção de seis órgãos e define a sepse; o **qSOFA** é uma triagem sem exames, e precisa ser calculado; o **SIRS** é a definição antiga e pouco específica (78,5% das estadias sem sepse têm SIRS ≥ 2); o **SAPS-II** mede a gravidade geral pelas primeiras 24h. Para comparar com os modelos, os escores precisam ser avaliados **no momento da predição**.
- **A `sepsis3`** cruza a suspeita de infecção (antibiótico + cultura) com o SOFA ≥ 2 entre 48h antes e 24h depois da suspeita. São **41.296 estadias (43,7%)**, com mortalidade de 18,1%.
- **Alvo 1, sepse:** t₀ é o primeiro entre a suspeita e o SOFA ≥ 2. Em **92%** das estadias, esse primeiro critério aparece antes da UTI ou nas primeiras 6h (72% com os dois critérios), e só ~2,3 mil têm histórico suficiente para uma janela de 12h + 6h. **28,6%** das sepses vêm de profilaxia cirúrgica ou de culturas de rastreamento.
- **Alvo 2, choque séptico:** não existe pronto. A estimativa exploratória (sepse + vasopressor + lactato > 2) encontra **~9,7 mil estadias**, com mortalidade de 31,1%. A recomendação é prever o choque **entre os pacientes com sepse**, com vasopressores e lactato fora dos atributos.

## 6. Consultas úteis

```sql
-- Estadias com sepse, com o t0 (o primeiro entre suspeita e SOFA >= 2) em horas desde a entrada na UTI
SELECT s.stay_id,
       LEAST(s.suspected_infection_time, s.sofa_time) AS t0,
       extract(epoch FROM LEAST(s.suspected_infection_time, s.sofa_time) - i.intime) / 3600 AS t0_horas
FROM mimiciv_derived.sepsis3 s
JOIN mimiciv_icu.icustays i USING (stay_id);

-- Sensibilidade do t0: positivos com t0 >= 18h de UTI e % de sepses com t0 antes de 6h de UTI, em cada definição
WITH s AS (
    SELECT extract(epoch FROM s.suspected_infection_time - i.intime) / 3600 AS suspeita_h,
           extract(epoch FROM s.sofa_time - i.intime) / 3600 AS sofa_h
    FROM mimiciv_derived.sepsis3 s
    JOIN mimiciv_icu.icustays i USING (stay_id)
)
SELECT count(*) FILTER (WHERE LEAST(suspeita_h, sofa_h) >= 18)    AS primeiro_dos_dois,
       count(*) FILTER (WHERE sofa_h >= 18)                        AS so_sofa_time,
       count(*) FILTER (WHERE suspeita_h >= 18)                    AS so_suspeita,
       count(*) FILTER (WHERE GREATEST(suspeita_h, sofa_h) >= 18) AS ultimo_dos_dois,
       round(100 * avg((LEAST(suspeita_h, sofa_h) < 6)::int), 1)    AS pct_primeiro_antes_de_6h,
       round(100 * avg((GREATEST(suspeita_h, sofa_h) < 6)::int), 1) AS pct_os_dois_antes_de_6h
FROM s;

-- Amostra de cultura e antibiótico que caracterizaram a suspeita de cada estadia
SELECT DISTINCT ON (s.stay_id) s.stay_id, soi.specimen, soi.antibiotic, soi.positive_culture
FROM mimiciv_derived.sepsis3 s
JOIN mimiciv_derived.suspicion_of_infection soi
  ON soi.stay_id = s.stay_id
 AND soi.antibiotic_time = s.antibiotic_time
 AND soi.suspected_infection_time = s.suspected_infection_time
ORDER BY s.stay_id, soi.positive_culture DESC;

-- Estimativa exploratória do choque séptico: sepse + vasopressor + lactato > 2 com até 6h de diferença
WITH s AS (
    SELECT s.stay_id, i.subject_id, i.intime, i.outtime,
           LEAST(s.suspected_infection_time, s.sofa_time) AS t0
    FROM mimiciv_derived.sepsis3 s JOIN mimiciv_icu.icustays i USING (stay_id)
), lactato AS (
    SELECT s.stay_id, b.charttime
    FROM s JOIN mimiciv_derived.bg b
      ON b.subject_id = s.subject_id AND b.lactate > 2
     AND b.charttime BETWEEN GREATEST(s.intime, s.t0 - INTERVAL '24 hours')
                         AND LEAST(s.outtime, s.t0 + INTERVAL '72 hours')
), candidatos AS (
    SELECT l.stay_id, l.charttime, min(n.starttime) AS inicio_vasopressor
    FROM lactato l
    JOIN mimiciv_derived.norepinephrine_equivalent_dose n
      ON n.stay_id = l.stay_id
     AND n.starttime <= l.charttime + INTERVAL '6 hours'
     AND n.endtime >= l.charttime - INTERVAL '6 hours'
    GROUP BY l.stay_id, l.charttime
)
SELECT stay_id, min(GREATEST(charttime, inicio_vasopressor)) AS t0_choque
FROM candidatos
GROUP BY stay_id;
```

## Referências citadas
- Bone, R. C. et al. (1992). Definitions for sepsis and organ failure and guidelines for the use of innovative therapies in sepsis. The ACCP/SCCM Consensus Conference Committee. *Chest*, 101(6):1644–1655.
- Johnson, A. E. W., Kramer, A. A., Clifford, G. D. (2013). A new severity of illness scale using a subset of Acute Physiology And Chronic Health Evaluation data elements shows comparable predictive accuracy. *Critical Care Medicine*, 41(7):1711–1718.
- Johnson, A. E. W., Stone, D. J., Celi, L. A., Pollard, T. J. (2018). The MIMIC Code Repository: enabling reproducibility in critical care research. *Journal of the American Medical Informatics Association*, 25(1):32–39.
- Knaus, W. A. et al. (1991). The APACHE III prognostic system: risk prediction of hospital mortality for critically ill hospitalized adults. *Chest*, 100(6):1619–1636.
- Le Gall, J.-R., Lemeshow, S., Saulnier, F. (1993). A new Simplified Acute Physiology Score (SAPS II) based on a European/North American multicenter study. *JAMA*, 270(24):2957–2963.
- Le Gall, J.-R. et al. (1996). The Logistic Organ Dysfunction system: a new way to assess organ dysfunction in the intensive care unit. *JAMA*, 276(10):802–810.
- Seymour, C. W., Liu, V. X., Iwashyna, T. J. et al. (2016). Assessment of clinical criteria for sepsis: for the Third International Consensus Definitions for Sepsis and Septic Shock (Sepsis-3). *JAMA*, 315(8):762–774.
- Shankar-Hari, M. et al. (2016). Developing a new definition and assessing new clinical criteria for septic shock: for the Third International Consensus Definitions for Sepsis and Septic Shock (Sepsis-3). *JAMA*, 315(8):775–787.
- Singer, M. et al. (2016). The third international consensus definitions for sepsis and septic shock (Sepsis-3). *JAMA*, 315(8):801–810.
- Vincent, J.-L., Moreno, R., Takala, J. et al. (1996). The SOFA (Sepsis-related Organ Failure Assessment) score to describe organ dysfunction/failure. *Intensive Care Medicine*, 22(7):707–710.
