# Etapa 3: a definição do choque séptico

> Continuação do [documento 04](04_definicao_da_sepse.md). Registra o que foi analisado no notebook [`03_definicao_do_choque.ipynb`](../notebooks/03_definicao_do_choque.ipynb): como o choque séptico é identificado nos dados, se a definição tem validade clínica, quando o choque começa e entre quais pacientes ele é previsto. As decisões estão numeradas como no quadro do [documento 00](00_visao_geral.md).
>
> Todos os números são **agregados** da MIMIC-IV v3.1, com a sepse no estilo do PhysioNet 2019. Nenhum registro individual é mostrado.
>
> **Revisão de 04/11 (decisão 28):** o choque deixou de poder começar antes da sepse (seção 8). Os números das seções 1 a 6 e 8 são da execução de 04/11, com a regra; os da seção 7 foram medidos em 03/11, antes dela.

## 1. O choque nos dados (decisões 5 e 11)

O choque séptico é o subconjunto da sepse com alterações circulatórias e metabólicas profundas o bastante para levar a mortalidade a mais de 40%. O Sepsis-3 exige, ao mesmo tempo, sepse, vasopressor para manter a PAM ≥ 65 mmHg, lactato > 2 mmol/L e reposição volêmica adequada [Singer et al. 2016; Shankar-Hari et al. 2016]. A mimic-code não tem uma tabela de choque; ele é derivado em `src/choque.py`:

| Critério do Sepsis-3 | Como foi identificado | Tabela |
|---|---|---|
| Sepse | A estadia está na tabela de sepse (documento 04) | `tcc.sepsis3_physionet_internacao` |
| Vasopressor para manter a PAM ≥ 65 mmHg | Algum período de vasopressor | `norepinephrine_equivalent_dose` |
| Lactato > 2 mmol/L | Uma medição de lactato acima de 2 (só o lactato da gasometria; ver a limitação da seção 7) | `bg` |
| Apesar de reposição volêmica adequada | **Não verificado** (decisão 5): não há um volume universal, e a MIMIC só registra os fluidos dados na UTI | — |

- **Simultaneidade:** o lactato alto e um período de vasopressor com até **6h** de diferença, para os dois lados, porque o lactato é medido de tempos em tempos. Um vasopressor que terminou até 6h antes do lactato também conta.
- **Período de busca:** de **24h antes a 72h depois** do t₀ da sepse, só dentro da UTI, para o choque ficar ligado àquele episódio. Aqui o t₀ da sepse é o **primeiro** entre a suspeita e o `sofa_time`: é só a âncora do período, e não o t₀ do modelo de sepse (o início do episódio de SOFA ≥ 2, decisão 23). Neste documento, "t₀ da sepse" quer dizer essa âncora.
- **t₀ do choque:** o **mais tardio** entre a medição do lactato e o início do vasopressor. Em geral é o momento em que os dois critérios passam a estar presentes; quando o vasopressor terminou antes do lactato (dentro da tolerância), o t₀ fica no lactato. Se houver várias combinações, fica a mais cedo. Como o vasopressor pode começar até 6h depois de um lactato colhido no fim da busca, o t₀ pode passar do fim do período em até 6h (11 estadias).
- **O choque não começa antes da sepse (decisão 28, 04/11):** o t₀ do choque é no mínimo o início da sepse do modelo de sepse (o `sofa_onset_time`), e o lactato alto e o vasopressor precisam estar a até 6h desse início, ou depois dele (seção 8).

```
                 t₀ da sepse
                      │
   ◀──── 24h ──────── │ ──────────────── 72h ──────────────▶   (só dentro da UTI)
                      │      lactato > 2 ●
                      │       ├── até 6h ──┤
                      │             ▓▓▓▓▓▓▓▓▓▓▓▓ vasopressor
                      │             ▲
                      │       t₀ do choque (o mais tardio dos dois)
```

**Resultado:** **5.972 estadias com choque séptico**, 23,3% das 25.679 sepses e 6,3% de todas as estadias de UTI (antes da decisão 28, eram 5.987; sem ligar o antibiótico pela internação, 5.956, 23,6% das 25.188 sepses).

**Decisão 11:** a tolerância de 6h e o período de 24h/72h são escolhas do projeto, sem referência na literatura. Ficam como valores principais; a comparação com outros valores (notebook 03, seção 7) mostra que o choque quase não muda (seção 6 deste documento).

## 2. Validade clínica

A mortalidade hospitalar dos choques é de **46,1%**, contra 24,9% nas sepses como um todo, 18,4% na sepse sem choque e 7,2% nas estadias sem sepse (notebook 03, seção 2). Ela passa dos **40%** do consenso, o que dá validade clínica à definição. Com a `sepsis3` da mimic-code, ela era de 31,1%: a definição da sepse (decisão 3) também melhorou a do choque.

## 3. Vasopressor sem lactato alto, ou sem lactato medido (decisão 6)

O lactato é esparso: só 51,6% das estadias têm alguma medição na UTI. Nas 25.679 sepses:

| Grupo | Estadias | % das sepses | Mortalidade hospitalar |
|---|---:|---:|---:|
| Choque (vasopressor + lactato > 2) | 5.972 | 23,3 | 46,1% |
| Vasopressor, lactato > 2, mas a mais de 6h do vasopressor ou do início da sepse | 392 | 1,5 | 33,4% |
| Vasopressor, lactato medido e sempre ≤ 2 | 3.929 | 15,3 | 21,9% |
| Vasopressor, **nenhum lactato medido** | 1.532 | 6,0 | **15,4%** |
| Sem vasopressor | 13.854 | 54,0 | 17,4% |

- **O vasopressor com lactato normal não é choque séptico** pelo Sepsis-3. O consenso separou esse grupo de propósito, porque ele tem mortalidade menor: 30,1% contra 42,3% com lactato > 2, ajustadas por risco [Shankar-Hari et al. 2016]. Mas as marcações "lactato medido" e "lactato alto" valem para o período de busca inteiro (até 96h), e não para o momento do vasopressor: uma estadia entra neste grupo com um lactato normal medido muito antes ou depois do vasopressor, sem nenhum lactato perto dele. Nesses casos, o rótulo "sem choque" também é incerto.
- **O grupo sem nenhum lactato medido é o mais incerto.** Mas a mortalidade dele (15,4%) é menor até que a de quem não recebeu vasopressor: se houvesse muitos choques não detectados ali, ela ficaria perto dos 46%. Parte dele tem lactato anotado na `chartevents`, fora da gasometria (seção 7).
- Os 392 com lactato alto longe do vasopressor, ou longe do início da sepse, dependem da tolerância de 6h (decisões 11 e 28). Quinze deles eram choques antes da decisão 28.

**A decisão: a análise principal exige o lactato.** Na análise de sensibilidade (`SENSIBILIDADE_LACTATO` no notebook 07), saem do modelo de choque as estadias com vasopressor e nenhum lactato medido (coluna `vasopressor_sem_lactato_medido`): não viram positivas, só deixam de contar como negativas.

A alternativa de definir o choque como "sepse + vasopressor", sem o lactato, foi descartada: ela muda o evento previsto para "vai precisar de vasopressor" e inclui os 3.929 com lactato normal, que o Sepsis-3 diz explicitamente que não são choque.

**O que a sensibilidade não resolve: o viés de medição.** Para ser positivo, alguém precisa ter **pedido** o lactato, e o médico pede quando já está preocupado. O modelo pode aprender a reconhecer a preocupação da equipe, e não a fisiologia do choque. Por isso o lactato e o vasopressor saem dos atributos do modelo de choque, e a gasometria entra sem o lactato (documento 07, decisões 14 e 16).

## 4. Quando o choque começa

| t₀ do choque em relação à entrada na UTI | % dos choques |
|---|---:|
| Primeiras 6h | 56,4 |
| 6 a 12h | 15,7 |
| 12 a 24h | 10,9 |
| 24 a 72h | 13,5 |
| Mais de 72h | 3,5 |

O choque vem, na mediana, **2,1h depois do início da sepse** (o `sofa_onset_time`) e 7,6h depois do t₀ da sepse deste documento (a âncora do período de busca), e **1.663 choques (27,8%)** começam a partir de 12h de UTI, os que geram janelas positivas. Como a sepse, ele costuma começar **cedo**: mais da metade nas primeiras 6h de UTI. Muitos pacientes **chegam em choque**; nas janelas deslizantes, quem tem o choque antes de 12h de UTI não gera janelas de choque (decisão 2, documento 06).

**Por UTI de entrada:** com a definição de sepse do PhysioNet, a UTI cardiovascular pesa pouco entre os choques. A vasoplegia do pós-operatório cardíaco, que exige vasopressor e sobe o lactato sem infecção (documento 03, ponderação C2), ficou menos relevante: no desenho por estadia, os positivos da UTI cardiovascular caíram de 234 para 109. Na execução atual, a UTI cardiovascular responde por 11,0% dos choques (choque em 4,5% das suas estadias), contra 35,9% da MICU (10,4%).

## 5. Entre quais pacientes o choque é previsto (decisão 7)

Há duas perguntas possíveis:

- **entre os pacientes com sepse:** "este paciente com sepse vai evoluir para choque?". Os negativos são as sepses sem choque;
- **entre todos os pacientes de UTI:** "este paciente vai entrar em choque séptico nas próximas horas?". Os negativos incluem quem não tem sepse.

**A primeira versão (08/10) usou só as sepses**, porque prever o choque entre todos os pacientes misturaria "tem sepse?" com "vai entrar em choque?", e porque a avaliação começava no t₀ da sepse (decisão 10). Nesse desenho, 39% dos positivos eram avaliados antes de existir a suspeita de infecção: na UTI, o modelo nem estaria rodando para eles.

**Revista em 21/10: todas as estadias de UTI.** Com as janelas deslizantes, o modelo acompanha cada paciente hora a hora, antes de alguém saber quem tem sepse, como seria na UTI. Um modelo treinado só com pacientes com sepse não aprende como é o paciente sem sepse. Cada estadia contribui com janelas negativas até o choque (ou até a saída); o choque só pode acontecer nas estadias com sepse. A decisão 10 (início da avaliação) deixa de se aplicar: todas as estadias são avaliadas a partir de 12h de UTI.

Das 94.458 estadias, 72,8% não têm sepse, 20,9% têm sepse sem choque e 6,3% têm choque séptico.

Nas estadias com sepse sem choque, as janelas só são negativas até o fim do período de busca (72h depois da âncora, ou a saída da UTI): depois disso, a ausência de choque não foi verificada. As janelas **antes** do início da busca continuam negativas: o choque séptico só pode acontecer no episódio de sepse, e antes dele o paciente não está em choque séptico por definição, como nas estadias sem sepse. São 141.232 negativas, em 1.737 estadias com sepse.

## 6. As decisões de 29/10

- **Decisão 11:** os valores principais (6h de tolerância, busca de 24h antes a 72h depois) são mantidos e comparados, no notebook 03 (seção 7), com 3h e 12h de tolerância e com as buscas de 12h antes a 48h depois e de 48h antes a 96h depois: o número de choques, a mortalidade e os choques depois de 12h de UTI. **Resultado:** o choque quase não muda. O número de choques vai de 5.553 a 6.215 (21,6% a 24,2% das sepses), contra 5.972 no principal, e a mortalidade fica entre 45,6% e 46,6%, sempre acima dos 40%. O que mais varia são os choques depois de 12h de UTI, de 1.308 (busca de 12h antes a 48h depois) a 1.819 (48h antes a 96h depois), com 1.663 no principal; a tolerância muda pouco (1.623 com 3h, 1.740 com 12h). Os números são da execução de 04/11, com a decisão 28; em 29/10, sem ela, a conclusão era a mesma. Os valores principais ficam no meio das alternativas e são mantidos.
- **Vasopressor em curso antes do choque:** no desenho por estadia, 47,5% dos positivos já estavam com vasopressor no momento da predição (contra 13,6% dos negativos), porque o lactato alto às vezes só é medido depois. Nas janelas deslizantes, as horas em que o vasopressor já está em curso, sem lactato alto, entram como negativas ou como positivas conforme o lactato chega. As opções levantadas foram exigir que não houvesse vasopressor antes do momento da predição, ou definir o t₀ do choque como o início do primeiro vasopressor com lactato alto a até 6h. **Decisão 26:** as janelas ficam como estão, e o notebook 08 avalia à parte as janelas com e sem vasopressor em curso no momento da predição. Mudar o t₀ anteciparia o choque para antes de os dois critérios do Sepsis-3 estarem presentes, e tirar as janelas faria o modelo deixar de avaliar justamente os pacientes mais graves.

## 7. Limitação: o lactato só da gasometria

O lactato do choque vem da `mimiciv_derived.bg`, que usa só o item 50813 da `labevents` (o lactato da gasometria). A MIMIC-IV também tem o lactato anotado pela enfermagem na `chartevents` ("Lactic Acid", item 225668): 324.771 medições em 55.650 estadias. A maior parte é cópia do exame (87% dos registros no período de busca têm um lactato da `bg` a menos de 2h), mas o resto são medições que o projeto não vê. Medido em 03/11, nas estadias com sepse:

| Se o lactato da `chartevents` contasse | Estadias |
|---|---:|
| Choques a mais | 440 (+7,3% sobre 5.987) |
| … do grupo "vasopressor, nenhum lactato medido" | 222 dos 1.532 |
| Choques que começariam antes | 460 (mediana de 4,0h antes) |
| Estadias do grupo "nenhum lactato medido" com lactato na `chartevents` | 719 dos 1.532 (248 com lactato > 2) |

A definição do choque continua a da `bg`, que é a da mimic-code e a dos outros trabalhos com a MIMIC. A decisão 28 (04/11) já exige executar de novo os notebooks 03 a 09, mas o lactato da `chartevents` fica fora dela, para a nova execução não misturar duas mudanças no choque. Fica como limitação declarada e como **sensibilidade futura**: incluir o lactato da `chartevents` (e os itens 52442 e 53154 da `labevents`, praticamente vazios) na tabela de choque e comparar o modelo.

## 8. A revisão de 04/11: o choque não começa antes da sepse (decisão 28)

O choque séptico é um subconjunto da sepse, então não pode começar antes dela. A revisão das matrizes de confusão do teste (documento 09, seção 9) comparou o t₀ do choque com o início da sepse do modelo de sepse (o `sofa_onset_time`, decisão 23), e não com a âncora do período de busca. Na execução de 29/10:

| Choques (de 5.987) | Estadias |
|---|---:|
| Começam antes do início da sepse | 1.387 (23,2%) |
| … por menos de 1h | 1.270 |
| … por mais de 1h | 117 |
| … por mais de 6h | 19 |
| Entre os 1.660 choques depois de 12h de UTI, começam antes da sepse | 33 (6 por mais de 1h) |

- **Quase todos são um efeito da hora cheia.** O SOFA da mimic-code é horário, e o episódio de SOFA ≥ 2 é marcado no **fim** da hora (`endtime`). O vasopressor iniciado no meio da hora já faz o SOFA cardiovascular pontuar, mas o início do episódio só aparece no fim dela; o choque, que usa o horário exato do vasopressor e do lactato, ficava até 1h antes da sepse.
- **Os 117 restantes** têm o lactato e o vasopressor num episódio anterior de SOFA ≥ 2, separado do episódio da sepse por pelo menos uma hora com SOFA < 2. O período de busca começa 24h antes da âncora e pegava esse episódio.

**Decisão 28:** o t₀ do choque passa a ser o último entre o lactato alto, o início do vasopressor e o início da sepse; e o lactato e o vasopressor precisam estar a até 6h do início da sepse, ou depois dele (a mesma tolerância que já vale entre o lactato e o vasopressor). Nos casos de menos de 1h, o t₀ do choque vai para o início da sepse. Nos outros, o choque é o primeiro par de lactato e vasopressor perto da sepse ou depois dela; sem nenhum, a estadia fica como sepse sem choque.

- **O que mudou (execução de 04/11):** 15 estadias deixaram de ser choque (5.987 → 5.972): o lactato alto e o vasopressor delas vinham mais de 6h antes do início da sepse, e elas passaram ao grupo "vasopressor e lactato > 2 longe um do outro" (seção 3). Nenhum choque começa antes da sepse, e 1.459 começam no mesmo momento que ela, na maior parte os que vinham até 1h antes. Os choques que começam nas primeiras 6h de UTI caem de 57,4% para 56,4%, e os que geram janelas positivas sobem de 1.660 para 1.663. A mortalidade não muda (46,1%). O notebook 04 confere que nenhum t₀ do choque vem antes do t₀ da sepse.
- **A âncora do período de busca não muda:** continua o primeiro entre a suspeita e o `sofa_time` (decisão 1). A regra só limita o t₀ por baixo.
- **Alternativa:** levar o t₀ do choque ao início da sepse sem exigir o lactato e o vasopressor perto dela. Ela manteria os 117 casos, alguns com o vasopressor terminado horas antes da sepse.

## Referências citadas
- Shankar-Hari, M. et al. (2016). Developing a new definition and assessing new clinical criteria for septic shock: for the Third International Consensus Definitions for Sepsis and Septic Shock (Sepsis-3). *JAMA*, 315(8):775–787.
- Singer, M. et al. (2016). The third international consensus definitions for sepsis and septic shock (Sepsis-3). *JAMA*, 315(8):801–810.
