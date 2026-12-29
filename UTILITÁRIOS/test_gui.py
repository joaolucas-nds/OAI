"""
test_gui.py — Teste da ligação entre a janela e o motor, sem monitor.

Uso:
    python UTILITÁRIOS/test_gui.py

O golden set (`test_matching.py`) cobre o motor e o texto montado. Este cobre o que só
existe na janela: opção padrão, configuração salva, aviso de coluna corrompida, o nome
final e a ligação entre linha da tabela e arquivo. Roda numa pasta temporária, com `config.json` próprio: não toca nas preferências
nem nos arquivos de ninguém, e não executa renomear, copiar nem mover.

Código de saída: 0 se tudo passa, 1 se algo falha. O que ele NÃO olha: como a janela
aparece no monitor, e as ações sobre arquivos.
"""

import json
import os
import sys
import tempfile
import time
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

import main as app_main  # noqa: E402
from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtGui import QCloseEvent  # noqa: E402
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox  # noqa: E402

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
    tabela = janela.aba_correspondencias.tabela
    return {
        tabela.item(r, 1).text(): tabela.item(r, app_main.IDX_NOVO_NOME).text()
        for r in range(tabela.rowCount())
    }


def main() -> int:
    app = QApplication([])
    avisos, perguntas, infos = [], [], []
    resposta = {"valor": QMessageBox.No}
    QMessageBox.warning = lambda *a: avisos.append(a[2])
    QMessageBox.critical = lambda *a: avisos.append(a[2])
    QMessageBox.information = lambda *a: infos.append(a[2])

    def perguntar(*a):
        perguntas.append(a[2])
        return resposta["valor"]
    QMessageBox.question = perguntar
    app_main.DialogConfirmacao.exec = lambda _s: QDialog.Rejected   # nenhuma ação roda aqui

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
        # Coluna boa no geral, com uma linha sem descrição, como em Pisos; e um produto
        # sem descrição em lugar nenhum.
        curada = app_main.compor_texto_matching(df.assign(Descrição="CURADA " + df["Descrição"]))
        df["Curada"] = curada
        df.loc[df["Interno"] == "18500", "Curada"] = "HB - 18500 - 5149 - "
        df.loc[df["Interno"] == "12569", ["Curada", "Descrição"]] = ""
        sem_desc = tmp / "sem_descricao.csv"
        df.to_csv(sem_desc, index=False, encoding="utf-8")
        df.loc[df["Interno"] == "12569", "Descrição"] = "PORTAL TAUARI 15"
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

        print("\nLinha sem descrição na coluna do novo nome")
        j._carregar_planilha(str(sem_desc))
        j.cb_col_matching.setCurrentText(app_main.COL_AUTOMATICA)
        j.cb_col_novo_nome.setCurrentText("Curada")
        montado = "HB - 18500 - 5149 - PORTA POSTIGO 85X215X60 ALUM DIR BRANCA (Ambiente).webp"
        conferir("usa o montado, a curada ou o nome atual, conforme a linha", escanear(app, j), {
            ARQUIVOS[0]: montado,
            ARQUIVOS[1]: "DR MADEIRAS - 01560 - 191 - CURADA PORTA MADEIRA LISA COMPENSADO 60.webp",
            ARQUIVOS[2]: ARQUIVOS[2],
        })
        aba, tab = j.aba_correspondencias, j.aba_correspondencias.tabela

        def sinais():
            """{começo do nome original: (texto do porquê, tem tooltip no novo nome)}"""
            return {tab.item(r, 1).text().split(" - ")[0]: (
                tab.item(r, app_main.IDX_PORQUE).text().split(" · ")[0],
                bool(tab.item(r, app_main.IDX_NOVO_NOME).toolTip())) for r in range(tab.rowCount())}
        conferir("sinaliza só as linhas trocadas", sinais(), {
            "HB": ("⚠ nome montado", True), "DR MADEIRAS": ("código 191", False),
            "BRASIL": ("⚠ nome mantido", True)})
        conferir("a barra de status conta", "2 sem descrição" in j.status.currentMessage(), True)
        j.cb_col_novo_nome.setCurrentText("(nenhuma)")
        conferir("no automático, sem descrição também mantém o nome",
                 escanear(app, j)[ARQUIVOS[2]], ARQUIVOS[2])

        print("\nTabela ordenada: cada arquivo fica com o próprio nome (FIX-011)")
        esperado = {c["nome_original"]: c["novo_nome"] for c in aba.obter_selecionados()}

        def enviado():
            return {c["nome_original"]: c["novo_nome"] for c in aba.obter_selecionados()}
        for coluna in (1, app_main.IDX_PORQUE, app_main.IDX_NOVO_NOME):
            for ordem in (Qt.AscendingOrder, Qt.DescendingOrder):
                tab.sortItems(coluna, ordem)
                conferir(f"coluna {coluna}, {ordem.name}", enviado(), esperado)
        linha = next(r for r in range(tab.rowCount()) if tab.item(r, 1).text() == ARQUIVOS[1])
        tab.item(linha, app_main.IDX_NOVO_NOME).setText("A EDITADO.webp")
        conferir("edição à mão vai para o arquivo certo",
                 enviado(), {**esperado, ARQUIVOS[1]: "A EDITADO.webp"})
        linha = next(r for r in range(tab.rowCount()) if tab.item(r, 1).text() == ARQUIVOS[0])
        tab.item(linha, 0).setCheckState(Qt.Unchecked)
        conferir("desmarcar tira o arquivo certo", sorted(enviado()), sorted(ARQUIVOS[1:3]))
        tab.sortItems(0, Qt.AscendingOrder)
        aba._desmarcar_todos()
        conferir("desmarcar todos", enviado(), {})
        aba._selecionar_todos()
        conferir("selecionar todos", len(enviado()), 3)

        print("\nCódigo que está em duas linhas da planilha (DEC-017)")
        sem_interno = "DAMME - PR12118 - PISO NERO MARQUINA 61X120.webp"
        com_interno = "DAMME - 27385 - PR12118 - PISO NERO MARQUINA 61X120.webp"
        unidade = "DAMME - PR12118 - PISO NERO MARQUINA UNIDADE.webp"
        truncado = "PISO ESMALTADO VPC5800.webp"   # começo de VPC58004 e de VPC58007
        pisos = tmp / "pisos"
        pisos.mkdir()
        for nome in (sem_interno, com_interno, unidade, truncado):
            (pisos / nome).touch()
        j._carregar_planilha(str(RAIZ / "test" / "referencias" / "pisos.csv"))
        j.cfg["ultima_pasta"] = str(pisos)
        escanear(app, j)
        linha = {tab.item(r, 1).text(): r for r in range(tab.rowCount())}
        porque = {n: tab.item(r, app_main.IDX_PORQUE) for n, r in linha.items()}
        conferir("só o arquivo com Interno não é ambíguo", {n: i.text() for n, i in porque.items()}, {
            sem_interno: "⚠ ambíguo · código PR12118", com_interno: "código PR12118",
            unidade: "⚠ ambíguo · código PR12118",
            truncado: "⚠ ambíguo · código VPC5800~VPC58007"})   # o código da linha escolhida
        dica = porque[sem_interno].toolTip()
        conferir("a dica mostra a linha usada e a outra, nesta ordem",
                 0 < dica.find("DAMME - 27351") < dica.find("DAMME - 27385"), True)
        conferir("e diz que a descrição não decidiu", "Foi usada a primeira" in dica, True)
        dica = porque[unidade].toolTip()
        conferir("com UNIDADE no nome, a ordem se inverte (DEC-018)",
                 0 < dica.find("DAMME - 27385") < dica.find("DAMME - 27351"), True)
        conferir("e diz que foi pela descrição", "pela descrição" in dica, True)
        conferir("linha com o código escrito duas vezes conta uma vez",
                 "serve a 2 linhas" in porque[truncado].toolTip(), True)
        conferir("o novo nome é o da linha escolhida", enviado()[unidade],
                 "DAMME - 27385 - PR12118 - PISO PORC POLIDO NERO MARQUINA 61X120 UNIDADE.webp")
        conferir("continua marcado", len(enviado()), 4)
        conferir("a barra de status conta", "3 ambíguo" in j.status.currentMessage(), True)
        j.cfg["ultima_pasta"] = str(pasta)

        print("\nPlanilha .xls do sistema da loja (DEC-019)")
        xls = RAIZ / "test" / "exemplo.xls"
        df_xls = app_main.carregar_planilha(xls)
        conferir("tudo texto: zero à esquerda, número sem .0, vazio sem nan",
                 df_xls.iloc[:, [0, 2, 5]].values.tolist(),
                 [["00611", "EB80383", "12"], ["28960", "PRM0720", "3.5"], ["28961", "99000017", ""]])
        lampadas = tmp / "lampadas"
        lampadas.mkdir()
        for nome in ("EMBULED - EB80383 - ABAJUR.png", "SCHNEIDER - CONJ CLARIS PRM0720.png"):
            (lampadas / nome).touch()
        avisos.clear()
        j._carregar_planilha(str(xls))
        conferir("abre sem erro", avisos, [])
        j.cb_col_pasta_destino.setCurrentText("Grupo")
        j.cfg["ultima_pasta"] = str(lampadas)
        conferir("a coluna Código entra no nome como Interno", escanear(app, j), {
            "EMBULED - EB80383 - ABAJUR.png":
                "EMBULED - 00611 - EB80383 - ABAJUR LUMIN. 3D EXEMPLO 4W 5V.png",
            "SCHNEIDER - CONJ CLARIS PRM0720.png":
                "SCHNEIDER - 28960 - PRM0720 - CONJ 1 INT SPL + TOM 2P+T 10A.png"})
        conferir("o Grupo vira pasta sem os espaços do fim",
                 {c["pasta_destino"] for c in aba.obter_selecionados()}, {"001 - ELETRICOS"})

        # Com Interno e Código na mesma planilha, vale o Interno.
        ambas = app_main.pd.DataFrame([["1", "2", "M", "R", "D"]], columns=[
            "Código", "Interno", "Marca", "Código Referência", "Descrição"])
        conferir("Interno tem precedência sobre Código",
                 app_main.compor_texto_matching(ambas), ["M - 2 - R - D"])

        # Há sistema que salva .xlsx com nome .xls: vale o conteúdo, não a extensão.
        disfarcado = tmp / "disfarcado.xls"
        df_xls.to_excel(tmp / "certo.xlsx", index=False)
        (tmp / "certo.xlsx").rename(disfarcado)
        conferir("xlsx com nome .xls também abre",
                 app_main.carregar_planilha(disfarcado).values.tolist(), df_xls.values.tolist())

        xlrd_real = sys.modules.get("xlrd")
        sys.modules["xlrd"] = None   # como se não estivesse instalada
        j._carregar_planilha(str(xls))
        conferir("sem a biblioteca, diz o que instalar",
                 "pip install xlrd" in "".join(avisos), True)
        sys.modules["xlrd"] = xlrd_real
        avisos.clear()
        j.cfg["ultima_pasta"] = str(pasta)

        print("\nPreferências no executável (FIX-014)")
        conferir("pelo Python, ficam ao lado do main.py", app_main.pasta_do_programa(), RAIZ)
        sys.frozen, python_real = True, sys.executable   # como o PyInstaller deixa
        sys.executable = str(tmp / "OrganizadorArquivos.exe")
        conferir("no .exe, ficam ao lado dele", app_main.pasta_do_programa(), tmp.resolve())
        del sys.frozen
        sys.executable = python_real

        print("\nColuna só de números, escolhida à mão (FIX-005)")
        numerica = tmp / "numerica.csv"
        numerica.write_text("Cod,Outro\n00611,1\n12345,2\n", encoding="utf-8")
        so_numeros = tmp / "so_numeros"
        so_numeros.mkdir()
        (so_numeros / "ALMEIDA - 00611 - PISO.webp").touch()
        j._carregar_planilha(str(numerica))
        j.cb_col_matching.setCurrentText("Cod")
        j.cb_col_novo_nome.setCurrentText("Cod")
        j.cfg["ultima_pasta"] = str(so_numeros)
        conferir("o zero à esquerda serve para achar e fica no nome", escanear(app, j),
                 {"ALMEIDA - 00611 - PISO.webp": "00611.webp"})
        j.cb_col_novo_nome.setCurrentText("(nenhuma)")
        j.cfg["ultima_pasta"] = str(pasta)

        print("\nSufixo sai como está em «Reescrever como» (FIX-016, DEC-023)")
        faces = tmp / "faces"
        faces.mkdir()
        for fim in ("face 2", "FACE 3", "face2", "(A) face 2", "(A)v2"):
            (faces / f"BRASIL - 12569 - PORTAL {fim}.webp").touch()
        j._carregar_planilha(str(planilha))
        j.cb_col_matching.setCurrentText(app_main.COL_AUTOMATICA)
        j.cfg["ultima_pasta"] = str(faces)

        def finais():
            """{fim do nome original: fim do nome novo}"""
            inicio = "BRASIL - 12569 - PORTAL TAUARI 15"
            return {k.split("PORTAL ")[1][:-5]: v.removeprefix(inicio)[:-5].strip()
                    for k, v in escanear(app, j).items()}
        conferir("de fábrica, face sai como foi escrita", finais(), {
            "face 2": "face 2", "FACE 3": "face 3", "face2": "face2",
            "(A) face 2": "(Ambiente) face 2", "(A)v2": "(Ambiente) _v2"})
        conferir("a coluna «Sufixo» mostra os dois, na ordem do arquivo",
                 [tab.item(r, app_main.IDX_SUFIXO).text() for r in range(tab.rowCount())
                  if "(A) face 2" in tab.item(r, 1).text()], ["(A) face 2"])
        fabrica = j.cfg["sufixos"]
        j.cfg["sufixos"] = [{"detectar": "face 2", "reescrever": "_face2"},
                            {"detectar": "face 3", "reescrever": "lado três"},
                            {"detectar": "face2", "reescrever": ""},
                            {"detectar": "(A)", "reescrever": "(Ambiente)"},
                            {"detectar": "v2", "reescrever": "_v2"}]
        conferir("e o que o dono escrever é o que sai, com espaço ou sem", finais(), {
            "face 2": "_face2", "FACE 3": "lado três", "face2": "",
            "(A) face 2": "(Ambiente) _face2", "(A)v2": "(Ambiente) _v2"})
        j.cfg["sufixos"] = fabrica

        print("\nconfig.json gravado antes da 1.0.1 (DEC-023)")

        def config_lida(sufixos, **extra):
            """{detectar: reescrever} que o programa usa ao abrir com este config.json."""
            app_main.CONFIG_FILE.write_text(json.dumps({"sufixos": sufixos, **extra}), encoding="utf-8")
            return {s["detectar"]: s["reescrever"] for s in app_main.carregar_config()["sufixos"]}
        antigo = [{"detectar": "face 2", "reescrever": "_face2"},
                  {"detectar": "face 3", "reescrever": "_lado3"},
                  {"detectar": "face3", "reescrever": "_face3"},
                  {"detectar": "v2", "reescrever": "_v2"}]
        conferir("troca só o que era de fábrica", config_lida(antigo),
                 {"face 2": "face 2", "face 3": "_lado3", "face3": "face3", "v2": "_v2"})
        gravado = app_main.carregar_config()
        gravado["sufixos"][0]["reescrever"] = "_face2"   # agora é escolha do dono
        app_main.salvar_config(gravado)
        conferir("e «_face2» escrito depois disso fica",
                 app_main.carregar_config()["sufixos"][0]["reescrever"], "_face2")
        app_main.CONFIG_FILE.unlink()

        print("\nPasta sem arquivos, e arquivos do Windows")
        sistema = tmp / "sistema"
        sistema.mkdir()
        for nome in ("Thumbs.db", "desktop.ini", ARQUIVOS[2]):
            (sistema / nome).touch()
        j.cfg["ultima_pasta"] = str(sistema)
        conferir("Thumbs.db e desktop.ini não entram", list(escanear(app, j)), [ARQUIVOS[2]])
        conferir("nem em «Sem correspondência»",
                 "humbs" in j.aba_sem_match.lista.toPlainText(), False)
        vazia = tmp / "vazia"
        vazia.mkdir()
        j.cfg["ultima_pasta"] = str(vazia)
        avisos.clear()
        conferir("pasta vazia limpa a tabela anterior", escanear(app, j), {})
        conferir("e não sobra nada para agir", aba.obter_selecionados(), [])
        conferir("com aviso", avisos, ["Nenhum arquivo encontrado na pasta selecionada."])
        avisos.clear()

        print("\nVarredura em andamento (FIX-015)")
        j.cfg["ultima_pasta"] = str(faces)
        buscar = app_main.MotorMatching.buscar

        def devagar(*a):
            time.sleep(0.15)
            return buscar(*a)
        app_main.MotorMatching.buscar = devagar
        j._escanear()
        primeira = j.thread_varredura   # a referência evita a queda se a recusa falhar
        infos.clear()
        j._escanear()
        conferir("o segundo clique não troca a varredura", j.thread_varredura is primeira, True)
        conferir("e avisa", "em andamento" in "".join(infos), True)
        infos.clear()
        j.aba_correspondencias._disparar_acao("renomear")
        conferir("ação também espera", "em andamento" in "".join(infos), True)
        primeira.wait()
        app.processEvents()
        conferir("a primeira termina inteira", tab.rowCount(), 5)
        j._escanear()
        ultima, evento = j.thread_varredura, QCloseEvent()
        inicio = time.monotonic()
        j.closeEvent(evento)
        conferir("fechar durante a varredura: aceita, com a thread parada",
                 (evento.isAccepted(), ultima.isRunning()), (True, False))
        conferir("sem esperar a pasta inteira", time.monotonic() - inicio < 0.5, True)
        ultima.wait()
        app_main.MotorMatching.buscar = buscar
        j.cfg["ultima_pasta"] = str(pasta)

        print("\nEscolha manual e planilha sem as colunas")
        j._carregar_planilha(str(planilha))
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
