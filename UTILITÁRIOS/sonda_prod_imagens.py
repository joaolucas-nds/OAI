"""
sonda_prod_imagens.py — INVENTÁRIO. Conta e imprime; não decide, não altera nada.

Roda contra a pasta real de imagens e as planilhas do dono, e responde três
perguntas que a raia de planejamento não consegue medir sozinha:

  1. Como os arquivos estão nomeados de verdade (quantos campos, quantos têm
     código extraível, quantos são só descrição).
  2. Qual planilha corresponde a qual pasta — descoberto por medição, não por
     palpite a partir do nome da pasta.
  3. O que o motor v2 faz com cada arquivo hoje: método, score, e onde ele erra.

NÃO escreve nada dentro do repositório. NÃO renomeia, copia ou move arquivo.
A única escrita é o relatório .txt, na pasta-pai, no caminho que você passar.

Uso (a partir da raiz do repositório):
    python UTILITÁRIOS/sonda_prod_imagens.py "..\\prod-imagens" ".." "..\\260907-sonda.txt"

    arg1  pasta raiz das imagens (varre subpastas de 1 nível)
    arg2  pasta onde estão os CSVs das planilhas
    arg3  caminho do relatório de saída
"""

from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from matching_engine import MotorMatching, PesosScore, extrair_codigos, separar_sufixos  # noqa: E402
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

saida: list[str] = []


def p(linha: str = "") -> None:
    """Imprime na tela e guarda para o relatório."""
    print(linha)
    saida.append(linha)


# ── Diagnóstico das planilhas ────────────────────────────────────────────────

def diagnosticar_coluna(df: pd.DataFrame, coluna: str) -> tuple[str, str]:
    """
    Mede se uma coluna serve como texto de matching.

    O critério não é opinião: se a MESMA cauda de descrição se repete na maioria
    das linhas, a coluna foi gerada por fórmula de planilha arrastada errado e
    todas as linhas afirmam ser o mesmo produto. Match por código ainda funciona
    (o prefixo fica intacto), mas o fuzzy vira ruído.
    """
    if coluna not in df.columns:
        return "AUSENTE", "coluna não existe nesta planilha"
    caudas = [v.split(" - ")[-1].strip() if v.count(" - ") >= 2 else "" for v in df[coluna]]
    c = Counter(x for x in caudas if x)
    if not c:
        return "VAZIA", "nenhuma cauda de descrição encontrada"
    topo, n = c.most_common(1)[0]
    frac = n / len(df)
    if frac >= 0.5:
        return "CORROMPIDA", f"{n}/{len(df)} linhas terminam em {topo[:40]!r}"
    if frac >= 0.10:
        return "SUSPEITA", f"{n}/{len(df)} linhas repetem {topo[:40]!r}"
    return "OK", f"{len(c)} descrições distintas em {len(df)} linhas"


def compor(df: pd.DataFrame) -> list[str]:
    """Texto de matching montado PELO PROGRAMA, a partir das colunas cruas."""
    cols = [c for c in ("Marca", "Interno", "Código Referência", "Descrição") if c in df.columns]
    return df.apply(lambda r: " - ".join(r[c].strip() for c in cols if r[c].strip()), axis=1).tolist()


# ── Inventário dos nomes de arquivo ──────────────────────────────────────────

def perfilar_nomes(arquivos: list[Path]) -> dict:
    """Classifica os nomes SEM olhar planilha nenhuma."""
    campos, com_codigo, com_sufixo, sem_codigo = Counter(), 0, 0, []
    for a in arquivos:
        base, sufixo = separar_sufixos(a.stem, SUFIXOS)
        campos[base.count(" - ") + 1] += 1
        if extrair_codigos(base):
            com_codigo += 1
        else:
            sem_codigo.append(a.name)
        if sufixo:
            com_sufixo += 1
    return {
        "campos": dict(sorted(campos.items())),
        "com_codigo": com_codigo,
        "sem_codigo": sem_codigo,
        "com_sufixo": com_sufixo,
    }


def medir(arquivos: list[Path], nomes: list[str], ids: list[str]) -> dict:
    """Roda o motor e conta métodos e faixas de score. Não julga acerto."""
    motor = MotorMatching(nomes, SUFIXOS, PesosScore())
    metodos, faixas, casados = Counter(), Counter(), []
    for a in arquivos:
        r = motor.buscar(a.name, THRESHOLD)
        metodos[r.metodo] += 1
        if r.indice is not None:
            faixas["100" if r.score >= 100 else ("85-99" if r.score >= 85 else "70-84")] += 1
            casados.append((a.name, ids[r.indice], nomes[r.indice], r.score, r.metodo, r.ambiguo))
    return {"metodos": dict(metodos), "faixas": dict(faixas), "casados": casados,
            "ambiguos": sum(1 for c in casados if c[5])}


def main() -> int:
    if len(sys.argv) < 4:
        print(__doc__)
        return 2
    raiz, dir_csv, relatorio = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    if not raiz.is_dir():
        print(f"[ERRO] pasta de imagens não encontrada: {raiz}")
        return 2

    planilhas = sorted(x for x in dir_csv.glob("*.csv") if x.is_file())
    if not planilhas:
        print(f"[ERRO] nenhum .csv em {dir_csv}")
        return 2

    p("=" * 78)
    p("SONDA — inventário de prod-imagens x planilhas")
    p(f"  imagens  : {raiz.resolve()}")
    p(f"  planilhas: {dir_csv.resolve()}  ({len(planilhas)} arquivos)")
    p(f"  threshold: {THRESHOLD}")
    p("> Esta sonda CONTA e IMPRIME. Decidir é humano.")
    p("=" * 78)

    # ── Parte 1: saúde das planilhas ────────────────────────────────────────
    p("\n## 1. SAÚDE DA COLUNA DE MATCHING (por planilha)\n")
    dados = {}
    p(f"  {'planilha':<40} {'linhas':>6}  {'Nome Imagem':<12} detalhe")
    for csv in planilhas:
        try:
            df = carregar_planilha(csv)
        except Exception as e:
            p(f"  {csv.name:<40} [ERRO ao ler: {e}]")
            continue
        estado, detalhe = diagnosticar_coluna(df, "Nome Imagem")
        dados[csv.name] = df
        p(f"  {csv.name[:40]:<40} {len(df):>6}  {estado:<12} {detalhe}")
    p("\n  CORROMPIDA = fórmula da planilha arrastada errado; toda linha afirma o")
    p("  mesmo produto. Match por CÓDIGO ainda funciona (o prefixo está intacto);")
    p("  o FUZZY vira ruído — e fuzzy é justamente o caminho dos arquivos sem código.")

    # ── Parte 2: perfil dos nomes de arquivo ────────────────────────────────
    p("\n\n## 2. COMO OS ARQUIVOS ESTÃO NOMEADOS (nenhuma planilha envolvida)\n")
    pastas = [d for d in sorted(raiz.iterdir()) if d.is_dir()]
    soltos = [f for f in sorted(raiz.iterdir()) if f.is_file() and f.suffix.lower() in EXTENSOES]
    if soltos:
        pastas.insert(0, raiz)
    inventario = {}
    for pasta in pastas:
        arquivos = sorted(f for f in pasta.iterdir()
                          if f.is_file() and f.suffix.lower() in EXTENSOES)
        if not arquivos:
            continue
        inventario[pasta] = arquivos
        perfil = perfilar_nomes(arquivos)
        p(f"  [{pasta.name}]  {len(arquivos)} imagens")
        p(f"     campos no nome (separados por ' - '): {perfil['campos']}")
        p(f"     com código extraível: {perfil['com_codigo']}/{len(arquivos)}"
          f"   ·   com sufixo: {perfil['com_sufixo']}")
        for amostra in [a.name for a in arquivos[:3]]:
            p(f"       ex: {amostra}")
        if perfil["sem_codigo"]:
            p(f"     SEM CÓDIGO ({len(perfil['sem_codigo'])}) — só o fuzzy alcança estes:")
            for s in perfil["sem_codigo"][:5]:
                p(f"       - {s}")
            if len(perfil["sem_codigo"]) > 5:
                p(f"       ... e mais {len(perfil['sem_codigo']) - 5}")
        p("")

    # ── Parte 3: qual planilha pertence a qual pasta ────────────────────────
    p("\n## 3. PAREAMENTO PASTA x PLANILHA (descoberto medindo, não pelo nome)\n")
    p("  Para cada par, quantos arquivos casam. Duas colunas de matching:")
    p("  'NomeImg' = a coluna da planilha; 'Composta' = montada pelo programa a")
    p("  partir de Marca + Interno + Código Referência + Descrição.\n")
    melhores = {}
    for pasta, arquivos in inventario.items():
        p(f"  [{pasta.name}]  {len(arquivos)} imagens")
        linhas = []
        for nome_csv, df in dados.items():
            ids = df["Interno"].astype(str).str.strip().tolist() if "Interno" in df.columns else [""] * len(df)
            r_ni = medir(arquivos, df["Nome Imagem"].tolist(), ids) if "Nome Imagem" in df.columns else None
            r_co = medir(arquivos, compor(df), ids)
            n_ni = len(r_ni["casados"]) if r_ni else -1
            n_co = len(r_co["casados"])
            linhas.append((max(n_ni, n_co), nome_csv, n_ni, n_co, r_co))
        linhas.sort(reverse=True, key=lambda x: x[0])
        for _, nome_csv, n_ni, n_co, _ in linhas[:3]:
            ni = "n/d" if n_ni < 0 else f"{n_ni}"
            p(f"     {nome_csv[:44]:<44} NomeImg {ni:>4}   Composta {n_co:>4}")
        melhores[pasta] = linhas[0]
        p("")

    # ── Parte 4: o que o motor faz na melhor combinação ─────────────────────
    p("\n## 4. O QUE O MOTOR FAZ, na melhor planilha de cada pasta (coluna Composta)\n")
    for pasta, (_, nome_csv, _, _, res) in melhores.items():
        arquivos = inventario[pasta]
        p(f"  [{pasta.name}] contra {nome_csv}")
        p(f"     métodos : {res['metodos']}")
        p(f"     faixas  : {res['faixas']}   ·   ambíguos: {res['ambiguos']}")
        fracos = sorted((c for c in res["casados"] if c[3] < 90), key=lambda c: c[3])[:6]
        if fracos:
            p("     casos de score BAIXO — são os que precisam de conferência humana:")
            for nome, interno, linha, score, metodo, amb in fracos:
                p(f"       {score:>5} {metodo:<14} {nome[:44]}")
                p(f"             -> Interno {interno}  {linha[:56]}")
        p("")

    p("\n" + "=" * 78)
    p("O QUE ESTA SONDA NÃO OLHOU")
    p("  - Se a linha casada é o produto CERTO aos olhos de quem vende. Ela mede")
    p("    método e score, não acerto — só um humano abrindo a imagem decide isso.")
    p("  - Imagens em subpastas de 2+ níveis (varre só 1 nível).")
    p("  - Qualquer coisa fora das extensões " + ", ".join(sorted(EXTENSOES)))
    p("=" * 78)

    relatorio.write_text("\n".join(saida), encoding="utf-8")
    print(f"\n[relatório gravado em {relatorio.resolve()}]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
