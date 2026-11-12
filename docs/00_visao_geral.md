# Visão geral: o caminho do projeto e o quadro de decisões

> Ponto de entrada da documentação do TCC *Predição de Sepse e Choque Séptico utilizando Aprendizado de Máquina na Base de Dados MIMIC-IV*. Mostra a sequência das etapas (cada notebook com o seu documento), a linha do tempo das mudanças de rumo e o **quadro de todas as decisões**, com a situação de cada uma.

## 1. A pergunta

> **A cada hora de UTI, com os dados das últimas 12 horas, prever se o paciente vai ter sepse, ou choque séptico, nas próximas 6 horas.**

Dois modelos, o mesmo desenho:

| | Modelo de sepse | Modelo de choque séptico |
|---|---|---|
| Evento | Sepse (Sepsis-3): suspeita de infecção + SOFA ≥ 2 entre 48h antes e 24h depois dela; o início é a hora em que começou o episódio de SOFA ≥ 2 | Choque séptico: sepse + vasopressor + lactato > 2 mmol/L; nunca antes do início da sepse (decisão 28) |
| População | Todas as estadias de UTI de adultos, nas horas com SOFA < 2 (decisão 24) | Todas as estadias de UTI de adultos |
| Exemplos | Uma janela por hora de cada estadia, até o evento ou a saída | Idem |
| Referências clínicas | SOFA e qSOFA no momento da predição | Idem |

## 2. A sequência

Cada etapa tem um notebook, que faz as análises e gera os gráficos, e um documento, que registra o que foi aprendido e as decisões tomadas.

| Etapa | Notebook | Documento | Pergunta |
|---|---|---|---|
| Coleta e validação | — | [01](01_coleta_e_validacao_dos_dados.md) | A base está íntegra? O que a mimic-code já resolve? |
| Exploração | [01](../notebooks/01_exploracao_das_tabelas.ipynb) | [02](02_exploracao_das_tabelas.md) | Como os dados estão dispostos no tempo? Quais vazamentos existem? |
| Conceitos | — | [03](03_variaveis_alvo_e_escores.md) | O que são SOFA, sepse, choque e os escores? Como a `sepsis3` é construída? |
| Sepse | [02](../notebooks/02_definicao_da_sepse.ipynb) | [04](04_definicao_da_sepse.md) | O que conta como sepse, e quando ela começa? |
| Choque séptico | [03](../notebooks/03_definicao_do_choque.ipynb) | [05](05_definicao_do_choque.md) | O que conta como choque, e quando ele começa? |
| Janelas e rótulos | [04](../notebooks/04_janelas_e_rotulos.ipynb) | [06](06_janelas_e_rotulos.md) | Que exemplos cada estadia gera, e qual é a resposta certa? |
| Atributos | [05](../notebooks/05_atributos_das_janelas.ipynb) | [07](07_atributos.md) | O que o modelo sabe do paciente em cada janela? |
| Modelos | [06](../notebooks/06_modelos_sepse.ipynb) e [07](../notebooks/07_modelos_choque.ipynb) | [08](08_modelagem_e_avaliacao.md) | Os modelos antecipam o evento melhor que os escores clínicos? |
| Teste e melhorias | [08](../notebooks/08_avaliacao_no_teste.ipynb) e [09](../notebooks/09_melhorias.ipynb) | [09](09_resultados_revisao_e_melhorias.md) | Como os modelos se saem no teste? O que melhora o alerta? |
| Sensibilidades do alerta | [10](../notebooks/10_sensibilidades_do_alerta.ipynb) | [09](09_resultados_revisao_e_melhorias.md), seções 11 e 12.4 | O alerta melhora com o horizonte de 12h, ou com um portão para o alerta de choque? |
| Literatura | — | [10](10_comparacao_com_a_literatura.md) | Como os resultados se comparam com os trabalhos de predição de sepse e de choque séptico? |

O código compartilhado fica em `src/`:

| Módulo | Conteúdo |
|---|---|
| `db.py` | Conexão com o PostgreSQL (credenciais do `.env`) |
| `sepse.py` | Tabela de sepse e tabela de suspeitas de infecção, nas definições `mimic` e `physionet` |
| `choque.py` | Tabela de choque séptico |
| `janelas.py` | Grade horária de cada estadia e rótulos dos dois alvos |
| `atributos.py` | Os seis blocos de atributos, por somas móveis em faixas horárias |
| `modelagem.py` | Divisão por paciente, leitura da amostra de treino, modelos, busca de hiperparâmetros, métricas com pesos, avaliação por estadia, regras do alerta, alarmes um a um e matriz de confusão por estadia, SHAP |
| `graficos.py` | Cores e estilo dos gráficos |

## 3. A linha do tempo

| Data (2026) | O que aconteceu | Decisões |
|---|---|---|
| 23 a 29/09 | Ambiente, carga e validação da MIMIC-IV v3.1; geração dos 65 conceitos da mimic-code | — |
| 29/09 | Exploração das tabelas, dos escores e da `sepsis3`; os dois alvos e as ponderações sobre cada um | 1, 4, 5, 8 |
| 08/10 | Primeiras coortes, com **um exemplo por estadia**. A maior parte das sepses começa antes ou logo no início da UTI: o **choque** vira o modelo principal, entre os pacientes com sepse | 2, 7 |
| 13 e 14/10 | O sorteio do momento dos negativos criou um viés e foi trocado pela amostragem pelo conjunto de risco; a definição da sepse passa ao **estilo do PhysioNet 2019**, que tira a profilaxia cirúrgica e o rastreamento | 3, 6, 9, 10, 11, 12 |
| 15/10 | Atributos (seis blocos) e primeiros modelos do choque, por estadia | 13 a 18 |
| 18/10 | Revisão da suspeita de infecção: o antibiótico iniciado antes da UTI e o **t₀ da sepse**, que em sete de cada dez casos era a suspeita de infecção (em seis de cada dez, o pedido da cultura) | 19 |
| 21/10 | O t₀ do modelo de sepse passa a ser o SOFA ≥ 2. **Reestruturação**: janelas deslizantes horárias para os dois alvos, e o choque passa a ser previsto entre todas as estadias de UTI | 1, 7, 10, 20, 21, 22 |
| 21 e 22/10 | Primeira execução completa, teste, melhorias e revisão ([documento 09](09_resultados_revisao_e_melhorias.md)): em 57% dos positivos da sepse, o t₀ era a borda da janela da suspeita | — |
| 29/10 | O t₀ do modelo de sepse passa a ser o **início do episódio de SOFA ≥ 2** que contém o `sofa_time`. Revisão dos atributos: o modelo de sepse passa a avaliar só as janelas com SOFA < 2 (**conjunto em risco**), o peso entra pelo horário do registro e o choque perde as contagens de gasometria. As pendências são decididas: o antibiótico iniciado antes da UTI passa a contar, os parâmetros do choque são comparados, o vasopressor em curso e as suspeitas sem sepse são avaliados à parte, e entra a calibração | 1, 4, 11, 14, 19, 22, 23, 24, 25, 26, 27 |
| 29 e 30/10 | **Execução final** dos notebooks 02 a 09 ([documento 09](09_resultados_revisao_e_melhorias.md), seção 8): a comparação dos parâmetros do choque mantém a decisão 11; no teste, o LightGBM tem AUPRC de 0,094 na sepse e 0,054 no choque (9 e 24 vezes o acaso); com o silêncio de 6h, o alerta pega 86% das sepses e 88% dos choques, com 1,25 e 0,50 alarmes por dia. O desenho fica congelado (até a revisão de 04/11) | 11, 25, 27 |
| 04/11 | **Revisão das matrizes de confusão do teste** ([documento 09](09_resultados_revisao_e_melhorias.md), seção 9). A matriz do choque tinha mais estadias que a da sepse, e os choques não estavam entre as sepses: as populações dos dois modelos são diferentes (298 dos 332 choques do teste são de pacientes que chegaram a 12h de UTI já com sepse), mas a revisão achou um defeito real, 23% dos choques começando antes da sepse. Os alarmes falsos eram altos e não eram contados um a um. O choque passa a nunca começar antes da sepse, o alerta ganha um segundo ponto de operação (50% das estadias com o evento) e a contagem dos alarmes falsos por verdadeiro, e a divisão dos pacientes fica gravada. Os resultados saem da próxima execução dos notebooks 03 a 09 | 22, 27, 28, 29, 30 |
| 04 a 08/11 | **Execução dos notebooks 03 a 09** com as decisões 28 a 30 ([documento 09](09_resultados_revisao_e_melhorias.md), seção 10): 5.972 choques (15 a menos), nenhum antes da sepse; o teste tem os mesmos pacientes. Com a nova amostra de negativas, a seleção de blocos muda (sepse com tratamentos e SOFA; choque com tratamentos no lugar da demografia), e no teste o LightGBM tem AUPRC de 0,103 na sepse e 0,066 no choque (0,094 e 0,054 em 30/10), dentro dos intervalos. No resultado final (notebook 09), o modelo melhorado empata com o ponto de partida; no ponto de 80%, o alerta pega 83% das sepses e 88% dos choques com 19,8 e 50,9 alarmes falsos por verdadeiro, e no de 50%, 61% e 55% com 8,8 e 19,1 | 18, 25, 27, 29 |
| 08/11 | **Sensibilidades do alerta** (notebook 10; [documento 09](09_resultados_revisao_e_melhorias.md), seção 11): o horizonte de 12h, com e sem treinar de novo, e o alerta de choque só depois do primeiro antibiótico IV ou da primeira hemocultura. Com 12h, os alarmes falsos por verdadeiro caem quase à metade (com o modelo de partida, antes das decisões 31 a 35: sepse 22,2 → 13,2; choque 51,0 → 26,9, no ponto de 80%; refeito em 12/11), pela contagem e pelo silêncio de 12h, e não pelo modelo; o portão não reduz os alarmes, porque abre em 77% das estadias sem choque. Análises feitas depois do teste; o resultado principal continua o do notebook 09 | — |
| 11/11 | **Revisão do código e das referências** ([documento 09](09_resultados_revisao_e_melhorias.md), seção 12). A revisão achou defeitos que mudam resultados: o t₀ da sepse no fim da hora do SOFA dava uma positiva fácil por estadia; a busca do choque ainda partia da âncora antiga; a grade de limiares era grossa nos pontos de operação, e o limiar era escolhido num modelo e aplicado a outro. Também corrigiu o horário dos exames, a primeira suspeita de infecção e conferências que não testavam nada, além das referências e dos números dos documentos | 31, 32, 33, 34, 35 |
| 12/11 | **Execução dos notebooks 02 a 10** com as decisões 31 a 35 ([documento 08](08_modelagem_e_avaliacao.md), seções 5.1 e 5.2; [documento 09](09_resultados_revisao_e_melhorias.md), seções 12.3 e 12.4): 6.253 choques (281 a mais); a sepse cai no teste (AUPRC de 0,103 para 0,058; AUROC de 0,860 para 0,834), e o choque fica igual (0,068 e 0,928). Nenhuma melhoria do notebook 09 é aceita. No ponto de 80%, o alerta pega 79% das sepses e 84% dos choques, com 29,2 e 45,7 alarmes falsos por verdadeiro; no de 50%, 54% e 55%, com 14,4 e 17,9. No notebook 10, com as variantes nas mesmas janelas, o horizonte de 12h continua cortando quase à metade os alarmes falsos por verdadeiro (ponto de 80%: sepse 26,2 → 14,5; choque 42,3 → 25,1), e o portão do choque não reduz os alarmes em nenhum dos dois pontos | 27, 29, 35 |

A versão anterior à reestruturação (notebooks por estadia, documentos 04 a 06 antigos) está na branch `backup-antes-da-reestruturacao`.

## 4. Quadro de decisões

Situações: **adotada**; **revista** (mudou ao longo do projeto; vale a escolha atual); **substituída** (deixou de se aplicar por outra decisão); **pendente**.

| Situação | Decisões |
|---|---|
| Adotada | 3, 4, 5, 6, 8, 11, 12, 13, 15, 16, 17, 18, 19, 20, 21, 24, 25, 26, 30, 31, 32, 33, 34, 35 |
| Revista | 1, 2, 7, 14, 22, 23, 27, 28, 29 |
| Substituída | 9, 10 |
| Pendente | nenhuma (as sensibilidades ainda não feitas estão na seção 5) |

### Decisão 1: t₀ da sepse

- **Escolha atual:** **modelo de sepse:** o SOFA ≥ 2 (H1), no início do episódio (decisão 23). **Choque:** o primeiro entre a suspeita e o `sofa_time`, só como âncora do período de busca.
- **Situação:** revista em 21/10 (era o primeiro dos dois nos dois modelos) e em 29/10 (decisão 23).
- **Alternativa:** o primeiro dos dois no modelo de sepse.
- **Referências:** Cohen et al. 2024; Kamran et al. 2024; Reyna et al. 2020.
- **Detalhes:** [documento 04](04_definicao_da_sepse.md), seção 4.

### Decisão 2: eventos que começam antes ou logo no início da UTI

- **Escolha atual:** não geram janelas daquele alvo: só há janela inteira depois de 12h de UTI.
- **Situação:** revista em 21/10 (no desenho por estadia, eram excluídos e motivaram o foco no choque).
- **Detalhes:** [documento 06](06_janelas_e_rotulos.md), seção 3.

### Decisão 3: definição da sepse (profilaxia e rastreamento)

- **Escolha atual:** estilo PhysioNet 2019: antibiótico IV ativo em cada um dos 3 dias a partir do início (ou até o óbito) e hemocultura. A regra é mais frouxa que as "72h consecutivas" do PhysioNet: em 16% das sepses, o antibiótico IV termina antes de 72h ([documento 04](04_definicao_da_sepse.md), seção 2).
- **Situação:** adotada.
- **Alternativa:** a `sepsis3` da mimic-code (`DEFINICAO_SEPSE = "mimic"`).
- **Referências:** Reyna et al. 2020; Rockenschaub et al. 2023; Rhee et al. 2017; Seymour et al. 2016.
- **Detalhes:** [documento 04](04_definicao_da_sepse.md), seção 2.

### Decisão 4: estadias com suspeita de infecção sem disfunção

- **Escolha atual:** negativas no modelo de sepse; o teste mostra à parte os alarmes nessas estadias, contra as estadias sem nenhuma suspeita.
- **Situação:** adotada em 29/10.
- **Detalhes:** [documento 04](04_definicao_da_sepse.md), seção 5.

### Decisão 5: reposição volêmica no choque

- **Escolha atual:** não verificada; declarada como limitação.
- **Situação:** adotada.
- **Alternativa:** exigir um volume mínimo de fluidos.
- **Detalhes:** [documento 05](05_definicao_do_choque.md), seção 1.

### Decisão 6: lactato no choque

- **Escolha atual:** exigido; as sepses com vasopressor e nenhum lactato medido ficam "sem choque". O lactato é só o da gasometria (`bg`): com o lactato anotado na `chartevents`, haveria 440 choques a mais (+7,3%), e 460 começariam cerca de 4h antes. Fica como limitação e sensibilidade futura ([documento 05](05_definicao_do_choque.md), seção 7).
- **Situação:** adotada.
- **Alternativa:** sem essas estadias (`SENSIBILIDADE_LACTATO`).
- **Referências:** Shankar-Hari et al. 2016.
- **Detalhes:** [documento 05](05_definicao_do_choque.md), seção 3.

### Decisão 7: população do modelo de choque

- **Escolha atual:** todas as estadias de UTI.
- **Situação:** revista em 21/10 (eram só as sepses).
- **Detalhes:** [documento 05](05_definicao_do_choque.md), seção 5.

### Decisão 8: escores de referência

- **Escolha atual:** SOFA e qSOFA no momento da predição.
- **Situação:** adotada.
- **Alternativa:** NEWS/MEWS (sugeridos, não implementados).
- **Referências:** Seymour et al. 2016; Vincent et al. 1996.
- **Detalhes:** [documento 08](08_modelagem_e_avaliacao.md), seção 4.

### Decisão 9: momento da predição dos negativos

- **Escolha atual:** amostragem pelo conjunto de risco, até 10 por positivo.
- **Situação:** substituída pela 20.
- **Referências:** Lubin e Gail 1984.
- **Detalhes:** [documento 06](06_janelas_e_rotulos.md), seção 2.

### Decisão 10: início da avaliação no choque

- **Escolha atual:** desde o primeiro critério da sepse.
- **Situação:** substituída pela 7 revista: todas as estadias são avaliadas desde 12h de UTI.
- **Detalhes:** [documento 05](05_definicao_do_choque.md), seção 5.

### Decisão 11: parâmetros do choque

- **Escolha atual:** tolerância de 6h entre lactato e vasopressor; busca de 24h antes a 72h depois do t₀ da sepse. Comparados com 3h e 12h de tolerância e com as buscas de 12h antes a 48h depois e de 48h antes a 96h depois (notebook 03, seção 7).
- **Situação:** adotada em 29/10 e mantida pela comparação: nas alternativas, os choques vão de 5.917 a 6.397 (6.253 no principal, com as decisões 28, 31 e 32) e a mortalidade de 44,4% a 45,5% (45,1%), na execução de 12/11; em 08/11, eram de 5.553 a 6.215 (5.972) e de 45,6% a 46,6% (46,1%).
- **Alternativa:** 3h e 12h; outros períodos.
- **Detalhes:** [documento 05](05_definicao_do_choque.md), seção 1.

### Decisão 12: janela do SOFA na definição da sepse

- **Escolha atual:** a da mimic-code: SOFA ≥ 2 de 48h antes a 24h depois da suspeita.
- **Situação:** adotada.
- **Alternativa:** a do PhysioNet (24h antes a 12h depois, aumento de 2).
- **Referências:** Seymour et al. 2016.
- **Detalhes:** [documento 04](04_definicao_da_sepse.md), seção 2.

### Decisão 13: atraso do resultado dos exames

- **Escolha atual:** os exames entram pelo horário do resultado (`storetime`); a gasometria, pela coleta. Exceção: o SOFA da mimic-code conta os exames pela coleta, e isso vale para o SOFA como atributo, como referência e no conjunto em risco ([documento 07](07_atributos.md), seção 5).
- **Situação:** adotada.
- **Detalhes:** [documento 07](07_atributos.md), seção 2.

### Decisão 14: gasometria no modelo de choque

- **Escolha atual:** entra sem o lactato e sem as contagens de gasometria (`ph_n`, `excesso_base_n`, `pao2_n`, `paco2_n`, `pao2_fio2_n`), que dizem quantas vezes o lactato foi medido. A ausência dos valores da gasometria continua dizendo se ela foi colhida; só a sensibilidade sem a gasometria tira esse sinal.
- **Situação:** revista em 29/10 (as contagens entravam).
- **Alternativa:** sem a gasometria inteira e sem os marcadores de acidose. Testada em 01/11 (notebook 07): AUPRC de 0,036 e AUROC de 0,907 na validação cruzada, contra 0,037 e 0,912 na execução principal da mesma data; o modelo não depende desses marcadores.
- **Detalhes:** [documento 07](07_atributos.md), seção 4.

### Decisão 15: valores fisiologicamente impossíveis

- **Escolha atual:** descartados antes do resumo (a medição vira ausente).
- **Situação:** adotada.
- **Referências:** van de Water et al. 2024; Harutyunyan et al. 2019.
- **Detalhes:** [documento 07](07_atributos.md), seção 3.

### Decisão 16: SOFA como atributo no choque

- **Escolha atual:** sem o componente cardiovascular (que pontua pelo vasopressor) e sem o total.
- **Situação:** adotada.
- **Detalhes:** [documento 07](07_atributos.md), seção 4.

### Decisão 17: janela dos exames

- **Escolha atual:** 24h; os outros blocos usam 12h.
- **Situação:** adotada.
- **Alternativa:** 12h.
- **Detalhes:** [documento 07](07_atributos.md), seção 2.

### Decisão 18: seleção de atributos e hiperparâmetros

- **Escolha atual:** seleção progressiva por blocos e busca aleatória, na validação cruzada do treino.
- **Situação:** adotada. A seleção depende da amostra de negativas: em 29/10, os dois alvos ficaram com exames, sinais vitais e demografia; em 04/11, com o sorteio novo (decisão 30), a sepse ganhou os tratamentos e o SOFA (215 atributos) e o choque trocou a demografia pelos tratamentos (178 atributos). Os últimos blocos escolhidos ganham perto do desvio-padrão entre as partes da validação cruzada.
- **Referências:** Bergstra e Bengio 2012.
- **Detalhes:** [documento 08](08_modelagem_e_avaliacao.md), seção 3.

### Decisão 19: antibiótico iniciado antes da UTI

- **Escolha atual:** o antibiótico iniciado antes da UTI conta, ligado à próxima estadia de UTI da mesma internação (`LIGAR_PELA_INTERNACAO = True`).
- **Situação:** adotada em 29/10 (até então, só contava o iniciado na UTI).
- **Alternativa:** a regra da mimic-code, só o antibiótico iniciado na UTI (`LIGAR_PELA_INTERNACAO = False`), como sensibilidade.
- **Referências:** Seymour et al. 2016.
- **Detalhes:** [documento 04](04_definicao_da_sepse.md), seção 3.

### Decisão 20: forma dos exemplos

- **Escolha atual:** janelas deslizantes: uma janela por hora de cada estadia.
- **Situação:** adotada em 21/10, no lugar de um exemplo por estadia.
- **Referências:** Reyna et al. 2020.
- **Detalhes:** [documento 06](06_janelas_e_rotulos.md), seção 2.

### Decisão 21: desbalanceamento no treino

- **Escolha atual:** todas as janelas positivas e 5% das negativas, sorteadas de forma uniforme; peso 1 / fração nas métricas. No modelo final da sepse (decisões 25 e 27), 15%.
- **Situação:** adotada.
- **Alternativa:** outras frações.
- **Detalhes:** [documento 06](06_janelas_e_rotulos.md), seção 6.

### Decisão 22: avaliação

- **Escolha atual:** por janela (AUPRC, AUROC e calibração, com o escore corrigido da subamostragem), por estadia (sensibilidade, estadias sem o evento com alarme, VPP por estadia, antecedência do alerta, alarmes por dia) e por alarme (alarmes falsos e precoces por alarme verdadeiro, decisão 29), com a regra do alerta escolhida na parte 4 entre seis: a cada hora, 2 horas seguidas, média de 3 horas e silêncio de 6h, 12h ou 24h depois de cada alarme. Na sepse, os alarmes por dia contam só as horas do conjunto em risco (SOFA < 2), porque o modelo de sepse só avalia essas horas. Recortes: a sepse só antes da suspeita de infecção e nas estadias com suspeita sem sepse (decisão 4); o choque sem os rótulos incertos do lactato (decisão 6) e com e sem vasopressor em curso (decisão 26). O teste de 30/10 devia ser a avaliação final; a matriz de confusão dele motivou a revisão de 04/11 (decisões 28 a 30), que não ajusta nada ao teste (os limiares e as regras continuam saindo do treino), mas foi motivada por ele: isso fica registrado como limitação. A revisão do código de 11/11 (decisões 31 a 35) corrigiu defeitos achados na leitura do código; só a decisão 35 partiu de um resultado do teste (a sensibilidade do teste sempre acima da da parte 4). Ela mudou definições depois de o teste ter sido visto em 22/10, 30/10 e 08/11, e a execução de 12/11 é a quarta avaliação no teste.
- **Situação:** revista em 29/10 (entraram a regra do alerta do notebook 09, a calibração e os recortes das decisões 4 e 26) em 04/11 (os alarmes contados um a um, o silêncio de 12h e de 24h e os dois pontos de operação) e em 11/11 (a primeira suspeita de qualquer tipo no recorte, decisão 34, e o alerta no teste com o modelo das partes 1 a 3, decisão 35).
- **Referências:** Kamran et al. 2024.
- **Detalhes:** [documento 08](08_modelagem_e_avaliacao.md), seção 5.

### Decisão 23: t₀ da sepse quando o SOFA ≥ 2 vem de antes da janela da suspeita

- **Escolha atual:** o início do episódio contínuo de SOFA ≥ 2 que contém o `sofa_time` (`sofa_onset_time`); nas outras sepses, é o próprio `sofa_time`.
- **Situação:** adotada em 29/10; refinada em 11/11 pela decisão 32 (o t₀ passa ao início da primeira hora do episódio, `inicio_sepse`).
- **Alternativa:** excluir essas sepses como rótulo incerto; manter o `sofa_time` e declarar a limitação.
- **Detalhes:** [documento 04](04_definicao_da_sepse.md), seção 4.5; [documento 09](09_resultados_revisao_e_melhorias.md), seção 5.1.

### Decisão 24: conjunto em risco da sepse

- **Escolha atual:** as janelas com SOFA total ≥ 2 no momento da predição ficam sem rótulo de sepse; o modelo de sepse só avalia quem ainda pode começar um episódio de SOFA ≥ 2.
- **Situação:** adotada em 29/10.
- **Alternativa:** manter essas janelas como negativas (67% das negativas, com 0,03% de positivas).
- **Detalhes:** [documento 06](06_janelas_e_rotulos.md), seção 3.1.

### Decisão 25: atributos de contexto e limpeza dos atributos

- **Escolha atual:** passos aceitos só com ganho (ou sem perda) de pelo menos 0,001 de AUPRC média na validação cruzada: acrescentar os atributos de contexto (a variação em 12h de 16 atributos e o pior SOFA desde a entrada) e tirar os atributos quase constantes, os redundantes (Spearman > 0,98 entre dois atributos) e os sem importância (menos de 1% do ganho). Na primeira execução, todos os passos de atributos foram aceitos na sepse (as 15% de negativas e a busca de hiperparâmetros foram recusadas); no choque, só a retirada dos redundantes. Na execução de 30/10, a sepse ficou com os atributos de contexto e o treino com 15% das negativas (216 atributos), e o choque com a retirada dos redundantes e dos sem importância (133 atributos). Na de 04 a 08/11, com outros blocos de partida, a sepse recusou o contexto e ficou com as três limpezas e 15% das negativas (136 atributos), e o choque com a retirada dos redundantes e dos sem importância (124 atributos). Nas duas, o teste empata com o ponto de partida.
- **Situação:** adotada em 22/10 (notebook 09); os passos são refeitos a cada execução.
- **Alternativa:** os atributos escolhidos nos notebooks 06 e 07, sem os passos.
- **Detalhes:** [documento 09](09_resultados_revisao_e_melhorias.md), seção 4.

### Decisão 26: janelas com vasopressor em curso antes do choque

- **Escolha atual:** as janelas continuam no modelo de choque, com o rótulo de sempre; o teste avalia à parte as janelas com e sem vasopressor em curso no momento da predição.
- **Situação:** adotada em 29/10.
- **Alternativa:** o t₀ do choque no início do vasopressor, quando o lactato alto vem a até 6h; tirar as janelas com vasopressor em curso (o modelo deixaria de avaliar os pacientes mais graves).
- **Detalhes:** [documento 05](05_definicao_do_choque.md), seção 6; [documento 08](08_modelagem_e_avaliacao.md), seção 5.

### Decisão 27: o resultado final

- **Escolha atual:** o resultado final de cada alvo é o LightGBM do notebook 09 (o do notebook 08 com os passos da decisão 25 que a validação cruzada aceitou), com a regra do alerta e o limiar de cada um dos dois pontos de operação (decisão 29) escolhidos na parte 4 do treino, avaliado no teste. O notebook 08 dá a comparação entre os quatro algoritmos e com o SOFA e o qSOFA, a calibração e os recortes.
- **Situação:** adotada em 29/10, antes da execução final; revista em 04/11 (dois pontos de operação, decisão 29). Resultado de 30/10, só com o ponto de 80%: sepse com AUPRC de 0,095 e AUROC de 0,851, 85,8% das estadias com sepse alertadas e 1,25 alarmes por dia nas sem sepse; choque com 0,057 e 0,925, 88,3% e 0,50 alarmes por dia ([documento 09](09_resultados_revisao_e_melhorias.md), seção 8). Resultado de 08/11, com os dois pontos: sepse com AUPRC de 0,101 e AUROC de 0,859; choque com 0,065 e 0,927 ([documento 08](08_modelagem_e_avaliacao.md), seção 5.4). Resultado de 12/11, depois da revisão do código (decisões 31 a 35): nenhum passo do notebook 09 foi aceito, e o resultado final é o próprio LightGBM ajustado do notebook 08; sepse com AUPRC de 0,058 (6 vezes o acaso) e AUROC de 0,834; choque com 0,068 (31 vezes o acaso) e 0,928 ([documento 08](08_modelagem_e_avaliacao.md), seção 5.2). A queda da sepse vem, muito provavelmente, da decisão 32: os números de 30/10 e de 08/11 da sepse estavam inflados por uma positiva fácil por estadia.
- **Alternativa:** o LightGBM do notebook 08, com o alerta a cada hora.
- **Por quê:** todas as escolhas do notebook 09 são feitas na validação cruzada, com regras fixadas antes; o teste só mede. E o alerta com regra é o que funcionaria na UTI: na primeira execução, a regra do silêncio de 6h reduziu os alarmes de 4 a 6 vezes, com quase a mesma sensibilidade por estadia.
- **Detalhes:** [documento 08](08_modelagem_e_avaliacao.md), seção 5; [documento 09](09_resultados_revisao_e_melhorias.md), seção 4.

### Decisão 28: o choque não começa antes da sepse

- **Escolha atual:** o t₀ do choque é no mínimo o início da sepse do modelo de sepse (o `inicio_sepse`, decisões 23 e 32), e o lactato alto e o vasopressor precisam estar a até 6h desse início, ou depois dele.
- **Situação:** adotada em 04/11; revista em 11/11 (o limite passa ao início da hora, decisão 32, e a busca começa antes, decisão 31). Resultado (execução de 04/11): 5.972 choques, 15 a menos; nenhum começa antes da sepse, 1.459 começam no mesmo momento que ela, e 1.663 depois de 12h de UTI (eram 1.660). Resultado de 12/11, com as decisões 31 e 32: 6.253 choques (24,4% das sepses, 6,6% das estadias; 281 a mais, sem separar o efeito de cada decisão), nenhum antes da sepse, 187 no mesmo momento que ela e 1.613 depois de 12h de UTI.
- **Por quê:** o choque séptico é um subconjunto da sepse. Na execução de 29/10, 1.387 dos 5.987 choques (23,2%) começavam antes da sepse: 1.270 por menos de 1h (o SOFA horário marca o episódio no fim da hora, e o vasopressor iniciado no meio dela vinha antes) e 117 por mais de 1h (19 por mais de 6h, com o lactato e o vasopressor num episódio anterior de SOFA ≥ 2). Entre os 1.660 choques depois de 12h de UTI, eram 33.
- **Alternativa:** manter o t₀ antigo; só levar o t₀ do choque ao início da sepse, sem exigir os critérios perto dele.
- **Detalhes:** [documento 05](05_definicao_do_choque.md), seções 8 e 9; [documento 09](09_resultados_revisao_e_melhorias.md), seções 9 e 12.

### Decisão 29: o ponto de operação do alerta e o custo em alarmes

- **Escolha atual:** dois pontos de operação, fixados antes de rodar e escolhidos na parte 4 do treino: **alta sensibilidade** (80% das estadias com o evento com alarme nas 6h anteriores, o de antes) e **menos alarmes** (50%). Em cada um, a regra com menos alarmes por dia, entre seis (as quatro de antes e o silêncio de 12h e de 24h). O custo é medido por estadia (estadias sem o evento com alarme, VPP por estadia, alarmes por dia) e por alarme: cada alarme é verdadeiro (o evento começa nas 6h seguintes), precoce (o evento vem depois, na mesma estadia) ou falso (a estadia não tem o evento), e saem os alarmes falsos por verdadeiro, a unidade de Moor et al. (2023) e do TEW3S (Kim et al. 2024). Uma tabela de compromisso mostra o custo de cada nível de sensibilidade, de 80% a 40%.
- **Situação:** adotada em 04/11; revista em 11/11 (decisão 35: a grade de limiares e o modelo do alerta no teste). Resultado no teste de 12/11, com o silêncio de 6h escolhido em todos os casos: no ponto de 80%, 78,7% das sepses e 84,1% dos choques alertados, 51% e 25% das estadias sem o evento com alarme, 1,19 e 0,40 alarme por dia, 29,2 e 45,7 alarmes falsos por verdadeiro; no de 50%, 53,6% e 54,5%, 23% e 9%, 0,40 e 0,10 alarme por dia, 14,4 e 17,9 alarmes falsos por verdadeiro. O silêncio de 12h e o de 24h não foram escolhidos. Resultado de 08/11, antes da revisão: no ponto de 80%, 82,6% e 87,6%, com 19,8 e 50,9 alarmes falsos por verdadeiro; no de 50%, 60,9% e 55,0%, com 8,8 e 19,1.
- **Por quê:** com o ponto único de 80%, o custo era o que saísse dele. No teste de 30/10, 56% das estadias sem sepse e 30% das sem choque recebiam algum alarme, e havia cerca de 9 estadias sem sepse e 16 sem choque alertadas para cada estadia com o evento alertada. O projeto não contava os alarmes falsos por verdadeiro, e o documento 10 comparava o custo com o da literatura em unidades diferentes.
- **Alternativa:** um único ponto de 80%; um ponto escolhido por um teto de alarmes por dia ou de alarmes falsos por verdadeiro.
- **Referências:** Moor et al. 2023; Kim et al. 2024.
- **Detalhes:** [documento 08](08_modelagem_e_avaliacao.md), seção 5; [documento 09](09_resultados_revisao_e_melhorias.md), seções 9 e 12.

### Decisão 30: a divisão dos pacientes e o sorteio das negativas fixos

- **Escolha atual:** a divisão por paciente fica gravada em `divisao_pacientes.parquet`, com as partes da execução de 29/10, e o número do sorteio de cada janela vem de um hash da estadia e da hora, com a semente como chave.
- **Situação:** adotada em 04/11.
- **Por quê:** a divisão era estratificada pelos rótulos e refeita a cada execução, e o sorteio dependia da posição da janela na grade. A decisão 28 muda algumas janelas do choque: sem esta decisão, ela trocaria os pacientes do teste e a amostra de treino inteira dos dois alvos, e a comparação entre as execuções misturaria o efeito da mudança com o acaso da divisão.
- **Detalhes:** [documento 06](06_janelas_e_rotulos.md), seções 5 e 6.

### Decisão 31: o início da busca do choque

- **Escolha atual:** o choque é procurado a partir de 24h antes do mais cedo entre a suspeita de infecção e o início do episódio de SOFA ≥ 2 (decisão 32), e não mais a partir de 24h antes do primeiro entre a suspeita e o `sofa_time`. O fim da busca não muda (72h depois do primeiro entre a suspeita e o `sofa_time`).
- **Situação:** adotada em 11/11, na revisão do código.
- **Por quê:** desde a decisão 23, o início da sepse pode vir mais de 24h antes da suspeita (recuo mediano de 37h nas sepses que recuam). Com a busca ancorada na suspeita, o lactato alto com vasopressor desse trecho nunca era procurado: as janelas ficavam negativas com o paciente já em choque, ou o t₀ do choque saía atrasado.
- **Alternativa:** manter a âncora antiga e declarar a limitação.
- **Detalhes:** [documento 05](05_definicao_do_choque.md), seção 9; [documento 09](09_resultados_revisao_e_melhorias.md), seções 12.1 e 12.2.

### Decisão 32: o t₀ da sepse no início da hora

- **Escolha atual:** o t₀ do modelo de sepse é o início da primeira hora com SOFA ≥ 2 (`inicio_sepse`, o `sofa_onset_time` menos 1h). Ele também é o limite inferior do t₀ do choque (decisão 28).
- **Situação:** adotada em 11/11, na revisão do código; refina a decisão 23.
- **Por quê:** cada linha do SOFA horário da mimic-code marca o fim da hora e resume os dados dela. Com o t₀ no fim da hora, a janela com o momento da predição dentro dessa hora era positiva e já via parte dos dados que levaram o SOFA a 2 (a PAM baixa, o início do vasopressor), uma positiva fácil. Com o t₀ no início da hora, essa janela fica depois do evento e sai do modelo. É a causa mais provável da queda da AUPRC da sepse no teste, de 0,103 para 0,058: das outras correções, só a decisão 33 mexe no modelo de sepse, e só nos exames com o horário trocado.
- **Alternativa:** manter o t₀ no fim da hora e tirar só os atributos da hora corrente.
- **Detalhes:** [documento 04](04_definicao_da_sepse.md), seção 4.6; [documento 05](05_definicao_do_choque.md), seção 9; [documento 09](09_resultados_revisao_e_melhorias.md), seções 12.1 a 12.3.

### Decisão 33: o horário do resultado dos exames nunca antes da coleta

- **Escolha atual:** o horário do resultado de cada amostra é o maior entre o `storetime` e o `charttime` dela (tabela `tcc.resultado_exames_v2`).
- **Situação:** adotada em 11/11, na revisão do código; complementa a decisão 13.
- **Por quê:** a decisão 13 usa o maior `storetime` da amostra, sem garantir que ele venha depois da coleta; um registro com `storetime` anterior ao `charttime` faria o exame entrar no modelo antes de ser colhido.
- **Detalhes:** [documento 07](07_atributos.md), seção 2; [documento 09](09_resultados_revisao_e_melhorias.md), seção 12.2.

### Decisão 34: a primeira suspeita de infecção de qualquer tipo

- **Escolha atual:** o recorte "antes de qualquer suspeita de infecção" (decisão 22) e os grupos clínicos dos alarmes falsos usam a primeira suspeita na definição da mimic-code (qualquer antibiótico e qualquer cultura), e não mais a do estilo do PhysioNet.
- **Situação:** adotada em 11/11, na revisão do código.
- **Por quê:** a suspeita do estilo do PhysioNet só aceita antibiótico IV, hemocultura e antibiótico por 3 dias. Uma urocultura com antibiótico, ou um antibiótico suspenso em 48h, não contava, e o recorte "antes de qualquer suspeita", na linha de Kamran et al. (2024), incluía janelas em que a equipe já investigava uma infecção. Com a definição mais ampla, o recorte da sepse cai de 150.221 para 99.233 janelas no teste, e o grupo "com suspeita de infecção, sem sepse" passa de 723 para cerca de 2.570 estadias.
- **Referências:** Kamran et al. 2024.
- **Detalhes:** [documento 06](06_janelas_e_rotulos.md), seção 3.2; [documento 08](08_modelagem_e_avaliacao.md), seção 6; [documento 09](09_resultados_revisao_e_melhorias.md), seção 12.2.

### Decisão 35: os limiares do alerta e o modelo do alerta no teste

- **Escolha atual:** os limiares avaliados nas curvas do alerta são 80 quantis dos escores das janelas positivas, e o alerta no teste usa o modelo treinado nas partes 1 a 3, o mesmo em que o limiar e a regra foram escolhidos na parte 4. A AUPRC e a AUROC do teste continuam com o modelo treinado nas partes 1 a 4. No notebook 10, as variantes do horizonte são medidas nas mesmas janelas, as do horizonte de 12h.
- **Situação:** adotada em 11/11, na revisão do código.
- **Por quê:** a grade antiga tinha 60 quantis de todas as janelas; como as positivas são de 0,2% a 1% das janelas, os pontos de operação caíam entre os 2 ou 3 últimos limiares e não chegavam ao alvo (no choque, as linhas de 40% e de 50% da tabela de compromisso eram iguais). E o limiar, um valor de escore, era escolhido num modelo e aplicado a outro, com outra escala: no teste, a sensibilidade ficava sempre acima da da parte 4 (no choque, 82,5% na parte 4 e 88,8% no teste). Com a correção, a sensibilidade do teste fica a até 3,6 pontos da obtida na parte 4.
- **Alternativa:** converter o limiar numa taxa de alarmes; manter e documentar.
- **Detalhes:** [documento 08](08_modelagem_e_avaliacao.md), seção 5; [documento 09](09_resultados_revisao_e_melhorias.md), seção 12.

## 5. Pendências

| Pendência | Decisão | Onde |
|---|---|---|
| Sensibilidade opcional: o horizonte de 4h | — | Notebooks 04, 06 e 07 |
| Sensibilidade futura: o choque com o lactato da `chartevents` (440 choques a mais) | 6 | Notebooks 03 a 09; [documento 05](05_definicao_do_choque.md), seção 7 |

## Referências

As obras citadas neste documento (Cohen et al. 2024, Kamran et al. 2024, Reyna et al. 2020, Seymour et al. 2016, Shankar-Hari et al. 2016, Vincent et al. 1996, Moor et al. 2023, Kim et al. 2024 e as demais) estão com a referência completa nas listas dos documentos de cada etapa: o Sepsis-3 e os escores nos documentos [03](03_variaveis_alvo_e_escores.md) a [05](05_definicao_do_choque.md), os métodos de modelagem no [08](08_modelagem_e_avaliacao.md), e os trabalhos de predição no [10](10_comparacao_com_a_literatura.md).
