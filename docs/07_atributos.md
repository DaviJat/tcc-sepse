# Etapa 5: os atributos das janelas

> Continuação do [documento 06](06_janelas_e_rotulos.md). Registra o que foi feito no notebook [`05_atributos_das_janelas.ipynb`](../notebooks/05_atributos_das_janelas.ipynb): **o que o modelo sabe do paciente em cada janela**, como cada atributo é calculado e o que fica de fora para não haver vazamento. As decisões estão numeradas como no quadro do [documento 00](00_visao_geral.md).

## 1. Os blocos

| Bloco | Fonte | Janela | Atributos |
|---|---|---|---:|
| `vitais` | `vitalsign` (FC, PAS, PAD, PAM, FR, temperatura, SpO₂) e `gcs` (Glasgow) | 12h | 48 |
| `exames` | `chemistry` (creatinina, ureia, sódio, potássio, cloreto, bicarbonato, ânion gap, glicose, albumina), `complete_blood_count` (plaquetas, leucócitos, hemoglobina), `coagulation` (INR, TTPa), `enzyme` (bilirrubina, ALT, AST) e `bg` (pH, excesso de base, lactato; PaO₂, PaCO₂ e PaO₂/FiO₂ da gasometria arterial) | 24h | 138 |
| `urina` | `urine_output` | 12h | 4: total (mL), número de registros, mL/h e mL/kg/h |
| `sofa` | `sofa` (grade horária da mimic-code) | Última hora completa antes do momento da predição, e 12h antes | 10: seis componentes, total, total sem o cardiovascular e as variações em 12h |
| `demografia` | `icustay_detail`, `weight_durations` | — | 13: idade, sexo, horas no hospital antes da UTI, UTI de entrada (8 indicadores), peso e horas desde a entrada na UTI |
| `tratamentos` | `ventilation`, `norepinephrine_equivalent_dose` | 12h | 6: ventilação invasiva no momento da predição e horas na janela, suporte não invasivo na janela, vasopressor no momento da predição, horas na janela e dose máxima |

Cada variável dos blocos `vitais` e `exames` é resumida em **número de medições, média, mínimo, máximo, último valor e tendência** (a inclinação da reta de mínimos quadrados, em unidades por hora). São **219 atributos**, com o nome do bloco como prefixo (por exemplo, `vitais__fc_media`).

- **A tendência** leva para a tabela a informação de que a variável estava subindo ou caindo, como a FC e a FR subindo e a pressão caindo antes da deterioração.
- **O número de medições também é informação**, e carrega o **viés de medição**: o exame é pedido quando o médico já está preocupado. O SHAP mostra quanto o modelo usa isso (documento 08).
- **As horas desde a entrada na UTI** entram como atributo: são conhecidas no momento da predição, e o risco muda ao longo da estadia. No desenho por estadia, elas eram uma variável do desenho e ficavam de fora.
- **Os valores ausentes ficam ausentes.** Os modelos de árvore lidam com eles; a regressão logística imputa a mediana do treino e ganha um indicador de ausência.

## 2. Os exames: o horário do resultado e a janela de 24h (decisões 13 e 17)

**Decisão 13.** O `charttime` dos exames é a **coleta**; o resultado só fica disponível depois. Numa amostra de 2% da `labevents`, o atraso mediano é de 82 min na creatinina (10% passam de 4,6h) e de 3 min no lactato da gasometria ([documento 02](02_exploracao_das_tabelas.md), seção 6.5). Com o `charttime`, uma creatinina colhida no fim da janela entraria no modelo antes de existir para o médico. Os exames das tabelas da mimic-code entram pelo **horário do resultado**: o maior `storetime` da amostra (`specimen_id`) na `labevents`, guardado uma vez só na tabela `tcc.resultado_exames`. A gasometria, feita à beira do leito, entra pela coleta.

- Nas janelas deslizantes, a janela dos exames é contada pelo horário do resultado: entram os resultados liberados de 24h antes até o momento da predição. No desenho por estadia, a regra era "coleta nas 24h anteriores e resultado antes do momento da predição"; a diferença está só nos exames colhidos pouco antes do início da janela e liberados dentro dela.
- Os exames se ligam à estadia pela internação (`hadm_id`), então entram também os do pronto-socorro e da enfermaria, se o resultado cair na janela. A gasometria se liga pelo paciente e pelo horário.

**Decisão 17.** Os exames são colhidos a cada ~12h (creatinina 11,6h, plaquetas 12,6h; documento 02, seção 5.1): numa janela de 12h, muitos ficariam vazios. A janela dos exames é de **24h**; os outros blocos usam 12h.

## 3. Valores fisiologicamente impossíveis (decisão 15)

Antes do resumo, a medição fora da faixa válida vira ausente; o resto da janela é mantido.

- As faixas vêm do ricu [van de Water et al. 2024] (os máximos dos sinais vitais e as faixas dos exames) e do benchmark de Harutyunyan et al. (2019). Os mínimos dos sinais vitais (FC ≥ 20 bpm, PAS ≥ 30, PAM ≥ 20 mmHg, FR ≥ 4 irpm) são escolhas do projeto, para separar o artefato do paciente grave. As faixas estão em `LIMITES`, em `src/atributos.py`.
- A pressão diastólica maior ou igual à sistólica na mesma medição descarta as duas. Volumes de urina negativos são descartados.
- **Por que limites, e não remoção estatística de outliers:** os extremos reais, como a hipotensão do choque, são o sinal que o modelo precisa ver. A remoção por desvio-padrão ou a winsorização foram descartadas.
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

- **Decisão 14: a gasometria entra sem o lactato no modelo de choque.** O pH, a PaO₂ e o excesso de base vêm na mesma amostra do lactato e carregam o viés de medição. Além disso, o excesso de base, o bicarbonato e o ânion gap acompanham a **acidose lática** e funcionam, em parte, como substitutos do lactato: no desenho por estadia, o ânion gap e o excesso de base estavam entre os atributos mais importantes do modelo de choque. A sensibilidade sem a gasometria e sem esses marcadores fica como pendência.
- **Decisão 16:** no modelo de choque, entram os outros cinco componentes do SOFA e o total sem o cardiovascular (`sofa_sem_cardio`). O SOFA completo continua como **escore de referência**.
- **No modelo de sepse**, o lactato, o vasopressor e o SOFA completo entram: nenhum deles define a sepse sozinho.
- **Nenhuma medição do momento da predição em diante** entra na janela: a janela da hora *h* cobre `[h − J, h)`, e o notebook 05 confere o cálculo contra uma conta direta.

## 5. O cálculo hora a hora

Cada medição entra em 12 janelas (24 nos exames), e cruzar cada janela com cada medição geraria centenas de milhões de linhas. Em `src/atributos.py`:

1. a medição com horário *x* (em horas desde a entrada) cai na **faixa horária** *k* = ⌊*x*⌋ + 1, que cobre [*k* − 1, *k*);
2. em cada faixa, guardam-se o número de medições, as somas de *y*, *x*, *x*² e *xy*, o mínimo, o máximo e o último valor;
3. a janela da hora *h* é a soma das faixas *h* − *J* + 1 a *h*: o número de medições, a média e a tendência saem das **somas móveis**; o mínimo e o máximo, do mínimo e do máximo móveis;
4. o último valor é o da faixa mais recente com medição, se ela ainda estiver na janela;
5. todas as estadias de uma parte ficam num único vetor, com *J* faixas vazias entre elas, para nenhuma janela misturar estadias.

Os **tratamentos** são períodos (início e fim): cada período é expandido nas faixas que cobre, com as horas cobertas em cada uma, e a marca "em uso no momento da predição" vale para as horas inteiras dentro dele. O **SOFA** e o **peso** são o último valor registrado até o momento da predição (`merge_asof`).

**Conferências:** o cálculo foi comparado com o resumo direto, janela a janela, em dados sintéticos (155 janelas, nenhuma diferença), e o notebook 05 repete a comparação nos sinais vitais de 200 janelas reais. O cálculo de 300 estadias (20.638 janelas) levou cerca de 2 segundos; as 94 mil estadias são processadas em partes de 4.000, salvas em `data/03_processed/atributos_j12/parte_*.parquet`.

**Duas ressalvas:**
- a mimic-code monta o SOFA pelo `charttime` dos exames, e não pelo horário do resultado: o SOFA pode conter um exame que ainda não tinha saído, o que é inconsistente com a decisão 13;
- a dose de vasopressor tem alguns valores extremos (acima de 20 µg/kg/min de equivalente de noradrenalina), sem limite aplicado; no modelo de choque ela não entra.

## Referências citadas
- Harutyunyan, H., Khachatrian, H., Kale, D. C., Ver Steeg, G., Galstyan, A. (2019). Multitask learning and benchmarking with clinical time series data. *Scientific Data*, 6:96.
- van de Water, R., Schmidt, H., Elbers, P., Thoral, P., Arnrich, B., Rockenschaub, P. (2024). Yet Another ICU Benchmark: a flexible multi-center framework for clinical ML. *International Conference on Learning Representations (ICLR)*.
