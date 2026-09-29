#!/usr/bin/env python3
"""Remove as saídas dos notebooks que estão no stage do git.

Só a versão do index (a que vai para o commit) é limpa; o arquivo local
continua com as saídas. Isso evita versionar linhas da MIMIC-IV exibidas
nas células, o que o termo de uso da PhysioNet proíbe.

Uso:
    python3 strip_notebook_outputs.py           # limpa os notebooks no stage
    python3 strip_notebook_outputs.py --check   # só verifica (sai com 1 se houver saídas)
"""

import json
import re
import subprocess
import sys


def git(*args, input=None):
    result = subprocess.run(
        ["git", *args], input=input, capture_output=True, check=True
    )
    return result.stdout


def staged_notebooks():
    out = git("diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z", "--", "*.ipynb")
    return [path for path in out.decode().split("\0") if path]


def detect_indent(text):
    # Preserva a indentação original do arquivo (VS Code usa 2, Jupyter usa 1).
    match = re.search(r"^( +)\S", text, re.MULTILINE)
    return len(match.group(1)) if match else 1


def count_outputs(nb):
    return sum(
        len(cell.get("outputs", [])) + (cell.get("execution_count") is not None)
        for cell in nb.get("cells", [])
        if cell.get("cell_type") == "code"
    )


def strip(nb):
    for cell in nb.get("cells", []):
        if cell.get("cell_type") == "code":
            cell["outputs"] = []
            cell["execution_count"] = None
    return nb


def main():
    check_only = "--check" in sys.argv[1:]
    notebooks = staged_notebooks()
    if not notebooks:
        print("Nenhum notebook no stage.")
        return 0

    dirty = []
    for path in notebooks:
        text = git("show", f":{path}").decode()
        nb = json.loads(text)
        if count_outputs(nb) == 0:
            print(f"ok      {path} (sem saídas)")
            continue
        dirty.append(path)
        if check_only:
            print(f"SAÍDAS  {path}")
            continue

        cleaned = json.dumps(strip(nb), indent=detect_indent(text), ensure_ascii=False)
        if text.endswith("\n"):
            cleaned += "\n"
        blob = git("hash-object", "-w", "--stdin", "--path", path, input=cleaned.encode()).decode().strip()
        mode = git("ls-files", "-s", "--", path).decode().split()[0]
        git("update-index", "--cacheinfo", f"{mode},{blob},{path}")
        print(f"limpo   {path} (saídas removidas do stage; arquivo local preservado)")

    if check_only and dirty:
        print(f"\n{len(dirty)} notebook(s) com saídas no stage.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
