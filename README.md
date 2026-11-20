# TCC — Predição Precoce de Sepse e Choque Séptico na UTI com Aprendizado de Máquina

Trabalho de Conclusão de Curso em Engenharia de Computação na Universidade Estadual de Feira de Santana (UEFS), de Davi Jatobá Galdino, com orientação de Rodrigo Tripodi Calumby e coorientação de Tiago Amador Coelho.

O projeto desenvolve e avalia dois modelos de aprendizado de máquina, um para a sepse e outro para o choque séptico, que, a cada hora de internação em UTI, estimam o risco de o evento começar nas seis horas seguintes. Os dados vêm da MIMIC-IV v3.1, e os eventos seguem o consenso Sepsis-3. O ambiente combina notebooks Python, PostgreSQL em Docker e os conceitos SQL do repositório `mimic-code`.

Os modelos de classificação comparados são a Regressão Logística (referência linear), o Random Forest, o XGBoost e o LightGBM, com experimentos rastreados no MLflow. A monografia está em [`docs/monografia.pdf`](docs/monografia.pdf), com o código-fonte em LaTeX na mesma pasta.

## Principais resultados

No conjunto de teste, formado por pacientes que não participaram do treinamento, e com a predição a partir da primeira hora de UTI:

- o modelo de sepse alcança AUROC de 0,894 e AUPRC de 0,257 (8,8 vezes o acaso);
- o modelo de choque séptico alcança AUROC de 0,942 e AUPRC de 0,140 (29,5 vezes o acaso);
- como alerta por estadia, o modelo de sepse avisa a tempo 81% das sepses que começam depois da primeira predição, e o modelo de choque séptico, 82% dos choques nessa condição (34% de todas as sepses e 71% de todos os choques do teste, já que a maioria das sepses começa antes da UTI ou na primeira hora), com 0,79 e 0,34 alarme por dia nos pacientes sem o evento.

Nenhum dos modelos usa como atributo os dados que definem o próprio evento (antibióticos e culturas, na sepse; lactato e vasopressor, no choque). A metodologia, as limitações e a comparação com a literatura estão na monografia.

## Estrutura do projeto

```text
.
├── data/
│   ├── 01_raw/          # Dados brutos da MIMIC-IV (não versionados)
│   ├── 02_interim/      # Dados intermediários (não versionados)
│   └── 03_processed/    # Dados processados (não versionados)
├── docs/                # Monografia (LaTeX e PDF), referências e figuras
├── mimic-code/          # Dependência externa clonada localmente (não versionada)
├── notebooks/           # A sequência do projeto, de 01 a 12 (figuras/ tem o script da Fig. 1 da monografia)
├── src/                 # Código-fonte usado pelos notebooks
├── docker-compose.yml   # Banco PostgreSQL local
└── environment.yml      # Ambiente Conda do projeto
```

## Pré-requisitos

- [Conda](https://docs.conda.io/) ou Mamba;
- Docker com Docker Compose;
- acesso autorizado à [MIMIC-IV v3.1](https://physionet.org/content/mimiciv/3.1/), concedido pela PhysioNet após treinamento em ética em pesquisa e assinatura do termo de uso, e os arquivos da base baixados localmente;
- espaço em disco suficiente para os dados e para o banco PostgreSQL.

Os dados da MIMIC-IV possuem acesso controlado e não são distribuídos neste repositório. Siga os termos de uso da base e não versione arquivos que contenham dados clínicos.

## Configuração

1. Crie e ative o ambiente Python:

   ```bash
   conda env create -f environment.yml
   conda activate tcc-sepse
   python -m ipykernel install --user --name tcc-sepse --display-name "tcc-sepse"
   ```

2. Crie o arquivo de configuração local:

   ```bash
   cp .env.example .env
   ```

   Ajuste os valores de `.env` se o banco usar outras credenciais, porta ou endereço, e defina o diretório de dados do PostgreSQL (`PG_DATA_DIR`). O arquivo `.env` é local e não deve ser commitado.

3. Clone o repositório oficial [`MIT-LCP/mimic-code`](https://github.com/MIT-LCP/mimic-code) na raiz do projeto:

   ```bash
   git clone https://github.com/MIT-LCP/mimic-code.git
   ```

   A pasta `mimic-code/` é uma dependência externa e está no `.gitignore`; portanto, seu conteúdo não faz parte deste repositório.

4. Coloque os arquivos da MIMIC-IV em:

   ```text
   data/01_raw/mimiciv/3.1/
   ```

5. Antes de iniciar o banco, defina `PG_DATA_DIR` no `.env` com um diretório persistente da sua máquina (o banco ocupa cerca de 130 GB). O `docker-compose.yml` não precisa ser editado: o Docker Compose lê o `.env` automaticamente.

6. Inicie o PostgreSQL:

   ```bash
   docker compose up -d
   ```

7. Importe a MIMIC-IV e gere os conceitos derivados executando os scripts do `mimic-code` dentro do container, com `docker exec`. Assim não é preciso ter o cliente `psql` instalado no host, e os CSVs são lidos do volume `/mimic_data`, mapeado no `docker-compose.yml`. Os comandos abaixo usam o usuário e o banco padrão do `.env` (`postgres` e `mimiciv`); ajuste-os se tiver alterado esses valores.

   **7.1. Crie os schemas e as tabelas** (`mimiciv_hosp` e `mimiciv_icu`). Este script apaga os dados existentes nesses schemas.

   ```bash
   cd mimic-code/mimic-iv/buildmimic/postgres
   docker exec -i postgres-mimic psql -U postgres -d mimiciv < create.sql
   ```

   **7.2. Carregue os CSVs.** Os arquivos da MIMIC-IV 3.1 vêm compactados (`.csv.gz`), por isso o script usado é o `load_gz.sql`. O caminho `/mimic_data` é o de dentro do container. Esta é a etapa mais demorada (várias horas, principalmente `chartevents`).

   ```bash
   docker exec -i postgres-mimic psql -U postgres -d mimiciv -v mimic_data_dir='/mimic_data' < load_gz.sql
   ```

   Para CSVs descompactados, use `load.sql` no lugar de `load_gz.sql`. Se a carga falhar no meio, execute novamente o `create.sql` antes de repeti-la, para não duplicar linhas.

   **7.3. Adicione as constraints e os índices:**

   ```bash
   docker exec -i postgres-mimic psql -U postgres -d mimiciv < constraint.sql
   docker exec -i postgres-mimic psql -U postgres -d mimiciv < index.sql
   cd -
   ```

   **7.4. Gere os conceitos derivados** no schema `mimiciv_derived`. Copie a pasta `concepts_postgres/` para o container e execute o script principal a partir dela (`-w`), pois ele inclui os demais arquivos por caminho relativo (`\i`):

   ```bash
   docker cp mimic-code/mimic-iv/concepts_postgres postgres-mimic:/concepts_postgres
   docker exec -i -w /concepts_postgres postgres-mimic psql -U postgres -d mimiciv -v ON_ERROR_STOP=1 -f postgres-make-concepts.sql
   docker exec -i -w /concepts_postgres postgres-mimic psql -U postgres -d mimiciv -f postgres-concept-index.sql
   ```

   O `postgres-make-concepts.sql` já cria os índices dos conceitos; a última linha só os recria e pode ser pulada. Mensagens `NOTICE: table "..." does not exist` são esperadas. O `-v ON_ERROR_STOP=1` faz o script parar no primeiro erro; sem ele, uma falha passa despercebida e os conceitos que dependem da tabela que falhou também não são criados. Se a execução parar, corrija a causa e rode novamente: cada conceito é recriado do zero (`DROP TABLE IF EXISTS`). Use `concepts_postgres/`, não `concepts/`: esta última está no dialeto do BigQuery e não roda no PostgreSQL.

   **7.5. Confira o resultado.** O notebook inicial consulta a tabela `mimiciv_derived.sepsis3`, que depende de `sofa` e `suspicion_of_infection`:

   ```bash
   docker exec -i postgres-mimic psql -U postgres -d mimiciv -c "SELECT count(*) FROM mimiciv_derived.sepsis3;"
   ```

   Confira também se todos os conceitos foram criados. A contagem deve ser igual ao número de scripts em `concepts_postgres/` (65):

   ```bash
   docker exec -i postgres-mimic psql -U postgres -d mimiciv -c "SELECT count(*) FROM information_schema.tables WHERE table_schema = 'mimiciv_derived';"
   ```

   Alternativa: o `mimic-code` também oferece o script `mimic-iv/buildmimic/postgres/build_mimic.sh`, que executa as etapas 7.1 a 7.4 em sequência a partir do host, mas ele exige o cliente `psql` instalado localmente.

## Execução

Com o banco preparado, abra os notebooks em um destes ambientes:

- **VS Code:** abra a pasta do projeto e instale as extensões recomendadas (Python e Jupyter), sugeridas automaticamente a partir de `.vscode/extensions.json`. A configuração do projeto faz os notebooks rodarem a partir da raiz;
- **JupyterLab:** com o ambiente ativo, execute `jupyter lab` na raiz do projeto. O kernel abre na pasta do notebook; antes da primeira célula, rode `%cd ..` para ir à raiz.

Os notebooks importam o `src/` e leem `data/` e `mlruns/` por caminhos relativos à raiz do projeto: o diretório de trabalho do kernel precisa ser a raiz.

Abra `notebooks/01_exploracao_das_tabelas.ipynb`, selecione o kernel `tcc-sepse` e execute as células. Os notebooks leem as credenciais do `.env`.

Os notebooks seguem uma sequência (01 a 12): a exploração das tabelas, a definição da sepse e a tabela da sepse, a definição do choque séptico e a tabela do choque, as janelas e os rótulos, os atributos, os modelos de sepse e de choque, a avaliação no teste, o alerta e as sensibilidades do alerta. Cada um usa o que o anterior gravou no banco ou em `data/03_processed/`, e o markdown de cada notebook explica as escolhas e relata os resultados.

Dois arquivos usados nos números da monografia não estão no repositório, porque são derivados da MIMIC-IV e contêm identificadores de pacientes:

- `data/03_processed/divisao_pacientes.parquet`, a divisão dos pacientes entre treino e teste. Quando o arquivo não existe, o notebook 06 sorteia uma nova divisão, por paciente e estratificada pela sepse e pelo choque, e a grava; com outra divisão, os números diferem dos relatados na monografia;
- as predições do teste da versão preliminar do projeto, que uma célula da seção 10.10 do notebook 10 lê de `antigo/` apenas para comparar as duas versões. Sem elas, essa célula gera erro e deve ser pulada; as células seguintes não dependem dela.

No notebook 07, `RECALCULAR = True` apaga e refaz todos os atributos.

As saídas dos notebooks mostram dados da MIMIC-IV e não podem ir para o repositório: o `.gitattributes` aplica o filtro `nbstripout` (instale-o uma vez com `nbstripout --install`).

Para encerrar o banco:

```bash
docker compose down
```

Os dados persistem no diretório configurado como volume do PostgreSQL.

## Variáveis de ambiente

| Variável      | Descrição                 | Valor local padrão |
| ------------- | ------------------------- | ------------------ |
| `DB_USER`     | Usuário do PostgreSQL     | `postgres`         |
| `DB_PASSWORD` | Senha do PostgreSQL       | `postgres`         |
| `DB_HOST`     | Endereço do banco         | `localhost`        |
| `DB_PORT`     | Porta exposta pelo Docker | `5440`             |
| `DB_NAME`     | Nome do banco             | `mimiciv`          |
| `PG_DATA_DIR` | Diretório do banco no host (obrigatório) | — |
| `PG_SHARED_BUFFERS` | Memória compartilhada do PostgreSQL | `4GB` |
| `PG_WORK_MEM` | Memória por operação de ordenação/hash | `64MB` |

## Observações de segurança

- Nunca publique o arquivo `.env`, dumps do banco ou os arquivos da MIMIC-IV.
- As credenciais de exemplo são adequadas somente para desenvolvimento local.
- Não exponha a porta do PostgreSQL em redes públicas sem autenticação e controles adicionais.

## Licença

O código deste repositório está sob a licença MIT (veja [`LICENSE`](LICENSE)). A licença não se aplica aos dados da MIMIC-IV, que seguem o termo de uso da PhysioNet e não são distribuídos aqui, nem ao repositório `mimic-code`, que tem licença própria.
