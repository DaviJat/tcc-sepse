"""Conexão com o banco da MIMIC-IV, compartilhada pelos notebooks."""

import os

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()
engine = create_engine(
    f"postgresql+psycopg2://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}"
    f"@{os.getenv('DB_HOST')}:{os.getenv('DB_PORT')}/{os.getenv('DB_NAME')}"
)


def sql(consulta, **parametros):
    # Executa uma consulta SQL e devolve um DataFrame.
    with engine.connect() as conexao:
        return pd.read_sql_query(text(consulta), conexao, params=parametros)


def executar(comando, **parametros):
    # Executa um comando SQL sem resultado (CREATE, DROP...) e confirma a transação.
    with engine.begin() as conexao:
        conexao.execute(text(comando), parametros)


def gravar(df, tabela, schema="tcc"):
    # Grava um DataFrame numa tabela do banco, substituindo a anterior, para usar em JOINs.
    executar(f"CREATE SCHEMA IF NOT EXISTS {schema}")
    df.to_sql(tabela, engine, schema=schema, if_exists="replace", index=False)
    return f"{schema}.{tabela}"
