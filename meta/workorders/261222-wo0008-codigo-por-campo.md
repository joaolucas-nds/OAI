# WO 0008 — O motor lê o código no campo próprio (FIX-007 a FIX-010)

> **Por que WO:** passo que o chat não roda e cuja falha pede conserto — o motor novo e a GUI no Windows, com o Python e o PySide6 do dono.
> **Forma:** conferencia · **Tipo:** codigo
> **Config sugerida:** modelo mais capaz, `/effort` médio (o diff do motor merece leitura de verdade).
> **Âncoras lidas em:** HEAD `d12b10f` («docs: funde o KCM v1.173.0 e adota o metodo C»), com `GIT_OPTIONAL_LOCKS=0 git log -3 --oneline` em 2026-12-22; árvore limpa antes de o chat gravar.
> **Base:** DEC-012, FIX-007 a FIX-010.
> **Verificado pelo chat** (VM Linux, Python 3.10): golden set 81/81, saída 0; motor da 0.5.0 nos mesmos casos, 51/81; doze mutações, todas derrubam algum caso; 0 erros em 252 arquivos reais com verdade no nome; `pyflakes` limpo no motor; GUI por script com 142 imagens.
> **Aprovação do dono:** «Confira e escreva a WO 0008» — 2026-12-22.

## Por que

Medida, especificação e pedaço de outro código viravam âncora e davam nota 100 ao produto errado: 23 de 140 arquivos em Portas e Janelas. O nome já traz o código num campo próprio, e o motor o ignorava.

## Inventário

11 arquivos, mais esta WO. Todos em LF na árvore. A coluna + / − foi medida na VM do chat, com `core.autocrlf=true`.

| Arquivo | O que muda | + / − | EOL | sha1sum |
|---|---|---|---|---|
| `.gitignore` | config.json da GUI | 4 / 0 | lf | `217cea76845325752607b71ce945a4c106d8ec03` |
| `UTILITÁRIOS/matching_engine.py` | código por campo, falsos códigos fora, truncamento só pelo começo | 128 / 26 | lf | `91a8ae35be0090b1bd197934f2a35bf3055dba62` |
| `logs/2026-12-22.md` | continuação da Conversa 2 | 8 / 0 | lf | `5a5710c637cb198836361c110def4894a2c9fd11` |
| `meta/CHANGELOG.md` | 0.6.0 | 10 / 2 | lf | `680da54c3928dd8116d56a57f08d356ba33391d0` |
| `meta/CONTEXT.md` | motor, armadilhas 4, 8 e 14 | 12 / 8 | lf | `eba64809574abc631690687c627cfac73f309aa9` |
| `meta/DECISIONS.md` | DEC-012; FIX-007 a 010 resolvidas | 29 / 4 | lf | `30e8376a64e2b1180aafa1e55de811adcbaa61e4` |
| `meta/GLOSSARY.md` | código interno e declarado | 2 / 1 | lf | `d4a7ed835c9bc605954d78b85ef28b5666d5e437` |
| `meta/IDEAS.md` | ideia concluída | 1 / 3 | lf | `2762bd89d4fe456c907475e851a2fabca8e0f100` |
| `meta/ROADMAP.md` | F2 | 2 / 2 | lf | `339dd66efb4593e26d5e72fe9c6512182ab2a062` |
| `meta/STATUS.md` | 0.6.0 | 14 / 14 | lf | `d48ff9b7819f095b18398e87e103b4bea056a3d6` |
| `test/golden_set.csv` | 15 pendentes promovidos, 21 casos novos | 36 / 15 | lf | `5b2e9f756fece3ec1ba1c2ddb104154e81129e23` |

## Passos

1. `git pull --ff-only`; HEAD = `d12b10f`. Diferente: PARE.
2. `git status --short` = exatamente o inventário, mais esta WO. Faltou ou sobrou: PARE.
3. `sha1sum` de cada arquivo = o inventário. Diferente: PARE. `git diff --numstat` = a coluna + / −. Fim de linha por `git ls-files --eol`.
4. Leia o diff inteiro. No `matching_engine.py`, relate qualquer caso real que as regras novas tratem mal; não conserte.
5. `python UTILITÁRIOS/test_matching.py`, sem argumentos e **sem cano**. Esperado: `ATIVOS 81/81`, `PENDENTES 0 falhando`, saída 0. Diferente: PARE.
6. `python -m pyflakes UTILITÁRIOS/matching_engine.py`. Esperado: nenhuma linha. Sem o `pyflakes` instalado, relate e siga.
7. A GUI importa o motor novo: `python -c "import os; os.environ['QT_QPA_PLATFORM']='offscreen'; import main; print('ok', main.MotorMatching)"`. Esperado: uma linha começando por `ok`. Diferente: PARE.
8. `git add` só dos caminhos abaixo; `git diff --cached --stat` conferido contra o inventário ANTES do commit; commit; push. O aviso «LF will be replaced by CRLF» é esperado.
9. Relatório em `../AAMMDD-HHMM-code-oai-apply-wo0008.txt`, com a saída crua dos passos 5 a 7.

**O que estes passos não respondem:** se a linha casada é o produto certo aos olhos de quem vende, e como a janela aparece no monitor. O segundo é do roteiro do dono, entregue no chat.

## Fora de escopo

- Escrever em `meta/` ou no log: no método C, o achado vai no relatório.
- `main.py`: não muda nesta WO.
- Código repetido no catálogo e coluna de matching composta na GUI: estão no backlog do STATUS.

## Commit

```
git add .gitignore UTILITÁRIOS/matching_engine.py logs/2026-12-22.md meta/CHANGELOG.md meta/CONTEXT.md meta/DECISIONS.md meta/GLOSSARY.md meta/IDEAS.md meta/ROADMAP.md meta/STATUS.md test/golden_set.csv meta/workorders/261222-wo0008-codigo-por-campo.md
```

```
git commit -m "fix: motor le o codigo no campo proprio do nome" -m "Medida, especificacao e pedaco de outro codigo deixam de ancorar o match. Portas e Janelas vai de 23 erros em 140 para 0. Golden set com 81 casos ativos e nenhum pendente. Resolve FIX-007 a FIX-010 (DEC-012), versao 0.6.0."
```

```
git push
```
