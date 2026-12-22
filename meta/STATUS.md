# STATUS.md — Estado Atual

> Arquivo **rolante**: descreve só o AGORA. O assistente lê no início para saber onde retomar.
> Item resolvido SAI daqui — vai para o CHANGELOG (se foi entrega) e/ou para o log do dia.
> Médio e longo prazo NÃO ficam aqui — ficam no ROADMAP.

---

## Versão Atual
**[0.6.0]** — 2026-12-22 — O motor lê o código no campo próprio do nome e deixa de ancorar em medida, especificação e pedaço de outro código (DEC-012; FIX-007 a FIX-010 resolvidos). Portas e Janelas: de 23 erros em 140 para **0** *[medido por instrumento]*. Golden set com 81 casos ativos e nenhum pendente. Versão anterior [0.5.0] (golden set estratificado) no CHANGELOG.

## ✅ Funcionando
- **GUI usa o motor v2** — `main.py` importa `matching_engine.py` e `spreadsheet_loader.py` de `UTILITÁRIOS/`; nada de motor embutido restando (WO 0005, 2026-09-05).
- **Motor v2 modular (`matching_engine.py`)** — puro Python, sem PySide6, testável isoladamente.
- **Score ponderado (DEC-002)**: token_sort + WRatio + cobertura de tokens + medida como campo discriminante. Nota alta agora = semelhança real.
- **Medida como campo discriminante (DEC-005)**: bônus se coincide, **penalidade forte se diverge** (27 medidas distintas nos dados reais → discrimina de verdade).
- **Guarda de código ausente (DEC-006)**: arquivo com código de referência claro que não existe na planilha → NÃO casa (evita `39184`→`39182`). Só atua quando a planilha tem códigos.
- **Código declarado em campo próprio** (`MARCA - INTERNO - CÓDIGO - DESCRIÇÃO`): casa por igualdade, inclusive código curto (`191`) ou com ponto (`A402.0`). Se não existe no catálogo, o arquivo fica sem match, sem resgate por número da descrição (DEC-012).
- **Medida e especificação não ancoram**: `85X215X60`, `80X80CM`, `3000K`, `1XE27`, `1FIXA`, `35M2` (FIX-004, FIX-007, FIX-010).
- **Código truncado, nos dois sentidos, só pelo começo** — `PR70671↔PR7067`, `R70181↔R7018` (FIX-001, FIX-008).
- **Sufixos compostos** (`(A)v2`) detectados e reescritos preservando ordem.
- **Golden set + harness** (`UTILITÁRIOS/test_matching.py`): **81/81 ativos** contra `test/referencias/{pisos,portas,iluminacao}.csv`, **0 pendentes**. O motor da 0.5.0 faz 51/81 nos mesmos casos. Roda **sem argumentos** e devolve 0/1/2. Chave é o `Interno` (DEC-008); texto de matching composto pelo harness (DEC-010). **Verde significa "não regrediu", não "está certo".**
- (Herdado da GUI, agora 0.4.4) carregamento CSV/XLSX, 5 ações, log+desfazer, sufixos configuráveis, persistência.
- **Transparência do match na tabela** — coluna "Por quê" (resumo por método + tooltip com os componentes do score, na célula e no Score), alerta âmbar de ambiguidade sem mexer no checkbox, e aba "Sem correspondência" agrupada por motivo com contagem (WO 0006, 2026-09-05). Ambiguidade fim-a-fim ainda sem verificação de instrumento — a referência congelada tem 0 casos ambíguos.

## 🔧 Em Progresso
- _(nada em progresso)_

## ❌ Quebrado / Com Problema
- **Coluna `Descrição` como matching na GUI é fraca** *[medido por instrumento, 2026-12-22]*: em Portas e Janelas, 82 de 140 arquivos ficam sem o match que deveriam ter e 1 casa com a linha errada (`1810.1` → `1810.2`), porque ela não traz o código em campo próprio. Com `Código Referência` ou `Nome Imagem`: 0 erros. **Usar uma dessas duas.**
- **Código repetido no catálogo de Pisos** *[medido por instrumento]*: `PR12118` (27351 caixa, 27385 unidade) e `2504-A` (27309 piso, 27371 soleira). O motor fica com a primeira linha sem avisar; atinge 13 imagens de `Pisos-antigo`.
- **`Nome Imagem` corrompida em 3 das 6 planilhas CSV** (001 Elétricos, 010 Portas e Janelas, 012 Impermeabilizantes): todas as linhas terminam na mesma descrição. A GUI deixa escolher essa coluna sem avisar. O conserto da fórmula é do dono, na planilha.
- **O harness mede uma configuração que a GUI ainda não tem**: ele compõe `Marca + Interno + Código Referência + Descrição`; a GUI usa UMA coluna escolhida. O teste verde não garante o comportamento da tela; em 2026-12-22 a tela foi rodada por script com as 142 imagens de Portas e Janelas e bateu.
- **Ferramentas de medição limitadas**: `sonda_prod_imagens.py` e `inventario_golden.py` só leem um nível de subpasta e planilhas `.csv`. A medição da WO 0008 leu 1.171 das 1.179 imagens por script avulso; faltam as 8 de `SCHNEIDER`.
- **Pesos não calibrados formalmente**: os pesos atuais (`PesosScore`) passam no golden set, mas não foram otimizados; valores são razoáveis, não ótimos.

## 📋 Backlog (curto prazo — itens acionáveis)
- [ ] Marcar como ambíguo o arquivo cujo código existe em duas linhas do catálogo. Seria o primeiro caso real de ambiguidade.
- [ ] Trocar `Nome Imagem` corrompida por texto composto na GUI (ver IDEAS, 2026-12-22).
- [ ] Fazer sonda e inventário lerem subpastas em qualquer nível e planilhas `.xls`.
- [ ] Usar `SCHNEIDER.xls` como quarta referência (8 imagens; a verdade dos casos ainda não foi curada).
- [ ] Remover `test/planilha_referencia.csv`, órfã desde a 0.5.0 (nenhum código a lê).
- [ ] Dois thresholds separados (exibição × seleção) na UI.
- [ ] Tornar `PesosScore` editável/persistível na aba Configurações.
- [ ] **Conferir com o dono o arquivo `EMBULED - EB80381 - ... APARECIDA`**: dois arquivos usam `EB80381`, mas no catálogo esse código é ESPERANCA e APARECIDA é `EB80383`. Provável erro no nome do arquivo *[deduzido]*.
- [ ] **Rebaselinar o "auto-match 80/80".** Aquele número era contra um export de 80 linhas que não existe mais; a referência de hoje tem 119. Enquanto não for remedido, não citar 80/80 como estado atual.
- [ ] Ampliar o golden set com um caso de código de zero à esquerda cuja coluna de matching seja **puramente numérica** — o texto composto do harness sempre tem letras e não exercita o FIX-005.

## 🚨 Alarme do método C (DEC-011)
Contado desde 2026-12-22: erros que chegaram a um commit — por WO **0**, por bloco **0**; WOs seguidas paradas por conteúdo **0**. Um erro, ou duas paradas seguidas, suspende o método.

## 💬 Última conversa
**2026-12-22 (Conversa 2, chat com a pasta vinculada):** fusão do KCM v1.173.0 fechada: WO 0009 no commit `d12b10f`, golden set 45/45 no Windows, Instruções coladas no painel *[medido: o painel chegou com o texto novo]*. Em seguida, a correção do motor (DEC-012, versão 0.6.0), gravada pelo chat e publicada pela **WO 0008**. Próxima frente sugerida: a GUI compor o texto de matching, para a tela não depender de uma coluna que pode estar corrompida.
