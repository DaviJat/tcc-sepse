# Etapa 3: a definição do choque séptico

> Continuação do [documento 04](04_definicao_da_sepse.md). Registra o que foi analisado no notebook [`03_definicao_do_choque.ipynb`](../notebooks/03_definicao_do_choque.ipynb): como o choque séptico é identificado nos dados, se a definição tem validade clínica, quando o choque começa e entre quais pacientes ele é previsto. As decisões estão numeradas como no quadro do [documento 00](00_visao_geral.md).
>
> Todos os números são **agregados** da MIMIC-IV v3.1, com a sepse no estilo do PhysioNet 2019. Nenhum registro individual é mostrado.
>
> **Revisão de 04/11 (decisão 28):** o choque deixou de poder começar antes da sepse (seção 8). **Revisão de 11/11 (decisões 31 e 32):** a busca passou a começar no início da sepse, e o início da sepse, no começo da hora (seção 9). Os números das seções 1 a 6 e 9 são da execução de 12/11, com as três regras; os da seção 7 foram medidos em 03/11, e os da seção 8, em 04/11.

## 1. O choque nos dados (decisões 5 e 11)

O choque séptico é o subconjunto da sepse com alterações circulatórias e metabólicas profundas o bastante para levar a mortalidade a mais de 40%. O Sepsis-3 exige, ao mesmo tempo, sepse, vasopressor para manter a PAM ≥ 65 mmHg, lactato > 2 mmol/L e reposição volêmica adequada [Singer et al. 2016; Shankar-Hari et al. 2016]. A mimic-code não tem uma tabela de choque; ele é derivado em `src/choque.py`:

| Critério do Sepsis-3 | Como foi identificado | Tabela |
|---|---|---|
| Sepse | A estadia está na tabela de sepse (documento 04) | `tcc.sepsis3_physionet_internacao` |
| Vasopressor para manter a PAM ≥ 65 mmHg | Algum período de vasopressor | `norepinephrine_equivalent_dose` |
| Lactato > 2 mmol/L | Uma medição de lactato acima de 2 (só o lactato da gasometria; ver a limitação da seção 7) | `bg` |
| Apesar de reposição volêmica adequada | **Não verificado** (decisão 5): não há um volume universal, e a MIMIC só registra os fluidos dados na UTI | — |

- **Simultaneidade:** o lactato alto e um período de vasopressor com até **6h** de diferença, para os dois lados, porque o lactato é medido de tempos em tempos. Um vasopressor que terminou até 6h antes do lactato também conta.
- **Período de busca:** só dentro da UTI, para o choque ficar ligado àquele episódio, de **24h antes** do mais cedo entre a suspeita e o início da sepse do modelo de sepse (decisão 31, 11/11) até **72h depois** do **primeiro** entre a suspeita e o `sofa_time`. Esse primeiro critério é a âncora do fim do período, e não o t₀ do modelo de sepse (o início da primeira hora do episódio de SOFA ≥ 2, decisões 23 e 32). Neste documento, "t₀ da sepse" quer dizer essa âncora, e "início da sepse", o t₀ do modelo de sepse. Até 11/11, o início da busca também contava da âncora (seção 9).
- **t₀ do choque:** o **mais tardio** entre a medição do lactato e o início do vasopressor. Em geral é o momento em que os dois critérios passam a estar presentes; quando o vasopressor terminou antes do lactato (dentro da tolerância), o t₀ fica no lactato. Se houver várias combinações, fica a mais cedo. Como o vasopressor pode começar até 6h depois de um lactato colhido no fim da busca, o t₀ pode passar do fim do período em até 6h (11 estadias).
- **O choque não começa antes da sepse (decisão 28, 04/11):** o t₀ do choque é no mínimo o início da sepse do modelo de sepse (desde 11/11, o `inicio_sepse`, o início da primeira hora de SOFA ≥ 2; antes, o `sofa_onset_time`, o fim dela), e o lactato alto e o vasopressor precisam estar a até 6h desse início, ou depois dele (seções 8 e 9).

```
   o mais cedo entre a suspeita        t₀ da sepse
   e o início da sepse                 (a âncora)
          │                                 │
   ◀ 24h ─┼─────────────────────────────────┼──────────── 72h ────────────▶   (só dentro da UTI)
          │          lactato > 2 ●          │
          │           ├── até 6h ──┤        │
          │                 ▓▓▓▓▓▓▓▓▓▓▓▓ vasopressor
          │                 ▲               │
          │      t₀ do choque (o mais tardio dos dois, nunca antes do início da sepse)
```

**Resultado (12/11):** **6.253 estadias com choque séptico**, 24,4% das 25.679 sepses e 6,6% de todas as estadias de UTI. Eram 5.972 em 04/11, antes das decisões 31 e 32 (seção 9), e 5.987 antes da decisão 28; sem ligar o antibiótico pela internação, com a definição anterior à decisão 28, 5.956 (23,6% das 25.188 sepses).

**Decisão 11:** a tolerância de 6h e o período de 24h/72h são escolhas do projeto, sem referência na literatura. Ficam como valores principais; a comparação com outros valores (notebook 03, seção 7) mostra que o choque quase não muda (seção 6 deste documento).

## 2. Validade clínica

A mortalidade hospitalar dos choques é de **45,1%** (46,1% até 11/11), contra 24,9% nas sepses como um todo, 18,4% na sepse sem choque e 7,2% nas estadias sem sepse (notebook 03, seção 2). Ela passa dos **40%** do consenso, o que dá validade clínica à definição. Com a `sepsis3` da mimic-code, ela era de 31,1%: a definição da sepse (decisão 3) também melhorou a do choque.

## 3. Vasopressor sem lactato alto, ou sem lactato medido (decisão 6)

O lactato é esparso: só 51,6% das estadias têm alguma medição na UTI. Nas 25.679 sepses:

| Grupo | Estadias | % das sepses | Mortalidade hospitalar |
|---|---:|---:|---:|
| Choque (vasopressor + lactato > 2) | 6.253 | 24,4 | 45,1% |
| Vasopressor, lactato > 2, mas a mais de 6h do vasopressor ou do início da sepse | 407 | 1,6 | 34,6% |
| Vasopressor, lactato medido e sempre ≤ 2 | 3.817 | 14,9 | 21,7% |
| Vasopressor, **nenhum lactato medido** | 1.493 | 5,8 | **15,0%** |
| Sem vasopressor | 13.709 | 53,4 | 17,3% |

- **O vasopressor com lactato normal não é choque séptico** pelo Sepsis-3. O consenso separou esse grupo de propósito, porque ele tem mortalidade menor: 30,1% contra 42,3% com lactato > 2, ajustadas por risco [Shankar-Hari et al. 2016]. Mas as marcações "lactato medido" e "lactato alto" valem para o período de busca inteiro (até 96h), e não para o momento do vasopressor: uma estadia entra neste grupo com um lactato normal medido muito antes ou depois do vasopressor, sem nenhum lactato perto dele. Nesses casos, o rótulo "sem choque" também é incerto.
- **O grupo sem nenhum lactato medido é o mais incerto.** Mas a mortalidade dele (15,0%) é menor até que a de quem não recebeu vasopressor: se houvesse muitos choques não detectados ali, ela ficaria perto dos 45%. Parte dele tem lactato anotado na `chartevents`, fora da gasometria (seção 7).
- Os 407 com lactato alto longe do vasopressor, ou longe do início da sepse, dependem da tolerância de 6h (decisões 11 e 28). Na execução de 04/11, eram 392, e quinze deles eram choques antes da decisão 28.

**A decisão: a análise principal exige o lactato.** Na análise de sensibilidade (`SENSIBILIDADE_LACTATO` no notebook 07), saem do modelo de choque as estadias com vasopressor e nenhum lactato medido (coluna `vasopressor_sem_lactato_medido`): não viram positivas, só deixam de contar como negativas.

A alternativa de definir o choque como "sepse + vasopressor", sem o lactato, foi descartada: ela muda o evento previsto para "vai precisar de vasopressor" e inclui os 3.817 com lactato normal, que o Sepsis-3 diz explicitamente que não são choque.

**O que a sensibilidade não resolve: o viés de medição.** Para ser positivo, alguém precisa ter **pedido** o lactato, e o médico pede quando já está preocupado. O modelo pode aprender a reconhecer a preocupação da equipe, e não a fisiologia do choque. Por isso o lactato e o vasopressor saem dos atributos do modelo de choque, e a gasometria entra sem o lactato (documento 07, decisões 14 e 16).

## 4. Quando o choque começa

| t₀ do choque em relação à entrada na UTI | % dos choques |
|---|---:|
| Primeiras 6h | 58,6 |
| 6 a 12h | 15,6 |
| 12 a 24h | 10,6 |
| 24 a 72h | 12,6 |
| Mais de 72h | 2,6 |

O choque vem, na mediana, **2,7h depois do início da sepse** (o `inicio_sepse`) e 6,8h depois do t₀ da sepse deste documento (a âncora do fim da busca), e **1.613 choques (25,8%)** começam a partir de 12h de UTI, os que geram janelas positivas (em 04/11: 2,1h, 7,6h e 1.663). Como a sepse, ele costuma começar **cedo**: mais da metade nas primeiras 6h de UTI. Muitos pacientes **chegam em choque**; nas janelas deslizantes, quem tem o choque antes de 12h de UTI não gera janelas de choque (decisão 2, documento 06).

**Por UTI de entrada:** com a definição de sepse do PhysioNet, a UTI cardiovascular pesa pouco entre os choques. A vasoplegia do pós-operatório cardíaco, que exige vasopressor e sobe o lactato sem infecção (documento 03, ponderação C2), ficou menos relevante: no desenho por estadia, os positivos da UTI cardiovascular caíram de 234 para 109. Na execução de 12/11, a UTI cardiovascular responde por 12,7% dos choques (choque em 5,4% das suas estadias), contra 34,6% da MICU (10,5%).

## 5. Entre quais pacientes o choque é previsto (decisão 7)

Há duas perguntas possíveis:

- **entre os pacientes com sepse:** "este paciente com sepse vai evoluir para choque?". Os negativos são as sepses sem choque;
- **entre todos os pacientes de UTI:** "este paciente vai entrar em choque séptico nas próximas horas?". Os negativos incluem quem não tem sepse.

**A primeira versão (08/10) usou só as sepses**, porque prever o choque entre todos os pacientes misturaria "tem sepse?" com "vai entrar em choque?", e porque a avaliação começava no t₀ da sepse (decisão 10). Nesse desenho, 39% dos positivos eram avaliados antes de existir a suspeita de infecção: na UTI, o modelo nem estaria rodando para eles.

**Revista em 21/10: todas as estadias de UTI.** Com as janelas deslizantes, o modelo acompanha cada paciente hora a hora, antes de alguém saber quem tem sepse, como seria na UTI. Um modelo treinado só com pacientes com sepse não aprende como é o paciente sem sepse. Cada estadia contribui com janelas negativas até o choque (ou até a saída); o choque só pode acontecer nas estadias com sepse. A decisão 10 (início da avaliação) deixa de se aplicar: todas as estadias são avaliadas a partir de 12h de UTI.

Das 94.458 estadias, 72,8% não têm sepse, 20,6% têm sepse sem choque e 6,6% têm choque séptico.

Nas estadias com sepse sem choque, as janelas só são negativas até o fim do período de busca (72h depois da âncora, ou a saída da UTI): depois disso, a ausência de choque não foi verificada. As janelas **antes** do início da busca continuam negativas. O motivo é que o choque séptico não começa antes da sepse (decisão 28) e que, desde a decisão 31, a busca começa pelo menos 24h antes do início da sepse: o horizonte de 6h dessas janelas termina antes dele, e o rótulo 0 está certo. Até 11/11, a busca começava 24h antes da âncora, que pode vir dias depois do início da sepse (seção 9): nessas estadias, parte das janelas "antes da busca" já era de pacientes em sepse, e a justificativa não valia. Em 04/11, eram 141.232 negativas antes da busca, em 1.737 estadias com sepse; o número não foi medido de novo.

## 6. As decisões de 29/10

- **Decisão 11:** os valores principais (6h de tolerância, busca de 24h antes a 72h depois) são mantidos e comparados, no notebook 03 (seção 7), com 3h e 12h de tolerância e com as buscas de 12h antes a 48h depois e de 48h antes a 96h depois: o número de choques, a mortalidade e os choques depois de 12h de UTI. **Resultado:** o choque quase não muda. O número de choques vai de 5.917 a 6.397 (23,0% a 24,9% das sepses), contra 6.253 no principal, e a mortalidade fica entre 44,4% e 45,5%, sempre acima dos 40%. O que mais varia são os choques depois de 12h de UTI, de 1.279 (busca de 12h antes a 48h depois) a 1.757 (48h antes a 96h depois), com 1.613 no principal; a tolerância muda pouco (1.577 com 3h, 1.682 com 12h). Os números são da execução de 12/11, com as decisões 28, 31 e 32; em 29/10 e em 04/11, a conclusão era a mesma. Os valores principais ficam no meio das alternativas e são mantidos.
- **Vasopressor em curso antes do choque:** no desenho por estadia, 47,5% dos positivos já estavam com vasopressor no momento da predição (contra 13,6% dos negativos), porque o lactato alto às vezes só é medido depois. Nas janelas deslizantes, as horas em que o vasopressor já está em curso, sem lactato alto, entram como negativas ou como positivas conforme o lactato chega. As opções levantadas foram exigir que não houvesse vasopressor antes do momento da predição, ou definir o t₀ do choque como o início do primeiro vasopressor com lactato alto a até 6h. **Decisão 26:** as janelas ficam como estão, e o notebook 08 avalia à parte as janelas com e sem vasopressor em curso no momento da predição. Mudar o t₀ anteciparia o choque para antes de os dois critérios do Sepsis-3 estarem presentes, e tirar as janelas faria o modelo deixar de avaliar justamente os pacientes mais graves.

## 7. Limitação: o lactato só da gasometria

O lactato do choque vem da `mimiciv_derived.bg`, que usa só o item 50813 da `labevents` (o lactato da gasometria). A MIMIC-IV também tem o lactato anotado pela enfermagem na `chartevents` ("Lactic Acid", item 225668): 324.771 medições em 55.650 estadias. A maior parte é cópia do exame (87% dos registros no período de busca têm um lactato da `bg` a menos de 2h), mas o resto são medições que o projeto não vê. Medido em 03/11, nas estadias com sepse:

| Se o lactato da `chartevents` contasse | Estadias |
|---|---:|
| Choques a mais | 440 (+7,3% sobre 5.987) |
| … do grupo "vasopressor, nenhum lactato medido" | 222 dos 1.532 |
| Choques que começariam antes | 460 (mediana de 4,0h antes) |
| Estadias do grupo "nenhum lactato medido" com lactato na `chartevents` | 719 dos 1.532 (248 com lactato > 2) |

A definição do choque continua a da `bg`, que é a da mimic-code e a dos outros trabalhos com a MIMIC. A decisão 28 (04/11) já exigia executar de novo os notebooks 03 a 09, mas o lactato da `chartevents` ficou fora dela (e das decisões 31 e 32, de 11/11), para a nova execução não misturar duas mudanças no choque. Fica como limitação declarada e como **sensibilidade futura**: incluir o lactato da `chartevents` (e os itens 52442 e 53154 da `labevents`, praticamente vazios) na tabela de choque e comparar o modelo.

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
- **A âncora do período de busca não muda:** continua o primeiro entre a suspeita e o `sofa_time` (decisão 1). A regra só limita o t₀ por baixo. (Desde 11/11, o início da busca conta do mais cedo entre a suspeita e o início da sepse, decisão 31; seção 9.)
- **Alternativa:** levar o t₀ do choque ao início da sepse sem exigir o lactato e o vasopressor perto dela. Ela manteria os 117 casos, alguns com o vasopressor terminado horas antes da sepse.

## 9. A revisão de 11/11: o início da busca e o início da hora (decisões 31 e 32)

A revisão do código de 11/11 achou dois problemas na tabela de choque, os dois ligados ao início da sepse.

**Decisão 31: a busca começa no início da sepse.** O período de busca começava 24h antes da âncora (o primeiro entre a suspeita e o `sofa_time`). Desde a decisão 23, o início da sepse pode vir muito antes da âncora: nas 2.322 sepses com o `sofa_time` na borda da janela da suspeita, o episódio de SOFA ≥ 2 começa uma mediana de 37h antes do `sofa_time` (documento 04, seção 4.5). Nessas estadias, o lactato entre o início da sepse e o início da busca nunca era procurado: as janelas desse trecho ficavam negativas com o paciente já em sepse, e o t₀ do choque podia sair atrasado, num par de lactato e vasopressor posterior. Um exemplo: SOFA ≥ 2 desde a hora 5 de UTI e cultura na hora 100. O `sofa_time` é 52, a busca começava na hora 28 e o início da sepse é a hora 5: um lactato > 2 com vasopressor na hora 20 era ignorado. **O início da busca passa a ser 24h antes do mais cedo entre a suspeita e o início da sepse**; o fim continua 72h depois da âncora.

**Decisão 32: o início da sepse é o começo da hora.** O t₀ do modelo de sepse passa a ser o início da primeira hora do episódio de SOFA ≥ 2 (o `inicio_sepse`, documento 04, seção 4.6), e é ele que limita o t₀ do choque por baixo (decisão 28) e entra no início da busca. Até 11/11, quando o lactato e o vasopressor vinham no meio da hora em que o SOFA chegava a 2, o t₀ do choque era empurrado para o fim dela, e a janela com o momento da predição entre o par e o fim da hora era positiva, com os dois critérios já presentes.

**Resultado (execução de 12/11, notebook 03):**
- **6.253 choques**, 281 a mais que em 04/11 (5.972): 24,4% das sepses e 6,6% das estadias. A mortalidade fica em 45,1% (era 46,1%). A execução não separa o efeito de cada decisão.
- **Os choques no mesmo momento que a sepse caem de 1.459 para 187:** com o início da sepse no começo da hora, o choque passa a começar no próprio lactato ou vasopressor. Nenhum choque começa antes da sepse.
- **Os choques depois de 12h de UTI caem de 1.663 para 1.613**, e as janelas positivas do choque, de 8.874 para 8.556 (documento 06, seção 3): a busca mais longa acha um par mais cedo em alguns choques, e o limite 1h mais cedo antecipa outros. Os choques nas primeiras 6h de UTI sobem de 56,4% para 58,6%.
- **A comparação dos parâmetros** (seção 6) mantém a decisão 11.

**Alternativa:** manter a busca ancorada no primeiro entre a suspeita e o `sofa_time` e declarar a limitação.

## Referências citadas
- Shankar-Hari, M. et al. (2016). Developing a new definition and assessing new clinical criteria for septic shock: for the Third International Consensus Definitions for Sepsis and Septic Shock (Sepsis-3). *JAMA*, 315(8):775–787.
- Singer, M. et al. (2016). The third international consensus definitions for sepsis and septic shock (Sepsis-3). *JAMA*, 315(8):801–810.
