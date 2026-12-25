# STATUS.md — Estado Atual

> Arquivo **rolante**: descreve só o AGORA. O assistente lê no início para saber onde retomar.
> Item resolvido SAI daqui — vai para o CHANGELOG (se foi entrega) e/ou para o log do dia.
> Médio e longo prazo NÃO ficam aqui — ficam no ROADMAP.

---

## Versão Atual
**[0.13.0]** — 2026-12-23 — Abre planilha `.xls`, com a coluna `Código` valendo como Interno (DEC-019), e corrige unidade elétrica lida como código (FIX-013). Versão anterior [0.12.0] (a descrição desfaz o empate de código, DEC-018) no CHANGELOG.

## ✅ Funcionando
- **GUI usa o motor v2** — `main.py` importa `matching_engine.py` e `spreadsheet_loader.py` de `UTILITÁRIOS/`; nada de motor embutido restando (WO 0005, 2026-09-05).
- **Motor v2 modular (`matching_engine.py`)** — puro Python, sem PySide6, testável isoladamente.
- **Score ponderado (DEC-002)**: token_sort + WRatio + cobertura de tokens + medida como campo discriminante. Nota alta agora = semelhança real.
- **Medida como campo discriminante (DEC-005)**: bônus se coincide, **penalidade forte se diverge** (27 medidas distintas nos dados reais → discrimina de verdade).
- **Guarda de código ausente (DEC-006)**: arquivo com código de referência claro que não existe na planilha → NÃO casa (evita `39184`→`39182`). Só atua quando a planilha tem códigos.
- **Código declarado em campo próprio** (`MARCA - INTERNO - CÓDIGO - DESCRIÇÃO`): casa por igualdade, inclusive código curto (`191`) ou com ponto (`A402.0`). Se não existe no catálogo, o arquivo fica sem match, sem resgate por número da descrição (DEC-012).
- **Medida e especificação não ancoram**: `85X215X60`, `80X80CM`, `3000K`, `1XE27`, `1FIXA`, `35M2`, `30MA`, `3P16A` (FIX-004, FIX-007, FIX-010, FIX-013).
- **Código truncado, nos dois sentidos, só pelo começo** — `PR70671↔PR7067`, `R70181↔R7018` (FIX-001, FIX-008).
- **Sufixos compostos** (`(A)v2`) detectados e reescritos preservando ordem.
- **Golden set + harness** (`UTILITÁRIOS/test_matching.py`): **106/106 ativos** contra `test/referencias/{pisos,portas,iluminacao,schneider}.csv`, **0 pendentes**. Confere também o aviso de ambíguo, faltando ou sobrando. Roda **sem argumentos** e devolve 0/1/2. Chave é o `Interno` (DEC-008); texto de matching composto pelo harness (DEC-010). **Verde significa "não regrediu", não "está certo".**
- **Texto de matching automático na GUI** — opção padrão de «Col. matching»; a escolha manual continua valendo e fica salva (DEC-013).
- **Aviso de coluna corrompida** na GUI, com «Não» por padrão: dispara em 001, 010 e 012, e não em 007 e 011 *[medido por instrumento]*.
- **Linha sem descrição na coluna do novo nome**: usa o texto montado; se a planilha não tem descrição nenhuma, mantém o nome do arquivo. Célula âmbar, `⚠` em «Por quê» e contagem na barra de status (DEC-015).
- **Teste da janela** (`UTILITÁRIOS/test_gui.py`), sem monitor, saída 0/1. Cobre também a tabela ordenada. Não cobre a aparência.
- **Teste das ações** (`UTILITÁRIOS/test_actions.py`): 62 conferências com arquivos de verdade em pasta temporária, pelo conteúdo. Cobre as 5 ações, o desfazer e o caminho pela janela. Não cobre arquivo aberto em outro programa, pasta de rede nem mover entre discos.
- **Tabela acompanha as ações**: depois de agir ou desfazer, «Nome original» e a dica com o caminho mostram o arquivo como está no disco. Marcações e nomes editados à mão ficam. Dá para encadear ações sem escanear de novo (DEC-016).
- **Desfazer** devolve nome e pasta do último lote, conta o que voltou e diz o que não voltou. Cópias não são apagadas (FIX-012).
- (Herdado da GUI, agora 0.4.4) carregamento CSV/XLSX/XLS, 5 ações, log+desfazer, sufixos configuráveis, persistência.
- **Transparência do match na tabela** — coluna "Por quê" (resumo por método + tooltip com os componentes do score, na célula e no Score), alerta âmbar de ambiguidade sem mexer no checkbox, e aba "Sem correspondência" agrupada por motivo com contagem (WO 0006, 2026-09-05). Ambiguidade provada de ponta a ponta desde a 0.11.0, no golden set e no teste da janela.

## 🔧 Em Progresso
- _(nada em progresso)_

## ❌ Quebrado / Com Problema
- **Coluna `Descrição` como matching na GUI é fraca** *[medido por instrumento, 2026-12-22]*: em Portas e Janelas, 82 de 140 arquivos ficam sem o match que deveriam ter e 1 casa com a linha errada (`1810.1` → `1810.2`), porque ela não traz o código em campo próprio. Com `Código Referência` ou `Nome Imagem`: 0 erros. **Usar o automático.**
- **Código repetido no catálogo** *[medido por instrumento]*: `PR12118` (27351 caixa, 27385 unidade) e `2504-A` (27309 piso, 27371 soleira) em Pisos; `1404010809` (28556, 2,5W/M; 29230, 12W/M) em Elétricos e `1698` (25616 fenda, 25617 phillips) em Ferramentas. A descrição decide os 13 arquivos de hoje, todos certos. Sem palavra que diferencie, fica a primeira linha. O aviso de ambíguo aparece nos dois casos.
- **`Nome Imagem` corrompida em 3 das 6 planilhas CSV** (001 Elétricos, 010 Portas e Janelas, 012 Impermeabilizantes): todas as linhas terminam na mesma descrição. O matching não depende mais dela, e a GUI avisa se ela for usada como novo nome. O conserto da fórmula é do dono, na planilha.
- **Arquivos renomeados antes da 0.9.0 podem ter nome trocado**, se a tabela foi ordenada antes da ação (FIX-011). *[não verificado: nada no nome denuncia a troca; só olhando a imagem]*
- **O executável esquece as preferências**: `CONFIG_FILE` sai de `__file__`, que no `--onefile` é uma pasta temporária nova a cada abertura *[medido por instrumento, no Linux]*. O certo é usar a pasta do executável.
- **O comentário de build no fim do `main.py` está errado**: sem `--paths UTILITÁRIOS`, o executável gerado não abre (`No module named 'matching_engine'`) *[medido por instrumento, no Linux]*. Vale desde que o motor saiu do `main.py` (WO 0005, 2026-09-05) *[deduzido]*. README, CLAUDE e CONTEXT já trazem o comando certo, com o qual ele abre e leva o `xlrd`. No Windows ainda não foi gerado.
- **Ferramentas de medição limitadas**: `sonda_prod_imagens.py` e `inventario_golden.py` só leem um nível de subpasta e planilhas `.csv`. A medição da WO 0008 leu 1.171 das 1.179 imagens por script avulso; faltam as 8 de `SCHNEIDER`.
- **Pesos não calibrados formalmente**: os pesos atuais (`PesosScore`) passam no golden set, mas não foram otimizados; valores são razoáveis, não ótimos.

## 📋 Backlog (curto prazo — itens acionáveis)
- [ ] Consertar o executável: preferências na pasta do `.exe` e o comentário de build do `main.py`.
- [ ] Prints para o README: a tabela depois de escanear, com um aviso âmbar visível, e a janela de confirmação.
- [ ] `LICENSE`: o repositório é legível sem senha e não tem licença. A escolha é do dono.
- [ ] Circular do KCM de 2026-12-25 (passo manual com o comando pronto), na pasta-pai: o dono decide se entra no CEREBRO.
- [ ] Desfazer não remove as subpastas vazias que a ação criou.
- [ ] Fazer sonda e inventário lerem subpastas em qualquer nível e planilhas `.xls`.
- [ ] Remover `test/planilha_referencia.csv`, órfã desde a 0.5.0 (nenhum código a lê).
- [ ] Dois thresholds separados (exibição × seleção) na UI.
- [ ] Tornar `PesosScore` editável/persistível na aba Configurações.
- [ ] **Conferir com o dono o arquivo `EMBULED - EB80381 - ... APARECIDA`**: dois arquivos usam `EB80381`, mas no catálogo esse código é ESPERANCA e APARECIDA é `EB80383`. Provável erro no nome do arquivo *[deduzido]*.
- [ ] **Rebaselinar o "auto-match 80/80".** Aquele número era contra um export de 80 linhas que não existe mais; a referência de hoje tem 119. Enquanto não for remedido, não citar 80/80 como estado atual.
- [ ] Ampliar o golden set com um caso de código de zero à esquerda cuja coluna de matching seja **puramente numérica** — o texto composto do harness sempre tem letras e não exercita o FIX-005.

## 🚨 Alarme do método C (DEC-011)
Contado desde 2026-12-22: erros que chegaram a um commit — por WO **0**, por bloco **0**; WOs seguidas paradas por conteúdo **0**. Um erro, ou duas paradas seguidas, suspende o método.

## 💬 Última conversa
**2026-12-25 (Conversa 2, chat com a pasta vinculada):** 0.13.0 conferida (`7e58862`, publicada pelo bloco). README escrito; ao testar os comandos dele, achado que o executável não abria com o comando documentado. Próxima frente sugerida: consertar o executável.
