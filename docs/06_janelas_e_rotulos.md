# Etapa 4: janelas deslizantes e rótulos

> Continuação dos documentos [04](04_definicao_da_sepse.md) e [05](05_definicao_do_choque.md). Registra o que foi feito no notebook [`04_janelas_e_rotulos.ipynb`](../notebooks/04_janelas_e_rotulos.ipynb): como cada estadia vira exemplos para os modelos, qual é o rótulo de cada exemplo, como os pacientes são divididos e como o desbalanceamento é tratado no treino. As decisões estão numeradas como no quadro do [documento 00](00_visao_geral.md).

## 1. A pergunta de cada exemplo

> **Na hora *h* de UTI, com os dados das 12 horas anteriores, o evento vai começar nas próximas 6 horas?**

| Parâmetro | Valor | Justificativa |
|---|---|---|
| Janela de observação | 12h | Em 12h, os sinais vitais horários têm ~12 medições; os exames, colhidos a cada ~12h, usam uma janela própria de 24h (decisão 17) |
| Horizonte | 6h | O momento de maior recompensa no PhysioNet 2019, que premiava as predições de 12h antes a 3h depois do início, com o máximo em 6h antes [Reyna et al. 2020] |
| Passo | 1h | Uma janela por hora inteira desde a entrada na UTI |

**Pontos fracos da escolha:** o horizonte de 6h vem de um desafio sobre sepse, não sobre choque; e a janela não foi comparada com alternativas. Mudar a janela ou o horizonte também muda **quem entra** (o evento precisa vir depois da primeira janela inteira), então uma comparação de horizontes mistura a dificuldade da tarefa com a mudança de pacientes. O horizonte de 12h foi testado como sensibilidade do alerta (notebook 10; [documento 09](09_resultados_revisao_e_melhorias.md), seção 11); o de 4h fica como sensibilidade (parâmetro `HORIZONTE_H`).

## 2. Por que janelas deslizantes (decisão 20)

O [documento 02](02_exploracao_das_tabelas.md) (seção 4.11) descreveu duas formas de montar os exemplos: **um exemplo por estadia** e **janelas deslizantes hora a hora**. O projeto começou pela primeira, como linha de base, e passou à segunda em 21/10.

### 2.1. O desenho anterior: um exemplo por estadia (08 a 18/10)

Cada estadia gerava **uma linha**: nos positivos, a janela terminava 6h antes do evento; nos negativos, que não têm evento, o momento da predição precisava ser escolhido.

- **Decisão 9: a amostragem pelo conjunto de risco.** O primeiro sorteio, feito a partir de cada negativo, criou um viés: a mediana do momento da predição ficou em 18,8h nos negativos e 46,3h nos positivos (sepse), e o modelo aprenderia "começo × meio da estadia". O sorteio foi invertido, no desenho do caso-controle aninhado [Lubin e Gail 1984]: para cada positivo com momento *h*, até 10 estadias sem o evento, ainda na UTI em *h*, recebiam o mesmo *h*. As distribuições ficaram iguais (Kolmogorov-Smirnov D = 0,000 no choque e 0,012 na sepse).
- **As coortes:** choque com 1.124 positivos e 11.240 negativos (só sepses, avaliadas desde o t₀ da sepse); sepse com 2.555 positivos e 25.163 negativos (t₀ no primeiro critério). A proporção de positivos (~9%) era definida pelo desenho.
- **Os resultados** do modelo de choque nesse desenho estão no [documento 08](08_modelagem_e_avaliacao.md), seção 7.

### 2.2. Por que o desenho mudou

1. **O momento dos negativos era uma escolha**, e a primeira tentativa criou um viés que só foi visto depois.
2. **A maior parte das estadias sem o evento ficava de fora:** só 10 negativos eram sorteados por positivo (na sepse, 35.131 candidatos não sorteados).
3. **Um único momento por estadia não diz como o modelo funcionaria na UTI**, onde ele reavaliaria cada paciente a cada hora. Só as janelas deslizantes medem com que antecedência o alerta viria e quantos alarmes falsos daria.
4. **O modelo seria aplicado num momento em que não estaria rodando:** no choque, 39% dos positivos eram avaliados antes de existir a suspeita de infecção.

Nas janelas deslizantes, **todas as horas de todas as estadias entram**, e o momento dos negativos deixa de ser uma escolha. Em troca, as janelas vizinhas são quase iguais (11 de 12 horas em comum), o volume é de milhões de linhas e a proporção de positivos é muito baixa (seções 5 e 6).

## 3. A grade e os rótulos (decisão 2)

`rotular_janelas` (em `src/janelas.py`) gera, para cada estadia, as horas *h* de 12 até a última hora inteira na UTI, com `t_pred = entrada + h`. Para cada alvo:

| Rótulo | Regra |
|---|---|
| **1** | O evento começa nas próximas 6h: `t_pred < t₀ ≤ t_pred + 6h` |
| **0** | O evento não começa nas próximas 6h, e as 6h foram observadas: o horizonte termina dentro da UTI e, no choque das estadias com sepse, antes do fim do período em que o choque foi procurado |
| **vazio** | A janela não entra no modelo daquele alvo: depois do t₀ (o paciente já tem o evento), com o horizonte não observado ou, na sepse, com SOFA ≥ 2 no momento da predição (seção 3.1) |

```
entrada                                                    t₀ do evento
  │                                                              │
  [ janela 12h ]h=12                                             │   rótulo 0
   [ janela 12h ]h=13                                            │   rótulo 0
    ...                                                          │
                                 [ janela 12h ]h+1 ─── ≤ 6h ────▶│   rótulo 1
                                  ...                            │   rótulo 1
                                                                 └── a estadia para aqui
```

- **Decisão 2 (revista):** um evento que começa antes de 12h de UTI não gera janela positiva, porque não há uma janela inteira dentro da UTI antes dele, e a estadia não gera janelas daquele alvo. No desenho por estadia, essas estadias eram excluídas, e foi por isso que o choque virou o modelo principal em 08/10: a maior parte das sepses começava antes ou logo no início da UTI.
- **Os t₀:** na sepse, o início da primeira hora do episódio de SOFA ≥ 2 que contém o `sofa_time` (`inicio_sepse`, decisões 1, 23 e 32); no choque, o t₀ do notebook 03, que desde 04/11 nunca vem antes do t₀ da sepse (decisão 28). Até 11/11, o t₀ da sepse era o fim dessa hora (`sofa_onset_time`); como o momento da predição quase nunca cai na hora cheia, a janela com o momento da predição dentro da hora do t₀ era positiva e já via parte dos dados que levam o SOFA a 2. Com o início da hora, ela fica depois do t₀ e sai ([documento 04](04_definicao_da_sepse.md), seção 4.6).
- **Estadias sem o evento** geram janelas negativas até 6h antes da saída da UTI. As 14 estadias sem horário de saída registrado não geram janelas.
- **Uma estadia com sepse gera janelas de choque** até o choque ou até o fim do período de busca (72h depois da âncora do choque, o primeiro entre a suspeita e o `sofa_time`, ou a saída da UTI), mesmo depois da sepse: o modelo de choque acompanha todas as estadias (decisão 7). As janelas antes do início da busca também são negativas: desde a decisão 31 (11/11), a busca começa pelo menos 24h antes do início da sepse, então o horizonte de 6h dessas janelas termina antes dele, e o choque séptico não começa antes da sepse (decisão 28). Até 11/11, a busca começava 24h antes da âncora, que pode vir dias depois do início da sepse, e parte dessas janelas "antes da busca" era de pacientes já em sepse ([documento 05](05_definicao_do_choque.md), seção 9). Em 04/11, eram 141.232 negativas antes da busca, em 1.737 estadias.
- **O positivo não exige o horizonte dentro da UTI**, e o negativo exige: uma janela é positiva se o evento começa nas 6h seguintes, mesmo que a estadia termine antes do fim do horizonte. O efeito é desprezível (execução de 04/11: 97 positivas de sepse e 42 de choque com o horizonte passando da saída; em 8 estadias, o `sofa_onset_time` caía até 3,3h depois da saída, porque o `endtime` horário do SOFA passa do `outtime`).
- **Conferências automáticas** (notebook 04, seção 9): nenhuma janela depois do evento, janela inteira e momento da predição dentro da UTI, positivas com o evento nas próximas 6h, negativas com o horizonte observado, nenhuma janela de sepse com SOFA ≥ 2, cada janela na parte do seu paciente no arquivo da divisão e, desde 04/11, nenhum t₀ do choque antes do t₀ da sepse (decisão 28). As 13 passaram na execução de 12/11.

Na exploração inicial (com a `sepsis3` da mimic-code e o t₀ no primeiro critério), a grade da sepse tinha **2,27 milhões de janelas, 0,66% positivas**. Na execução de 12/11, a grade tem 3.752.181 janelas de 80.017 estadias (em 04/11, antes das decisões 31 e 32, 3.809.298 de 80.353; em 29/10, antes da decisão 28, 3.808.560 de 80.346):

| | Sepse | Choque | Sepse, 04/11 | Choque, 04/11 |
|---|---:|---:|---:|---:|
| Janelas | 951.931 | 3.752.118 | 954.080 | 3.809.201 |
| Janelas positivas | 9.033 (0,95%) | 8.556 (0,23%) | 9.981 (1,05%) | 8.874 (0,23%) |
| Estadias com janelas | 33.329 | 80.009 | 33.564 | 80.339 |
| Estadias com janelas positivas | 1.889 | 1.611 | 2.153 | 1.661 |

Na sepse, a janela dentro da hora do t₀ sai e menos sepses começam depois de 12h de UTI (decisão 32). No choque, os 281 choques a mais e os t₀ mais cedo (decisões 31 e 32; [documento 05](05_definicao_do_choque.md), seção 9) tiram janelas negativas e algumas positivas.

### 3.1. O conjunto em risco da sepse (decisão 24)

O t₀ da sepse é o início de um episódio de SOFA ≥ 2 (decisões 1 e 23). Então a sepse só pode começar numa hora em que o SOFA ainda está abaixo de 2. Uma janela com SOFA ≥ 2 no momento da predição é de uma sepse que já começou (e já sairia por estar depois do t₀) ou de uma disfunção sem infecção, que não pode ficar positiva. Na execução de 12/11, nas janelas de sepse antes da regra (notebook 04, seção 3):

| SOFA no momento da predição | % das negativas | % das positivas | % de positivas na faixa |
|---|---:|---:|---:|
| sem SOFA registrado | 0,3% | 1,1% | 1,09% |
| 0 | 9,7% | 16,3% | 0,57% |
| 1 | 22,9% | 75,0% | 1,10% |
| **2 ou mais** | **67,0%** | 7,6% | **0,04%** |

Em 29/10, quando a regra foi criada, as proporções eram quase as mesmas (77,8% das positivas com SOFA 1 e 5,5% com SOFA ≥ 2).

- **Dois terços das negativas eram triviais.** O modelo aprendia "SOFA ≥ 2 → não vai ter sepse", que é verdade só por construção do rótulo: o SOFA total era o atributo mais importante no SHAP (23,5%), as métricas ficavam infladas (sobretudo a AUROC) e o alerta ficaria mudo para quem já tem disfunção.
- **A decisão:** as janelas com SOFA ≥ 2 ficam sem rótulo de sepse, como as janelas depois do t₀. É o **conjunto em risco** da análise de sobrevivência: só entra quem ainda pode ter o evento. Na execução de 12/11, a grade da sepse passa de 2.869.191 janelas, com 9.777 positivas (0,34%), para 951.931, com 9.033 positivas (0,95%): ficam 92,4% das positivas e 33,0% das negativas (em 04/11, de 2.871.340 e 10.560 para 954.080 e 9.981).
- **As positivas com SOFA ≥ 2** (744, 7,6%; 579 em 04/11) são as quedas curtas: o SOFA estava em 2 ou mais, caiu abaixo de 2 por poucas horas e voltou a subir no t₀. Elas também saem.
- **O SOFA usado** é o mesmo do atributo `sofa__sofa_total`: a última hora completa antes do momento da predição (`sofa_total_no_tpred`, em `src/atributos.py`). A janela sem SOFA registrado continua. O SOFA da mimic-code conta os exames pela **coleta**, e não pelo resultado (documento 07, seção 5): o filtro usa exames colhidos antes do momento da predição cujo resultado às vezes ainda não saiu, e não seria reproduzido à beira do leito com exatamente a mesma informação.
- **O choque não muda:** o rótulo do choque não depende do SOFA no momento da predição.
- **O que a pergunta passa a ser:** entre os pacientes sem disfunção orgânica (SOFA < 2), quem vai começar uma sepse nas próximas 6h. O paciente que já tem disfunção e desenvolve uma infecção fica fora do modelo de sepse; ele continua no modelo de choque.

### 3.2. A primeira suspeita de infecção (decisão 34)

A coluna `primeira_suspeita` marca a primeira suspeita de infecção de cada estadia, com ou sem sepse. Ela não muda os rótulos: serve para avaliar à parte as predições anteriores a qualquer suspeita (o recorte da decisão 22, na linha de Kamran et al. 2024) e para separar, nos alarmes falsos, as estadias sem o evento com e sem suspeita (decisão 4; notebooks 08 e 09).

- **Até 11/11**, ela vinha da tabela de suspeitas da própria definição da sepse, no estilo do PhysioNet (antibiótico IV mantido por 3 dias e hemocultura). Uma suspeita que não se enquadrava, como uma urocultura com antibiótico ou um antibiótico IV suspenso em 48h, não contava, e o recorte "antes de qualquer suspeita" incluía janelas em que o médico já tinha pedido cultura e antibiótico.
- **Decisão 34 (11/11):** a primeira suspeita passa a ser a de **qualquer tipo**, na definição da mimic-code: qualquer antibiótico com qualquer cultura, nas janelas de 72h e 24h, com o antibiótico ligado pela internação (`tcc.suspeita_mimic_internacao`, criada no notebook 02). A definição da sepse não muda.
- **Resultado (12/11):** 57.185 estadias têm alguma suspeita de qualquer tipo, contra 32.629 com a suspeita no estilo do PhysioNet. O recorte "antes de qualquer suspeita" fica menor e mais rigoroso, e o grupo "com suspeita, sem sepse" fica maior (documento 08).

## 4. O que a grade mostra

O notebook 04 descreve a grade com:

- **quem fica de fora:** os eventos por faixa do t₀ (antes da entrada, 0 a 6h, 6 a 12h, 12h ou mais);
- **a proporção de positivos ao longo da estadia** e o número de janelas por hora;
- **quanto cada estadia contribui:** as estadias longas têm muito mais janelas que as curtas. Por isso as métricas também são calculadas **por estadia** (documento 08).

Na execução de 12/11, só 1.953 das 25.679 sepses (7,6%) começam com 12h ou mais de UTI, e 1.889 geram janelas positivas: das outras 64, 59 têm todas as janelas das 6h anteriores ao t₀ com SOFA ≥ 2 no momento da predição (seção 3.1), 4 têm o t₀ exatamente em 12h de UTI, sem janela antes dele, e 1 tem a sepse depois da saída da UTI, numa estadia de menos de 12h. No choque, os 2 dos 1.613 sem janela positiva têm o t₀ exatamente em 12h de UTI. 1.878 começam entre 6h e 12h, 13.079 nas primeiras 6h e 8.769 antes da entrada: com o t₀ no início da hora (decisão 32), o episódio que começa na primeira hora de SOFA da estadia passa a começar antes da entrada (eram 269 em 04/11, com 2.158 sepses a partir de 12h e 2.153 com janelas positivas). No choque, 1.613 dos 6.253 (25,8%) começam a partir de 12h, e 1.611 geram janelas positivas (1.663 dos 5.972 em 04/11). A estadia mediana gera 32 janelas, e as 10% mais longas concentram 38,1% das janelas.

**Por que o teste do choque tem mais estadias que o da sepse** (revisão de 04/11, notebook 08, seção 3). Todo choque séptico é uma sepse, mas os dois modelos avaliam populações diferentes. Na execução de 12/11, das 18.892 estadias do teste:

| | Sepse | Choque |
|---|---:|---:|
| Com o evento em algum momento | 5.281 | 1.257 |
| … começa até 12h de UTI (fora do modelo) | 4.900 | 936 |
| Avaliadas pelo modelo | 6.489 | 16.013 |
| … com o evento (as positivas) | 366 | 321 |
| … sem o evento (as negativas) | 6.123 | 15.692 |
| Fora do modelo, sem o evento | 7.492 | 1.943 |
| … com menos de 18h de UTI | 1.736 | 1.937 |
| … sem nenhuma hora com SOFA < 2 depois de 12h (só na sepse) | 5.753 | 3 |

Três estadias do teste não têm horário de saída e não entram em nenhuma das duas últimas linhas. Em 04/11, antes das decisões 31 e 32, o choque tinha 1.203 estadias com o evento e 331 positivas, e a sepse, 430 positivas; em 29/10, antes da decisão 28, o choque tinha 1.210 e 332.

- **O modelo de sepse avalia menos de metade das estadias:** as que chegam a 12h de UTI já com sepse (93% das sepses) e as que nunca têm SOFA < 2 ficam fora dele. O de choque avalia quase todas.
- **Os choques avaliados quase não estão entre as sepses avaliadas:** das 321 estadias positivas do choque, 290 são de pacientes cuja sepse começou até 12h de UTI, e só 30 também são positivas da sepse. Nenhuma estadia com choque deixa de ter sepse. O paciente típico do modelo de choque já chegou com sepse, e o alerta prevê a piora para choque; o do modelo de sepse ainda não tem disfunção.
- **A proporção entre os eventos muda:** na base inteira há 4,1 sepses por choque (25.679 e 6.253); entre as positivas dos modelos, 1,2 (1.889 e 1.611 estadias), porque a sepse começa muito mais cedo que o choque.

## 5. A divisão por paciente

Os pacientes são divididos **uma vez só** em 5 partes. Quando a divisão foi calculada (execução de 29/10), as partes foram estratificadas por estadia (se a estadia tinha janelas positivas de sepse e de choque). A **parte 0 é o teste**, guardado até o fim; as partes 1 a 4 são o treino e a validação cruzada.

- **O estrato depende dos rótulos, e por isso a divisão fica gravada** (decisão 30, 04/11). Até 29/10, ela era refeita a cada execução, e uma mudança no t₀ da sepse (como a decisão 23) mudava também a divisão, e com ela o teste, dos dois alvos. Desde 04/11, `divisao_pacientes.parquet` guarda a parte de cada paciente, com as partes da execução de 29/10, e as execuções seguintes a reaproveitam: as decisões 28, 31 e 32, que mudam rótulos dos dois alvos, não trocam os pacientes do teste.
- **Por paciente:** todas as estadias e janelas de um paciente ficam na mesma parte. 48% das estadias são de pacientes com mais de uma, e as janelas vizinhas de uma estadia são quase iguais ([documento 02](02_exploracao_das_tabelas.md), seção 6.6).
- **O resultado** (execução de 12/11, com a divisão gravada de 29/10): as partes têm 11.500 a 11.587 pacientes com janelas e cerca de 16 mil estadias com janelas (18.891 a 18.892 estadias no total, contando as que não geram janelas) e 744 a 757 mil janelas cada, com 0,91% a 0,98% de positivas na sepse e 0,22% a 0,23% no choque. O teste tem 11.587 pacientes com janelas, 16.017 estadias com janelas e 748.324 janelas, com 1.724 positivas de sepse e 1.673 de choque (em 04/11, 11.615 pacientes, 16.081 estadias e 758.964 janelas, com 1.927 e 1.740 positivas). As contagens de janelas por parte incluem as janelas dos dois alvos; o teste do choque, sozinho, tem as janelas com rótulo de choque (documento 08).
- **O defeito do `StratifiedGroupKFold`** (scikit-learn 1.7.2): com `shuffle=True`, ele embaralha as contagens de classe sem embaralhar os grupos e desfaz a estratificação (num teste com dados sintéticos, a diferença de positivos entre as partes chegou a 1,3 ponto). `partes_por_paciente` renumera os pacientes ao acaso, com a semente fixa, e roda sem `shuffle` (a diferença caiu para 0,02).

## 6. O desbalanceamento no treino (decisão 21)

São milhões de janelas, quase todas negativas, e o treino com todas não cabe na memória da máquina. O treino usa **todas as janelas positivas e 5% das negativas** (`FRACAO_NEGATIVOS`). O modelo final da sepse (notebook 09, decisões 25 e 27) usa 15%, porque o passo de mais negativas foi aceito na validação cruzada; o do choque continua com 5%.

- **O sorteio é uniforme:** cada janela recebe um número fixo entre 0 e 1 (`sorteio`), e a negativa entra se ele for menor que a fração. Desde 04/11 (decisão 30), o número vem de um hash da estadia e da hora, com a semente como chave, e cada janela mantém o seu número entre as execuções, mesmo quando outras janelas entram ou saem da grade; antes, era a posição da janela numa sequência aleatória, e qualquer mudança no número de janelas trocava a amostra de treino inteira. Como não depende da hora nem da estadia, a distribuição das horas das negativas não muda (o notebook 04, seção 8, confere). Sortear um número fixo de janelas por estadia, ao contrário, daria mais peso às estadias curtas e recriaria o viés do momento da predição.
- **Os pesos:** cada negativa sorteada recebe o peso 1 / fração nas métricas, para que a AUPRC, a especificidade e o valor preditivo positivo valham para a proporção real de positivos. Os modelos são treinados sem pesos.
- **O teste usa todas as janelas**, sem sorteio.

## 7. Saídas

| Arquivo (em `data/03_processed/`, fora do Git) | Conteúdo |
|---|---|
| `estadias_physionet_internacao.parquet` | Uma linha por estadia: identificadores, UTI de entrada, entrada e saída, os horários dos eventos em horas desde a entrada (`t0_sepse_h`, `t0_choque_h`, `primeira_suspeita_h`, `confirmacao_sepse_h`, `fim_busca_choque_h`), a marcação da decisão 6 e a parte |
| `janelas_physionet_internacao_j12_h6.parquet` | Uma linha por estadia e hora: `stay_id`, `subject_id`, `hora`, `rotulo_sepse`, `rotulo_choque`, `parte` e `sorteio` |
| `divisao_pacientes.parquet` | A parte de cada paciente (`subject_id`, `parte`), gravada uma vez só (decisão 30) |

## Referências citadas
- Kamran, F., Tjandra, D., Heiler, A. et al. (2024). Evaluation of sepsis prediction models before onset of treatment. *NEJM AI*, 1(3).
- Lubin, J. H., Gail, M. H. (1984). Biased selection of controls for case-control analyses of cohort studies. *Biometrics*, 40(1):63–75.
- Reyna, M. A., Josef, C. S., Jeter, R. et al. (2020). Early prediction of sepsis from clinical data: the PhysioNet/Computing in Cardiology Challenge 2019. *Critical Care Medicine*, 48(2):210–217.
