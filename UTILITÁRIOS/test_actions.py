"""
test_actions.py — Teste das ações sobre arquivos: renomear, copiar, mover e desfazer.

Uso:
    python UTILITÁRIOS/test_actions.py

Cada cenário cria arquivos de verdade numa pasta temporária, executa a ação e compara a
PASTA INTEIRA com o esperado, pelo conteúdo e não só pelo nome: nome certo com conteúdo
de outro arquivo é o pior erro possível aqui (FIX-011). Depois desfaz e compara de novo.
Em todo cenário, nenhum conteúdo pode sumir.

Não toca em nenhum arquivo fora da pasta temporária.

Código de saída: 0 se tudo passa, 1 se algo falha. O que ele NÃO olha: arquivo aberto em
outro programa, pasta de rede, disco cheio e mover entre dois discos.
"""

import os
import sys
import tempfile
import time
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

import main as app_main  # noqa: E402
from PySide6.QtGui import QCloseEvent  # noqa: E402
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox  # noqa: E402

falhas: list[str] = []
mensagens: list[str] = []


def conferir(nome: str, obtido, esperado) -> None:
    """Compara, imprime e acumula a falha, para o relatório sair inteiro."""
    ok = obtido == esperado
    print(f"  {'ok' if ok else 'X '} {nome}")
    if not ok:
        print(f"       esperado: {esperado!r}\n       obtido:   {obtido!r}")
        falhas.append(nome)


class Cenario:
    """Pasta temporária com arquivos cujo conteúdo os identifica."""

    def __init__(self, titulo: str, arquivos: dict[str, str]):
        print(f"\n{titulo}")
        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.raiz = Path(self._tmp.name)
        for rel, conteudo in arquivos.items():
            p = self.raiz / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(conteudo, encoding="utf-8")
        self.inicial = self.foto()
        self.log = app_main.AbaLog()

    def foto(self) -> dict[str, str]:
        """{caminho relativo: conteúdo} de todos os arquivos."""
        return {p.relative_to(self.raiz).as_posix(): p.read_text(encoding="utf-8")
                for p in sorted(self.raiz.rglob("*")) if p.is_file()}

    def pastas(self) -> list[str]:
        """Subpastas que existem agora, vazias ou não: a foto só vê arquivos."""
        return sorted(p.relative_to(self.raiz).as_posix()
                      for p in self.raiz.rglob("*") if p.is_dir())

    def agir(self, acao: str, itens: list[tuple], base: str = "") -> list[str]:
        """itens: (arquivo, novo nome[, categoria]). Devolve a 1ª palavra de cada status."""
        dados = [{
            "caminho_original": str(self.raiz / i[0]), "nome_original": Path(i[0]).name,
            "novo_nome": i[1], "pasta_destino": i[2] if len(i) > 2 else "",
        } for i in itens]
        self.log.marcar_inicio_lote()
        n = len(self.log.entradas)
        t = app_main.ThreadAcao(dados, acao, str(self.raiz / base) if base else "")
        t.log_entrada.connect(self.log.adicionar_entrada)
        t.run()   # na própria thread: o teste não depende de temporização
        self._nada_sumiu("a ação")
        return [e["status"].split(":")[0] for e in self.log.entradas[n:]]

    def desfazer(self) -> str:
        """Desfaz pela aba Log, como o botão, e devolve a mensagem final."""
        mensagens.clear()
        self.log._desfazer()
        self._nada_sumiu("desfazer")
        return mensagens[-1] if mensagens else ""

    def _nada_sumiu(self, quando: str) -> None:
        faltam = set(self.inicial.values()) - set(self.foto().values())
        if faltam:
            conferir(f"nenhum conteúdo some com {quando}", sorted(faltam), [])


def testar_renomear() -> None:
    c = Cenario("Renomear", {"a.webp": "A", "b.webp": "B"})
    conferir("status", c.agir("renomear", [("a.webp", "NOVO A.webp"), ("b.webp", "NOVO B.webp")]),
             ["sucesso", "sucesso"])
    conferir("cada conteúdo no nome certo", c.foto(), {"NOVO A.webp": "A", "NOVO B.webp": "B"})
    c.desfazer()
    conferir("desfazer volta ao início", c.foto(), c.inicial)

    c = Cenario("Renomear quem já tem o nome certo", {"CERTO.webp": "A"})
    st = c.agir("renomear", [("CERTO.webp", "CERTO.webp")])
    conferir("o arquivo não muda", c.foto(), c.inicial)
    conferir("e o log diz que não mudou", st, ["sem mudança"])

    c = Cenario("Renomear para um nome ocupado", {"a.webp": "A", "X.webp": "outro"})
    c.agir("renomear", [("a.webp", "X.webp")])
    conferir("ganha _01 e não apaga o outro", c.foto(), {"X.webp": "outro", "X_01.webp": "A"})
    c.agir("renomear", [("X_01.webp", "X.webp")])
    conferir("repetir não vira _02", c.foto(), {"X.webp": "outro", "X_01.webp": "A"})

    c = Cenario("Dois arquivos com o mesmo novo nome", {"a.webp": "A", "b.webp": "B"})
    c.agir("renomear", [("a.webp", "X.webp"), ("b.webp", "X.webp")])
    conferir("os dois sobrevivem", c.foto(), {"X.webp": "A", "X_01.webp": "B"})
    c.desfazer()
    conferir("desfazer volta ao início", c.foto(), c.inicial)

    c = Cenario("Nome editado à mão com barra", {"a.webp": "A", "sub/z.webp": "Z"})
    c.agir("renomear", [("a.webp", "sub/PORTA.webp")])
    conferir("não muda de pasta", c.foto(), {"sub PORTA.webp": "A", "sub/z.webp": "Z"})

    c = Cenario("Mudar só maiúsculas", {"porta.webp": "A"})
    c.agir("renomear", [("porta.webp", "PORTA.webp")])
    conferir("renomeia sem _01", c.foto(), {"PORTA.webp": "A"})
    c.desfazer()
    conferir("desfazer volta ao início", c.foto(), c.inicial)


def testar_copiar() -> None:
    c = Cenario("Copiar", {"a.webp": "A", "dest/a.webp": "velho"})
    conferir("status", c.agir("copiar", [("a.webp", "IGNORADO.webp")], "dest"), ["sucesso"])
    depois = {"a.webp": "A", "dest/a.webp": "velho", "dest/a_01.webp": "A"}
    conferir("original fica, ocupado ganha _01", c.foto(), depois)
    msg = c.desfazer()
    conferir("desfazer não apaga a cópia", c.foto(), depois)
    conferir("nem diz que reverteu", "revertid" in msg, False)

    c = Cenario("Copiar para a própria pasta", {"a.webp": "A"})
    c.agir("copiar", [("a.webp", "x.webp")])
    conferir("vira _copia (FIX-002)", c.foto(), {"a.webp": "A", "a_copia.webp": "A"})


def testar_mover() -> None:
    c = Cenario("Mover, com categoria", {"a.webp": "A", "b.webp": "B"})
    c.agir("mover", [("a.webp", "x.webp", "Porta/Janela"), ("b.webp", "y.webp")], "dest")
    conferir("mantém o nome e cria a subpasta", c.foto(),
             {"dest/Porta Janela/a.webp": "A", "dest/b.webp": "B"})
    c.desfazer()
    conferir("desfazer volta ao início", c.foto(), c.inicial)

    c = Cenario("Mover sem pasta de destino", {"a.webp": "A"})
    st = c.agir("mover", [("a.webp", "x.webp")])
    conferir("o arquivo não muda", c.foto(), c.inicial)
    conferir("e o log diz que não mudou", st, ["sem mudança"])


def testar_compostas() -> None:
    c = Cenario("Renomear + copiar", {"a.webp": "A"})
    c.agir("renomear_copiar", [("a.webp", "NOVO.webp")], "dest")
    conferir("renomeia e copia", c.foto(), {"NOVO.webp": "A", "dest/NOVO.webp": "A"})
    c.desfazer()
    conferir("desfazer devolve o nome e mantém a cópia", c.foto(),
             {"a.webp": "A", "dest/NOVO.webp": "A"})

    c = Cenario("Renomear + copiar, nome ocupado só na origem",
                {"a.webp": "A", "NOVO.webp": "outro"})
    c.agir("renomear_copiar", [("a.webp", "NOVO.webp")], "dest")
    conferir("não apaga o ocupante", c.foto(),
             {"NOVO.webp": "outro", "NOVO_01.webp": "A", "dest/NOVO.webp": "A"})

    c = Cenario("Renomear + mover", {"a.webp": "A", "NOVO.webp": "outro"})
    c.agir("renomear_mover", [("a.webp", "NOVO.webp")], "dest")
    conferir("vai para o destino com o nome novo", c.foto(),
             {"NOVO.webp": "outro", "dest/NOVO.webp": "A"})
    c.desfazer()
    conferir("desfazer volta ao início", c.foto(), c.inicial)

    for acao in ("renomear_copiar", "renomear_mover"):
        c = Cenario(f"{acao} sem destino", {"a.webp": "A", "CERTO.webp": "C"})
        c.agir(acao, [("a.webp", "NOVO.webp"), ("CERTO.webp", "CERTO.webp")])
        conferir("só renomeia, e quem está certo fica (FIX-002)", c.foto(),
                 {"NOVO.webp": "A", "CERTO.webp": "C"})
        c.desfazer()
        conferir("desfazer volta ao início", c.foto(), c.inicial)


def testar_falhas() -> None:
    c = Cenario("Um arquivo do lote não existe", {"a.webp": "A"})
    conferir("o erro não para o lote",
             c.agir("renomear", [("sumiu.webp", "x.webp"), ("a.webp", "NOVO.webp")]),
             ["erro", "sucesso"])
    c.desfazer()
    conferir("desfazer volta ao início", c.foto(), c.inicial)

    c = Cenario("A cópia falha no meio de renomear + copiar", {"a.webp": "A"})
    original = app_main.shutil.copy2

    def quebrar(*_a, **_k):
        raise OSError("disco cheio (simulado)")
    app_main.shutil.copy2 = quebrar
    try:
        st = c.agir("renomear_copiar", [("a.webp", "NOVO.webp")], "dest")
    finally:
        app_main.shutil.copy2 = original
    conferir("o log registra o erro", st, ["erro"])
    conferir("e o arquivo volta ao nome antigo", c.foto(), c.inicial)


def testar_desfazer() -> None:
    c = Cenario("Desfazer com o nome antigo já ocupado", {"a.webp": "A"})
    c.agir("renomear", [("a.webp", "NOVO.webp")])
    (c.raiz / "a.webp").write_text("intruso", encoding="utf-8")
    msg = c.desfazer()
    conferir("não apaga o ocupante", c.foto(), {"a.webp": "intruso", "NOVO.webp": "A"})
    conferir("e avisa qual não voltou", "a.webp" in msg, True)

    c = Cenario("Desfazer duas vezes", {"a.webp": "A"})
    c.agir("renomear", [("a.webp", "NOVO.webp")])
    conferir("a primeira conta o que reverteu", "1 arquivo(s) revertido(s)" in c.desfazer(), True)
    conferir("o log marca a linha", c.log.tabela.item(0, 5).text(), "desfeito")
    conferir("a segunda diz que não há o que desfazer", "Nada para desfazer" in c.desfazer(), True)

    c = Cenario("Desfazer só o último lote", {"a.webp": "A", "b.webp": "B"})
    c.agir("renomear", [("a.webp", "A1.webp")])
    c.agir("renomear", [("b.webp", "B1.webp")])
    c.desfazer()
    conferir("o primeiro lote fica", c.foto(), {"A1.webp": "A", "b.webp": "B"})


def testar_desfazer_pastas() -> None:
    """Desfazer leva junto a pasta que a ação criou, e só ela, e só se ficou vazia."""
    c = Cenario("Desfazer remove as pastas que a ação criou", {"a.webp": "A", "b.webp": "B"})
    c.agir("renomear_mover", [("a.webp", "X.webp", "Porta"), ("b.webp", "Y.webp", "Piso")], "dest/novo")
    conferir("a ação cria as pastas", c.pastas(), ["dest", "dest/novo", "dest/novo/Piso", "dest/novo/Porta"])
    c.desfazer()
    conferir("e desfazer remove todas, de dentro para fora", c.pastas(), [])
    conferir("com os arquivos de volta", c.foto(), c.inicial)

    c = Cenario("Pasta que já existia vazia", {"a.webp": "A"})
    (c.raiz / "dest" / "Porta").mkdir(parents=True)
    c.agir("mover", [("a.webp", "x.webp", "Porta")], "dest")
    c.desfazer()
    conferir("fica", c.pastas(), ["dest", "dest/Porta"])

    c = Cenario("Pasta criada que recebeu outro arquivo", {"a.webp": "A"})
    c.agir("mover", [("a.webp", "x.webp", "Porta")], "dest")
    (c.raiz / "dest" / "Porta" / "meu.txt").write_text("meu", encoding="utf-8")
    msg = c.desfazer()
    conferir("fica, com o arquivo dentro", c.foto(), {"a.webp": "A", "dest/Porta/meu.txt": "meu"})
    conferir("e o desfazer não acusa erro", msg, "1 arquivo(s) revertido(s).")

    c = Cenario("Pasta criada com cópias dentro", {"a.webp": "A"})
    c.agir("renomear_copiar", [("a.webp", "X.webp", "Porta")], "dest")
    c.desfazer()
    conferir("fica, porque cópia não se apaga", c.foto(), {"a.webp": "A", "dest/Porta/X.webp": "A"})

    c = Cenario("Pasta criada num lote anterior", {"a.webp": "A", "b.webp": "B"})
    c.agir("mover", [("a.webp", "x.webp", "Porta")], "dest")
    (c.raiz / "dest" / "Porta" / "a.webp").rename(c.raiz / "a.webp")   # o dono tirou à mão
    c.agir("mover", [("b.webp", "y.webp", "Porta")], "dest")
    c.desfazer()
    conferir("não é do último lote: fica", c.pastas(), ["dest", "dest/Porta"])


def abrir_janela(app, c: Cenario, cfg: str):
    """Janela com a planilha de portas e a pasta do cenário já escaneada."""
    app_main.CONFIG_FILE = Path(cfg) / "config.json"
    app_main.DialogConfirmacao.exec = lambda _s: QDialog.Accepted
    j = app_main.JanelaPrincipal()
    j._carregar_planilha(str(RAIZ / "test" / "referencias" / "portas.csv"))
    j.cfg["ultima_pasta"] = str(c.raiz)
    j._escanear()
    j.thread_varredura.wait()
    app.processEvents()
    return j


def clicar(app, j, acao: str) -> None:
    """Dispara a ação como o botão e espera o fim."""
    j.aba_correspondencias._disparar_acao(acao)
    j.thread_acao.wait()
    app.processEvents()


def testar_tabela_acompanha(app) -> None:
    """Depois de agir ou desfazer, a tabela mostra o disco, sem escanear de novo."""
    c = Cenario("A tabela acompanha as ações, sem escanear de novo", {
        "DR MADEIRAS - 191 - x.webp": "191", "HB - 5149 - y (A).webp": "5149"})

    def linhas() -> dict[str, str]:
        """{nome mostrado: conteúdo do arquivo para o qual a linha aponta}."""
        r = {}
        for row in range(aba.tabela.rowCount()):
            caminho = Path(aba._item_da_linha(row)["caminho_original"])
            r[aba.tabela.item(row, app_main.IDX_NOME_ORIG).text()] = (
                caminho.read_text(encoding="utf-8") if caminho.exists() else "não existe")
        return r

    def linha_de(conteudo: str) -> int:
        return next(r for r in range(aba.tabela.rowCount())
                    if Path(aba._item_da_linha(r)["caminho_original"]).read_text(
                        encoding="utf-8") == conteudo)

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as cfg:
        j = abrir_janela(app, c, cfg)
        aba = j.aba_correspondencias
        antes = linhas()
        # Ordenada pela própria coluna que vai mudar: as linhas trocam de lugar.
        aba.tabela.sortItems(app_main.IDX_NOME_ORIG, app_main.Qt.DescendingOrder)
        aba.tabela.item(linha_de("5149"), app_main.IDX_NOVO_NOME).setText("A MAO.webp")
        aba.tabela.item(linha_de("191"), app_main.IDX_CHECK).setCheckState(
            app_main.Qt.Unchecked)

        clicar(app, j, "renomear")
        depois = {"DR MADEIRAS - 191 - x.webp": "191", "A MAO.webp": "5149"}
        conferir("renomear: a linha mostra o nome novo", linhas(), depois)
        conferir("o desmarcado continua desmarcado",
                 aba._item_da_linha(linha_de("191"))["selecionado"], False)

        aba.campo_pasta_destino.setText(str(c.raiz / "dest"))
        clicar(app, j, "mover")
        conferir("mover em seguida funciona", c.foto(),
                 {"DR MADEIRAS - 191 - x.webp": "191", "dest/A MAO.webp": "5149"})
        conferir("e a linha aponta para o lugar novo", linhas(), depois)
        conferir("a dica mostra o caminho",
                 aba.tabela.item(linha_de("5149"), app_main.IDX_NOME_ORIG).toolTip(),
                 str(c.raiz / "dest" / "A MAO.webp"))

        j.aba_log._desfazer()
        conferir("desfazer: a linha volta junto", linhas(), depois)
        clicar(app, j, "copiar")
        conferir("copiar não muda a linha", linhas(), depois)

        clicar(app, j, "renomear_copiar")
        aba.tabela.item(linha_de("5149"), app_main.IDX_NOVO_NOME).setText("OUTRO.webp")
        clicar(app, j, "renomear_copiar")
        conferir("renomear + copiar: a linha segue o original, não a cópia",
                 Path(aba._item_da_linha(linha_de("5149"))["caminho_original"]),
                 c.raiz / "OUTRO.webp")
        j.aba_log._desfazer()
        conferir("e desfazer volta o nome na linha", linhas(), depois)
        conferir("quem não foi tocado não mudou", antes["DR MADEIRAS - 191 - x.webp"],
                 linhas()["DR MADEIRAS - 191 - x.webp"])

        # Os nomes novos invertem a ordem da coluna ordenada: nenhuma linha pode ser pulada.
        aba.tabela.item(linha_de("191"), app_main.IDX_CHECK).setCheckState(app_main.Qt.Checked)
        aba.tabela.item(linha_de("191"), app_main.IDX_NOVO_NOME).setText("0.webp")
        aba.tabela.item(linha_de("5149"), app_main.IDX_NOVO_NOME).setText("9.webp")
        clicar(app, j, "renomear")
        conferir("todas as linhas acompanham, mesmo trocando de lugar", linhas(),
                 {"0.webp": "191", "9.webp": "5149"})

        # Ação em andamento: a tabela ainda não sabe onde os arquivos vão parar.
        foto, real = c.foto(), j.thread_acao
        j.thread_acao = type("EmAndamento", (), {"isRunning": lambda _s: True})()
        mensagens.clear()
        aba._disparar_acao("renomear")
        conferir("segunda ação espera a primeira", c.foto(), foto)
        conferir("e avisa", "em andamento" in "".join(mensagens), True)
        j.thread_acao = real


def testar_acao_em_andamento(app) -> None:
    """Fechar ou escanear no meio de uma ação deixaria o lote sem registro (FIX-015)."""
    c = Cenario("Fechar e escanear durante uma ação", {
        "DR MADEIRAS - 191 - x.webp": "191", "HB - 5149 - y (A).webp": "5149"})
    mover = app_main.shutil.move

    def devagar(*a):
        time.sleep(0.3)
        return mover(*a)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as cfg:
        j = abrir_janela(app, c, cfg)
        varredura = j.thread_varredura
        app_main.shutil.move = devagar
        try:
            j.aba_correspondencias._disparar_acao("renomear")
            mensagens.clear()
            evento = QCloseEvent()
            j.closeEvent(evento)
            conferir("a janela não fecha", evento.isAccepted(), False)
            conferir("e avisa", "em andamento" in "".join(mensagens), True)
            mensagens.clear()
            j._escanear()
            conferir("escanear espera", j.thread_varredura is varredura, True)
            conferir("e avisa também", "em andamento" in "".join(mensagens), True)
            j.thread_acao.wait()
            j.thread_varredura.wait()
            app.processEvents()
        finally:
            app_main.shutil.move = mover
        conferir("o lote termina e fica no log", [e["status"] for e in j.aba_log.entradas],
                 ["sucesso", "sucesso"])
        j.aba_log._desfazer()
        conferir("e se desfaz", c.foto(), c.inicial)
        evento = QCloseEvent()
        j.closeEvent(evento)
        conferir("depois disso a janela fecha", evento.isAccepted(), True)


def testar_categoria_repetida() -> None:
    c = Cenario("Mover duas vezes por categoria, sem pasta base", {"a.webp": "A"})
    c.agir("mover", [("a.webp", "x.webp", "Porta")])
    conferir("cria a subpasta", c.foto(), {"Porta/a.webp": "A"})
    st = c.agir("mover", [("Porta/a.webp", "x.webp", "Porta")])
    conferir("não cria Porta/Porta", c.foto(), {"Porta/a.webp": "A"})
    conferir("e o log diz que não mudou", st, ["sem mudança"])


def testar_pela_janela(app) -> None:
    """Do botão ao disco: prova a ligação entre tabela, confirmação, ação e log."""
    c = Cenario("Pela janela: escanear, ordenar, renomear e desfazer", {
        "DR MADEIRAS - 191 - x.webp": "191", "HB - 5149 - y (A).webp": "5149"})
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as cfg:
        j = abrir_janela(app, c, cfg)
        aba = j.aba_correspondencias
        aba.tabela.sortItems(app_main.IDX_NOVO_NOME, app_main.Qt.DescendingOrder)
        clicar(app, j, "renomear")
        conferir("renomeia certo", c.foto(), {
            "DR MADEIRAS - 01560 - 191 - PORTA MADEIRA LISA COMPENSADO 60.webp": "191",
            "HB - 18500 - 5149 - PORTA POSTIGO 85X215X60 ALUM DIR BRANCA (Ambiente).webp": "5149"})
        conferir("a mensagem conta 2", "2 arquivo(s)" in mensagens[-1], True)

        # Segundo lote, só com quem ficou sem mudança: não pode desfazer o primeiro.
        depois = c.foto()
        j._escanear()
        j.thread_varredura.wait()
        app.processEvents()
        clicar(app, j, "renomear")
        conferir("renomear de novo não muda nada", c.foto(), depois)
        conferir("a mensagem conta os 2 sem mudança", "2 já estava" in mensagens[-1], True)
        j.aba_log._desfazer()
        conferir("desfazer olha só o último lote", c.foto(), depois)

        # Desfaz o primeiro lote, para provar o caminho inteiro pela janela.
        j.aba_log._ultimo_lote_inicio = 0
        j.aba_log._desfazer()
        conferir("desfazer volta ao início", c.foto(), c.inicial)


def main() -> int:
    app = QApplication([])
    QMessageBox.information = lambda *a: mensagens.append(a[2])
    QMessageBox.warning = lambda *a: mensagens.append(a[2])
    QMessageBox.critical = lambda *a: mensagens.append(a[2])
    QMessageBox.question = lambda *a: QMessageBox.Yes

    testar_renomear()
    testar_copiar()
    testar_mover()
    testar_compostas()
    testar_falhas()
    testar_desfazer()
    testar_desfazer_pastas()
    testar_categoria_repetida()
    testar_pela_janela(app)
    testar_tabela_acompanha(app)
    testar_acao_em_andamento(app)

    print(f"\n{'OK — tudo passou.' if not falhas else f'{len(falhas)} FALHA(S): ' + '; '.join(falhas)}\n")
    return 1 if falhas else 0


if __name__ == "__main__":
    codigo = main()
    sys.stdout.flush()
    os._exit(codigo)   # pula a destruição do Qt, que às vezes troca o código de saída
