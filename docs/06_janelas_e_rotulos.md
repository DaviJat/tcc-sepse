# Etapa 4: janelas deslizantes e rótulos

> Continuação dos documentos [04](04_definicao_da_sepse.md) e [05](05_definicao_do_choque.md). Registra o que foi feito no notebook [`04_janelas_e_rotulos.ipynb`](../notebooks/04_janelas_e_rotulos.ipynb): como cada estadia vira exemplos para os modelos, qual é o rótulo de cada exemplo, como os pacientes são divididos e como o desbalanceamento é tratado no treino. As decisões estão numeradas como no quadro do [documento 00](00_visao_geral.md).

## 1. A pergunta de cada exemplo

> **Na hora *h* de UTI, com os dados das 12 horas anteriores, o evento vai começar nas próximas 6 horas?**

| Parâmetro | Valor | Justificativa |
|---|---|---|
| Janela de observação | 12h | Em 12h, os sinais vitais horários têm ~12 medições; os exames, colhidos a cada ~12h, usam uma janela própria de 24h (decisão 17) |
| Horizonte | 6h | O momento de maior recompensa no PhysioNet 2019, que premiava as predições de 12h antes a 3h depois do início, com o máximo em 6h antes [Reyna et al. 2020] |
| Passo | 1h | Uma janela por hora inteira desde a entrada na UTI |

**Pontos fracos da escolha:** o horizonte de 6h vem de um desafio sobre sepse, não sobre choque; e a janela não foi comparada com alternativas. Mudar a janela ou o horizonte também muda **quem entra** (o evento precisa vir depois da primeira janela inteira), então uma comparação de horizontes mistura a dificuldade da tarefa com a mudança de pacientes. Os horizontes de 4h e 12h ficam como sensibilidade (parâmetro `HORIZONTE_H`).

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
| **0** | O evento não começa nas próximas 6h, e as 6h foram observadas: o horizonte termina dentro da UTI e, no choque das estadias com sepse, dentro do período em que o choque foi procurado |
| **vazio** | A janela não entra no modelo daquele alvo: depois do t₀ (o paciente já tem o evento), ou com o horizonte não observado |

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
- **Os t₀:** na sepse, o `sofa_time` (decisão 1); no choque, o t₀ do notebook 03.
- **Estadias sem o evento** geram janelas negativas até 6h antes da saída da UTI. As 14 estadias sem horário de saída registrado não geram janelas.
- **Uma estadia com sepse gera janelas de choque** até o choque ou até o fim do período de busca (72h depois do t₀ da sepse), mesmo depois da sepse: o modelo de choque acompanha todas as estadias (decisão 7).
- **Conferências automáticas** (notebook 04, seção 9): nenhuma janela depois do evento, janela inteira e momento da predição dentro da UTI, positivas com o evento nas próximas 6h, negativas com o horizonte observado, nenhum paciente em duas partes.

Na exploração inicial (com a `sepsis3` da mimic-code e o t₀ no primeiro critério), a grade da sepse tinha **2,27 milhões de janelas, 0,66% positivas**. Os números da grade atual, dos dois alvos, são registrados no notebook 04 depois da execução.

## 4. O que a grade mostra

O notebook 04 descreve a grade com:

- **quem fica de fora:** os eventos por faixa do t₀ (antes da entrada, 0 a 6h, 6 a 12h, 12h ou mais);
- **a proporção de positivos ao longo da estadia** e o número de janelas por hora;
- **quanto cada estadia contribui:** as estadias longas têm muito mais janelas que as curtas. Por isso as métricas também são calculadas **por estadia** (documento 08).

## 5. A divisão por paciente

Os pacientes são divididos **uma vez só** em 5 partes, estratificadas por estadia (se a estadia tem janelas positivas de sepse e de choque). A **parte 0 é o teste**, guardado até o fim; as partes 1 a 4 são o treino e a validação cruzada.

- **Por paciente:** todas as estadias e janelas de um paciente ficam na mesma parte. 48% das estadias são de pacientes com mais de uma, e as janelas vizinhas de uma estadia são quase iguais ([documento 02](02_exploracao_das_tabelas.md), seção 6.6).
- **O defeito do `StratifiedGroupKFold`** (scikit-learn 1.7.2): com `shuffle=True`, ele embaralha as contagens de classe sem embaralhar os grupos e desfaz a estratificação (num teste com dados sintéticos, a diferença de positivos entre as partes chegou a 1,3 ponto). `partes_por_paciente` renumera os pacientes ao acaso, com a semente fixa, e roda sem `shuffle` (a diferença caiu para 0,02).

## 6. O desbalanceamento no treino (decisão 21)

São milhões de janelas, quase todas negativas, e o treino com todas não cabe na memória da máquina. O treino usa **todas as janelas positivas e 5% das negativas** (`FRACAO_NEGATIVOS`).

- **O sorteio é uniforme:** cada janela recebe um número aleatório fixo (`sorteio`), e a negativa entra se ele for menor que a fração. Como não depende da hora nem da estadia, a distribuição das horas das negativas não muda (o notebook 04, seção 8, confere). Sortear um número fixo de janelas por estadia, ao contrário, daria mais peso às estadias curtas e recriaria o viés do momento da predição.
- **Os pesos:** cada negativa sorteada recebe o peso 1 / fração nas métricas, para que a AUPRC, a especificidade e o valor preditivo positivo valham para a proporção real de positivos. Os modelos são treinados sem pesos.
- **O teste usa todas as janelas**, sem sorteio.

## 7. Saídas

| Arquivo (em `data/03_processed/`, fora do Git) | Conteúdo |
|---|---|
| `estadias_physionet.parquet` | Uma linha por estadia: identificadores, UTI de entrada, entrada e saída, os horários dos eventos em horas desde a entrada (`t0_sepse_h`, `t0_choque_h`, `primeira_suspeita_h`, `confirmacao_sepse_h`, `fim_busca_choque_h`), a marcação da decisão 6 e a parte |
| `janelas_physionet_j12_h6.parquet` | Uma linha por estadia e hora: `stay_id`, `subject_id`, `hora`, `rotulo_sepse`, `rotulo_choque`, `parte` e `sorteio` |

## Referências citadas
- Lubin, J. H., Gail, M. H. (1984). Biased selection of controls for case-control analyses of cohort studies. *Biometrics*, 40(1):63–75.
- Reyna, M. A., Josef, C. S., Jeter, R. et al. (2020). Early prediction of sepsis from clinical data: the PhysioNet/Computing in Cardiology Challenge 2019. *Critical Care Medicine*, 48(2):210–217.
