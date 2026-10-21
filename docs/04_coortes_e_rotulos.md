# Etapa 2: coortes e rótulos dos modelos de choque séptico e de sepse

> Continuação dos documentos [01](01_coleta_e_validacao_dos_dados.md), [02](02_exploracao_das_tabelas.md) e [03](03_variaveis_alvo_e_escores.md). Registra o que foi feito nos notebooks [`02_coorte_e_rotulos_sepse.ipynb`](../notebooks/02_coorte_e_rotulos_sepse.ipynb) e [`03_coorte_e_rotulos_choque.ipynb`](../notebooks/03_coorte_e_rotulos_choque.ipynb): **quais estadias entram** em cada modelo, **em que momento** cada uma é avaliada, **qual é o rótulo** e como os dados foram divididos em treino e teste. Também reúne **todas as decisões** de desenho tomadas até aqui (seção 3).
>
> Todos os números são **agregados** da MIMIC-IV v3.1 carregada no projeto, com janela de observação de 12h, horizonte de 6h e a definição de sepse da análise principal (seção 3.2). Nenhum registro individual é mostrado.

## 1. Objetivo

O documento 03 definiu os dois alvos do projeto e as ponderações sobre cada um. Esta etapa coloca as decisões em prática e produz, para cada modelo, uma **tabela com uma linha por estadia**:

| Coluna | Pergunta que responde |
|---|---|
| Identificadores | Qual estadia, de qual paciente? |
| `t_pred` | **Quando** o modelo avalia o paciente? |
| `rotulo` | O evento acontece no horizonte de 6h depois do `t_pred` (1) ou não (0)? |
| `split` | A estadia é de **treino** ou de **teste**? |
| Marcações | A estadia sai em alguma análise de sensibilidade? |

Ainda **não há atributos nem modelos**. No pipeline do [documento 01](01_coleta_e_validacao_dos_dados.md) (seção 2), esta etapa conclui o **pré-processamento**: define a coorte, o tempo zero dos eventos e a variável alvo.

### 1.1. O foco no choque séptico

Na maior parte das sepses, os critérios aparecem **antes da UTI ou nas primeiras horas dela** (seção 5.2). Para esses pacientes, não há histórico dentro da UTI antes do evento, e um modelo que prevê o **início da sepse** só serve para uma minoria.

A **piora** desses pacientes, a evolução para **choque séptico**, acontece dentro da UTI. Por isso, o **modelo principal** do projeto prevê o choque séptico **entre os pacientes com sepse** (decisões 2 e 7). O modelo de sepse continua, como complementar.

## 2. O desenho comum aos dois notebooks

Os dois notebooks seguem o mesmo roteiro. Só mudam a população, o evento e as regras do momento da predição.

### 2.1. Um exemplo por estadia

Cada estadia gera **uma única linha** ([documento 02](02_exploracao_das_tabelas.md), seção 4.11, forma "a"). A janela de observação são as 12h antes do momento da predição (`t_pred`):

```
positivo:   entrada ──────[ janela 12h ]t_pred[ horizonte 6h ]t₀──────── saída    → rótulo 1
negativo:   entrada ──────[ janela 12h ]t_pred[ horizonte 6h ]─────────── saída    → rótulo 0
                                          ▲
                        o mesmo t_pred de um positivo (seção 3.3)
```

- **Positivos:** `t_pred = t₀ − 6h`, desde que a janela de 12h caiba **dentro da UTI**. Os eventos que começam cedo demais são **excluídos**, e não tratados como negativos: são eventos verdadeiros, e entrar com rótulo 0 ensinaria o modelo a errar.
- **Negativos:** não têm t₀. Cada um recebe o `t_pred` de um positivo, sorteado entre as estadias que ainda estavam em risco naquele momento (seção 3.3).

A forma das **janelas deslizantes** (documento 02, seção 4.11, forma "b") fica para depois. Ela reaproveita as mesmas coortes.

### 2.2. Parâmetros no topo

Todas as escolhas que podem mudar ficam na primeira célula de cada notebook: janela (`JANELA_H = 12`), horizonte (`HORIZONTE_H = 6`), semente dos sorteios (`SEMENTE = 42`), negativos por positivo (`K_NEGATIVOS = 10`), definição da sepse (`DEFINICAO_SEPSE`) e, no notebook 03, os parâmetros do choque e o início da avaliação (`INICIO_AVALIACAO`). As análises de sensibilidade das decisões 3 e 10 são feitas mudando um parâmetro e rodando o notebook de novo. A da decisão 6 é um filtro na coorte salva.

O nome do arquivo de saída inclui a definição da sepse, a janela e o horizonte (por exemplo, `coorte_choque_physionet_j12_h6.parquet`), para um experimento não sobrescrever o outro. A semente fixa garante que o sorteio é **reprodutível**.

### 2.3. Divisão treino/teste por paciente

A divisão é feita **uma vez só**, no fim de cada notebook, e salva junto com a coorte:

- **por paciente** (`subject_id`): todas as estadias de um paciente ficam do mesmo lado, para o modelo não acertar por reconhecer o paciente ([documento 02](02_exploracao_das_tabelas.md), seção 6.6);
- **estratificada:** a proporção de positivos fica igual nos dois lados;
- **80/20:** o `StratifiedGroupKFold` do scikit-learn divide os pacientes em 5 partes, e a primeira vira o teste.

O `StratifiedGroupKFold` roda **sem** `shuffle`. Na versão instalada (1.7.2), o `shuffle=True` embaralha a tabela de contagens de classe sem embaralhar junto a identificação dos grupos: a divisão continua por paciente, mas deixa de ser estratificada (num teste com dados sintéticos do tamanho da coorte do choque, a diferença de positivos entre treino e teste chegou a 1,3 ponto). O sorteio é feito antes, dando a cada paciente um número aleatório que serve de grupo. O mesmo cuidado vale para a validação cruzada do notebook 05.

O **conjunto de teste fica guardado** até o fim da modelagem. As divisões dos dois notebooks são **independentes**.

### 2.4. Conferências

Cada seção dos notebooks termina com um bloco **"O que conferir"**, com os números de referência. No fim, uma célula verifica automaticamente as **regras do desenho**: uma linha por estadia, janela e horizonte dentro da UTI, cada negativo com o `t_pred` do seu par, nenhum paciente nos dois lados da divisão, proporção de positivos igual no treino e no teste etc. Se alguma regra falhar, o notebook para. Nos dois notebooks, **todas as regras passaram**.

### 2.5. Código compartilhado

| Arquivo | Conteúdo |
|---|---|
| `src/db.py` | Conexão com o PostgreSQL (credenciais do `.env`): `sql()` para consultas, que devolve um DataFrame; `executar()` para comandos como `CREATE TABLE`; e `gravar()`, que grava um DataFrame numa tabela do schema `tcc`, para usar em `JOIN`s |
| `src/sepse.py` | `criar_tabela_sepse`, que cria a tabela de sepse de cada definição no schema `tcc` do banco (seção 3.2) |
| `src/amostragem.py` | `amostrar_conjunto_de_risco`, que sorteia os negativos (seção 3.3) |
| `src/atributos.py` | `resumir_janela` (os resumos de cada janela), `conferir_janela` (para a execução se alguma medição cair fora dela), `LIMITES` e `aplicar_limites` (as faixas fisiológicas) e `consultar_exames` (os exames pelo horário do resultado) |
| `src/modelagem.py` | A divisão em partes por paciente, os modelos e os espaços de busca, a validação cruzada, a seleção de blocos, o ajuste de hiperparâmetros, as métricas, o limiar de alerta, o *bootstrap* por paciente e os valores SHAP (notebooks 05 e 06) |
| `src/graficos.py` | Cores e estilo do matplotlib |

## 3. Decisões

### 3.1. Quadro de decisões

As decisões 1 a 8 vêm das ponderações do [documento 03](03_variaveis_alvo_e_escores.md) (seção 4); as 9 a 12 surgiram na montagem das coortes; as 13 a 18, no cálculo dos atributos e na modelagem.

| # | Decisão | Escolha | Sensibilidade | Referências | Detalhes |
|---|---|---|---|---|---|
| 1 | t₀ da sepse | **Modelo de sepse:** a primeira hora com **SOFA ≥ 2** na janela da suspeita (`sofa_time`). **Modelo de choque:** o **primeiro** entre a suspeita de infecção e o SOFA ≥ 2 | Modelo de sepse com o primeiro dos dois (`T0_SEPSE = "primeiro_criterio"`) | Cohen et al. 2024; Kamran et al. 2024; Reyna et al. 2020 | [Documento 06](06_tempo_zero_da_sepse.md); documento 03, seção 4.2 |
| 2 | Sepses que começam antes ou no início da UTI | Excluídas do modelo de sepse; o **choque** passa a ser o modelo principal | — | — | Documento 03, S1; seção 5.2 |
| 3 | Definição da sepse (profilaxia e rastreamento) | **Estilo PhysioNet 2019:** antibiótico IV mantido por 72h e hemocultura | A `sepsis3` da mimic-code (`DEFINICAO_SEPSE = "mimic"`) | Reyna et al. 2020; Rockenschaub et al. 2023; Rhee et al. 2017; Seymour et al. 2016 | Seção 3.2 |
| 4 | Negativos com suspeita sem disfunção | **Pendente:** avaliar à parte no teste do modelo de sepse | — | — | Documento 03, S4 |
| 5 | Reposição volêmica no choque | **Omitida**; declarar a limitação | — | Singer et al. 2016 | Documento 03, C1 |
| 6 | Lactato no choque | **Exigido** (lactato > 2 mmol/L) | Sem os negativos com vasopressor e nenhum lactato medido | Singer et al. 2016; Shankar-Hari et al. 2016 | Seção 3.5 |
| 7 | População do modelo de choque | **Só as estadias com sepse** | — | — | Documento 03, C4 |
| 8 | Escores de referência | SOFA e qSOFA **no `t_pred`** (a implementar) | — | Vincent et al. 1996; Seymour et al. 2016 | Documento 03, seção 2.9 |
| 9 | Momento da predição dos negativos | **Amostragem pelo conjunto de risco**, até 10 negativos por positivo | — | Lubin e Gail 1984 | Seção 3.3 |
| 10 | Início da avaliação no choque | No **t₀ da sepse**, o primeiro critério | Só com todos os critérios (`INICIO_AVALIACAO = "todos_criterios"`) | — | Seção 3.4 |
| 11 | Parâmetros da definição do choque | **Pendente:** tolerância de 6h entre lactato e vasopressor; busca de 24h antes a 72h depois do t₀ da sepse | Outros valores | A buscar | Documento 03, C6 |
| 12 | Janela do SOFA na definição da sepse | **A da mimic-code:** SOFA ≥ 2 entre 48h antes e 24h depois da suspeita | — | Seymour et al. 2016 | Seção 3.2 |
| 13 | Atraso do resultado dos exames | Os exames entram pelo horário do **resultado** (`storetime` da `labevents`, ligado pelo `specimen_id`); a gasometria, pelo da coleta | — | — | Seção 8.2; documento 02, seção 6.5 |
| 14 | Gasometria no modelo de choque | Entra **sem o lactato** | Sem a gasometria inteira, conferindo com o SHAP | — | Seções 3.5 e 8.2 |
| 15 | Valores fisiologicamente impossíveis | **Descartados** antes do resumo (a medição vira ausente), pelas faixas de `LIMITES` em `src/atributos.py` | — | van de Water et al. 2024 (ricu); Harutyunyan et al. 2019 | Seção 8.2; [resultado 01](resultados/01_linha_de_base_sinais_vitais.md) |
| 16 | SOFA como atributo no modelo de choque | **Sem o componente cardiovascular**, que pontua pelo vasopressor: entram os outros cinco componentes e o `sofa_sem_cardio`. No modelo de sepse, o SOFA entra completo | — | — | Seção 8.2 |
| 17 | Janela dos exames | **24h** antes do `t_pred`, com o resultado liberado antes dele; os outros blocos usam 12h | — | — | Seção 8.2 |
| 18 | Seleção de atributos e ajuste de hiperparâmetros | Seleção progressiva **por blocos** e **busca aleatória** de hiperparâmetros, na validação cruzada do treino | — | Bergstra e Bengio 2012 | Seção 8.3 |

### 3.2. A definição da sepse (decisões 3 e 12)

**O problema.** Na `sepsis3` da mimic-code, qualquer antibiótico com qualquer cultura caracteriza suspeita de infecção. A cefazolina da profilaxia cirúrgica e os swabs de rastreamento de MRSA, procedimentos de rotina, entram como suspeita: **28,6%** das sepses, e a maioria na UTI cardiovascular (documento 03, ponderação S2). Pacientes recém-operados viram "sepse" sem infecção.

**O que a literatura faz.** Os trabalhos que tratam a profilaxia não filtram pelo nome do antibiótico:

| Trabalho | Como trata a profilaxia e o rastreamento |
|---|---|
| Seymour et al. 2016 (validação do Sepsis-3) e a `sepsis3` da mimic-code | Qualquer antibiótico e qualquer cultura, nas janelas de 72h e 24h |
| PhysioNet/CinC Challenge 2019 [Reyna et al. 2020] | Só antibiótico **intravenoso**, administrado por **pelo menos 72h consecutivas**, e só **hemocultura** |
| Rockenschaub et al. 2023 (MIMIC-IV, eICU, HiRID e AUMCdb) | Antibiótico contínuo por **≥ 3 dias** (ou até o óbito), "para excluir antibióticos profiláticos" |
| CDC Adult Sepsis Event [Rhee et al. 2017] | Hemocultura e **pelo menos 4 dias** de antibiótico (menos, em caso de óbito) |
| Johnson et al. 2018 (MIMIC-III) | Exclui os pacientes do serviço de cirurgia cardiotorácica |

**A decisão 3: a definição no estilo do PhysioNet 2019.** A regra da duração elimina a profilaxia, que é curta, qualquer que seja o antibiótico, e mantém a cefazolina usada como tratamento. A regra da hemocultura elimina o rastreamento sem uma lista de amostras.

**Como foi implementado** (`src/sepse.py`). A tabela de sepse é criada pelo próprio projeto, no schema `tcc` do banco, seguindo a lógica da `sepsis3` da mimic-code passo a passo. Só muda o que conta como suspeita:

| | `physionet` (principal) | `mimic` (sensibilidade) |
|---|---|---|
| Antibiótico | Só intravenoso (`IV`, `PB`, `IV DRIP`, `IV BOLUS`, `IV INFUSION`) | Qualquer via, menos tópica, ocular e otológica |
| Duração do antibiótico | Um antibiótico IV ativo em cada um dos 3 dias a partir do início, ou em todos os dias até o óbito | Não exigida |
| Cultura | Só hemocultura (`BLOOD CULTURE` e `BLOOD CULTURE ( MYCO/F LYTIC BOTTLE)`) | Qualquer amostra |
| Janelas, SOFA ≥ 2, antibiótico iniciado na UTI | Iguais | Iguais |

- A duração conta **qualquer antibiótico IV** do paciente, porque a troca de antibiótico é comum.
- A exceção do óbito segue Rhee et al. e Rockenschaub et al. Sem ela, os pacientes mais graves, que morrem nos primeiros dias, sairiam da sepse.
- **Conferência:** a versão `mimic` reproduz a `mimiciv_derived.sepsis3` **exatamente**: as mesmas 41.296 estadias, sem nenhuma diferença nos horários.

**O efeito:**

| | `physionet` | `mimic` |
|---|---:|---:|
| Estadias com sepse | **25.188 (26,7%)** | 41.296 (43,7%) |
| Mortalidade hospitalar das sepses | **25,0%** | 18,1% |
| Suspeita por cefazolina ou rastreamento | **2,5%** | 28,3% |
| Estadias com choque | 5.956 (23,6% das sepses) | 9.662 (23,4%) |
| Mortalidade hospitalar dos choques | **46,1%** | 31,1% |
| Positivos do modelo de choque | **1.124** | 1.311 |
| Positivos do choque na UTI cardiovascular | 109 | 234 |
| Positivos do modelo de sepse | 2.555 | 2.316 |

- **A sepse fica mais grave e mais plausível.** A mortalidade dos choques passa dos **40%** do consenso Sepsis-3 [Singer et al. 2016], o que dá validade clínica à definição. O pós-operatório cardíaco perde peso.
- **O modelo de choque perde 187 positivos (−14%)**. É o custo da definição.
- **O modelo de sepse ganha positivos**, embora haja menos sepses. A suspeita passa a ser marcada pela hemocultura e pelo antibiótico IV mantido, que costumam vir depois das culturas de rotina da admissão, e o t₀ de parte das sepses fica mais tarde.
- **516 estadias estão na `physionet` e não na `mimic`.** Não é erro: a lógica da mimic-code associa cada antibiótico a **uma** cultura, a primeira dentro da janela. Contando só hemoculturas, a cultura associada pode mudar, e com ela a janela em que se procura o SOFA ≥ 2.

**A decisão 12: a janela do SOFA da mimic-code.** O PhysioNet também muda a janela do SOFA (24h antes a 12h depois da suspeita) e exige um **aumento** de 2 pontos. Aqui ficaram a janela de 48h antes a 24h depois e o SOFA ≥ 2 do estudo de validação do Sepsis-3 [Seymour et al. 2016], por três motivos: a única diferença entre as definições fica sendo a suspeita de infecção; as janelas são as do Sepsis-3; e o modelo de choque quase não muda (1.124 positivos com a janela atual, 1.119 com a do PhysioNet e 1.062 com a janela e o aumento de 2 pontos, medidos com consultas agregadas).

**Limitações:**
- A duração vem das **prescrições**, não das administrações (`emar`), como na mimic-code. Rockenschaub et al. usaram administrações quando disponíveis.
- Saber que o antibiótico durou 72h exige olhar 72h para frente. Isso vale para o **rótulo**, que é o gabarito, e nunca para os atributos.

### 3.3. O momento da predição dos negativos (decisão 9)

**O problema.** Os negativos não têm t₀, e o `t_pred` deles precisa ficar em **horas parecidas da estadia** com o dos positivos. Os atributos da janela mudam ao longo da estadia: as primeiras horas de UTI têm recuperação pós-operatória, sedação, mais exames e sinais vitais instáveis. Se os negativos forem avaliados sobretudo no começo e os positivos mais tarde, o modelo aprende a reconhecer **"começo × meio da estadia"**, e não o evento ([documento 02](02_exploracao_das_tabelas.md), seção 4.11).

A primeira versão sorteava, **para cada negativo**, um dos `t_pred` dos positivos que coubesse na estadia. Os valores altos só cabem em estadias longas, e as estadias sem o evento são curtas: a mediana do `t_pred` ficou em **18,8h nos negativos e 46,3h nos positivos** no modelo de sepse, e em 21,0h e 28,8h no de choque.

**A decisão: amostragem pelo conjunto de risco**, o desenho clássico de caso-controle aninhado [Lubin e Gail 1984]. O sorteio é invertido: para cada positivo com `t_pred = h`, sorteiam-se até `K_NEGATIVOS = 10` estadias sem o evento que estavam **em risco** em *h*, e cada uma recebe o mesmo `t_pred = h`:

```
positivo com t_pred = 40h:       entrada ───────────────── 40h ── 46h ──── saída
                                                             │
negativos em risco em 40h:       entrada ─────────────────── │ ──────── saída   ✓ pode ser sorteado
                                 entrada ─────────────────── │ ── saída         ✓ (saída depois de 46h)
                                 entrada ────────── saída    │                  ✗ já saiu da UTI
```

O "em risco" segue as regras de cada modelo: no de sepse, a estadia precisa estar na UTI até *h* + 6h; no de choque, *h* precisa cair no intervalo válido da sepse sem choque (seção 4.3).

Detalhes da implementação (`src/amostragem.py`):
- **Sem reposição:** cada estadia é sorteada no máximo uma vez, para manter **uma linha por estadia**.
- **Os positivos com menos candidatos são atendidos primeiro.** Os `t_pred` altos só têm estadias longas em risco, que são poucas. Empates são desfeitos por sorteio, com a semente fixa.
- **Se faltar candidato**, o positivo recebe os que houver.
- **Rastreabilidade:** cada negativo guarda o `stay_id` do positivo para o qual foi sorteado (`stay_id_par`).

**Consequências:**
- **A proporção de positivos passa a ser definida pelo desenho:** perto de 1 para 10, ou seja, **~9%**. Ela **não é a prevalência real**. Na avaliação, a AUPRC tem de ser comparada com essa proporção, que é a AUPRC de um modelo que chuta ao acaso.
- **Por que 10:** é um valor comum em caso-controle aninhado. Acima de 5 controles por caso, o ganho de precisão estatística é pequeno, e 10 ainda deixa candidatos suficientes para os `t_pred` mais altos.
- **Negativos só entre estadias que nunca têm o evento**, para manter um rótulo único por estadia.

**O resultado:** as distribuições do `t_pred` ficaram praticamente iguais.

| | Mediana dos negativos | Mediana dos positivos | D de Kolmogorov-Smirnov |
|---|---:|---:|---:|
| Choque | 32,7h | 32,7h | **0,000** |
| Sepse | 58,6h | 59,7h | **0,012** |

Na sepse, a pequena diferença vem dos 64 positivos com `t_pred` a partir de 124,3h, que receberam menos de 10 negativos.

### 3.4. O início da avaliação no choque (decisão 10)

No modelo de choque, o paciente só pode ser avaliado depois que **tem sepse**. Mas o t₀ da sepse é o **primeiro** critério, quase sempre a coleta da cultura; o antibiótico e o SOFA ≥ 2 podem vir horas depois. Na mediana, os três critérios se completam **11,5h** depois do t₀ da sepse.

| Início da avaliação | Positivos do choque |
|---|---:|
| **Desde o t₀ da sepse, o primeiro critério** | **1.124** |
| Só com todos os critérios (cultura, antibiótico e SOFA ≥ 2) | 684 (−39%) |

**61,7% dos choques** começam antes de os três critérios estarem presentes: o paciente fica hipotenso, colhe a cultura, mede o lactato e começa o vasopressor e o antibiótico nas mesmas horas. O choque costuma vir **junto com** o diagnóstico de sepse, não depois dele.

**A decisão: a avaliação começa no t₀ da sepse.** A versão rígida deixaria só 684 positivos, cerca de 137 no teste. O texto precisa deixar claro que a população é de **pacientes com suspeita de infecção que depois se confirmaram como sepse**: a entrada na coorte depende de fatos posteriores ao `t_pred` (o antibiótico prescrito e mantido por 72h, o SOFA ≥ 2). No hospital, o modelo seria aplicado a todos os pacientes com suspeita, e o desempenho medido aqui pode não valer integralmente para essa população maior.

A versão rígida fica como análise de sensibilidade, no parâmetro `INICIO_AVALIACAO = "todos_criterios"` do notebook 03, que salva em `coorte_choque_physionet_todos_criterios_j12_h6.parquet`.

### 3.5. O lactato no choque (decisão 6)

O lactato não é medido em todos os pacientes. Um choque de verdade, sem lactato pedido, vira negativo. Em todas as 25.188 sepses:

| Grupo | Estadias | % das sepses | Mortalidade hospitalar |
|---|---:|---:|---:|
| Choque (vasopressor + lactato > 2) | 5.956 | 23,6 | 46,1% |
| Vasopressor, lactato > 2, mas a mais de 6h do vasopressor | 373 | 1,5 | 34,0% |
| Vasopressor, lactato medido e sempre ≤ 2 | 3.891 | 15,4 | 21,9% |
| Vasopressor, **nenhum lactato medido** | 1.505 | 6,0 | **15,1%** |
| Sem vasopressor | 13.463 | 53,5 | 17,4% |

- **O vasopressor com lactato medido e normal não é choque séptico** pelo Sepsis-3. O consenso separou esse grupo de propósito, porque ele tem mortalidade menor: 30,1% contra 42,3% com lactato > 2, ajustadas por risco [Shankar-Hari et al. 2016]. O rótulo 0 está **correto**.
- **Só o grupo sem nenhum lactato medido tem rótulo incerto.** Mas a mortalidade dele (15,1%) é menor até que a de quem não recebeu vasopressor. Se houvesse muitos choques não detectados ali, ela ficaria perto dos 46%.
- Os 373 com lactato alto longe do vasopressor dependem da tolerância de 6h (decisão 11).

**A decisão: a análise principal exige o lactato.** Na análise de sensibilidade, **saem da coorte** as sepses sem choque que receberam vasopressor e não tiveram **nenhum** lactato medido no período de busca (coluna `vasopressor_sem_lactato_medido`). Elas não viram positivas; só deixam de contar como negativas. Na coorte, são **830 dos 11.240 negativos (7,4%)**, e a coorte da sensibilidade fica com 11.534 estadias e os mesmos 1.124 positivos. A sensibilidade é um filtro na coorte salva, mantendo a mesma divisão treino/teste.

A alternativa de definir o choque como "sepse + vasopressor", sem o lactato, foi descartada: ela muda o evento previsto para "vai precisar de vasopressor" e inclui os 3.891 com lactato normal, que o Sepsis-3 diz explicitamente que não são choque.

**O que a sensibilidade não resolve: o viés de medição.** Para ser positivo, alguém precisa ter **pedido** o lactato, e o médico pede quando já está preocupado. O modelo pode aprender a reconhecer a preocupação da equipe, e não a fisiologia do choque, se os atributos carregarem sinais do tipo "uma gasometria foi colhida na janela" (o lactato vem na mesma tabela `bg` do pH, da PaO₂ e do bicarbonato) ou "muitos exames foram pedidos". Isso se trata na escolha dos atributos do notebook 04.

## 4. Modelo de choque séptico (notebook 03, principal)

### 4.1. A pergunta e a definição do choque

> **Este paciente com sepse vai evoluir para choque séptico nas próximas 6 horas?**

A população são **só as estadias com sepse**, e os negativos são as **sepses sem choque** (decisão 7). A mimic-code não tem uma tabela de choque séptico; ele é derivado no notebook:

| Critério do Sepsis-3 | Como foi identificado | Tabela |
|---|---|---|
| Sepse | A estadia está na tabela de sepse (seção 3.2) | `tcc.sepsis3_physionet` |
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

**Resultado:** **5.956 estadias com choque séptico**, **23,6%** das 25.188 sepses.

### 4.2. Quando o choque começa

| t₀ do choque em relação à entrada na UTI | Estadias | % |
|---|---:|---:|
| Primeiras 6h | 3.412 | 57,3 |
| 6 a 18h | 1.267 | 21,3 |
| 18 a 72h | 1.067 | 17,9 |
| Mais de 72h | 210 | 3,5 |

O choque vem, na mediana, **7,0h depois do t₀ da sepse**. Como a sepse, ele também costuma começar **cedo**: mais da metade nas primeiras 6h de UTI. Muitos pacientes **chegam em choque**, e esses casos saem da coorte por falta de histórico.

### 4.3. Quem entra

**Positivos:** `t_pred = t₀ do choque − 6h`, desde que a janela de 12h caiba dentro da UTI (`t_pred ≥ 12h`) e o paciente **já tenha sepse** no momento da predição (`t_pred ≥ t₀ da sepse`, decisão 10).

**Negativos:** para cada positivo com `t_pred = h`, o notebook sorteia até 10 sepses sem choque **em risco** em *h* (seção 3.3). Uma sepse sem choque está em risco em *h* se *h* cai no seu intervalo válido:

```
entrada        max(12h, t₀ da sepse)                     min(saída, t₀ da sepse + 72h) − 6h
   │                   │◀──────── em risco neste trecho ─────▶│
```

O início segue as mesmas regras dos positivos. O fim garante que o horizonte termina **dentro da UTI** e **dentro do período em que o choque foi procurado**: depois das 72h, a ausência de choque não foi verificada.

| Etapa | Estadias |
|---|---:|
| Estadias de UTI com sepse | 25.188 |
| Com 18 anos ou mais | 25.188 |
|     com choque séptico | 5.956 |
|     sem choque séptico | 19.232 |
| (−) Choque antes de 18h de UTI ou antes de 6h depois do t₀ da sepse | −4.832 |
| (−) Sepse sem choque com o intervalo válido vazio | −832 |
| (−) Sepse sem choque não sorteada (até 10 negativos por positivo) | −7.160 |
| **Coorte final** | **12.364** |
| positivos (rótulo 1) | 1.124 |
| negativos (rótulo 0) | 11.240 |

- **18,9%** dos choques entram na coorte. Todos os 1.124 positivos receberam os 10 negativos, e os positivos são **9,1%** da coorte.
- O filtro de idade não tira ninguém, porque a MIMIC-IV só tem adultos. Ele aparece na tabela para o critério ficar explícito na metodologia.

### 4.4. O momento da predição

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

- **Horas desde a entrada:** as distribuições são **iguais** (D = 0,000).
- **Horas desde o t₀ da sepse:** não são pareadas, mas ficaram próximas (D = **0,069**). Na mediana, os negativos são avaliados **2,2h mais tarde** em relação à sepse. A diferença é pequena, mas é uma pista que o modelo poderia usar: os atributos da janela mudam com o tempo desde a sepse (o tratamento já começou, por exemplo). Vale acompanhar no notebook 04; se pesar, uma alternativa é parear por essa medida.

### 4.5. Vasopressor, lactato e UTI de entrada

| Grupo | % com vasopressor no período de busca | % com lactato medido no período de busca |
|---|---:|---:|
| Sepse sem choque (negativos) | 32,1 | 68,4 |
| Choque séptico (positivos) | 99,0 | 100,0 |

- Quase todos os positivos têm vasopressor no período de busca, porque ele faz parte da definição. O 1,0% restante tem o vasopressor começando logo depois do fim da busca, dentro da tolerância de 6h.
- Dos negativos, **2.781 (24,7%)** tiveram vasopressor com lactato medido (rótulo 0 correto) e **830 (7,4%)** tiveram vasopressor e nenhum lactato medido (rótulo incerto, seção 3.5).

**Por UTI de entrada**, entre os positivos:

| UTI de entrada | Positivos | % dos positivos da coorte | % de positivos nas estadias da UTI |
|---|---:|---:|---:|
| Clínica (MICU) | 410 | 36,5 | 10,1 |
| Clínica/cirúrgica (MICU/SICU) | 179 | 15,9 | 6,4 |
| Coronariana (CCU) | 161 | 14,3 | 14,1 |
| Cirúrgica (SICU) | 141 | 12,5 | 8,7 |
| Cardiovascular (CVICU) | 109 | 9,7 | 15,7 |
| Trauma (TSICU) | 95 | 8,5 | 8,0 |
| Neurológicas | 14 | 1,2 | 1,9 |

A UTI clínica concentra mais de um terço dos positivos. A UTI cardiovascular ainda tem a maior proporção de positivos entre as UTIs grandes (15,7%), seguida de perto pela coronariana (14,1%), mas pesa pouco no total: a vasoplegia do pós-operatório cardíaco (documento 03, ponderação C2) ficou menos relevante com a definição da sepse.

### 4.6. Divisão e perfil

| | Estadias | Pacientes | Positivos | % de positivos | % das estadias |
|---|---:|---:|---:|---:|---:|
| Treino | 9.891 | 8.593 | 899 | 9,09 | 80,0 |
| Teste | 2.473 | 2.158 | 225 | 9,10 | 20,0 |

| | Sepse sem choque | Choque séptico |
|---|---:|---:|
| Estadias | 11.240 | 1.124 |
| Idade mediana | 67 | 66 |
| % masculino | 57,2 | 59,7 |
| Duração mediana da UTI | 4,6 dias | 7,6 dias |
| **Mortalidade hospitalar** | 19,2% | **56,2%** |

A mortalidade do choque na coorte (**56,2%**) é maior que a de todos os choques da definição (46,1%) e passa com folga dos **40%** do consenso Sepsis-3 [Singer et al. 2016]: os choques que começam depois de 18h de UTI são os mais graves. A **duração da estadia** e a mortalidade são só descrição e nunca podem virar atributos ([documento 02](02_exploracao_das_tabelas.md), seção 6.1).

Com **225 positivos no teste**, as métricas vão ter **intervalos de confiança largos**. Vale estimá-los por *bootstrap* na avaliação.

## 5. Modelo de sepse (notebook 02, complementar)

> **Atenção:** os números desta seção são da versão anterior do notebook 02, com o t₀ no **primeiro** entre a suspeita e o SOFA ≥ 2. O t₀ do modelo de sepse passou a ser o `sofa_time` (decisão 1, [documento 06](06_tempo_zero_da_sepse.md)), e eles serão atualizados quando o notebook 02 for executado de novo. Ficam aqui como o resultado da análise de sensibilidade (`T0_SEPSE = "primeiro_criterio"`).

### 5.1. Coorte e rótulos

Para ter uma janela de 12h dentro da UTI e ainda 6h de antecedência, o t₀ da sepse precisa estar a pelo menos **18h** da entrada.

| Etapa | Estadias |
|---|---:|
| Estadias de UTI na MIMIC-IV | 94.458 |
| Com 18 anos ou mais | 94.458 |
| Estadias com sepse | 25.188 |
| (−) Sepse com t₀ antes de 18h de UTI | −22.633 |
| (−) Sem sepse e com menos de 18h de UTI | −8.976 |
| **Elegíveis** | **62.849** |
| positivos (rótulo 1) | 2.555 |
| candidatos a negativo | 60.294 |
| (−) Candidatos não sorteados (até 10 negativos por positivo) | −35.131 |
| **Coorte final** | **27.718** |
| positivos (rótulo 1) | 2.555 |
| negativos (rótulo 0) | 25.163 |

Só **10,1%** das sepses entram na coorte. O modelo prevê as **sepses que surgem durante a UTI**, um grupo diferente da sepse em geral (em boa parte, infecções adquiridas na própria UTI). Isso precisa estar claro no texto. Os positivos são **9,2%** da coorte, uma proporção definida pelo desenho.

### 5.2. As sepses que começam antes da UTI

"Sepse antes da UTI" não quer dizer que o paciente não foi para a UTI: a tabela de sepse só tem estadias de UTI. O que cai antes da entrada é o **t₀**, o primeiro dos critérios.

| t₀ em relação à entrada na UTI | Estadias | % |
|---|---:|---:|
| Antes da entrada | 14.305 | 56,8 |
| 0 a 6h | 7.493 | 29,7 |
| 6 a 18h | 835 | 3,3 |
| **18h ou mais (coorte)** | **2.555** | **10,1** |

- **O t₀ fica antes da UTI por causa da hemocultura.** Nas sepses com t₀ antes da entrada, a cultura foi colhida antes em 99,5% dos casos, o SOFA ≥ 2 em 1,6% e o antibiótico em nenhum, porque só contam as prescrições iniciadas na UTI. Na mediana, a cultura foi colhida **4,5h antes** da entrada.
- **A maioria vem do pronto-socorro:** 68,6% das sepses com t₀ antes da entrada, contra 42,1% das da coorte (pela última unidade da internação antes da UTI, na tabela `transfers`). No grupo de 0 a 6h, um terço não tem registro de unidade anterior, o que sugere admissão direta na UTI.
- **Metade chega com disfunção orgânica:** 54,1% das sepses com t₀ antes da entrada e 56,9% das de 0 a 6h já têm SOFA ≥ 2 na primeira hora de UTI, contra 40,5% da coorte. Esse número é provavelmente **subestimado**, porque os componentes do SOFA sem medição valem zero.

Isso não quer dizer que os pacientes chegam com a sepse completa: só **0,6%** têm os dois critérios antes da entrada. Mas, mesmo exigindo os dois critérios, **67,6%** das sepses estão completas antes da UTI ou nas primeiras 6h. Para esses pacientes, há pouco ou nenhum histórico dentro da UTI antes do evento, e prever o início da sepse não faz sentido. É o argumento para o foco no choque séptico (seção 1.1).

### 5.3. Momento da predição, divisão e perfil

| Momento da predição (horas desde a entrada) | Negativos | Positivos |
|---|---:|---:|
| Percentil 25 | 29,8 | 30,2 |
| **Mediana** | **58,6** | **59,7** |
| Percentil 75 | 111,7 | 114,7 |
| Percentil 90 | 176,9 | 183,0 |

- D de Kolmogorov-Smirnov de **0,012**. **2.491** dos 2.555 positivos receberam os 10 negativos; os 64 restantes, todos com `t_pred` a partir de 124,3h, receberam menos (7 nenhum).

| | Estadias | Pacientes | Positivos | % de positivos | % das estadias |
|---|---:|---:|---:|---:|---:|
| Treino | 22.174 | 19.103 | 2.044 | 9,22 | 80,0 |
| Teste | 5.544 | 4.774 | 511 | 9,22 | 20,0 |

| | Negativos | Positivos |
|---|---:|---:|
| Estadias | 25.163 | 2.555 |
| Idade mediana | 67 | 66 |
| % masculino | 55,7 | 59,1 |
| Duração mediana da UTI | 3,3 dias | 13,8 dias |
| Mortalidade hospitalar | 7,6% | **27,2%** |

## 6. As duas coortes lado a lado

| | Choque séptico (principal) | Sepse (complementar) |
|---|---:|---:|
| População | Estadias com sepse | Estadias de UTI |
| Estadias com o evento | 5.956 | 25.188 |
| Eventos aproveitados | 1.124 (18,9%) | 2.555 (10,1%) |
| Coorte final | 12.364 | 27.718 |
| % de positivos (pelo desenho) | 9,1 | 9,2 |
| Positivos no treino / no teste | 899 / 225 | 2.044 / 511 |
| D de Kolmogorov-Smirnov do `t_pred` | 0,000 | 0,012 |
| `t_pred` mediano dos positivos | 32,7h | 59,7h |
| Mortalidade dos positivos | 56,2% | 27,2% |
| Arquivo | `coorte_choque_physionet_j12_h6.parquet` | `coorte_sepse_physionet_j12_h6.parquet` |

## 7. Arquivos gerados

Os arquivos ficam em `data/02_interim/`, que está no `.gitignore`: **contêm dados de pacientes e não podem ir para o Git**. O nome segue o padrão `coorte_{modelo}_{definição}_j{janela}_h{horizonte}.parquet`. As análises de sensibilidade geram arquivos próprios quando o notebook roda com outro parâmetro (por exemplo, `coorte_choque_mimic_j12_h6.parquet`).

As tabelas de sepse ficam no próprio banco, no schema `tcc` (`tcc.sepsis3_physionet` e, se a sensibilidade for rodada, `tcc.sepsis3_mimic`), recriadas pelos notebooks a cada execução.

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
| `vasopressor_sem_lactato_medido` | | ✓ | Negativo com vasopressor e nenhum lactato medido: sai na sensibilidade da decisão 6 |
| `stay_id_par` | ✓ | ✓ | Nos negativos, o `stay_id` do positivo para o qual a estadia foi sorteada |
| `split` | ✓ | ✓ | `treino` ou `teste` |

## 8. Próximas etapas

### 8.1. Pendências

- **Decisão 11:** justificar com a literatura a tolerância de 6h e o período de busca do choque, e escolher os valores a testar.
- **Decisão 4:** confirmar se a avaliação à parte dos negativos com suspeita sem disfunção continua no escopo, já que o modelo de sepse é o complementar.
- **Levar ao orientador:** a definição da sepse (decisão 3), o início da avaliação no choque (decisão 10, com a população "suspeita que se confirmou como sepse"), o pareamento (decisão 9, com a proporção de positivos definida pelo desenho) e o tamanho da coorte do choque (1.124 positivos, 225 no teste).

### 8.2. Notebook 04: atributos

O notebook [`04_atributos.ipynb`](../notebooks/04_atributos.ipynb) lê as duas coortes e calcula seis blocos de atributos para cada janela. As janelas são gravadas no banco (`tcc.janelas_atributos`), e o recorte das medições é feito por `JOIN`. Cada bloco é salvo num arquivo por coorte em `data/02_interim/` (`atributos_{bloco}_{modelo}_physionet_j12_h6.parquet`).

| Bloco | Variáveis | Janela | Atributos |
|---|---|---|---:|
| `vitais` | FC, PAS, PAD, PAM, FR, temperatura, SpO₂, Glasgow | 12h | 48 |
| `exames` | 23 variáveis de química, hemograma, coagulação, enzimas e gasometria, pelo horário do **resultado** (decisão 13) | 24h (decisão 17) | 138 |
| `urina` | Débito urinário: soma, mL/h, mL/kg/h e número de registros | 12h | 4 |
| `sofa` | Seis componentes, total, total sem o cardiovascular e as variações em 12h | Até o `t_pred` | 10 |
| `demografia` | Idade, sexo, peso, tempo de internação antes da UTI, UTI de entrada | Conhecidos no `t_pred` | 12 |
| `tratamentos` | Ventilação invasiva, suporte não invasivo, vasopressor | 12h | 6 |

Cada variável dos blocos `vitais` e `exames` é resumida em número de medições, média, mínimo, máximo, último valor e tendência. Em todas as etapas, uma conferência automática para a execução se houver **alguma medição com horário ≥ `t_pred`**, e os valores fora das faixas fisiológicas são descartados antes do resumo (decisão 15).

**Atributos proibidos**, por modelo (os blocos são os mesmos; cada notebook de modelagem retira os seus):

| Proibido | Choque | Sepse | Motivo |
|---|:---:|:---:|---|
| Óbito, tempo de UTI e de internação, alta | ✓ | ✓ | Só conhecidos no fim (vazamento 1 do documento 02) |
| Códigos CID e Charlson da internação atual | ✓ | ✓ | Atribuídos na alta (vazamento 2) |
| Antibióticos, culturas, colunas da tabela de sepse | ✓ | ✓ | Definem a sepse (vazamento 3) |
| Lactato, vasopressor e componente cardiovascular do SOFA (com o total) | ✓ | | Definem o choque (documento 03, C5; decisão 16) |
| `first_day_*`, `sapsii` | ✓ | ✓ | Resumem as primeiras 24h, que podem estar no futuro (vazamento 4) |
| Horas desde a entrada na UTI e desde o início da sepse | ✓ | ✓ | Variáveis do desenho da coorte |

No modelo de choque, a PAM pode entrar: a hipotensão leva ao vasopressor, mas não é critério do rótulo. A gasometria entra **sem o lactato** (decisão 14). Mas o excesso de base, o bicarbonato e o ânion gap acompanham a acidose lática e funcionam, em parte, como **substitutos do lactato**: a análise de sensibilidade sem a gasometria e sem esses marcadores mostra quanto o modelo depende deles.

### 8.3. Notebooks 05 e 06: modelos

[`05_modelos_choque.ipynb`](../notebooks/05_modelos_choque.ipynb) (choque, principal) e [`06_modelos_sepse.ipynb`](../notebooks/06_modelos_sepse.ipynb) (sepse, complementar) têm o mesmo roteiro; só mudam a coorte e os atributos proibidos. Tudo, menos a avaliação final, usa só o treino, com validação cruzada em 5 partes por paciente (seção 2.3):

1. **Linha de base:** Regressão Logística, Random Forest, XGBoost e LightGBM, com os hiperparâmetros padrão e todos os atributos permitidos.
2. **Seleção de blocos** (decisão 18): seleção progressiva dos blocos de atributos pela AUPRC de um LightGBM padrão; um bloco entra se aumentar a AUPRC em pelo menos 0,002.
3. **Ajuste de hiperparâmetros** (decisão 18): busca aleatória com 25 combinações por modelo, nos blocos escolhidos, com a AUPRC como critério. A regressão logística testa a penalidade L1, que zera os coeficientes dos atributos que não ajudam.
4. **Comparação** com a linha de base e com o **qSOFA e o SOFA no `t_pred`** (decisão 8); limiar de alerta com 80% de sensibilidade; SHAP do melhor modelo de árvore.
5. **Avaliação no teste**, uma vez só, no fim, com intervalos de confiança por *bootstrap* de pacientes.

Como a seleção de blocos e o ajuste usam as mesmas partes da validação cruzada, a AUPRC da validação cruzada dos modelos ajustados é um pouco otimista; a estimativa sem esse viés é a do teste. Os experimentos são registrados no **MLflow**. O cenário completo está no [documento 05](05_cenario_do_modelo.md).

### 8.4. Depois

- **Janelas deslizantes** hora a hora, com as mesmas funções de atributos, e os cuidados do [documento 02](02_exploracao_das_tabelas.md) (seção 4.11), inclusive com a subamostragem dos negativos.
- **Análises de sensibilidade:** sepse pela definição da mimic-code (decisão 3); choque sem os negativos com vasopressor e nenhum lactato medido (decisão 6); avaliação só com todos os critérios da sepse (decisão 10); choque sem a gasometria e sem os marcadores de acidose (decisão 14); outros horizontes (4h e 12h) e outros parâmetros do choque (decisão 11).
- **Interpretabilidade** com SHAP no conjunto de teste, junto com a avaliação final.

## 9. Resumo

- **Duas coortes**, com um exemplo por estadia, janela de 12h, horizonte de 6h e divisão 80/20 por paciente, estratificada. Todas as regras do desenho foram conferidas automaticamente.
- **Sepse no estilo do PhysioNet 2019** (decisão 3): antibiótico IV mantido por 72h e hemocultura, o que tira a profilaxia cirúrgica e o rastreamento. São 25.188 sepses, com mortalidade de 25,0%, e 5.956 choques, com 46,1%. A `sepsis3` da mimic-code fica como análise de sensibilidade.
- **Choque séptico (modelo principal):** 1.124 positivos e 11.240 negativos (12.364 estadias), com mortalidade de **56,2%** no choque e 19,2% na sepse sem choque. A avaliação começa no t₀ da sepse (decisão 10).
- **Sepse (modelo complementar):** 2.555 positivos e 25.163 negativos (27.718 estadias). Só 10,1% das sepses entram: na maioria, os critérios aparecem antes da UTI ou nas primeiras 6h.
- **Negativos pelo conjunto de risco** (decisão 9): até 10 por positivo, no mesmo `t_pred`. As distribuições do `t_pred` ficaram iguais (D = 0,000 no choque e 0,012 na sepse), e a proporção de positivos (~9%) é definida pelo desenho.
- **Pontos de atenção:** 830 negativos do choque (7,4%) têm rótulo incerto por falta de lactato e saem na sensibilidade da decisão 6; as horas desde a sepse, não pareadas, diferem um pouco entre as classes (D = 0,069); e, com 225 positivos no teste, as métricas do choque vão ter intervalos de confiança largos.

## Referências citadas
- Cohen, S. N. et al. (2024). Subtle variation in sepsis-III definitions markedly influences predictive performance within and across methods. *Scientific Reports*, 14:1920.
- Kamran, F., Tjandra, D., Heiler, A. et al. (2024). Evaluation of sepsis prediction models before onset of treatment. *NEJM AI*, 1(3).
- Johnson, A. E. W., Aboab, J., Raffa, J. D. et al. (2018). A comparative analysis of sepsis identification methods in an electronic database. *Critical Care Medicine*, 46(4):494–499.
- Bergstra, J., Bengio, Y. (2012). Random search for hyper-parameter optimization. *Journal of Machine Learning Research*, 13:281–305.
- Harutyunyan, H., Khachatrian, H., Kale, D. C., Ver Steeg, G., Galstyan, A. (2019). Multitask learning and benchmarking with clinical time series data. *Scientific Data*, 6:96.
- Lubin, J. H., Gail, M. H. (1984). Biased selection of controls for case-control analyses of cohort studies. *Biometrics*, 40(1):63–75.
- Reyna, M. A., Josef, C. S., Jeter, R. et al. (2020). Early prediction of sepsis from clinical data: the PhysioNet/Computing in Cardiology Challenge 2019. *Critical Care Medicine*, 48(2):210–217.
- Rhee, C., Dantes, R., Epstein, L. et al. (2017). Incidence and trends of sepsis in US hospitals using clinical vs claims data, 2009-2014. *JAMA*, 318(13):1241–1249.
- Rockenschaub, P., Hilbert, A., Kossen, T. et al. (2023). From single-hospital to multi-centre applications: enhancing the generalisability of deep learning models for adverse event prediction in the ICU. *arXiv*:2303.15354.
- Seymour, C. W., Liu, V. X., Iwashyna, T. J. et al. (2016). Assessment of clinical criteria for sepsis: for the Third International Consensus Definitions for Sepsis and Septic Shock (Sepsis-3). *JAMA*, 315(8):762–774.
- Shankar-Hari, M. et al. (2016). Developing a new definition and assessing new clinical criteria for septic shock: for the Third International Consensus Definitions for Sepsis and Septic Shock (Sepsis-3). *JAMA*, 315(8):775–787.
- Singer, M. et al. (2016). The third international consensus definitions for sepsis and septic shock (Sepsis-3). *JAMA*, 315(8):801–810.
- van de Water, R., Schmidt, H., Elbers, P., Thoral, P., Arnrich, B., Rockenschaub, P. (2024). Yet Another ICU Benchmark: a flexible multi-center framework for clinical ML. *International Conference on Learning Representations (ICLR)*.
- Vincent, J.-L., Moreno, R., Takala, J. et al. (1996). The SOFA (Sepsis-related Organ Failure Assessment) score to describe organ dysfunction/failure. *Intensive Care Medicine*, 22(7):707–710.
