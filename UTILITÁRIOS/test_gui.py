"""
test_gui.py — Teste da ligação entre a janela e o motor, sem monitor.

Uso:
    python UTILITÁRIOS/test_gui.py

O golden set (`test_matching.py`) cobre o motor e o texto montado. Este cobre o que só
existe na janela: opção padrão, configuração salva, aviso de coluna corrompida e o nome
final. Roda numa pasta temporária, com `config.json` próprio: não toca nas preferências
nem nos arquivos de ninguém, e não executa renomear, copiar nem mover.

Código de saída: 0 se tudo passa, 1 se algo falha. O que ele NÃO olha: como a janela
aparece no monitor, e as ações sobre arquivos.
"""

import json
import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

import main as app_main  # noqa: E402
from PySide6.QtWidgets import QApplication, QMessageBox, QTableWidget  # noqa: E402

ARQUIVOS = [
    "HB - 18500 - 5149 - PORTA POSTIGO 85X215X60 ALUM DIR BRANCA (A).webp",
    "DR MADEIRAS - 191 - PORTA MADEIRA LISA COMPENSADO 60.webp",
    "BRASIL - 12569 - PORTAL TAUARI 15.webp",
    "ULLIAN - 1637.2 - PORTA MISTA 1637.2.webp",   # não cadastrado
]
falhas = []


def conferir(nome: str, obtido, esperado) -> None:
    """Compara, imprime e acumula a falha, para o relatório sair inteiro."""
    ok = obtido == esperado
    print(f"  {'ok' if ok else 'X '} {nome}")
    if not ok:
        print(f"       esperado: {esperado!r}\n       obtido:   {obtido!r}")
        falhas.append(nome)


def escanear(app, janela) -> dict:
    """Escaneia e devolve {nome original: novo nome}; vazio se a varredura não começou."""
    janela.thread_varredura = None
    janela._escanear()
    if janela.thread_varredura is None:
        return {}
    janela.thread_varredura.wait()
    app.processEvents()
    tabela = janela.aba_correspondencias.findChildren(QTableWidget)[0]
    return {
        tabela.item(r, 1).text(): tabela.item(r, app_main.IDX_NOVO_NOME).text()
        for r in range(tabela.rowCount())
    }


def main() -> int:
    app = QApplication([])
    avisos, perguntas = [], []
    resposta = {"valor": QMessageBox.No}
    QMessageBox.warning = lambda *a: avisos.append(a[2])
    QMessageBox.critical = lambda *a: avisos.append(a[2])

    def perguntar(*a):
        perguntas.append(a[2])
        return resposta["valor"]
    QMessageBox.question = perguntar

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        tmp = Path(tmp)
        app_main.CONFIG_FILE = tmp / "config.json"
        pasta = tmp / "imagens"
        pasta.mkdir()
        for nome in ARQUIVOS:
            (pasta / nome).touch()

        # Portas com uma `Nome Imagem` corrompida como a real: prefixo certo, cauda única.
        df = app_main.carregar_planilha(RAIZ / "test" / "referencias" / "portas.csv")
        df["Nome Imagem"] = app_main.compor_texto_matching(df.assign(Descrição="PORTA COMPENSADO 60"))
        planilha = tmp / "portas.csv"
        df.to_csv(planilha, index=False, encoding="utf-8")

        def abrir():
            j = app_main.JanelaPrincipal()
            j.cfg["ultima_pasta"] = str(pasta)
            return j

        print("\nAutomático é o padrão, e o nome final sai montado")
        j = abrir()
        j._carregar_planilha(str(planilha))
        conferir("opção padrão", j.cb_col_matching.currentText(), app_main.COL_AUTOMATICA)
        conferir("nomes finais (barra vira espaço, código curto, sem código)", escanear(app, j), {
            ARQUIVOS[0]: "HB - 18500 - 5149 - PORTA POSTIGO 85X215X60 ALUM DIR BRANCA (Ambiente).webp",
            ARQUIVOS[1]: "DR MADEIRAS - 01560 - 191 - PORTA MADEIRA LISA COMPENSADO 60.webp",
            ARQUIVOS[2]: "BRASIL - 12569 - PORTAL TAUARI 15.webp",
        })
        conferir("não cadastrado vai para a outra aba",
                 "CÓDIGO NÃO CADASTRADO (1)" in j.aba_sem_match.lista.toPlainText(), True)
        conferir("texto montado não dispara aviso", perguntas, [])

        print("\nColuna do novo nome corrompida")
        j.cb_col_novo_nome.setCurrentText("Nome Imagem")
        conferir("«Não» impede a varredura", escanear(app, j), {})
        conferir("o aviso cita a coluna e a descrição repetida",
                 all(x in perguntas[-1] for x in ("Nome Imagem", "PORTA COMPENSADO 60")), True)
        conferir("escolha recusada não fica salva",
                 json.loads(app_main.CONFIG_FILE.read_text(encoding="utf-8"))["col_novo_nome"], "")
        resposta["valor"] = QMessageBox.Yes
        conferir("«Sim» escaneia", len(escanear(app, j)), 3)
        resposta["valor"] = QMessageBox.No
        j.cb_col_novo_nome.setCurrentText("(nenhuma)")
        j.cb_col_matching.setCurrentText("Nome Imagem")
        conferir("também avisa quando o nome sai da coluna de matching", escanear(app, j), {})
        n = len(perguntas)
        j.cb_col_novo_nome.setCurrentText("Descrição")
        conferir("coluna íntegra escaneia", len(escanear(app, j)), 3)
        conferir("e não dispara aviso", len(perguntas), n)

        print("\nEscolha manual e planilha sem as colunas")
        j.cb_col_matching.setCurrentText("Código Referência")
        escanear(app, j)
        reaberta = abrir()   # a referência segura a janela viva até a leitura
        conferir("coluna manual volta ao reabrir",
                 reaberta.cb_col_matching.currentText(), "Código Referência")
        outra = tmp / "outra.csv"
        outra.write_text("Codigo,Nome\n1234,ABC\n", encoding="utf-8")
        j._carregar_planilha(str(outra))
        conferir("sem as colunas, o automático não aparece",
                 j.cb_col_matching.findText(app_main.COL_AUTOMATICA), -1)
        escanear(app, j)
        conferir("e o programa pede a coluna", avisos, ["Selecione a coluna de matching."])

    print(f"\n{'OK — tudo passou.' if not falhas else f'{len(falhas)} FALHA(S): ' + ', '.join(falhas)}\n")
    return 1 if falhas else 0


if __name__ == "__main__":
    codigo = main()
    sys.stdout.flush()
    os._exit(codigo)   # pula a destruição do Qt, que às vezes troca o código de saída
