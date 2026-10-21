# Etapa 3: a definição do choque séptico

> Continuação do [documento 04](04_definicao_da_sepse.md). Registra o que foi analisado no notebook [`03_definicao_do_choque.ipynb`](../notebooks/03_definicao_do_choque.ipynb): como o choque séptico é identificado nos dados, se a definição tem validade clínica, quando o choque começa e entre quais pacientes ele é previsto. As decisões estão numeradas como no quadro do [documento 00](00_visao_geral.md).
>
> Todos os números são **agregados** da MIMIC-IV v3.1, com a sepse no estilo do PhysioNet 2019. Nenhum registro individual é mostrado.

## 1. O choque nos dados (decisões 5 e 11)

O choque séptico é o subconjunto da sepse com alterações circulatórias e metabólicas profundas o bastante para levar a mortalidade a mais de 40%. O Sepsis-3 exige, ao mesmo tempo, sepse, vasopressor para manter a PAM ≥ 65 mmHg, lactato > 2 mmol/L e reposição volêmica adequada [Singer et al. 2016; Shankar-Hari et al. 2016]. A mimic-code não tem uma tabela de choque; ele é derivado em `src/choque.py`:

| Critério do Sepsis-3 | Como foi identificado | Tabela |
|---|---|---|
| Sepse | A estadia está na tabela de sepse (documento 04) | `tcc.sepsis3_physionet` |
| Vasopressor para manter a PAM ≥ 65 mmHg | Algum período de vasopressor | `norepinephrine_equivalent_dose` |
| Lactato > 2 mmol/L | Uma medição de lactato acima de 2 | `bg` |
| Apesar de reposição volêmica adequada | **Não verificado** (decisão 5): não há um volume universal, e a MIMIC só registra os fluidos dados na UTI | — |

- **Simultaneidade:** o lactato alto e um período de vasopressor com até **6h** de diferença, porque o lactato é medido de tempos em tempos.
- **Período de busca:** de **24h antes a 72h depois** do t₀ da sepse, só dentro da UTI, para o choque ficar ligado àquele episódio. Aqui o t₀ da sepse é o **primeiro** entre a suspeita e o SOFA ≥ 2: é só a âncora do período.
- **t₀ do choque:** o **mais tardio** entre a medição do lactato e o início do vasopressor, o momento em que os dois critérios passam a estar presentes. Se houver várias combinações, fica a mais cedo.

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

**Resultado:** **5.956 estadias com choque séptico**, 23,6% das 25.188 sepses.

**Decisão 11, pendente:** a tolerância de 6h e o período de 24h/72h são escolhas exploratórias, sem referência ainda. A justificativa e o teste com outros valores (3h e 12h, por exemplo) ficam como pendência; os parâmetros estão no topo do notebook 03.

## 2. Validade clínica

A mortalidade hospitalar dos choques é de **46,1%**, contra 25,0% nas sepses como um todo. Ela passa dos **40%** do consenso, o que dá validade clínica à definição. O notebook 03 (seção 2) mostra a mortalidade dos três grupos: sem sepse, sepse sem choque e choque. Com a `sepsis3` da mimic-code, ela era de 31,1%: a definição da sepse (decisão 3) também melhorou a do choque.

## 3. Vasopressor sem lactato alto, ou sem lactato medido (decisão 6)

O lactato é esparso: só 51,6% das estadias têm alguma medição na UTI. Nas 25.188 sepses:

| Grupo | Estadias | % das sepses | Mortalidade hospitalar |
|---|---:|---:|---:|
| Choque (vasopressor + lactato > 2) | 5.956 | 23,6 | 46,1% |
| Vasopressor, lactato > 2, mas a mais de 6h do vasopressor | 373 | 1,5 | 34,0% |
| Vasopressor, lactato medido e sempre ≤ 2 | 3.891 | 15,4 | 21,9% |
| Vasopressor, **nenhum lactato medido** | 1.505 | 6,0 | **15,1%** |
| Sem vasopressor | 13.463 | 53,5 | 17,4% |

- **O vasopressor com lactato medido e normal não é choque séptico** pelo Sepsis-3. O consenso separou esse grupo de propósito, porque ele tem mortalidade menor: 30,1% contra 42,3% com lactato > 2, ajustadas por risco [Shankar-Hari et al. 2016]. O rótulo "sem choque" está **correto**.
- **Só o grupo sem nenhum lactato medido tem rótulo incerto.** Mas a mortalidade dele (15,1%) é menor até que a de quem não recebeu vasopressor: se houvesse muitos choques não detectados ali, ela ficaria perto dos 46%.
- Os 373 com lactato alto longe do vasopressor dependem da tolerância de 6h (decisão 11).

**A decisão: a análise principal exige o lactato.** Na análise de sensibilidade (`SENSIBILIDADE_LACTATO` no notebook 07), saem do modelo de choque as estadias com vasopressor e nenhum lactato medido (coluna `vasopressor_sem_lactato_medido`): não viram positivas, só deixam de contar como negativas.

A alternativa de definir o choque como "sepse + vasopressor", sem o lactato, foi descartada: ela muda o evento previsto para "vai precisar de vasopressor" e inclui os 3.891 com lactato normal, que o Sepsis-3 diz explicitamente que não são choque.

**O que a sensibilidade não resolve: o viés de medição.** Para ser positivo, alguém precisa ter **pedido** o lactato, e o médico pede quando já está preocupado. O modelo pode aprender a reconhecer a preocupação da equipe, e não a fisiologia do choque. Por isso o lactato e o vasopressor saem dos atributos do modelo de choque, e a gasometria entra sem o lactato (documento 07, decisões 14 e 16).

## 4. Quando o choque começa

| t₀ do choque em relação à entrada na UTI | % dos choques |
|---|---:|
| Primeiras 6h | 57,3 |
| 6 a 18h | 21,3 |
| 18 a 72h | 17,9 |
| Mais de 72h | 3,5 |

O choque vem, na mediana, **7,0h depois do t₀ da sepse**. Como a sepse, ele costuma começar **cedo**: mais da metade nas primeiras 6h de UTI. Muitos pacientes **chegam em choque**; nas janelas deslizantes, quem tem o choque antes de 12h de UTI não gera janelas de choque (decisão 2, documento 06).

**Por UTI de entrada:** com a definição de sepse do PhysioNet, a UTI cardiovascular pesa pouco entre os choques. A vasoplegia do pós-operatório cardíaco, que exige vasopressor e sobe o lactato sem infecção (documento 03, ponderação C2), ficou menos relevante: no desenho por estadia, os positivos da UTI cardiovascular caíram de 234 para 109.

## 5. Entre quais pacientes o choque é previsto (decisão 7)

Há duas perguntas possíveis:

- **entre os pacientes com sepse:** "este paciente com sepse vai evoluir para choque?". Os negativos são as sepses sem choque;
- **entre todos os pacientes de UTI:** "este paciente vai entrar em choque séptico nas próximas horas?". Os negativos incluem quem não tem sepse.

**A primeira versão (08/10) usou só as sepses**, porque prever o choque entre todos os pacientes misturaria "tem sepse?" com "vai entrar em choque?", e porque a avaliação começava no t₀ da sepse (decisão 10). Nesse desenho, 39% dos positivos eram avaliados antes de existir a suspeita de infecção: na UTI, o modelo nem estaria rodando para eles.

**Revista em 21/10: todas as estadias de UTI.** Com as janelas deslizantes, o modelo acompanha cada paciente hora a hora, antes de alguém saber quem tem sepse, como seria na UTI. Um modelo treinado só com pacientes com sepse não aprende como é o paciente sem sepse. Cada estadia contribui com janelas negativas até o choque (ou até a saída); o choque só pode acontecer nas estadias com sepse. A decisão 10 (início da avaliação) deixa de se aplicar: todas as estadias são avaliadas a partir de 12h de UTI.

Nas estadias com sepse sem choque, as janelas só são negativas até o fim do período de busca (72h depois do t₀ da sepse): depois disso, a ausência de choque não foi verificada.

## 6. Pendências

- **Decisão 11:** justificar a tolerância de 6h e o período de busca, e testar outros valores.
- **Vasopressor em curso antes do choque:** no desenho por estadia, 47,5% dos positivos já estavam com vasopressor no momento da predição (contra 13,6% dos negativos), porque o lactato alto às vezes só é medido depois. Nas janelas deslizantes, as horas em que o vasopressor já está em curso, sem lactato alto, entram como negativas ou como positivas conforme o lactato chega. As opções levantadas foram exigir que não houvesse vasopressor antes do momento da predição, ou definir o t₀ do choque como o início do primeiro vasopressor com lactato alto a até 6h. Nunca decidido.

## Referências citadas
- Shankar-Hari, M. et al. (2016). Developing a new definition and assessing new clinical criteria for septic shock: for the Third International Consensus Definitions for Sepsis and Septic Shock (Sepsis-3). *JAMA*, 315(8):775–787.
- Singer, M. et al. (2016). The third international consensus definitions for sepsis and septic shock (Sepsis-3). *JAMA*, 315(8):801–810.
