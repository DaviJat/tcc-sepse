# Etapa 2: a definição da sepse

> Continuação dos documentos [02](02_exploracao_das_tabelas.md) e [03](03_variaveis_alvo_e_escores.md). Registra o que foi analisado no notebook [`02_definicao_da_sepse.ipynb`](../notebooks/02_definicao_da_sepse.ipynb): **quais estadias têm sepse** e **quando a sepse começa**. As decisões estão numeradas como no quadro do [documento 00](00_visao_geral.md).
>
> Todos os números são **agregados** da MIMIC-IV v3.1. Nenhum registro individual é mostrado.

## 1. O ponto de partida: a `sepsis3` da mimic-code

A `sepsis3` cruza a **suspeita de infecção** (antibiótico e cultura próximos no tempo) com o **SOFA ≥ 2** entre 48h antes e 24h depois da suspeita, com o SOFA basal assumido como zero. A construção e as limitações estão no [documento 03](03_variaveis_alvo_e_escores.md), seção 3. Na base carregada, são **41.296 estadias (43,7%)**, com mortalidade hospitalar de 18,1%, contra 7,3% sem sepse.

**O problema.** Na `sepsis3`, qualquer antibiótico com qualquer cultura caracteriza suspeita de infecção. Dois procedimentos de rotina entram como suspeita: a **cefazolina** da profilaxia cirúrgica e os **swabs de rastreamento de MRSA** colhidos na admissão. Eles caracterizam a suspeita de **28,3%** das sepses, e a maioria na UTI cardiovascular (55,5% por cefazolina e 59,2% por rastreamento). Um paciente recém-operado, ventilado e com vasopressor, atende Sepsis-3 sem ter infecção.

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
- **A regra é mais frouxa que "72h consecutivas"** do PhysioNet: basta um antibiótico IV ativo em algum momento de cada um dos três dias, e são permitidas lacunas dentro de um dia. Nas sepses sem óbito nas primeiras 72h, 16,3% têm a última prescrição IV terminando antes de 72h (mediana de 61h), e 10,1% têm uma lacuna de mais de 6h na cobertura IV. A profilaxia, que dura menos de 24h, continua excluída.
- A exceção do óbito segue Rhee et al. e Rockenschaub et al.: sem ela, os pacientes mais graves, que morrem nos primeiros dias, sairiam da sepse.
- **Conferência:** a versão `mimic` reproduz a `mimiciv_derived.sepsis3` **exatamente**: as mesmas 41.296 estadias, sem nenhuma diferença nos horários.
- A tabela guarda também o `sofa_onset_time`, o início do episódio de SOFA ≥ 2 que contém o `sofa_time` (seção 4.5), e o `inicio_sepse`, uma hora antes dele, que é o t₀ do modelo de sepse (seção 4.6).
- `criar_tabela_suspeita` guarda, com os mesmos filtros, **todas** as suspeitas de infecção, inclusive as sem SOFA ≥ 2 na janela (seção 4). Ela também é criada na definição `mimic` (`tcc.suspeita_mimic_internacao`), que não define a sepse: só marca a primeira suspeita de infecção de qualquer tipo de cada estadia (decisão 34; documento 06, seção 3.2).

**O efeito:**

| | `physionet` | `mimic` |
|---|---:|---:|
| Estadias com sepse | **25.188 (26,7%)** | 41.296 (43,7%) |
| Mortalidade hospitalar das sepses | **25,0%** | 18,1% |
| Suspeita por cefazolina ou rastreamento | **2,5%** | 28,3% |
| Estadias com choque séptico | 5.956 (23,6% das sepses) | 9.662 (23,4%) |
| Mortalidade hospitalar dos choques | **46,1%** | 31,1% |

Os choques da tabela usam a definição do choque anterior às decisões 28, 31 e 32, sem ligar o antibiótico pela internação. Com a definição atual, ligando pela internação, são 6.253 choques, com mortalidade de 45,1% (documento 05).

- **A sepse fica mais grave e mais plausível.** A mortalidade dos choques passa dos **40%** do consenso Sepsis-3 [Singer et al. 2016], o que dá validade clínica à definição. O pós-operatório cardíaco perde peso.
- **516 estadias estão na `physionet` e não na `mimic`.** Não é erro: a lógica da mimic-code associa cada antibiótico a **uma** cultura, a primeira dentro da janela. Contando só hemoculturas, a cultura associada pode mudar, e com ela a janela em que se procura o SOFA ≥ 2.

**Decisão 12: a janela do SOFA da mimic-code.** O PhysioNet também muda a janela do SOFA (24h antes a 12h depois da suspeita) e exige um **aumento** de 2 pontos. Ficaram a janela de 48h antes a 24h depois e o SOFA ≥ 2 do estudo de validação do Sepsis-3 [Seymour et al. 2016], por três motivos: a única diferença entre as definições fica sendo a suspeita de infecção; as janelas são as do Sepsis-3; e o choque quase não muda (5.956 choques com a janela atual, 5.599 com a do PhysioNet e 5.546 com a janela e o aumento de 2 pontos).

**Limitações:**
- A duração vem das **prescrições**, não das administrações (`emar`), como na mimic-code.
- Saber que o antibiótico esteve ativo nos três dias exige olhar 72h para frente. Isso vale para o **rótulo**, que é o gabarito, e nunca para os atributos. A população é de **pacientes cuja suspeita se confirmou como sepse**.

## 3. O antibiótico iniciado antes da UTI (decisão 19)

Nas duas definições, um antibiótico só caracteriza a suspeita se a prescrição **começou durante a estadia na UTI**. A regra **não é do critério de Seymour et al. (2016)**, que usou internações inteiras: é um acréscimo da mimic-code para a MIMIC-IV, que liga a prescrição à estadia pelo horário de início (`antibiotic.sql`). A versão da mimic-code para a MIMIC-III ligava o antibiótico pela internação (`hadm_id`).

Com a regra atual, o paciente que recebe o antibiótico no pronto-socorro e sobe para a UTI com a mesma prescrição, sem uma prescrição nova, fica sem suspeita e sem sepse. A variante `ligar_pela_internacao=True` liga o antibiótico iniciado antes da UTI à **próxima estadia de UTI da mesma internação**. A ligação vale para **qualquer** antibiótico iniciado antes da estadia, sem limite de antecedência, e não só para o do pronto-socorro: das 187.271 suspeitas, 27.734 vêm de antibióticos iniciados antes da UTI (mediana de 40h antes; 5.911 mais de 7 dias antes), e 23% dos pares ligados são antibióticos dados entre duas estadias de UTI. Na tabela de sepse isso não tem efeito, porque a janela do SOFA obriga a suspeita a ficar perto da UTI. Na tabela de todas as suspeitas, 2.832 estadias só têm suspeita por causa da ligação, a maioria com o antibiótico mais de 48h antes da entrada; elas entram nos grupos "só suspeita" e "os dois, fora da janela" (seção 4.3) e entre as estadias com suspeita sem sepse da decisão 4. Efeito na definição `physionet` (notebook 02, seção 4):

| | Regra atual | Ligando pela internação |
|---|---:|---:|
| Estadias com sepse | 25.188 | 25.679 (+491) |
| Mortalidade hospitalar das sepses | 25,0% | 24,9% |
| Estadias com choque | 5.956 | 5.987 (5.972 com a decisão 28; 6.253 com as decisões 31 e 32) |

- Nenhuma sepse sai. As 491 novas têm todas o t₀ (o primeiro critério) antes da entrada na UTI, e a mortalidade hospitalar delas é de 19,8%.
- 1.318 sepses ficam com a suspeita mais cedo (mediana de 5,5h), e 23 mudam de `sofa_time`.
- No desenho por estadia, o modelo de choque não mudava (1.124 positivos). No desenho atual, o efeito sobre as janelas é medido no notebook 02, seção 4, e no notebook 04 com `LIGAR_PELA_INTERNACAO = True`.

**Decisão 19 (29/10): ligar pela internação.** A regra atual não vem do critério validado do Sepsis-3, e a variante só acrescenta sepses (nenhuma sai), as dos pacientes que chegam à UTI já com o antibiótico. `LIGAR_PELA_INTERNACAO = True` é o padrão nos notebooks 02 a 09 (tabelas e arquivos com o sufixo `_internacao`); `False` fica como sensibilidade.

## 4. Quando a sepse começa (decisão 1)

### 4.1. O problema

O Sepsis-3 define a sepse (infecção + SOFA ≥ 2), mas **não define quando ela começa** [Singer et al. 2016]. Seymour et al. (2016) definem só o início da **infecção**, como o primeiro entre o antibiótico e a cultura. A primeira escolha do projeto foi o **primeiro** entre a suspeita de infecção e o SOFA ≥ 2, a convenção do PhysioNet 2019. Nessa convenção, quem define o t₀ é, na maior parte das vezes, a suspeita:

| O que define o t₀ | `physionet` (ligando pela internação) | `mimic` |
|---|---:|---:|
| **Suspeita de infecção** | **69,3%** | 78,5% |
|   pela cultura | 60,5% | 71,3% |
|   pelo antibiótico | 8,8% | 7,2% |
| SOFA ≥ 2 | 28,6% | 19,4% |
| Empate | 2,1% | 2,1% |

A suspeita é marcada por um **ato do médico**: pedir a cultura ou prescrever o antibiótico. Com esse t₀, o modelo de sepse aprende, em sete de cada dez casos, a prever **quando o médico vai suspeitar**, e o alerta chegaria quando a equipe já está pensando em infecção.

### 4.2. As três convenções na literatura

| Convenção | t₀ da sepse | Trabalhos |
|---|---|---|
| **H1: disfunção orgânica** | `t_SOFA` | Nemati et al. 2018 |
| **H2: suspeita de infecção** | `t_suspeita` | Leitura de Singer et al. 2016, segundo Cohen et al. 2024 |
| **H3: o primeiro dos dois** | min(`t_SOFA`, `t_suspeita`) | Futoma et al. 2017; Komorowski et al. 2018; Giannini et al. 2019; Reyna et al. 2020 (PhysioNet 2019) |

As atribuições seguem os exemplos de Cohen et al. (2024), menos a do PhysioNet 2019, que vem da definição do próprio Challenge [Reyna et al. 2020].

- **A escolha do t₀ pesa mais que a do modelo** [Cohen et al. 2024]. Na MIMIC-III, a AUROC variou de 0 a 6 pontos entre as convenções e de 1 a 5 entre os modelos (LightGBM, LSTM e Cox). H2 foi a mais fácil de prever (AUROC de 0,869 no LightGBM, com 6h de horizonte), seguida de H1 (0,832) e H3 (0,829); parte da vantagem de H2 vinha das exclusões de pacientes. Os autores consideram **H1 a mais significativa clinicamente**, porque a sepse é a disfunção orgânica causada pela infecção. Eles também mostram que aceitar culturas de qualquer amostra piora todos os modelos, o que apoia a decisão 3.
- **Os modelos perdem valor quando avaliados antes da ação do médico** [Kamran et al. 2024]. O Epic Sepsis Model teve AUROC de 0,62 nas predições feitas antes de os critérios de sepse serem preenchidos e de 0,47 nas feitas antes do primeiro sinal de tratamento (cultura, antibiótico, fluidos ou lactato). A primeira validação externa do mesmo modelo já tinha mostrado desempenho baixo [Wong et al. 2021].
- **O rótulo não pode estar nos atributos** [Hagmann et al. 2023]: quando os dados que definem o rótulo entram como atributos, o modelo reproduz a definição em vez de prever a doença.

### 4.3. O que a análise mostra

O notebook 02 (seção 5) olha para os dois critérios em **todas** as estadias, e não só nas sepses:

- **cinco grupos:** nenhum critério, só SOFA ≥ 2, só suspeita de infecção, os dois fora da janela e sepse. O SOFA ≥ 2 sozinho é comum (o basal é assumido como zero, e uma disfunção crônica já pontua) e não é sepse;
- **quando cada critério aparece:** o primeiro SOFA ≥ 2 das estadias sem sepse, o `sofa_time` das sepses e a **confirmação** da sepse (o momento em que cultura, antibiótico e SOFA ≥ 2 estão presentes);
- **a ordem entre a suspeita e o SOFA ≥ 2** nas sepses e o tempo entre o SOFA ≥ 2 e a confirmação;
- **o t₀ na borda da janela:** quantas sepses têm o `sofa_time` na borda da janela da suspeita, com o SOFA ≥ 2 já presente, e quanto o t₀ recua até o início do episódio (seção 4.5);
- **quantas sepses deixam histórico na UTI** (t₀ depois de 12h) em cada convenção, com o H1 no `sofa_time` e no início do episódio.

**Resultado** (25.679 sepses, ligando o antibiótico pela internação):

| Grupo de estadias | % das estadias | Mortalidade hospitalar |
|---|---:|---:|
| Nenhum critério | 15,8 | 2,8% |
| Só SOFA ≥ 2 | 49,6 | 7,4% |
| Só suspeita | 2,3 | 4,1% |
| Os dois, fora da janela | 5,0 | 20,5% |
| Sepse | 27,2 | 24,9% |

- **O SOFA ≥ 2 sozinho é comum:** 77.310 estadias têm SOFA ≥ 2 em algum momento, e só 33,2% delas viram sepse.
- **Quando cada critério aparece:** o `sofa_time` das sepses tem mediana de 1,8h depois da entrada (14,4% a partir de 12h); o primeiro SOFA ≥ 2 das estadias sem sepse, de 3,3h (16,7% a partir de 12h); a confirmação da sepse, de 6,0h (35,6% a partir de 12h).
- **A ordem:** o SOFA ≥ 2 vem antes da suspeita em 28,6% das sepses, e a confirmação chega, na mediana, 2,0h depois do SOFA ≥ 2 (percentis 25 e 75: 0h e 19h).
- **A borda da janela:** em 9,9% das sepses o SOFA ≥ 2 já existia antes do `sofa_time`; o t₀ recua em 2.322 sepses (9,0%), todas na borda (seção 4.5).
- **Sepses com t₀ depois de 12h de UTI:** 1.953 com o início da primeira hora do episódio de SOFA ≥ 2, o t₀ do modelo (2.158 com o fim dessa hora, o `sofa_onset_time`, até 11/11), 3.695 com o `sofa_time`, 2.837 com o primeiro dos dois critérios e 4.757 com a suspeita. Na suspeita e no primeiro dos dois, cerca de 60% dos t₀ ficam antes da entrada na UTI.

### 4.4. A decisão: H1 no modelo de sepse

| Modelo | t₀ da sepse | Motivo |
|---|---|---|
| **Sepse** | **H1: o início da primeira hora do episódio de SOFA ≥ 2 que contém o `sofa_time`** (decisões 23 e 32), com a suspeita como condição para a estadia ser sepse | O alvo passa a ser o surgimento da disfunção orgânica, que é o que o Sepsis-3 chama de sepse, e não o momento em que o médico suspeita |
| **Choque** | H3 como âncora do fim da busca; o t₀ do modelo de sepse como limite inferior do t₀ do choque e do início da busca | O alvo é o choque, não a sepse: a sepse marca o período em que o choque é procurado, e o choque não começa antes dela (decisões 28, 31 e 32; documento 05) |

**Limitações de H1:**
- com o SOFA basal assumido como zero, uma disfunção crônica já conta como SOFA ≥ 2, e o episódio pode ter começado antes da entrada na UTI; esses casos não geram janelas positivas;
- as horas com SOFA ≥ 2 não são avaliadas pelo modelo de sepse (decisão 24): a sepse só pode começar numa hora em que o SOFA ainda está abaixo de 2. O modelo responde quem, entre os pacientes sem disfunção, vai começar uma sepse; o paciente que já tem disfunção e desenvolve uma infecção fica fora dele;
- nas sepses em que o SOFA ≥ 2 vem antes da suspeita, o rótulo positivo depende de uma suspeita que ainda vai chegar. Isso não é vazamento (os atributos só usam o passado, e nenhum vem da suspeita), mas o modelo precisa separar, pelo que vê antes, a piora que vai ser tratada como infecção da que não vai. Por isso o notebook 06 avalia também só as janelas anteriores a qualquer suspeita de infecção (decisão 22).

### 4.5. O t₀ na borda da janela (decisão 23)

**O problema.** O `sofa_time` é a primeira hora com SOFA ≥ 2 **dentro** da janela de 48h antes a 24h depois da suspeita. Quando o paciente já tinha SOFA ≥ 2 antes de a janela começar, o `sofa_time` cai exatamente na **borda**, 48h antes da suspeita, numa hora em que nada muda no paciente. Na primeira execução (21/10), era o caso de **57%** das sepses com o t₀ depois de 12h de UTI (2.095 de 3.702), com o SOFA ≥ 2 presente havia uma mediana de **62h** ([documento 09](09_resultados_revisao_e_melhorias.md), seção 5.1).

Um exemplo, com o horizonte de 6h: o SOFA sobe para 3 na hora 5 de UTI e fica em 3; a cultura é pedida na hora 100. A janela da suspeita começa na hora 52, e o `sofa_time` é 52. As janelas das horas 46 a 51 ficam positivas e as das horas 45 para trás, negativas, com a paciente exatamente igual em todas elas. O que separa o 0 do 1 é a distância até a cultura, que o modelo não vê e não tem como prever. Se a cultura fosse pedida na hora 110, os positivos seriam as horas 56 a 61.

Isso não é vazamento: o rótulo usa o futuro, como todo rótulo, e os atributos não. É **ruído no rótulo**: o positivo fica num lugar arbitrário, o modelo recebe janelas iguais com rótulos diferentes, e o desempenho cai. No teste da primeira execução, sem essas estadias, o LightGBM subiu de AUPRC 0,046 para 0,068 e de AUROC 0,80 para 0,85.

**A decisão: o t₀ é o início do episódio de SOFA ≥ 2 que contém o `sofa_time`** (`sofa_onset_time`, em `src/sepse.py`): a primeira hora com SOFA ≥ 2 depois da última hora com SOFA < 2. Desde 11/11, o t₀ é o início dessa primeira hora (seção 4.6).

- Nas sepses em que o `sofa_time` não está na borda, a hora anterior a ele está dentro da janela e tem SOFA < 2, ou o `sofa_time` é a primeira hora de SOFA da estadia (48% das sepses): os dois são **iguais**, e nada muda.
- Nas sepses da borda, o t₀ recua até a hora em que o SOFA de fato passou a 2. No exemplo, para a hora 5: a sepse começou antes de 12h de UTI e a estadia não gera janelas de sepse (decisão 2), como qualquer paciente que chega doente.
- Como o `sofa_24hours` soma os piores valores de cada componente nas últimas 24h, a maior parte dos episódios de SOFA ≥ 2 dura 24h ou mais. Não é uma regra: dois componentes de 1 ponto em horas diferentes formam episódios curtos (6.200 dos 104.905 episódios da MIMIC-IV duram menos de 24h). Em 172 sepses (0,7%), o episódio começa logo depois de uma queda abaixo de 2 de até 6h, e o t₀ poderia recuar mais.
- **A divisão do trabalho entre os critérios:** a suspeita decide **se** a estadia é sepse; o SOFA decide **quando** ela começa. O t₀ passa a ser sempre uma mudança observável no paciente.
- **O choque:** em 29/10, a âncora do período de busca continuou o primeiro entre a suspeita e o `sofa_time`. Desde 04/11, o início da sepse limita o t₀ do choque por baixo (decisão 28), e desde 11/11 o início da busca conta do mais cedo entre a suspeita e o início da sepse (decisão 31; documento 05). Na execução de 29/10, a divisão por paciente mudou junto, porque era estratificada pelos rótulos dos dois alvos e refeita a cada execução; desde 04/11, ela fica gravada e não muda mais com o t₀ (decisão 30; documento 06, seção 5).

**Resultado (notebook 02, seção 5.5):** o t₀ recua em **2.322 sepses (9,0%)**, todas com o `sofa_time` na borda da janela, com recuo mediano de 37h (percentis 25 e 75: 16h e 77h). Em 1.537 delas, o t₀ passa para antes de 12h de UTI, e a estadia deixa de gerar janelas positivas. Com o início do episódio, 2.158 sepses tinham o t₀ a partir de 12h de UTI, contra 3.695 com o `sofa_time` (1.953 desde a decisão 32, seção 4.6).

**Alternativas consideradas:** excluir as sepses da borda como rótulo incerto (perde casos e esconde o problema) ou manter o `sofa_time` e declarar a limitação (mantém o ruído).

### 4.6. O início da hora (decisão 32, 11/11)

**O problema.** O SOFA da mimic-code é horário, e cada linha marca o **fim** da hora (`endtime`), com os dados da hora que termina nele (documento 07, seção 4). O `sofa_onset_time` era o fim da primeira hora com SOFA ≥ 2. O momento da predição quase nunca cai na hora cheia, porque a grade conta horas inteiras desde a entrada; então quase toda sepse com janelas positivas tinha uma janela com o momento da predição **dentro** dessa hora. Essa janela ficava positiva ("a sepse começa nas próximas 6h") e continuava no conjunto em risco, porque o SOFA usado é o da última hora completa, ainda < 2; mas os atributos já incluíam parte dos dados que levam o SOFA a 2 naquela hora: a PAM abaixo de 70, o vasopressor iniciado, o Glasgow. Não é um dado do futuro, mas é o começo do próprio evento. A revisão do código de 11/11 encontrou o problema.

**A decisão: o t₀ do modelo de sepse é o início da primeira hora do episódio** (`inicio_sepse` = `sofa_onset_time` − 1h, em `src/sepse.py`). A janela com o momento da predição dentro dessa hora fica depois do t₀ e sai do modelo de sepse. O mesmo início limita por baixo o t₀ do choque (decisão 28) e conta para o início da busca do choque (decisão 31; documento 05, seção 9).

**Resultado (execução de 12/11, notebooks 02 e 04):**
- 1.953 sepses têm o t₀ a partir de 12h de UTI (2.158 com o fim da hora), e o modelo de sepse fica com 9.033 janelas positivas em 1.889 estadias (9.981 em 2.153; documento 06, seção 3).
- No t₀ do modelo, 8.769 sepses (34,1%) começam antes da entrada na UTI, contra 269 com o fim da hora: o episódio que começa na primeira hora de SOFA da estadia passa a começar antes da entrada. Essas sepses já começavam nas primeiras 6h e não geravam janelas.

**Alternativa:** manter o t₀ no fim da hora e declarar a limitação.

## 5. Os negativos do modelo de sepse (decisão 4)

Os negativos do modelo de sepse incluem as estadias com suspeita de infecção sem SOFA ≥ 2 na janela, que são as mais difíceis de separar dos positivos, e as estadias sem nenhuma suspeita. **Decisão 4 (29/10):** as duas ficam como negativas, que é o padrão, e o notebook 08 mostra à parte os alarmes nas estadias com suspeita sem sepse, contra as estadias sem nenhuma suspeita. Com o conjunto em risco (decisão 24), as horas com SOFA ≥ 2 dessas estadias já não entram no modelo.

## 6. Resumo

- **Definição da sepse (decisão 3):** estilo PhysioNet 2019, com antibiótico IV ativo em cada um dos 3 dias a partir do início e hemocultura. São 25.188 sepses (26,7% das estadias), com mortalidade de 25,0%; com o antibiótico ligado pela internação (decisão 19), 25.679 (27,2%), com mortalidade de 24,9%. A `sepsis3` da mimic-code fica como sensibilidade.
- **Janela do SOFA (decisão 12):** a da mimic-code, 48h antes a 24h depois da suspeita.
- **Antibiótico iniciado antes da UTI (decisão 19):** conta, ligado à próxima estadia da mesma internação; acrescenta 491 sepses.
- **t₀ do modelo de sepse (decisões 1, 23 e 32):** o SOFA ≥ 2, porque, com o primeiro dos dois critérios, o modelo previa a suspeita de infecção em sete de cada dez casos (o pedido da cultura em seis de cada dez); no início do episódio de SOFA ≥ 2 que contém o `sofa_time`, porque, quando a disfunção vinha de antes, o `sofa_time` era só a borda da janela da suspeita; e no início da primeira hora desse episódio, porque o SOFA horário marca o fim da hora, e a janela dentro dela já via o começo do evento.
- **Primeira suspeita de infecção (decisão 34):** a de qualquer tipo, na definição da mimic-code, só para marcar as predições anteriores a qualquer suspeita (documento 06, seção 3.2).

## Referências citadas
- Cohen, S. N. et al. (2024). Subtle variation in sepsis-III definitions markedly influences predictive performance within and across methods. *Scientific Reports*, 14:1920.
- Futoma, J., Hariharan, S., Heller, K. (2017). Learning to detect sepsis with a multitask Gaussian process RNN classifier. *Proceedings of the 34th International Conference on Machine Learning (ICML)*.
- Giannini, H. M., Ginestra, J. C., Chivers, C. et al. (2019). A machine learning algorithm to predict severe sepsis and septic shock: development, implementation, and impact on clinical practice. *Critical Care Medicine*, 47(11):1485–1492.
- Hagmann, M., Schamoni, S., Riezler, S. (2023). Validity problems in clinical machine learning by indirect data labeling using consensus definitions. *Machine Learning for Health (ML4H)*, arXiv:2311.03037.
- Johnson, A. E. W., Aboab, J., Raffa, J. D. et al. (2018). A comparative analysis of sepsis identification methods in an electronic database. *Critical Care Medicine*, 46(4):494–499.
- Kamran, F., Tjandra, D., Heiler, A. et al. (2024). Evaluation of sepsis prediction models before onset of treatment. *NEJM AI*, 1(3).
- Komorowski, M., Celi, L. A., Badawi, O., Gordon, A. C., Faisal, A. A. (2018). The Artificial Intelligence Clinician learns optimal treatment strategies for sepsis in intensive care. *Nature Medicine*, 24(11):1716–1720.
- Nemati, S., Holder, A., Razmi, F., Stanley, M. D., Clifford, G. D., Buchman, T. G. (2018). An interpretable machine learning model for accurate prediction of sepsis in the ICU. *Critical Care Medicine*, 46(4):547–553.
- Reyna, M. A., Josef, C. S., Jeter, R. et al. (2020). Early prediction of sepsis from clinical data: the PhysioNet/Computing in Cardiology Challenge 2019. *Critical Care Medicine*, 48(2):210–217.
- Rhee, C., Dantes, R., Epstein, L. et al. (2017). Incidence and trends of sepsis in US hospitals using clinical vs claims data, 2009-2014. *JAMA*, 318(13):1241–1249.
- Rockenschaub, P., Hilbert, A., Kossen, T. et al. (2023). From single-hospital to multi-centre applications: enhancing the generalisability of deep learning models for adverse event prediction in the ICU. *arXiv*:2303.15354.
- Seymour, C. W., Liu, V. X., Iwashyna, T. J. et al. (2016). Assessment of clinical criteria for sepsis: for the Third International Consensus Definitions for Sepsis and Septic Shock (Sepsis-3). *JAMA*, 315(8):762–774.
- Singer, M. et al. (2016). The third international consensus definitions for sepsis and septic shock (Sepsis-3). *JAMA*, 315(8):801–810.
- Wong, A., Otles, E., Donnelly, J. P. et al. (2021). External validation of a widely implemented proprietary sepsis prediction model in hospitalized patients. *JAMA Internal Medicine*, 181(8):1065–1070.
