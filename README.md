# TCC — Predição e análise de sepse com MIMIC-IV

Projeto de TCC para extração e análise de dados clínicos de pacientes com sepse a partir da base MIMIC-IV. O ambiente combina notebooks Python, PostgreSQL em Docker e os conceitos SQL do repositório `mimic-code`.

## Estrutura do projeto

```text
.
├── data/
│   ├── 01_raw/          # Dados brutos da MIMIC-IV (não versionados)
│   ├── 02_interim/      # Dados intermediários (não versionados)
│   └── 03_processed/    # Dados processados (não versionados)
├── mimic-code/          # Dependência externa clonada localmente (não versionada)
├── notebooks/           # Exploração, extração e experimentos
├── src/                 # Código-fonte reutilizável
├── docker-compose.yml   # Banco PostgreSQL local
└── environment.yml      # Ambiente Conda do projeto
```

## Pré-requisitos

- [Conda](https://docs.conda.io/) ou Mamba;
- Docker com Docker Compose;
- acesso autorizado à MIMIC-IV e seus arquivos locais;
- espaço em disco suficiente para os dados e para o banco PostgreSQL.

Os dados da MIMIC-IV possuem acesso controlado e não são distribuídos neste repositório. Siga os termos de uso da base e não versione arquivos que contenham dados clínicos.

## Configuração

1. Crie e ative o ambiente Python:

   ```bash
   conda env create -f environment.yml
   conda activate tcc-sepse
   python -m pip install python-dotenv
   python -m ipykernel install --user --name tcc-sepse --display-name "tcc-sepse"
   ```

2. Crie o arquivo de configuração local:

   ```bash
   cp .env.example .env
   ```

   Ajuste os valores de `.env` se o banco usar outras credenciais, porta ou endereço. O arquivo `.env` é local e não deve ser commitado.

3. Clone o repositório oficial [`MIT-LCP/mimic-code`](https://github.com/MIT-LCP/mimic-code) na raiz do projeto:

   ```bash
   git clone https://github.com/MIT-LCP/mimic-code.git
   ```

   A pasta `mimic-code/` é uma dependência externa e está no `.gitignore`; portanto, seu conteúdo não faz parte deste repositório.

4. Coloque os arquivos da MIMIC-IV em:

   ```text
   data/01_raw/mimiciv/3.1/
   ```

5. Antes de iniciar o banco, altere em `docker-compose.yml` o caminho do volume PostgreSQL no host (`/media/davi/.../mimic_pg_data`) para um diretório persistente disponível na sua máquina.

6. Inicie o PostgreSQL:

   ```bash
   docker compose up -d
   ```

7. Importe a MIMIC-IV e gere os conceitos derivados usando os scripts disponíveis em `mimic-code/mimic-iv/buildmimic/postgres/` e `mimic-code/mimic-iv/concepts/`. O notebook inicial consulta a tabela derivada `mimiciv_derived.sepsis3`, que precisa existir no banco.

## Execução

Com o banco preparado e o ambiente ativo, inicie o JupyterLab:

```bash
jupyter lab
```

Abra `notebooks/01_extracao_coorte_sepse.ipynb`, selecione o kernel `tcc-sepse` e execute as células. O notebook lê as credenciais do `.env` e valida a conexão consultando pacientes que atendem ao critério Sepsis-3.

Para encerrar o banco:

```bash
docker compose down
```

Os dados persistem no diretório configurado como volume do PostgreSQL.

## Variáveis de ambiente

| Variável | Descrição | Valor local padrão |
| --- | --- | --- |
| `DB_USER` | Usuário do PostgreSQL | `postgres` |
| `DB_PASSWORD` | Senha do PostgreSQL | `postgres` |
| `DB_HOST` | Endereço do banco | `localhost` |
| `DB_PORT` | Porta exposta pelo Docker | `5440` |
| `DB_NAME` | Nome do banco | `mimiciv` |

## Observações de segurança

- Nunca publique o arquivo `.env`, dumps do banco ou os arquivos da MIMIC-IV.
- As credenciais de exemplo são adequadas somente para desenvolvimento local.
- Não exponha a porta do PostgreSQL em redes públicas sem autenticação e controles adicionais.
