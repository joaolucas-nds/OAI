"""
inventario_golden.py — classifica TODA imagem e escreve um CSV para curadoria.

Sucessor da sonda: a sonda contou, este aqui NOMEIA cada arquivo e diz em que
estrato ele cai. A saída não é um golden set — é a matéria-prima de onde um
humano escolhe os casos. Nada aqui decide o que entra no teste.

NÃO escreve dentro do repositório. NÃO renomeia, copia ou move imagem.

Uso (a partir da raiz do repositório):
    python "UTILITÁRIOS\\inventario_golden.py" "..\\prod-imagens" ".." "..\\260918-inventario.csv"

    arg1  pasta raiz das imagens (1 nível de subpastas)
    arg2  pasta com os CSVs das planilhas
    arg3  caminho do CSV de saída
"""

from __future__ import annotations

import csv
import re
import sys
from collections import Counter
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from matching_engine import (  # noqa: E402
    MotorMatching,
    PesosScore,
    extrair_codigos,
    separar_sufixos,
)
from spreadsheet_loader import carregar_planilha  # noqa: E402

EXTENSOES = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp", ".tif", ".tiff"}
THRESHOLD = 70.0

SUFIXOS = [
    {"detectar": "(A)v2", "reescrever": "(Ambiente)_v2"},
    {"detectar": "(A)", "reescrever": "(Ambiente)"},
    {"detectar": "(a)", "reescrever": "(Ambiente)"},
    {"detectar": "v2", "reescrever": "_v2"},
    {"detectar": "v3", "reescrever": "_v3"},
    {"detectar": "face 2", "reescrever": "_face2"},
    {"detectar": "face 3", "reescrever": "_face3"},
]

# Um "código" que na verdade é medida com unidade colada: 80X80CM, 10X90CM,
# 160MM, 2,5L. A REGEX_MEDIDA do motor exige fronteira logo após os dígitos,
# então a unidade grudada faz a medida escapar e virar âncora de código.
# Este padrão é do INVENTÁRIO, não do motor — serve para rotular, não corrigir.
PADRAO_MEDIDA_COLADA = re.compile(
    r"^\d{1,4}(?:,\d+)?(?:X\d{1,4}(?:,\d+)?)?(MM|CM|M|MT|L|ML|KG|G|W|V|PC)$",
    re.IGNORECASE,
)


def compor(df: pd.DataFrame) -> list[str]:
    """Texto de matching montado a partir das colunas cruas, não da gerada."""
    cols = [c for c in ("Marca", "Interno", "Código Referência", "Descrição") if c in df.columns]
    return df.apply(lambda r: " - ".join(r[c].strip() for c in cols if r[c].strip()), axis=1).tolist()


def melhor_planilha(arquivos: list[Path], planilhas: dict) -> tuple[str, pd.DataFrame]:
    """
    Escolhe a planilha da pasta pelo número de matches.

    RESSALVA registrada na saída: quando todas as contagens são baixas, "a maior"
    não quer dizer "a certa" — um único acerto acidental vence um zero legítimo.
    Por isso o CSV carrega a contagem, e não só o nome escolhido.
    """
    placar = []
    for nome, df in planilhas.items():
        motor = MotorMatching(compor(df), SUFIXOS, PesosScore())
        n = sum(1 for a in arquivos if motor.buscar(a.name, THRESHOLD).indice is not None)
        placar.append((n, nome, df))
    placar.sort(reverse=True, key=lambda x: x[0])
    n, nome, df = placar[0]
    return f"{nome}|{n}/{len(arquivos)}", df


def classificar(nome_arquivo: str, res, codigos: list[str], sufixo: str) -> str:
    """Rotula o caso. Um arquivo pode servir a mais de um propósito; ganha o mais raro."""
    medidas_vazando = [c for c in codigos if PADRAO_MEDIDA_COLADA.match(c)]
    if medidas_vazando:
        return "E_medida_vazando"
    if not codigos:
        return "D_sem_codigo_extraivel"
    if res.metodo == "código_ausente":
        return "B_codigo_ausente"
    if res.indice is None:
        return "C_nenhum"
    if res.ambiguo:
        return "G_ambiguo"
    if sufixo:
        return "F_com_sufixo"
    if res.metodo == "fuzzy":
        return "H_fuzzy"
    return "A_codigo_100" if res.score >= 100 else "I_codigo_parcial"


def main() -> int:
    if len(sys.argv) < 4:
        print(__doc__)
        return 2
    raiz, dir_csv, saida = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    if not raiz.is_dir():
        print(f"[ERRO] pasta não encontrada: {raiz}")
        return 2

    planilhas = {}
    for csv_path in sorted(dir_csv.glob("*.csv")):
        try:
            planilhas[csv_path.name] = carregar_planilha(csv_path)
        except Exception as e:
            print(f"[aviso] ignorando {csv_path.name}: {e}")
    if not planilhas:
        print(f"[ERRO] nenhum .csv legível em {dir_csv}")
        return 2

    linhas, vazias = [], []
    for pasta in sorted(d for d in raiz.iterdir() if d.is_dir()):
        arquivos = sorted(f for f in pasta.iterdir()
                          if f.is_file() and f.suffix.lower() in EXTENSOES)
        if not arquivos:
            # A sonda anterior PULAVA pastas vazias em silêncio e duas sumiram
            # do relatório sem explicação. Pasta vazia é informação.
            vazias.append(pasta.name)
            continue

        rotulo, df = melhor_planilha(arquivos, planilhas)
        nomes = compor(df)
        ids = df["Interno"].astype(str).str.strip().tolist()
        motor = MotorMatching(nomes, SUFIXOS, PesosScore())

        for a in arquivos:
            base, sufixo = separar_sufixos(a.stem, SUFIXOS)
            codigos = extrair_codigos(base)
            res = motor.buscar(a.name, THRESHOLD)
            linhas.append({
                "pasta": pasta.name,
                "arquivo": a.name,
                "planilha_escolhida": rotulo,
                "campos": base.count(" - ") + 1,
                "sufixo": sufixo,
                "codigos_extraidos": " ".join(codigos),
                "metodo": res.metodo,
                "score": res.score,
                "ambiguo": int(bool(res.ambiguo)),
                "interno_obtido": ids[res.indice] if res.indice is not None else "SEM_MATCH",
                "linha_casada": nomes[res.indice][:90] if res.indice is not None else "",
                "estrato": classificar(a.name, res, codigos, sufixo),
            })

    with open(saida, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0].keys()))
        w.writeheader()
        w.writerows(linhas)

    print(f"{len(linhas)} imagens classificadas -> {saida.resolve()}")
    if vazias:
        print(f"PASTAS VAZIAS (nenhuma imagem reconhecida): {', '.join(vazias)}")
    print("\nestratos encontrados:")
    for estrato, n in sorted(Counter(l["estrato"] for l in linhas).items()):
        print(f"  {estrato:<24} {n:>4}")
    print("\npor pasta:")
    for pasta, n in sorted(Counter(l["pasta"] for l in linhas).items()):
        print(f"  {pasta:<32} {n:>4}")
    print("\n> Este CSV é matéria-prima, NAO um golden set. Quem escolhe os casos")
    print("> e confere se a linha casada e o produto certo e um humano.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
