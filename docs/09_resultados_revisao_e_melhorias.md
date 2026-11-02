# Etapa 7: resultados, revisão e melhorias

> Registra a primeira execução completa da sequência nova (notebooks 02 a 07), a avaliação no teste ([`08_avaliacao_no_teste.ipynb`](../notebooks/08_avaliacao_no_teste.ipynb)), as melhorias testadas ([`09_melhorias.ipynb`](../notebooks/09_melhorias.ipynb)) e uma revisão do que foi encontrado. Os documentos 00 a 08 e os notebooks 01 a 07 **não foram alterados**: o que eles precisam mudar está listado na seção 6.
>
> Execuções de 21 e 22/10/2026. Todos os números são **agregados** da MIMIC-IV v3.1. Nenhum registro individual é mostrado.
>
> **Execução final (29 e 30/10):** a sequência inteira foi executada de novo com as decisões de 29/10; os resultados estão na seção 8, e as seções 1 a 5 ficam como registro da primeira execução.
>
> **Atualização de 29/10:** a revisão da seção 5.1 levou à decisão 23 (opção a): o t₀ do modelo de sepse passou a ser o início do episódio de SOFA ≥ 2 que contém o `sofa_time`. Os números da sepse deste documento são do t₀ antigo, e a divisão por paciente também muda (é estratificada pelos rótulos), então os do choque mudam um pouco. Ficam como registro da primeira execução.
>
> **Revisão dos atributos (29/10):** o modelo de sepse passou a avaliar só as janelas com SOFA < 2 (decisão 24), o peso passou a entrar pelo horário do registro, o choque perdeu as contagens de gasometria (decisão 14) e o sentido (Spearman) do SHAP foi corrigido. Os números deste documento são de antes dessas mudanças.
>
> **O que foi feito com esta revisão (29/10):** as opções da seção 5.1 viraram a decisão 23. Da seção 5.2: R3 virou a sensibilidade `SENSIBILIDADE_GASOMETRIA` do notebook 07 (decisão 14); R4 fica como limitação declarada; R5 foi corrigido; R2 é um cuidado de execução (salvar os notebooks antes de fechar o editor); R6 a R8 ficam como estão, pelo efeito baixo. A seção 6 foi cumprida nos documentos 00 a 08, e os números foram atualizados depois da execução final (seção 8).

## 1. O que a sequência mostrou (notebooks 02 a 05)

**Sepse (notebook 02):**

| Grupo de estadias | Estadias | % | Mortalidade hospitalar |
|---|---:|---:|---:|
| Nenhum critério | 15.296 | 16,2 | 2,9% |
| Só SOFA ≥ 2 | 49.365 | 52,3 | 8,1% |
| Só suspeita de infecção | 1.852 | 2,0 | 3,6% |
| Os dois, fora da janela | 2.757 | 2,9 | 19,2% |
| **Sepse** | **25.188** | **26,7** | **25,0%** |

- O SOFA ≥ 2 é muito comum sem infecção: das 77.310 estadias com SOFA ≥ 2 em algum momento, só 32,6% viram sepse. O SOFA basal assumido como zero faz a disfunção crônica pontuar.
- O `sofa_time` tem mediana de **1,8h** depois da entrada na UTI (75,7% nas primeiras 6h); a confirmação da sepse (cultura, antibiótico e SOFA ≥ 2), de 6,8h. Na convenção H1, **3.702 sepses (14,7%)** têm o t₀ depois de 12h de UTI e geram janelas positivas (H3 daria 2.856; H2, 4.800).
- Antibiótico iniciado antes da UTI (decisão 19): ligar pela internação acrescenta **491 sepses** (mortalidade de 19,8%) e antecipa a suspeita de 1.318 (mediana de 5,5h).
- A reimplementação reproduz a `sepsis3` da mimic-code sem nenhuma diferença; a definição do PhysioNet tira a suspeita de rotina (de 28,3% para 2,5% das sepses) e a UTI cardiovascular cai de 16,6% para 6,3% das sepses.

**Choque séptico (notebook 03):** 5.956 choques (23,6% das sepses; 6,3% das estadias), mortalidade de **46,1%**, contra 18,4% na sepse sem choque e 7,3% sem sepse. 57,3% começam nas primeiras 6h de UTI; **1.660** depois de 12h. As sepses com vasopressor e nenhum lactato medido (1.505) têm mortalidade de 15,1%: não parecem choques escondidos.

**Janelas (notebook 04):** 3.825.225 janelas de 80.475 estadias (13.983 estadias não geram janelas: ficaram menos de 18h na UTI, o tempo da primeira janela mais o horizonte, ou tiveram os eventos antes de 12h de UTI).

| | Sepse | Choque |
|---|---:|---:|
| Janelas | 3.006.792 | 3.821.843 |
| Janelas positivas | 19.649 (0,65%) | 8.865 (0,23%) |
| Estadias com janelas positivas | 3.697 | 1.658 |

As 5 partes da divisão por paciente ficaram equilibradas (0,64% a 0,66% de positivas na sepse; 0,22% a 0,24% no choque). Todas as conferências automáticas passaram.

**Atributos (notebook 05):** 219 atributos em 7.157.584 janelas, em 4 minutos; o cálculo móvel bateu com o cálculo direto (4.000 resumos, nenhuma diferença). Os limites fisiológicos descartaram, entre outras, 6.592 PAM, 5.108 PaO₂/FiO₂ e 4.837 PaO₂. Cobertura: sinais vitais em ~99% das janelas; química e hemograma em ~94%; lactato em 34%; albumina em 20%.

## 2. Os modelos (notebooks 06 e 07, validação cruzada no treino)

| | Sepse | Choque |
|---|---|---|
| Janelas de treino (amostra) | 134.963 (15.700 positivas) | 159.368 (7.068 positivas) |
| Blocos escolhidos | SOFA → exames → vitais → demografia → urina | exames → vitais |
| Melhor modelo | LightGBM: AUPRC 0,043, AUROC 0,806 | LightGBM: AUPRC 0,040, AUROC 0,913 |
| XGBoost / Random Forest / Regressão Logística (AUPRC) | 0,042 / 0,034 / 0,021 | 0,040 / 0,032 / 0,029 |
| SOFA / qSOFA (AUROC) | 0,53 / 0,53 | 0,80 / 0,64 |
| Ao acaso (AUPRC) | 0,0065 | 0,0023 |

- **A busca de hiperparâmetros não ajudou**: na sepse, o LightGBM padrão já tinha AUPRC 0,043.
- **SHAP da sepse:** SOFA total (6,9%), temperatura máxima, horas na UTI, excesso de base e pH; o número de medições soma 10,8% da importância (viés de medição).
- **No choque**, o SOFA (sem o cardiovascular), a demografia, a diurese e os tratamentos não entraram.
- O notebook 07 não ficou salvo com as saídas (o VS Code guarda as saídas no editor até o arquivo ser salvo); os números acima vêm do MLflow e do notebook 08, que reproduziu a validação cruzada.

## 3. O teste (notebook 08)

Os modelos ajustados foram reconstruídos com os blocos e os hiperparâmetros do MLflow; a validação cruzada reproduziu os números dos notebooks 06 e 07 (diferenças ≤ 0,001 de AUPRC). Teste: **todas** as janelas da parte 0 (sepse: 598.853 janelas, 3.949 positivas, 12.815 estadias; choque: 761.019 janelas, 1.797 positivas, 16.055 estadias). Intervalos de 95% por bootstrap de pacientes.

| | Sepse AUPRC | Sepse AUROC | Choque AUPRC | Choque AUROC |
|---|---|---|---|---|
| LightGBM | **0,046** (0,036 a 0,057) | **0,802** (0,787 a 0,819) | 0,033 (0,027 a 0,041) | **0,917** (0,904 a 0,928) |
| XGBoost | 0,046 (0,036 a 0,057) | 0,798 | **0,035** (0,028 a 0,044) | 0,917 |
| Random Forest | 0,038 | 0,762 | 0,027 | 0,908 |
| Regressão Logística | 0,019 | 0,743 | 0,027 | 0,906 |
| SOFA | 0,009 | 0,519 | 0,014 | 0,817 |
| qSOFA | 0,007 | 0,537 | 0,004 | 0,653 |
| *Ao acaso* | *0,0066* | *0,500* | *0,0024* | *0,500* |

- **O teste confirma a validação cruzada:** não há sinal de sobreajuste.
- **Os modelos superam os escores clínicos nos dois alvos.** No choque, a AUROC de 0,92 contra 0,82 do SOFA; na sepse, o SOFA não separa nada (0,52), porque o SOFA alto é, na maioria, de pacientes com disfunção sem infecção, que ficam negativos.
- **A AUPRC é baixa em termos absolutos** (cerca de 7 e 14 vezes o acaso): com 0,66% e 0,24% de janelas positivas, o valor preditivo positivo por janela fica em ~1,5%. É esperado em predição hora a hora; o que importa é o alerta por estadia (seção 5).
- **Sepse, só antes da suspeita de infecção** [Kamran et al. 2024]: LightGBM com AUROC 0,779 e AUPRC 0,019 (acaso 0,005). O modelo perde pouco quando ninguém ainda suspeita de infecção: ele não depende só da equipe já ter reconhecido o paciente.
- **Choque sem os rótulos incertos do lactato** (decisão 6): praticamente igual (AUROC 0,918).

**O alerta "a cada hora", com o limiar que pega 80% das janelas positivas:** na sepse, 87% das estadias com o evento têm alerta nas 6h antes dele, mas o alerta toca **7,7 vezes por dia** nas estadias sem o evento, e em 60% delas; no choque, 91% das estadias com o evento e **3,4 alarmes por dia**. A antecedência mediana do primeiro alerta é de 26h (sepse) e 15h (choque), muito antes do horizonte de 6h: o modelo reconhece **quem é grave**, e o alerta fica ligado por horas.

## 4. As melhorias (notebook 09)

Cada passo foi aceito ou recusado pela validação cruzada, com a regra fixada antes (ganho ou perda de AUPRC de 0,001):

| Passo | Sepse (AUPRC) | Choque (AUPRC) |
|---|---|---|
| Ponto de partida (LightGBM dos notebooks 06 e 07) | 0,0425 (213 atributos) | 0,0401 (180 atributos) |
| + atributos de contexto (variação em 12h, pior SOFA desde a entrada) | **0,0454, aceito** | 0,0408, recusado |
| − quase constantes | nenhum | nenhum |
| − redundantes (Spearman > 0,98) | 0,0457, aceito (−37) | 0,0415, aceito (−35) |
| − sem importância (1% do ganho) | 0,0462, aceito (−29) | 0,0396, recusado |
| Treino com 15% das negativas | 0,0448, recusado | 0,0382, recusado |
| Busca aleatória mais larga (12 combinações) | 0,0447, recusado | 0,0406, recusado |
| **Versão melhorada** | **165 atributos** | **145 atributos** |

- **O pior SOFA desde a entrada** virou o atributo mais importante da sepse (7,7% do ganho).
- **No teste, as melhorias de atributos ficaram dentro do ruído:** sepse AUPRC 0,046 → 0,047 (diferença de −0,001 a +0,004); choque 0,033 → 0,034 (−0,001 a +0,003). O ganho real é a **simplicidade**: um quarto a menos de atributos, com o mesmo desempenho.
- **Mais negativas e mais busca não ajudaram:** o limite não está na quantidade de dados nem nos hiperparâmetros.

**A melhoria que importa: a regra do alerta.** Escolhida na parte 4 do treino, com as estadias inteiras, para pegar 80% das estadias com o evento nas 6h antes dele:

| Regra (parte 4, ponto de partida) | Sepse: alarmes/dia sem o evento | Choque: alarmes/dia sem o evento |
|---|---:|---:|
| A cada hora | 5,1 | 2,2 |
| 2 horas seguidas | 7,8 | 2,9 |
| Média de 3 horas | 5,6 | 2,7 |
| **Silêncio de 6h após cada alarme** | **1,2** | **0,6** |

**No teste, com o silêncio de 6h:** sepse com 79,5% das estadias com o evento alertadas nas 6h anteriores e **1,2 alarmes por dia** (era 7,7 com "a cada hora"); choque com **88,6%** e **0,6 alarmes por dia** (era 3,4). O mesmo modelo, com 4 a 6 vezes menos alarmes.

## 5. Revisão: o que foi encontrado

### 5.1. Crítico: na sepse, o t₀ da maioria dos positivos é a borda da janela

O `sofa_time` é a primeira hora com SOFA ≥ 2 **dentro** da janela de 48h antes a 24h depois da suspeita. Quando o paciente já está com SOFA ≥ 2 desde antes dessa janela, o `sofa_time` cai exatamente na borda, 48h antes da suspeita:

| Sepses com t₀ depois de 12h de UTI (as que geram janelas positivas) | Sepses |
|---|---:|
| Total | 3.702 |
| t₀ = o primeiro SOFA ≥ 2 da estadia (início real da disfunção) | 1.393 (38%) |
| **t₀ na borda da janela (48h antes da suspeita), com SOFA ≥ 2 já presente** | **2.095 (57%)** |

Nessas 2.095 estadias, o SOFA ≥ 2 já existia havia uma mediana de **62h**. O "início da sepse" que o modelo aprende a prever é, na maior parte dos positivos, **"48h antes de o médico pedir a cultura"**, marcado pela suspeita futura, e não pela fisiologia. É um artefato da definição da mimic-code combinado com a decisão 1 (H1).

**O efeito no teste:** sem as 417 estadias de teste com o t₀ na borda, o LightGBM sobe de AUPRC 0,046 para **0,068** e de AUROC 0,80 para **0,85**. O modelo é bom em prever o início real da disfunção; o que o derruba são os positivos artificiais.

**Opções (decisão sua, nova decisão 23):**
- **(a)** t₀ = o início do episódio de SOFA ≥ 2 que contém o `sofa_time` (o primeiro SOFA ≥ 2 contínuo antes dele). O t₀ dessas estadias recua, muitas viram eventos antes de 12h de UTI e saem dos positivos.
- **(b)** Excluir do modelo de sepse as estadias com o t₀ na borda (as 2.095 sepses), como rótulo incerto, e manter (a) como sensibilidade.
- **(c)** Manter e declarar a limitação.

A minha recomendação é **(a)**, que corrige a definição em vez de esconder os casos.

**Decisão 23 (29/10): opção (a).** Implementada como a coluna `sofa_onset_time` da tabela de sepse (`src/sepse.py`) e usada como `t0_sepse` no notebook 04; a análise está no notebook 02, seção 5.5, e no [documento 04](04_definicao_da_sepse.md), seção 4.5. O recorte do notebook 09 passa a tirar as estadias em que o t₀ recuou.

### 5.2. Outros pontos

| # | Onde | O que | Gravidade |
|---|---|---|---|
| R2 | Notebook 07 | As saídas não foram salvas no arquivo (só no editor do VS Code). Salvar o notebook antes de fechar o VS Code | Alta (o registro se perde) |
| R3 | Choque, atributos | O excesso de base mínimo é o atributo mais importante (10,6% do ganho), com o ânion gap e o pH logo atrás: são substitutos do lactato (decisão 14). A sensibilidade sem a gasometria e sem os marcadores de acidose ainda não foi feita | Média |
| R4 | Alerta | A antecedência mediana de 15h a 26h mostra que o alerta reconhece o paciente grave, e não o momento da piora. A regra do silêncio de 6h resolve o excesso de alarmes, mas não a especificidade do momento | Média |
| R5 | Notebook 05, seção 6 | (Corrigido em 29/10.) A tabela de cobertura trocava `_n` dentro dos nomes (`uti_neurologica` vira `utieurologica`, `vasopressor_no_tpred` vira `vasopressoro_tpred`) e mistura atributos que não são contagens. Corrigir: só as colunas `_n` dos blocos de medições, com `removesuffix("_n")` | Baixa (só apresentação) |
| R6 | Notebooks 06 e 07 | A busca de hiperparâmetros (1h+) não melhorou o LightGBM padrão; pode ser reduzida | Baixa |
| R7 | Notebook 05 | Calcula os atributos de 7,16 milhões de janelas, mas só 3,83 milhões têm rótulo | Baixa (4 minutos) |
| R8 | Notebooks 06 e 07 | O MLflow guarda os artefatos em `notebooks/mlruns/` (relativo à pasta do notebook); hoje nenhum artefato é salvo | Baixa |

## 6. O que atualizar nos documentos 00 a 08 (cumprido em 29 e 30/10)

- **Documento 00:** a decisão 22 com a regra do alerta (silêncio de 6h); nova decisão 25 (atributos de contexto e limpeza na sepse; o número 24 ficou com o conjunto em risco). A decisão 23 (o t₀ na borda) e a linha do tempo de 22 e 29/10 já foram registradas.
- **Documento 04, seção 4.3:** os números da seção 1 deste documento (grupos de critérios, horários, convenções) e a seção 5.1.
- **Documento 05:** 1.660 choques depois de 12h de UTI.
- **Documento 06, seção 3:** a grade (3,83 milhões de janelas; 0,65% e 0,23% de positivas).
- **Documento 08:** os resultados das seções 2 a 4 e a regra do alerta.
- Os blocos "Resultado" dos notebooks 02 a 07.

## 7. Próximos passos sugeridos (cumpridos na execução final, seção 8)

1. Executar de novo a sequência (notebooks 02 a 09) com o t₀ da decisão 23, que é a mudança com o maior efeito medido, e atualizar este documento.
2. A sensibilidade do choque sem a gasometria e sem os marcadores de acidose (R3).
3. Levar ao orientador: o desempenho por estadia com o silêncio de 6h (cerca de 80% a 89% das estadias alertadas com 0,6 a 1,2 alarmes por dia), que é o resultado mais próximo do uso clínico.

## 8. A execução final (29 e 30/10)

Notebooks 02 a 09 executados com as decisões 19, 23, 24, 26 e 27, o peso pelo horário do registro e o choque sem as contagens de gasometria. Os números de cada etapa estão nos blocos "Resultado" dos notebooks e nos documentos 04 a 08; aqui fica a comparação com a primeira execução.

| | Primeira execução (22/10) | Execução final (29 e 30/10) |
|---|---|---|
| Sepses (PhysioNet) | 25.188 | 25.679 (ligando o antibiótico pela internação) |
| Sepses com t₀ depois de 12h de UTI | 3.702 (`sofa_time`) | 2.158 (início do episódio de SOFA ≥ 2) |
| Janelas de sepse (positivas) | 3.006.792 (0,65%) | 954.080 (1,05%), só com SOFA < 2 |
| Choques (depois de 12h) | 5.956 (1.660) | 5.987 (1.660) |
| Janelas de choque (positivas) | 3.821.843 (0,23%) | 3.808.313 (0,23%) |
| Sepse, teste, LightGBM: AUPRC / AUROC | 0,046 / 0,802 | 0,094 / 0,846 |
| Choque, teste, LightGBM: AUPRC / AUROC | 0,033 / 0,917 | 0,054 / 0,926 |
| Sepse, antes da suspeita: AUPRC / AUROC | 0,019 / 0,779 | 0,025 / 0,813 |
| Resultado final, sepse: estadias alertadas / alarmes por dia | 79,5% / 1,2 | 85,8% / 1,25 |
| Resultado final, choque: estadias alertadas / alarmes por dia | 88,6% / 0,6 | 88,3% / 0,50 |

- **As mudanças de 29/10 na sepse** (o t₀ da decisão 23, o conjunto em risco da decisão 24 e o antibiótico ligado pela internação da decisão 19, juntos) dobraram a AUPRC da sepse no teste. Elas não foram medidas uma a uma. A proporção de positivos também subiu (de 0,65% para 1,05%, pelo conjunto em risco), então a comparação justa é com o acaso: 7 vezes o acaso na primeira execução, 9 vezes na final.
- **O SOFA e o qSOFA não preveem o início da sepse** em nenhuma das duas execuções: no teste, AUROC de 0,52 e 0,54 na primeira e de 0,56 e 0,57 na final, com o conjunto em risco (decisão 24). Entre os pacientes com SOFA < 2, o escore clínico não separa quem vai piorar; o modelo tem AUROC de 0,85.
- **As melhorias de atributos e dados (decisão 25)** voltaram a ficar dentro do ruído no teste. O que muda o uso clínico é a regra do alerta: com o silêncio de 6h, cerca de 1 alarme por dia nas estadias sem sepse e 0,5 nas sem choque. Na sepse, a execução final conta só as horas com SOFA < 2 (o conjunto em risco), e a primeira contava todas as horas: os alarmes por dia das duas execuções não têm o mesmo denominador.
- **R3, a sensibilidade sem a gasometria (01/11):** o choque perde pouco sem a gasometria e os marcadores de acidose (AUPRC de 0,037 para 0,036 e AUROC de 0,912 para 0,907 na validação cruzada); o excesso de base não era um substituto do lactato do qual o modelo dependesse.
- **R4 continua:** sem a regra, a antecedência mediana do primeiro alerta é de 7h na sepse e 13h no choque (notebook 08): o modelo ainda reconhece mais o paciente grave do que o momento exato da piora.

## Referências citadas
- Kamran, F., Tjandra, D., Heiler, A. et al. (2024). Evaluation of sepsis prediction models before onset of treatment. *NEJM AI*, 1(3).
