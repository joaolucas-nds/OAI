# IDEAS.md — Brainstorm e Visão

> **Segundo cérebro** do projeto. Captura TUDO que for mencionado, mesmo solto ou no meio de outro assunto.
> Nunca perde: ideia implementada vai para «Concluídas»; ideia recusada vai para «Descartadas» com o motivo.
> Separar por autor (você × assistente) ajuda a lembrar de onde veio cada coisa.

---

## 💡 Ideias Ativas — Usuário
### 2026-05 — Duplicação controlada em múltiplos destinos
Renomear por uma coluna, copiar para pasta por material, e depois mover para outra pasta por marca — liberdade de encadear ações sobre o mesmo arquivo. Aceito como caso de uso legítimo (log registra todos os destinos). Parcialmente atendido pelas 5 ações; falta um modo "encadear ações" numa só passada. Desde a 0.10.0 dá para encadear à mão, uma ação depois da outra, sem escanear de novo (DEC-016).

### 2026-05 — Organização "flat" por GRUPO + busca por filtro
Em vez de pastas profundas (marca→tipo→…), jogar tudo numa pasta por GRANDE GRUPO (PISOS, LOUÇAS) e achar por filtro de nome. O nome `Marca - Código - Descrição` já ordena por marca. Influencia o design: pasta-destino é opcional e rasa, não hierárquica.

### 2026-05 — ID interno como "caixa" de metadados dos arquivos
Desejo de marcar todos os arquivos de um produto com o código interno do sistema (não no nome), para achar tudo de um produto de uma vez. Esbarra na limitação do Windows (não há campo de metadado fácil/portável). Ideia em aberto — possível via sidecar (`.json`/`.txt` por arquivo) ou tag NTFS (frágil). Não decidido.

### 2026-05 — Limpeza dos marcadores `* # +` na origem
O usuário pretende remover os marcadores de descontinuado da planilha/arquivos mais tarde. Enquanto não remove, a ferramenta já os ignora (`limpar_valor_planilha`).

---

## 🤖 Ideias Ativas — Assistente
### 2026-05-31 — Scoring por TF-IDF + cosseno (evolução do fuzzy)
Tokens como PISO, CX, RETIF, MT² aparecem em quase todas as linhas e não ajudam a distinguir; o modelo/medida (`32HDA60`, `70X70`) é que discrimina. TF-IDF dá peso baixo ao comum e alto ao raro; cosseno mede semelhança ignorando ordem. Mais robusto que qualquer scorer do RapidFuzz para catálogo. Registrado como evolução pós-v2 (o v2 usa score ponderado mais simples primeiro).

### 2026-05-31 — Threshold de exibição ≠ threshold de seleção
Mostrar matches fracos (para revisão) sem selecioná-los automaticamente. Dois controles separados.

### 2026-05-31 — Modo "encadear ações" numa passada
UI para definir uma sequência (renomear → copiar p/ material → mover p/ marca) e executar de uma vez, com log de todos os destinos. Atende diretamente a ideia de duplicação controlada do usuário.

### 2026-05-31 — Normalização de sinônimos/abreviações
Dicionário configurável: RETAN→RETANGULAR, BR→BRANCO, POL→POLIDO. Expandir abreviações antes do fuzzy aumenta o acerto sem inflar score.

### 2026-05-31 (2ª sessão) — Calibração formal de pesos (futuro)
Os pesos de `PesosScore` passam no golden set mas não são ótimos. Com um golden set maior, dá para fazer busca em grade (grid search) ou otimização para achar os pesos que maximizam acerto. Vira possível tarefa quando o golden set crescer.

### 2026-12-29 — Guardar o log em disco
Hoje o log some ao fechar, e com ele o desfazer: quem percebe um nome errado no dia seguinte não tem como voltar. Gravar cada lote ao lado do `.exe` e oferecer desfazer o último ao reabrir. Também limita o dano de uma queda de energia no meio da ação. É a melhoria que mais protege os arquivos.

### 2026-12-22 — Escolher entre as candidatas na própria tabela
Quando o código serve a duas linhas, deixar trocar a linha escolhida com um clique, em vez de corrigir o «Novo nome» à mão. A lista das outras linhas já existe (`Resultado.empatadas`, DEC-017).

### 2026-05-31 (2ª sessão) — UX de revisão (pesquisa)
Padrões coletados: barra de ações contextual flutuante ao selecionar linhas (Jira/ClickUp), colunas-âncora fixas (pinned) ao rolar horizontalmente, edição inline com confirmação clara, feedback visual + undo para operações em massa. Aplicar quando reformar a GUI.

---

## ✅ Concluídas
> Ideia que virou realidade. Mantida aqui para histórico (com referência à versão/decisão).
- **O programa escreve o sufixo como está no campo, sem inventar `_`** (ideia do dono) — implementado na 1.0.1 (DEC-023).
- **Ignorar `Thumbs.db` e `desktop.ini` na varredura** — implementado na 1.0.1. Escolher tipos de arquivo depende da resposta do dono sobre PDF.
- **Testes e exemplos reais para calibrar o acerto** (ideia do dono) — golden set, desde a 0.4.0 (DEC-008, DEC-010).
- **Variações de piso: ambiente `(A)`, `v2`, face e combinações como `(A)v2`** (ideia do dono) — detectadas e reescritas em ordem / ver DEC-004.
- **Mostrar o "porquê" do match na tabela** — implementado em 0.4.4 (DEC-009).
- **Alerta de ambiguidade (a "luz amarela" do dono)** — implementado para semelhança (DEC-009) e código repetido (DEC-017). Escolher entre as candidatas segue como ideia ativa.
- **Medida como campo discriminante com penalidade** — implementado (DEC-005): 27 medidas distintas em 80 linhas.
- **Guarda de código ausente** (decisão do dono) — implementada (DEC-006); o grupo "Código não cadastrado" aparece na aba «Sem correspondência» (DEC-009).
- **Match hierárquico código→fuzzy** — implementado / ver DEC-001.
- **Sufixos configuráveis e persistidos** — implementado em 0.3.x / ver DEC-004.
- **Match por código bidirecional** — implementado em 0.3.1 / ver FIX-001.
- **Ignorar `* # +` da planilha** — implementado em 0.3.1.
- **5 ações de arquivo com preview e log** — implementado / ver DEC-003.
- **Teste das ações e do desfazer sobre arquivos de verdade** — implementado na 0.9.1 (`test_actions.py`, FIX-012).
- **Abrir planilha `.xls`** — implementado na 0.13.0 (DEC-019).
- **Modularizar: motor de matching sem PySide6** — implementado em 0.4.0 (`matching_engine.py`) / ROADMAP F2.
- **Golden set versionado + harness** — implementado em 0.4.0 (`golden_set.csv`, `test_matching.py`) / ROADMAP F2.
- **Score ponderado substituindo token_set_ratio** — implementado em 0.4.0 / ver DEC-002, DEC-005.
- **Loader único de planilha (GUI + harness)** — `carregar_planilha()`/`coluna_como_texto()` em `UTILITÁRIOS/spreadsheet_loader.py`, implementado em 0.4.2 (FIX-005) e consumido por `main.py` desde 0.4.3 (WO 0005) — a duplicação de leitura entre GUI e harness acabou.
- **Avisar quando a coluna escolhida parece corrompida** — implementado em 0.8.0 para a coluna do novo nome (DEC-014).
- **GUI compor o texto de matching** — implementado em 0.7.0 (DEC-013).
- **Usar a posição do código no nome** — implementado em 0.6.0 (DEC-012).
- **Integrar `matching_engine.py` na GUI (motor v2 na interface)** — implementado em 0.4.3 (WO 0005): `main.py` importa o motor de `UTILITÁRIOS/`, sem `MotorMatching` embutido. Ver ROADMAP F2 e FIX-006 (consertou de quebra o `NameError` que a divisão da WO 0003 tinha deixado).

---

## 🛌 Adiadas
> Ideia boa, fora de hora. Volta quando o contexto mudar — não é rejeição, é timing.
- **Sonda e inventário lerem subpastas em qualquer nível e planilhas `.xls`** — são ferramentas de medição, não do programa. Volta quando for preciso medir um catálogo novo.

## 📮 Feedback para o Kit
> Desvios registrados do contrato KCM e sugestões para o kit evoluir.
- **2026-09-03** — Migração v1.122.0 aplicada (ver DEC-007). Projeto vinha do layout flat pré-v1.90; migração limpa, sem conteúdo personalizado perdido.
- **2026-12-22** — Fusão v1.122.0 → v1.173.0 (DEC-011). Para o kit: (1) o molde do DECISIONS ainda manda arquivar por ~700 linhas, enquanto o CEREBRO novo manda arquivar por evento; (2) as Instruções citam `SETUP.md` em duas linhas mesmo em projeto que não o usa; (3) o nome da pasta de arquivo é fixo no texto (`notas-arquivadas/`), e aqui ela se chama `zz notas-arquivadas/`.
- **2026-12-26** — As duas circulares de 2026-12-25 sobre passo manual chegaram com um dia de uso entre elas, e a segunda desfez parte da primeira. Para o kit: circular que muda a entrega ao dono espera uso antes de sair para todos os projetos.
- **2026-12-29** — «Peça no próximo turno» com resultado do dono dentro («Fiz o piloto») foi colado sem o piloto ter sido feito, junto com a instrução escrita ao lado da frase. Para o kit: a frase pronta pede conferência («confira no disco se…»), nunca afirma o que o dono ainda vai fazer.
- **2026-12-22** — Desvio nas Instruções: saiu a versão do kit do cabeçalho, porque os seis carimbos já respondem.

## 🚫 Descartadas
> Ideia avaliada e recusada. O motivo evita reabrir a discussão depois.
- **Avisar ambíguo só quando a descrição não decide** — recusada pelo dono em 2026-12-26: o aviso fica sempre. Se um dia cansar, basta usar `Resultado.pela_descricao` (DEC-018).
- **`token_set_ratio` como scorer principal** — descartado porque retorna 100 para subconjuntos, inflando score de pouca semelhança (DEC-002).
- **Hierarquia de pastas por marca** — descartada porque o nome já ordena por marca alfabeticamente; pastas profundas atrapalham o fluxo do usuário.
- **Atalhos `.lnk` em vez de duplicar** — descartado para este caso porque os arquivos são abertos em outros programas (ex: Figma) que não tratam atalho como o arquivo real.
- **CustomTkinter como framework de UI** — descartado em favor de PySide6 (tabela editável, threads e sinais mais robustos) — ver DEC-003.
