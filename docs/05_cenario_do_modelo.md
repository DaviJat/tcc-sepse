# Etapa 3: o cenário do modelo de choque séptico

> Continuação dos documentos [01](01_coleta_e_validacao_dos_dados.md) a [04](04_coortes_e_rotulos.md). Reúne, num lugar só, **tudo o que foi feito com a base até o treinamento** do modelo de choque séptico: cada manipulação, o motivo, a justificativa, a referência e a conferência feita no código. Também descreve como as janelas temporais foram montadas e como o treinamento e os testes foram planejados ([`05_modelos_choque.ipynb`](../notebooks/05_modelos_choque.ipynb)).
>
> O objetivo é deixar claro **em que cenário o modelo trabalha**: que pacientes ele vê, em que momento, com que dados, e o que ficou de fora. Os detalhes de cada decisão estão no quadro de decisões do documento 04 (seção 3.1), citado aqui pelo número.
>
> Todos os números são **agregados** da MIMIC-IV v3.1. Nenhum registro individual é mostrado.

## 1. O cenário em uma frase

> **Entre os pacientes adultos de UTI com sepse, prever, com os sinais das últimas 12 horas, se o paciente vai evoluir para choque séptico nas próximas 6 horas.**

| Elemento | No projeto |
|---|---|
| Base | MIMIC-IV v3.1: UTIs do Beth Israel Deaconess Medical Center (Boston, EUA) |
| População | Estadias de UTI de adultos com sepse (Sepsis-3, suspeita de infecção no estilo do PhysioNet 2019) |
| Unidade de análise | Uma linha por estadia, avaliada em um único momento (`t_pred`) |
| Evento | Choque séptico: sepse + vasopressor + lactato > 2 mmol/L |
| Janela de observação | As 12h antes do `t_pred` |
| Horizonte | 6h: o choque começa 6h depois do `t_pred` nos positivos |
| Coorte | 12.364 estadias: 1.124 com choque (9,1%) e 11.240 sepses sem choque |
| Divisão | 80% treino (899 positivos) e 20% teste (225 positivos), por paciente |
| Atributos | Seis blocos (sinais vitais, exames, diurese, SOFA, demografia, tratamentos), com os valores impossíveis descartados; os blocos que entram são escolhidos na validação cruzada |
| Modelos | Regressão Logística, Random Forest, XGBoost e LightGBM, com hiperparâmetros ajustados por busca aleatória |
| Métrica principal | AUPRC, comparada com 0,091 (o desempenho ao acaso) |

## 2. A base de dados

| | |
|---|---|
| **O que foi feito** | A MIMIC-IV v3.1 foi carregada num PostgreSQL local, e os conceitos SQL da mimic-code foram gerados no schema `mimiciv_derived` (documento 01). As tabelas criadas pelo projeto ficam no schema `tcc` |
| **Motivo** | A MIMIC-IV é pública, tem séries temporais de UTI com alta resolução e é a base mais usada em predição de sepse |
| **Justificativa** | A mimic-code padroniza unidades, remove valores fora de limites largos e calcula conceitos clínicos (SOFA, vasopressores em equivalente de noradrenalina, gasometria) de forma revisada pela comunidade, o que evita reimplementar e errar |
| **Referências** | Johnson et al. 2023 (MIMIC-IV); Johnson et al. 2018 (mimic-code) |
| **Conferência** | Contagens conferidas contra a documentação: 94.458 estadias de UTI, 65.366 pacientes (documento 01) |

**O que isso significa para o cenário:** o modelo vem de **um único hospital**, com os protocolos, a população e os sistemas de registro de lá. Não há validação externa.

## 3. As manipulações da base, em ordem

A ordem segue o caminho dos dados: primeiro a definição da sepse e do choque, depois quem entra, quando é avaliado, como é dividido e, por fim, os atributos.

| # | Manipulação | Decisões | Onde está no código |
|---|---|---|---|
| M1 | Definição da sepse | 3, 12 | `src/sepse.py` |
| M2 | Tempo zero da sepse | 1 | `src/sepse.py`; notebook 03, seção 1 |
| M3 | Definição do choque séptico | 5, 6, 11 | Notebook 03, seção 2 |
| M4 | População: só as estadias com sepse | 7 | Notebook 03, seção 1 |
| M5 | Janela de observação e horizonte | — | Parâmetros dos notebooks 03 e 04 |
| M6 | Quem entra: exclusão dos choques precoces | 2, 10 | Notebook 03, seção 4 |
| M7 | Um exemplo por estadia | — | Notebook 03, seção 4 |
| M8 | Momento da predição dos negativos | 9 | `src/amostragem.py`; notebook 03, seção 4 |
| M9 | Rótulos incertos do lactato (marcação) | 6 | Notebook 03, seção 5 |
| M10 | Divisão treino/teste por paciente | — | Notebook 03, seção 6; `src/modelagem.py` |
| M11 | Atributos das janelas (seis blocos) e limites fisiológicos | 13, 15, 17 | `src/atributos.py`; notebook 04 |
| M12 | Atributos proibidos (vazamentos) | 7, 14, 16 | Notebooks 05 e 06 |

### M1. Definição da sepse

| | |
|---|---|
| **O que foi feito** | A sepse é Sepsis-3: suspeita de infecção + SOFA ≥ 2 entre 48h antes e 24h depois da suspeita. A suspeita exige **antibiótico intravenoso**, iniciado na UTI e **mantido por 72h** (ou até o óbito), e **hemocultura**, com até 72h de diferença (cultura antes) ou 24h (antibiótico antes). Resultado: **25.188 estadias com sepse** (26,7% das estadias de UTI) |
| **Motivo** | Na `sepsis3` da mimic-code, qualquer antibiótico com qualquer cultura caracteriza suspeita. A cefazolina da profilaxia cirúrgica e os swabs de rastreamento de MRSA viravam "sepse" sem infecção: 28,6% das sepses, a maioria na UTI cardiovascular |
| **Justificativa** | A regra da duração elimina a profilaxia, que é curta, qualquer que seja o antibiótico, e mantém a cefazolina usada como tratamento. A regra da hemocultura elimina o rastreamento sem uma lista de nomes. A suspeita de rotina caiu para 2,5%, e a mortalidade dos choques subiu de 31,1% para 46,1%, acima dos 40% do consenso. A janela e o critério do SOFA ficaram os da mimic-code, para que a única diferença entre as definições seja a suspeita (decisão 12) |
| **Referências** | Singer et al. 2016 (Sepsis-3); Seymour et al. 2016 (operacionalização da suspeita); Reyna et al. 2020 (PhysioNet 2019); Rockenschaub et al. 2023; Rhee et al. 2017 |
| **Conferência** | A variante `mimic` de `src/sepse.py`, com a mesma lógica e sem as restrições, reproduz a `mimiciv_derived.sepsis3` **exatamente**: as mesmas 41.296 estadias, sem nenhuma diferença nos horários. Isso mostra que a reimplementação está certa e que a única diferença da variante `physionet` são as restrições |
| **Sensibilidade** | `DEFINICAO_SEPSE = "mimic"` nos notebooks 02 e 03 |

### M2. Tempo zero da sepse

| | |
|---|---|
| **O que foi feito** | O t₀ da sepse é o **primeiro** entre a suspeita de infecção e o SOFA ≥ 2. Vale para o modelo de choque; no modelo de sepse, o t₀ passou a ser a primeira hora com SOFA ≥ 2 na janela da suspeita ([documento 06](06_tempo_zero_da_sepse.md)) |
| **Motivo** | A sepse não tem um horário único: os critérios aparecem em momentos diferentes |
| **Justificativa** | É conservador: o paciente é considerado com sepse desde o primeiro sinal. É a mesma convenção do PhysioNet 2019. No modelo de choque, o t₀ da sepse marca a partir de quando o paciente pode ser avaliado (M6) |
| **Referências** | Reyna et al. 2020 |
| **Conferência** | Documento 03, seção 4.2: o efeito de cada definição alternativa do t₀ foi medido |

### M3. Definição do choque séptico

| | |
|---|---|
| **O que foi feito** | Choque séptico = sepse + um período de vasopressor (`norepinephrine_equivalent_dose`) + uma medição de lactato > 2 mmol/L (`bg`), com até **6h** de diferença entre os dois, procurados de **24h antes a 72h depois** do t₀ da sepse, só dentro da UTI. O t₀ do choque é o **mais tardio** entre o lactato e o início do vasopressor: o momento em que os dois critérios passam a estar presentes. Resultado: **5.956 estadias com choque**, 23,6% das sepses |
| **Motivo** | A mimic-code não tem uma tabela de choque séptico |
| **Justificativa** | Segue os critérios do Sepsis-3. A reposição volêmica não é verificada (decisão 5): não há um volume universal, e a MIMIC só registra os fluidos dados na UTI. O lactato é exigido (decisão 6): o vasopressor com lactato normal tem mortalidade menor e foi separado do choque pelo consenso |
| **Referências** | Singer et al. 2016; Shankar-Hari et al. 2016 |
| **Conferência** | A mortalidade hospitalar dos choques (46,1%) é a esperada pelo consenso (> 40%), o que dá validade clínica à definição. Nos positivos da coorte, 100% têm lactato medido e 99,0% têm vasopressor no período de busca, como a definição exige |
| **Pendente** | Decisão 11: a tolerância de 6h e o período de busca de 24h/72h são escolhas exploratórias, sem referência ainda |

### M4. População: só as estadias com sepse

| | |
|---|---|
| **O que foi feito** | O modelo de choque usa só as estadias com sepse, e os negativos são as **sepses sem choque** |
| **Motivo** | A pergunta clinicamente útil é a piora de quem já está em tratamento por sepse |
| **Justificativa** | Prever choque entre todos os pacientes de UTI misturaria a pergunta "tem sepse?" com "vai entrar em choque?". O modelo de sepse foi deixado como complementar porque, na maior parte das sepses, os critérios aparecem antes da UTI ou nas primeiras horas dela, sem histórico para prever (documento 04, seção 5.2) |
| **Conferência** | Regras automáticas do notebook 03: "positivos são estadias com choque", "negativos são estadias sem choque" |

### M5. Janela de observação e horizonte

| | |
|---|---|
| **O que foi feito** | Janela de observação de **12h** antes do `t_pred` e horizonte de **6h** (`JANELA_H = 12`, `HORIZONTE_H = 6`) |
| **Motivo** | O modelo precisa de dados suficientes na janela e de antecedência suficiente para a equipe agir |
| **Justificativa** | Em 12h, os sinais vitais horários têm ~12 medições, e os exames, que são colhidos a cada ~12h, costumam ter pelo menos uma (documento 02, seção 5.1). O horizonte de 6h é o momento de maior recompensa no PhysioNet 2019, que premiava as predições feitas de 12h antes até 3h depois do início, com o máximo em 6h antes |
| **Referências** | Reyna et al. 2020 |
| **Conferência** | Regras automáticas: "janela inteira dentro da UTI" (`t_pred ≥ 12h`) e "horizonte inteiro dentro da UTI" |
| **Sensibilidade** | Os horizontes de 4h e 12h, mudando o parâmetro (o nome do arquivo de saída muda junto) |

### M6. Quem entra: exclusão dos choques precoces

| | |
|---|---|
| **O que foi feito** | Um choque entra como positivo só se o `t_pred` (t₀ do choque − 6h) estiver a pelo menos 12h da entrada na UTI **e** depois do t₀ da sepse. Saem **4.832** dos 5.956 choques. Ficam **1.124 positivos** (18,9% dos choques) |
| **Motivo** | Sem 12h de UTI antes do `t_pred`, não há janela de observação dentro da UTI; antes do t₀ da sepse, o paciente ainda não faz parte da população |
| **Justificativa** | Os choques precoces são **excluídos**, e não tratados como negativos: são choques de verdade, e entrar com rótulo 0 ensinaria o modelo a errar. A avaliação começa no **primeiro** critério da sepse (decisão 10): exigir os três critérios deixaria só 684 positivos, porque 61,7% dos choques começam antes de a sepse estar completa |
| **Conferência** | Regras automáticas: "paciente já com sepse no momento da predição (`t_pred` ≥ início da avaliação)" e "positivos: `t_pred` exatamente um horizonte antes do t₀ do choque" |
| **Sensibilidade** | `INICIO_AVALIACAO = "todos_criterios"` no notebook 03 |

**O que isso significa para o cenário:** o modelo prevê os choques que acontecem **depois** das primeiras 18h de UTI. Na maioria dos casos, o choque começa logo na chegada (57,3% nas primeiras 6h), e esses pacientes estão fora. Além disso, a entrada na coorte depende de fatos posteriores ao `t_pred` (o antibiótico mantido por 72h, o SOFA ≥ 2): a população é de **pacientes com suspeita de infecção que depois se confirmaram como sepse**.

### M7. Um exemplo por estadia

| | |
|---|---|
| **O que foi feito** | Cada estadia gera **uma única linha**, avaliada num único `t_pred` |
| **Motivo** | É a forma mais simples, com exemplos independentes, e comparável com os escores clínicos, que também avaliam um momento |
| **Justificativa** | As janelas deslizantes hora a hora (uma linha por hora) imitam melhor o uso real, mas geram milhões de linhas quase idênticas e exigem cuidados extras de avaliação. Ficaram para uma etapa posterior, com as mesmas coortes e funções de atributos (seção 4) |
| **Referências** | Documento 02, seção 4.11 |
| **Conferência** | Regra automática: "uma linha por estadia" |

### M8. Momento da predição dos negativos

| | |
|---|---|
| **O que foi feito** | Para cada positivo com `t_pred = h`, são sorteadas até **10** sepses sem choque que estavam **em risco** em *h* (na UTI, depois do t₀ da sepse, com o horizonte inteiro dentro da UTI e do período de busca do choque), e cada uma recebe o mesmo `t_pred = h`. Sorteio sem reposição, com semente fixa, atendendo primeiro os positivos com menos candidatos |
| **Motivo** | Os negativos não têm t₀. A primeira versão sorteava um `t_pred` para cada negativo, e eles ficaram concentrados no começo da estadia (mediana de 21,0h, contra 28,8h dos positivos), porque as estadias sem o evento são curtas |
| **Justificativa** | Os atributos mudam ao longo da estadia. Se negativos e positivos fossem avaliados em horas diferentes, o modelo aprenderia "começo × meio da estadia", e não o choque. A amostragem pelo conjunto de risco é o desenho clássico de caso-controle aninhado e iguala as distribuições por construção |
| **Referências** | Lubin e Gail 1984 |
| **Conferência** | Teste de Kolmogorov-Smirnov entre as distribuições do `t_pred`: **D = 0,000** nas horas desde a entrada (mediana de 32,7h nos dois grupos). Regra automática: "cada negativo tem o `t_pred` do positivo para o qual foi sorteado". Todos os 1.124 positivos receberam os 10 negativos |

**O que isso significa para o cenário:**
- **A proporção de positivos (9,1%) é definida pelo desenho**, não é a prevalência real do choque entre as sepses. A AUPRC tem de ser comparada com ela, e o valor preditivo positivo não vale para a prática.
- **As horas desde o t₀ da sepse não foram pareadas.** Ficaram próximas (D = 0,069), com os negativos avaliados, na mediana, 2,2h mais tarde em relação à sepse. É uma pista pequena que o modelo poderia usar.

### M9. Rótulos incertos do lactato

| | |
|---|---|
| **O que foi feito** | Os negativos que receberam vasopressor e **não tiveram nenhum lactato medido** no período de busca foram marcados (`vasopressor_sem_lactato_medido`): **830 dos 11.240 negativos (7,4%)**. Ficam na análise principal |
| **Motivo** | Sem o exame, o critério do lactato não tinha como ser cumprido: o rótulo 0 dessas estadias é incerto |
| **Justificativa** | A mortalidade desse grupo (15,1%, nas sepses em geral) é menor até que a de quem não recebeu vasopressor, o que sugere poucos choques escondidos. Os negativos com lactato medido e normal (2.781) têm o rótulo correto pelo Sepsis-3 |
| **Referências** | Shankar-Hari et al. 2016 |
| **Sensibilidade** | `SENSIBILIDADE_LACTATO = True` no notebook 05: as 830 estadias saem da coorte, que fica com 11.534 |

### M10. Divisão treino/teste por paciente

| | |
|---|---|
| **O que foi feito** | 80% treino e 20% teste, com todas as estadias de um paciente do mesmo lado e a proporção de positivos igual nos dois lados (`StratifiedGroupKFold`). Feita uma vez, salva com a coorte |
| **Motivo** | 48% das estadias são de pacientes com mais de uma estadia. Se o mesmo paciente estivesse nos dois lados, o modelo poderia acertar por reconhecê-lo |
| **Justificativa** | O `shuffle=True` do `StratifiedGroupKFold` (scikit-learn 1.7.2) embaralha as contagens de classe sem embaralhar os grupos e desfaz a estratificação. Os pacientes são renumerados em ordem aleatória antes, e a divisão roda sem `shuffle` |
| **Referências** | Documento 02, seção 6.6 |
| **Conferência** | Regras automáticas: "nenhum paciente no treino e no teste" e "proporção de positivos parecida no treino e no teste (diferença < 0,5 ponto)". Resultado: 9,09% no treino e 9,10% no teste. O bug foi confirmado com dados sintéticos: a diferença chegou a 1,3 ponto com `shuffle=True` e ficou em 0,02 com a correção |

### M11. Atributos das janelas e limites fisiológicos

| | |
|---|---|
| **O que foi feito** | Para cada janela, seis blocos de atributos (notebook 04): **sinais vitais** (8 variáveis, 12h); **exames** (23 variáveis de química, hemograma, coagulação, enzimas e gasometria, 24h, pelo horário do resultado); **diurese** (soma, mL/h e mL/kg/h, 12h); **SOFA** (componentes, total e variação em 12h, até o `t_pred`); **demografia** (idade, sexo, peso, UTI de entrada, tempo de internação antes da UTI); **tratamentos** (ventilação invasiva, suporte não invasivo, vasopressor, 12h). Os sinais vitais e os exames são resumidos em número de medições, média, mínimo, máximo, último valor e tendência. São **218 atributos** antes da retirada dos proibidos em cada modelo |
| **Motivo** | A primeira execução, só com sinais vitais, ficou pouco acima do SOFA ([resultado 01](resultados/01_linha_de_base_sinais_vitais.md)): faltavam os exames e a disfunção orgânica, que o SOFA tem |
| **Justificativa** | As variáveis foram escolhidas pela relação com a disfunção orgânica e a hipoperfusão na sepse e no choque: função renal e diurese, acidose (bicarbonato, ânion gap, pH, excesso de base), coagulação, fígado, oxigenação e o suporte ventilatório. Os exames entram pelo horário em que o **resultado** foi liberado, e não pelo da coleta: 11,9% das dosagens colhidas na janela só saíam depois do `t_pred` (decisão 13). A janela dos exames é de 24h porque eles são colhidos a cada ~12h (decisão 17) |
| **Limites fisiológicos (decisão 15)** | Antes do resumo, a medição fora da faixa válida vira ausente; o resto da janela é mantido. As faixas vêm do ricu (os máximos dos sinais vitais e as faixas dos exames) e do benchmark de Harutyunyan et al. (2019); os mínimos dos sinais vitais (FC ≥ 20 bpm, PAS ≥ 30, PAM ≥ 20 mmHg, FR ≥ 4 irpm) são escolhas do projeto, para separar o artefato do paciente grave. A pressão diastólica maior ou igual à sistólica na mesma medição descarta as duas. A remoção estatística de outliers e o ajuste de pesos foram descartados: os extremos reais (a hipotensão do choque) são o sinal que o modelo precisa ver |
| **Referências** | Documento 02, seções 4.10 e 6.5; van de Water et al. 2024 (ricu); Harutyunyan et al. 2019 |
| **Conferência** | `conferir_janela` para a execução se alguma medição estiver fora da janela, em cada bloco. As funções foram testadas com dados sintéticos, e o notebook inteiro foi executado numa amostra de 3.000 janelas por coorte antes da execução completa. A primeira execução com os sinais vitais mostrou que as janelas com valores impossíveis tinham mais choques e recebiam mais risco: o artefato era usado como sinal de gravidade, o que motivou a decisão 15 |

### M12. Atributos proibidos

| Proibido | Motivo | Conferência |
|---|---|---|
| Lactato e vasopressores | Definem o rótulo do choque (decisão 7, documento 03, C5) | Não estão nos blocos calculados; o notebook 05 para se algum atributo tiver no nome um termo proibido |
| Antibióticos, culturas, colunas da tabela de sepse | Definem a sepse | Idem |
| Óbito, tempo de UTI e de internação | Só conhecidos no fim | Idem |
| Códigos CID e Charlson | Atribuídos na alta | Não usados |
| `first_day_*`, `sapsii` | Resumem as primeiras 24h, que podem estar no futuro | Não usados |
| Horas desde a entrada e desde a sepse | Desenho da coorte, não fisiologia | Não estão nos blocos de atributos |
| Qualquer medição com horário ≥ `t_pred` | Futuro | `conferir_janela` em cada etapa do notebook 04 |

**O SOFA como atributo (decisão 16):** o componente cardiovascular do SOFA pontua pelo uso de **vasopressor** nas 24h anteriores, um dos critérios do rótulo. No modelo de choque, saem o componente cardiovascular, o total e a variação do total; entram os outros cinco componentes e o total sem o cardiovascular (`sofa_sem_cardio`). O SOFA completo continua como **escore de referência**.

**A gasometria** (pH, PaO₂, bicarbonato) vem na mesma amostra do lactato e carrega o **viés de medição**: o médico pede gasometria quando está preocupado. Ela entra **sem o lactato** (decisão 14). Além disso, o excesso de base, o bicarbonato e o ânion gap acompanham a **acidose lática** e funcionam, em parte, como substitutos do lactato: se o modelo de choque se apoiar muito neles, ele está prevendo, em parte, o próprio critério do rótulo. A análise de sensibilidade sem a gasometria e sem esses marcadores mede isso.

**No modelo de sepse**, o lactato, o vasopressor e o SOFA completo entram: não fazem parte da definição da sepse.

## 4. As janelas temporais

```
                     janela de observação          horizonte
                  |◄────────── 12h ──────────►|◄──── 6h ────►|
entrada ──── ... ─┼───────────────────────────┼──────────────┼──── ... saída
na UTI       t_pred − 12h                  t_pred           t₀ do choque (positivos)
             (≥ 0h de UTI)            (≥ 12h de UTI e        
                                       ≥ t₀ da sepse)
```

| Pergunta | Resposta |
|---|---|
| **Quantas janelas por estadia?** | Uma (M7). As janelas deslizantes hora a hora ficaram para depois |
| **Onde fica a janela dos positivos?** | Termina 6h antes do t₀ do choque |
| **E a dos negativos?** | Termina no mesmo `t_pred` de um positivo, sorteado entre os que estavam em risco (M8) |
| **O que entra na janela?** | As medições com horário de `t_pred − 12h` (inclusive) até `t_pred` (exclusive). Nos exames, a janela é de 24h e o horário que conta é o do **resultado**, e não o da coleta (decisões 13 e 17) |
| **E se a variável não foi medida?** | O número de medições é 0 e os outros resumos ficam vazios. Os modelos de árvore lidam com o vazio; a regressão logística imputa a mediana do treino e ganha um indicador de ausência |
| **Por que 12h e 6h?** | M5: medições suficientes na janela e a antecedência de maior recompensa no PhysioNet 2019 |
| **O que o modelo não vê?** | Nada do horizonte de 6h nem do que vem depois. De antes da UTI, só os exames da mesma internação nas 24h anteriores ao `t_pred` e o que já está no SOFA |

**Por que não as janelas deslizantes agora:** elas respondem a outra pergunta ("a cada hora, o choque vai começar nas próximas 6h?"), geram milhões de linhas com 11 de 12 horas em comum, pedem métricas por estadia (antecedência do primeiro alerta, alarmes falsos por dia) e, se os negativos forem subamostrados, a subamostragem precisa ser uniforme ao longo da estadia. A forma por estadia vem primeiro, como linha de base.

## 5. O plano de treinamento e testes

| | |
|---|---|
| **Modelos** | Regressão Logística, Random Forest, XGBoost e LightGBM (`src/modelagem.py`): primeiro com os **hiperparâmetros padrão** (linha de base) e depois **ajustados** |
| **Seleção de atributos** | **Por blocos** (decisão 18): seleção progressiva, começando sem nenhum bloco e acrescentando, a cada passo, o bloco que mais aumenta a AUPRC da validação cruzada de um LightGBM padrão, enquanto o ganho for de pelo menos 0,002. Por blocos, e não atributo por atributo, porque cada bloco é um tipo de informação clínica e porque a seleção individual entre ~200 atributos tende a escolher ao acaso. A regressão logística ainda pode zerar atributos individuais com a penalidade L1 |
| **Ajuste de hiperparâmetros** | **Busca aleatória** com 25 combinações por modelo (decisão 18), avaliadas pela AUPRC média nas 5 partes por paciente. A busca aleatória é mais eficiente que a busca em grade quando poucos hiperparâmetros importam [Bergstra e Bengio 2012]. Os espaços de busca estão em `espacos_de_busca` |
| **Por que esses** | A regressão logística é a referência clássica em predição clínica e costuma empatar com métodos mais complexos em dados tabulares; os de árvore são o estado da arte em dados tabulares e lidam com valores ausentes e relações não lineares (documento 01, seção 2.1) |
| **Pré-processamento** | Só para a regressão logística: imputação pela mediana, indicador de ausência e padronização, num `Pipeline` **ajustado só nos dados de treino de cada ajuste**, para não vazar informação da validação (documento 02, vazamento 7) |
| **Validação** | Validação cruzada com **5 partes do treino, por paciente e estratificadas**, com a mesma técnica da divisão treino/teste. Cada exemplo do treino recebe uma predição de um modelo que não o viu |
| **Métricas** | **AUPRC** (principal, porque as classes são desbalanceadas), comparada com a proporção de positivos (0,091); **AUROC** (secundária). Média e desvio-padrão das 5 partes. Como a seleção de blocos e o ajuste usam as mesmas partes, a AUPRC da validação cruzada dos modelos ajustados é um pouco **otimista**; a estimativa sem esse viés é a do teste |
| **Comparação** | **qSOFA** (último valor da janela de FR, PAS e Glasgow) e **SOFA** (última hora completa antes do `t_pred`), avaliados nas mesmas partes, no mesmo momento e com os mesmos dados que o modelo tem (decisão 8) |
| **Limiar de alerta** | Escolhido nas predições da validação cruzada, como o que alerta **80% dos choques**. Com ele: sensibilidade, especificidade e valor preditivo positivo. O mesmo limiar é usado no teste, sem reajuste |
| **Teste** | Usado **uma vez só, no fim da modelagem** (`AVALIAR_TESTE = False` até lá). Cada modelo é retreinado com todo o treino e avaliado no teste, com intervalos de confiança de 95% por *bootstrap* de **pacientes** (1.000 reamostragens) |
| **Registro** | Cada execução vai para o **MLflow** (banco local em `mlruns/`, fora do Git), com os parâmetros do desenho e as métricas |
| **Análises de sensibilidade** | Sepse pela mimic-code (M1); avaliação só com todos os critérios (M6); sem os rótulos incertos do lactato (M9); sem a gasometria e os marcadores de acidose (M12); horizontes de 4h e 12h (M5); outros parâmetros do choque (decisão 11) |
| **Interpretabilidade** | SHAP do modelo de árvore ajustado com a maior AUPRC, **só no treino**: cada parte é explicada pelo modelo treinado nas outras quatro. Mostra a importância e o sentido de cada atributo e quanto da importância vem de cada bloco e de cada tipo de resumo (o número de medições indica o viés de medição). No XGBoost e no LightGBM, os valores vêm do cálculo nativo das bibliotecas (o `shap` 0.48 não lê os modelos do XGBoost 3) |

**Referências:** Saito e Rehmsmeier 2015 (AUPRC em classes desbalanceadas); Efron e Tibshirani 1993 (*bootstrap*); Seymour et al. 2016 (qSOFA); Vincent et al. 1996 (SOFA); Christodoulou et al. 2019 e Grinsztajn et al. 2022 (escolha dos modelos); Lundberg e Lee 2017 e Lundberg et al. 2020 (SHAP); Bergstra e Bengio 2012 (busca aleatória).

**Conferências nos notebooks 05 e 06:** cada bloco de atributos tem exatamente as estadias da coorte; os atributos proibidos em cada modelo são retirados por nome, e nenhum pode sobrar; nenhum paciente em duas partes da validação cruzada; o SOFA usado é sempre anterior ao `t_pred`. O código dos modelos, das partes, da seleção de blocos, do ajuste, do limiar e do *bootstrap* foi testado com dados sintéticos, e os dois notebooks foram executados de ponta a ponta numa amostra de 3.000 janelas antes da execução completa.

## 6. Em que cenário o modelo trabalha: resumo das considerações

**O modelo vê:**
- pacientes adultos de UTI, com sepse confirmada pela definição do projeto, a partir do primeiro critério da sepse e depois de 12h de UTI;
- os sinais vitais, a diurese e os tratamentos das 12h anteriores, os exames das 24h anteriores (pelo resultado), o SOFA até o `t_pred` (no choque, sem o componente cardiovascular) e a demografia.

**O modelo não vê:**
- os choques que começam nas primeiras 18h de UTI, a maioria dos choques;
- o lactato e os vasopressores, que definem o rótulo;
- nada do horizonte de 6h nem do futuro.

**Cuidados na interpretação dos resultados:**
1. **A proporção de positivos é artificial** (9,1%, pelo desenho). A AUPRC deve ser lida contra ela, e o valor preditivo positivo não é o da prática.
2. **A população é selecionada pelo futuro:** a confirmação da sepse depende de fatos depois do `t_pred`. Na prática, o modelo seria aplicado a todos os pacientes com suspeita.
3. **Um único hospital**, sem validação externa.
4. **Rótulos com ruído conhecido:** 830 negativos sem lactato medido (M9); a reposição volêmica não é verificada (M3).
5. **Valores impossíveis:** a partir da segunda execução, são descartados pelos limites fisiológicos (M11). Na primeira, o modelo usava os artefatos como sinal de gravidade (seção 7).
6. **Amostra pequena no teste:** 225 positivos, com intervalos de confiança largos.
7. **O viés de medição** (o médico mede mais quem preocupa): os atributos de número de medições somam 12,8% da importância do Random Forest na primeira execução, com destaque para o número de medições da temperatura. Precisa ser acompanhado também na gasometria e nos exames, e os marcadores de acidose (excesso de base, bicarbonato, ânion gap) podem funcionar como substitutos do lactato (M12).
8. **O SOFA de referência inclui o vasopressor** no componente cardiovascular, que é um dos critérios do rótulo. A comparação com o SOFA é legítima (é o que a equipe teria no `t_pred`), mas parte da vantagem dele vem daí.

## 7. Primeiros resultados (só sinais vitais)

A primeira execução do notebook 05 usou só os 48 atributos de sinais vitais, com os hiperparâmetros padrão. Resultados da validação cruzada no treino (9.891 estadias, 899 positivos):

| | AUPRC | AUROC | Especificidade com 80% de sensibilidade |
|---|---:|---:|---:|
| Random Forest | **0,236** ± 0,027 | 0,739 ± 0,031 | 0,490 |
| Regressão Logística | 0,234 ± 0,030 | **0,742** ± 0,035 | 0,525 |
| LightGBM | 0,227 ± 0,021 | 0,729 ± 0,030 | **0,537** |
| SOFA no `t_pred` | 0,216 ± 0,017 | 0,715 ± 0,024 | 0,358 (85% de sensibilidade) |
| XGBoost | 0,188 ± 0,017 | 0,691 ± 0,023 | 0,447 |
| qSOFA no `t_pred` | 0,123 ± 0,011 | 0,602 ± 0,021 | — |
| *Ao acaso* | *0,091* | *0,500* | |

- **Os modelos aprendem:** os melhores têm AUPRC de cerca de 2,6 vezes a do acaso.
- **Mas, só com sinais vitais, superam o SOFA por pouco**, dentro da variação entre as partes. O SOFA tem exames e o vasopressor, que os modelos ainda não têm.
- **A regressão logística empata com os modelos de árvore**, e o XGBoost com os padrões fica abaixo do SOFA (provável sobreajuste: 100 árvores com taxa de aprendizado de 0,3 para ~900 positivos).
- **Com 80% de sensibilidade**, cerca de 1 em cada 7 alertas é um choque (VPP de ~0,14, contra 0,09 ao acaso).
- **SHAP (Random Forest):** a PAS (média, mínimo e último valor) domina, com pressão baixa aumentando o risco; depois vêm a FC e a FR (altas aumentam o risco) e a temperatura (baixa aumenta o risco). Todos os sentidos são clinicamente plausíveis. O número de medições soma 12,8% da importância.
- **Valores impossíveis:** as 121 janelas do treino (1,2%) com algum valor fora dos limites fisiológicos têm 14,0% de positivos (contra 9,0%) e risco previsto mediano de 0,17 (contra 0,07). Os artefatos, como a PAM de 1 mmHg da lavagem do cateter arterial, aparecem mais nos pacientes graves, e o modelo os usa como sinal de gravidade.

Esses números são a **linha de base**. O teste não foi usado. O registro completo da execução, com os levantamentos, está em [`resultados/01_linha_de_base_sinais_vitais.md`](resultados/01_linha_de_base_sinais_vitais.md).

## 8. Pendências antes do modelo final

| Pendência | Onde |
|---|---|
| Executar o notebook 04 completo e os notebooks 05 (choque) e 06 (sepse), com a seleção de blocos e o ajuste | Notebooks 04 a 06 |
| Justificativa da tolerância de 6h e do período de busca do choque (decisão 11) | M3 |
| Análises de sensibilidade, em especial sem a gasometria e os marcadores de acidose no choque | Seção 5 |
| Avaliação no teste, uma vez, e SHAP no teste | Notebooks 05 e 06, seção 9 |

## Referências citadas
- Christodoulou, E., Ma, J., Collins, G. S., Steyerberg, E. W., Verbakel, J. Y., Van Calster, B. (2019). A systematic review shows no performance benefit of machine learning over logistic regression for clinical prediction models. *Journal of Clinical Epidemiology*, 110:12–22.
- Efron, B., Tibshirani, R. J. (1993). *An Introduction to the Bootstrap*. Chapman & Hall.
- Bergstra, J., Bengio, Y. (2012). Random search for hyper-parameter optimization. *Journal of Machine Learning Research*, 13:281–305.
- Grinsztajn, L., Oyallon, E., Varoquaux, G. (2022). Why do tree-based models still outperform deep learning on typical tabular data? *Advances in Neural Information Processing Systems (NeurIPS) 35, Datasets and Benchmarks Track*.
- Harutyunyan, H., Khachatrian, H., Kale, D. C., Ver Steeg, G., Galstyan, A. (2019). Multitask learning and benchmarking with clinical time series data. *Scientific Data*, 6:96.
- Johnson, A. E. W., Stone, D. J., Celi, L. A., Pollard, T. J. (2018). The MIMIC Code Repository: enabling reproducibility in critical care research. *Journal of the American Medical Informatics Association*, 25(1):32–39.
- Johnson, A. E. W. et al. (2023). MIMIC-IV, a freely accessible electronic health record dataset. *Scientific Data*, 10(1):1.
- Lundberg, S. M., Erion, G., Chen, H. et al. (2020). From local explanations to global understanding with explainable AI for trees. *Nature Machine Intelligence*, 2:56–67.
- Lundberg, S. M., Lee, S.-I. (2017). A unified approach to interpreting model predictions. *Advances in Neural Information Processing Systems (NIPS) 30*, p. 4765–4774.
- Lubin, J. H., Gail, M. H. (1984). Biased selection of controls for case-control analyses of cohort studies. *Biometrics*, 40(1):63–75.
- Reyna, M. A., Josef, C. S., Jeter, R. et al. (2020). Early prediction of sepsis from clinical data: the PhysioNet/Computing in Cardiology Challenge 2019. *Critical Care Medicine*, 48(2):210–217.
- Rhee, C., Dantes, R., Epstein, L. et al. (2017). Incidence and trends of sepsis in US hospitals using clinical vs claims data, 2009-2014. *JAMA*, 318(13):1241–1249.
- Rockenschaub, P., Hilbert, A., Kossen, T. et al. (2023). From single-hospital to multi-centre applications: enhancing the generalisability of deep learning models for adverse event prediction in the ICU. *arXiv*:2303.15354.
- Saito, T., Rehmsmeier, M. (2015). The precision-recall plot is more informative than the ROC plot when evaluating binary classifiers on imbalanced datasets. *PLoS ONE*, 10(3):e0118432.
- Seymour, C. W., Liu, V. X., Iwashyna, T. J. et al. (2016). Assessment of clinical criteria for sepsis: for the Third International Consensus Definitions for Sepsis and Septic Shock (Sepsis-3). *JAMA*, 315(8):762–774.
- Shankar-Hari, M. et al. (2016). Developing a new definition and assessing new clinical criteria for septic shock: for the Third International Consensus Definitions for Sepsis and Septic Shock (Sepsis-3). *JAMA*, 315(8):775–787.
- Singer, M. et al. (2016). The third international consensus definitions for sepsis and septic shock (Sepsis-3). *JAMA*, 315(8):801–810.
- van de Water, R., Schmidt, H., Elbers, P., Thoral, P., Arnrich, B., Rockenschaub, P. (2024). Yet Another ICU Benchmark: a flexible multi-center framework for clinical ML. *International Conference on Learning Representations (ICLR)*.
- Vincent, J.-L., Moreno, R., Takala, J. et al. (1996). The SOFA (Sepsis-related Organ Failure Assessment) score to describe organ dysfunction/failure. *Intensive Care Medicine*, 22(7):707–710.
