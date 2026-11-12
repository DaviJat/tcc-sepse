# Etapa 5: os atributos das janelas

> Continuação do [documento 06](06_janelas_e_rotulos.md). Registra o que foi feito no notebook [`05_atributos_das_janelas.ipynb`](../notebooks/05_atributos_das_janelas.ipynb): **o que o modelo sabe do paciente em cada janela**, como cada atributo é calculado e o que fica de fora para não haver vazamento. As decisões estão numeradas como no quadro do [documento 00](00_visao_geral.md).

## 1. Os blocos

| Bloco | Fonte | Janela | Atributos |
|---|---|---|---:|
| `vitais` | `vitalsign` (FC, PAS, PAD, PAM, FR, temperatura, SpO₂) e `gcs` (Glasgow) | 12h | 48 |
| `exames` | `chemistry` (creatinina, ureia, sódio, potássio, cloreto, bicarbonato, ânion gap, glicose, albumina), `complete_blood_count` (plaquetas, leucócitos, hemoglobina), `coagulation` (INR, TTPa), `enzyme` (bilirrubina, ALT, AST) e `bg` (pH, excesso de base, lactato; PaO₂, PaCO₂ e PaO₂/FiO₂ da gasometria arterial) | 24h | 138 |
| `urina` | `urine_output` | 12h | 4: total (mL), número de registros, mL/h e mL/kg/h |
| `sofa` | `sofa` (grade horária da mimic-code) | Última hora completa antes do momento da predição, e 12h antes | 10: seis componentes, total, total sem o cardiovascular e as variações em 12h |
| `demografia` | `icustay_detail`, `chartevents` (peso) | — | 13: idade, sexo, horas no hospital antes da UTI, UTI de entrada (8 indicadores), peso e horas desde a entrada na UTI |
| `tratamentos` | `ventilation`, `norepinephrine_equivalent_dose` | 12h | 6: ventilação invasiva no momento da predição e horas na janela, suporte não invasivo na janela, vasopressor no momento da predição, horas na janela e dose máxima |

Cada variável dos blocos `vitais` e `exames` é resumida em **número de medições, média, mínimo, máximo, último valor e tendência** (a inclinação da reta de mínimos quadrados, em unidades por hora). São **219 atributos**, com o nome do bloco como prefixo (por exemplo, `vitais__fc_media`).

- **A tendência** leva para a tabela a informação de que a variável estava subindo ou caindo, como a FC e a FR subindo e a pressão caindo antes da deterioração.
- **O número de medições também é informação**, e carrega o **viés de medição**: o exame é pedido quando o médico já está preocupado. O SHAP mostra quanto o modelo usa isso (documento 08).
- **As horas desde a entrada na UTI** entram como atributo: são conhecidas no momento da predição, e o risco muda ao longo da estadia. No desenho por estadia, elas eram uma variável do desenho e ficavam de fora.
- **Os valores ausentes ficam ausentes.** Os modelos de árvore lidam com eles; a regressão logística imputa a mediana do treino e ganha um indicador de ausência.
- **A cobertura** (notebook 05, seção 6; os mesmos números em 29/10 e em 12/11): os sinais vitais estão em 96,8% a 99,7% das janelas, a diurese em 89,0%, a bioquímica e o hemograma em cerca de 93% a 94%, a coagulação em 69% a 70%, o pH e o excesso de base em 49,6%, a PaO₂ e a PaCO₂ em cerca de 39%, o lactato em 34,4%, a PaO₂/FiO₂ em 33,1% e a albumina em 20,0%.

## 2. Os exames: o horário do resultado e a janela de 24h (decisões 13 e 17)

**Decisão 13.** O `charttime` dos exames é a **coleta**; o resultado só fica disponível depois. Numa amostra de 2% da `labevents`, o atraso mediano é de 82 min na creatinina (10% passam de 4,6h) e de 3 min no lactato da gasometria ([documento 02](02_exploracao_das_tabelas.md), seção 6.5). Com o `charttime`, uma creatinina colhida no fim da janela entraria no modelo antes de existir para o médico. Os exames das tabelas da mimic-code entram pelo **horário do resultado**: o maior `storetime` da amostra (`specimen_id`) na `labevents`, guardado uma vez só na tabela `tcc.resultado_exames_v2`. A gasometria, feita à beira do leito, entra pela coleta.

**Decisão 33 (11/11): o resultado nunca vem antes da coleta.** O horário do resultado passa a ser `GREATEST(MAX(storetime), MAX(charttime))` da amostra: se algum registro tiver o `storetime` anterior ao `charttime`, vale o `charttime`. A revisão do código de 11/11 notou que nada garantia essa ordem, e um registro assim faria o exame entrar no modelo antes de ser colhido. A tabela foi recriada com outro nome (`tcc.resultado_exames_v2`; a antiga, `tcc.resultado_exames`, é apagada), para a versão sem a regra não ser reaproveitada. O efeito não foi medido à parte: as decisões 31 a 34 entraram juntas na execução de 12/11.

- Nas janelas deslizantes, a janela dos exames é contada pelo horário do resultado: entram os resultados liberados de 24h antes até o momento da predição. No desenho por estadia, a regra era "coleta nas 24h anteriores e resultado antes do momento da predição"; a diferença está só nos exames colhidos pouco antes do início da janela e liberados dentro dela.
- Os exames se ligam à estadia pela internação (`hadm_id`), então entram também os do pronto-socorro e da enfermaria, se o resultado cair na janela. A gasometria se liga pelo paciente e pelo horário.

**Decisão 17.** Os exames são colhidos a cada ~12h (creatinina 11,6h, plaquetas 12,6h; documento 02, seção 5.1): numa janela de 12h, muitos ficariam vazios. A janela dos exames é de **24h**; os outros blocos usam 12h.

## 3. Valores fisiologicamente impossíveis (decisão 15)

Antes do resumo, a medição fora da faixa válida vira ausente; o resto da janela é mantido.

- As faixas vêm do ricu [van de Water et al. 2024] (os máximos dos sinais vitais e as faixas dos exames) e do benchmark de Harutyunyan et al. (2019). Os mínimos dos sinais vitais (FC ≥ 20 bpm, PAS ≥ 30, PAM ≥ 20 mmHg, FR ≥ 4 irpm) são escolhas do projeto, para separar o artefato do paciente grave; também são do projeto os mínimos da ureia, do potássio e da glicose e as faixas dos leucócitos, do INR, do excesso de base e da PaO₂/FiO₂. O peso fora de 25 a 300 kg vira ausente. As faixas estão em `LIMITES`, em `src/atributos.py`, com a origem de cada uma.
- A pressão diastólica maior ou igual à sistólica na mesma medição descarta as duas. Volumes de urina negativos são descartados.
- **Por que limites, e não remoção estatística de outliers:** os extremos reais, como a hipotensão do choque, são o sinal que o modelo precisa ver. A remoção por desvio-padrão ou a winsorização foram descartadas.
- **O resultado** (os mesmos números em 29/10 e em 12/11): os limites tiraram 34.913 medições, sobretudo PAM (6.592), PaO₂/FiO₂ (5.108), PaO₂ (4.837) e ânion gap (2.675), além de 1.104 volumes de urina negativos e 200 pares de PAS e PAD invertidas.
- **O que motivou a decisão:** na primeira execução por estadia, só com sinais vitais e sem limites, as 121 janelas (1,2%) com algum valor impossível tinham 14,0% de choques (contra 9,0%) e recebiam o dobro do risco: o artefato, como a PAM de 1 mmHg da lavagem do cateter arterial, aparecia mais nos pacientes graves, e o modelo o usava como sinal de gravidade ([resultado 01](resultados/01_linha_de_base_sinais_vitais.md)).

## 4. O que fica de fora (decisões 14 e 16)

Os blocos são os mesmos para os dois modelos; cada notebook de modelos retira os seus atributos proibidos pelo nome, e uma conferência garante que nenhum sobrou.

| Proibido | Sepse | Choque | Motivo |
|---|:---:|:---:|---|
| Óbito, tempo de UTI e de internação, alta | ✓ | ✓ | Só conhecidos no fim (vazamento 1 do documento 02); não estão nos blocos |
| Códigos CID e Charlson da internação atual | ✓ | ✓ | Atribuídos na alta (vazamento 2); não estão nos blocos |
| Antibióticos, culturas, colunas da tabela de sepse | ✓ | ✓ | Definem a sepse (vazamento 3); não estão nos blocos |
| `first_day_*`, `sapsii` | ✓ | ✓ | Resumem as primeiras 24h, que podem estar no futuro (vazamento 4); não estão nos blocos |
| Lactato e vasopressor | | ✓ | Definem o choque |
| Componente cardiovascular do SOFA, o total e a variação do total | | ✓ | O cardiovascular pontua pelo vasopressor (decisão 16) |
| Contagens de gasometria (`ph_n`, `excesso_base_n`, `pao2_n`, `paco2_n`, `pao2_fio2_n`) | | ✓ | Dizem quantas vezes o lactato foi medido (decisão 14) |

- **Decisão 14: a gasometria entra sem o lactato e sem as contagens no modelo de choque.** O lactato vem quase sempre na mesma amostra que o pH, o excesso de base e os gases arteriais, então o número de gasometrias na janela diz se, e quantas vezes, o lactato foi medido, e o rótulo do choque exige um lactato medido. As contagens saem desde 29/10 (`CONTAGENS_GASOMETRIA`, em `src/atributos.py`); os valores da gasometria continuam. **Tirar as contagens não esconde se a gasometria foi colhida:** quando não há gasometria na janela, o pH, o excesso de base e os gases ficam ausentes, e o modelo vê a ausência (o LightGBM trata o ausente como um ramo próprio; a regressão logística ganha um indicador de ausência). Nas janelas de choque, o pH presente coincide em 100% com `ph_n > 0`, e 99,98% das janelas com lactato medido têm pH; a prevalência de choque é de 0,44% com pH contra 0,065% sem. O que esconde a medição é a sensibilidade sem a gasometria, descrita a seguir. Além disso, o excesso de base, o bicarbonato e o ânion gap acompanham a **acidose lática** e funcionam, em parte, como substitutos do lactato: no desenho por estadia, o ânion gap e o excesso de base estavam entre os atributos mais importantes do modelo de choque. A sensibilidade sem a gasometria e sem esses marcadores (notebook 07, `SENSIBILIDADE_GASOMETRIA = True`, 01/11) mostrou que o modelo perde pouco sem eles: AUPRC de 0,036 e AUROC de 0,907 na validação cruzada do LightGBM, contra 0,037 e 0,912; a ventilação mecânica entra como sinal de gravidade no lugar da acidose. A gasometria continua no modelo principal.
- **Decisão 16:** no modelo de choque, entram os outros cinco componentes do SOFA e o total sem o cardiovascular (`sofa_sem_cardio`). O SOFA completo continua como **escore de referência**.
- **No modelo de sepse**, o lactato, o vasopressor e o SOFA completo entram. A justificativa original era que nenhum deles define a sepse sozinho, e ela ficou desatualizada com a decisão 23: a passagem do SOFA por 2 **define o t₀** da sepse, e o rótulo positivo é, na prática, "o SOFA vai chegar a 2 nas próximas 6h", com o SOFA atual entre os atributos. No conjunto em risco (SOFA < 2, decisão 24), 81,1% das janelas positivas têm SOFA 1, contra 69,6% das negativas, e a proporção de positivas é de 1,10% com SOFA 1 e de 0,57% com SOFA 0 (notebook 04, execução de 12/11): o modelo aprende, em parte, "SOFA 1 → vai cruzar 2". Não é vazamento, porque o SOFA usado é o da última hora completa antes do momento da predição, mas é uma **limitação**: parte do que o modelo de sepse prevê é a evolução do próprio escore que define o evento, e não só a infecção. A suspeita de infecção, que decide se a estadia é sepse, não entra nos atributos (antibióticos e culturas são proibidos). A comparação com o SOFA no momento da predição (decisão 8) mostra quanto o modelo acrescenta a ele (documento 08).
- **Nenhuma medição do momento da predição em diante** entra na janela: a janela da hora *h* cobre `[h − J, h)`, e o notebook 05 confere o cálculo dos sinais vitais contra uma conta direta (seção 5). Três exceções, de efeito desprezível, incluem o próprio instante *t*_pred: a hora do SOFA da mimic-code cobre `(endtime − 1h, endtime]` e é aceita quando `endtime` = *t*_pred; o peso registrado exatamente no *t*_pred entra; e um período de vasopressor ou de ventilação que começa exatamente no *t*_pred conta como em uso (0,4% dos períodos começam numa hora inteira desde a entrada).
- **O peso entra pelo horário anotado** (`charttime` da tabela `tcc.pesos`, com o peso de admissão e o peso diário da `chartevents`, os mesmos itens da `weight_durations` da mimic-code). A `weight_durations` recua o primeiro peso para 2h antes da entrada na UTI, mesmo quando ele foi registrado horas ou dias depois: as primeiras janelas usavam um peso que ainda não existia, no `peso` e na diurese em mL/kg/h. Corrigido em 29/10. O `charttime` ainda não é o horário em que o peso foi lançado (`storetime`): no peso de admissão, o lançamento vem uma mediana de 99 min depois, e em 16% dos casos mais de 6h depois. O mesmo vale para os sinais vitais, que também entram pelo `charttime` (na FC, mediana de 24 min de atraso no lançamento). O vazamento que resta é pequeno e fica como limitação.

## 5. O cálculo hora a hora

Cada medição entra em 12 janelas (24 nos exames), e cruzar cada janela com cada medição geraria centenas de milhões de linhas. Em `src/atributos.py`:

1. a medição com horário *x* (em horas desde a entrada) cai na **faixa horária** *k* = ⌊*x*⌋ + 1, que cobre [*k* − 1, *k*);
2. em cada faixa, guardam-se o número de medições, as somas de *y*, *x*, *x*² e *xy*, o mínimo, o máximo e o último valor;
3. a janela da hora *h* é a soma das faixas *h* − *J* + 1 a *h*: o número de medições, a média e a tendência saem das **somas móveis**; o mínimo e o máximo, do mínimo e do máximo móveis;
4. o último valor é o da faixa mais recente com medição, se ela ainda estiver na janela;
5. todas as estadias de uma parte ficam num único vetor, com *J* faixas vazias entre elas, para nenhuma janela misturar estadias.

Os **tratamentos** são períodos (início e fim): cada período é expandido nas faixas que cobre, com as horas cobertas em cada uma, e a marca "em uso no momento da predição" vale para as horas inteiras dentro dele. O **SOFA** e o **peso** são o último valor registrado até o momento da predição (`merge_asof`).

**Conferências:** o cálculo foi comparado com o resumo direto, janela a janela, em dados sintéticos (155 janelas, nenhuma diferença), e o notebook 05 repete a comparação nos sinais vitais de 200 janelas reais (4.000 resumos da FC, PAM, FR e SpO₂: número, média, mínimo, máximo e último; nenhuma diferença). Uma conferência à parte, na revisão de 03/11, cobriu a tendência, a creatinina pelo horário do resultado, o lactato, a PaO₂ arterial e o vasopressor em 400 janelas de 40 estadias, também sem diferenças. O cálculo de 300 estadias (20.638 janelas) levou cerca de 2 segundos; as 94.458 estadias são processadas em 24 partes de até 4.000, salvas em `data/03_processed/atributos_j12/parte_*.parquet` (7.157.584 janelas, a grade inteira, em cerca de 4 minutos).

**Ressalvas:**
- a mimic-code monta o SOFA pelo `charttime` dos exames, e não pelo horário do resultado: o SOFA pode conter um exame que ainda não tinha saído, o que é inconsistente com a decisão 13. Isso afeta o SOFA como atributo nos dois modelos (inclusive o pior SOFA desde a entrada do notebook 09), o SOFA de referência (decisão 8) e o filtro do conjunto em risco (decisão 24). Numa amostra de 147.316 janelas, 15,3% tinham uma creatinina colhida nas 24h anteriores e ainda sem resultado no momento da predição (plaquetas 5,8%, bilirrubina 6,2%; limites superiores);
- a tabela `ventilation` da mimic-code fecha cada período na anotação seguinte e descarta os períodos com uma anotação só: a marca "ventilação em uso" no momento da predição (`vm_no_tpred`, `vm_horas`, `vni_ou_cateter_alto_fluxo`) e o componente respiratório do SOFA dependem, em parte, de anotações feitas depois dele. O efeito não foi medido e deve ser pequeno;
- o horário do resultado de cada exame é o da **amostra inteira** (o maior `storetime` do `specimen_id`, nunca antes da coleta pela decisão 33), e não o do próprio exame: em 28% das amostras de creatinina, outro exame da amostra sai depois. O erro só atrasa a entrada do exame (atraso efetivo de 86 min na mediana da creatinina), nunca a adianta;
- a dose de vasopressor tem alguns valores extremos (acima de 20 µg/kg/min de equivalente de noradrenalina), sem limite aplicado; no modelo de choque ela não entra.

## Referências citadas
- Harutyunyan, H., Khachatrian, H., Kale, D. C., Ver Steeg, G., Galstyan, A. (2019). Multitask learning and benchmarking with clinical time series data. *Scientific Data*, 6:96.
- van de Water, R., Schmidt, H., Elbers, P., Thoral, P., Arnrich, B., Rockenschaub, P. (2024). Yet Another ICU Benchmark: a flexible multi-center framework for clinical ML. *International Conference on Learning Representations (ICLR)*.
