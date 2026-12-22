"""
test_matching.py — Harness do golden set do motor de matching.

Uso:
    python UTILITÁRIOS/test_matching.py [golden_set.csv] [threshold]

Sem argumentos roda o golden set padrão contra as referências congeladas em
`test/referencias/`. Esse é o modo normal: o harness não depende de ninguém
achar um export solto no disco (DEC-008).

TRÊS DECISÕES QUE ESTE ARQUIVO CARREGA
  1. Múltiplas referências. Cada caso diz contra qual catálogo ele roda, na
     coluna `referencia`. Um catálogo só é monocultura: o golden set dava
     24/24 medindo Pisos, onde estes defeitos não aparecem, enquanto Portas e
     Janelas errava 16,4% (DEC-010).
  2. Texto de matching COMPOSTO pelo programa (Marca + Interno + Código
     Referência + Descrição), pela mesma função que a GUI usa (DEC-013), não a coluna `Nome Imagem` da planilha. Metade
     dos catálogos tem essa coluna corrompida por fórmula arrastada, e o
     formato .xls não a tem de jeito nenhum.
  3. Portão por `status`. `ativo` = tem de passar. `pendente` = defeito
     conhecido e documentado, contado e exibido, mas FORA do portão. Quando a
     correção entrar, o caso vira `ativo` no mesmo commit. Assim um defeito
     conhecido vive no teste, não só na prosa — e o portão continua honesto.

A coluna `ambiguo` diz se o motor deve avisar que mais de uma linha serve: `sim`, ou
vazia para não. Aviso faltando reprova, e aviso sobrando também (DEC-017).

Chave de verdade: a coluna `Interno`, nunca o índice da linha (DEC-008).

Código de saída: 0 se todos os ATIVOS passam, 1 se algum ativo falha, 2 se o
insumo está errado. Instrumento que não reprova ninguém não roda.
"""

import sys
from collections import Counter
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from matching_engine import MotorMatching, PesosScore  # noqa: E402
from spreadsheet_loader import COLS_MATCHING, carregar_planilha, compor_texto_matching  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
GOLDEN_PADRAO = RAIZ / "test" / "golden_set.csv"
DIR_REFERENCIAS = RAIZ / "test" / "referencias"

COL_IDENTIDADE = "Interno"
SEM_MATCH = "SEM_MATCH"

SUFIXOS_PADRAO = [
    {"detectar": "(A)v2", "reescrever": "(Ambiente)_v2"},
    {"detectar": "(A)",   "reescrever": "(Ambiente)"},
    {"detectar": "(a)",   "reescrever": "(Ambiente)"},
    {"detectar": "v2",    "reescrever": "_v2"},
    {"detectar": "v3",    "reescrever": "_v3"},
    {"detectar": "face 2", "reescrever": "_face2"},
    {"detectar": "face 3", "reescrever": "_face3"},
]


def morrer(mensagem: str) -> None:
    """Aborta com código 2: o problema é do insumo, não do motor."""
    print(f"\n[INSUMO INVÁLIDO] {mensagem}\n", file=sys.stderr)
    sys.exit(2)


def compor(df: pd.DataFrame, caminho: Path) -> list[str]:
    """
    Exige as quatro colunas e devolve o texto de matching que a GUI também usa.

    Não há fallback por adivinhação: coluna faltando aborta e diz quais existem.
    Um harness que escolhe sozinho a coluna troca em silêncio o que está medindo.
    """
    faltando = [c for c in COLS_MATCHING if c not in df.columns]
    if faltando:
        morrer(f"{caminho} não tem a(s) coluna(s) {faltando}.\n"
               f"Colunas encontradas: {list(df.columns)}")
    return compor_texto_matching(df)


def carregar_referencia(nome: str, cache: dict) -> tuple:
    """Carrega e prepara uma referência congelada, com cache por nome."""
    if nome in cache:
        return cache[nome]
    caminho = DIR_REFERENCIAS / nome
    if not caminho.exists():
        morrer(f"referência não encontrada: {caminho}")
    df = carregar_planilha(caminho)
    if COL_IDENTIDADE not in df.columns:
        morrer(f"{caminho} não tem a coluna '{COL_IDENTIDADE}', que é a chave de identidade.")
    ids = df[COL_IDENTIDADE].astype(str).str.strip().tolist()
    if any(v == "" for v in ids):
        morrer(f"{caminho}: a coluna '{COL_IDENTIDADE}' tem valor vazio; ela é a chave.")
    nomes = compor(df, caminho)
    cache[nome] = (nomes, ids, MotorMatching(nomes, SUFIXOS_PADRAO, PesosScore()), len(df))
    return cache[nome]


def main() -> int:
    golden_csv = Path(sys.argv[1]) if len(sys.argv) > 1 else GOLDEN_PADRAO
    threshold = float(sys.argv[2]) if len(sys.argv) > 2 else 70.0

    if not golden_csv.exists():
        morrer(f"golden set não encontrado: {golden_csv}")
    golden = pd.read_csv(golden_csv, encoding="utf-8", sep=",", dtype=str, keep_default_na=False)
    obrigatorias = {"referencia", "arquivo", "id_esperado", "status"}
    faltando = obrigatorias - set(golden.columns)
    if faltando:
        morrer(f"{golden_csv} não tem a(s) coluna(s) {sorted(faltando)}. "
               f"Golden set em formato antigo? Ver DEC-010.")

    if "ambiguo" not in golden.columns:
        golden["ambiguo"] = ""
    estranhos = set(golden["ambiguo"].str.strip()) - {"", "sim"}
    if estranhos:
        morrer(f"{golden_csv}: a coluna 'ambiguo' só aceita 'sim' ou vazio; achei {sorted(estranhos)}.")

    cache: dict = {}
    acertos_ativos = total_ativos = 0
    falhas_ativos, pendentes_falhando, pendentes_passando = [], [], []

    for _, linha in golden.iterrows():
        nomes, ids, motor, n_linhas = carregar_referencia(str(linha["referencia"]).strip(), cache)
        arquivo = str(linha["arquivo"])
        esperado = str(linha["id_esperado"]).strip()
        status = str(linha["status"]).strip().lower()

        res = motor.buscar(arquivo, threshold)
        obtido = ids[res.indice] if res.indice is not None else SEM_MATCH
        passou = obtido == esperado and res.ambiguo == (linha["ambiguo"].strip() == "sim")
        caso = (arquivo, esperado, obtido, res, str(linha.get("estrato", "")),
                str(linha.get("observacao", "")), nomes)

        if status == "pendente":
            (pendentes_passando if passou else pendentes_falhando).append(caso)
        else:
            total_ativos += 1
            if passou:
                acertos_ativos += 1
            else:
                falhas_ativos.append(caso)

    pct = 100.0 * acertos_ativos / total_ativos if total_ativos else 0.0
    print()
    print("=" * 76)
    print(f"GOLDEN SET · ATIVOS {acertos_ativos}/{total_ativos} ({pct:.1f}%)   threshold={threshold}")
    print(f"             PENDENTES {len(pendentes_falhando)} falhando (esperado), "
          f"{len(pendentes_passando)} ja passando")
    for nome, (_, _, _, n) in sorted(cache.items()):
        print(f"  referencia: {nome:<20} {n:>4} linhas")
    print(f"  coluna de matching: composta de {' + '.join(COLS_MATCHING)}")
    print("=" * 76)

    if falhas_ativos:
        print("\nFALHAS EM CASOS ATIVOS — isto e regressao:\n")
        for arquivo, esperado, obtido, res, estrato, obs, nomes in falhas_ativos:
            print(f"  x [{estrato}] {arquivo[:64]}")
            print(f"      esperado : {esperado}")
            print(f"      obtido   : {obtido}  (score={res.score} via {res.metodo}"
                  f"{', codigo ' + repr(res.codigo_casado) if res.codigo_casado else ''})")
            print(f"      ambiguo  : {'sim' if res.ambiguo else 'nao'}")
            if res.indice is not None:
                print(f"      linha    : {nomes[res.indice][:62]}")
            print(f"      nota     : {obs}\n")

    if pendentes_passando:
        print("\nPENDENTES QUE JA PASSAM — a correcao chegou; promova a 'ativo':\n")
        for arquivo, esperado, _, _, estrato, _, _ in pendentes_passando:
            print(f"  + [{estrato}] {arquivo[:64]}  -> esperado {esperado}")
        print()

    if falhas_ativos:
        return 1

    print("OK — todos os casos ATIVOS passaram.")
    if pendentes_falhando:
        print(f"\n{len(pendentes_falhando)} defeitos conhecidos seguem abertos "
              f"(status 'pendente'), por estrato:")
        for estrato, n in sorted(Counter(c[4] for c in pendentes_falhando).items()):
            print(f"    {estrato:<26} {n:>3}")
        print("  Eles NAO reprovam o portao de proposito — estao documentados em")
        print("  meta/DECISIONS.md. Verde aqui significa 'nao regrediu', nao 'esta certo'.")
    print("\nO que o harness nunca olha: se a linha casada e o produto certo aos")
    print("olhos de quem vende, a GUI, e as pastas reais. Ver meta/STATUS.md.\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
