# STATUS.md — Estado Atual

> Arquivo **rolante**: descreve só o AGORA. O assistente lê no início para saber onde retomar.
> Item resolvido SAI daqui — vai para o CHANGELOG (se foi entrega) e/ou para o log do dia.
> Médio e longo prazo NÃO ficam aqui — ficam no ROADMAP.

---

## Versão Atual
**[1.0.1]** — 2026-12-29 — Não cai mais ao escanear duas vezes nem ao fechar durante uma ação (FIX-015); o sufixo sai como está escrito (DEC-023). Versão anterior [1.0.0] no CHANGELOG.

## ✅ Funcionando
- **GUI usa o motor v2** — `main.py` importa `matching_engine.py` e `spreadsheet_loader.py` de `UTILITÁRIOS/`; nada de motor embutido restando (WO 0005, 2026-09-05).
- **Motor v2 modular (`matching_engine.py`)** — puro Python, sem PySide6, testável isoladamente.
- **Score ponderado (DEC-002)**: token_sort + WRatio + cobertura de tokens + medida como campo discriminante. Nota alta agora = semelhança real.
- **Medida como campo discriminante (DEC-005)**: bônus se coincide, **penalidade forte se diverge** (27 medidas distintas nos dados reais → discrimina de verdade).
- **Guarda de código ausente (DEC-006)**: arquivo com código de referência claro que não existe na planilha → NÃO casa (evita `39184`→`39182`). Só atua quando a planilha tem códigos.
- **Código declarado em campo próprio** (`MARCA - INTERNO - CÓDIGO - DESCRIÇÃO`): casa por igualdade, inclusive código curto (`191`) ou com ponto (`A402.0`). Se não existe no catálogo, o arquivo fica sem match, sem resgate por número da descrição (DEC-012).
- **Medida e especificação não ancoram**: `85X215X60`, `80X80CM`, `3000K`, `1XE27`, `1FIXA`, `35M2`, `30MA`, `3P16A` (FIX-004, FIX-007, FIX-010, FIX-013).
- **Código truncado, nos dois sentidos, só pelo começo** — `PR70671↔PR7067`, `R70181↔R7018` (FIX-001, FIX-008).
- **Sufixos compostos** (`(A)v2`) detectados e reescritos preservando ordem. Sai o que está em «Reescrever como», com espaço ou sem (FIX-016, DEC-023).
- **Uma coisa de cada vez**: escanear e agir esperam um ao outro, e a janela não fecha no meio de uma ação (FIX-015).
- **Golden set + harness** (`UTILITÁRIOS/test_matching.py`): **106/106 ativos** contra `test/referencias/{pisos,portas,iluminacao,schneider}.csv`, **0 pendentes**. Confere também o aviso de ambíguo, faltando ou sobrando. Roda **sem argumentos** e devolve 0/1/2. Chave é o `Interno` (DEC-008); texto de matching composto pelo harness (DEC-010). **Verde significa "não regrediu", não "está certo".**
- **Texto de matching automático na GUI** — opção padrão de «Col. matching»; a escolha manual continua valendo e fica salva (DEC-013).
- **Aviso de coluna corrompida** na GUI, com «Não» por padrão: dispara em 001, 010 e 012, e não em 007 e 011 *[medido por instrumento]*.
- **Linha sem descrição na coluna do novo nome**: usa o texto montado; se a planilha não tem descrição nenhuma, mantém o nome do arquivo. Célula âmbar, `⚠` em «Por quê» e contagem na barra de status (DEC-015).
- **Teste da janela** (`UTILITÁRIOS/test_gui.py`), sem monitor, saída 0/1. 63 conferências; cobre também a tabela ordenada, os sufixos, o `config.json` antigo e a varredura em andamento. Não cobre a aparência.
- **Teste das ações** (`UTILITÁRIOS/test_actions.py`): 77 conferências com arquivos de verdade em pasta temporária, pelo conteúdo. Cobre as 5 ações, o desfazer e o caminho pela janela. Não cobre arquivo aberto em outro programa, pasta de rede nem mover entre discos.
- **Tabela acompanha as ações**: depois de agir ou desfazer, «Nome original» e a dica com o caminho mostram o arquivo como está no disco. Marcações e nomes editados à mão ficam. Dá para encadear ações sem escanear de novo (DEC-016).
- **Desfazer** devolve nome e pasta do último lote, conta o que voltou e diz o que não voltou. Remove as pastas que a ação criou, se ficaram vazias. Cópias não são apagadas (FIX-012).
- **Executável** (`dist\OrganizadorArquivos.exe`, de 2026-12-29, 18:23): é o da **1.0.0**, com os defeitos corrigidos na 1.0.1. **Precisa ser gerado de novo pelo dono.** O build da 1.0.1 abre no Linux, sem monitor, e atualiza uma cópia do `config.json` *[medido por instrumento]*.
- (Herdado da GUI, agora 0.4.4) carregamento CSV/XLSX/XLS, 5 ações, log+desfazer, sufixos configuráveis, persistência.
- **Transparência do match na tabela** — coluna "Por quê" (resumo por método + tooltip com os componentes do score, na célula e no Score), alerta âmbar de ambiguidade sem mexer no checkbox, e aba "Sem correspondência" agrupada por motivo com contagem (WO 0006, 2026-09-05). Ambiguidade provada de ponta a ponta desde a 0.11.0, no golden set e no teste da janela.

## 🔧 Em Progresso
- **Piloto do dono**: `teste-piloto\` na pasta-pai, com o `ROTEIRO.md`. Conferido de novo em 2026-12-29, às 19:30: sem rastro de uso *[medido por instrumento]*. Fazer com o `.exe` da 1.0.1.
- **Descanso** (DEC-021): depois do piloto.

## ❌ Quebrado / Com Problema
- **A aba Log fica lenta em lote grande** *[medido por instrumento, 2026-12-29, na nuvem, com 4 ms a mais por arquivo]*: 374 arquivos em 7 s; 1.500 em 83 s, contra 19 s sem o ajuste automático da largura das colunas a cada linha (`ResizeToContents`). Já era assim. Os arquivos não correm risco; a janela é que demora a responder.
- **Coluna `Descrição` como matching na GUI é fraca** *[medido por instrumento, 2026-12-22]*: em Portas e Janelas, 82 de 140 arquivos ficam sem o match que deveriam ter e 1 casa com a linha errada (`1810.1` → `1810.2`), porque ela não traz o código em campo próprio. Com `Código Referência` ou `Nome Imagem`: 0 erros. **Usar o automático.**
- **Código repetido no catálogo** *[medido por instrumento]*: `PR12118` (27351 caixa, 27385 unidade) e `2504-A` (27309 piso, 27371 soleira) em Pisos; `1404010809` (28556, 2,5W/M; 29230, 12W/M) em Elétricos e `1698` (25616 fenda, 25617 phillips) em Ferramentas. A descrição decide os 13 arquivos de hoje, todos certos. Sem palavra que diferencie, fica a primeira linha. O aviso de ambíguo aparece nos dois casos.
- **`Nome Imagem` corrompida em 3 das 6 planilhas CSV** (001 Elétricos, 010 Portas e Janelas, 012 Impermeabilizantes): todas as linhas terminam na mesma descrição. O matching não depende mais dela, e a GUI avisa se ela for usada como novo nome. O conserto da fórmula é do dono, na planilha.
- **Ferramentas de medição limitadas**: `sonda_prod_imagens.py` e `inventario_golden.py` só leem um nível de subpasta e planilhas `.csv`. As 8 imagens de `SCHNEIDER`, que faltavam, foram medidas na 0.13.0 (FIX-013).
- **Pesos não calibrados formalmente**: os pesos atuais (`PesosScore`) passam no golden set, mas não foram otimizados; valores são razoáveis, não ótimos.

## 📋 Backlog (curto prazo — itens acionáveis)
- [ ] Prints para o README: a tabela depois de escanear, com um aviso âmbar visível, e a janela de confirmação.
- [ ] **O dono olha duas imagens**: `HB - 28767 - P6486` diz 2 folhas e a foto parece ter 4; `KARINA - 29335 - 75014 … ONIX PINK` é bege na peça e rosa no ambiente *[visto pelo assistente, em miniatura]*.
- [ ] Aba Log: ajustar a largura das colunas uma vez, no fim do lote.
- [ ] Perguntar ao dono: `(A)v2` sai como `(Ambiente) _v2`, com espaço antes do `_`. Fica assim ou vira `(Ambiente)_v2`? E `v2` continua `_v2` de fábrica, ou sai `v2`, como a face (DEC-023)?
- [ ] Perguntar ao dono: a varredura pega qualquer tipo de arquivo, e um PDF com código também entra para renomear. É o desejado?
- [ ] Conferir as licenças das bibliotecas antes de distribuir o `.exe` a terceiros (DEC-020).

## 🚨 Alarme do método C (DEC-011)
Contado desde 2026-12-22: erros que chegaram a um commit — por WO **0**, por bloco **0**; WOs seguidas paradas por conteúdo **0**. Um erro, ou duas paradas seguidas, suspende o método.

## 💬 Última conversa
**2026-12-29 (Conversa 4, chat com a pasta vinculada):** publicação da 1.0.0 conferida; piloto ainda sem rastro. O dono revogou o `_face2` de fábrica (DEC-023). 1.0.1 escrita e testada: FIX-015 e FIX-016 resolvidos. Falta o dono publicar, gerar o `.exe` e fazer o piloto.
