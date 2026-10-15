# Etapa 2: coortes e rótulos dos modelos de sepse e de choque séptico

> Continuação dos documentos [01](01_coleta_e_validacao_dos_dados.md), [02](02_exploracao_das_tabelas.md) e [03](03_variaveis_alvo_e_escores.md). Registra o que foi feito nos notebooks [`02_coorte_e_rotulos_sepse.ipynb`](../notebooks/02_coorte_e_rotulos_sepse.ipynb) e [`03_coorte_e_rotulos_choque.ipynb`](../notebooks/03_coorte_e_rotulos_choque.ipynb): **quais estadias entram** em cada modelo, **em que momento** cada uma é avaliada, **qual é o rótulo** e como os dados foram divididos em treino e teste. Também registra os resultados, os problemas encontrados e o que fica para as próximas etapas.
>
> Todos os números são **agregados** da MIMIC-IV v3.1 carregada no projeto, com janela de observação de 12h e horizonte de 6h. Nenhum registro individual é mostrado.
>
> **Situação dos números:** os notebooks rodaram três vezes. A primeira execução mostrou que o sorteio dos negativos deixava os dois grupos desbalanceados no tempo (seção 6.1). A segunda, com a **amostragem pelo conjunto de risco** e a divisão treino/teste corrigida (seção 6.4), ainda usava a `sepsis3` da mimic-code. A terceira usa a definição da sepse **no estilo do PhysioNet 2019** (decisão 3, seção 6.5). Os números das seções 3 a 5 são da **terceira execução**, a análise principal. Os da segunda, agora a análise de sensibilidade da definição da sepse, aparecem como comparação, indicados como "mimic-code".

## 1. Objetivo

O documento 03 definiu os dois alvos do projeto e deixou um quadro de decisões (seção 4.5). Esta etapa coloca essas decisões em prática e produz, para cada modelo, uma **tabela com uma linha por estadia**:

| Coluna | Pergunta que responde |
|---|---|
| Identificadores | Qual estadia, de qual paciente? |
| `t_pred` | **Quando** o modelo avalia o paciente? |
| `rotulo` | O evento acontece no horizonte de 6h depois do `t_pred` (1) ou não (0)? |
| `split` | A estadia é de **treino** ou de **teste**? |
| Marcações | A estadia tem alguma característica que ainda depende de decisão? |

Ainda **não há atributos nem modelos**. A tabela de cada coorte é a base dos próximos notebooks, que vão calcular os atributos da janela de observação de cada linha.

No pipeline do [documento 01](01_coleta_e_validacao_dos_dados.md) (seção 2), esta etapa conclui o **pré-processamento**: define a coorte, o tempo zero dos eventos e a variável alvo.

### 1.1. Uma mudança de foco: o choque séptico

O notebook 02 confirmou, com dados, a ponderação S1 do documento 03: **na maior parte das sepses, os critérios aparecem antes da UTI ou nas primeiras horas dela** (seção 3.2), nas duas definições da sepse. Para esses pacientes, não há histórico dentro da UTI antes do evento, e um modelo que prevê o **início da sepse** só serve para uma minoria.

A **piora** desses pacientes, a evolução para **choque séptico**, acontece dentro da UTI. Por isso, o projeto passa a ter o **modelo de choque séptico entre os pacientes com sepse** como modelo principal, conforme a recomendação das decisões 2 e 7 do documento 03. O modelo de sepse continua, como complementar.

## 2. O desenho comum aos dois notebooks

Os dois notebooks seguem o mesmo roteiro. Só mudam a população, o evento e as regras do momento da predição.

### 2.1. Um exemplo por estadia

Cada estadia gera **uma única linha** ([documento 02](02_exploracao_das_tabelas.md), seção 4.11, forma "a"). A janela de observação são as 12h antes do momento da predição (`t_pred`):

```
positivo:   entrada ──────[ janela 12h ]t_pred[ horizonte 6h ]t₀──────── saída    → rótulo 1
negativo:   entrada ──────[ janela 12h ]t_pred[ horizonte 6h ]─────────── saída    → rótulo 0
                                          ▲
                        o mesmo t_pred de um positivo (amostragem pelo conjunto de risco)
```

- **Positivos:** `t_pred = t₀ − 6h`, desde que a janela de 12h caiba **dentro da UTI**. Os eventos que começam cedo demais são **excluídos**, e não tratados como negativos: são eventos verdadeiros, e entrar com rótulo 0 ensinaria o modelo a errar.
- **Negativos:** não têm t₀, então o `t_pred` precisa ser escolhido, de modo que os dois grupos sejam avaliados em **horas parecidas da estadia** (o objetivo do pareamento pelo tempo de UTI do documento 02, mas com outro método de sorteio). Para cada positivo, são sorteadas até **10 estadias sem o evento que ainda estavam em risco** naquele momento, e cada uma recebe o mesmo `t_pred`. A primeira versão fazia o contrário, sorteando um `t_pred` para cada negativo, e não deu certo. A seção 6.1 explica as duas versões.

A forma das **janelas deslizantes** (documento 02, seção 4.11, forma "b") fica para depois. Ela reaproveita as mesmas coortes.

### 2.2. Parâmetros no topo

Todas as escolhas que podem mudar ficam na primeira célula: janela (`JANELA_H = 12`), horizonte (`HORIZONTE_H = 6`), semente dos sorteios (`SEMENTE = 42`), negativos por positivo (`K_NEGATIVOS = 10`) e, no notebook 03, os parâmetros da definição do choque. O nome do arquivo de saída inclui a definição da sepse, a janela e o horizonte (por exemplo, `coorte_choque_physionet_j12_h6.parquet`). Assim, cada experimento fica num arquivo próprio e um não sobrescreve o outro.

A semente fixa garante que o sorteio é **reprodutível**: rodar o notebook de novo gera exatamente a mesma coorte.

### 2.3. Decisões pendentes viram marcações, não filtros

Quando uma escolha ainda depende do orientador, a estadia **não é excluída**: ganha uma coluna de marcação (por exemplo, `suspeita_rotina`). As versões alternativas da coorte saem da mesma tabela, com um filtro, sem refazer nada.

### 2.4. Divisão treino/teste por paciente

A divisão é feita **uma vez só**, no fim de cada notebook, e salva junto com a coorte:

- **por paciente** (`subject_id`): todas as estadias de um paciente ficam do mesmo lado, para o modelo não acertar por reconhecer o paciente ([documento 02](02_exploracao_das_tabelas.md), seção 6.6);
- **estratificada:** a proporção de positivos fica parecida nos dois lados;
- **80/20:** o `StratifiedGroupKFold` do scikit-learn divide os pacientes em 5 partes, e a primeira vira o teste. Ele roda **sem** `shuffle`: na versão instalada (1.7.2), o `shuffle=True` desfaz a estratificação (seção 6.4). O sorteio é feito antes, dando a cada paciente um número aleatório que serve de grupo.

O **conjunto de teste fica guardado** até o fim da modelagem. Toda escolha de atributos, algoritmos e hiperparâmetros usa só o treino, com validação cruzada.

As divisões dos dois notebooks são **independentes**: os modelos são treinados e avaliados separadamente, então um paciente pode estar no treino de um e no teste do outro.

### 2.5. Conferências

Cada seção termina com um bloco **"O que conferir"**, com os números de referência dos documentos anteriores para comparação manual. No fim, uma célula verifica automaticamente as **regras do desenho**: uma linha por estadia, janela e horizonte dentro da UTI, nenhum paciente nos dois lados da divisão etc. Se alguma regra falhar, o notebook para. Nos dois notebooks, **todas as regras passaram**.

### 2.6. Código compartilhado

A conexão com o banco (a função `sql()` para consultas e a `executar()` para comandos como `CREATE TABLE`) e o estilo dos gráficos saíram do notebook 01 e foram para `src/`, para todos os notebooks usarem o mesmo código:

| Arquivo | Conteúdo |
|---|---|
| `src/db.py` | Conexão com o PostgreSQL (credenciais do `.env`) e a função `sql()`, que devolve um DataFrame |
| `src/graficos.py` | Cores e estilo do matplotlib |
| `src/amostragem.py` | A função `amostrar_conjunto_de_risco`, que sorteia os negativos (seção 6.1) |
| `src/sepse.py` | A função `criar_tabela_sepse`, que cria a tabela de sepse de cada definição no schema `tcc` do banco (seção 6.5) |

## 3. Modelo de sepse (notebook 02)

### 3.1. Coorte e rótulos

Para ter uma janela de 12h dentro da UTI e ainda 6h de antecedência, o t₀ da sepse precisa estar a pelo menos **18h** da entrada. O t₀ é o primeiro entre a suspeita de infecção e o SOFA ≥ 2 (decisão 1 do documento 03), na definição de sepse no estilo do PhysioNet 2019 (decisão 3, seção 6.5).

| Etapa | Estadias | mimic-code (sensibilidade) |
|---|---:|---:|
| Estadias de UTI na MIMIC-IV | 94.458 | 94.458 |
| Com 18 anos ou mais | 94.458 | 94.458 |
| Estadias com sepse | 25.188 | 41.296 |
| (−) Sepse com t₀ antes de 18h de UTI | −22.633 | −38.980 |
| (−) Sem sepse e com menos de 18h de UTI | −8.976 | −8.230 |
| **Elegíveis** | **62.849** | 47.248 |
| positivos (rótulo 1) | 2.555 | 2.316 |
| candidatos a negativo | 60.294 | 44.932 |
| (−) Candidatos não sorteados (até 10 negativos por positivo, seção 3.4) | −35.131 | −22.312 |
| **Coorte final** | **27.718** | 24.936 |
| positivos (rótulo 1) | 2.555 | 2.316 |
| negativos (rótulo 0) | 25.163 | 22.620 |

- O filtro de idade não tira ninguém, porque a MIMIC-IV só tem adultos. Ele aparece na tabela para o critério ficar explícito na metodologia.
- Só **10,1%** das 25.188 sepses entram na coorte (5,6% na mimic-code). O modelo passa a prever as **sepses que surgem durante a UTI**, um grupo diferente da sepse em geral (em boa parte, infecções adquiridas na própria UTI). Isso precisa estar claro no texto.
- Há **mais** positivos que na mimic-code, embora haja menos sepses. A suspeita passa a ser marcada pela hemocultura e pelo antibiótico IV mantido, que costumam vir depois das culturas de rotina da admissão, e o t₀ de parte das sepses fica mais tarde. Há também mais candidatos a negativo, porque as estadias que deixaram de ter sepse passam a ser candidatas.
- As contagens batem com os valores de referência calculados antes, com outra consulta (seção 6.5).
- Com até 10 negativos por positivo, os positivos são **9,2%** da coorte. Essa proporção é **definida pelo desenho**, não é a prevalência real (seção 6.1). Com classes desbalanceadas, a acurácia não serve como métrica, e a **AUPRC** é a principal, comparada com essa proporção.

### 3.2. As sepses que começam antes da UTI

O notebook 02 tem uma seção só sobre as sepses excluídas, para entender **quem são** esses pacientes.

**Um lembrete:** "sepse antes da UTI" não quer dizer que o paciente não foi para a UTI. A tabela de sepse só tem estadias de UTI. O que cai antes da entrada é o **t₀**, o primeiro dos critérios. O rótulo é calculado depois, com dados da própria UTI: o antibiótico, por exemplo, precisa ter sido prescrito na UTI.

**Quando a sepse começa:**

| t₀ em relação à entrada na UTI | Estadias | % | % na mimic-code |
|---|---:|---:|---:|
| Antes da entrada | 14.305 | 56,8 | 56,0 |
| 0 a 6h | 7.493 | 29,7 | 35,8 |
| 6 a 18h | 835 | 3,3 | 2,6 |
| **18h ou mais (coorte)** | **2.555** | **10,1** | 5,6 |

**O que aconteceu antes da entrada**, nas 14.305 estadias com t₀ antes da UTI:

| Componente da sepse antes da entrada | % das estadias |
|---|---:|
| Cultura colhida | 99,5 |
| Antibiótico prescrito | 0,0 |
| SOFA ≥ 2 | 1,6 |

O t₀ fica antes da UTI **por causa da cultura**, agora sempre uma hemocultura. O antibiótico nunca vem antes, porque só contam as prescrições iniciadas na UTI (documento 03, seção 3.3). Na mediana, a cultura foi colhida **4,5h antes** da entrada: é o paciente que passa pelo pronto-socorro, tem hemocultura colhida lá e sobe para a UTI, onde o antibiótico é prescrito.

**De onde vieram** (a última unidade da mesma internação antes da entrada na UTI, pela tabela `transfers`), em % de cada grupo:

| Unidade anterior | t₀ antes da entrada | 0 a 6h | 6 a 18h | 18h ou mais (coorte) |
|---|---:|---:|---:|---:|
| **Pronto-socorro** (`Emergency Department` e `Emergency Department Observation`) | **68,6** | 22,2 | 41,4 | 42,1 |
| Recuperação pós-anestésica (`PACU`) | 3,0 | 5,1 | 12,7 | 11,7 |
| Sala de espera de alta (`Discharge Lounge`) | 5,5 | 3,3 | 6,7 | 6,7 |
| Enfermarias clínicas (`Medicine`, `Med/Surg`) | 8,3 | 12,9 | 8,6 | 9,2 |
| Transplante | 3,2 | 4,1 | 2,6 | 3,1 |
| Outras | 11,0 | 18,6 | 16,0 | 15,2 |
| Sem registro antes da UTI | 0,5 | 33,8 | 11,9 | 12,0 |

A maioria das sepses com t₀ antes da entrada vem do **pronto-socorro**: o paciente **chega à UTI já com a suspeita de infecção**. No grupo de 0 a 6h, um terço não tem registro de unidade anterior, o que sugere admissão direta na UTI. Comparado com a mimic-code, a recuperação pós-anestésica pesa bem menos entre as sepses precoces (3,0% contra 9,4%): a profilaxia cirúrgica saiu pela definição.

**Em que estado chegaram:**

| Grupo | Estadias | SOFA mediano na 1ª hora de UTI | % com SOFA ≥ 2 na 1ª hora | Idade mediana | Mortalidade hospitalar |
|---|---:|---:|---:|---:|---:|
| t₀ antes da entrada | 14.305 | 2 | 54,1 | 68 | 22,3% |
| 0 a 6h | 7.493 | 2 | 56,9 | 66 | 29,3% |
| 6 a 18h | 835 | 1 | 30,9 | 64 | 24,4% |
| **18h ou mais (coorte)** | 2.555 | 1 | 40,5 | 66 | **27,2%** |

- **Mais da metade** das sepses precoces já tem SOFA ≥ 2 na primeira hora de UTI. Esse número é provavelmente **subestimado**: antes da UTI só há exames de laboratório, sem sinais vitais, e os componentes do SOFA sem medição valem zero.
- As sepses da coorte, que começam depois de 18h de UTI, têm mortalidade de **27,2%** (22,2% na mimic-code). A mortalidade é mais alta em todos os grupos que na mimic-code, porque os pós-operatórios sem infecção saíram.

**Conclusão da seção:** a maior parte das sepses **já chega à UTI** com a suspeita de infecção, e metade delas com SOFA ≥ 2 na primeira hora. Isso não quer dizer que chegam com a sepse completa: só **0,6%** têm os dois critérios antes da entrada, porque o antibiótico só conta se for prescrito na UTI. Mas, mesmo exigindo os dois critérios, **67,6%** das sepses estão completas antes da UTI ou nas primeiras 6h (72,4% na mimic-code; documento 03, seção 4.2). Para esses pacientes, há pouco ou nenhum histórico dentro da UTI antes do evento, e prever o início da sepse não faz sentido. É o argumento para o foco no choque séptico (seção 1.1).

### 3.3. Profilaxia cirúrgica e culturas de rastreamento

A suspeita de infecção pode vir de **rotina**, sem relação com infecção: a **cefazolina** da profilaxia cirúrgica e as **culturas de rastreamento** (`MRSA SCREEN` e `Staph aureus swab`), colhidas na admissão de muitas UTIs (documento 03, seção 3.5). A decisão 3 resolveu o problema pela definição da sepse (seção 6.5), e a marcação `suspeita_rotina` passou a ser uma conferência.

| Grupo | % com suspeita de rotina | % na mimic-code |
|---|---:|---:|
| Todas as sepses | **2,5** | 28,6 |
| Positivos da coorte | **3,2** | 12,4 |

A definição funcionou: a suspeita de rotina caiu de 28,6% para 2,5% das sepses. O rastreamento sumiu, porque só a hemocultura conta. O que sobra é cefazolina mantida por 72h ou mais, que é tratamento, e não profilaxia. Na UTI cardiovascular, onde a profilaxia era a maioria das suspeitas na mimic-code, só **5,4%** dos positivos da coorte têm suspeita por cefazolina (12,9% na mimic-code).

### 3.4. O momento da predição

Para cada positivo com `t_pred = h`, o notebook sorteia até 10 estadias sem sepse **em risco** em *h*: estadias que ainda estavam na UTI com o horizonte inteiro (`h + 6h ≤ saída`). Cada estadia sorteada recebe o mesmo `t_pred = h` (seção 6.1).

| Momento da predição (horas desde a entrada) | Negativos | Positivos |
|---|---:|---:|
| Percentil 25 | 29,8 | 30,2 |
| **Mediana** | **58,6** | **59,7** |
| Percentil 75 | 111,7 | 114,7 |
| Percentil 90 | 176,9 | 183,0 |

- As duas distribuições ficaram **praticamente iguais**: a distância **D** de Kolmogorov-Smirnov é **0,012** (0 = distribuições iguais; 0,021 na mimic-code).
- **2.491** dos 2.555 positivos receberam os 10 negativos. Os **64** restantes receberam menos (7 nenhum), todos com `t_pred` a partir de **124,3h**: há poucas estadias sem sepse tão longas. A pequena diferença entre as curvas fica restrita a essa cauda.
- Foram sorteados **25.163** dos 60.294 candidatos.
- O `t_pred` mediano é mais alto que na mimic-code (59,7h contra 46,3h), porque o t₀ de parte das sepses ficou mais tarde.

Na primeira execução, com o sorteio antigo e a mimic-code, a mediana dos negativos era **18,8h**, contra **46,3h** dos positivos.

### 3.5. Divisão e perfil

**Divisão:**

| | Estadias | Pacientes | Positivos | % de positivos | % das estadias |
|---|---:|---:|---:|---:|---:|
| Treino | 22.174 | 19.103 | 2.044 | 9,22 | 80,0 |
| Teste | 5.544 | 4.774 | 511 | 9,22 | 20,0 |

**Perfil:**

| | Negativos | Positivos | Positivos na mimic-code |
|---|---:|---:|---:|
| Estadias | 25.163 | 2.555 | 2.316 |
| Idade mediana | 67 | 66 | 67 |
| % masculino | 55,7 | 59,1 | 55,5 |
| Duração mediana da UTI | 3,3 dias | 13,8 dias | 10,9 dias |
| Mortalidade hospitalar | 7,6% | **27,2%** | 22,2% |

Os positivos são mais graves que a média das estadias de UTI. Os negativos são estadias que ficaram na UTI pelo menos até o `t_pred` + 6h, por isso têm duração mediana de 3,3 dias. A **duração da estadia** nunca pode virar atributo: só é conhecida na alta ([documento 02](02_exploracao_das_tabelas.md), seção 6.1). A mortalidade é descrição, também nunca atributo.

## 4. Modelo de choque séptico (notebook 03)

### 4.1. A pergunta

> **Este paciente com sepse vai evoluir para choque séptico nas próximas 6 horas?**

É a opção (b) da ponderação C4 do documento 03: a população são **só as estadias com sepse**, e os negativos são as **sepses sem choque**.

| | Modelo de sepse (notebook 02) | Modelo de choque (notebook 03) |
|---|---|---|
| **População** | Todas as estadias de UTI | Só as estadias com sepse |
| **Evento** | Sepse (tabela de `src/sepse.py`) | Derivado no notebook |
| **Negativos** | Estadias sem sepse | Sepses sem choque |
| **Momento da predição** | Depois de 12h de UTI | Depois de 12h de UTI **e depois do t₀ da sepse** (decisão 10) |
| **Marcações** | Suspeita de rotina (conferência) | Suspeita de rotina (conferência); vasopressor sem lactato medido (sensibilidade da decisão 6) |

### 4.2. A definição operacional do choque

A mimic-code não tem uma tabela de choque séptico. O notebook 03 usa a definição exploratória do documento 03 (seção 4.3), agora com os parâmetros configuráveis no topo:

| Critério do Sepsis-3 | Como foi identificado | Tabela |
|---|---|---|
| Sepse | A estadia está na tabela de sepse (definição `physionet`, seção 6.5) | `tcc.sepsis3_physionet` |
| Vasopressor para manter a PAM ≥ 65 mmHg | Algum período de vasopressor | `norepinephrine_equivalent_dose` |
| Lactato > 2 mmol/L | Uma medição de lactato acima de 2 (`LACTATO_MIN`) | `bg` |
| Apesar de reposição volêmica adequada | **Não verificado** (decisão 5) | — |

- **Simultaneidade:** o lactato alto e um período de vasopressor com até **6h** de diferença (`TOLERANCIA_H`).
- **Período de busca:** de **24h antes a 72h depois** do t₀ da sepse (`ANTES_SEPSE_H`, `DEPOIS_SEPSE_H`), só dentro da UTI.
- **t₀ do choque:** o **mais tardio** entre a medição do lactato e o início do vasopressor, ou seja, o momento em que os dois critérios passam a estar presentes. Se houver várias combinações, fica a mais cedo.

```
                 t₀ da sepse
                      │
   ◀──── 24h ──────── │ ──────────────── 72h ──────────────▶   (só dentro da UTI)
                      │
                      │      lactato > 2 ●
                      │       ├── até 6h ──┤
                      │             ▓▓▓▓▓▓▓▓▓▓▓▓ vasopressor
                      │             ▲
                      │       t₀ do choque (o mais tardio dos dois)
```

**Resultado:** **5.956 estadias com choque séptico**, **23,6%** das 25.188 sepses. Na mimic-code, eram 9.662 (23,4% das 41.296 sepses). A proporção quase não muda: a definição da sepse muda **quem tem sepse**, mas não a chance de evoluir para choque.

### 4.3. Quando o choque começa

| t₀ do choque em relação à entrada na UTI | Estadias | % | % na mimic-code |
|---|---:|---:|---:|
| Primeiras 6h | 3.412 | 57,3 | 65,6 |
| 6 a 18h | 1.267 | 21,3 | 19,7 |
| 18 a 72h | 1.067 | 17,9 | 13,3 |
| Mais de 72h | 210 | 3,5 | 1,3 |

O choque vem, na mediana, **7,0h depois do t₀ da sepse** (6,3h na mimic-code). Como a sepse, ele também costuma começar **cedo**: mais da metade nas primeiras 6h de UTI. Muitos pacientes **chegam em choque**. Mas a proporção de choques precoces caiu de 65,6% para 57,3%: parte deles era a vasoplegia do pós-operatório cardíaco, que saiu com a profilaxia.

### 4.4. Quem entra

**Positivos:** `t_pred = t₀ do choque − 6h`, desde que:
- a janela de 12h caiba dentro da UTI (`t_pred ≥ 12h`);
- o paciente **já tenha sepse** no momento da predição (`t_pred ≥ t₀ da sepse`, decisão 10). Senão, a pergunta "este paciente com sepse vai entrar em choque?" não faria sentido naquele momento.

**Negativos:** para cada positivo com `t_pred = h`, o notebook sorteia até 10 sepses sem choque **em risco** em *h*, e cada uma recebe o mesmo `t_pred` (seção 6.1). Uma sepse sem choque está em risco em *h* se *h* cai no seu intervalo válido:

```
entrada        max(12h, t₀ da sepse)                     min(saída, t₀ da sepse + 72h) − 6h
   │                   │◀──────── em risco neste trecho ─────▶│
```

O início segue as mesmas regras dos positivos. O fim garante que o horizonte termina **dentro da UTI** e **dentro do período em que o choque foi procurado**. Depois das 72h, a ausência de choque não foi verificada, então não dá para afirmar que o rótulo é 0.

| Etapa | Estadias | mimic-code (sensibilidade) |
|---|---:|---:|
| Estadias de UTI com sepse | 25.188 | 41.296 |
| Com 18 anos ou mais | 25.188 | 41.296 |
|     com choque séptico | 5.956 | 9.662 |
|     sem choque séptico | 19.232 | 31.634 |
| (−) Choque antes de 18h de UTI ou antes de 6h depois do t₀ da sepse | −4.832 | −8.351 |
| (−) Sepse sem choque com o intervalo válido vazio | −832 | −1.541 |
| (−) Sepse sem choque não sorteada (até 10 negativos por positivo) | −7.160 | −16.983 |
| **Coorte final** | **12.364** | 14.421 |
| positivos (rótulo 1) | 1.124 | 1.311 |
| negativos (rótulo 0) | 11.240 | 13.110 |

- **18,9%** dos choques entram na coorte (13,6% na mimic-code). Todos os 1.124 positivos receberam os 10 negativos, e os positivos são **9,1%** da coorte, uma proporção definida pelo desenho.
- O número de positivos bate com a estimativa feita antes da execução (seção 6.5).
- A coorte é **menor** que na mimic-code (12.364 contra 14.421 estadias): são 187 positivos a menos, e cada positivo traz 10 negativos.

### 4.5. O momento da predição

| | Negativos | Positivos |
|---|---:|---:|
| **Horas desde a entrada na UTI** (pareado) | | |
| Percentil 25 | 19,1 | 19,1 |
| Mediana | **32,7** | **32,7** |
| Percentil 75 | 54,7 | 54,7 |
| **Horas desde o t₀ da sepse** (não pareado) | | |
| Mínimo | 0,0 | 0,2 |
| Percentil 25 | 21,8 | 19,5 |
| Mediana | 33,7 | 31,5 |
| Percentil 75 | 49,6 | 46,7 |

- **Horas desde a entrada:** as distribuições são **iguais** (D = 0,000), porque todos os positivos receberam os 10 negativos.
- **Horas desde o t₀ da sepse:** não são pareadas, e a diferença aumentou um pouco em relação à mimic-code (D = **0,069**, contra 0,045). Na mediana, os negativos são avaliados **2,2h mais tarde** em relação à sepse. A diferença é pequena, mas é uma pista que o modelo poderia usar: "há quanto tempo o paciente tem sepse". Ela não entra como atributo, mas os atributos da janela mudam com o tempo desde a sepse (o tratamento já começou, por exemplo). Vale acompanhar no notebook 04; se pesar, uma alternativa é parear por essa medida.

Na primeira execução, com o sorteio antigo e a mimic-code, as medianas das horas desde a entrada eram **21,0h** nos negativos e **28,8h** nos positivos.

### 4.6. Marcações

| Grupo | % com suspeita de rotina | % com vasopressor no período de busca | % com lactato medido no período de busca |
|---|---:|---:|---:|
| Sepse sem choque (negativos) | 2,5 | 32,1 | 68,4 |
| Choque séptico (positivos) | 2,4 | 99,0 | 100,0 |

- **Suspeita de rotina:** quase sumiu (2,5% e 2,4%, contra 25,3% nas duas classes na mimic-code). A definição `physionet` tirou a profilaxia e o rastreamento.
- **Vasopressor:** quase todos os positivos têm vasopressor no período de busca, como esperado, porque ele faz parte da definição. O 1,0% restante tem o período de vasopressor começando logo depois do fim da busca, dentro da tolerância de 6h.
- **Vasopressor sem lactato alto:** **32,1%** dos negativos (3.611 estadias) receberam vasopressor no período de busca sem lactato alto associado (28,8% na mimic-code):

  | Negativos com vasopressor | Estadias | % dos negativos | Rótulo 0 |
  |---|---:|---:|---|
  | Com lactato medido (normal, ou alto longe do vasopressor) | 2.781 | 24,7 | **Correto** pelo Sepsis-3 |
  | **Nenhum lactato medido** (`vasopressor_sem_lactato_medido`) | **830** | **7,4** | **Incerto** |

  Só os 830 sem nenhum lactato medido podem ser **choque não detectado** (ponderação C3). Eles saem na análise de sensibilidade da decisão 6 (seção 6.2), que fica com **11.534 estadias**, os mesmos 1.124 positivos (9,7%).

**Por UTI de entrada**, entre os positivos:

| UTI de entrada | Positivos | % dos positivos da coorte | % de positivos nas estadias da UTI |
|---|---:|---:|---:|
| Clínica (MICU) | 410 | 36,5 | 10,1 |
| Clínica/cirúrgica (MICU/SICU) | 179 | 15,9 | 6,4 |
| Coronariana (CCU) | 161 | 14,3 | 14,1 |
| Cirúrgica (SICU) | 141 | 12,5 | 8,7 |
| **Cardiovascular (CVICU)** | 109 | **9,7** | **15,7** |
| Trauma (TSICU) | 95 | 8,5 | 8,0 |
| Neurológicas | 14 | 1,2 | 1,9 |

No documento 03, **36,2%** de todos os choques vinham da UTI cardiovascular. Na coorte da mimic-code, eram 17,8% dos positivos (234); na `physionet`, são **9,7%** (109). A UTI clínica passa a ser a mais importante. A UTI cardiovascular ainda tem a maior proporção de positivos entre as UTIs grandes (15,7%), seguida de perto pela coronariana (14,1%), mas pesa pouco no total. A ponderação C2 (vasoplegia depois da cirurgia cardíaca) fica menos relevante.

### 4.7. Divisão e perfil

**Divisão:**

| | Estadias | Pacientes | Positivos | % de positivos | % das estadias |
|---|---:|---:|---:|---:|---:|
| Treino | 9.891 | 8.593 | 899 | 9,09 | 80,0 |
| Teste | 2.473 | 2.158 | 225 | 9,10 | 20,0 |

**Perfil:**

| | Sepse sem choque | Choque séptico | Choque na mimic-code |
|---|---:|---:|---:|
| Estadias | 11.240 | 1.124 | 1.311 |
| Idade mediana | 67 | 66 | 67 |
| % masculino | 57,2 | 59,7 | 59,0 |
| Duração mediana da UTI | 4,6 dias | 7,6 dias | 6,7 dias |
| **Mortalidade hospitalar** | 19,2% | **56,2%** | 49,5% |

A mortalidade do choque na coorte (**56,2%**) é maior que a de todos os choques da definição (46,1%) e passa com folga dos **40%** do consenso Sepsis-3 [Singer et al. 2016]. Os choques que começam depois de 18h de UTI são os mais graves. Isso dá **validade clínica** à definição usada e à coorte. Nas sepses sem choque da coorte, a mortalidade é de 19,2% (15,4% na mimic-code).

## 5. As duas coortes lado a lado

| | Sepse | Choque séptico |
|---|---:|---:|
| População | Estadias de UTI | Estadias com sepse |
| Estadias com o evento | 25.188 | 5.956 |
| Eventos aproveitados | 2.555 (10,1%) | 1.124 (18,9%) |
| Negativos por positivo | até 10 | até 10 |
| Coorte final | 27.718 | 12.364 |
| % de positivos (pelo desenho) | 9,2 | 9,1 |
| Positivos no treino / no teste | 2.044 / 511 | 899 / 225 |
| D de Kolmogorov-Smirnov do `t_pred` | 0,012 | 0,000 |
| `t_pred` mediano dos positivos | 59,7h | 32,7h |
| Mortalidade dos positivos | 27,2% | 56,2% |
| Arquivo | `coorte_sepse_physionet_j12_h6.parquet` | `coorte_choque_physionet_j12_h6.parquet` |

Com **225 positivos no teste**, o modelo de choque vai ter **intervalos de confiança largos** nas métricas. Vale estimá-los por *bootstrap* na avaliação, e não reportar só o valor pontual.

## 6. Problemas encontrados

### 6.1. O pareamento do momento da predição (resolvido)

**O problema.** Na primeira execução, o sorteio deveria deixar a distribuição do `t_pred` igual nos dois grupos. No modelo de sepse, a mediana ficou em **18,8h nos negativos e 46,3h nos positivos**. No de choque, em 21,0h e 28,8h.

**A causa.** O primeiro sorteio escolhia, para cada negativo, um dos `t_pred` dos positivos **que coubesse na estadia**. Os valores altos só cabem em estadias longas, e as estadias sem sepse são **curtas**: duração mediana de 1,8 dia (~43h). Com o horizonte de 6h, o maior `t_pred` possível para a metade dos negativos fica abaixo de 37h, menos que o `t_pred` mediano dos positivos. O sorteio respeita a restrição, mas a distribuição dos negativos fica cortada nos valores altos.

**Por que importa.** O tempo desde a entrada não vai entrar como atributo, mas os atributos da janela **mudam ao longo da estadia**. As primeiras horas de UTI têm recuperação pós-operatória, sedação, mais exames colhidos e sinais vitais instáveis. Se os negativos são avaliados sobretudo no começo e os positivos mais tarde, o modelo pode aprender a reconhecer **"começo × meio da estadia"**, e não a sepse ou o choque. É o viés que o documento 02 (seção 4.11) já apontava.

**As opções consideradas:**

| Opção | Como funciona | Vantagens | Desvantagens |
|---|---|---|---|
| **(a) Amostragem pelo conjunto de risco** | Inverte o sorteio: para cada positivo com `t_pred = h`, sorteia *k* negativos entre as estadias **em risco** em *h* (ainda na UTI, sem o evento, com o horizonte inteiro) | Distribuição igual **por construção**; é o desenho clássico de caso-controle aninhado [Lubin e Gail 1984] | O número de negativos passa a ser até *k* × positivos, e os candidatos não sorteados ficam de fora |
| (b) Pesos | Mantém o sorteio antigo e dá **pesos** aos negativos no treino, para a distribuição ponderada igualar a dos positivos | Não muda a coorte | Pesos muito grandes nas horas altas, com poucos negativos; complica a avaliação |
| (c) Restringir a faixa | Usa só `t_pred` numa faixa em que os dois grupos têm dados (por exemplo, até 72h) | Simples | Perde parte dos positivos, que já são poucos |
| (d) Janelas deslizantes | Todas as horas de todas as estadias entram | Resolve o problema por construção | É a segunda forma de montar os exemplos, mais cara; não substitui a forma por estadia |

**A solução adotada: (a), nos dois notebooks.** Para cada positivo, com `t_pred = h`, o notebook sorteia **até `K_NEGATIVOS` = 10** estadias sem o evento que estavam em risco em *h*. Cada sorteada recebe o mesmo `t_pred = h`:

```
positivo com t_pred = 40h:       entrada ───────────────── 40h ── 46h ──── saída
                                                             │
negativos em risco em 40h:       entrada ─────────────────── │ ──────── saída   ✓ pode ser sorteado
                                 entrada ─────────────────── │ ── saída         ✓ (saída depois de 46h)
                                 entrada ────────── saída    │                  ✗ já saiu da UTI
```

O "em risco" segue as regras de cada modelo: no de sepse, a estadia precisa estar na UTI até *h* + 6h; no de choque, *h* precisa cair no intervalo válido da sepse sem choque (seção 4.4).

Detalhes da implementação (função `amostrar_conjunto_de_risco`, em `src/amostragem.py`):

- **Sem reposição:** cada estadia é sorteada no máximo uma vez, para manter **uma linha por estadia**.
- **Os positivos com menos candidatos são atendidos primeiro.** Os `t_pred` altos só têm estadias longas em risco, que são poucas. Se os positivos de `t_pred` baixo fossem atendidos antes, poderiam esgotá-las. Empates na ordem são desfeitos por sorteio, com a semente fixa.
- **Se faltar candidato**, o positivo recebe os que houver. O notebook mostra quantos positivos receberam menos de 10 e a partir de qual `t_pred`.
- **Rastreabilidade:** cada negativo guarda o `stay_id` do positivo para o qual foi sorteado (`stay_id_par`). Isso permite conferir o pareamento e, se for útil, fazer análises que respeitem os pares.
- **Conferência numérica:** além do gráfico, o notebook mostra a distância **D** de Kolmogorov-Smirnov entre as duas distribuições (0 = iguais). Uma nova regra automática verifica que **cada negativo tem o `t_pred` do positivo ao qual foi pareado**.

**O que muda na coorte:**

- **Menos negativos.** São até 10 por positivo: 25.163 na sepse (de 60.294 candidatos) e 11.240 no choque (de 18.400 sepses sem choque com intervalo válido), na definição `physionet`. Os candidatos não sorteados saem.
- **A proporção de positivos passa a ser definida pelo desenho**: perto de 1 para 10, ou seja, **~9%**. Ela **não é a prevalência real** do evento. Na avaliação, a AUPRC tem de ser comparada com essa proporção, que é a AUPRC de um modelo que chuta ao acaso. A sensibilidade e a especificidade não dependem dela; o valor preditivo positivo, sim.
- **Por que 10:** é um valor comum em desenhos de caso-controle aninhado. Acima de 5 controles por caso, o ganho de precisão estatística é pequeno, e 10 ainda deixa candidatos suficientes para os `t_pred` mais altos. É um parâmetro do topo do notebook e pode ser testado.
- **Negativos só entre estadias que nunca têm o evento.** No caso-controle aninhado clássico, uma estadia que terá o evento mais tarde também pode servir de controle antes dele. Aqui, os negativos continuam sendo só as estadias **sem** o evento, para manter uma linha por estadia e um rótulo único por estadia.

**O resultado.** Com o novo sorteio, as distribuições do `t_pred` ficaram praticamente iguais nos dois modelos, nas duas definições da sepse:

| | Mediana dos negativos | Mediana dos positivos | D de Kolmogorov-Smirnov |
|---|---:|---:|---:|
| Sepse, primeira execução (mimic-code) | 18,8h | 46,3h | — |
| Sepse, conjunto de risco (mimic-code) | 45,0h | 46,3h | 0,021 |
| **Sepse, conjunto de risco (`physionet`)** | **58,6h** | **59,7h** | **0,012** |
| Choque, primeira execução (mimic-code) | 21,0h | 28,8h | — |
| Choque, conjunto de risco (mimic-code) | 28,8h | 28,8h | 0,000 |
| **Choque, conjunto de risco (`physionet`)** | **32,7h** | **32,7h** | **0,000** |

Na sepse, a pequena diferença que sobra vem dos positivos com `t_pred` muito alto, que receberam menos de 10 negativos: 64 positivos, a partir de 124,3h, na `physionet` (seção 3.4).

A opção (d), as janelas deslizantes, continua planejada como a segunda forma de montar os exemplos. Ela resolve o problema por construção **enquanto todas as horas entrarem**. Se os negativos forem subamostrados para aliviar o desbalanceamento, a subamostragem precisa ser uniforme ao longo da estadia, ou o mesmo viés volta.

### 6.2. Vasopressor sem lactato alto em parte das sepses sem choque

Na coorte final, **32,1%** dos negativos receberam vasopressor no período de busca sem lactato alto associado (28,8% na mimic-code). Como só metade das estadias tem lactato medido (documento 02, seção 5.1), parte delas pode ser **choque não detectado**: um negativo que deveria ser positivo.

- Na análise principal, a definição **exige o lactato** (decisão 6).
- Na **análise de sensibilidade**, as sepses sem choque com vasopressor podem ser (a) **excluídas** dos negativos, para ver se o desempenho muda, ou (b) **reclassificadas** com a definição "sepse + vasopressor", sem o lactato.

**Quem são esses negativos.** Na definição `physionet`, medido com consultas agregadas em todas as 25.188 sepses:

| Grupo | Estadias | % das sepses | Mortalidade hospitalar |
|---|---:|---:|---:|
| Choque (vasopressor + lactato > 2) | 5.956 | 23,6 | 46,1% |
| Vasopressor, lactato > 2, mas a mais de 6h do vasopressor | 373 | 1,5 | 34,0% |
| Vasopressor, lactato medido e sempre ≤ 2 | 3.891 | 15,4 | 21,9% |
| Vasopressor, **nenhum lactato medido** | 1.505 | 6,0 | **15,1%** |
| Sem vasopressor | 13.463 | 53,5 | 17,4% |

- **O vasopressor com lactato medido e normal não é choque séptico** pelo Sepsis-3. O consenso separou esse grupo de propósito, porque ele tem mortalidade menor: 30,1% contra 42,3% com lactato > 2, ajustadas por risco [Shankar-Hari et al. 2016]. O rótulo 0 está **correto**.
- **Só o grupo sem nenhum lactato medido tem rótulo incerto.** Mas a mortalidade dele (15,1%) é menor até que a de quem não recebeu vasopressor. Se houvesse muitos choques não detectados ali, ela ficaria perto dos 46%. O mais provável é vasopressor em dose baixa ou por pouco tempo, que não levou a equipe a pedir lactato.
- Os 373 com lactato alto longe do vasopressor dependem da tolerância de 6h (decisão 11).

**A decisão (decisão 6): a opção (a), restrita aos rótulos incertos.** A análise principal exige o lactato e mantém todos os negativos. Na análise de sensibilidade, **saem da coorte** as sepses sem choque que receberam vasopressor e **não tiveram nenhum lactato medido** no período de busca (coluna `vasopressor_sem_lactato_medido`). Elas não viram positivas, porque os dados não mostram choque; só deixam de contar como negativas. Os negativos com lactato medido e normal continuam, porque o rótulo deles está correto. Entre os candidatos a negativo com intervalo válido, eram **1.431 de 18.400 (7,8%)**. Na coorte sorteada, saem **830 dos 11.240 negativos (7,4%)**, e a coorte da sensibilidade fica com 11.534 estadias, com os mesmos 1.124 positivos (9,7%).

- *O que testa:* se os rótulos incertos atrapalham o modelo. Pela mortalidade, a expectativa é de que o desempenho quase não mude, o que mostra que a exigência do lactato não contaminou os negativos.
- *Como fazer:* um filtro na coorte já salva, `coorte[~coorte.vasopressor_sem_lactato_medido]`, mantendo a mesma divisão treino/teste.
- *Por que não a (b):* a definição "sepse + vasopressor" muda o evento previsto para "vai precisar de vasopressor" e inclui os 3.891 com lactato normal, que o Sepsis-3 diz explicitamente que não são choque. Ela daria 1.598 positivos, com mortalidade de 41,3% (contra 56,2% na principal), e funcionaria quase como um segundo modelo.

**O que a sensibilidade não resolve: o viés de medição.** Para ser positivo, alguém precisa ter **pedido** o lactato, e o médico pede quando já está preocupado. O modelo pode aprender a reconhecer a preocupação da equipe, e não a fisiologia do choque, se os atributos carregarem sinais do tipo "uma gasometria foi colhida na janela" (o lactato vem na mesma tabela `bg` do pH, da PaO₂ e do bicarbonato) ou "muitos exames foram pedidos". Isso se trata na escolha dos atributos do notebook 04: tratar com cuidado a gasometria e os indicadores de "foi medido" da `bg`, e conferir com o SHAP se o modelo depende deles.

### 6.3. Quando a sepse passa a ser "conhecida"

No modelo de choque, o `t_pred` pode ser igual ao t₀ da sepse: nos positivos, o mínimo das horas desde a sepse é 0,3h, e nos negativos, 0,0h. Mas o t₀ é o **primeiro** critério, quase sempre a coleta da cultura. Naquele momento, a equipe ainda não sabia que seria sepse: o antibiótico pode vir até 72h depois, e o SOFA ≥ 2 até 24h depois da suspeita.

- *Consequência:* parte das predições é feita num momento em que o paciente **ainda não tinha** o diagnóstico de sepse, embora a pergunta do modelo seja sobre "pacientes com sepse".
- *Opção:* uma versão mais rígida começaria a avaliação só quando **todos** os critérios da sepse já existem, ou seja, depois da cultura, do antibiótico **e** do SOFA ≥ 2.

**O efeito**, medido na definição `physionet` da sepse (seção 6.5), com consultas agregadas:

| Início da avaliação | Positivos do choque | Candidatos a negativo |
|---|---:|---:|
| **Desde o t₀ da sepse, o primeiro critério** | **1.124** | 18.400 |
| Só com todos os critérios | 684 (−39%) | 16.982 |

- Na mediana, os três critérios se completam **11,5h** depois do t₀ da sepse.
- **61,7% dos choques** começam antes de os três critérios estarem presentes. O paciente fica hipotenso, colhe a cultura, mede o lactato e começa o vasopressor e o antibiótico nas mesmas horas: o choque costuma vir **junto com** o diagnóstico de sepse, não depois dele.

**A decisão (decisão 10): a avaliação começa no t₀ da sepse, o primeiro critério.** Com o choque como modelo principal, a versão rígida deixaria só 684 positivos, cerca de 137 no teste. O texto precisa deixar claro que a população é de **pacientes com suspeita de infecção que depois se confirmaram como sepse**: a entrada na coorte depende de fatos posteriores ao `t_pred` (o antibiótico prescrito, o SOFA ≥ 2 e, na definição `physionet`, o antibiótico mantido por 72h). No hospital, o modelo seria aplicado a todos os pacientes com suspeita, e o desempenho medido aqui pode não valer integralmente para essa população maior.

A versão rígida fica como **análise de sensibilidade**, no parâmetro `INICIO_AVALIACAO = "todos_criterios"` do notebook 03, que salva a coorte em outro arquivo (`coorte_choque_physionet_todos_criterios_j12_h6.parquet`).

### 6.4. Ajustes feitos durante a execução

- **Negativos sem valor sorteável (notebook 02):** a primeira versão supunha que todo negativo comportava algum valor e parava com erro. Na primeira execução, 73 negativos estavam nessa situação: o menor `t_pred` dos positivos é **12,07h**, e não exatamente 12h, porque os horários são contínuos, e estadias sem sepse com duração entre 18h e 18,07h não comportavam nenhum valor. Com o novo sorteio, essas estadias simplesmente não estão em risco para nenhum positivo e entram entre as não sorteadas.
- **Tabela de fluxo (notebook 02):** a tabela da seção 2 passou a mostrar as estadias **elegíveis**. A tabela de fluxo **final**, com os negativos sorteados, fica no fim da seção 5. É ela que vai para o texto.
- **Conferência da divisão:** a regra que compara a proporção de positivos no treino e no teste usava `np.ptp` com `.agg()`, que não funciona nesta versão do pandas. Foi trocada por `max − min`, nos dois notebooks. O limite do notebook 02 passou de 0,5 para **1 ponto**, o mesmo do notebook 03, atribuindo a diferença à variação natural com ~9% de positivos. A causa real era outra (o item seguinte).
- **A divisão não era estratificada:** no notebook 03, a conferência da proporção de positivos falhou (diferença acima de 1 ponto). A causa é um bug do `StratifiedGroupKFold` com `shuffle=True`: ele embaralha a tabela de contagens de classe sem embaralhar junto a identificação dos grupos, então equilibra os folds com contagens de um paciente e atribui outro. A divisão continuava **por paciente**, mas virava um sorteio comum, sem estratificação. Num teste com dados sintéticos do tamanho da coorte do choque, a diferença entre treino e teste chegou a 1,3 ponto com `shuffle=True` e ficou em 0,02 com a correção. Nos dois notebooks, a divisão passou a rodar sem `shuffle`, com os pacientes renumerados em ordem aleatória (pela `SEMENTE`) antes, o que mantém o sorteio reprodutível e a estratificação.
- **Aviso do pandas:** as células que preenchiam as marcações com `fillna(False)` geravam um `FutureWarning` sobre conversão de tipos. Foram trocadas por `.eq(True)`, que dá o mesmo resultado sem o aviso.
- **Dependência:** o `scipy`, usado no teste de Kolmogorov-Smirnov, foi acrescentado explicitamente ao `environment.yml`. Ele já estava instalado, como dependência do scikit-learn.

### 6.5. A definição da sepse: estilo PhysioNet 2019 (decisão 3)

**O problema.** Na `sepsis3` da mimic-code, qualquer antibiótico com qualquer cultura caracteriza suspeita de infecção. A cefazolina da profilaxia cirúrgica e os swabs de rastreamento de MRSA, procedimentos de rotina, entram como suspeita: **28,6%** das sepses, e a maioria na UTI cardiovascular (documento 03, ponderação S2). No modelo de choque, essas estadias estão nas duas classes na mesma proporção (25,3%), então não criam um atalho para o modelo, mas fazem a população "com sepse" incluir pós-operatórios sem infecção.

**O que a literatura faz.** Não há um padrão único, mas os trabalhos que tratam a profilaxia não filtram pelo nome do antibiótico:

| Trabalho | Como trata a profilaxia e o rastreamento |
|---|---|
| Seymour et al. 2016 (validação do Sepsis-3) e a `sepsis3` da mimic-code | Qualquer antibiótico e qualquer cultura, nas janelas de 72h e 24h |
| PhysioNet/CinC Challenge 2019 [Reyna et al. 2020] | Só antibiótico **intravenoso**, administrado por **pelo menos 72h consecutivas**, e só **hemocultura** |
| Rockenschaub et al. 2023 (MIMIC-IV, eICU, HiRID e AUMCdb) | Antibiótico contínuo por **≥ 3 dias** (ou até o óbito), "para excluir antibióticos profiláticos", com a regra do PhysioNet como referência |
| CDC Adult Sepsis Event [Rhee et al. 2017] | Hemocultura e **pelo menos 4 dias** de antibiótico (menos, em caso de óbito) |
| Johnson et al. 2018 (MIMIC-III) | Exclui os pacientes do serviço de cirurgia cardiotorácica |

**A decisão: a definição no estilo do PhysioNet 2019 passa a ser a principal**, e a da mimic-code fica como análise de sensibilidade. A regra da duração elimina a profilaxia, que é curta, qualquer que seja o antibiótico, e mantém a cefazolina usada como tratamento, por exemplo de *S. aureus* sensível à meticilina. A regra da hemocultura elimina o rastreamento sem uma lista de amostras.

**Como foi implementado** (`src/sepse.py`, função `criar_tabela_sepse`). A tabela de sepse é recriada pelo próprio projeto, no schema `tcc` do banco, seguindo a lógica da `sepsis3` da mimic-code passo a passo. Só muda o que conta como suspeita:

| | `mimic` | `physionet` (principal) |
|---|---|---|
| Antibiótico | Qualquer via, menos tópica, ocular e otológica | Só intravenoso (`IV`, `PB`, `IV DRIP`, `IV BOLUS`, `IV INFUSION`) |
| Duração do antibiótico | Não exigida | Um antibiótico IV ativo em cada um dos 3 dias a partir do início, ou em todos os dias até o óbito |
| Cultura | Qualquer amostra | Só hemocultura (`BLOOD CULTURE` e `BLOOD CULTURE ( MYCO/F LYTIC BOTTLE)`) |
| Janelas, SOFA ≥ 2, antibiótico iniciado na UTI | Iguais | Iguais |

- A duração conta **qualquer antibiótico IV** do paciente, porque a troca de antibiótico é comum (por exemplo, de vancomicina com piperacilina-tazobactam para um antibiótico guiado pela cultura).
- A exceção do óbito segue Rhee et al. e Rockenschaub et al. Sem ela, os pacientes mais graves, que morrem nos primeiros dias, sairiam da sepse.
- **Conferência:** a versão `mimic` reproduz a `mimiciv_derived.sepsis3` **exatamente**: as mesmas 41.296 estadias, sem nenhuma diferença nos horários da suspeita, da cultura, do antibiótico e do SOFA.
- Os notebooks 02 e 03 escolhem a definição no parâmetro `DEFINICAO_SEPSE`, e o nome do arquivo de saída inclui a definição.

**O efeito**, medido com consultas agregadas antes da terceira execução dos notebooks e confirmado por ela (seções 3 e 4):

| | `mimic` | `physionet` |
|---|---:|---:|
| Estadias com sepse | 41.296 (43,7%) | **25.188 (26,7%)** |
| Mortalidade hospitalar das sepses | 18,1% | **25,0%** |
| Suspeita por cefazolina ou rastreamento | 28,3% | **2,5%** |
| Positivos do modelo de sepse (t₀ ≥ 18h de UTI) | 2.316 | 2.555 |
| Estadias com choque | 9.662 (23,4% das sepses) | 5.956 (23,6%) |
| Mortalidade hospitalar dos choques | 31,1% | **46,1%** |
| Positivos do modelo de choque | 1.311 | **1.124** |
| Positivos do choque na UTI cardiovascular | 234 | 109 |

- **A sepse fica mais grave e mais plausível.** A prevalência cai de 44% para 27% das estadias, e a mortalidade das sepses sobe para 25%. A mortalidade dos choques passa dos **40%** do consenso Sepsis-3 [Singer et al. 2016], o que dá validade clínica à definição.
- **O pós-operatório cardíaco perde peso.** Os positivos do choque na UTI cardiovascular caem de 234 para 109. Os 2,5% de suspeita por cefazolina que sobram são cefazolina mantida por 72h ou mais, que é tratamento.
- **O modelo de choque perde 187 positivos (−14%)**. É o custo da definição. O teste fica com cerca de 225 positivos.
- **O modelo de sepse ganha positivos**, embora haja menos sepses. A suspeita passa a ser marcada pela hemocultura e pelo antibiótico IV mantido, que costumam vir depois das culturas de rotina da admissão, e o t₀ de parte das sepses fica mais tarde.
- **516 estadias estão na `physionet` e não na `mimic`.** Não é erro: a lógica da mimic-code associa cada antibiótico a **uma** cultura, a primeira dentro da janela. Contando só hemoculturas, a cultura associada pode mudar, e com ela o momento da suspeita e a janela em que se procura o SOFA ≥ 2.

**Limitações:**
- A duração vem das **prescrições**, não das administrações (`emar`), como na mimic-code. Rockenschaub et al. usaram administrações quando disponíveis.
- Saber que o antibiótico durou 72h exige olhar 72h para frente. Isso vale para o **rótulo**, que é o gabarito, e nunca para os atributos.
- A regra do PhysioNet também muda a janela do SOFA (24h antes a 12h depois) e exige um **aumento** de 2 pontos. Aqui foram mantidas as janelas e o SOFA absoluto da mimic-code (decisão 12), por três motivos: a única diferença entre as definições fica sendo a suspeita de infecção; as janelas de 48h e 24h são as do estudo de validação do Sepsis-3 [Seymour et al. 2016]; e o modelo de choque quase não muda. Medido com consultas agregadas, ele teria 1.124 positivos com a janela atual, 1.119 com a janela do PhysioNet e 1.062 com a janela e o aumento de 2 pontos (aproximado pela diferença para o SOFA de 24h antes). A janela muda mais o modelo de sepse (2.555, 3.585 e 2.910 positivos), porque mexe no t₀.

## 7. Arquivos gerados

Os arquivos ficam em `data/02_interim/`, que está no `.gitignore`: **contêm dados de pacientes e não podem ir para o Git**. O nome segue o padrão `coorte_{modelo}_{definição}_j{janela}_h{horizonte}.parquet`, por exemplo `coorte_choque_physionet_j12_h6.parquet`. Os arquivos da segunda execução, sem a definição no nome (`coorte_sepse_j12_h6.parquet` e `coorte_choque_j12_h6.parquet`), são da definição `mimic`. Para refazer a análise de sensibilidade da decisão 3 com o código atual, basta rodar os notebooks com `DEFINICAO_SEPSE = "mimic"`, que gera `coorte_*_mimic_j12_h6.parquet`.

A tabela de sepse fica no próprio banco, no schema `tcc` (`tcc.sepsis3_physionet` e `tcc.sepsis3_mimic`), recriada pelos notebooks a cada execução.

| Coluna | Sepse | Choque | Significado |
|---|:---:|:---:|---|
| `subject_id`, `hadm_id`, `stay_id` | ✓ | ✓ | Paciente, internação e estadia |
| `first_careunit` | ✓ | ✓ | UTI de entrada |
| `intime` | ✓ | ✓ | Entrada na UTI |
| `t_pred`, `t_pred_h` | ✓ | ✓ | Momento da predição (horário e horas desde a entrada). A janela de observação vai de `t_pred − 12h` até `t_pred` |
| `t0`, `t0_h` | ✓ | | Início da sepse (só nos positivos) |
| `t0_sepse`, `t0_sepse_h` | | ✓ | Início da sepse (todas as estadias) |
| `t0_choque`, `t0_choque_h` | | ✓ | Início do choque (só nos positivos) |
| `rotulo` | ✓ | ✓ | 1 = evento dentro do horizonte; 0 = sem evento |
| `suspeita_cefazolina`, `suspeita_rastreamento` | ✓ | | Origem da suspeita de rotina |
| `suspeita_rotina` | ✓ | ✓ | Suspeita por cefazolina ou cultura de rastreamento |
| `vasopressor_sem_lactato_medido` | | ✓ | Negativo com vasopressor e nenhum lactato medido no período de busca: sai na sensibilidade da decisão 6 |
| `stay_id_par` | ✓ | ✓ | Nos negativos, o `stay_id` do positivo para o qual a estadia foi sorteada (seção 6.1) |
| `split` | ✓ | ✓ | `treino` ou `teste` |

## 8. Quadro de decisões atualizado

As decisões do documento 03 (seção 4.5), com a situação depois desta etapa, e as novas:

| # | Decisão | Situação |
|---|---|---|
| 1 | t₀ da sepse | **Aplicada:** o primeiro entre a suspeita e o SOFA ≥ 2 |
| 2 | Sepses que começam antes ou no início da UTI | **Aplicada:** excluídas no modelo de sepse; o choque passa a ser o modelo principal |
| 3 | Profilaxia e rastreamento | **Aplicada:** definição da sepse no estilo do PhysioNet 2019, com antibiótico IV mantido por 72h e hemocultura (seção 6.5). A `sepsis3` da mimic-code fica como análise de sensibilidade |
| 4 | Negativos com suspeita sem disfunção | **Pendente:** avaliar à parte no teste do modelo de sepse |
| 5 | Reposição volêmica | **Aplicada:** omitida; declarar a limitação |
| 6 | Lactato no choque | **Aplicada:** a análise principal exige o lactato. Na sensibilidade, saem da coorte os negativos com vasopressor e **nenhum** lactato medido (`vasopressor_sem_lactato_medido`), cujo rótulo é incerto (seção 6.2) |
| 7 | População do modelo de choque | **Aplicada:** só as sepses |
| 8 | Escores de referência | **Pendente:** calcular o SOFA e o qSOFA no `t_pred` |
| **9** | **Pareamento do momento da predição** | **Nova, aplicada e conferida:** amostragem pelo conjunto de risco, até 10 negativos por positivo (seção 6.1). D de Kolmogorov-Smirnov de 0,012 na sepse e 0,000 no choque (definição `physionet`) |
| **10** | **Início da avaliação no choque** | **Nova, aplicada:** a partir do t₀ da sepse, o primeiro critério (1.124 positivos). Só com todos os critérios como sensibilidade (684 positivos), no parâmetro `INICIO_AVALIACAO` (seção 6.3) |
| **12** | **Janela do SOFA na definição `physionet`** | **Nova, aplicada:** mantidas a janela de 48h antes a 24h depois e o SOFA ≥ 2 da mimic-code, em vez da janela de 24h/12h e do aumento de 2 pontos do PhysioNet (seção 6.5) |
| **11** | **Parâmetros da definição do choque** | **Pendente** (ponderação C6): justificar a tolerância de 6h e o período de 24h antes a 72h depois; testar outros valores |

## 9. Próximas etapas

### 9.1. Antes dos atributos

1. **Feito:** os dois notebooks rodaram com o novo sorteio, a divisão corrigida e a definição `physionet`. As distribuições do `t_pred` foram conferidas, os números bateram com os valores de referência da seção 6.5, e as seções 3 a 5 foram atualizadas.
2. **Levar ao orientador** a definição da sepse adotada (decisão 3), o início da avaliação no choque (decisão 10, com a população "suspeita que se confirmou como sepse"), a decisão 11, o pareamento adotado (decisão 9, com a proporção de positivos definida pelo desenho), o tamanho da coorte do choque (1.124 positivos, 225 no teste) e os 830 negativos do choque com vasopressor e nenhum lactato medido (seção 6.2).

### 9.2. Notebook 04: atributos

Lê as coortes e calcula, para cada linha, os resumos da janela de observação (`t_pred − 12h` até `t_pred`), como na seção 4.10 do documento 02: número de medições, média, mínimo, máximo, último valor e tendência de cada variável. Por etapas, para revisar cada uma:

1. **sinais vitais** (`vitalsign`, `gcs`);
2. **exames de laboratório** (`chemistry`, `complete_blood_count`, `bg`, `coagulation`, `enzyme`), com uma **defasagem** para o atraso do resultado ([documento 02](02_exploracao_das_tabelas.md), seção 6.5);
3. **débito urinário** (soma na janela);
4. **SOFA da janela** e demografia (idade, sexo);
5. **indicadores de ausência** ("a variável foi medida na janela?").

Uma conferência automática obrigatória: **nenhuma medição com horário ≥ `t_pred`**.

**Atributos proibidos**, por modelo:

| Proibido | Sepse | Choque | Motivo |
|---|:---:|:---:|---|
| Óbito, tempo de UTI e de internação, alta | ✓ | ✓ | Só conhecidos no fim (vazamento 1) |
| Códigos CID e Charlson da internação atual | ✓ | ✓ | Atribuídos na alta (vazamento 2) |
| Antibióticos, culturas, `suspicion_of_infection`, colunas da `sepsis3` | ✓ | ✓ | Definem a sepse (vazamento 3) |
| Vasopressores e lactato | | ✓ | Definem o choque (ponderação C5) |
| `first_day_*`, `sapsii` | ✓ | ✓ | Resumem as primeiras 24h, que podem estar no futuro (vazamento 4) |

No modelo de sepse, o lactato e os vasopressores **podem** entrar. No de choque, a PAM pode entrar: a hipotensão leva ao vasopressor, mas não é critério do rótulo.

### 9.3. Notebook 05: modelos de referência

- Regressão Logística, Random Forest, XGBoost e LightGBM, primeiro com os **hiperparâmetros padrão**.
- Validação cruzada **só no treino**, com `StratifiedGroupKFold` por paciente, **sem** `shuffle=True` (seção 6.4), ou com os pacientes renumerados em ordem aleatória, como na divisão treino/teste.
- Regressão Logística dentro de um `Pipeline` com imputação, indicador de ausência e padronização, ajustado só no treino (vazamento 7).
- Comparação com o **SOFA e o qSOFA no `t_pred`** (decisão 8).
- Métrica principal: **AUPRC**; também AUROC, sensibilidade e especificidade, com intervalos de confiança por *bootstrap*.
- Experimentos registrados no **MLflow**.
- Avaliação no teste **uma vez só**, no fim.

### 9.4. Depois

- **Janelas deslizantes** hora a hora, com as mesmas funções de atributos.
- **Análises de sensibilidade:** sepse pela definição da mimic-code (decisão 3); choque sem os negativos com vasopressor e nenhum lactato medido (decisão 6); outros horizontes (4h e 12h) e outros parâmetros do choque (decisão 11).
- **Interpretabilidade** com SHAP nos modelos de árvore.

## 10. Resumo

- **Duas coortes** foram montadas, com um exemplo por estadia, janela de 12h, horizonte de 6h e divisão 80/20 por paciente. Todas as regras do desenho foram conferidas automaticamente.
- **Definição da sepse (decisão 3):** no estilo do PhysioNet 2019, com antibiótico IV mantido por 72h e hemocultura, o que tira a profilaxia cirúrgica e o rastreamento sem filtrar nomes. As sepses caem de 41.296 (mimic-code) para **25.188**, a suspeita de rotina de 28,6% para 2,5%, e a mortalidade dos choques sobe de 31,1% para 46,1%. A mimic-code fica como análise de sensibilidade.
- **Sepse:** 2.555 positivos e 25.163 negativos (coorte de 27.718). Só **10,1%** das sepses entram, porque, em **57%** delas, o primeiro critério aparece antes da UTI e, em **30%**, nas primeiras 6h. O t₀ antes da UTI vem quase sempre de uma **hemocultura colhida no pronto-socorro**, e metade desses pacientes já tem SOFA ≥ 2 na primeira hora de UTI. Exigindo os dois critérios, 68% das sepses ainda estão completas nas primeiras 6h.
- **O foco do projeto passa a ser o choque séptico** entre os pacientes com sepse, a piora que acontece dentro da UTI.
- **Choque séptico:** 5.956 estadias com choque (23,6% das sepses). Na coorte, **1.124 positivos** e 11.240 negativos (12.364 estadias), com mortalidade de **56,2%** no choque, contra 19,2% nas sepses sem choque. O choque também costuma começar cedo: 57,3% nas primeiras 6h de UTI. A avaliação começa no t₀ da sepse (decisão 10).
- **Pareamento:** na primeira execução, os negativos eram avaliados mais cedo na estadia que os positivos (medianas de 18,8h contra 46,3h na sepse). O sorteio foi refeito pela **amostragem pelo conjunto de risco**: até 10 negativos por positivo, em risco no mesmo `t_pred`. A proporção de positivos passa a ser definida pelo desenho (~9%). As distribuições ficaram praticamente iguais (D = 0,012 na sepse e 0,000 no choque). As horas desde o t₀ da sepse, não pareadas, ficaram próximas no choque (D = 0,069).
- **Divisão treino/teste:** o `shuffle=True` do `StratifiedGroupKFold` desfazia a estratificação (bug do scikit-learn). Corrigida, a proporção de positivos ficou igual nos dois lados (9,22% na sepse; 9,09% e 9,10% no choque).
- **Pontos de atenção:** 32,1% dos negativos do choque receberam vasopressor sem lactato alto, mas a maioria teve lactato medido; só os 830 (7,4%) sem nenhum lactato medido têm rótulo incerto e saem na sensibilidade da decisão 6 (seção 6.2). Com 225 positivos no teste, as métricas do choque vão ter intervalos de confiança largos.

## Referências citadas
- Johnson, A. E. W., Aboab, J., Raffa, J. D. et al. (2018). A comparative analysis of sepsis identification methods in an electronic database. *Critical Care Medicine*, 46(4):494–499.
- Johnson, A. E. W., Stone, D. J., Celi, L. A., Pollard, T. J. (2018). The MIMIC Code Repository: enabling reproducibility in critical care research. *Journal of the American Medical Informatics Association*, 25(1):32–39.
- Lubin, J. H., Gail, M. H. (1984). Biased selection of controls for case-control analyses of cohort studies. *Biometrics*, 40(1):63–75.
- Reyna, M. A., Josef, C. S., Jeter, R. et al. (2020). Early prediction of sepsis from clinical data: the PhysioNet/Computing in Cardiology Challenge 2019. *Critical Care Medicine*, 48(2):210–217.
- Rhee, C., Dantes, R., Epstein, L. et al. (2017). Incidence and trends of sepsis in US hospitals using clinical vs claims data, 2009-2014. *JAMA*, 318(13):1241–1249.
- Rockenschaub, P., Hilbert, A., Kossen, T. et al. (2023). From single-hospital to multi-centre applications: enhancing the generalisability of deep learning models for adverse event prediction in the ICU. *arXiv*:2303.15354.
- Seymour, C. W., Liu, V. X., Iwashyna, T. J. et al. (2016). Assessment of clinical criteria for sepsis: for the Third International Consensus Definitions for Sepsis and Septic Shock (Sepsis-3). *JAMA*, 315(8):762–774.
- Shankar-Hari, M. et al. (2016). Developing a new definition and assessing new clinical criteria for septic shock: for the Third International Consensus Definitions for Sepsis and Septic Shock (Sepsis-3). *JAMA*, 315(8):775–787.
- Singer, M. et al. (2016). The third international consensus definitions for sepsis and septic shock (Sepsis-3). *JAMA*, 315(8):801–810.
