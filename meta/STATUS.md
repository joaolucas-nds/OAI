# STATUS.md — Estado Atual

> Arquivo **rolante**: descreve só o AGORA. O assistente lê no início para saber onde retomar.
> Item resolvido SAI daqui — vai para o CHANGELOG (se foi entrega) e/ou para o log do dia.
> Médio e longo prazo NÃO ficam aqui — ficam no ROADMAP.

---

## Versão Atual
**[0.5.0]** — 2026-12-22 — Golden set estratificado: 60 casos (45 ativos, 15 pendentes) contra três referências congeladas em `test/referencias/`, portão por `status` (DEC-010). **O motor não mudou**: esta versão instala o instrumento que enxerga os defeitos FIX-007 a FIX-010; a correção é a WO 0008. Versão anterior [0.4.4] (transparência na tabela) no CHANGELOG.

## ✅ Funcionando
- **GUI usa o motor v2** — `main.py` importa `matching_engine.py` e `spreadsheet_loader.py` de `UTILITÁRIOS/`; nada de motor embutido restando (WO 0005, 2026-09-05).
- **Motor v2 modular (`matching_engine.py`)** — puro Python, sem PySide6, testável isoladamente.
- **Score ponderado (DEC-002)**: token_sort + WRatio + cobertura de tokens + medida como campo discriminante. Nota alta agora = semelhança real.
- **Medida como campo discriminante (DEC-005)**: bônus se coincide, **penalidade forte se diverge** (27 medidas distintas nos dados reais → discrimina de verdade).
- **Guarda de código ausente (DEC-006)**: arquivo com código de referência claro que não existe na planilha → NÃO casa (evita `39184`→`39182`). Só atua quando a planilha tem códigos.
- **Código não ancora em medida simples**: `33X57` e `50MT²` ficam fora da extração de código (FIX-004). **Só esses formatos** — medida de três componentes e unidade colada ainda vazam (FIX-007, em ❌).
- **Match por código bidirecional** (P1) — resolve `PR70671↔PR7067`, `R70181↔R7018`.
- **Sufixos compostos** (`(A)v2`) detectados e reescritos preservando ordem.
- **Golden set + harness** (`UTILITÁRIOS/test_matching.py`): **45/45 ativos** contra `test/referencias/{pisos,portas,iluminacao}.csv`, mais **15 pendentes que falham de propósito** (defeitos conhecidos). Roda **sem argumentos** e devolve 0/1/2. Chave é o `Interno` (DEC-008); texto de matching composto pelo harness (DEC-010). **Verde significa "não regrediu", não "está certo".**
- (Herdado da GUI, agora 0.4.4) carregamento CSV/XLSX, 5 ações, log+desfazer, sufixos configuráveis, persistência.
- **Transparência do match na tabela** — coluna "Por quê" (resumo por método + tooltip com os componentes do score, na célula e no Score), alerta âmbar de ambiguidade sem mexer no checkbox, e aba "Sem correspondência" agrupada por motivo com contagem (WO 0006, 2026-09-05). Ambiguidade fim-a-fim ainda sem verificação de instrumento — a referência congelada tem 0 casos ambíguos.

## 🔧 Em Progresso
- **Correção do motor (WO 0008)** — ainda não escrita. É a próxima frente de código; ver ❌ e o backlog.

## ❌ Quebrado / Com Problema
- **16,4% de erro em Portas e Janelas** *[medido por instrumento, 2026-09-23, refeito em 2026-12-22]*: 23 de 140 arquivos de 4 campos recebem a linha errada, com score 100 e método `código`. São 15 produtos cadastrados que casam com outro produto e 8 não cadastrados que deveriam ficar sem match. Em Pisos: 0 de 112. Causas: FIX-007 (22 casos) e FIX-010 (1 caso), agravadas por FIX-008. **Não usar a ferramenta para renomear Portas e Janelas sem conferir linha a linha.**
- **Código curto ou com ponto invisível (FIX-009)**: 37 dos 97 códigos do catálogo de Portas e Janelas não são extraídos.
- **`Nome Imagem` corrompida em 3 das 6 planilhas CSV** (001 Elétricos, 010 Portas e Janelas, 012 Impermeabilizantes): todas as linhas terminam na mesma descrição. A GUI deixa escolher essa coluna sem avisar. O conserto da fórmula é do dono, na planilha.
- **O harness mede uma configuração que a GUI ainda não tem**: ele compõe `Marca + Interno + Código Referência + Descrição`; a GUI usa UMA coluna escolhida. 45/45 não garante o comportamento da tela.
- **Cobertura das imagens reais**: a pasta tem **1.179** imagens; o inventário classificou **341**. `sonda_prod_imagens.py` e `inventario_golden.py` só leem um nível de subpasta e só planilhas `.csv`.
- **Pesos não calibrados formalmente**: os pesos atuais (`PesosScore`) passam no golden set, mas não foram otimizados; valores são razoáveis, não ótimos.

## 📋 Backlog (curto prazo — itens acionáveis)
- [ ] **WO 0008 — corrigir FIX-007 → 008 → 010 → 009**, em red-green: cada `pendente` resolvido vira `ativo` no mesmo commit.
- [ ] Fazer sonda e inventário lerem subpastas em qualquer nível e planilhas `.xls`, e reclassificar as 838 imagens não vistas (509 só em `Pisos-antigo`, 228 em `Portas e Janelas-antigo`).
- [ ] Usar `SCHNEIDER.xls` como quarta referência (8 imagens; a verdade dos casos ainda não foi curada).
- [ ] Remover `test/planilha_referencia.csv`, órfã desde a 0.5.0 (nenhum código a lê).
- [ ] Dois thresholds separados (exibição × seleção) na UI.
- [ ] Tornar `PesosScore` editável/persistível na aba Configurações.
- [ ] **[espera o dono] Colar as Instruções no painel do Projeto**: o conteúdo atual de `INSTRUCOES-DO-PROJETO.md`. A fusão do KCM só fecha com isso; até lá o painel manda rodar o teste com argumentos, que sai com erro 2.
- [ ] Corrigir GLOSSARY («Código interno») e CONTEXT («não usa código interno do sistema»): dizem que o `Interno` não aparece nos nomes, mas em `Pisos` e `Portas e Janelas` 252 de 255 arquivos o trazem no segundo campo *[medido por instrumento]*. Fazer junto da WO 0008, que decide se o motor passa a usá-lo.
- [ ] **Conferir com o dono o arquivo `EMBULED - EB80381 - ... APARECIDA`**: dois arquivos usam `EB80381`, mas no catálogo esse código é ESPERANCA e APARECIDA é `EB80383`. Provável erro no nome do arquivo *[deduzido]*.
- [ ] **Rebaselinar o "auto-match 80/80".** Aquele número era contra um export de 80 linhas que não existe mais; a referência de hoje tem 119. Enquanto não for remedido, não citar 80/80 como estado atual.
- [ ] Ampliar o golden set com um caso de código de zero à esquerda cuja coluna de matching seja **puramente numérica** — o texto composto do harness sempre tem letras e não exercita o FIX-005.

## 🚨 Alarme do método C (DEC-011)
Contado desde 2026-12-22: erros que chegaram a um commit — por WO **0**, por bloco **0**; WOs seguidas paradas por conteúdo **0**. Um erro, ou duas paradas seguidas, suspende o método.

## 💬 Última conversa
**2026-12-22 (Conversa 2, chat com a pasta vinculada):** push de `2f9aa66` confirmado no GitHub e golden set 45/45 na VM do chat. Fundido o KCM v1.122.0 → v1.173.0 e adotado o método C (DEC-011). Publicação pela **WO 0009**, que também roda o teste no Windows pela primeira vez na 0.5.0. O número 0007 está queimado e o **0008 segue reservado à correção do motor**, a próxima frente. Os fechos anteriores estão nos logs dos respectivos dias.
