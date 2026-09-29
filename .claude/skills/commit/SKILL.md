---
name: commit
description: Faz commit das mudanças do projeto removendo antes as saídas dos notebooks Jupyter (que podem conter dados de pacientes da MIMIC-IV). Use sempre que o usuário pedir para commitar, fazer commit ou salvar as mudanças no git neste projeto.
---

# Commit sem saídas de notebook

As saídas das células dos notebooks mostram linhas da MIMIC-IV (IDs de pacientes, horários, valores clínicos). O termo de uso da PhysioNet proíbe publicar esses dados, então **nenhum commit pode levar saídas de notebook**. O script desta skill limpa as saídas só na versão que vai para o commit (o *index* do git). O arquivo local do usuário continua com as saídas.

## Passos

1. **Veja o que mudou:** `git status --short` e `git diff`. Leia as mudanças antes de commitar.

2. **Confira que não há dados no commit:** nada de `data/`, `.env`, dumps (`*.sql.gz`, `*.dump`) ou arquivos com dados de pacientes (CSVs, parquet, planilhas exportadas). O `.gitignore` cobre os casos comuns. Se aparecer algo suspeito, pare e pergunte ao usuário.

3. **Adicione os arquivos ao stage** por assunto, com `git add <arquivos>`. Evite `git add -A` sem revisar.

4. **Limpe as saídas dos notebooks no stage:**
   ```bash
   python3 .claude/skills/commit/scripts/strip_notebook_outputs.py
   ```
   O script apaga `outputs` e `execution_count` de todas as células de código dos `.ipynb` no stage, preservando a formatação do arquivo.

5. **Verifique:**
   ```bash
   python3 .claude/skills/commit/scripts/strip_notebook_outputs.py --check
   ```
   Precisa sair com código 0. Se o notebook não mudou nada além das saídas, ele some do stage (fica igual ao último commit), e isso é esperado.

6. **Faça o commit direto na `main`**, sem criar branch:
   - mensagem em português, no padrão *Conventional Commits* (`feat:`, `fix:`, `chore:`, `docs:`, `refactor:`...);
   - primeira linha curta, descrevendo o quê; corpo explicando o porquê, quando não for óbvio;
   - se as mudanças forem de assuntos diferentes, faça um commit por assunto (volte ao passo 3 para cada um);
   - inclua a linha de coautoria (`Co-Authored-By`) definida para a sessão, se houver.

7. **Confirme** com `git log --oneline -3` e `git status --short`. Depois do commit, os notebooks com saídas vão continuar aparecendo como modificados no `git status`: é a diferença entre o arquivo local (com saídas) e o commitado (sem). Isso é normal.

8. **Não faça push**, a não ser que o usuário peça.
