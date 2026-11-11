# Etapa 8: comparação com a literatura

> Continuação dos documentos [08](08_modelagem_e_avaliacao.md) e [09](09_resultados_revisao_e_melhorias.md). Compara o projeto com trabalhos de predição de sepse e de choque séptico publicados entre 2015 e 2024, em quatro eixos: o **objetivo**, os **dados**, a **abordagem** (definição do evento, desenho da predição, modelos e validação) e os **resultados**. Os números do projeto são os da execução de 04 a 08/11/2026, com a revisão de 04/11 (decisões 28 a 30): o LightGBM melhorado do notebook 09 no teste, nos dois pontos de operação (decisões 27 e 29), e a comparação do notebook 08.
>
> Os trabalhos foram escolhidos por representarem os tipos de estudo da área: os três sugeridos para a comparação (Pessoa et al. 2022, Fagerström et al. 2019 e Zhang et al. 2021), os de referência citados nos documentos 04 e 08, os que usam a MIMIC e os poucos que testaram o alerta na prática. Os números dos outros trabalhos são os relatados pelos autores; quando vêm de uma fonte secundária, isso está indicado.

## 1. Os trabalhos

### 1.1. Predição de sepse

| Trabalho | Objetivo | Dados | Definição e início | Desenho | Modelo | Resultado principal |
|---|---|---|---|---|---|---|
| **Este projeto** | Prever, a cada hora de UTI, a sepse nas próximas 6h | MIMIC-IV v3.1 (BIDMC, EUA, 2008–2019): 94.458 estadias de 65.366 adultos; 25.679 sepses (27,2%) | Sepsis-3 no estilo do PhysioNet 2019 (antibiótico IV ativo em cada um dos 3 dias e hemocultura); t₀ no início do episódio de SOFA ≥ 2 (H1) | Janela de 12h, horizonte de 6h, uma predição por hora, só com SOFA < 2 (conjunto em risco) | LightGBM (com XGBoost, Random Forest e Regressão Logística) | Teste: AUPRC 0,101 (acaso 0,011), AUROC 0,859; alerta em 82,6% das sepses com 19,8 alarmes falsos por verdadeiro (ponto de 80%), ou em 60,9% com 8,8 (ponto de 50%) |
| Reyna et al. 2020, PhysioNet/CinC Challenge 2019 | Competição de predição precoce de sepse, com uma métrica de utilidade clínica | 3 sistemas hospitalares dos EUA (BIDMC, Emory e um oculto); 40.336 pacientes públicos e 24.819 no teste oculto | Sepsis-3; t₀ = o primeiro entre a suspeita e o aumento de 2 no SOFA (H3) | Uma predição por hora; recompensa máxima 6h antes do início | 104 equipes e 853 submissões | A AUROC e a utilidade não andaram juntas no hospital oculto (correlação de 0,05); os algoritmos generalizaram mal para o hospital sem dados de treino |
| Moor et al. 2023 | Prever a sepse em UTIs de vários países e validar fora do local de treino | MIMIC-III, eICU (EUA), AUMC (Holanda) e outras bases; 25.694 estadias com sepse (18,8%) | Sepsis-3, com anotação hora a hora | Predição horária | Rede neural profunda | AUROC de 0,846 na validação interna e de 0,761 em outros hospitais (0,807 com 10% de dados locais); com 80% das sepses detectadas, 1,4 alarme falso por verdadeiro e 3,7h de antecedência |
| Cohen et al. 2024 | Medir quanto a definição do t₀ muda o desempenho | MIMIC-III | Sepsis-3 nas três convenções (H1, H2 e H3) | Predição horária, vários horizontes | LightGBM, LSTM e Cox | Com 6h de horizonte, LightGBM com AUROC de 0,832 em H1 e de 0,829 em H3; a convenção pesa mais que o modelo |
| Zhang et al. 2021 | Prever a sepse 4h antes no pronto-socorro, com um modelo interpretável | Cerner Health Facts (EUA, cerca de 600 hospitais, 2000–2016): 178.843 pacientes, 29,5% com sepse | Sepsis-2 (infecção e 2 critérios de SIRS) | Uma predição por paciente ou por trecho de registro, 4h antes | LSTM bidirecional com atenção | AUROC de 0,94 e 0,84 nos dois cenários; MEWS, NEWS, SIRS e qSOFA entre 0,59 e 0,63 em média |
| Cesario et al. 2021 | Identificar precocemente o risco de sepse num hospital brasileiro | Hospital de Curitiba (PR), 2017–2018: 4.331 pacientes de enfermaria e UTI; 3,5% a 4,5% com sepse | CID-10 A41 ou qSOFA com termos de infecção no texto | Séries diárias (1 a 8 dias) | LSTM e Random Forest | Com o rótulo pelo qSOFA, sensibilidade de 0,91 e especificidade de 0,97 (3 dias); com o rótulo pelo CID-10, sensibilidade de 0,08 |
| Wong et al. 2021 e Kamran et al. 2024 | Validar fora da empresa o Epic Sepsis Model, o modelo comercial mais usado nos EUA | University of Michigan: 38.455 internações (Wong); 7% com sepse | Critérios de sepse do próprio estudo | Escore calculado ao longo da internação | Modelo proprietário | AUROC de 0,63; alerta em 18% das internações, perdendo 67% das sepses (Wong). AUROC de 0,62 antes dos critérios de sepse e de 0,47 antes do primeiro sinal de tratamento (Kamran) |
| Adams et al. 2022 (TREWS) e Boussina et al. 2024 (COMPOSER) | Testar o alerta em uso real | 5 hospitais e 590.736 pacientes (TREWS); pronto-socorros da UC San Diego (COMPOSER) | Critérios próprios, baseados em Sepsis-2 ou Sepsis-3 | Alerta contínuo, confirmado pela equipe | Modelos próprios | Mortalidade hospitalar 3,3 pontos menor quando o alerta foi confirmado em até 3h (TREWS); 1,9 ponto menor na sepse depois da implantação (COMPOSER). As duas são associações, não ensaios randomizados |

### 1.2. Predição de choque séptico

| Trabalho | Objetivo | Dados | Definição e início | Desenho | Modelo | Resultado principal |
|---|---|---|---|---|---|---|
| **Este projeto** | Prever, a cada hora de UTI, o choque séptico nas próximas 6h, em todas as estadias | MIMIC-IV v3.1: 94.458 estadias; 5.972 choques (23,3% das sepses; 6,3% das estadias), mortalidade de 46,1% | Sepsis-3: sepse com vasopressor e lactato > 2 mmol/L a até 6h um do outro; t₀ no último dos critérios, nunca antes do início da sepse | Janela de 12h, horizonte de 6h, uma predição por hora; sem o lactato, o vasopressor e o SOFA cardiovascular como atributos | LightGBM (com XGBoost, Random Forest e Regressão Logística) | Teste: AUPRC 0,065 (acaso 0,0023), AUROC 0,927; alerta em 87,6% dos choques com 50,9 alarmes falsos por verdadeiro (ponto de 80%), ou em 55,0% com 19,1 (ponto de 50%) |
| Henry et al. 2015 (TREWScore) | Escore de alerta precoce para o choque séptico | MIMIC-II | Sepsis-2: sepse grave com hipotensão apesar de volume | Escore contínuo | Modelo de Cox | AUROC de 0,83, sensibilidade de 0,85 e especificidade de 0,67, com mediana de 28,2h antes do choque (valores citados por Fagerström et al. 2019 e Kim et al. 2024) |
| Liu et al. 2019 | Descobrir um estado "pré-choque" que antecede o choque | MIMIC-III: 15.930 pacientes | Sepsis-3 | Detecção do estado pré-choque entre os pacientes com sepse | Três técnicas de aprendizado de máquina | AUROC de 0,93 e sensibilidade de 0,88 (especificidade de 0,84 e mediana de 7h antes do choque, segundo Kim et al. 2024 e Fagerström et al. 2019) |
| Fagerström et al. 2019 (LiSep LSTM) | Detectar o choque séptico mais cedo que o TREWScore, com as mesmas entradas | MIMIC-III: cerca de 59.000 internações | Sepsis-2: sepse grave com PAS < 90 mmHg apesar de volume, avaliada hora a hora | Predição horária, sem horizonte fixo | LSTM | AUROC de 0,83 (0,82–0,84), igual ao TREWScore, com mediana de 48h antes do choque |
| Kim et al. 2024 (TEW3S) | Alerta horário de choque séptico avaliado pela pontualidade | MIMIC-IV v2.0: 11.780 estadias com suspeita de infecção, 37% com choque | Sepse (suspeita e SOFA ≥ 2) seguida de lactato ≥ 2 e vasopressor | Predição horária, janela de avaliação de 8h antes do choque | Votação de 31 combinações de CatBoost, LightGBM, XGBoost e outros | 94% dos choques com alarme nas 8h anteriores, 1 alarme verdadeiro para 4 falsos; por estadia, sensibilidade de 0,96 e especificidade de 0,48. Os autores registram que o desempenho dependeu muito do lactato |
| Pessoa et al. 2022 | Prever o choque séptico ou hipovolêmico na admissão da UTI, com variáveis fáceis de obter | UTI de 20 leitos no interior do Nordeste, 2020–2021: 720 pacientes | Uso de noradrenalina ou vasopressina em qualquer momento da estadia (sem o lactato, que faltava na maioria) | Uma predição por paciente, na admissão | Árvore de decisão, Random Forest, AdaBoost, Gradient Boosting e XGBoost | AUROC de 0,98 a 1,00 na validação cruzada; XGBoost com sensibilidade e precisão de 0,99 |

## 2. A comparação, eixo por eixo

### 2.1. Objetivo

- **A pergunta do projeto é a mesma da linha do PhysioNet 2019, de Moor et al. e do TEW3S:** a cada hora, com os dados disponíveis até ali, o paciente vai ter o evento nas próximas horas? É a pergunta de um alerta em tempo real.
- **Pessoa et al. e parte de Zhang et al. fazem outra pergunta:** se o paciente vai ter o evento em algum momento, a partir de uma única avaliação. É uma estratificação de risco na entrada, e não um alerta. Os números das duas perguntas não se comparam diretamente.
- **O projeto trata os dois alvos com o mesmo desenho.** A maioria dos trabalhos prevê só a sepse ou só o choque. Nos de choque, o mais comum é prever entre os pacientes com sepse ou com suspeita de infecção (Liu et al., TEW3S). O projeto prevê o choque entre todas as estadias de UTI (decisão 7), o que torna o problema mais desbalanceado (0,23% de janelas positivas) e mais próximo do uso real.

### 2.2. Dados

| | Base | Pacientes ou estadias | Público | Prevalência do evento |
|---|---|---|---|---|
| Este projeto | MIMIC-IV v3.1 | 94.458 estadias | Sim (PhysioNet) | Sepse em 27,2% das estadias; choque em 6,3% |
| TEW3S | MIMIC-IV v2.0 | 11.780 estadias | Sim | Choque em 37% (coorte de suspeita de infecção) |
| Moor et al. | MIMIC-III, eICU, AUMC e outras | Várias bases | Sim | Sepse em 18,8% |
| PhysioNet 2019 | BIDMC, Emory e um oculto | 65.155 pacientes | Em parte | — |
| LiSep, Liu, TREWScore, Cohen | MIMIC-II ou MIMIC-III | 15.930 a 59.000 | Sim | — |
| Zhang et al. | Cerner Health Facts | 178.843 pacientes | Não | Sepse em 29,5% |
| Epic (Wong, Kamran) | University of Michigan | 38.455 internações | Não | Sepse em 7% |
| Pessoa et al. | Uma UTI brasileira | 720 pacientes | Não | Não relatada |
| Cesario et al. | Um hospital brasileiro | 4.331 pacientes | Não | Sepse em 3,5% a 4,5% |

- **A MIMIC é a base mais usada**, e o projeto usa a versão mais recente (IV v3.1), com a mesma origem do TEW3S, de Moor et al. e do PhysioNet 2019 (o BIDMC). Isso facilita a comparação, mas é uma limitação comum: um único centro acadêmico dos EUA.
- **Os dois trabalhos brasileiros usam bases pequenas e próprias**, com muitos dados ausentes (Cesario et al.: 95% dos registros de sinais vitais incompletos; Pessoa et al.: lactato ausente na maioria). A MIMIC permite um desenho horário que esses dados não sustentam.

### 2.3. Definição do evento

| | Sepse | Início da sepse | Choque |
|---|---|---|---|
| Este projeto | Sepsis-3, suspeita no estilo do PhysioNet 2019 | Início do episódio de SOFA ≥ 2 (H1) | Sepsis-3: vasopressor e lactato > 2 |
| PhysioNet 2019 | Sepsis-3, a mesma suspeita | O primeiro dos dois (H3) | — |
| Moor et al., Cohen et al. | Sepsis-3 | Moor: horária; Cohen: H1, H2 e H3 | — |
| TEW3S, Liu et al. | Sepsis-3 | — | Sepsis-3: lactato e vasopressor |
| LiSep, TREWScore, Zhang et al. | Sepsis-2 (SIRS) | — | Hipotensão apesar de volume |
| Pessoa et al. | — | — | Só o vasopressor |
| Cesario et al. | CID-10 ou qSOFA | — | — |

- **A definição muda os números mais que o modelo** [Cohen et al. 2024]. Por isso, uma AUROC de 0,93 com Sepsis-2 e uma de 0,85 com Sepsis-3 não dizem qual modelo é melhor.
- **O t₀ no início da disfunção (H1) é o mais difícil e o mais útil.** Cohen et al. consideram H1 a convenção mais significativa clinicamente; com H2 ou H3, o modelo aprende a prever quando a equipe vai pedir a cultura. O projeto foi além de H1: o t₀ é o início do episódio de SOFA ≥ 2, e não a borda da janela da suspeita (decisão 23). Na primeira execução, essa borda era o t₀ de 57% das sepses que geravam janelas positivas.
- **O choque com lactato e vasopressor** é o do Sepsis-3 e o mesmo de Liu et al. e do TEW3S. Pessoa et al. definem o choque só pelo vasopressor, o que os próprios autores reconhecem que superestima o choque.

### 2.4. Abordagem: desenho, atributos e validação

| | Unidade de predição | Quem é avaliado | Divisão | Validação externa |
|---|---|---|---|---|
| Este projeto | Janela horária, horizonte de 6h | Sepse: só as horas com SOFA < 2; choque: todas as estadias | Por paciente, 5 partes, teste separado (olhado em 22/10 e na avaliação final) | Não |
| PhysioNet 2019 | Hora | Todos os pacientes de UTI | Por hospital, com um oculto | Sim (hospital C) |
| Moor et al. | Hora | Todos os pacientes de UTI | Por base | Sim |
| TEW3S | Hora, janelas de 1 a 12h | Estadias com suspeita de infecção | 70/10/10/10 | Não |
| LiSep | Hora | Todas as internações | Validação cruzada em 6 partes | Não |
| Zhang et al. | Paciente ou trecho | Pacientes de pronto-socorro | 80/10/10 aleatória | Não |
| Pessoa et al. | Paciente, na admissão | Pacientes sem vasopressor na admissão | Validação cruzada em 5 partes, sem teste separado | Não |

**Cuidados contra vazamento que o projeto toma e que nem sempre aparecem na literatura:**

1. **Divisão por paciente**, para que o mesmo paciente não esteja no treino e no teste. No Caso 1 de Zhang et al., os trechos positivos e negativos vêm do mesmo paciente com sepse.
2. **O conjunto em risco da sepse (decisão 24):** a hora em que o paciente já está com SOFA ≥ 2 não é avaliada. Sem isso, 67% das janelas negativas seriam pacientes que já estão com disfunção, fáceis de separar: numa execução intermediária sem o conjunto em risco (e com a ligação do antibiótico só pela estadia), a AUROC da validação cruzada era de 0,93, contra 0,83 na final, sem que o modelo previsse melhor.
3. **O que define o evento não entra como atributo.** O choque não usa o lactato, o vasopressor, o SOFA cardiovascular nem o número de gasometrias (decisões 14 e 16). A ausência dos valores da gasometria ainda diz se ela foi colhida; a sensibilidade sem a gasometria tira também esse sinal. O TEW3S usa o lactato e registra que o desempenho dependeu muito dele; em Pessoa et al., o cateter venoso central e o cateter de pressão arterial invasiva, que costumam acompanhar o uso de vasopressor, estão entre os atributos de um desfecho definido pelo vasopressor. A sensibilidade do projeto sem a gasometria e sem os marcadores de acidose mostrou que o modelo de choque não depende deles (AUROC de 0,912 para 0,907 na validação cruzada).
4. **Os exames entram pelo horário do resultado, e não da coleta** (decisão 13), com uma exceção: o SOFA da mimic-code usa a coleta. O peso entra pelo horário anotado, sem o recuo da `weight_durations`.
5. **O teste ficou separado, e o resultado final foi medido com as escolhas fixadas antes** (decisão 27). O teste foi olhado uma vez antes, em 22/10, e esse olhar levou às decisões 23 e 24; a avaliação final é a segunda. Pessoa et al. e LiSep relatam só a validação cruzada.

**O que a literatura faz e o projeto não faz:**

- **Validação externa**, em outros hospitais (Moor et al., PhysioNet 2019). A AUROC de Moor et al. caiu de 0,846 para 0,761 fora do local de treino, e a utilidade dos algoritmos do PhysioNet 2019 não se manteve no hospital oculto. É a principal limitação do projeto: os números valem para a MIMIC-IV.
- **Avaliação prospectiva e efeito em desfechos** (TREWS, COMPOSER). Nenhum trabalho retrospectivo, inclusive este, mostra que o alerta reduz a mortalidade.
- **Modelos de sequência** (LSTM, redes profundas). O projeto resume cada janela em atributos (médias, mínimos, tendências) e usa árvores de decisão, que Cohen et al. e Moor et al. mostram competitivas com as redes em dados horários de UTI.

### 2.5. Métricas e resultados

**A AUROC é a única métrica comum.** Na revisão sistemática de Fleuren et al. (2020), com 28 trabalhos, ela variou de 0,68 a 0,99 nos modelos de UTI, e os autores não puderam combinar os resultados porque as definições de sepse eram diferentes. A AUPRC, mais informativa com eventos raros, quase não é relatada:

| Trabalho | Evento | AUROC | AUPRC | Observação |
|---|---|---:|---:|---|
| **Este projeto, sepse** | Sepse em 6h, só SOFA < 2 | **0,859** | **0,101** (acaso 0,011) | Teste separado, por paciente |
| Moor et al. 2023 | Sepse, horária | 0,846 (interna); 0,761 (externa) | — | |
| Cohen et al. 2024 | Sepse em 6h, H1 | 0,832 | — | MIMIC-III, LightGBM |
| Zhang et al. 2021 | Sepse em 4h (Sepsis-2) | 0,84 a 0,94 | — | Pronto-socorro |
| Epic (Wong 2021; Kamran 2024) | Sepse | 0,63; 0,47 antes do tratamento | — | Validação externa de um modelo comercial |
| **Este projeto, choque** | Choque em 6h, todas as estadias | **0,927** | **0,065** (acaso 0,0023) | Sem lactato e sem vasopressor como atributos |
| Liu et al. 2019 | Choque (estado pré-choque) | 0,93 | — | Entre os pacientes com sepse |
| Fagerström et al. 2019 | Choque (Sepsis-2) | 0,83 | — | |
| Henry et al. 2015 | Choque (Sepsis-2) | 0,83 | — | |
| Pessoa et al. 2022 | Choque (vasopressor) | 0,98 a 1,00 | — | Uma predição por paciente, sem teste separado |

- **Na sepse, a AUROC do projeto (0,859) fica no nível dos trabalhos com o desenho mais parecido** (Moor et al., 0,846 interna; Cohen et al., 0,832 em H1). E isso apesar de o conjunto em risco tirar os negativos mais fáceis, um cuidado que esses trabalhos não descrevem.
- **No choque, a AUROC do projeto (0,927) fica perto da de Liu et al. (0,93) e acima da do LiSep e do TREWScore (0,83).** Liu et al. avaliam só os pacientes com sepse; o projeto avalia todas as estadias, sem os critérios do evento como atributos.
- **As AUROCs perto de 1,00 de Pessoa et al.** vêm de um desenho diferente (uma predição por paciente, sem horizonte, sem teste separado, com atributos que acompanham o desfecho) e não indicam um modelo melhor.
- **Recorte antes da suspeita de infecção.** O projeto repete a análise de Kamran et al.: nas janelas anteriores a qualquer suspeita, a AUROC da sepse cai de 0,86 para 0,82 e a AUPRC de 0,101 para 0,030. Antes de a equipe agir, o modelo ainda ordena bem os pacientes, ao contrário do Epic Sepsis Model (0,47), mas o valor preditivo cai.

**O alerta.** Poucos trabalhos relatam o custo do alerta (os alarmes falsos), que é o que decide se a equipe vai confiar nele:

| Trabalho | Detecção | Custo |
|---|---|---|
| **Este projeto, sepse, ponto de 80%** (silêncio de 6h) | 82,6% das sepses com alarme nas 6h anteriores | 19,8 alarmes falsos por verdadeiro (e 3,1 precoces); 1,00 alarme por dia nas estadias sem sepse; 46,4% delas com algum alarme; VPP por estadia de 11% |
| **Este projeto, sepse, ponto de 50%** | 60,9% das sepses | 8,8 alarmes falsos por verdadeiro; 0,33 alarme por dia; 21,2% das estadias sem sepse com alarme; VPP por estadia de 17% |
| **Este projeto, choque, ponto de 80%** (silêncio de 6h) | 87,6% dos choques com alarme nas 6h anteriores | 50,9 alarmes falsos por verdadeiro (e 2,7 precoces); 0,47 alarme por dia nas estadias sem choque; 26,9% delas com algum alarme; VPP por estadia de 6% |
| **Este projeto, choque, ponto de 50%** | 55,0% dos choques | 19,1 alarmes falsos por verdadeiro; 0,11 alarme por dia; 9,1% das estadias sem choque com alarme; VPP por estadia de 11% |
| Moor et al. 2023 | 80% das sepses, 3,7h antes | 1,4 alarme falso por verdadeiro |
| TEW3S (Kim et al. 2024) | 94% dos choques nas 8h anteriores | 4 alarmes falsos por verdadeiro; especificidade de 0,48 por estadia |
| Epic Sepsis Model (Wong et al. 2021) | 33% das sepses | Alerta em 18% de todas as internações |

Na sepse, os alarmes por dia do projeto contam só as horas com SOFA < 2, as do conjunto em risco (30,9% das horas das estadias sem sepse, em metade dessas estadias): o alerta é pensado para rodar enquanto o paciente ainda não tem disfunção orgânica. Os trabalhos da tabela contam todas as horas ou internações.

- **A regra do silêncio de 6h foi a melhoria de maior efeito no projeto.** Com a mesma sensibilidade por estadia (80%), ela reduziu os alarmes de 3,4 para 0,9 por dia na sepse e de 1,4 para 0,4 no choque (notebook 09, seção 6, parte 4 do treino). Silêncios mais longos (12h e 24h) não ajudaram: suprimem o alarme justamente nas horas antes do evento. Os próprios autores do TEW3S sugerem, como trabalho futuro, suprimir os alarmes depois do tratamento.
- **As unidades de custo são diferentes** (alarmes por dia, alarmes falsos por verdadeiro, proporção de internações alertadas) e não se convertem uma na outra sem os dados de cada estudo. A comparação é de ordem de grandeza.
- **Na unidade de Moor et al. e do TEW3S, o custo do projeto é maior** (revisão de 04/11). Até 30/10, este documento concluía que o custo era da mesma ordem ou menor, comparando os alarmes por dia do projeto com os alarmes falsos por verdadeiro deles. Contando os alarmes um a um (decisão 29), são 19,8 alarmes falsos por verdadeiro na sepse e 50,9 no choque com 80% de sensibilidade, e 8,8 e 19,1 com 50%, contra 1,4 de Moor et al. (com 80%) e 4 do TEW3S (com 94%). Parte da diferença vem da proporção de eventos: 18,8% das estadias em Moor et al. e 37% no TEW3S, contra 6,6% das estadias avaliadas pelo modelo de sepse e 2,1% pelo de choque; com menos eventos, cada alarme verdadeiro vem com mais falsos, mesmo com a mesma discriminação. A definição do alarme verdadeiro também pesa: no projeto, só conta o alarme nas 6h antes do evento, e os precoces (2 a 3 por verdadeiro) não entram nem como verdadeiros nem como falsos. Com o alarme verdadeiro até 12h antes, como no PhysioNet 2019, e o silêncio de 12h (notebook 10), o custo no ponto de 80% cai para 13,2 na sepse e 26,9 no choque, com a mesma sensibilidade.

## 3. Síntese

| Eixo | Onde o projeto se aproxima da literatura | Onde se diferencia |
|---|---|---|
| Objetivo | Alerta horário, como o PhysioNet 2019, Moor et al. e o TEW3S | Os dois alvos com o mesmo desenho; o choque entre todas as estadias de UTI |
| Dados | MIMIC, a base mais usada | A versão mais recente (IV v3.1); sem validação externa |
| Definição | Sepsis-3 nos dois alvos, como os trabalhos mais recentes | t₀ no início do episódio de SOFA ≥ 2 (decisão 23); suspeita sem a profilaxia e o rastreamento (decisão 3) |
| Desenho | Janelas horárias e horizonte fixo | Conjunto em risco na sepse (decisão 24); sem os critérios do evento como atributos |
| Modelos | Árvores de decisão com gradiente (LightGBM, XGBoost), comparadas com a regressão logística e com SOFA e qSOFA | Sem modelos de sequência |
| Avaliação | AUROC | AUPRC, alarmes por dia, regra do alerta, calibração e o recorte antes da suspeita (Kamran et al.) |
| Resultado | AUROC no nível dos trabalhos com desenho parecido (0,85 na sepse; 0,93 no choque) | Custo do alerta relatado por dia, por estadia e por alarme, em dois pontos de operação; mais alto que o de Moor et al. e do TEW3S (19,8 e 50,9 alarmes falsos por verdadeiro com 80%; 8,8 e 19,1 com 50%) |

## 4. Conclusão

**Os resultados do projeto estão no nível da literatura com o desenho mais comparável.** Na predição da sepse nas próximas 6h, a AUROC de 0,859 no teste é equivalente à de Moor et al. (0,846, validação interna) e à de Cohen et al. (0,832, com o t₀ na disfunção orgânica), os dois trabalhos que usam a MIMIC, o Sepsis-3 e a predição horária. Na predição do choque séptico, a AUROC de 0,927 é próxima da de Liu et al. (0,93) e superior à do TREWScore e do LiSep LSTM (0,83). Nos dois alvos, o modelo supera com folga os escores clínicos usados à beira do leito: na sepse, o SOFA e o qSOFA ficam perto do acaso entre os pacientes ainda sem disfunção (AUROC de 0,56); no choque, o SOFA tem AUROC de 0,80.

**As AUROCs mais altas da literatura não indicam modelos melhores, e sim perguntas mais fáceis.** Os valores entre 0,93 e 1,00 vêm de desenhos em que o modelo prevê se o evento acontece em algum momento, a partir de uma única avaliação; de definições mais amplas do evento (Sepsis-2, ou o choque só pelo vasopressor); de avaliações sem um conjunto de teste separado; ou de atributos que acompanham o próprio desfecho. Como mostram Cohen et al. (2024) e Fleuren et al. (2020), a definição do evento e o desenho mudam os números mais que o algoritmo. Por isso, o projeto compara o seu desempenho com o acaso e com o SOFA, e não só com os números publicados.

**O que o projeto acrescenta à comparação é o rigor do desenho e a avaliação do alerta.** Quatro escolhas tornam o problema mais difícil, mas o resultado mais confiável:

- o t₀ da sepse no início do episódio de SOFA ≥ 2 (decisão 23), e não no momento em que a equipe pede a cultura;
- o conjunto em risco (decisão 24), que só avalia quem ainda pode desenvolver a sepse;
- a exclusão do lactato, do vasopressor e das contagens de gasometria do modelo de choque, confirmada pela sensibilidade sem os marcadores de acidose;
- o teste por paciente, separado do treino, com as escolhas do resultado final fixadas antes de medi-lo (o teste foi olhado em 22/10 e em 30/10, e as revisões que vieram disso estão registradas).

Além disso, o projeto relata o que a maior parte da literatura omite: a AUPRC, a calibração e o custo do alerta. Com a regra do silêncio de 6h e o ponto de 80%, o alerta antecipa 83% das sepses e 88% dos choques com 1,00 e 0,47 alarme por dia nas estadias sem o evento (na sepse, contando só as horas com SOFA < 2). Na unidade de Moor et al. e do TEW3S, porém, o custo é maior: 19,8 alarmes falsos por verdadeiro na sepse e 50,9 no choque, contra 1,4 e 4, em populações com mais eventos. O ponto de 50% reduz o custo para 8,8 e 19,1, pegando 61% das sepses e 55% dos choques: o custo do alerta é uma escolha, e o projeto mostra a troca inteira (a tabela de compromisso do notebook 09) em vez de um ponto só. A comparação com o Epic Sepsis Model (alerta em 18% das internações, 33% das sepses detectadas, segundo Wong et al. 2021) também depende do ponto de operação, e o de 50% (decisão 29) é o mais próximo dele.

**As limitações são, em grande parte, as da área.** Os modelos foram desenvolvidos e testados num único centro (o BIDMC, pela MIMIC-IV), e a experiência de Moor et al. e do PhysioNet 2019 mostra que o desempenho cai em outros hospitais. A avaliação é retrospectiva: só estudos prospectivos como o TREWS e o COMPOSER mostraram associação do alerta com menor mortalidade. E, como apontam Kamran et al. (2024), parte do sinal aparece quando a equipe já está agindo: antes de qualquer suspeita de infecção, a AUPRC da sepse cai de 0,101 para 0,030, embora a AUROC se mantenha em 0,82, muito acima dos 0,47 do modelo comercial no mesmo recorte. Há também limitações próprias do projeto: o choque usa só o lactato da gasometria (com o lactato anotado na `chartevents`, haveria 7,3% mais choques), o SOFA conta os exames pela coleta, e o teste foi olhado antes da avaliação final, em 22/10, e de novo em 30/10, o que motivou a revisão de 04/11 (decisões 28 a 30).

**Os próximos passos naturais seguem dessas limitações:**

- validar os modelos em outra base (a eICU, com hospitais dos EUA, ou uma base brasileira, onde os trabalhos ainda são de um único hospital e com muitos dados ausentes);
- testar outros horizontes (4h e 12h);
- avaliar o alerta prospectivamente, com o desfecho clínico como medida de sucesso.

## Referências citadas
- Adams, R., Henry, K. E., Sridharan, A. et al. (2022). Prospective, multi-site study of patient outcomes after implementation of the TREWS machine learning-based early warning system for sepsis. *Nature Medicine*, 28(7):1455–1460.
- Boussina, A., Shashikumar, S. P., Malhotra, A. et al. (2024). Impact of a deep learning sepsis prediction model on quality of care and survival. *npj Digital Medicine*. doi:10.1038/s41746-023-00986-6.
- Cesario, E. O., Gumiel, Y. B., Martins, M. C. M., Dias, V. M. C. H., Moro, C., Carvalho, D. R. (2021). Early identification of patients at risk of sepsis in a hospital environment. *Brazilian Archives of Biology and Technology*, 64(spe). doi:10.1590/1678-4324-75years-2021210142.
- Cohen, S. N. et al. (2024). Subtle variation in sepsis-III definitions markedly influences predictive performance within and across methods. *Scientific Reports*, 14:1920.
- Fagerström, J., Bång, M., Wilhelms, D., Chew, M. S. (2019). LiSep LSTM: a machine learning algorithm for early detection of septic shock. *Scientific Reports*, 9:15132.
- Fleuren, L. M., Klausch, T. L. T., Zwager, C. L. et al. (2020). Machine learning for the prediction of sepsis: a systematic review and meta-analysis of diagnostic test accuracy. *Intensive Care Medicine*, 46:383–400.
- Henry, K. E., Hager, D. N., Pronovost, P. J., Saria, S. (2015). A targeted real-time early warning score (TREWScore) for septic shock. *Science Translational Medicine*, 7(299):299ra122.
- Kamran, F., Tjandra, D., Heiler, A. et al. (2024). Evaluation of sepsis prediction models before onset of treatment. *NEJM AI*, 1(3).
- Kim, G., Lee, S. W., Kim, S. J. et al. (2024). Development of continuous warning system for timely prediction of septic shock. *Frontiers in Physiology*, 15:1389693.
- Liu, R., Greenstein, J. L., Granite, S. J. et al. (2019). Data-driven discovery of a novel sepsis pre-shock state predicts impending septic shock in the ICU. *Scientific Reports*, 9:6145.
- Moor, M., Bennett, N., Plečko, D. et al. (2023). Predicting sepsis using deep learning across international sites: a retrospective development and validation study. *eClinicalMedicine*, 62:102124.
- Pessoa, S. M. B., Oliveira, B. S. S., Santos, W. G. et al. (2022). Predição de choque séptico e hipovolêmico em pacientes de unidade de terapia intensiva com o uso de machine learning. *Revista Brasileira de Terapia Intensiva*, 34(4). doi:10.5935/0103-507X.20220280-pt.
- Reyna, M. A., Josef, C. S., Jeter, R. et al. (2020). Early prediction of sepsis from clinical data: the PhysioNet/Computing in Cardiology Challenge 2019. *Critical Care Medicine*, 48(2):210–217.
- Wong, A., Otles, E., Donnelly, J. P. et al. (2021). External validation of a widely implemented proprietary sepsis prediction model in hospitalized patients. *JAMA Internal Medicine*, 181(8):1065–1070.
- Zhang, D., Yin, C., Hunold, K. M., Jiang, X., Caterino, J. M., Zhang, P. (2021). An interpretable deep-learning model for early prediction of sepsis in the emergency department. *Patterns*, 2(2):100196.
