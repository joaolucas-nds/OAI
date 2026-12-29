# CHANGELOG

> Formato baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/) e versionamento [SemVer](https://semver.org/lang/pt-BR/).
> **Cresce**: entradas novas no topo. Registra só o que foi de fato concluído/entregue.

## [Não lançado]
_(nada)_

---

## [1.0.1] — 2026-12-29
### Corrigido
- **O programa não cai mais** com o segundo clique em «Escanear» nem ao ser fechado durante uma ação — FIX-015. Escanear e agir esperam um ao outro; a janela não fecha no meio de uma ação; fechar durante a varredura a interrompe.
- Sufixo com espaço obedece ao campo «Reescrever como» — FIX-016.
- A tabela é limpa ao começar uma varredura: pasta vazia não deixa mais as linhas da anterior.

### Modificado
- **`face 2`, `face 3`, `face2` e `face3` saem como estão escritos**, não mais como `_face2` e `_face3` — ver DEC-023. O `config.json` antigo é atualizado sozinho, uma vez.
- `Thumbs.db` e `desktop.ini` não entram na varredura.

---

## [1.0.0] — 2026-12-26
Primeira versão dada como completa: o objetivo das fases F1 e F2 está cumprido (DEC-021).

### Adicionado
- `LICENSE`: licença MIT — ver DEC-020.
- Testes: pastas ao desfazer (8 conferências) e coluna só de números escolhida à mão (FIX-005).

### Corrigido
- Desfazer remove as pastas que a ação criou, se ficarem vazias. Pasta que já existia, ou que tem algo dentro, fica.

### Removido
- `test/planilha_referencia.csv`, sem uso desde a 0.5.0.

---

## [0.13.1] — 2026-12-25
### Adicionado
- `README.md`: o que o programa faz, instalação, uso, planilha e testes.

### Corrigido
- Comando de geração do executável na documentação: faltava `--paths UTILITÁRIOS`, e o executável não abria — FIX-014.
- O executável guarda as preferências, em `config.json` ao lado dele — FIX-014.
- `.gitignore` cobre a saída do PyInstaller (`build/`, `dist/`, `*.spec`).

---

## [0.13.0] — 2026-12-23
### Adicionado
- **Abre planilha `.xls`** — ver DEC-019. Pede a biblioteca `xlrd` (`python -m pip install xlrd`); sem ela, CSV e `.xlsx` seguem funcionando, e o programa diz o que instalar.
- A coluna `Código` vale como Interno quando a planilha não tem `Interno`.
- Golden set: SCHNEIDER como quarta referência e 11 casos novos.

### Corrigido
- `30MA`, `16VA`, `3P16A` e `150GR` eram lidos como código de produto — FIX-013.

---

## [0.12.0] — 2026-12-22
### Modificado
- **Código em mais de uma linha: a descrição escolhe qual**, em vez de ficar sempre a primeira — ver DEC-018. O arquivo continua marcado como ambíguo, e a dica diz se foi pela descrição ou se ela não decidiu.

---

## [0.11.0] — 2026-12-22
### Adicionado
- **Código que está em mais de uma linha da planilha marca o arquivo como ambíguo** — ver DEC-017. A dica em «Por quê» mostra a linha usada e as outras, e a barra de status conta os casos.
- Golden set: coluna `ambiguo` e 8 casos novos.

---

## [0.10.0] — 2026-12-22
### Adicionado
- **A tabela acompanha os arquivos** depois de cada ação e do desfazer, sem escanear de novo — ver DEC-016. O caminho completo aparece ao parar o mouse em «Nome original».

### Modificado
- Uma segunda ação só começa quando a primeira termina.

### Corrigido
- Mover por categoria duas vezes, sem pasta base, criava `Porta/Porta`.

---

## [0.9.1] — 2026-12-22
### Corrigido
- **Ações sobre arquivos e desfazer** — FIX-012. Quem já tem o nome certo não vira mais `_01`; o desfazer de renomear + copiar devolve o arquivo certo; a mensagem do desfazer conta só o que voltou; falha na cópia não deixa a ação pela metade; barra no nome editado à mão não muda o arquivo de pasta.

### Adicionado
- `UTILITÁRIOS/test_actions.py`: teste das 5 ações e do desfazer sobre arquivos de verdade.
- Status «sem mudança» e «desfeito» no log, e a contagem dos sem mudança na mensagem final.

---

## [0.9.0] — 2026-12-22
### Corrigido
- **Arquivo renomeado com o nome de outro produto quando a tabela estava ordenada** — FIX-011. Atingia renomear, copiar com novo nome e a seleção.

### Adicionado
- Linha sem descrição na coluna do novo nome usa o texto montado, ou mantém o nome do arquivo se a planilha não tem descrição. Sinal em âmbar, `⚠` em «Por quê» e contagem na barra de status — ver DEC-015.

---

## [0.8.0] — 2026-12-22
### Adicionado
- **Aviso de coluna corrompida**: se a coluna que vira nome de arquivo repete a mesma descrição em metade ou mais das linhas, a GUI pergunta antes de escanear, com «Não» por padrão — ver DEC-014.
- `UTILITÁRIOS/test_gui.py`: teste da janela sem monitor.

### Modificado
- No novo nome e no nome das subpastas, a barra vira **espaço** (`DIR BRANCA`), não `_`. Espaços repetidos se juntam.

---

## [0.7.0] — 2026-12-22
### Adicionado
- **«Col. matching» automática na GUI**, e padrão: o programa monta `Marca - Interno - Código Referência - Descrição` a partir das colunas cruas — ver DEC-013. Só aparece se a planilha tem Marca, Código Referência e Descrição.

### Modificado
- Com «Col. novo nome» em `(nenhuma)`, o novo nome passa a ser esse texto montado.
- GUI, golden set, sonda e inventário usam uma função só, `compor_texto_matching()`. Eram três cópias.

---

## [0.6.0] — 2026-12-22
### Corrigido
- **Match errado com nota 100 em Portas e Janelas** (23 de 140 → 0) — FIX-007, FIX-008, FIX-009, FIX-010, ver DEC-012. Medida, especificação e pedaço de outro código deixam de ancorar; código curto ou com ponto passa a ser lido.

### Modificado
- O código declarado em campo próprio no nome tem precedência. Se não existe na planilha, o arquivo vai para «Código não cadastrado», sem resgate por semelhança.
- Golden set de 60 para 81 casos, todos ativos.
- `config.json`, que a GUI cria na raiz, entra no `.gitignore`.
- **KCM v1.122.0 → v1.173.0** e adoção do método C (DEC-011). Entram `meta/GUIA-DO-KIT.md` e a skill `/sondar`; `CEREBRO.md`, Instruções, skills e molde de WO passam à versão nova. Nenhum código mudou.

---

## [0.5.0] — 2026-12-22
### Adicionado
- Três referências congeladas em `test/referencias/` (pisos, portas, iluminação) — ver DEC-010.
- `UTILITÁRIOS/sonda_prod_imagens.py` e `UTILITÁRIOS/inventario_golden.py` versionados. Limites conhecidos: leem um nível de subpasta e só planilhas `.csv`.

### Modificado
- **Golden set de 24 para 60 casos** (45 ativos, 15 pendentes); formato novo `referencia,arquivo,id_esperado,status,estrato,observacao`. Os 24 antigos foram preservados.
- **Harness** lê várias referências, compõe o texto de matching e aplica portão por `status`. **O primeiro argumento agora é o golden set, não a planilha**; o uso normal é sem argumentos.

### Notas
- `matching_engine.py` e `main.py` não mudaram. FIX-007 a FIX-010 estão medidos e registrados, não corrigidos: 16,4% de erro em Portas e Janelas segue valendo.

---

## [0.4.4] — 2026-09-05
### Adicionado
- **Coluna "Por quê" na tabela de correspondências.** Resumo curto por método — `código <X>` para match por código, `sort NN · wratio NN · cob NN · medida <estado>` para fuzzy — com o detalhe completo (os componentes do score) no tooltip, replicado na célula "Por quê" e na de "Score". `IDX_NOVO_NOME`/`IDX_PASTA_DEST` deslocaram 7→8 e 8→9; a tabela foi de 9 para 10 colunas. Ver DEC-009.
- **Alerta visual de ambiguidade.** Linha com `ambiguo=True` ganha `⚠ ambíguo · ` na frente do resumo e a célula de Score pintada de âmbar (sobrescrevendo a faixa verde/amarela/vermelha). O checkbox **não** é desmarcado — mudar a seleção sozinho esconderia arquivo do usuário.
- **Aba "Sem correspondência" agrupada por motivo.** Dois blocos com contagem — `CÓDIGO NÃO CADASTRADO (n)` (trabalho na planilha: cadastrar o produto) e `SEM CORRESPONDÊNCIA (n)` (trabalho no matching: conferir nome, baixar threshold) — separados por uma régua.

### Modificado
- **O sinal `sem_match` passa a carregar `dict` estruturado** (`caminho`, `motivo`, `score`) em vez de `str` decorada. Sai a anotação `[código não cadastrado]` embutida no caminho (paliativo da 0.4.3) — agrupar e contar não depende mais de parsear texto de volta. Único consumidor: `AbaSemMatch.popular`.
- `main.py`: 1298 → 1395 linhas. Motor de matching **não** tocado.

### Notas
- Ambiguidade fim-a-fim segue **sem verificação de instrumento**: a referência congelada produz 0 casos ambíguos, então só o render do prefixo/cor foi exercitado (por injeção de flag), não o caminho de detecção.

---

## [0.4.3] — 2026-09-05
### Corrigido
- **`NameError` na carga de planilha.** A Parte A da WO 0003 (`39d3fb6`) trocou a leitura por `carregar_planilha()`, mas o import dessa função só chegava na Parte B, nunca aplicada — a GUI quebrava assim que alguém carregava uma planilha. Erro de desenho da WO, não de quem aplicou (import e chamada de uma mesma função separados em commits diferentes).

### Modificado
- **`main.py` passa a usar o motor de matching v2** (`UTILITÁRIOS/matching_engine.py` + `spreadsheet_loader.py`), removendo o `MotorMatching` embutido, a `REGEX_CODIGO` duplicada e os cinco utilitários atrasados (`limpar_valor_planilha`, `normalizar_texto`, `extrair_codigos`, `separar_sufixos`, `reescrever_sufixo`). `main.py`: 1458 → 1298 linhas.
- `ThreadVarredura` recebe `df` e `sufixos_cfg` por fora (o motor v2 é puro Python e não carrega pandas — DEC-002) e consome o `Resultado` do motor em vez do dict do `MotorMatching` antigo.
- Sem-match por código ausente (`código_ausente`, DEC-006) passa a ser anotado na lista com `[código não cadastrado]` em vez de cair misturado com qualquer outro sem-match.

### Notas
- O dicionário de cada correspondência já carrega `componentes`, `codigo_casado` e `ambiguo`, mas essas colunas **não aparecem na UI ainda** — decisão de UX pendente, fica para a WO 0006.

---

## [0.4.2] — 2026-09-04
### Corrigido
- **FIX-005 — planilha lida sempre como texto.** `dtype=str` + `keep_default_na=False` num loader único (`UTILITÁRIOS/spreadsheet_loader.py`) usado pela GUI e pelo harness. Antes o pandas inferia `int64` numa coluna de código e `00611` virava `611`, o que comia o zero no nome final e matava o match por código. Verificado por par negativo.
- **Harness escolhia a coluna sozinho.** O fallback "primeira coluna com ` - `" passou a apontar para `Descrição` quando o esquema do export mudou, e o teste seguiu dando número medindo outra coisa. Agora as colunas são explícitas e coluna ausente aborta — ver DEC-008.

### Modificado
- **Golden set rechaveado** de índice de linha para `Interno` (código interno), e `-1` virou `SEM_MATCH`. Índice absoluto muda a cada reexport e não é propriedade do produto.
- **Referência congelada** em `test/planilha_referencia.csv` (119 linhas). O harness roda sem argumentos e devolve código de saída 0/1/2.
- `CLAUDE.md` ganhou os comandos reais de build e validação, que eram PLACEHOLDER desde a migração.

### Notas
- A integração do motor v2 na GUI (Parte B da WO 0003) **não** entrou nesta versão. `main.py` ainda faz matching com o motor antigo.

---

## [0.4.1] — 2026-09-03
### Modificado
- **Migração para o contrato KCM v1.122.0** — layout `meta/` + `.claude/`, modo Code ligado, ASU desligado. Ver DEC-007.
- `CLAUDE.md` antigo (CEREBRO antigo) descartado e substituído por `meta/CEREBRO.md` (novo) + `CLAUDE.md` raiz (guia do Claude Code).
- `HISTORICO.md` renomeado para `meta/HISTORY.md`.
- Demais docs vivos preservados e reposicionados em `meta/`.
### Adicionado
- `.claude/skills/apply-wo/SKILL.md` e `.claude/skills/wrap/SKILL.md` (comandos do modo Code).
- `.claude/settings.json`, `.gitignore`, `.flatdropignore`, `meta/SPEC.md`, `meta/workorders/_TEMPLATE.md`.
### Removido
- Seção `## Saída de código via ASU (patch)` (sobra do modo ASU, agora desligado).
- Linhas revogadas REV-2/REV-3/REV-4 (eliminadas junto com o CEREBRO antigo).

## [0.4.0] — 2026-05-31
### Adicionado
- **Motor de matching v2 modular** (`matching_engine.py`): puro Python, sem PySide6, testável isoladamente — ver DEC-002 e ROADMAP F2.
- **Golden set** (`golden_set.csv`) com 24 casos reais da pasta de pisos + **harness** (`test_matching.py`) que reporta % de acerto e lista erros. Resultado: 24/24 (100%); auto-match 80/80.
- **Score ponderado**: token_sort + WRatio + cobertura de tokens + medida discriminante (substitui o `token_set_ratio` que inflava score) — ver DEC-002.
- **Medida como campo discriminante** com penalidade de divergência — ver DEC-005.
- **Guarda de código ausente**: código de referência claro sem par na planilha não casa por fuzzy — ver DEC-006.
- Transparência do motor: `Resultado` devolve `componentes` (scores parciais), `codigo_casado` e flag `ambiguo` (ainda não exibidos na UI).
### Corrigido
- Código de referência não ancora mais em dimensões/medidas (`33X57`, `50MT²`) — resolve falsos positivos como `61838↔39182` — ver FIX-004.
### Notas
- A GUI (`main.py` 0.3.1) ainda usa o motor antigo embutido; integração com o v2 é o próximo passo (ver STATUS).

## [0.3.1] — 2026-05-31
### Corrigido
- Match por código agora é **bidirecional**, resolvendo códigos encurtados na planilha (`PR70671↔PR7067`, `R70181↔R7018`) — ver FIX-001.
- `renomear_copiar`/`renomear_mover` não copiam mais o arquivo sobre si mesmo quando a pasta destino é a mesma do original — ver FIX-002.
- Barra superior reorganizada em `QGroupBox` com sub-linhas; rótulos de coluna e Threshold não se sobrepõem mais — ver FIX-003.
### Modificado
- Limpeza de marcadores internos `* # + !` do FINAL dos valores da planilha, antes do matching e ao gerar o novo nome (`limpar_valor_planilha`).
- Scorer fuzzy trocado de `token_sort_ratio` para `token_set_ratio` (NOTA: posteriormente identificado como fonte de inflação de score — será revertido/substituído no motor v2, ver DEC-002).

## [0.3.0] — 2026-05-31
### Adicionado
- Sistema de documentação do projeto (CONTEXT, STATUS, DECISIONS, CHANGELOG, IDEAS, ROADMAP, GLOSSARY, HISTORICO, LOG-TEMPLATE, logs/).

## [0.2.0] — (protótipo "main v2 FUNCIONAL", anterior a esta sessão)
### Adicionado
- Versão funcional: carregamento CSV/XLSX, seleção de colunas, scan em thread, tabela de preview com checkbox, 5 ações de arquivo, filtro de score por slider.
### Notas
- Identificava 164/164 arquivos em pasta-teste, mas falhava ao nomear alguns (códigos encurtados) — base para os fixes da 0.3.1.

## [0.1.0] — (protótipo inicial)
### Adicionado
- Primeira versão com fuzzy básico; identificava 143/164 arquivos. Base do projeto.
