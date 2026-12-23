# Early Prediction of Sepsis and Septic Shock in the ICU with Machine Learning

**English** | [Português](README.pt-BR.md)

Undergraduate thesis in Computer Engineering at the State University of Feira de Santana (UEFS), Brazil, by Davi Jatobá Galdino, supervised by Rodrigo Tripodi Calumby and co-supervised by Tiago Amador Coelho.

The project develops and evaluates two machine learning models, one for sepsis and one for septic shock. At each hour of an ICU stay, they estimate the risk that the event will begin within the next six hours. The data comes from MIMIC-IV v3.1, and the events follow the Sepsis-3 consensus. The environment combines Python notebooks, PostgreSQL in Docker and the SQL concepts from the `mimic-code` repository.

Four classifiers are compared: Logistic Regression (the linear baseline), Random Forest, XGBoost and LightGBM, with experiments tracked in MLflow. The thesis, in Portuguese, is available at [`docs/monografia.pdf`](docs/monografia.pdf), with its LaTeX source in the same folder.

## Main results

On the test set, made up of patients who were not used for training, and predicting from the first hour in the ICU:

| | Sepsis | Septic shock |
| --- | --- | --- |
| AUROC | 0.894 | 0.942 |
| AUPRC | 0.257 (8.8 times chance) | 0.140 (29.5 times chance) |
| Events after the first prediction with a timely alert | 81% | 82% |
| All events in the test set with a timely alert | 34% | 71% |
| Alarms per day in patients without the event | 0.79 | 0.34 |

Most sepsis cases begin before the ICU or during the first hour, which is why only 34% of all of them can be alerted in time.

Neither model uses as a feature the data that defines its own event (antibiotics and cultures for sepsis; lactate and vasopressors for septic shock). The methodology, the limitations and the comparison with the literature are in the thesis.

## Project structure

```text
.
├── data/
│   ├── 01_raw/          # Raw MIMIC-IV data (not versioned)
│   ├── 02_interim/      # Intermediate data (not versioned)
│   └── 03_processed/    # Processed data (not versioned)
├── docs/                # Thesis (LaTeX and PDF), references and figures
├── mimic-code/          # External dependency, cloned locally (not versioned)
├── notebooks/           # The project sequence, from 01 to 12 (figuras/ has the script for Figure 1 of the thesis)
├── src/                 # Source code used by the notebooks
├── docker-compose.yml   # Local PostgreSQL database
└── environment.yml      # Conda environment
```

## Requirements

- [Conda](https://docs.conda.io/) or Mamba;
- Docker with Docker Compose;
- authorized access to [MIMIC-IV v3.1](https://physionet.org/content/mimiciv/3.1/), granted by PhysioNet after training in research ethics and signing the data use agreement, and the database files downloaded locally;
- enough disk space for the data and for the PostgreSQL database.

Access to MIMIC-IV data is restricted, and the data is not distributed in this repository. Follow its terms of use and do not commit files that contain clinical data.

## Setup

1. Create and activate the Python environment:

   ```bash
   conda env create -f environment.yml
   conda activate tcc-sepse
   python -m ipykernel install --user --name tcc-sepse --display-name "tcc-sepse"
   ```

2. Create the local configuration file:

   ```bash
   cp .env.example .env
   ```

   Adjust the values in `.env` if the database uses other credentials, port or address, and set the PostgreSQL data directory (`PG_DATA_DIR`). The `.env` file is local and must not be committed.

3. Clone the official [`MIT-LCP/mimic-code`](https://github.com/MIT-LCP/mimic-code) repository into the project root:

   ```bash
   git clone https://github.com/MIT-LCP/mimic-code.git
   ```

   The `mimic-code/` folder is an external dependency listed in `.gitignore`, so its content is not part of this repository.

4. Place the MIMIC-IV files in:

   ```text
   data/01_raw/mimiciv/3.1/
   ```

5. Before starting the database, set `PG_DATA_DIR` in `.env` to a persistent directory on your machine (the database takes about 130 GB). There is no need to edit `docker-compose.yml`: Docker Compose reads `.env` automatically.

6. Start PostgreSQL:

   ```bash
   docker compose up -d
   ```

7. Import MIMIC-IV and generate the derived concepts by running the `mimic-code` scripts inside the container with `docker exec`. This way, you do not need the `psql` client on the host, and the CSV files are read from the `/mimic_data` volume, mapped in `docker-compose.yml`. The commands below use the default user and database from `.env` (`postgres` and `mimiciv`); adjust them if you changed these values.

   **7.1. Create the schemas and tables** (`mimiciv_hosp` and `mimiciv_icu`). This script deletes any existing data in these schemas.

   ```bash
   cd mimic-code/mimic-iv/buildmimic/postgres
   docker exec -i postgres-mimic psql -U postgres -d mimiciv < create.sql
   ```

   **7.2. Load the CSV files.** The MIMIC-IV 3.1 files are compressed (`.csv.gz`), so the script used is `load_gz.sql`. The `/mimic_data` path is the one inside the container. This is the longest step (several hours, mainly because of `chartevents`).

   ```bash
   docker exec -i postgres-mimic psql -U postgres -d mimiciv -v mimic_data_dir='/mimic_data' < load_gz.sql
   ```

   For uncompressed CSV files, use `load.sql` instead of `load_gz.sql`. If the load fails midway, run `create.sql` again before repeating it, to avoid duplicate rows.

   **7.3. Add the constraints and indexes:**

   ```bash
   docker exec -i postgres-mimic psql -U postgres -d mimiciv < constraint.sql
   docker exec -i postgres-mimic psql -U postgres -d mimiciv < index.sql
   cd -
   ```

   **7.4. Generate the derived concepts** in the `mimiciv_derived` schema. Copy the `concepts_postgres/` folder to the container and run the main script from it (`-w`), since it includes the other files through relative paths (`\i`):

   ```bash
   docker cp mimic-code/mimic-iv/concepts_postgres postgres-mimic:/concepts_postgres
   docker exec -i -w /concepts_postgres postgres-mimic psql -U postgres -d mimiciv -v ON_ERROR_STOP=1 -f postgres-make-concepts.sql
   docker exec -i -w /concepts_postgres postgres-mimic psql -U postgres -d mimiciv -f postgres-concept-index.sql
   ```

   `postgres-make-concepts.sql` already creates the concept indexes; the last line only recreates them and can be skipped. `NOTICE: table "..." does not exist` messages are expected. `-v ON_ERROR_STOP=1` makes the script stop at the first error; without it, a failure goes unnoticed, and the concepts that depend on the failed table are not created either. If the run stops, fix the cause and run it again: each concept is recreated from scratch (`DROP TABLE IF EXISTS`). Use `concepts_postgres/`, not `concepts/`: the latter is written for BigQuery and does not run on PostgreSQL.

   **7.5. Check the result.** The first notebook queries the `mimiciv_derived.sepsis3` table, which depends on `sofa` and `suspicion_of_infection`:

   ```bash
   docker exec -i postgres-mimic psql -U postgres -d mimiciv -c "SELECT count(*) FROM mimiciv_derived.sepsis3;"
   ```

   Also check that every concept was created. The count must match the number of scripts in `concepts_postgres/` (65):

   ```bash
   docker exec -i postgres-mimic psql -U postgres -d mimiciv -c "SELECT count(*) FROM information_schema.tables WHERE table_schema = 'mimiciv_derived';"
   ```

   Alternatively, `mimic-code` provides the `mimic-iv/buildmimic/postgres/build_mimic.sh` script, which runs steps 7.1 to 7.4 in sequence from the host, but it requires the `psql` client to be installed locally.

## Running the notebooks

With the database ready, open the notebooks in one of these environments:

- **VS Code:** open the project folder and install the recommended extensions (Python and Jupyter), suggested automatically from `.vscode/extensions.json`. The project settings make the notebooks run from the root;
- **JupyterLab:** with the environment active, run `jupyter lab` in the project root. The kernel opens in the notebook's folder; before the first cell, run `%cd ..` to go to the root.

The notebooks import `src/` and read `data/` and `mlruns/` through paths relative to the project root, so the kernel's working directory must be the root.

Open `notebooks/01_exploracao_das_tabelas.ipynb`, select the `tcc-sepse` kernel and run the cells. The notebooks read the credentials from `.env`.

The notebooks follow a sequence (01 to 12): table exploration, the sepsis definition and table, the septic shock definition and table, the windows and labels, the features, the sepsis and septic shock models, the evaluation on the test set, the alert and its sensitivity analyses. Each one uses what the previous one saved to the database or to `data/03_processed/`, and the text in each notebook, in Portuguese, explains the choices and reports the results.

Two files used for the figures in the thesis are not in the repository, because they are derived from MIMIC-IV and contain patient identifiers:

- `data/03_processed/divisao_pacientes.parquet`, which splits the patients into training and test sets. When the file does not exist, notebook 06 draws a new split, by patient and stratified by sepsis and septic shock, and saves it. With another split, the numbers differ from those reported in the thesis;
- the test predictions from the preliminary version of the project, which a cell in section 10.10 of notebook 10 reads from `antigo/` only to compare the two versions. Without them, this cell raises an error and must be skipped; the following cells do not depend on it.

In notebook 07, `RECALCULAR = True` deletes and rebuilds all the features.

The notebook outputs show MIMIC-IV data and must not go into the repository: `.gitattributes` applies the `nbstripout` filter (install it once with `nbstripout --install`).

To stop the database:

```bash
docker compose down
```

The data persists in the directory configured as the PostgreSQL volume.

## Environment variables

| Variable | Description | Local default |
| --- | --- | --- |
| `DB_USER` | PostgreSQL user | `postgres` |
| `DB_PASSWORD` | PostgreSQL password | `postgres` |
| `DB_HOST` | Database address | `localhost` |
| `DB_PORT` | Port exposed by Docker | `5440` |
| `DB_NAME` | Database name | `mimiciv` |
| `PG_DATA_DIR` | Database directory on the host (required) | — |
| `PG_SHARED_BUFFERS` | PostgreSQL shared memory | `4GB` |
| `PG_WORK_MEM` | Memory per sort/hash operation | `64MB` |

## Security notes

- Never publish the `.env` file, database dumps or the MIMIC-IV files.
- The example credentials are suitable only for local development.
- Do not expose the PostgreSQL port on public networks without authentication and additional controls.

## Data

MIMIC-IV data is subject to the PhysioNet terms of use and is not distributed here. The `mimic-code` repository has its own license.
