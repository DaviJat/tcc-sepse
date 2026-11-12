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
> **Revisão de 04/11:** as matrizes de confusão do teste de 30/10 (seção 8.1) mostraram uma incoerência aparente entre as estadias de sepse e de choque e muitos alarmes falsos. O diagnóstico e as decisões 28 a 30 estão na seção 9; a execução dos notebooks 03 a 09 com elas (04 a 08/11), na seção 10.
>
> **Revisão do código de 11/11:** uma leitura do código inteiro achou defeitos na avaliação do alerta, na busca do choque, no t₀ da sepse e no horário dos exames. As decisões 31 a 35 e a execução dos notebooks 02 a 09 com elas (12/11) estão na seção 12; os números das seções 10 e 11 ficam como registro da versão com os defeitos.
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

### 8.1. As matrizes de confusão no teste (execução de 30/10)

As contagens abaixo saem das taxas registradas na execução final, aplicadas ao número de positivas e negativas do teste (por janela: a sensibilidade e a especificidade do notebook 08; por estadia: a sensibilidade por estadia e a proporção de estadias sem o evento com alarme do notebook 09). O VPP recalculado com elas é o mesmo do notebook 08. As células "A matriz de confusão" dos notebooks 08 e 09 calculam as mesmas contagens diretamente das predições.

**Por janela, com o alarme a cada hora e o limiar de 80% das janelas positivas (notebook 08).** VP: positiva com alerta; FN: positiva sem alerta; FP: negativa com alerta; VN: negativa sem alerta.

| Alvo | Escore | VP | FN | FP | VN | FP por VP (horas de paciente) |
|---|---|---|---|---|---|---|
| Sepse (1.927 positivas, 179.536 negativas) | LightGBM | 1.641 | 286 | 58.852 | 120.684 | 36 |
| | XGBoost | 1.588 | 339 | 55.621 | 123.915 | 35 |
| | SOFA | 1.604 | 323 | 126.499 | 53.037 | 79 |
| Choque (1.744 positivas, 756.828 negativas) | LightGBM | 1.500 | 244 | 115.818 | 641.010 | 77 |
| | XGBoost | 1.485 | 259 | 108.382 | 648.446 | 73 |
| | SOFA | 1.490 | 254 | 342.223 | 414.605 | 230 |

**Por estadia, com o modelo melhorado e o silêncio de 6h (notebook 09, o resultado final).** Uma estadia com o evento conta como alertada quando teve alarme nas 6h anteriores a ele; uma estadia sem o evento, quando teve algum alarme (na sepse, só nas horas com SOFA < 2). Por arredondamento da sensibilidade registrada, as contagens podem diferir em uma estadia.

| Alvo | Estadias | Com alarme | Sem alarme |
|---|---|---|---|
| Sepse | com o evento (430) | 369 | 61 |
| | sem o evento (6.119) | 3.416 | 2.703 |
| Choque | com o evento (332) | 293 | 39 |
| | sem o evento (15.739) | 4.645 | 11.094 |

Por janela, há cerca de 36 janelas negativas com alerta para cada janela positiva com alerta na sepse e 77 no choque; com o SOFA no mesmo nível de sensibilidade, 79 e 230. Cada janela é uma hora de paciente, e o alerta dispara em toda hora acima do limiar: essas razões medem a discriminação hora a hora, e não quantos alarmes a equipe receberia (seção 9.2). Por estadia, o modelo final deixa passar 61 das 430 sepses e 39 dos 332 choques, e alarma em 56% das estadias sem sepse e 30% das sem choque. As duas matrizes por estadia têm populações diferentes, e por isso a do choque tem mais estadias (seção 9.2).

Estas matrizes levaram à revisão de 04/11 (seção 9).

## 9. A revisão de 04/11: a coerência das matrizes e os alarmes falsos

> Motivada pelas matrizes de confusão do teste de 30/10 (seção 8.1). Os números das seções 9.1 e 9.2 são das execuções de 29 e 30/10 (as populações foram contadas nos arquivos salvos pelo notebook 04 e nas predições do teste salvas pelo notebook 08). Os resultados com as mudanças saem da próxima execução (seção 9.4).

### 9.1. O que foi apontado

1. **O número de estadias parecia incoerente.** Na matriz por estadia, o choque tinha 16.071 estadias e a sepse, 6.549, e as 332 estadias com choque não estavam entre as 430 com sepse. Todo choque séptico é uma sepse, então se esperava que a sepse tivesse mais estadias e que os choques estivessem entre elas.
2. **Os alarmes falsos eram muitos.** Por janela, 36 janelas negativas com alerta para cada positiva com alerta na sepse e 77 no choque. Por estadia, 56% das estadias sem sepse e 30% das sem choque recebiam algum alarme.

### 9.2. O diagnóstico

**As populações dos dois modelos são diferentes, e isso não é um defeito.** Das 18.892 estadias do teste:

| | Sepse | Choque |
|---|---:|---:|
| Com o evento em algum momento | 5.281 | 1.210 |
| … começa até 12h de UTI (fora do modelo) | 4.850 | 878 |
| Avaliadas pelo modelo | 6.549 | 16.071 |
| … com o evento (as positivas da matriz) | 430 | 332 |
| … sem o evento (as negativas da matriz) | 6.119 | 15.739 |
| Fora do modelo, sem o evento | 7.492 | 1.943 |
| … com menos de 18h de UTI | 1.736 | 1.937 |
| … sem nenhuma hora com SOFA < 2 depois de 12h (só na sepse) | 5.753 | 3 |

- **Na base, a coerência existe:** o teste tem 5.281 estadias com sepse e 1.210 com choque, e nenhum choque sem sepse.
- **O modelo de sepse avalia menos de metade das estadias:** quem chega a 12h de UTI já com sepse (92% das sepses) não tem o que prever, e quem nunca tem SOFA < 2 está fora do conjunto em risco (decisão 24). O de choque avalia todas as estadias (decisão 7).
- **Os choques avaliados são, quase todos, de pacientes que já chegaram com sepse:** das 332 estadias positivas do choque, 298 tiveram a sepse até 12h de UTI e ficam fora do modelo de sepse; só 34 são positivas nos dois. O modelo de choque prevê a piora de quem já tem sepse (ou ainda não a tem reconhecida); o de sepse, o início da disfunção em quem ainda não a tem.
- **As matrizes eram mostradas lado a lado sem dizer isso.** Agora o notebook 08 (seção 3) cruza as duas populações, e o texto das matrizes no notebook 09 e o documento 06 (seção 4) dizem quem está em cada uma.

**Um defeito real: o choque começava antes da sepse em 23% dos casos.** Comparando o t₀ do choque com o início da sepse do modelo de sepse, e não com a âncora do período de busca, 1.387 dos 5.987 choques (23,2%) começavam antes da sepse; 1.270 por menos de 1h, pela hora cheia do SOFA, e 117 por mais de 1h, com o lactato e o vasopressor num episódio anterior de SOFA ≥ 2. Entre os 1.660 choques depois de 12h de UTI, eram 33, e 8 das 332 positivas do teste. Virou a decisão 28 ([documento 05](05_definicao_do_choque.md), seção 8).

**Os alarmes falsos: o que é contagem e o que é desempenho.**

- **A matriz por janela conta horas de paciente, e não alarmes.** Com o alerta a cada hora, um paciente sem o evento com o escore alto por 20 horas soma 20 falsos positivos. As razões de 36 e 77 são o inverso do VPP por janela (2,7% e 1,3%) menos um: medem a discriminação hora a hora, e não o que a equipe receberia.
- **A casa "sem o evento, com alarme" da matriz por estadia conta qualquer alarme na estadia inteira.** As estadias longas acumulam chances de alarme; os alarmes por dia (1,25 e 0,50) não dependem da duração.
- **O ponto de operação era um só, e alto.** O limiar pegava 80% das estadias com o evento na parte 4, sem olhar o custo. Com um evento raro (1,06% e 0,23% das horas), a sensibilidade alta custa muitos alarmes: o VPP por estadia era de cerca de 10% na sepse (369 das 3.785 estadias com alarme) e de 6% no choque (293 das 4.938).
- **O projeto não contava os alarmes falsos por verdadeiro,** a unidade de Moor et al. (1,4) e do TEW3S (4), e o documento 10 concluía que o custo do alerta era "da mesma ordem ou menor" comparando unidades diferentes. Na unidade mais próxima que o projeto tinha, por estadia, havia cerca de 9 estadias sem sepse e 16 sem choque alertadas para cada estadia com o evento alertada.
- **Parte dos alarmes "falsos" cai em pacientes que a equipe já investiga.** No notebook 08, com o alerta a cada hora, 88,8% das 723 estadias com suspeita de infecção sem sepse tinham algum alerta, contra 67,3% das 5.396 sem suspeita.
- **A discriminação não muda com a contagem:** a AUROC (0,85 e 0,93) e a AUPRC (9 e 24 vezes o acaso) são as mesmas. O que muda é como o custo é medido e como o ponto de operação é escolhido.

### 9.3. O que mudou

| Decisão | Mudança | Onde |
|---|---|---|
| 28 | O choque não começa antes da sepse: o t₀ do choque é no mínimo o `sofa_onset_time`, e o lactato e o vasopressor precisam estar a até 6h dele, ou depois | `src/choque.py`; notebook 03, seção 4 (com a conferência); notebook 04, seção 9 (nova conferência) |
| 29 | Dois pontos de operação, fixados antes de rodar e escolhidos na parte 4: alta sensibilidade (80% das estadias com o evento) e menos alarmes (50%). Seis regras do alerta (com o silêncio de 12h e de 24h). O custo também por alarme (verdadeiros, precoces e falsos; alarmes falsos por verdadeiro) e o VPP por estadia. A tabela de compromisso, de 80% a 40%. As matrizes por estadia nos dois pontos, com os alarmes um a um e as estadias sem o evento com alarme por grupo clínico | `src/modelagem.py` (`alarmes`, `desempenho_alerta`, `tipos_de_alarme`, `matriz_por_estadia`); notebook 09, seções 6 e 7 |
| 30 | A divisão por paciente gravada em `divisao_pacientes.parquet`, com as partes de 29/10, e o sorteio das negativas por um hash da estadia e da hora | Notebook 04, seções 7 e 8 |
| — | As populações dos dois modelos cruzadas; a matriz por janela explicada como contagem de horas de paciente | Notebook 08, seções 3 e 4 |
| — | A comparação do custo do alerta com a literatura corrigida | [Documento 10](10_comparacao_com_a_literatura.md), seções 2 a 4 |

- **Nada foi ajustado ao teste:** as regras e os limiares continuam saindo da parte 4 do treino, e os dois pontos de operação foram fixados antes da nova execução. Mas a revisão foi motivada pelo teste de 30/10, depois do qual o desenho devia ficar congelado: o teste terá sido olhado em 22/10, em 30/10 e na nova execução, e isso fica registrado como limitação.
- **As funções do alerta foram para `src/modelagem.py`** e reproduzem as do notebook 09 em dados sintéticos (as quatro regras de antes e as métricas por estadia dão o mesmo resultado). O silêncio agora salta de alarme em alarme, em vez de percorrer cada hora acima do limiar.
- **O que se espera:** a decisão 28 muda poucas estadias do modelo de choque; a 30 mantém os pacientes do teste, e a sepse muda só pela nova amostra de negativas do treino; a 29 não muda os modelos, só o alerta. O ponto de 50% deve reduzir os alarmes falsos à custa de metade dos eventos, e a tabela de compromisso mostra quanto. Com um evento tão raro, nenhum limiar dá sensibilidade alta com poucos alarmes falsos.

### 9.4. O que falta: a nova execução

> **Situação em 08/11:** os três passos foram cumpridos (seção 10).

1. **Executar os notebooks 03 a 09, nesta ordem**, com o banco ligado. O 02 não muda (a sepse é a mesma; o 03 recria a tabela de sepse antes da de choque). O 04 grava a divisão a partir de `estadias_physionet_internacao.parquet` da execução de 29/10, por isso precisa rodar antes de qualquer coisa apagar esse arquivo; o 05 recalcula os atributos; o 06 e o 07 refazem a seleção e a busca; o 08 e o 09 avaliam.
2. **Atualizar os blocos "Resultado"** dos notebooks 03 a 09, que ainda são de 29 e 30/10, e escrever os das células novas (as populações no notebook 08; a tabela de compromisso, as regras escolhidas e as matrizes no notebook 09).
3. **Atualizar os números** dos documentos 05 (seções 1, 4, 6 e 8), 06 (seções 3 a 5), 08 (seções 5.1 e 5.2), 09 (uma seção com a nova execução) e 10 (seções 2 a 4).

## 10. A execução de 04 a 08/11 (notebooks 03 a 09)

> **Refeita em 12/11 (seção 12).** A revisão do código de 11/11 achou defeitos que mudam estes números: na sepse, o t₀ no fim da hora deixava uma janela positiva ver parte dos dados que levavam o SOFA a 2 (decisão 32); no alerta, a grade de limiares era grossa demais perto dos pontos de operação, e o limiar escolhido no modelo das partes 1 a 3 era aplicado ao modelo das partes 1 a 4 (decisão 35). Por isso a sensibilidade no teste ficava acima do pedido, e a tabela de compromisso do choque repetia a linha de 50% na de 40%.

Notebooks 03 a 09 executados com as decisões 28 a 30. Na primeira execução do notebook 04 com a decisão 30, a divisão veio das estadias salvas em 29/10: os pacientes de cada parte, e com eles o teste, são os mesmos. Os blocos "Resultado" dos notebooks, os documentos 04 a 10 e a apresentação foram atualizados.

| | Execução final (29 e 30/10) | Revisão (04 e 05/11) |
|---|---|---|
| Choques | 5.987 | 5.972 (15 a menos pela decisão 28) |
| Choques antes do início da sepse | 1.387 | 0 (1.459 no mesmo momento) |
| Choques depois de 12h de UTI | 1.660 | 1.663 |
| Janelas de choque (positivas) | 3.808.313 (8.865) | 3.809.201 (8.874) |
| Janelas de sepse (positivas) | 954.080 (9.981) | as mesmas |
| Teste: pacientes / estadias com janelas | 11.615 / 16.079 | 11.615 / 16.081 (a mesma divisão) |
| Teste, choque: janelas (positivas) / estadias com o evento | 758.572 (1.744) / 332 | 758.945 (1.740) / 331 |
| Blocos escolhidos, sepse | exames, vitais, demografia (199 atributos) | + tratamentos e SOFA (215 atributos) |
| Blocos escolhidos, choque | exames, vitais, demografia (188 atributos) | exames, vitais, tratamentos (178 atributos) |
| Validação cruzada, LightGBM: AUPRC sepse / choque | 0,078 / 0,037 | 0,084 / 0,041 |
| Teste, LightGBM: AUPRC [IC 95%] sepse | 0,094 [0,077–0,117] | 0,103 [0,086–0,126] |
| Teste, LightGBM: AUROC sepse | 0,846 | 0,860 |
| Teste, LightGBM: AUPRC [IC 95%] choque | 0,054 [0,039–0,074] | 0,066 [0,050–0,087] |
| Teste, LightGBM: AUROC choque | 0,926 | 0,927 |
| Sepse antes da suspeita: AUPRC / AUROC | 0,025 / 0,813 | 0,031 / 0,829 |
| Alerta a cada hora: alertas por dia sem o evento, sepse / choque | 7,3 / 3,6 | 6,6 / 3,4 |
| Resultado final, modelo melhorado: AUPRC sepse / choque | 0,095 / 0,057 | 0,101 / 0,065 |
| Resultado final, ponto de 80%: estadias alertadas, sepse / choque | 85,8% / 88,3% | 82,6% / 87,6% |
| Ponto de 80%: alarmes por dia sem o evento, sepse / choque | 1,25 / 0,50 | 1,00 / 0,47 |
| Ponto de 80%: estadias sem o evento com alarme, sepse / choque | 55,8% / 29,5% | 46,4% / 26,9% |
| Ponto de 80%: alarmes falsos por verdadeiro, sepse / choque | (não medido) | 19,8 / 50,9 |
| Ponto de 50%: estadias alertadas, sepse / choque | (não havia) | 60,9% / 55,0% |
| Ponto de 50%: alarmes falsos por verdadeiro, sepse / choque | (não havia) | 8,8 / 19,1 |
| Ponto de 50%: estadias sem o evento com alarme, sepse / choque | (não havia) | 21,2% / 9,1% |

- **A decisão 28 mudou pouco o choque**, como esperado: 15 estadias deixaram de ter choque, nenhum choque começa antes da sepse, e o modelo de choque ganhou 9 janelas positivas. A conferência nova do notebook 04 passou.
- **A decisão 30 fez o que devia:** o teste tem os mesmos pacientes, e o da sepse, exatamente as mesmas janelas. Mas a amostra de negativas do treino é nova (o número do sorteio passou a vir do hash), e isso mudou a seleção de blocos dos dois alvos. **A seleção por blocos é instável**: os blocos acrescentados por último ganham cerca de 0,006 de AUPRC na sepse e 0,003 no choque, perto do desvio-padrão entre as partes (0,003 a 0,008). Com outra amostra, outros blocos passam do ganho mínimo.
- **A ventilação mecânica entrou nos dois modelos** pelo bloco de tratamentos: é o terceiro atributo do choque (5,8% da importância) e o terceiro e quarto da sepse (horas de ventilação e ventilação no momento da predição). É um sinal de gravidade, e também de tratamento: o modelo reconhece o paciente que a equipe já está tratando, como os números de medições (o viés de medição do documento 08, seção 8).
- **O teste melhorou dentro dos intervalos de confiança.** Na sepse, com as mesmas janelas de teste, a AUPRC do LightGBM foi de 0,094 para 0,103; no choque, de 0,054 para 0,066. Os intervalos das duas execuções se sobrepõem quase inteiros, e a diferença vem de modelos treinados com outra amostra e outros blocos, e não de uma mudança no desenho.
- **O teste ficou acima da validação cruzada nos dois alvos** (sepse: 0,103 contra 0,084; choque: 0,066 contra 0,041), como em 30/10. Não há sinal de sobreajuste.
- **As populações confirmam o diagnóstico da seção 9.2:** das 331 estadias positivas do choque, 299 tiveram a sepse até 12h de UTI e só 32 são positivas nos dois modelos.
- **O notebook 09 repete o empate:** o modelo melhorado (sepse com as limpezas e 15% das negativas, 136 atributos; choque com as limpezas, 124 atributos) não se distingue do ponto de partida no teste (AUPRC de 0,101 contra 0,103 na sepse e 0,065 contra 0,066 no choque, com o zero nos intervalos da diferença).
- **O ponto de operação é o que muda o custo do alerta.** De 80% para 50%, os alarmes falsos por verdadeiro caem de 19,8 para 8,8 na sepse e de 50,9 para 19,1 no choque, e as estadias sem o evento com alarme, de 46% para 21% e de 27% para 9%; em troca, o alerta pega 61% das sepses e 55% dos choques, contra 83% e 88%. A tabela de compromisso da parte 4 não tem um ponto em que o custo caia de repente: cada nível a menos de sensibilidade corta os alarmes de forma contínua.
- **A resposta à pergunta de 04/11:** os alarmes falsos eram, de fato, muitos, e continuam muitos no ponto de 80%: cerca de 20 por verdadeiro na sepse e 50 no choque, contando os alarmes um a um (os precoces, de 2 a 3 por verdadeiro, não entram como falsos). O ponto de 50% reduz o custo para 9 e 19, ainda acima do de Moor et al. (1,4) e do TEW3S (4), em populações com mais eventos. Boa parte dos falsos cai em pacientes já investigados: no ponto de 80%, 74% das estadias com suspeita de infecção sem sepse e 53% das estadias com sepse sem choque têm algum alarme, contra 43% e 18% das demais.
- **Os silêncios mais longos não ajudaram:** o de 12h e o de 24h suprimem o alarme justamente nas 6h antes do evento e não chegam aos 80% das estadias; o silêncio de 6h foi escolhido em todos os casos.

## 11. As sensibilidades do alerta (notebook 10, 08/11)

> **Feitas com os defeitos achados em 11/11 (seção 12).** Além dos defeitos do alerta (seção 10), as variantes de 6h e de 12h eram medidas em populações diferentes (no teste da sepse, 181.463 contra 158.231 janelas), e no ponto de 50% a comparação juntava sensibilidades diferentes: no choque, 71,9% no 6h, 61,0% no 6h contado em 12h e 57,4% no 12h, e parte da queda dos alarmes falsos atribuída ao horizonte vinha só de operar com menos sensibilidade. No portão, a hemocultura sem horário entrava à meia-noite do dia. O notebook 10 foi corrigido e executado de novo em 12/11 (seção 12.4); os números abaixo valem só como registro da versão com os defeitos.

Com os resultados da seção 10, o custo do alerta ficou claro: no ponto de 80%, cerca de 20 alarmes falsos por verdadeiro na sepse e 51 no choque. Duas mudanças no **alerta**, e não no modelo, foram escolhidas para tentar reduzi-lo. São análises de sensibilidade feitas depois do teste: o resultado principal continua o do notebook 09. As duas usam o LightGBM ajustado dos notebooks 06 e 07, que empata com o melhorado no teste, e os pontos de operação e a regra de escolha do limiar do notebook 09, na parte 4.

**1. O horizonte de 12h** (seção 3 do notebook 10). Há de 2 a 3 alarmes precoces para cada verdadeiro: o alarme vem antes das 6h do horizonte, numa estadia que terá o evento. O PhysioNet 2019 premiava as predições de até 12h antes da sepse [Reyna et al. 2020]. Três variantes:

- **6h:** o alerta do notebook 09 (com o modelo de partida);
- **6h, contado em 12h:** o mesmo modelo, com o alarme verdadeiro até 12h antes do evento, e o limiar escolhido de novo com essa contagem. Separa o efeito da contagem;
- **12h:** um modelo treinado com o rótulo de 12h (mesma grade, mesma divisão, mesmo sorteio por hash; os rótulos são refeitos por `rotular_janelas`, com o SOFA do atributo `sofa__sofa_total` para o conjunto em risco). Mostra se treinar para 12h ajuda.

A pergunta muda: o alerta de 12h antecipa mais, mas diz menos sobre quando o evento vem. Com 12h, a sepse tem 834.136 janelas e 16.155 positivas, e o choque 3.359.629 e 15.802 (antes do notebook 10, contado num script de conferência; com o horizonte de 6h, o mesmo cálculo reproduz exatamente as janelas do notebook 04).

**2. O portão do alerta de choque** (seção 4). No ponto de 80%, metade das estadias com alarme falso de choque é de pacientes sem sepse. O alerta passa a só disparar depois do primeiro antibiótico IV ou da primeira hemocultura do paciente (desde 24h antes da internação), informação que a equipe tem no momento da predição; a suspeita de infecção do projeto não serve, porque depende do antibiótico nos 3 dias seguintes. O modelo é o mesmo; os limiares são escolhidos de novo na parte 4, com o portão. O custo são os choques que começam antes de qualquer antibiótico ou hemocultura, para os quais o alerta não pode vir a tempo: o notebook mostra esse teto da sensibilidade.

**Resultados (08/11):**

| Teste, ponto de 80% | Sepse 6h | Sepse 6h, contado em 12h | Sepse 12h | Choque 6h | Choque 6h, contado em 12h | Choque 12h |
|---|---:|---:|---:|---:|---:|---:|
| Sensibilidade por estadia | 85,1% | 83,5% | 86,0% | 88,8% | 87,0% | 87,3% |
| Alarmes falsos por verdadeiro | 22,2 | 13,2 | 12,7 | 51,0 | 26,9 | 28,7 |
| Alarmes por dia, sem o evento | 1,15 | 0,67 | 0,77 | 0,48 | 0,25 | 0,30 |
| Estadias sem o evento com alarme | 51,6% | 46,7% | 53,5% | 27,4% | 23,4% | 27,0% |
| AUROC | 0,860 | 0,841 | 0,833 | 0,927 | 0,907 | 0,901 |

No ponto de 50%, os alarmes falsos por verdadeiro vão de 9,3 (6h) para 6,3 e 5,8 na sepse, e de 27,4 para 12,1 e 11,0 no choque.

- **O horizonte de 12h corta quase à metade os alarmes falsos por verdadeiro**, com a mesma sensibilidade, nos dois alvos. A queda vem da contagem (parte dos alarmes precoces vira verdadeira) e do silêncio de 12h, escolhido nas duas variantes de 12h, que corta os alarmes repetidos. **Treinar para 12h quase não muda nada**: o modelo de 12h fica perto do de 6h contado em 12h.
- **O preço é dizer menos sobre o momento:** a AUROC cai (0,860 para 0,833 na sepse; 0,927 para 0,901 no choque), e a AUPRC, que sobe em valor absoluto, cai em relação ao acaso (de 9,7 para 6,6 vezes na sepse; de 28 para 18 no choque). As estadias sem o evento com alarme quase não mudam: o horizonte de 12h reduz os alarmes repetidos, e não os pacientes alertados.
- **O portão do alerta de choque não funciona.** Ele abre em 77% das estadias sem choque (o antibiótico IV e a hemocultura são comuns demais na UTI, inclusive a profilaxia cirúrgica), e por isso quase não filtra. No ponto de 80%, o limiar escolhido com o portão cai, e os alarmes falsos por verdadeiro sobem de 51,0 para 55,9; no de 50%, caem de 27,4 para 23,7, com a sensibilidade de 71,9% para 67,1%. O teto da sensibilidade com o portão é de 95,8% (317 das 331 estadias com choque têm o portão aberto nas 6h antes do choque).
- **Conclusão:** o horizonte de 12h é uma alternativa legítima para o alerta, com metade do custo e uma pergunta diferente ("o evento vem nas próximas 12h?"), e fica como sensibilidade. O portão é descartado. O resultado principal continua o do notebook 09.

## 12. A revisão do código de 11/11 e a execução de 12/11

Depois do notebook 10, o código inteiro foi revisto (o `src/` e as células de código dos notebooks 01 a 10), em três frentes: as definições e os atributos, a modelagem e a avaliação, e as referências dos documentos. Esta seção registra os defeitos de código, as decisões 31 a 35 e a execução dos notebooks 02 a 10 com elas, em 12/11. As correções das referências e das remissões internas foram feitas nos próprios documentos.

### 12.1. O que a revisão achou

| Defeito | O que acontecia | Correção |
|---|---|---|
| **Grade de limiares grossa** (notebooks 09 e 10) | Os limiares eram 60 quantis, igualmente espaçados, dos escores de todas as janelas; os cinco mais altos eram os quantis 93,5%, 95,1%, 96,7%, 98,3% e 99,9%. Com 1,06% de positivas na sepse e 0,23% no choque, os pontos de 80% e de 50% caíam nesse trecho, e cada um era escolhido entre 2 ou 3 limiares. No choque, a tabela de compromisso repetia a linha de 50% na de 40%, e o ponto de "50%" usava um limiar que dava 64,8% das estadias na parte 4 | Decisão 35 |
| **Limiar escolhido num modelo e aplicado a outro** (notebooks 09 e 10) | O limiar, um valor de escore, saía do modelo treinado nas partes 1 a 3 e era aplicado ao modelo treinado nas partes 1 a 4, com outra escala. A sensibilidade no teste ficava sempre acima da obtida na parte 4: no choque, 82,5% contra 88,8% no ponto de 80% e 64,8% contra 71,9% no de 50% | Decisão 35 |
| **Busca do choque ancorada na âncora antiga** (`src/choque.py`) | O choque era procurado a partir de 24h antes do primeiro entre a suspeita e o `sofa_time`. Desde a decisão 23, o início da sepse pode vir mais de 24h antes (recuo mediano de 37h nas 2.322 sepses que recuaram): o lactato desse trecho não era procurado, e as janelas dele ficavam negativas com o paciente já em sepse | Decisão 31 |
| **t₀ no fim da hora do SOFA** (`src/sepse.py`, `src/choque.py`) | Cada linha do SOFA horário da mimic-code marca o fim da hora e resume os dados dela. Com o t₀ no fim da hora, a janela com o momento da predição dentro dessa hora era positiva e já via parte dos dados que levavam o SOFA a 2 (a PAM, o início do vasopressor, o Glasgow). No choque, o mesmo valia para os 1.459 choques com o t₀ no início da sepse | Decisão 32 |
| **Exame antes da coleta** (`src/atributos.py`) | O horário do resultado era o maior `storetime` da amostra, sem garantir que viesse depois do `charttime` | Decisão 33 |
| **Primeira suspeita só no estilo do PhysioNet** (notebook 04) | A marca "antes de qualquer suspeita" vinha da tabela de suspeitas com antibiótico IV, hemocultura e 3 dias de antibiótico. Uma urocultura com antibiótico, ou um antibiótico suspenso em 48h, não contava, e o recorte de Kamran et al. (2024) incluía janelas em que a equipe já tinha pedido cultura e antibiótico | Decisão 34 |
| **Populações diferentes no notebook 10** | As variantes de 6h e de 12h eram medidas cada uma no seu arquivo de janelas (seção 11) | As três variantes nas janelas do horizonte de 12h |
| **Hemocultura sem horário no portão** (notebook 10) | Sem o `charttime`, valia o `chartdate`, a meia-noite do dia, até 24h antes do pedido | O fim do dia |
| **Conferências do notebook 04 que não testavam nada** | "Um paciente em duas partes" era conferido depois de tirar as linhas repetidas do paciente, e "nenhum paciente em duas partes" era verdade por construção | Conferem a divisão gravada |

A revisão também conferiu, e achou corretos: a divisão por paciente e as partes da validação cruzada; a imputação e a padronização dentro do `Pipeline`; a seleção de blocos, a busca de hiperparâmetros e as escolhas do notebook 09 só na validação cruzada; os limiares e as regras nunca escolhidos no teste; o peso 1 / fração nas métricas da validação cruzada; o bootstrap por paciente; as janelas dos atributos, que terminam no momento da predição; e as funções do alerta.

**Um ponto parecido fica como limitação:** no notebook 08, o limiar por janela (o que pega 80% das janelas positivas) sai das predições fora da parte da validação cruzada e é aplicado ao modelo treinado nas partes 1 a 4. Ele só serve para a matriz por janela e a sensibilidade por janela do notebook 08, e não para o alerta.

### 12.2. As decisões 31 a 35

| Decisão | Mudança | Onde |
|---|---|---|
| 31 | O choque é procurado a partir de 24h antes do mais cedo entre a suspeita e o início da sepse; o fim da busca não muda | `src/choque.py` |
| 32 | O t₀ do modelo de sepse é o início da primeira hora com SOFA ≥ 2 (`inicio_sepse`, o `sofa_onset_time` menos 1h), e ele é também o limite inferior do t₀ do choque (decisão 28) | `src/sepse.py`, `src/choque.py`; notebooks 02 a 04 |
| 33 | O horário do resultado do exame nunca vem antes da coleta: `GREATEST(MAX(storetime), MAX(charttime))`, na tabela `tcc.resultado_exames_v2` | `src/atributos.py`; notebook 05 |
| 34 | A primeira suspeita de infecção, usada no recorte "antes de qualquer suspeita" e nos grupos dos alarmes falsos, é a de qualquer tipo, na definição da mimic-code (`tcc.suspeita_mimic_internacao`) | Notebooks 02 e 04 |
| 35 | Os limiares do alerta são 80 quantis dos escores das janelas positivas da parte 4 (`limiares_candidatos`), e o alerta no teste usa o modelo das partes 1 a 3, o mesmo que escolheu a regra e o limiar; a AUPRC e a AUROC do teste continuam com o modelo das partes 1 a 4 | `src/modelagem.py`; notebooks 09 e 10 |

### 12.3. A execução de 12/11 (notebooks 02 a 09)

Notebooks 02 a 09 executados com as decisões 31 a 35. A divisão por paciente é a gravada (decisão 30), mas a decisão 32 muda as janelas da sepse, e o teste tem 28 pacientes a menos com janelas.

| | Execução de 04 a 08/11 | Execução de 12/11 |
|---|---|---|
| Choques | 5.972 | 6.253 (24,4% das sepses) |
| Choques no mesmo momento que a sepse | 1.459 | 187 |
| Choques depois de 12h de UTI | 1.663 | 1.613 |
| Janelas de sepse (positivas) / estadias com positivas | 954.080 (9.981) / 2.153 | 951.931 (9.033) / 1.889 |
| Janelas de choque (positivas) / estadias com positivas | 3.809.201 (8.874) / 1.661 | 3.752.118 (8.556) / 1.611 |
| Teste: pacientes / estadias com janelas | 11.615 / 16.081 | 11.587 / 16.017 |
| Teste, sepse: janelas (positivas) / estadias com o evento | 181.463 (1.927) / 430 | 181.033 (1.724) / 366 |
| Teste, choque: janelas (positivas) / estadias com o evento | 758.945 (1.740) / 331 | 748.314 (1.673) / 321 |
| Blocos escolhidos, sepse | exames, vitais, demografia, tratamentos, SOFA (215 atributos) | exames, demografia, vitais, tratamentos (205) |
| Blocos escolhidos, choque | exames, vitais, tratamentos (178) | exames, vitais, demografia, tratamentos (191) |
| Validação cruzada, LightGBM: AUPRC sepse / choque | 0,084 / 0,041 | 0,058 / 0,045 |
| Teste, LightGBM: AUPRC [IC 95%] sepse | 0,103 [0,086–0,126] | 0,058 [0,048–0,073] |
| Teste, LightGBM: AUROC sepse | 0,860 | 0,834 |
| Teste, LightGBM: AUPRC [IC 95%] choque | 0,066 [0,050–0,087] | 0,068 [0,053–0,088] |
| Teste, LightGBM: AUROC choque | 0,927 | 0,928 |
| Sepse antes de qualquer suspeita: janelas (positivas), AUPRC / AUROC | 150.221 (779), 0,030 / 0,824 (suspeita do PhysioNet) | 99.233 (303), 0,013 / 0,813 (decisão 34) |
| Modelo melhorado (notebook 09) | sepse: limpezas e 15% das negativas (136 atributos); choque: limpezas (124) | nenhum passo aceito: é o ponto de partida |

| Teste, silêncio de 6h | 80%, 08/11 | 80%, 12/11 | 50%, 08/11 | 50%, 12/11 |
|---|---:|---:|---:|---:|
| Sepse: sensibilidade por estadia (parte 4) | 82,6% | 78,7% (81,2%) | 60,9% | 53,6% (51,1%) |
| Sepse: estadias sem o evento com alarme | 46,4% | 51,0% | 21,2% | 23,4% |
| Sepse: alarmes por dia, sem o evento | 1,00 | 1,19 | 0,33 | 0,40 |
| Sepse: alarmes falsos por verdadeiro | 19,8 | 29,2 | 8,8 | 14,4 |
| Choque: sensibilidade por estadia (parte 4) | 87,6% | 84,1% (80,5%) | 55,0% | 54,5% (51,3%) |
| Choque: estadias sem o evento com alarme | 26,9% | 25,3% | 9,1% | 9,3% |
| Choque: alarmes por dia, sem o evento | 0,47 | 0,40 | 0,11 | 0,10 |
| Choque: alarmes falsos por verdadeiro | 50,9 | 45,7 | 19,1 | 17,9 |

Os números de 08/11 são os do modelo melhorado daquela execução; os de 12/11, do modelo único (o melhorado é o ponto de partida). Com o ponto de partida de 08/11, os alarmes falsos por verdadeiro eram 22,2 e 9,3 na sepse e 51,0 e 27,4 no choque, com 85,1%, 57,9%, 88,8% e 71,9% de sensibilidade.

- **A sepse caiu muito, e o número de antes estava inflado.** No teste, a AUPRC do LightGBM foi de 0,103 para 0,058 (de 9,7 para 6,1 vezes o acaso) e a AUROC de 0,860 para 0,834; na validação cruzada, de 0,084 para 0,058. Os intervalos de confiança das duas execuções não se sobrepõem. A causa mais provável é a decisão 32: as janelas cujo momento da predição caía dentro da hora em que o SOFA chegou a 2 eram positivas fáceis, porque já viam parte dos dados que levavam o SOFA a 2. Com o t₀ no início da hora, elas saem do modelo: as positivas da sepse caem de 9.981 para 9.033, e as estadias com positivas, de 2.153 para 1.889 (entre elas, as sepses que começavam na 13ª hora de UTI passam a começar antes de 12h e não geram positivas). O bloco do SOFA, que entrava na sepse desde 08/11, deixou de ser escolhido. Uma execução só não separa o efeito da decisão 32 do da 33 (o horário dos exames), mas a 33 muda os dois alvos, e o choque não caiu.
- **O choque quase não mudou:** AUPRC de 0,066 para 0,068 e AUROC de 0,927 para 0,928, dentro dos intervalos. A decisão 31 trouxe 281 choques a mais (6.253, com mortalidade hospitalar de 45,1%), quase todos antes de 12h de UTI: os choques depois de 12h caem de 1.663 para 1.613, provavelmente porque o lactato procurado mais cedo e o início da sepse 1h antes (decisão 32) adiantam o t₀ de alguns choques para antes de 12h. Os choques no mesmo momento que a sepse caem de 1.459 para 187: eram, na maioria, o efeito da hora cheia do SOFA.
- **O notebook 09 não aceitou nenhum passo:** o contexto, as limpezas, os 15% de negativas e a busca larga ficaram abaixo do `MIN_GANHO` (0,001) nos dois alvos. Em 08/11, com outros blocos, as limpezas e os 15% de negativas tinham ficado. As diferenças são da ordem do desvio-padrão entre as partes, e a regra decide para um lado ou para o outro; nas duas execuções, o melhorado empata com o ponto de partida no teste.
- **O alerta opera onde foi pedido** (decisão 35). No teste, a sensibilidade por estadia fica a até 3,6 pontos da obtida na parte 4, nos dois alvos e nos dois pontos. Em 08/11, ela ficava sempre acima do pedido, e o ponto de "50%" do choque pegava 71,9% das estadias com choque com o ponto de partida. A tabela de compromisso tem agora um limiar por nível (notebook 09, seção 6). A execução não separa o efeito da grade do efeito de usar o mesmo modelo: as duas correções entraram juntas.
- **O custo do alerta subiu na sepse e caiu um pouco no choque.** Na sepse, os alarmes falsos por verdadeiro vão de 19,8 para 29,2 no ponto de 80% e de 8,8 para 14,4 no de 50%: com menos positivas e mais difíceis (decisão 32), cada alarme verdadeiro custa mais. No choque, vão de 50,9 para 45,7 e de 19,1 para 17,9, em parte porque a sensibilidade no teste ficou mais perto da pedida (84,1% contra 87,6%).
- **O silêncio de 6h continua escolhido em todos os casos**, pelos alarmes por dia: no ponto de 80%, de 4,7 para 1,2 por dia na sepse e de 1,4 para 0,4 no choque, em relação ao alarme a cada hora. Mas os alarmes falsos por verdadeiro ficam maiores com ele (30,7 contra 26,7 na sepse e 44,8 contra 38,9 no choque, na parte 4), porque o silêncio também cala os alarmes repetidos nas 6h antes do evento, que contavam como verdadeiros. As duas medidas respondem a perguntas diferentes: os alarmes por dia, o que a equipe recebe; os falsos por verdadeiro, quantos alarmes inúteis vêm com cada útil.
- **Os alarmes falsos ainda se concentram em pacientes já investigados**, mas menos que antes. Com a suspeita de qualquer tipo (decisão 34), o grupo com suspeita sem sepse passa de 723 para 2.576 estadias no teste (2.572 no notebook 08; a diferença são 4 estadias com sepse sem janela positiva, porque todas as janelas das 6h antes dela têm SOFA ≥ 2), e no ponto de 80% 62,0% delas têm algum alarme, contra 43,0% das sem suspeita (eram 73,6% e 42,7%). No choque, 51,5% das estadias com sepse sem choque, contra 16,9% das sem sepse.
- **Antes de qualquer suspeita, o modelo de sepse quase não acerta o momento.** Com a suspeita de qualquer tipo, o recorte fica com 99.233 janelas e 303 positivas (0,31%), e a AUPRC é de 0,013, 4 vezes o acaso, com AUROC de 0,813 [Kamran et al. 2024]. Com a suspeita do PhysioNet, o recorte incluía janelas em que a cultura e o antibiótico já tinham sido pedidos.
- **As estadias com o `sofa_time` na borda da janela** (88 no teste) não pesam mais na AUPRC: sem elas, 0,058, como no conjunto inteiro, e a AUROC sobe para 0,862.

### 12.4. O notebook 10

O notebook 10 foi executado em 12/11 com as correções: a decisão 35 (os limiares candidatos e o alerta no teste com o modelo das partes 1 a 3), as três variantes do horizonte nas mesmas janelas (as do horizonte de 12h), a hemocultura sem horário no fim do dia e, como referência, o alerta de 6h em todas as janelas de 6h, que reproduz o notebook 09 (29,2 e 45,7 alarmes falsos por verdadeiro no ponto de 80%). Com 12h, a sepse tem 831.986 janelas e 14.831 positivas (1,78%), e o choque 3.304.226 e 15.135 (0,46%), nas mesmas estadias com positivas do horizonte de 6h (1.891 contra 1.889 na sepse; 1.611 no choque).

| Teste, nas janelas do horizonte de 12h | Sepse 6h | Sepse 6h, contado em 12h | Sepse 12h | Choque 6h | Choque 6h, contado em 12h | Choque 12h |
|---|---:|---:|---:|---:|---:|---:|
| AUPRC (acaso) | 0,061 (0,011) | 0,085 (0,018) | 0,081 (0,018) | 0,073 (0,0025) | 0,087 (0,0044) | 0,079 (0,0045) |
| AUROC | 0,827 | 0,811 | 0,807 | 0,926 | 0,905 | 0,905 |
| 80%: sensibilidade por estadia | 78,7% | 79,2% | 80,6% | 84,1% | 86,9% | 83,8% |
| 80%: alarmes falsos por verdadeiro | 26,2 | 14,5 | 15,2 | 42,3 | 25,1 | 26,5 |
| 80%: alarmes por dia, sem o evento | 1,24 | 0,69 | 0,73 | 0,42 | 0,26 | 0,26 |
| 80%: estadias sem o evento com alarme | 53,7% | 48,1% | 50,8% | 27,2% | 26,3% | 26,7% |
| 50%: sensibilidade por estadia | 53,6% | 52,5% | 53,6% | 54,5% | 55,1% | 55,5% |
| 50%: alarmes falsos por verdadeiro | 13,1 | 7,8 | 8,5 | 16,4 | 9,8 | 11,1 |

O alerta de 6h tem menos alarmes falsos nas janelas de 12h (26,2 e 42,3) que em todas as janelas de 6h (29,2 e 45,7): as janelas que saem, as das horas entre 12h e 6h antes do fim das estadias sem o evento, têm alarmes falsos. A comparação das variantes é feita nas mesmas janelas.

- **O horizonte de 12h continua cortando quase à metade os alarmes falsos por verdadeiro**, com a mesma sensibilidade: no ponto de 80%, de 26,2 para 14,5 na sepse e de 42,3 para 25,1 no choque; no de 50%, de 13,1 para 7,8 e de 16,4 para 9,8. A queda vem da contagem (os alarmes precoces caem de 4,0 para 1,8 por verdadeiro na sepse e de 2,1 para 1,0 no choque) e do silêncio de 12h, escolhido nas duas variantes de 12h. Com as sensibilidades do ponto de 50% agora próximas entre as variantes (de 52,5% a 55,5%), a queda nesse ponto não vem mais de operar com menos sensibilidade.
- **Treinar para 12h não ajuda:** o modelo de 12h fica um pouco pior que o de 6h contado em 12h nos dois alvos (15,2 contra 14,5 e 26,5 contra 25,1 no ponto de 80%).
- **O preço continua sendo dizer menos sobre o momento:** a AUROC cai (0,827 para 0,811 na sepse; 0,926 para 0,905 no choque), e a AUPRC cai em relação ao acaso (de 5,6 para 4,8 vezes na sepse; de cerca de 29 para 20 no choque). As estadias sem o evento com alarme quase não mudam (53,7% para 48,1% na sepse; 27,2% para 26,3% no choque).
- **O portão do alerta de choque não funciona, agora nem no ponto de 50%.** Ele abre em 76,5% das estadias sem choque, e o teto da sensibilidade é de 94,7% (304 das 321 estadias com choque têm o portão aberto nas 6h antes do choque). No ponto de 80%, o limiar cai de 0,043 para 0,027, e os alarmes falsos por verdadeiro sobem de 45,7 para 59,0 (as estadias sem choque com alarme, de 25,3% para 28,9%); no de 50%, vão de 17,9 para 18,5, com 9,3% das estadias sem choque com alarme nos dois casos. O pequeno ganho de 08/11 nesse ponto comparava sensibilidades diferentes. Metade das estadias sem choque com alarme é de pacientes sem sepse (2.011 de 3.977 no ponto de 80%), e o portão não as tira (16,9% para 18,8% das estadias sem sepse com alarme).
- **A conclusão da seção 11 se mantém:** o horizonte de 12h é uma alternativa legítima para o alerta, com cerca de metade do custo e uma pergunta diferente ("o evento vem nas próximas 12h?"), e fica como sensibilidade; o portão é descartado; o resultado principal continua o do notebook 09.

### 12.5. Limitações

- **O teste foi olhado quatro vezes:** em 22/10, em 30/10, em 08/11 (com as sensibilidades do notebook 10) e em 12/11. A execução de 12/11 muda definições (o t₀ da sepse, a busca do choque, o horário dos exames, a suspeita do recorte) depois de o teste ter sido visto, quando o desenho devia estar congelado. São correções de defeitos achados lendo o código, e não escolhas entre alternativas guiadas pelo resultado do teste: nenhuma delas foi escolhida por melhorar um número, e a principal (decisão 32) piorou a sepse. Mas um teste olhado várias vezes deixa de ser uma estimativa sem viés, e isso fica registrado.
- **A seleção por blocos e os passos do notebook 09 continuam instáveis:** a cada execução, outros blocos e outros passos passam da regra, com diferenças da ordem do desvio-padrão entre as partes.
- **O número da sepse de 08/11 (AUPRC de 0,103) não deve ser usado:** ele vinha, em boa parte, das janelas que viam a hora em que o SOFA chegou a 2. O resultado da sepse é o de 12/11.

## Referências citadas
- Kamran, F., Tjandra, D., Heiler, A. et al. (2024). Evaluation of sepsis prediction models before onset of treatment. *NEJM AI*, 1(3).
- Kim, G., Lee, S. W., Kim, S. J. et al. (2024). Development of continuous warning system for timely prediction of septic shock. *Frontiers in Physiology*, 15:1389693.
- Moor, M., Bennett, N., Plečko, D. et al. (2023). Predicting sepsis using deep learning across international sites: a retrospective development and validation study. *eClinicalMedicine*, 62:102124.
- Reyna, M. A., Josef, C. S., Jeter, R. et al. (2020). Early prediction of sepsis from clinical data: the PhysioNet/Computing in Cardiology Challenge 2019. *Critical Care Medicine*, 48(2):210–217.
