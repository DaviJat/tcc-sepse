# Visão geral: o caminho do projeto e o quadro de decisões

> Ponto de entrada da documentação do TCC *Predição de Sepse e Choque Séptico utilizando Aprendizado de Máquina na Base de Dados MIMIC-IV*. Mostra a sequência das etapas (cada notebook com o seu documento), a linha do tempo das mudanças de rumo e o **quadro de todas as decisões**, com a situação de cada uma.

## 1. A pergunta

> **A cada hora de UTI, com os dados das últimas 12 horas, prever se o paciente vai ter sepse, ou choque séptico, nas próximas 6 horas.**

Dois modelos, o mesmo desenho:

| | Modelo de sepse | Modelo de choque séptico |
|---|---|---|
| Evento | Sepse (Sepsis-3), com o início na primeira hora com SOFA ≥ 2 na janela da suspeita de infecção | Choque séptico: sepse + vasopressor + lactato > 2 mmol/L |
| População | Todas as estadias de UTI de adultos | Todas as estadias de UTI de adultos |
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

O código compartilhado fica em `src/`:

| Módulo | Conteúdo |
|---|---|
| `db.py` | Conexão com o PostgreSQL (credenciais do `.env`) |
| `sepse.py` | Tabela de sepse e tabela de suspeitas de infecção, nas definições `mimic` e `physionet` |
| `choque.py` | Tabela de choque séptico |
| `janelas.py` | Grade horária de cada estadia e rótulos dos dois alvos |
| `atributos.py` | Os seis blocos de atributos, por somas móveis em faixas horárias |
| `modelagem.py` | Divisão por paciente, leitura da amostra de treino, modelos, busca de hiperparâmetros, métricas com pesos, avaliação por estadia, SHAP |
| `graficos.py` | Cores e estilo dos gráficos |

## 3. A linha do tempo

| Data (2026) | O que aconteceu | Decisões |
|---|---|---|
| 23 a 29/09 | Ambiente, carga e validação da MIMIC-IV v3.1; geração dos 65 conceitos da mimic-code | — |
| 29/09 | Exploração das tabelas, dos escores e da `sepsis3`; os dois alvos e as ponderações sobre cada um | 1, 4, 5, 8 |
| 08/10 | Primeiras coortes, com **um exemplo por estadia**. A maior parte das sepses começa antes ou logo no início da UTI: o **choque** vira o modelo principal, entre os pacientes com sepse | 2, 7 |
| 13 e 14/10 | O sorteio do momento dos negativos criou um viés e foi trocado pela amostragem pelo conjunto de risco; a definição da sepse passa ao **estilo do PhysioNet 2019**, que tira a profilaxia cirúrgica e o rastreamento | 3, 6, 9, 10, 11, 12 |
| 15/10 | Atributos (seis blocos) e primeiros modelos do choque, por estadia | 13 a 18 |
| 18/10 | Revisão da suspeita de infecção: o antibiótico iniciado antes da UTI e o **t₀ da sepse**, que em dois terços dos casos era o pedido da cultura | 19 |
| 21/10 | O t₀ do modelo de sepse passa a ser o SOFA ≥ 2. **Reestruturação**: janelas deslizantes horárias para os dois alvos, e o choque passa a ser previsto entre todas as estadias de UTI | 1, 7, 10, 20, 21, 22 |

A versão anterior à reestruturação (notebooks por estadia, documentos 04 a 06 antigos) está na branch `backup-antes-da-reestruturacao`.

## 4. Quadro de decisões

Situações: **adotada**; **revista** (mudou ao longo do projeto; vale a escolha atual); **substituída** (deixou de se aplicar por outra decisão); **pendente**.

| # | Decisão | Escolha atual | Situação | Alternativa / sensibilidade | Referências | Detalhes |
|---|---|---|---|---|---|---|
| 1 | t₀ da sepse | **Modelo de sepse:** a primeira hora com SOFA ≥ 2 na janela da suspeita (`sofa_time`). **Choque:** o primeiro entre a suspeita e o SOFA ≥ 2, só como âncora do período de busca | Revista em 21/10 (era o primeiro dos dois nos dois modelos) | O primeiro dos dois no modelo de sepse | Cohen et al. 2024; Kamran et al. 2024; Reyna et al. 2020 | Doc 04, seção 4 |
| 2 | Eventos que começam antes ou logo no início da UTI | Não geram janelas daquele alvo: só há janela inteira depois de 12h de UTI | Revista em 21/10 (no desenho por estadia, eram excluídos e motivaram o foco no choque) | — | — | Doc 06, seção 3 |
| 3 | Definição da sepse (profilaxia e rastreamento) | Estilo PhysioNet 2019: antibiótico IV mantido por 72h (ou até o óbito) e hemocultura | Adotada | A `sepsis3` da mimic-code (`DEFINICAO_SEPSE = "mimic"`) | Reyna et al. 2020; Rockenschaub et al. 2023; Rhee et al. 2017; Seymour et al. 2016 | Doc 04, seção 2 |
| 4 | Estadias com suspeita de infecção sem disfunção | Negativas no modelo de sepse | Pendente: avaliar à parte | — | — | Doc 04, seção 5 |
| 5 | Reposição volêmica no choque | Não verificada; declarada como limitação | Adotada | Exigir um volume mínimo de fluidos | — | Doc 05, seção 1 |
| 6 | Lactato no choque | Exigido; as sepses com vasopressor e nenhum lactato medido ficam "sem choque" | Adotada | Sem essas estadias (`SENSIBILIDADE_LACTATO`) | Shankar-Hari et al. 2016 | Doc 05, seção 3 |
| 7 | População do modelo de choque | Todas as estadias de UTI | Revista em 21/10 (eram só as sepses) | — | — | Doc 05, seção 5 |
| 8 | Escores de referência | SOFA e qSOFA no momento da predição | Adotada | NEWS/MEWS (sugeridos, não implementados) | Seymour et al. 2016; Vincent et al. 1996 | Doc 08, seção 4 |
| 9 | Momento da predição dos negativos | Amostragem pelo conjunto de risco, até 10 por positivo | Substituída pela 20 | — | Lubin e Gail 1984 | Doc 06, seção 2 |
| 10 | Início da avaliação no choque | Desde o primeiro critério da sepse | Substituída pela 7 revista: todas as estadias são avaliadas desde 12h de UTI | — | — | Doc 05, seção 5 |
| 11 | Parâmetros do choque | Tolerância de 6h entre lactato e vasopressor; busca de 24h antes a 72h depois do t₀ da sepse | Pendente: justificar e testar outros valores | 3h e 12h; outros períodos | — | Doc 05, seção 1 |
| 12 | Janela do SOFA na definição da sepse | A da mimic-code: SOFA ≥ 2 de 48h antes a 24h depois da suspeita | Adotada | A do PhysioNet (24h antes a 12h depois, aumento de 2) | Seymour et al. 2016 | Doc 04, seção 2 |
| 13 | Atraso do resultado dos exames | Os exames entram pelo horário do resultado (`storetime`); a gasometria, pela coleta | Adotada | — | — | Doc 07, seção 2 |
| 14 | Gasometria no modelo de choque | Entra sem o lactato | Adotada | Sem a gasometria inteira e sem os marcadores de acidose | — | Doc 07, seção 4 |
| 15 | Valores fisiologicamente impossíveis | Descartados antes do resumo (a medição vira ausente) | Adotada | — | van de Water et al. 2024; Harutyunyan et al. 2019 | Doc 07, seção 3 |
| 16 | SOFA como atributo no choque | Sem o componente cardiovascular (que pontua pelo vasopressor) e sem o total | Adotada | — | — | Doc 07, seção 4 |
| 17 | Janela dos exames | 24h; os outros blocos usam 12h | Adotada | 12h | — | Doc 07, seção 2 |
| 18 | Seleção de atributos e hiperparâmetros | Seleção progressiva por blocos e busca aleatória, na validação cruzada do treino | Adotada | — | Bergstra e Bengio 2012 | Doc 08, seção 3 |
| 19 | Antibiótico iniciado antes da UTI | Só conta o antibiótico iniciado na UTI, como na mimic-code | Pendente: ligar pela internação está medido | `LIGAR_PELA_INTERNACAO = True` | Seymour et al. 2016 | Doc 04, seção 3 |
| 20 | Forma dos exemplos | Janelas deslizantes: uma janela por hora de cada estadia | Adotada em 21/10, no lugar de um exemplo por estadia | — | Reyna et al. 2020 | Doc 06, seção 2 |
| 21 | Desbalanceamento no treino | Todas as janelas positivas e 5% das negativas, sorteadas de forma uniforme; peso 1 / fração nas métricas | Adotada | Outras frações | — | Doc 06, seção 6 |
| 22 | Avaliação | Por janela (AUPRC, AUROC) e por estadia (antecedência do alerta, alarmes por dia); na sepse, também só antes da suspeita de infecção | Adotada | — | Kamran et al. 2024 | Doc 08, seção 5 |

## 5. Pendências

| Pendência | Decisão | Onde |
|---|---|---|
| Executar a sequência nova (notebooks 02 a 07) e registrar os resultados nos notebooks e nos documentos | — | Todos |
| Decidir se o antibiótico iniciado antes da UTI passa a contar | 19 | Notebook 02, seção 4 |
| Avaliar à parte as estadias com suspeita sem disfunção | 4 | Notebook 06 |
| Justificar a tolerância de 6h e o período de busca do choque | 11 | Notebook 03 |
| Decidir o que fazer com as janelas em que o vasopressor já está em curso antes do choque | — | Doc 05, seção 6 |
| Sensibilidades: outros horizontes (4h e 12h), o choque sem a gasometria e sem os marcadores de acidose | 14 | Notebooks 04 e 07 |
| Conferir nos originais os números de Kamran et al. (2024) e qual dos trabalhos de Futoma et al. (2017) Cohen et al. citam | 1 | Doc 04, seção 4 |
