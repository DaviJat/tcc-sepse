# Etapa 2: coortes e rótulos dos modelos de sepse e de choque séptico

> Continuação dos documentos [01](01_coleta_e_validacao_dos_dados.md), [02](02_exploracao_das_tabelas.md) e [03](03_variaveis_alvo_e_escores.md). Registra o que foi feito nos notebooks [`02_coorte_e_rotulos_sepse.ipynb`](../notebooks/02_coorte_e_rotulos_sepse.ipynb) e [`03_coorte_e_rotulos_choque.ipynb`](../notebooks/03_coorte_e_rotulos_choque.ipynb): **quais estadias entram** em cada modelo, **em que momento** cada uma é avaliada, **qual é o rótulo** e como os dados foram divididos em treino e teste. Também registra os resultados, os problemas encontrados e o que fica para as próximas etapas.
>
> Todos os números são **agregados** da MIMIC-IV v3.1 carregada no projeto, com janela de observação de 12h e horizonte de 6h. Nenhum registro individual é mostrado.
>
> **Situação dos números:** a primeira execução dos notebooks mostrou que o sorteio dos negativos deixava os dois grupos desbalanceados no tempo (seção 6.1). O sorteio foi refeito pela **amostragem pelo conjunto de risco**, e a divisão treino/teste foi corrigida (seção 6.4). Os números deste documento são da **segunda execução**. Os da primeira aparecem só como comparação, indicados no texto.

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

O notebook 02 confirmou, com dados, a ponderação S1 do documento 03: **na maior parte das sepses, os critérios aparecem antes da UTI ou nas primeiras horas dela** (seção 3.2). Para esses pacientes, não há histórico dentro da UTI antes do evento, e um modelo que prevê o **início da sepse** só serve para uma minoria.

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

Todas as escolhas que podem mudar ficam na primeira célula: janela (`JANELA_H = 12`), horizonte (`HORIZONTE_H = 6`), semente dos sorteios (`SEMENTE = 42`), negativos por positivo (`K_NEGATIVOS = 10`) e, no notebook 03, os parâmetros da definição do choque. O nome do arquivo de saída inclui a janela e o horizonte (por exemplo, `coorte_choque_j12_h6.parquet`). Assim, cada experimento fica num arquivo próprio e um não sobrescreve o outro.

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

A conexão com o banco e o estilo dos gráficos saíram do notebook 01 e foram para `src/`, para todos os notebooks usarem o mesmo código:

| Arquivo | Conteúdo |
|---|---|
| `src/db.py` | Conexão com o PostgreSQL (credenciais do `.env`) e a função `sql()`, que devolve um DataFrame |
| `src/graficos.py` | Cores e estilo do matplotlib |
| `src/amostragem.py` | A função `amostrar_conjunto_de_risco`, que sorteia os negativos (seção 6.1) |

## 3. Modelo de sepse (notebook 02)

### 3.1. Coorte e rótulos

Para ter uma janela de 12h dentro da UTI e ainda 6h de antecedência, o t₀ da sepse precisa estar a pelo menos **18h** da entrada. O t₀ é o primeiro entre a suspeita de infecção e o SOFA ≥ 2 (decisão 1 do documento 03).

| Etapa | Estadias |
|---|---:|
| Estadias de UTI na MIMIC-IV | 94.458 |
| Com 18 anos ou mais | 94.458 |
| (−) Sepse com t₀ antes de 18h de UTI | −38.980 |
| (−) Sem sepse e com menos de 18h de UTI | −8.230 |
| **Elegíveis** | **47.248** |
| positivos (rótulo 1) | 2.316 |
| candidatos a negativo | 44.932 |
| (−) Candidatos não sorteados (até 10 negativos por positivo, seção 3.4) | −22.312 |
| **Coorte final** | **24.936** |
| positivos (rótulo 1) | 2.316 |
| negativos (rótulo 0) | 22.620 |

- O filtro de idade não tira ninguém, porque a MIMIC-IV só tem adultos. Ele aparece na tabela para o critério ficar explícito na metodologia.
- Só **5,6%** das 41.296 sepses entram na coorte. O modelo passa a prever as **sepses que surgem durante a UTI**, um grupo diferente da sepse em geral (em boa parte, infecções adquiridas na própria UTI). Isso precisa estar claro no texto.
- As contagens de positivos e de estadias sem sepse com 18h ou mais de UTI batem com as dos documentos 02 e 03, calculadas antes com outra consulta.
- Com até 10 negativos por positivo, os positivos são **9,3%** da coorte. Essa proporção é **definida pelo desenho**, não é a prevalência real (seção 6.1). Com classes desbalanceadas, a acurácia não serve como métrica, e a **AUPRC** é a principal, comparada com essa proporção.

### 3.2. As sepses que começam antes da UTI

O notebook 02 tem uma seção só sobre as sepses excluídas, para entender **quem são** esses pacientes.

**Um lembrete:** "sepse antes da UTI" não quer dizer que o paciente não foi para a UTI. A `sepsis3` só tem estadias de UTI. O que cai antes da entrada é o **t₀**, o primeiro dos critérios. O rótulo é calculado depois, com dados da própria UTI: o antibiótico, por exemplo, precisa ter sido prescrito na UTI.

**Quando a sepse começa:**

| t₀ em relação à entrada na UTI | Estadias | % |
|---|---:|---:|
| Antes da entrada | 23.133 | 56,0 |
| 0 a 6h | 14.776 | 35,8 |
| 6 a 18h | 1.071 | 2,6 |
| **18h ou mais (coorte)** | **2.316** | **5,6** |

**O que aconteceu antes da entrada**, nas 23.133 estadias com t₀ antes da UTI:

| Componente da `sepsis3` antes da entrada | % das estadias |
|---|---:|
| Cultura colhida | 99,5 |
| Antibiótico prescrito | 0,0 |
| SOFA ≥ 2 | 1,5 |

O t₀ fica antes da UTI **por causa da cultura**. O antibiótico nunca vem antes, porque a mimic-code só considera prescrições iniciadas na UTI (documento 03, seção 3.3). Na mediana, a cultura foi colhida **4,8h antes** da entrada: é o paciente que passa pelo pronto-socorro, tem hemocultura colhida lá e sobe para a UTI, onde o antibiótico é prescrito.

**De onde vieram** (a última unidade da mesma internação antes da entrada na UTI, pela tabela `transfers`), em % de cada grupo:

| Unidade anterior | t₀ antes da entrada | 0 a 6h | 6 a 18h | 18h ou mais (coorte) |
|---|---:|---:|---:|---:|
| **Pronto-socorro** (`Emergency Department`) | **58,7** | 19,8 | 30,8 | 39,9 |
| Recuperação pós-anestésica (`PACU`) | 9,4 | 9,2 | 12,9 | 11,0 |
| Sala de espera de alta (`Discharge Lounge`) | 6,0 | 16,5 | 13,8 | 6,0 |
| Enfermarias clínicas (`Medicine`, `Medicine/Cardiology`, `Med/Surg`) | 9,3 | 11,6 | 14,2 | 14,1 |
| Transplante | 3,2 | 2,8 | 2,4 | 2,6 |
| Outras | 12,6 | 13,4 | 14,8 | 14,8 |
| Sem registro antes da UTI | 0,8 | 26,7 | 11,1 | 11,6 |

A maioria das sepses com t₀ antes da entrada vem do **pronto-socorro**: o paciente **chega à UTI já com a suspeita de infecção**. No grupo de 0 a 6h, mais de um quarto não tem registro de unidade anterior, o que sugere admissão direta na UTI.

**Em que estado chegaram:**

| Grupo | Estadias | SOFA mediano na 1ª hora de UTI | % com SOFA ≥ 2 na 1ª hora | Idade mediana | Mortalidade hospitalar |
|---|---:|---:|---:|---:|---:|
| t₀ antes da entrada | 23.133 | 2 | 53,5 | 68 | 17,9% |
| 0 a 6h | 14.776 | 2 | 52,3 | 67 | 17,8% |
| 6 a 18h | 1.071 | 1 | 30,3 | 65 | 16,9% |
| **18h ou mais (coorte)** | 2.316 | 1 | 31,4 | 67 | **22,2%** |

- **Metade** das sepses precoces já tem SOFA ≥ 2 na primeira hora de UTI, contra menos de um terço da coorte. Esse número é provavelmente **subestimado**: antes da UTI só há exames de laboratório, sem sinais vitais, e os componentes do SOFA sem medição valem zero.
- As sepses da coorte, que começam depois de 18h de UTI, têm **mortalidade maior** (22,2%). É compatível com infecções adquiridas na UTI, em pacientes que já estavam internados há mais tempo.

**Conclusão da seção:** a maior parte das sepses **já chega à UTI** com a suspeita de infecção, e metade delas com SOFA ≥ 2 na primeira hora. Isso não quer dizer que chegam com a sepse completa: só **0,6%** têm os dois critérios antes da entrada, porque o antibiótico só conta se for prescrito na UTI. Mas, mesmo exigindo os dois critérios, **72,4%** das sepses estão completas antes da UTI ou nas primeiras 6h (documento 03, seção 4.2). Para esses pacientes, há pouco ou nenhum histórico dentro da UTI antes do evento, e prever o início da sepse não faz sentido. É o argumento para o foco no choque séptico (seção 1.1).

### 3.3. Profilaxia cirúrgica e culturas de rastreamento

A suspeita de infecção pode vir de **rotina**, sem relação com infecção: a **cefazolina** da profilaxia cirúrgica e as **culturas de rastreamento** (`MRSA SCREEN` e `Staph aureus swab`), colhidas na admissão de muitas UTIs (documento 03, seção 3.5). Essas estadias ficaram marcadas na coluna `suspeita_rotina`, sem filtro (decisão 3, ainda pendente).

| Grupo | % com suspeita de rotina |
|---|---:|
| Todas as sepses | 28,6 |
| Positivos da coorte | **12,4** |

Na coorte, o problema é **bem menor** que na sepse em geral. A profilaxia cirúrgica acontece logo depois da cirurgia, então a maior parte desses casos já saiu como sepse precoce. Na UTI cardiovascular, onde a profilaxia era a maioria das suspeitas (documento 03), só **12,9%** dos positivos da coorte vêm de suspeita de rotina.

### 3.4. O momento da predição

Para cada positivo com `t_pred = h`, o notebook sorteia até 10 estadias sem sepse **em risco** em *h*: estadias que ainda estavam na UTI com o horizonte inteiro (`h + 6h ≤ saída`). Cada estadia sorteada recebe o mesmo `t_pred = h` (seção 6.1).

| Momento da predição (horas desde a entrada) | Negativos | Positivos |
|---|---:|---:|
| Percentil 25 | 24,7 | 25,1 |
| **Mediana** | **45,0** | **46,3** |
| Percentil 75 | 82,1 | 86,5 |
| Percentil 90 | 142,0 | 156,0 |

- As duas distribuições ficaram **praticamente iguais**: a distância **D** de Kolmogorov-Smirnov é **0,021** (0 = distribuições iguais).
- **2.231** dos 2.316 positivos receberam os 10 negativos. Os **85** restantes receberam menos (12 nenhum), todos com `t_pred` a partir de **140,6h**: há poucas estadias sem sepse tão longas. A pequena diferença entre as curvas fica restrita a essa cauda.
- Foram sorteados **22.620** dos 44.932 candidatos.

Na primeira execução, com o sorteio antigo, a mediana dos negativos era **18,8h**, contra **46,3h** dos positivos.

### 3.5. Divisão e perfil

**Divisão:**

| | Estadias | Pacientes | Positivos | % de positivos | % das estadias |
|---|---:|---:|---:|---:|---:|
| Treino | 19.948 | 17.353 | 1.853 | 9,29 | 80,0 |
| Teste | 4.988 | 4.348 | 463 | 9,28 | 20,0 |

**Perfil:**

| | Negativos | Positivos |
|---|---:|---:|
| Estadias | 22.620 | 2.316 |
| Idade mediana | 66 | 67 |
| % masculino | 55,2 | 55,5 |
| Duração mediana da UTI | 2,8 dias | 10,9 dias |
| Mortalidade hospitalar | 6,5% | 22,2% |

Os positivos são mais graves que a média das estadias de UTI. Com o novo sorteio, os negativos são estadias que ficaram na UTI pelo menos até o `t_pred` + 6h, e a duração mediana deles subiu de 1,8 dia, na primeira execução, para **2,8 dias**. A **duração da estadia** nunca pode virar atributo: só é conhecida na alta ([documento 02](02_exploracao_das_tabelas.md), seção 6.1). A mortalidade é descrição, também nunca atributo.

## 4. Modelo de choque séptico (notebook 03)

### 4.1. A pergunta

> **Este paciente com sepse vai evoluir para choque séptico nas próximas 6 horas?**

É a opção (b) da ponderação C4 do documento 03: a população são **só as estadias com sepse**, e os negativos são as **sepses sem choque**.

| | Modelo de sepse (notebook 02) | Modelo de choque (notebook 03) |
|---|---|---|
| **População** | Todas as estadias de UTI | Só as estadias com sepse |
| **Evento** | `sepsis3` (pronta) | Derivado no notebook |
| **Negativos** | Estadias sem sepse | Sepses sem choque |
| **Momento da predição** | Depois de 12h de UTI | Depois de 12h de UTI **e depois do t₀ da sepse** |
| **Marcações** | Suspeita de rotina | Suspeita de rotina; vasopressor sem lactato alto |

### 4.2. A definição operacional do choque

A mimic-code não tem uma tabela de choque séptico. O notebook 03 usa a definição exploratória do documento 03 (seção 4.3), agora com os parâmetros configuráveis no topo:

| Critério do Sepsis-3 | Como foi identificado | Tabela |
|---|---|---|
| Sepse | A estadia está na `sepsis3` | `sepsis3` |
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

**Resultado:** **9.662 estadias com choque séptico**, **23,4%** das 41.296 sepses, o mesmo número da estimativa do documento 03.

### 4.3. Quando o choque começa

| t₀ do choque em relação à entrada na UTI | Estadias | % |
|---|---:|---:|
| Primeiras 6h | 6.338 | 65,6 |
| 6 a 18h | 1.908 | 19,7 |
| 18 a 72h | 1.287 | 13,3 |
| Mais de 72h | 129 | 1,3 |

O choque vem, na mediana, **6,3h depois do t₀ da sepse**. Mas, como a sepse, ele também costuma começar **cedo**: dois terços nas primeiras 6h de UTI. Muitos pacientes **chegam em choque**. O problema da sepse se repete aqui, em escala menor.

### 4.4. Quem entra

**Positivos:** `t_pred = t₀ do choque − 6h`, desde que:
- a janela de 12h caiba dentro da UTI (`t_pred ≥ 12h`);
- o paciente **já tenha sepse** no momento da predição (`t_pred ≥ t₀ da sepse`). Senão, a pergunta "este paciente com sepse vai entrar em choque?" não faria sentido naquele momento.

**Negativos:** para cada positivo com `t_pred = h`, o notebook sorteia até 10 sepses sem choque **em risco** em *h*, e cada uma recebe o mesmo `t_pred` (seção 6.1). Uma sepse sem choque está em risco em *h* se *h* cai no seu intervalo válido:

```
entrada        max(12h, t₀ da sepse)                     min(saída, t₀ da sepse + 72h) − 6h
   │                   │◀──────── em risco neste trecho ─────▶│
```

O início segue as mesmas regras dos positivos. O fim garante que o horizonte termina **dentro da UTI** e **dentro do período em que o choque foi procurado**. Depois das 72h, a ausência de choque não foi verificada, então não dá para afirmar que o rótulo é 0.

| Etapa | Estadias |
|---|---:|
| Estadias de UTI com sepse | 41.296 |
| Com 18 anos ou mais | 41.296 |
|     com choque séptico | 9.662 |
|     sem choque séptico | 31.634 |
| (−) Choque antes de 18h de UTI ou antes de 6h depois do t₀ da sepse | −8.351 |
| (−) Sepse sem choque com o intervalo válido vazio | −1.541 |
| (−) Sepse sem choque não sorteada (até 10 negativos por positivo) | −16.983 |
| **Coorte final** | **14.421** |
| positivos (rótulo 1) | 1.311 |
| negativos (rótulo 0) | 13.110 |

- Só **13,6%** dos choques entram na coorte. Todos os 1.311 positivos receberam os 10 negativos, e os positivos são **9,1%** da coorte, uma proporção definida pelo desenho.
- O documento 03 estimava **1.416** positivos, contando só a regra das 18h de UTI. A regra nova, "depois do t₀ da sepse", tirou mais **105**.
- Na primeira execução, **1.593** sepses sem choque saíram por não ter nenhum valor sorteável no intervalo: estadias curtas, ou em que a sepse começou tarde e o paciente saiu da UTI logo depois. Agora o notebook separa as que têm o **intervalo vazio** (1.541) das que simplesmente **não foram sorteadas** (16.983).

### 4.5. O momento da predição

| | Negativos | Positivos |
|---|---:|---:|
| **Horas desde a entrada na UTI** (pareado) | | |
| Percentil 25 | 18,3 | 18,4 |
| Mediana | **28,8** | **28,8** |
| Percentil 75 | 47,0 | 47,0 |
| **Horas desde o t₀ da sepse** (não pareado) | | |
| Mínimo | 0,0 | 0,3 |
| Percentil 25 | 20,6 | 19,2 |
| Mediana | 31,7 | 30,0 |
| Percentil 75 | 46,8 | 45,5 |

- **Horas desde a entrada:** as distribuições são **iguais** (D = 0,000), porque todos os positivos receberam os 10 negativos.
- **Horas desde o t₀ da sepse:** não são pareadas, mas ficaram próximas (D = 0,045), porque os dois grupos só podem ser avaliados entre o t₀ da sepse e 72h depois dele. Na mediana, os negativos são avaliados 1,7h mais tarde em relação à sepse.

Na primeira execução, com o sorteio antigo, as medianas das horas desde a entrada eram **21,0h** nos negativos e **28,8h** nos positivos. As das horas desde o t₀ da sepse eram 24,4h e 30,0h.

### 4.6. Marcações

| Grupo | % com suspeita de rotina | % com vasopressor no período de busca |
|---|---:|---:|
| Sepse sem choque (negativos) | 25,3 | 28,8 |
| Choque séptico (positivos) | 25,3 | 99,2 |

- **Suspeita de rotina:** a proporção é **a mesma** nas duas classes (25,3%), como já tinha sido na primeira execução (25,5% contra 25,3%). Neste modelo, a profilaxia e o rastreamento afetam **quem tem sepse**, ou seja, a população, mas não separam as classes.
- **Vasopressor:** quase todos os positivos têm vasopressor no período de busca, como esperado, porque ele faz parte da definição. Os 0,8% restantes têm o período de vasopressor começando logo depois do fim da busca, dentro da tolerância de 6h.
- **Vasopressor sem lactato alto:** na coorte final, **28,8%** dos negativos (cerca de 3,8 mil estadias) receberam vasopressor no período de busca sem lactato alto associado. Na primeira execução, quando quase todas as sepses sem choque com momento válido entravam como negativas (30.041 de 31.634), eram 27,5%, cerca de 8,3 mil estadias. Parte delas pode ser **choque não detectado** por falta de lactato (ponderação C3). A coluna `vasopressor_sem_lactato` marca essas estadias para a análise de sensibilidade da decisão 6 (seção 6.2).

**Por UTI de entrada**, entre os positivos:

| UTI de entrada | Positivos | % dos positivos da coorte | % de positivos nas estadias da UTI |
|---|---:|---:|---:|
| Clínica (MICU) | 421 | 32,1 | 10,4 |
| **Cardiovascular (CVICU)** | 234 | **17,8** | **15,2** |
| Coronariana (CCU) | 183 | 14,0 | 12,7 |
| Clínica/cirúrgica (MICU/SICU) | 174 | 13,3 | 6,3 |
| Cirúrgica (SICU) | 158 | 12,1 | 7,6 |
| Trauma (TSICU) | 113 | 8,6 | 7,5 |
| Neurológicas | 15 | 1,1 | 1,6 |

No documento 03, **36,2%** de todos os choques vinham da UTI cardiovascular. Na coorte, são **17,8%** dos positivos: a maior parte dos choques do pós-operatório cardíaco começa cedo e saiu como choque precoce. Mesmo assim, a UTI cardiovascular continua com a **maior proporção de positivos** entre as UTIs grandes (15,2%, contra 10,4% na clínica), como na primeira execução. A ponderação C2 (vasoplegia depois da cirurgia cardíaca) continua relevante.

### 4.7. Divisão e perfil

**Divisão:**

| | Estadias | Pacientes | Positivos | % de positivos | % das estadias |
|---|---:|---:|---:|---:|---:|
| Treino | 11.537 | 10.105 | 1.049 | 9,09 | 80,0 |
| Teste | 2.884 | 2.528 | 262 | 9,08 | 20,0 |

**Perfil:**

| | Sepse sem choque | Choque séptico |
|---|---:|---:|
| Estadias | 13.110 | 1.311 |
| Idade mediana | 67 | 67 |
| % masculino | 57,1 | 59,0 |
| Duração mediana da UTI | 3,8 dias | 6,7 dias |
| **Mortalidade hospitalar** | 15,4% | **49,5%** |

A mortalidade do choque na coorte (**49,5%**) é bem maior que a de todos os choques no documento 03 (31,1%) e passa dos **40%** do consenso Sepsis-3 [Singer et al. 2016]. Os choques que começam depois de 18h de UTI são os mais graves. Isso dá **validade clínica** à definição usada e à coorte. Nas sepses sem choque da coorte, a mortalidade é de 15,4% (14,1% na primeira execução).

## 5. As duas coortes lado a lado

| | Sepse | Choque séptico |
|---|---:|---:|
| População | Estadias de UTI | Estadias com sepse |
| Estadias com o evento | 41.296 | 9.662 |
| Eventos aproveitados | 2.316 (5,6%) | 1.311 (13,6%) |
| Negativos por positivo | até 10 | até 10 |
| Coorte final | 24.936 | 14.421 |
| % de positivos (pelo desenho) | 9,3 | 9,1 |
| Positivos no treino / no teste | 1.853 / 463 | 1.049 / 262 |
| D de Kolmogorov-Smirnov do `t_pred` | 0,021 | 0,000 |
| `t_pred` mediano dos positivos | 46,3h | 28,8h |
| Mortalidade dos positivos | 22,2% | 49,5% |
| Arquivo | `coorte_sepse_j12_h6.parquet` | `coorte_choque_j12_h6.parquet` |

Com **262 positivos no teste**, o modelo de choque vai ter **intervalos de confiança largos** nas métricas. Vale estimá-los por *bootstrap* na avaliação, e não reportar só o valor pontual.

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

- **Menos negativos.** São até 10 por positivo: 22.620 na sepse (de 44.932 candidatos) e 13.110 no choque (de 30.093 sepses sem choque com intervalo válido). Os candidatos não sorteados saem.
- **A proporção de positivos passa a ser definida pelo desenho**: perto de 1 para 10, ou seja, **~9%**. Ela **não é a prevalência real** do evento. Na avaliação, a AUPRC tem de ser comparada com essa proporção, que é a AUPRC de um modelo que chuta ao acaso. A sensibilidade e a especificidade não dependem dela; o valor preditivo positivo, sim.
- **Por que 10:** é um valor comum em desenhos de caso-controle aninhado. Acima de 5 controles por caso, o ganho de precisão estatística é pequeno, e 10 ainda deixa candidatos suficientes para os `t_pred` mais altos. É um parâmetro do topo do notebook e pode ser testado.
- **Negativos só entre estadias que nunca têm o evento.** No caso-controle aninhado clássico, uma estadia que terá o evento mais tarde também pode servir de controle antes dele. Aqui, os negativos continuam sendo só as estadias **sem** o evento, para manter uma linha por estadia e um rótulo único por estadia.

**O resultado.** Na segunda execução, as distribuições do `t_pred` ficaram praticamente iguais nos dois modelos:

| | Mediana dos negativos | Mediana dos positivos | D de Kolmogorov-Smirnov |
|---|---:|---:|---:|
| Sepse, primeira execução | 18,8h | 46,3h | — |
| **Sepse, conjunto de risco** | **45,0h** | **46,3h** | **0,021** |
| Choque, primeira execução | 21,0h | 28,8h | — |
| **Choque, conjunto de risco** | **28,8h** | **28,8h** | **0,000** |

Na sepse, a pequena diferença que sobra vem dos 85 positivos com `t_pred` a partir de 140,6h, que receberam menos de 10 negativos (seção 3.4).

A opção (d), as janelas deslizantes, continua planejada como a segunda forma de montar os exemplos. Ela resolve o problema por construção **enquanto todas as horas entrarem**. Se os negativos forem subamostrados para aliviar o desbalanceamento, a subamostragem precisa ser uniforme ao longo da estadia, ou o mesmo viés volta.

### 6.2. Vasopressor sem lactato alto em parte das sepses sem choque

Na coorte final, **28,8%** dos negativos receberam vasopressor no período de busca sem lactato alto associado (27,5% das sepses sem choque na primeira execução). Como só metade das estadias tem lactato medido (documento 02, seção 5.1), parte delas pode ser **choque não detectado**: um negativo que deveria ser positivo.

- Na análise principal, a definição **exige o lactato** (decisão 6).
- Na **análise de sensibilidade**, as estadias com `vasopressor_sem_lactato` podem ser (a) **excluídas** dos negativos, para ver se o desempenho muda, ou (b) **reclassificadas** com a definição "sepse + vasopressor", sem o lactato.

### 6.3. Quando a sepse passa a ser "conhecida"

No modelo de choque, o `t_pred` pode ser igual ao t₀ da sepse: nos positivos, o mínimo das horas desde a sepse é 0,3h, e nos negativos, 0,0h. Mas o t₀ é o **primeiro** critério, quase sempre a coleta da cultura. Naquele momento, a equipe ainda não sabia que seria sepse: o antibiótico pode vir até 72h depois, e o SOFA ≥ 2 até 24h depois da suspeita.

- *Consequência:* parte das predições é feita num momento em que o paciente **ainda não tinha** o diagnóstico de sepse, embora a pergunta do modelo seja sobre "pacientes com sepse".
- *Opção:* uma versão mais rígida começaria a avaliação só quando **todos** os critérios da sepse já existem, ou seja, depois do antibiótico **e** do SOFA ≥ 2. Isso tira mais alguns positivos.

### 6.4. Ajustes feitos durante a execução

- **Negativos sem valor sorteável (notebook 02):** a primeira versão supunha que todo negativo comportava algum valor e parava com erro. Na primeira execução, 73 negativos estavam nessa situação: o menor `t_pred` dos positivos é **12,07h**, e não exatamente 12h, porque os horários são contínuos, e estadias sem sepse com duração entre 18h e 18,07h não comportavam nenhum valor. Com o novo sorteio, essas estadias simplesmente não estão em risco para nenhum positivo e entram entre as não sorteadas.
- **Tabela de fluxo (notebook 02):** a tabela da seção 2 passou a mostrar as estadias **elegíveis**. A tabela de fluxo **final**, com os negativos sorteados, fica no fim da seção 5. É ela que vai para o texto.
- **Conferência da divisão:** a regra que compara a proporção de positivos no treino e no teste usava `np.ptp` com `.agg()`, que não funciona nesta versão do pandas. Foi trocada por `max − min`, nos dois notebooks. O limite do notebook 02 passou de 0,5 para **1 ponto**, o mesmo do notebook 03, atribuindo a diferença à variação natural com ~9% de positivos. A causa real era outra (o item seguinte).
- **A divisão não era estratificada:** no notebook 03, a conferência da proporção de positivos falhou (diferença acima de 1 ponto). A causa é um bug do `StratifiedGroupKFold` com `shuffle=True`: ele embaralha a tabela de contagens de classe sem embaralhar junto a identificação dos grupos, então equilibra os folds com contagens de um paciente e atribui outro. A divisão continuava **por paciente**, mas virava um sorteio comum, sem estratificação. Num teste com dados sintéticos do tamanho da coorte do choque, a diferença entre treino e teste chegou a 1,3 ponto com `shuffle=True` e ficou em 0,02 com a correção. Nos dois notebooks, a divisão passou a rodar sem `shuffle`, com os pacientes renumerados em ordem aleatória (pela `SEMENTE`) antes, o que mantém o sorteio reprodutível e a estratificação.
- **Aviso do pandas:** as células que preenchiam as marcações com `fillna(False)` geravam um `FutureWarning` sobre conversão de tipos. Foram trocadas por `.eq(True)`, que dá o mesmo resultado sem o aviso.
- **Dependência:** o `scipy`, usado no teste de Kolmogorov-Smirnov, foi acrescentado explicitamente ao `environment.yml`. Ele já estava instalado, como dependência do scikit-learn.

## 7. Arquivos gerados

Os dois arquivos ficam em `data/02_interim/`, que está no `.gitignore`: **contêm dados de pacientes e não podem ir para o Git**.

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
| `vasopressor_sem_lactato` | | ✓ | Negativo com vasopressor no período de busca |
| `stay_id_par` | ✓ | ✓ | Nos negativos, o `stay_id` do positivo para o qual a estadia foi sorteada (seção 6.1) |
| `split` | ✓ | ✓ | `treino` ou `teste` |

## 8. Quadro de decisões atualizado

As decisões do documento 03 (seção 4.5), com a situação depois desta etapa, e as novas:

| # | Decisão | Situação |
|---|---|---|
| 1 | t₀ da sepse | **Aplicada:** o primeiro entre a suspeita e o SOFA ≥ 2 |
| 2 | Sepses que começam antes ou no início da UTI | **Aplicada:** excluídas no modelo de sepse; o choque passa a ser o modelo principal |
| 3 | Profilaxia e rastreamento | **Pendente.** Marcada nas duas coortes. Pesa menos que o esperado: 12,4% dos positivos da sepse e a mesma proporção nas duas classes do choque (25,3%) |
| 4 | Negativos com suspeita sem disfunção | **Pendente:** avaliar à parte no teste do modelo de sepse |
| 5 | Reposição volêmica | **Aplicada:** omitida; declarar a limitação |
| 6 | Lactato no choque | **Aplicada na análise principal**, com `vasopressor_sem_lactato` marcado para a sensibilidade (seção 6.2) |
| 7 | População do modelo de choque | **Aplicada:** só as sepses |
| 8 | Escores de referência | **Pendente:** calcular o SOFA e o qSOFA no `t_pred` |
| **9** | **Pareamento do momento da predição** | **Nova, aplicada e conferida:** amostragem pelo conjunto de risco, até 10 negativos por positivo (seção 6.1). D de Kolmogorov-Smirnov de 0,021 na sepse e 0,000 no choque |
| **10** | **Início da avaliação no choque** | **Nova, pendente.** A partir do t₀ da sepse (atual) ou só quando todos os critérios da sepse existem (seção 6.3) |
| **11** | **Parâmetros da definição do choque** | **Pendente** (ponderação C6): justificar a tolerância de 6h e o período de 24h antes a 72h depois; testar outros valores |

## 9. Próximas etapas

### 9.1. Antes dos atributos

1. **Feito:** os dois notebooks rodaram de novo, com o novo sorteio e a divisão corrigida. As distribuições do `t_pred` foram conferidas e os números deste documento, atualizados.
2. **Levar ao orientador** as decisões 3, 10 e 11, o pareamento adotado (decisão 9, com a proporção de positivos definida pelo desenho), o tamanho da coorte do choque (1.311 positivos, 262 no teste) e os 28,8% de negativos do choque com vasopressor sem lactato alto (seção 6.2).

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
- **Análises de sensibilidade:** sem suspeita de rotina (decisão 3); choque sem lactato (decisão 6); outros horizontes (4h e 12h) e outros parâmetros do choque (decisão 11).
- **Interpretabilidade** com SHAP nos modelos de árvore.

## 10. Resumo

- **Duas coortes** foram montadas, com um exemplo por estadia, janela de 12h, horizonte de 6h e divisão 80/20 por paciente. Todas as regras do desenho foram conferidas automaticamente.
- **Sepse:** 2.316 positivos e 22.620 negativos (coorte de 24.936). Só **5,6%** das sepses entram, porque, em **56%** delas, o primeiro critério aparece antes da UTI e, em **36%**, nas primeiras 6h. O t₀ antes da UTI vem quase sempre de uma **cultura colhida no pronto-socorro**, e metade desses pacientes já tem SOFA ≥ 2 na primeira hora de UTI. Exigindo os dois critérios, 72% das sepses ainda estão completas nas primeiras 6h.
- **O foco do projeto passa a ser o choque séptico** entre os pacientes com sepse, a piora que acontece dentro da UTI.
- **Choque séptico:** 9.662 estadias com choque (23,4% das sepses). Na coorte, **1.311 positivos** e 13.110 negativos (14.421 estadias), com mortalidade de **49,5%** no choque, contra 15,4% nas sepses sem choque. O choque também costuma começar cedo: 65,6% nas primeiras 6h de UTI.
- **Pareamento:** na primeira execução, os negativos eram avaliados mais cedo na estadia que os positivos (medianas de 18,8h contra 46,3h na sepse). O sorteio foi refeito pela **amostragem pelo conjunto de risco**: até 10 negativos por positivo, em risco no mesmo `t_pred`. A proporção de positivos passa a ser definida pelo desenho (~9%). Na segunda execução, as distribuições ficaram praticamente iguais (D = 0,021 na sepse e 0,000 no choque).
- **Divisão treino/teste:** o `shuffle=True` do `StratifiedGroupKFold` desfazia a estratificação (bug do scikit-learn). Corrigida, a proporção de positivos ficou igual nos dois lados (9,29% e 9,28% na sepse; 9,09% e 9,08% no choque).
- **Pontos de atenção:** 28,8% dos negativos do choque receberam vasopressor sem lactato alto (possíveis choques não detectados); com 262 positivos no teste, as métricas do choque vão ter intervalos de confiança largos.

## Referências citadas
- Johnson, A. E. W., Stone, D. J., Celi, L. A., Pollard, T. J. (2018). The MIMIC Code Repository: enabling reproducibility in critical care research. *Journal of the American Medical Informatics Association*, 25(1):32–39.
- Lubin, J. H., Gail, M. H. (1984). Biased selection of controls for case-control analyses of cohort studies. *Biometrics*, 40(1):63–75.
- Seymour, C. W., Liu, V. X., Iwashyna, T. J. et al. (2016). Assessment of clinical criteria for sepsis: for the Third International Consensus Definitions for Sepsis and Septic Shock (Sepsis-3). *JAMA*, 315(8):762–774.
- Shankar-Hari, M. et al. (2016). Developing a new definition and assessing new clinical criteria for septic shock: for the Third International Consensus Definitions for Sepsis and Septic Shock (Sepsis-3). *JAMA*, 315(8):775–787.
- Singer, M. et al. (2016). The third international consensus definitions for sepsis and septic shock (Sepsis-3). *JAMA*, 315(8):801–810.
