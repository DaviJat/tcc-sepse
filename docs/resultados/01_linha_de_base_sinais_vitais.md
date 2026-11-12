# Resultado 01: linha de base do modelo de choque séptico, só com sinais vitais

> Primeira execução do notebook `05_modelos_choque.ipynb`, em 15/10/2026, no desenho anterior à reestruturação: **um exemplo por estadia**, com o choque previsto só entre as sepses ([documento 06](../06_janelas_e_rotulos.md), seção 2.1). O notebook está na branch `backup-antes-da-reestruturacao`. Os resultados desse desenho estão resumidos no [documento 08](../08_modelagem_e_avaliacao.md), seção 7.
>
> Todos os números são **agregados** da MIMIC-IV v3.1 e vêm da **validação cruzada no treino**. O conjunto de teste **não foi usado**.

## 1. O que foi testado

**A pergunta:** entre os pacientes de UTI com sepse, prever com os sinais das últimas 12h se o paciente vai evoluir para choque séptico nas próximas 6h.

| | Configuração desta execução |
|---|---|
| Coorte | `coorte_choque_physionet_j12_h6`: sepse no estilo do PhysioNet 2019, janela de 12h, horizonte de 6h, avaliação a partir do t₀ da sepse |
| Treino | 9.891 estadias de 8.593 pacientes, 899 com choque (9,09%) |
| Teste | 2.473 estadias, 225 com choque. **Guardado, não usado** |
| Atributos | **48**, só sinais vitais: FC, PAS, PAD, PAM, FR, temperatura, SpO₂ e Glasgow, cada um com número de medições, média, mínimo, máximo, último valor e tendência |
| Fora desta execução | Exames de laboratório, débito urinário, SOFA, demografia |
| Tratamento dos valores | **Sem** limites fisiológicos (valores impossíveis mantidos) |
| Modelos | Regressão Logística (com imputação, indicador de ausência e padronização), Random Forest, XGBoost e LightGBM, com **hiperparâmetros padrão** |
| Validação | 5 partes do treino, por paciente e estratificadas |
| Referências clínicas | qSOFA (último valor da janela) e SOFA (última hora completa antes do `t_pred`) |
| Análise de sensibilidade do lactato | Desligada |
| Registro | MLflow, experimento `choque_physionet_j12_h6` |

## 2. Desempenho

| | AUPRC | AUROC |
|---|---:|---:|
| **Random Forest** | **0,236** ± 0,027 | 0,739 ± 0,031 |
| Regressão Logística | 0,234 ± 0,030 | **0,742** ± 0,035 |
| LightGBM | 0,227 ± 0,021 | 0,729 ± 0,030 |
| SOFA no `t_pred` | 0,216 ± 0,017 | 0,715 ± 0,024 |
| XGBoost | 0,188 ± 0,017 | 0,691 ± 0,023 |
| qSOFA no `t_pred` | 0,123 ± 0,011 | 0,602 ± 0,021 |
| *Ao acaso* | *0,091* | *0,500* |

Média ± desvio-padrão das 5 partes da validação cruzada. A AUPRC é a métrica principal, porque as classes são desbalanceadas; a referência é a proporção de choques (0,091), a AUPRC de um alerta ao acaso.

![Curvas de precisão × sensibilidade na validação cruzada](figuras/01_curvas_precisao_sensibilidade.png)

*Curvas de precisão × sensibilidade com as predições de todas as partes juntas. A AUPRC da legenda é calculada assim, e por isso difere um pouco da média das partes na tabela.*

### Com um limiar de alerta

O limiar de cada modelo foi escolhido para alertar **80% dos choques** do treino:

| | Limiar | Sensibilidade | Especificidade | VPP |
|---|---:|---:|---:|---:|
| LightGBM | 0,036 | 0,801 | **0,537** | **0,147** |
| Regressão Logística | 0,065 | 0,801 | 0,525 | 0,144 |
| Random Forest | 0,070 | 0,824 | 0,490 | 0,139 |
| XGBoost | 0,007 | 0,801 | 0,447 | 0,126 |
| SOFA | ≥ 4 | 0,852 | 0,358 | 0,117 |
| qSOFA | ≥ 0 | 1,000 | 0,000 | 0,091 |

O VPP depende da proporção de choques, que aqui é definida pelo desenho (cerca de 1 para 10) e não é a da prática.

## 3. O que o modelo aprendeu (SHAP)

Valores SHAP do Random Forest, o modelo com a maior AUPRC, nas 9.891 estadias do treino. Cada estadia foi explicada pelo modelo treinado nas outras quatro partes.

**Os 15 atributos mais importantes:**

| Atributo | % da importância | Sentido | Leitura |
|---|---:|---:|---|
| PAS média | 7,2 | −0,90 | Pressão mais baixa, mais risco |
| PAS mínima | 6,3 | −0,89 | Idem |
| PAS, último valor | 5,4 | −0,80 | Idem |
| FC média | 3,8 | +0,82 | Taquicardia, mais risco |
| FR média | 3,5 | +0,38 | Taquipneia, mais risco |
| FC, último valor | 3,3 | +0,68 | Taquicardia, mais risco |
| Temperatura média | 3,1 | −0,65 | Temperatura mais baixa, mais risco |
| FC mínima | 2,6 | +0,79 | Taquicardia sustentada, mais risco |
| FR, último valor | 2,6 | +0,45 | Taquipneia, mais risco |
| Temperatura mínima | 2,5 | −0,59 | Temperatura mais baixa, mais risco |
| Tendência da FC | 2,4 | +0,58 | FC subindo, mais risco |
| Nº de medições da temperatura | 2,3 | +0,46 | Mais medições, mais risco |
| Tendência da temperatura | 2,3 | +0,16 | Temperatura subindo, mais risco |
| SpO₂ média | 2,3 | −0,26 | Saturação mais baixa, mais risco |
| Tendência da SpO₂ | 2,2 | +0,09 | Fraco |

*Sentido: correlação de Spearman entre o valor do atributo e o valor SHAP. Negativo quer dizer que valores mais baixos aumentam o risco.*

**Por tipo de resumo** (somando as 8 variáveis): média 24,5%; mínimo 19,0%; último valor 17,3%; tendência 14,8%; número de medições 12,8%; máximo 11,5%.

## 4. Os valores impossíveis

Os sinais vitais foram usados **sem** limites fisiológicos. As janelas do treino com algum mínimo ou máximo fora dos limites propostos (FC de 20 a 300 bpm, PAS de 30 a 300, PAD de 10 a 200, PAM de 20 a 250 mmHg, FR de 4 a 120 irpm, temperatura de 32 a 42 °C, SpO₂ de 50 a 100%):

| | Janelas | % de choques | Risco previsto (mediana) | Contribuição dos mínimos, máximos e tendências (mediana do \|SHAP\| somado) |
|---|---:|---:|---:|---:|
| Com valor impossível | 121 (1,2%) | **14,0** | **0,17** | 0,125 |
| Sem valor impossível | 9.770 | 9,0 | 0,07 | 0,076 |

## 5. Levantamentos

**1. Os modelos aprendem, mas pouco além do SOFA.** A AUPRC dos três melhores modelos é cerca de 2,6 vezes a do acaso, e a AUROC fica em ~0,74. Mas a vantagem sobre o SOFA (0,236 contra 0,216) é menor que a variação entre as partes. Só com sinais vitais, o modelo ainda não supera um escore que já usa exames de laboratório e o vasopressor.

**2. O SOFA de referência já contém parte da definição do choque.** O componente cardiovascular do SOFA pontua pelo uso de vasopressor, que é um dos critérios do rótulo. Quando o vasopressor começa antes do `t_pred` e o lactato alto vem depois, o SOFA já carrega parte do evento. A comparação é legítima (é o que a equipe teria no `t_pred`), mas a vantagem do SOFA vem, em parte, daí. Pelo mesmo motivo, o SOFA não pode entrar como atributo do modelo de choque sem tirar o componente cardiovascular.

**3. A complexidade do modelo não fez diferença.** A regressão logística empata com o Random Forest e o LightGBM, como é comum em predição clínica com dados tabulares [Christodoulou et al. 2019]. O XGBoost com os hiperparâmetros padrão fica abaixo do SOFA: os padrões dele (100 árvores com taxa de aprendizado de 0,3) tendem ao sobreajuste com ~900 positivos.

**4. O qSOFA não serve para esta pergunta.** A mediana é 1 nas duas classes, e não há limiar que alerte 80% dos choques sem alertar todo mundo. É coerente com o qSOFA ter sido pensado para triagem fora da UTI.

**5. O que o modelo aprendeu é clinicamente plausível.** A hipotensão (PAS baixa) é o principal sinal, seguida da taquicardia, da taquipneia e da temperatura baixa. Todos os sentidos fazem sentido clínico. A hipotensão dominar também é esperado: é ela que leva ao vasopressor, um dos critérios do rótulo.

**6. A direção das variáveis importa.** As tendências somam 14,8% da importância, e a da FC está entre os 15 atributos principais. O modelo usa a evolução na janela, que é o que os escores estáticos não olham.

**7. Há sinal de viés de medição.** O número de medições soma 12,8% da importância, e o número de medições da temperatura está entre os 15 principais: pacientes com a temperatura medida mais vezes recebem mais risco. A mediana de medições é igual entre as classes, mas a distribuição não. Parte do modelo usa **a frequência de monitoramento**, que reflete a preocupação da equipe, e não só os valores.

**8. Os valores impossíveis carregam sinal, e o modelo os usa.** As janelas com artefatos têm mais choques (14,0% contra 9,0%) e recebem mais que o dobro do risco previsto. Os artefatos, como a PAM de 1 mmHg durante a lavagem do cateter arterial, aparecem mais nos pacientes graves, que têm cateter arterial. O modelo os usa como sinal de gravidade, por um caminho que não é fisiológico e que depende da rotina do hospital. **A remoção pelos limites fisiológicos deixa de ser opcional.**

**9. Os alertas ainda não são confiáveis o bastante.** Com 80% de sensibilidade, cerca de 1 em cada 7 alertas é um choque, contra 1 em cada 11 ao acaso, e metade das sepses sem choque gera alerta. A precisão fica entre 0,30 e 0,40 só com sensibilidade abaixo de 20%.

**10. O SOFA tem lacunas pontuais.** Na mediana, a hora do SOFA usada termina 0,5h antes do `t_pred`, mas, em algumas estadias, a última hora registrada na tabela `sofa` está até 47h antes.

## 6. Limitações desta execução

- Só sinais vitais: faltam os exames, o débito urinário e a demografia.
- Hiperparâmetros padrão, sem ajuste.
- Valores impossíveis não removidos.
- Resultados só da validação cruzada no treino; o teste não foi usado.
- As limitações do cenário estão no [documento 08](../08_modelagem_e_avaliacao.md), seção 8 (população selecionada pelo futuro, um único hospital), e no [documento 06](../06_janelas_e_rotulos.md), seção 2.1 (proporção de choques definida pelo desenho por estadia).

## 7. Próximos passos

1. **Aplicar os limites fisiológicos** aos sinais vitais e rodar de novo, para medir quanto do desempenho vinha dos artefatos (levantamento 8).
2. **Decidir o SOFA como atributo** no modelo de choque: sem o componente cardiovascular, ou só como referência (levantamento 2).
3. **Etapa 2 dos atributos (exames)**, pelo horário do resultado, com a gasometria sem o lactato.
4. **Ajuste de hiperparâmetros**, só no treino, em especial do XGBoost (levantamento 3).
5. **Acompanhar o viés de medição** quando os exames entrarem (levantamento 7).

## Referências citadas
- Christodoulou, E., Ma, J., Collins, G. S., Steyerberg, E. W., Verbakel, J. Y., Van Calster, B. (2019). A systematic review shows no performance benefit of machine learning over logistic regression for clinical prediction models. *Journal of Clinical Epidemiology*, 110:12–22.
