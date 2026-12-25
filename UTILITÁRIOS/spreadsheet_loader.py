"""
spreadsheet_loader.py — Carga da planilha (CSV/XLSX/XLS) como TEXTO.

Ponto ÚNICO de leitura, usado pela GUI (`main.py`) e pelo harness
(`test_matching.py`). Existe por causa do FIX-005: a leitura estava escrita
duas vezes, e as duas cópias comiam o zero à esquerda da mesma forma.

Não importa PySide6 nem nada da GUI — pode ser testado isoladamente.
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path

import chardet
import pandas as pd

# Separadores candidatos, na ordem em que são contados na primeira linha.
SEPARADORES = (";", ",")

# Colunas do texto de matching, na ordem em que o motor lê os campos (DEC-012):
# a marca vem primeiro e a descrição por último.
COLS_MATCHING = ("Marca", "Interno", "Código Referência", "Descrição")
# Sem estas três o motor não acha o código no lugar. O Interno só ajuda: os nomes
# de arquivo de 3 campos não o trazem.
COLS_OBRIGATORIAS = ("Marca", "Código Referência", "Descrição")
# O .xls exportado do sistema da loja chama o Interno de "Código" (DEC-019).
OUTRO_NOME = {"Interno": "Código"}

# Primeiros bytes do Excel antigo (.xls). Vale o conteúdo: há .xlsx salvo como .xls.
ASSINATURA_XLS = bytes.fromhex("D0CF11E0A1B11AE1")


def detectar_encoding(caminho: str | Path) -> str:
    """
    Detecta o encoding do arquivo com chardet; cai em `utf-8-sig` se falhar.

    O fallback é `utf-8-sig` e não `utf-8` porque a origem real dos dados é
    export do Google Sheets, que grava BOM. Sem o BOM tratado, a primeira
    coluna vira `ï»¿Código Referência` (armadilha 7 do CONTEXT).
    """
    try:
        with open(caminho, "rb") as f:
            bruto = f.read(32768)
        enc = chardet.detect(bruto).get("encoding") or "utf-8-sig"
        if enc.lower() in ("utf-8-sig", "utf-8-bom"):
            return "utf-8-sig"
        return enc
    except Exception:
        return "utf-8-sig"


def detectar_separador(caminho: str | Path, encoding: str) -> str:
    """
    Escolhe o separador contando ocorrências na PRIMEIRA linha do arquivo.

    Heurística deliberada, em vez do sniffer do pandas (`sep=None`): é
    determinística e falha de forma previsível. O sniffer acerta mais em
    arquivos estranhos, mas erra em silêncio — e aqui um separador errado
    produz uma planilha de uma coluna só, que o resto do programa aceita
    sem reclamar.
    """
    try:
        with open(caminho, encoding=encoding, errors="replace") as f:
            primeira = f.readline()
    except Exception:
        return ","
    return max(SEPARADORES, key=primeira.count)


def escolher_leitor(caminho: str) -> str:
    """
    Devolve o leitor do pandas para o Excel: `xlrd` só lê .xls, `openpyxl` só lê .xlsx.

    O import fica aqui dentro para que CSV e .xlsx funcionem sem o xlrd, e escrito por
    extenso para o PyInstaller enxergá-lo: o pandas o importa por nome, em tempo de execução.
    """
    with open(caminho, "rb") as f:
        if f.read(len(ASSINATURA_XLS)) != ASSINATURA_XLS:
            return "openpyxl"
    try:
        import xlrd  # noqa: F401
    except ImportError as e:
        raise RuntimeError(
            "Para abrir planilha .xls falta a biblioteca xlrd.\n"
            "Instale com:  python -m pip install xlrd"
        ) from e
    return "xlrd"


def carregar_planilha(caminho: str | Path) -> pd.DataFrame:
    """
    Lê CSV, XLSX ou XLS SEMPRE como texto e devolve o DataFrame com colunas limpas.

    Os dois argumentos que importam (FIX-005):

    - `dtype=str` impede o pandas de inferir `int64` numa coluna cujos valores
      são todos numéricos. Sem ele, `00611` vira `611` ANTES de qualquer
      `str()` do nosso código — o que come o zero no nome do arquivo E mata o
      match por código (`611` tem 3 caracteres e nem casa com a REGEX_CODIGO,
      então a linha fica sem código nenhum e o produto é ignorado).
    - `keep_default_na=False` faz célula vazia virar `""` em vez de `NaN`.
      Sem ele, `str(NaN)` põe o literal `nan` dentro do nome do arquivo.

    Planilha é texto. Qualquer coluna aqui pode ser um identificador, e
    identificador com inferência de tipo é dano silencioso.
    """
    caminho = str(caminho)

    if caminho.lower().endswith(".csv"):
        enc = detectar_encoding(caminho)
        df = pd.read_csv(
            caminho,
            encoding=enc,
            sep=detectar_separador(caminho, enc),
            dtype=str,
            keep_default_na=False,
            on_bad_lines="skip",
            low_memory=False,
        )
    else:
        df = pd.read_excel(
            caminho,
            engine=escolher_leitor(caminho),
            dtype=str,
            keep_default_na=False,
        )

    # Nome de coluna com espaço nas pontas quebra a seleção nos combos da GUI.
    df.columns = [str(c).strip() for c in df.columns]
    return df


def coluna_como_texto(df: pd.DataFrame, coluna: str) -> list[str]:
    """
    Devolve a coluna como lista de strings, pronta para o motor de matching.

    O `fillna("")` continua aqui como cinto de segurança: `keep_default_na`
    cobre a carga, mas um DataFrame montado por outro caminho (teste, futura
    origem de dados) pode chegar com NaN.
    """
    return df[coluna].fillna("").astype(str).tolist()


def pode_compor(df: pd.DataFrame) -> bool:
    """True se a planilha tem as colunas mínimas para montar o texto de matching."""
    return all(c in df.columns for c in COLS_OBRIGATORIAS)


def compor_texto_matching(df: pd.DataFrame) -> list[str]:
    """
    Monta 'MARCA - INTERNO - CÓDIGO - DESCRIÇÃO' a partir das colunas cruas, uma por linha.

    Ponto ÚNICO, usado pela GUI, pelo harness e pelos scripts de medição: o teste só
    vale para a tela se os dois montarem o mesmo texto (DEC-013). Substitui a coluna
    `Nome Imagem`, que uma fórmula arrastada corrompe sem avisar. Célula vazia é
    pulada, para não criar campo vazio no meio.
    """
    nomes = [c if c in df.columns else OUTRO_NOME.get(c) for c in COLS_MATCHING]
    colunas = [coluna_como_texto(df, c) for c in nomes if c in df.columns]
    return [" - ".join(v.strip() for v in linha if v.strip()) for linha in zip(*colunas)]


def diagnosticar_coluna(df: pd.DataFrame, coluna: str) -> tuple[str, str]:
    """
    Mede se uma coluna no formato 'MARCA - CÓDIGO - DESCRIÇÃO' está íntegra.

    O critério não é opinião: se a MESMA cauda de descrição se repete na maioria
    das linhas, a coluna foi gerada por fórmula de planilha arrastada errado e
    todas as linhas afirmam ser o mesmo produto. No matching, o código ainda funciona
    (o prefixo fica intacto) e o fuzzy vira ruído; como NOVO NOME, todo arquivo
    recebe a descrição errada. Menos de 3 repetições não provam nada.
    """
    if coluna not in df.columns:
        return "AUSENTE", "coluna não existe nesta planilha"
    caudas = [v.split(" - ")[-1].strip() if v.count(" - ") >= 2 else "" for v in df[coluna]]
    c = Counter(x for x in caudas if x)
    if not c:
        return "VAZIA", "nenhuma cauda de descrição encontrada"
    topo, n = c.most_common(1)[0]
    frac = n / len(df)
    if frac >= 0.5 and n >= 3:
        return "CORROMPIDA", f"{n}/{len(df)} linhas terminam em {topo[:40]!r}"
    if frac >= 0.10:
        return "SUSPEITA", f"{n}/{len(df)} linhas repetem {topo[:40]!r}"
    return "OK", f"{len(c)} descrições distintas em {len(df)} linhas"
