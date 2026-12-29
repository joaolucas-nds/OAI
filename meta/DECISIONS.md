# DECISIONS.md — Registro de Decisões

> Arquivo que **cresce devagar**. Guarda o PORQUÊ — o que o código sozinho não conta.
> Duas naturezas: **DEC** (decisões de arquitetura/design) e **FIX** (bugs graves resolvidos, para não repetir).
> Não reescreva entradas antigas; se uma decisão for substituída, marque «SUPERADA por DEC-N» e adicione a nova.
> Quando passar de ~700 linhas, mova as mais antigas para `DECISIONS-archive.md`.

---

## Como usar
Cada decisão recebe um ID sequencial (DEC-001, DEC-002…) e segue o formato ADR simplificado. Bugs graves usam FIX-001, FIX-002… com sintoma/causa/solução/lição.

---

## DEC-001 — Matching hierárquico: código antes de fuzzy
**Data:** 2026-05-31 · **Status:** aceita

### Contexto
Os nomes dos arquivos seguem o padrão `Marca - Código Referência - Descrição`, mas a descrição diverge da planilha (abreviações: RETAN vs RETANGULAR; BR vs BRANCO) e há sufixos de variação. Comparar só por nome (fuzzy) erra muito. O código de referência é a informação mais estável e única.

### Decisão
Matching em duas prioridades: (P1) tenta casar por código de referência extraído do nome; se acertar, confiança 100. (P2) só se P1 falhar, usa comparação aproximada por descrição.

### Alternativas consideradas
- **Só fuzzy** — simples, mas erra demais com abreviações e descrições parciais.
- **Só código** — não cobre arquivos sem código no nome (ex: `ROCHA FORTE - PISO BRIL RETIF HD 70070` sem código na planilha).

### Consequências
O acerto por código é praticamente perfeito quando o código existe nos dois lados. A qualidade do P2 (fuzzy) passa a importar só para a minoria de casos sem código — mas essa minoria ainda precisa funcionar bem (ver DEC-002).

---

## DEC-002 — Reescrever o scoring fuzzy (abandonar token_set_ratio puro)
**Data:** 2026-05-31 · **Status:** aceita (implementação pendente — motor v2)

### Contexto
Relato do usuário: "o fuzzy está dando alto valor para pouca semelhança". Investigado nesta sessão. Causa raiz confirmada na documentação oficial do RapidFuzz: `token_set_ratio` retorna **100 sempre que uma string é subconjunto da outra**, independentemente de quanto texto extra exista na maior. Ex: `token_set_ratio("fuzzy was a bear but not a dog", "fuzzy was a bear") == 100`. Aplicado ao nosso caso, um nome de arquivo curto/genérico (poucos tokens) que apareça dentro de uma entrada longa da planilha ganha ~100, gerando falsos positivos com altíssima confiança.

### Decisão
No motor v2, abandonar `token_set_ratio` como scorer único. Adotar **score ponderado** combinando:
- `token_sort_ratio` (sensível a conteúdo extra, não infla com subconjunto) como base;
- `WRatio` (escolhe estratégia conforme razão de comprimento) como reforço;
- **penalização por diferença de comprimento de tokens** (quanto mais tokens da planilha ficam "sem par", menor o score), para matar o efeito subconjunto;
- bônus quando dimensões/medidas (ex: `70X70`, `32X62`) coincidem.
Threshold de seleção e threshold de exibição passam a ser separados.

### Alternativas consideradas
- **Manter token_set_ratio e só subir o threshold** — não resolve: o problema é nota 100 falsa, subir corte não distingue verdadeiro de falso 100.
- **TF-IDF + similaridade de cosseno** — robusto para catálogos, penaliza tokens comuns (PISO, CX, RETIF aparecem em tudo) e valoriza tokens raros (o modelo/medida). Mais poderoso, porém mais complexo e mais pesado. Fica registrado como evolução possível (ver IDEAS), não para o v2 imediato.
- **token_sort_ratio sozinho** — melhor que set, mas não pondera tokens comuns nem aproveita medidas; insuficiente isolado.

### Consequências
Acerto do fuzzy deve subir e — mais importante — os scores passam a ser confiáveis (nota alta = semelhança real), o que torna o threshold significativo. Exige a suíte de testes (golden set) para validar sem regressão. Aumenta um pouco a complexidade do motor, reforçando a necessidade de separá-lo da GUI (ROADMAP F2).

---

## DEC-003 — GUI em abas + 2 QThreads
**Data:** 2026-05-31 · **Status:** aceita

### Contexto
Varredura de pastas grandes e operações de arquivo em massa travariam a interface se rodassem na thread principal.

### Decisão
Interface em abas (Correspondências / Sem correspondência / Configurações / Log). Varredura+matching em `ThreadVarredura`; ações de arquivo em `ThreadAcao`. Sinais Qt comunicam progresso/resultados.

### Alternativas consideradas
- **Tudo na thread principal** — congela a UI; inviável.
- **CustomTkinter** (sugerido por outras IAs) — interface mais "moderna" out-of-the-box, mas PySide6 oferece tabela editável, threads e sinais nativos mais robustos para este caso.

### Consequências
UI responsiva. Custo: cuidado com acesso a widgets fora da thread principal (só via sinais).

---

## DEC-004 — Sufixos de variação configuráveis e persistidos
**Data:** 2026-05-31 · **Status:** aceita — emendada por DEC-023

### Contexto
O usuário cria variações marcando o fim do nome: `(A)` para ambiente, `v2` para segunda imagem, `face 2`, etc. Esses marcadores não podem entrar no matching (viram ruído) nem ser perdidos. E o usuário quer liberdade de reescrevê-los (`(A)`→`(Ambiente)` ou `_ambiente`, conforme preferir).

### Decisão
Tabela editável de sufixos (detectar → reescrever) na aba Configurações, salva em `config.json`. `separar_sufixos()` destaca o sufixo antes do match; `reescrever_sufixo()` recoloca o formato escolhido depois.

### Alternativas consideradas
- **Lista fixa no código** — sem liberdade; cada mudança exigiria editar o fonte.
- **Detecção automática de variação** — frágil e imprevisível; o usuário prefere controle explícito.

### Consequências
Liberdade total de mapeamento sem tocar no código. O match acontece na base limpa, melhorando o acerto dos pares produto/ambiente.

---

## FIX-001 — Match por código falhava em códigos "encurtados" na planilha
**Data:** 2026-05-31

- **Sintoma:** arquivos como `ROCHA FORTE - PR70671 - ...` e `ROCHA FORTE - R70181 - ...` não eram movidos/renomeados; ficavam sem match apesar de existir a linha correta na planilha.
- **Causa raiz:** a planilha tinha o código encurtado (`PR7067`, `R7018`) e o arquivo o completo (`PR70671`, `R70181`). O código só verificava `cod_arq in cod_plan` (um sentido). O caso real era o inverso: `cod_plan in cod_arq`.
- **Solução:** comparação **bidirecional** — match exato OU `cod_plan in cod_arq` OU `cod_arq in cod_plan` (com guarda de comprimento mínimo 4 para evitar casar fragmentos curtos). Preferência pelo código mais longo (mais específico).
- **Lição:** códigos de fabricante não são estáveis em comprimento entre sistemas; nunca assumir direção da continência. Virou armadilha #4 em CONTEXT.

---

## FIX-002 — `renomear_copiar`/`renomear_mover` copiavam arquivo sobre si mesmo
**Data:** 2026-05-31

- **Sintoma:** ao escolher renomear+copiar sem pasta base de destino definida, a operação tentava copiar o arquivo para a própria pasta com o mesmo nome — gerando erro ou duplicata indevida (`_01`).
- **Causa raiz:** a lógica não verificava se a pasta de destino final era a mesma do arquivo já renomeado in-place.
- **Solução:** após renomear in-place, só copiar/mover se `pasta_final.resolve() != origem.parent.resolve()`. Em "copiar" puro, se destino resolve para a origem, anexa `_copia` ao nome.
- **Lição:** operações compostas (renomear+X) precisam tratar o caso degenerado em que X não tem para onde ir. Virou armadilha #5 em CONTEXT.

---

## FIX-003 — Combos e slider sobrepostos na barra superior
**Data:** 2026-05-31

- **Sintoma:** rótulos das caixas de seleção de coluna e do Threshold ficavam sobrescritos pelos próprios controles em larguras menores de janela.
- **Causa raiz:** todos os controles empilhados numa única `QHBoxLayout` sem largura fixa de rótulo, comprimindo tudo.
- **Solução:** agrupar em `QGroupBox("Mapeamento de colunas")` com duas sub-linhas; `setFixedWidth` nos rótulos; `setMinimumWidth` nos combos.
- **Lição:** em PySide6, layouts horizontais densos precisam de larguras fixas nos rótulos ou quebram em telas estreitas. Virou armadilha #6 em CONTEXT.

---

## DEC-005 — Medida (dimensão) como campo discriminante, não como bônus fraco
**Data:** 2026-05-31 · **Status:** aceita

### Contexto
Na 1ª versão do motor v2, a medida (`70X70`, `32X62`) entrava só como bônus pequeno quando coincidia. Suposição inicial (errada) do assistente: "quase todo piso tem a mesma medida, então medida é ruído". O usuário corrigiu: (1) a ferramenta não é só para pisos; (2) os pisos NÃO têm quase a mesma medida. Análise dos dados reais confirmou o usuário: **27 medidas distintas em 80 linhas**, a mais comum (70X70) em apenas 11. Medida tem poder discriminante real.

### Decisão
Tratar medida como **campo discriminante** no estilo record linkage (Fellegi-Sunter): quando ambos os lados têm medida, coincidência dá bônus (+6) e **divergência dá penalidade forte (−25)**. A penalidade é o que de fato separa produtos de descrição parecida mas formato diferente (ex: um `33X57` não casa com um `70X70` só porque compartilham "PISO BOLD HD").

### Alternativas consideradas
- **Bônus só na coincidência (sem penalidade)** — não discrimina: dois produtos diferentes de mesma família ainda casavam alto.
- **Remover medida do score** — descartado; jogaria fora um discriminador comprovadamente forte.
- **TF-IDF tratando medida como token** — daria peso por raridade automaticamente; mais robusto porém mais pesado. Fica para F4 (já em IDEAS).

### Consequências
Score passou a separar corretamente produtos de mesma família e formato diferente. Penalidade calibrada empiricamente (−25) contra o golden set; não é ótimo formal. Pesos ficam em `PesosScore` (dataclass), prontos para virar config editável.

---

## DEC-006 — Guarda de código ausente: código claro sem par na planilha NÃO casa por fuzzy
**Data:** 2026-05-31 · **Status:** aceita (decisão do usuário)

### Contexto
Arquivos com código de referência claro cujo código não existe em nenhuma linha da planilha (ex: `39184` quando a planilha tem `39182`; `PR40201` quando há `PR4011`). O fuzzy "resgatava" com a linha de nome mais parecido — mas é outro produto (1 dígito de diferença no código, 1 palavra na descrição). Falso positivo de alta confiança.

### Decisão
Quando o arquivo TEM código de referência (não-medida) e esse código não casa com nenhum da planilha, retornar `código_ausente` (sem match) em vez de cair no fuzzy. **Guarda condicional:** só atua se a planilha tem códigos em geral; se o catálogo é descrição-pura (nenhuma linha tem código), o fuzzy roda normalmente. Caso `R70031`: o código `R70031` não existe, mas o modelo `70070` (presente no arquivo e na linha 59 sem código de referência) ancora corretamente via P1 — então a linha 59 casa por código de modelo, não é bloqueada.

### Alternativas consideradas
- **Casar por fuzzy normalmente** — gera os falsos positivos `39184→39182`; rejeitado pelo usuário.
- **Casar mas marcar "ambíguo/revisar"** — opção intermediária; o usuário preferiu não casar (produto não cadastrado é informação útil por si).

### Consequências
Acaba com a classe de falso positivo "código quase igual". Arquivos de produtos não cadastrados vão para "sem correspondência" — sinal útil de catálogo incompleto. Risco: se o usuário digitar o código errado no arquivo, vai para sem-match em vez de casar pela descrição (aceitável; erro de digitação no código é raro e revisável). Na UI, considerar aba/filtro separado para `código_ausente` (backlog).

---

## FIX-004 — Código de referência ancorando em dimensões/medidas
**Data:** 2026-05-31

- **Sintoma:** `ROCHA FORTE - 61838 - ... 33X57` casava (confiança 100) com `ROCHA FORTE - 39182 - ... 33X57`, produtos diferentes. Idem `789669`→`39182`.
- **Causa raiz:** `extrair_codigos` capturava `33X57` e `50MT` (de `2,50MT²`) como se fossem códigos de referência; a comparação bidirecional então casava qualquer par que compartilhasse a mesma medida.
- **Solução:** excluir de `extrair_codigos` tudo que seja medida (`extrair_medidas`), fragmento de medida (`\d{2}MT\d*`) ou dimensão isolada (`\d{1,3}X\d{1,3}`). Medida passou a ser tratada só como campo discriminante (DEC-005), nunca como âncora de código.
- **Lição:** a regex de código é permissiva por necessidade (códigos têm formatos variados); por isso precisa de uma lista de exclusão explícita para tokens que PARECEM código mas são dimensão. Virou armadilha #8 em CONTEXT.

---

## DEC-007 — Migração para o contrato KCM v1.122.0 (layout meta/ + modo Code)
**Data:** 2026-09-03 · **Status:** aceita

### Contexto
O projeto estava no layout flat antigo do KCM (pré-v1.90): todos os `.md` na raiz, um `CLAUDE.md` que era na verdade o CEREBRO (comportamento), sem `.claude/` nem `meta/`. Chegou o template-update v1.122.0 com o contrato novo.

### Decisão
Migração completa para o contrato atual:
1. **`CLAUDE.md` antigo (= CEREBRO antigo) descartado** e substituído. Varredura confirmou que continha 100% regra genérica do KCM — nenhum princípio/decisão personalizado do projeto. As convenções que tinha já vivem no CONTEXT (específicas) e no CEREBRO novo (genéricas refinadas).
2. **`meta/CEREBRO.md`** (novo) assume o comportamento do assistente; **`CLAUDE.md`** (raiz, novo) assume o papel de guia raiz do Claude Code — necessário porque o Claude Code exige `CLAUDE.md` na raiz.
3. **`HISTORICO.md` → `meta/HISTORY.md`** (renomeação do contrato novo).
4. **Demais docs vivos** (CONTEXT, STATUS, DECISIONS, CHANGELOG, IDEAS, ROADMAP, GLOSSARY) preservados integralmente, reposicionados em `meta/`.
5. **Modo Code ligado** (skills `apply-wo` e `wrap` adotadas); **ASU desligado** (removido; projeto com Code não usa ASU).

### Linhas revogadas eliminadas por substituição
REV-2 (bloco git pronto para copiar), REV-3 (par sessão/turno), REV-4 (nunca blocos soltos) viviam no CLAUDE.md/CEREBRO antigos — morreram com o descarte, sem edição manual. A varredura por fato confirmou que não se espalharam para outros arquivos vivos, exceto como relato histórico (preservado). REV-1 (esperar sinal de upload) não estava presente.

### Carimbo de modos
Detectada SOBRA do modo ASU (marcador `## Saída de código via ASU (patch)` presente no CEREBRO antigo com ASU declarado `não`). Eliminada na substituição — o CEREBRO novo nasce sem a seção.

### Pendências de limpeza (decisão do usuário)
Artefatos do ASU no repo antigo — `INSTRUCTION_GUIDE.md`, `PROMPT_IA.md`, `demo.yaml` — ficam fora de `meta/`. Candidatos a remoção já que o ASU foi desativado; confirmar se algum tem valor de referência antes de apagar.

### Consequências
Estrutura alinhada ao KCM v1.122.0. Os 4 carimbos de versão conferem em v1.122.0. Próximo trabalho já roda sob o contrato novo (ritual por turno, modo Code com WOs).

---

## FIX-005 — Zero à esquerda comido na carga da planilha (dois sintomas, uma causa)
**Data:** 2026-09-04 · **Status:** resolvida na 0.4.2 (`39d3fb6`); na GUI, efetiva desde a 0.4.3. O texto abaixo é da triagem, anterior à correção

- **Sintoma** *[relatado pelo dono — nota `260814-1021.txt`, 2026-08-14]*: (a) quando o nome escolhido para renomear começa com `0`, o zero some do nome final; (b) um match cujo código tem `00` (dois zeros seguidos) foi ignorado.
- **Causa raiz** *[medido por instrumento — reprodução determinística com pandas 3.0.2 em 2026-09-04]*: a planilha é carregada **sem `dtype=str`** (`main.py:1300` `read_csv`, `main.py:1305` `read_excel`, `test_matching.py:31` `read_csv`). Coluna cujos valores são todos numéricos é inferida como `int64`, e `00611` vira `611` **antes** de qualquer `str()` ou `.astype(str)` do código. Os dois sintomas são o mesmo defeito visto em duas colunas diferentes.
- **Como (a) acontece:** a coluna do NOVO NOME é numérica → o valor já chega degradado em `main.py:377` (`str(linha[self.col_novo_nome])`) → o arquivo é renomeado para `611`.
- **Como (b) acontece:** a coluna de MATCHING é numérica → a linha passa a valer `611`, que tem 3 caracteres e **não casa com `REGEX_CODIGO`** (`\b([A-Za-z]{0,4}\d[\dA-Za-z]{3,})\b` exige 4+). A linha fica com **zero códigos**; o arquivo tem `00611`; não há match por código; no motor v2 a guarda DEC-006 devolve `código_ausente` e o produto é ignorado. No motor antigo do `main.py` a contenção também falha (`len(cod_plan) >= 4` barra `611`) e sobra um fuzzy fraco contra a string `611`, abaixo do threshold.
- **Por que o golden set não pegou:** `test_matching.py` casa contra a coluna `"Atual: 14/04/2026 - Anterior: 14/04/2026"`, cujos valores contêm texto — o pandas a lê como string e o zero sobrevive. O defeito só aparece com coluna **puramente numérica**, que é a configuração do dono na GUI. O harness tem o mesmo defeito de leitura e o exporia se o golden set exercitasse uma coluna de código pura.
- **Correção prevista** (vai junto com a integração do motor v2 na GUI, para não editar `main.py` duas vezes): carregar com `dtype=str` **e** `keep_default_na=False`, num **único ponto compartilhado** pela GUI e pelo harness — hoje são duas cópias que já divergiram (`sep` detectado à mão × `sep=None`) e que voltariam a divergir.
- **Efeito colateral que a mesma correção resolve:** `main.py:377` faz `str(linha[self.col_novo_nome])` sem `fillna` — célula vazia vira `NaN` e o nome sai com o literal `nan`. `keep_default_na=False` mata essa classe inteira.
- **Risco da correção:** nenhum. *[medido — varredura de `main.py` em 2026-09-04]* nenhuma coluna do DataFrame é usada como número; as únicas leituras são `df[col_matching].fillna("").astype(str)` (241), `str(linha[self.col_novo_nome])` (377) e `str(linha[self.col_pasta_destino]).strip()` (393).
- **O que NÃO está provado:** não tenho a planilha real do dono, então qual coluna ele tinha selecionado ao ver cada sintoma é *dedução*, não medição. A causa raiz está reproduzida; o mapeamento sintoma→coluna é a explicação mais econômica que cobre os dois relatos.
- **Lição:** planilha é TEXTO. A inferência de tipo do pandas é uma armadilha silenciosa em qualquer coluna que seja identificador — não dá erro, não avisa, e o dano só aparece no nome do arquivo final. Vira armadilha em `CONTEXT.md` **junto com a correção**, não antes.

---

## DEC-008 — Golden set com referência congelada e chave por código interno
**Data:** 2026-09-04 · **Status:** aceita (decisão do usuário: "a forma mais profissional e completa")

### Contexto
A WO 0003 parou com 13/24 no golden set e a suspeita registrada foi "a ordem das linhas mudou no reexport". Medindo em vez de aceitar, a causa era outra e pior: o **esquema do export mudou**. A coluna que o harness procurava (`"Atual: 14/04/2026 - Anterior: 14/04/2026"`) não existe mais, e o fallback — *a primeira coluna cujos valores contenham `" - "`* — passou a escolher `Descrição`, uma descrição curta sem marca e sem código. A coluna certa é `Nome Imagem`. O teste **trocou em silêncio o que estava medindo** e continuou dando um número.

Somava-se a isso o índice absoluto da linha como chave de verdade, que muda a cada reexport, e a dependência de um arquivo que não está no repositório — o harness só rodava se alguém achasse um export solto no disco.

### Decisão
Três mudanças, juntas:
1. **Referência congelada** em `test/planilha_referencia.csv` (o export `011 - Pisos e Revestimentos`, 119 linhas). O harness roda **sem argumentos** e não depende de mais ninguém.
2. **Chave por `Interno`** (código interno da loja), não por índice de linha. Medido nos três exports: `Interno` tem 0 vazios e é 100% único (119/119, 92/92, 99/99). `Código Referência` **não serve** — 7 vazios e 111 únicos em 119.
3. **Fim do fallback silencioso.** Colunas explícitas em constantes; coluna ausente aborta com código 2 e imprime as colunas encontradas. O harness passa a devolver código de erro (0/1/2).

### Alternativas consideradas
- **Só rechavear, sem congelar referência** — resolve a reordenação, mas mantém o harness dependente de um arquivo externo, que foi o que queimou o ciclo da WO 0003.
- **Só congelar, mantendo o índice** — determinístico, mas o golden set morre de novo assim que a referência for regenerada.
- **Chave por `Código Referência`** — descartada por medição: 7 linhas do catálogo não têm código, e uma delas (`Interno` 16737) é justamente o alvo do caso `R70031`.

### Consequências
O harness volta a 24/24 e passa a ser reexecutável por qualquer um, a qualquer hora, sem insumo externo. O preço é conhecido e aceito: a referência congelada envelhece — quando ela for atualizada, o `interno_esperado` continua válido (é a chave primária da loja), mas os casos `SEM_MATCH` precisam ser reconferidos, porque um produto antes ausente pode ter sido cadastrado.

**Achado que sobreviveu à investigação:** o caso `R70031` derrubou a derivação ingênua por substring e provou o motor. O esperado derivado dizia `SEM_MATCH`; o motor devolveu `Interno` 16737 via `codigo_casado='R70031~R7003'` — match bidirecional correto (FIX-001) numa linha **sem código de referência**. O motor estava certo e a derivação errada; foi esse caso que definiu a chave.

---

## FIX-006 — `NameError` em produção: WO partida em duas deixou `main.py` quebrado entre commits
**Data:** 2026-09-05

- **Sintoma:** `main.py` levantava `NameError: name 'carregar_planilha' is not defined` no exato momento em que o usuário carregava uma planilha na GUI — o caminho mais básico da ferramenta.
- **Causa raiz:** a Parte A da WO 0003 (commit `39d3fb6`, FIX-005) trocou a leitura da planilha por `self.df = carregar_planilha(caminho)`, mas o `import` dessa função vivia na **edição B1** da Parte B da mesma WO, nunca aplicada. Ficou um estado intermediário em que a chamada existia sem o import correspondente. Três redes existentes e nenhuma pegou: `ast.parse` (validação da Parte A) só vê sintaxe, não nomes em tempo de execução; o golden set (`test_matching.py`) não importa `main.py`; o teste manual da GUI estava descrito na Parte B, que não rodou.
- **Solução:** WO 0005 aplicou a Parte B (import + demais 8 edições) na mesma sessão em que consertou o `NameError`, e o checklist da WO passou a exigir `python -m pyflakes main.py` com zero linhas `undefined name` — checagem de execução, não só de sintaxe.
- **Lição:** dividir uma WO em duas partes é seguro quando cada parte deixa o repositório num estado que RODA. Separar a chamada de uma função do import dessa mesma função em commits diferentes garante um estado quebrado no meio — mesmo que cada metade passe `ast.parse` isoladamente. **Erro de desenho da WO, não de quem aplicou cada parte.** Vira critério de aceite: toda WO que altera `main.py` roda `pyflakes` antes do commit, não só depois.

---

## DEC-009 — Transparência do match na UI: uma coluna "Por quê", ambiguidade como alerta, `código_ausente` agrupado
**Data:** 2026-09-05 · **Status:** aceita (UX delegada ao assistente pelo dono: "aceito a forma que voce recomendar") · **Aplicada:** WO 0006, `9e99f5f`, 0.4.4

### Contexto
Desde a WO 0005 o dicionário de cada correspondência carrega `componentes` (cinco scores parciais), `codigo_casado` e `ambiguo` — e nada disso aparecia na tela. O usuário via um número de score e a palavra "fuzzy", sem como saber *por que* a linha casou. Junto vinha a segunda metade: `código_ausente` (DEC-006) caía na aba "Sem correspondência" com a anotação `[código não cadastrado]` **enfiada dentro da string do caminho** — paliativo da WO 0005 que misturava dois casos de ação diferente e não dava para contar sem parsear texto.

### Decisão
Quatro escolhas de UX, cada uma com alternativa real descartada:

1. **Uma coluna nova, "Por quê" — não cinco.** `componentes` tem cinco campos, mas ficam todos vazios num match por código, que é a maioria dos casos. Cinco colunas vazias custam legibilidade e não pagam nada. A coluna traz um resumo curto por método (`código PR12147` / `sort 83.5 · wratio 95.0 · cob 85.7 · medida coincide`); o detalhe completo vai no **tooltip**, na célula "Por quê" e também na de "Score". *Custo:* o resumo é texto, não número ordenável — quem quiser ordenar por `cobertura` não consegue.
2. **Ambiguidade é alerta, não coluna.** Vira `⚠ ambíguo · ` na frente do resumo e pinta a célula de Score de âmbar (`#ffe0b2`), mesmo com score alto. *Custo:* o âmbar **sobrescreve** a cor verde/amarela/vermelha do score naquela linha — de propósito, porque "alto mas ambíguo" é exatamente o caso que não pode parecer tranquilo.
3. **O checkbox NÃO é desmarcado automaticamente em linha ambígua.** Desmarcar mudaria o conjunto a renomear sem o usuário pedir — falha silenciosa. O alerta é visual, não um bloqueio. *Custo:* se executar sem olhar, a linha ambígua entra junto.
4. **`código_ausente` NÃO vira aba nova.** Vira uma **seção com contagem** dentro da aba que já existe (`CÓDIGO NÃO CADASTRADO (n)` / `SEM CORRESPONDÊNCIA (n)`, separadas por régua). Terceira aba fragmentaria um fluxo para um caso que continua sendo o mesmo destino ("arquivos não renomeados"); o que muda é a **ação** — cadastrar o produto na planilha vs. conferir nome / baixar threshold. *Custo:* com muitos arquivos a aba vira um `QTextEdit` longo sem filtro; se incomodar na pasta real de 164 pisos, vira tabela numa WO futura.

**Efeito colateral estrutural:** o sinal `sem_match` deixou de ser `list[str]` e passou a `list[dict]` com `caminho`, `motivo` e `score`. Necessário — agrupar e contar parseando `[código não cadastrado]` de volta da string seria frágil. Único consumidor: `AbaSemMatch.popular`.

### Consequências
O motor **não foi tocado** (fora de escopo): se a transparência revelar um score errado, é achado para outra WO. Ambiguidade fim-a-fim segue **sem verificação** — a referência congelada produz 0 casos ambíguos, então só o *render* do caminho (b) foi exercitado (por injeção de flag), não a detecção. Ficam no backlog: dois thresholds (exibição × seleção), `PesosScore` editável, exportar a transparência no log/CSV.

---

## DEC-010 — Golden set estratificado, três referências e portão por status
**Data:** 2026-12-22 (desenho de 2026-09-23) · **Status:** aceita (pedido do dono: "Escreva a WO 0007 com o golden set ampliado") · **Aplicada:** direto pelo chat, 0.5.0

### Contexto
O golden set dava 24/24 medindo só o catálogo de Pisos. Nos nomes de 4 campos o `Interno` está no próprio nome do arquivo, então o esperado pode ser derivado sem consultar o motor. *[medido por instrumento]* Pisos: 0 erros em 112. Portas e Janelas: **23 erros em 140 (16,4%)**, todos com score 100 e método `código`.

### Decisão
1. **Três referências congeladas** em `test/referencias/`: `pisos.csv` (119 linhas), `portas.csv` (99), `iluminacao.csv` (66, convertida de `Iluminação.xls`, com `Código` renomeado para `Interno`). Cada caso declara contra qual roda.
2. **Texto de matching composto** no harness (`Marca + Interno + Código Referência + Descrição`), não a coluna `Nome Imagem`, que está corrompida em 3 das 6 planilhas CSV e não existe nos `.xls`.
3. **Portão por `status`**: `ativo` tem de passar; `pendente` é defeito conhecido, contado e exibido fora do portão. A correção promove o caso a `ativo` no mesmo commit.

### Alternativas consideradas
- **Golden set vermelho com os defeitos dentro** — ninguém distinguiria regressão nova de defeito velho.
- **Defeitos só neste documento** — não seriam medidos a cada execução.
- **Pôr todas as imagens no teste** — a maioria mede o mesmo caminho (código, score 100).

### Consequências
60 casos: 45 ativos, 15 pendentes. Custos aceitos: `pendente` pode virar tapete (o harness lista os pendentes a cada execução e avisa quando um passa); e o harness mede uma composição que a **GUI ainda não oferece**.

**Correções sobre a WO 0007 original, que nunca foi aplicada:** o caso `TD 3025` esperava `SEM_MATCH`, mas o produto existe (21236) e o teste teria reprovado a correção certa; entraram `TD 591/1` (16549) e `ULLIAN 28146`; `TD 3013` foi marcado como acerto pela razão errada; os números do FIX-009 foram refeitos. **Lição:** gabarito `SEM_MATCH` se prova procurando o produto no catálogo, não olhando o que o motor devolveu.

---

## FIX-007 — Medida de três componentes e unidade colada viram código
**Data:** 2026-12-22 · **Status:** resolvida na 0.6.0 (DEC-012)

`REGEX_MEDIDA` só cobre `NNxNN` com fronteira logo após os dígitos. Vazam como código: três componentes (`85X215X60`, `120X100X052`, `213X150X13CM`), unidade colada (`80X80CM`, `10X90CM`, `160MM`), medida cortada (`100X`, `213X`) e temperatura de cor (`3000K`). Responde por **22 das 23** falhas de Portas e Janelas. Exemplo: `HB - 18500 - PORTA POSTIGO 85X215X60 ... DIR` casa com a linha 18269, a porta ESQ, pelo "código" `85X215X60`. É a FIX-004 incompleta.

---

## FIX-008 — Continência de código sem âncora casa no meio da string
**Data:** 2026-12-22 · **Status:** resolvida na 0.6.0 (DEC-012)

`_match_codigo` aceita substring em qualquer posição. A FIX-001 queria truncamento (`PR70671` ↔ `PR7067`, prefixo). Exemplos: `3001` dentro de `15130010` (luminária TD 3001 casou com LUMINARIA SOFT LED, no catálogo certo); `4000` dentro de `489440007`, `0381` dentro de `EB80381` (contra o catálogo errado).

---

## FIX-009 — Código curto ou com ponto não é extraído
**Data:** 2026-12-22 · **Status:** resolvida na 0.6.0 (DEC-012)

`REGEX_CODIGO` exige um dígito seguido de mais três alfanuméricos sem pontuação. Ficam invisíveis `191`, `10`, `A402.0`, `VB88`, `DPR032`, `UT14-16`. *[medido por instrumento]* Códigos invisíveis: Portas e Janelas **37 de 97**, Iluminação 9 de 63, Pisos 2 de 112. Dos 50 códigos com ponto de Portas, 25 são invisíveis; os outros (`2394.0`) entram truncados (`2394`). **Cuidado ao corrigir:** baixar o mínimo de caracteres faria `10` e `3` casarem com quase tudo; código curto só é confiável pela **posição** no nome.

---

## FIX-010 — Especificação técnica tratada como código
**Data:** 2026-12-22 · **Status:** resolvida na 0.6.0 (DEC-012)

`1XE27` (uma lâmpada, soquete E27) é extraído como código: `TD 3006`, `TD 3025` e `TD 591/1` casam com a linha do `TD 3013`. Na mesma família, `1FIXA` fez `ULLIAN - 28146` casar com 23351. O caso `TD 3001` está no mesmo estrato, mas a causa dele é a FIX-008.

---

## DEC-011 — Fusão do KCM v1.173.0 e adoção do método C
**Data:** 2026-12-22 · **Status:** aceita — frase do dono: «Aprovo o inventário, o método C e a WO 0009. Pode fundir»

### Contexto
O projeto estava no KCM v1.122.0, escrito para um chat que lia uma cópia achatada e um Code que gravava tudo. Hoje o chat lê e grava na pasta. A 0.5.0 já saiu assim, sem regra registrada.

### Decisão
1. **Método C.** O chat grava código e documentos, STATUS e DECISIONS inclusive, por troca exata. O Code confere, valida e publica, e só quando a WO se paga; fora disso, o chat entrega o bloco de git.
2. **CEREBRO e Instruções partem do pacote.** Transplantado para o CEREBRO: a seção «Ambiente», o nome `zz notas-arquivadas` e quatro técnicas do projeto. Para as Instruções: identidade e caminhos, a regra dura do motor, «verifica premissa nos dados», a marca de origem dos fatos, as convenções e o Windows.
3. **Saiu das Instruções:** o mount achatado (canal de reserva: GUIA-DO-KIT e armadilha 10 do CONTEXT), a árvore de arquivos (CONTEXT) e a versão do kit (está nos carimbos). Do pacote, saíram as duas linhas de `SETUP.md`, que o projeto não tem.
4. **Skills e molde de WO são os do pacote;** `sondar` é nova. `settings.json` e `.gitignore` somam os dois lados.
5. **A WO da fusão é a 0009.** A 0008 segue reservada à correção do motor.

### Alternativas consideradas
- **Manter a forma «edições»** (o Code escreve nos `meta/`) — dá uma segunda conferência em toda mudança, mas cobra uma WO até para o que o chat já gravou.
- **Adiar a fusão para depois da WO 0008** — corrigiria antes os 16,4% de erro, mas a correção nasceria sob o ritual antigo.

### Consequências
Mudança pequena perde a segunda leitura do Code. O freio é o alarme: um erro que chegue a um commit, ou duas WOs seguidas paradas por conteúdo, suspende o método (contagem no STATUS).

---

## DEC-012 — Código se lê no campo próprio; texto livre é segunda opção
**Data:** 2026-12-22 · **Status:** aceita (pedido do dono: «escreva a WO 0008»; desenho do assistente)

### Contexto
FIX-007 a FIX-010 pareciam quatro defeitos de regex. A leitura dos 1.179 nomes mostrou uma causa comum: o nome já diz qual é o código, num campo próprio (`MARCA - INTERNO - CÓDIGO - DESCRIÇÃO`), e o motor o ignorava e caçava qualquer coisa parecida com código no texto inteiro.

### Decisão
1. **Campo primeiro.** Os campos logo após a marca com forma de código são os códigos declarados. Casam por igualdade, sem mínimo de tamanho; com menos de 4 caracteres, só com a mesma marca.
2. **Código declarado manda.** Se não existe no catálogo, o arquivo fica sem match. Número da descrição não o substitui: `ULLIAN - 1637.2` casava com a 1637.1, a porta do lado oposto.
3. **Texto livre sem falsos códigos.** Medidas, unidades e especificações saem do texto antes da extração.
4. **Truncamento só pelo começo**, com 4 caracteres no mínimo, ou 6 se for só dígitos: `2585` é o começo do Interno `25850`, de outro produto.

### Alternativas consideradas
- **Só corrigir as regex** — resolveria FIX-007, 008 e 010, mas não o FIX-009: baixar o mínimo faria `10` casar com quase tudo.
- **Usar só o `Interno`** — os nomes de 3 campos, maioria das pastas antigas, não o trazem.

### Consequências
*[medido por instrumento]* Portas e Janelas: 23 erros em 140 → 0; sem a coluna `Interno`, 54 → 0. Pisos: 0 em 112, sem mudança. Códigos de catálogo invisíveis: 48 → 1 (`VPC CREMA MI`, que casa por fuzzy). As mudanças de resultado nas 1.171 imagens foram lidas uma a uma; nenhuma piorou.

Custos aceitos: (a) com a coluna `Descrição` na GUI há mais arquivos sem match (53 → 82 de 140 em Portas), em troca de menos linhas erradas (24 → 1); (b) catálogo sem `Interno` e linha sem código (16737) deixa de casar pelo `R7003` da descrição; (c) código repetido no catálogo ainda fica com a primeira linha, sem aviso.

**Lição:** o golden set passou inteiro na primeira versão da correção, e ela ainda tinha três erros. Só a leitura dos resultados que **não** mudaram os mostrou. E teste que passa não prova que protege: seis trechos do motor podiam ser removidos sem nada falhar. Cinco ganharam caso próprio, e um era código morto e saiu.

---

## DEC-013 — A GUI monta o texto de matching, pela função que o teste usa
**Data:** 2026-12-22 · **Status:** aceita (pedido do dono: «faça a GUI montar o texto de matching sozinha»)

### Contexto
A GUI casava contra uma coluna escolhida à mão. `Nome Imagem` está corrompida em 3 das 6 planilhas CSV, e o golden set media um texto composto que a tela não rodava (DEC-010).

### Decisão
1. `compor_texto_matching()` em `spreadsheet_loader.py` é o ponto único, usado pela GUI, pelo harness, pela sonda e pelo inventário.
2. Na GUI, «(automático)» é a primeira opção e o padrão. A escolha manual continua e fica salva; no `config.json`, automático é `""`.
3. Marca, Código Referência e Descrição são obrigatórias; o Interno é opcional. Sem elas, a opção não aparece.

### Alternativas consideradas
- **Tirar a escolha manual** — planilha de outro formato ficaria sem saída.
- **Cair sozinha em outra coluna quando falta uma** — trocaria em silêncio o que está sendo comparado, o erro da DEC-008.

### Consequências
*[medido por instrumento, 1.171 imagens]* 0 erros nos arquivos com verdade no nome, igual à melhor coluna manual em cada pasta. Contra a planilha de Elétricos, acha 7 imagens que a `Nome Imagem` corrompida perde (30 contra 23).

Custo: com «Col. novo nome» vazia, o arquivo recebe o texto montado, com a descrição crua da planilha. Em Pisos, `Nome Imagem` é a versão curada e continua melhor **como novo nome**.

---

## DEC-014 — Novo nome: barra vira espaço, e coluna corrompida pede confirmação
**Data:** 2026-12-22 · **Status:** aceita (pedido do dono: «Troque a barra por espaço e faça a GUI avisar quando a coluna do novo nome está corrompida»)

### Contexto
`Nome Imagem` corrompida, usada como novo nome, daria a mesma descrição a centenas de arquivos. E a GUI escrevia `DIR_BRANCA` onde os nomes da loja usam `DIR BRANCA`.

### Decisão
1. **Barra vira espaço em tudo**, inclusive em marca e código, como a fórmula da loja já faz (`DECORE EMBRAMACO`, `152 2`). Os outros caracteres proibidos continuam virando `_`.
2. **O aviso vem antes da varredura**, com «Não» por padrão, e olha a coluna que de fato vira nome: «Col. novo nome» ou, sem ela, a de matching escolhida à mão.
3. **Critério:** a mesma descrição em metade ou mais das linhas, com 3 repetições no mínimo (`diagnosticar_coluna`, que saiu da sonda para o loader).
4. **`test_gui.py` vira instrumento.** O script da janela foi refeito três vezes no mesmo dia.

### Alternativas consideradas
- **Bloquear em vez de perguntar** — o dono pode querer escanear só para olhar.
- **Avisar na hora de renomear** — a prévia já estaria na tela com nomes errados e códigos certos, fácil de não notar.

### Consequências
*[medido por instrumento]* Nas 905 linhas das cinco planilhas, o nome gerado com espaço volta a casar com a própria linha. Custo: arquivo já renomeado com `_` não é corrigido sozinho; basta escanear de novo.

---

## FIX-011 — Tabela ordenada trocava os nomes entre os arquivos
**Data:** 2026-12-22 · **Status:** resolvida na 0.9.0

- **Sintoma:** depois de clicar no cabeçalho de uma coluna, renomear dava a um arquivo o novo nome de outro. *[medido por instrumento]* 115 de 117 arquivos, com a planilha 011 e a versão 0.8.0.
- **Causa raiz:** `obter_selecionados`, a edição à mão e a marcação usavam o número da linha **visível** como índice da lista, que fica na ordem original. A ordenação continuava ativa no escaneamento seguinte.
- **Solução:** o índice viaja no checkbox (`Qt.UserRole`) e `_item_da_linha` é o único caminho da linha ao arquivo.
- **Desde quando:** primeiro commit (`72f38c5`, 2026-06-27) *[medido por instrumento]*. Arquivos renomeados antes da 0.9.0, com a tabela ordenada, podem estar trocados.
- **Conferido em 2026-12-26:** `Pisos` e `Portas e Janelas` (255 arquivos), sem sinal de troca. Método e limites no log do dia.
- **Lição:** achado por leitura, ao mexer na tabela para outra coisa. O golden set não alcança a janela, e o teste da janela não ordenava. Agora ordena.

---

## FIX-012 — Ações e desfazer erravam em nome ocupado, nome já certo e cópia
**Data:** 2026-12-22 · **Status:** resolvida na 0.9.1

- **Sintomas** *[medidos por instrumento, na 0.9.0]*:
  - arquivo que já tinha o nome certo virava `..._01`, porque colidia consigo mesmo;
  - renomear + copiar e renomear + mover só olhavam se o nome estava livre no destino; ocupado na pasta de origem, no Linux o outro arquivo era **apagado**. No Windows, o `rename` recusa e a ação dá erro *[pela documentação do Python, não medido]*;
  - desfazer renomear + copiar trazia a cópia de volta e deixava o original com o nome novo;
  - desfazer dizia «revertidas com sucesso» mesmo sem reverter nada;
  - se a cópia falhava, o arquivo ficava renomeado e sem desfazer;
  - barra num nome editado à mão mandava o arquivo para outra pasta;
  - copiar para a própria pasta gerava `_01`, não o `_copia` do FIX-002.
- **Causa raiz:** o destino era decidido em etapas, com o arquivo já alterado, e o log não guardava o que mudou de lugar: o desfazer deduzia isso do destino, que numa cópia é outro arquivo.
- **Solução:** `_executar` decide o destino antes de tocar no arquivo e devolve `reverter`, o par (onde está, onde estava). O desfazer usa só esse par.
- **Mantido:** desfazer não apaga cópias. Apagar é destrutivo, e a mensagem agora avisa.
- **Lição:** o desfazer nunca tinha sido testado, e a mensagem de sucesso escondia isso.

---

## DEC-015 — Linha sem descrição usa o texto montado, com sinal
**Data:** 2026-12-22 · **Status:** aceita (pedido do dono: «Nas linhas sem descrição, use o texto montado e sinalize na tabela»)

### Contexto
Em Pisos, `Nome Imagem` é a coluna curada e está vazia de descrição em 14 das 119 linhas. O arquivo sairia `SICMOL - 05023 -`.

### Decisão
1. Só naquela linha, o novo nome vem do texto montado. As outras seguem a coluna escolhida.
2. Se nem a coluna `Descrição` tem valor, o arquivo mantém o nome que já tem.
3. Três sinais: célula do novo nome em âmbar com explicação, `⚠` no começo de «Por quê» (ordenar por ela junta os casos) e contagem na barra de status. A linha continua marcada, como na ambiguidade (DEC-009).

### Alternativas consideradas
- **Desmarcar a linha** — esconderia arquivo sem o dono pedir.
- **Trocar a coluna inteira pelo texto montado** — perderia as 105 descrições curadas.

### Consequências
As 14 linhas saem com a descrição crua da planilha, diferente do estilo curado (`PISO ACET RETIF`). O sinal existe para o dono ajustar na hora, se quiser.

---

## DEC-016 — A tabela se atualiza no lugar depois de cada ação
**Data:** 2026-12-22 · **Status:** aceita (pedido do dono: «Faça a tabela se atualizar depois de cada ação»)

### Contexto
A tabela guardava os caminhos do escaneamento. Uma segunda ação dava «Arquivo não encontrado».

### Decisão
Ao fim da ação e do desfazer, cada linha passa a apontar para onde o arquivo está, usando o par `reverter` do log (FIX-012). Mudam «Nome original» e o caminho. As outras colunas ficam, porque explicam o match que foi feito.

### Alternativas consideradas
- **Escanear de novo sozinho** — rejeitada: perde marcações e nomes editados à mão, e some com quem foi movido para fora da pasta raiz.
- **Tirar da tabela o que já foi feito** — rejeitada: impede encadear renomear, copiar e mover.

### Consequências
- ✅ Dá para encadear ações sobre os mesmos arquivos.
- ⚠️ Em «Copiar» e «Renomear + copiar», a linha segue o original, não a cópia.
- ⚠️ As linhas continuam marcadas depois da ação. Repetir a mesma ação de renomear ou mover não muda nada; repetir uma cópia cria outra cópia.
- ⚠️ O que muda fora do programa só aparece ao escanear de novo.

---

## DEC-017 — Código em mais de uma linha marca o arquivo como ambíguo
**Data:** 2026-12-22 · **Status:** aceita (pedido do dono: «Marque como ambíguo o arquivo cujo código existe em duas linhas do catálogo»)

### Contexto
No match por código, o motor ficava com a primeira linha sem avisar. A ambiguidade só era calculada no caminho por semelhança.

### Decisão
É ambíguo o arquivo em que duas ou mais linhas **empatam no melhor resultado**, e não todo código repetido. Se o nome traz o `Interno`, ele desempata e não há aviso. A linha escolhida continua sendo a primeira. `Resultado.empatadas` leva as outras para a dica da tabela. O sinal é o da DEC-009: âmbar, `⚠`, linha marcada.

### Medição *[medido por instrumento]*
1.184 arquivos contra seis planilhas: 13 empates, todos de `PR12118` e `2504-A`. Nenhum aviso a mais. Nas cinco planilhas `Baixar`, nenhum arquivo mudou de linha em relação ao motor da 0.10.0.

### Alternativas consideradas
- **Não casar no empate** — rejeitada: 12 dos 13 já recebem a linha certa.
- **Escolher pela descrição** — adiada na 0.11.0, feita na 0.12.0: ver DEC-018.

### Consequências
- ✅ O golden set passa a reprovar aviso faltando e aviso sobrando.
- ⚠️ O mesmo critério vale para código truncado que serve a duas linhas. Não há caso real nas pastas de hoje.

---

## DEC-018 — No empate de código, a descrição escolhe a linha
**Data:** 2026-12-22 · **Status:** aceita (pedido do dono: «Quando o código empatar, escolha a linha pela descrição») · Muda a escolha da DEC-017; o aviso fica.

### Contexto
No empate, ficava a primeira linha. Um dos 13 arquivos reais (`PR12118 … UNIDADE`) recebia a linha da caixa.

### Decisão
1. Só concorre a linha que tem uma palavra que não está em todas as empatadas **e** está no nome do arquivo (`UNIDADE`, `SOLEIRA`). Letra solta não conta.
2. Entre as que concorrem, vence o maior score ponderado (DEC-002).
3. Se nenhuma concorre, fica a primeira.
4. O arquivo continua ambíguo nos dois casos, como pedido na DEC-017. A dica diz qual dos dois aconteceu.

### Medição *[medido por instrumento]*
1.184 arquivos contra seis planilhas: os 13 empates são decididos pela descrição, todos certos. Um arquivo mudou de linha, o que estava errado. Nenhum aviso mudou.

### Alternativas consideradas
- **Só o maior score** — rejeitada: sem descrição no nome, `DELTA - 2504-A` viraria soleira (47,8 contra 41,5), só porque o texto dela é mais curto.
- **Tirar o aviso quando a descrição decide** — não feita: o dono pediu o aviso para todo código repetido. Se incomodar, é o próximo passo. *Perguntado em 2026-12-26: o dono mandou manter o aviso sempre.*

### Consequências
- ⚠️ Palavra escrita errada não conta como palavra: `PHILIPS` não acha `PHILLIPS`, fica a primeira linha, com aviso.

---

## DEC-019 — Planilha `.xls`: biblioteca xlrd, e `Código` vale como Interno
**Data:** 2026-12-23 · **Status:** aceita (pedido do dono: «Faça o programa abrir planilhas .xls»)

### Contexto
O diálogo oferecia `.xls`, e o loader só lia `.xlsx`. O `.xls` exportado do sistema da loja também chama o Interno de `Código`: só abrir o arquivo daria nomes finais sem o Interno, sem aviso.

### Decisão
1. O leitor é escolhido pelos primeiros bytes do arquivo, não pela extensão: `xlrd` para o Excel antigo, `openpyxl` para o resto.
2. O `xlrd` só é importado ao abrir um `.xls`. Sem ele, o resto funciona e a mensagem traz o comando de instalação.
3. Sem coluna `Interno`, a `Código` ocupa o lugar dela no texto montado. Com as duas, vale `Interno`.

### Medição *[medido por instrumento]*
O texto montado de `Iluminação.xls` é igual, nas 66 linhas, ao da referência `iluminacao.csv`. Nenhuma planilha CSV da pasta tem coluna `Código`. Os zeros à esquerda se mantêm porque o sistema grava tudo como texto.

### Alternativas consideradas
- **Tirar `.xls` do diálogo** — rejeitada: é o formato que o sistema exporta.
- **Renomear `Código` para `Interno` ao carregar** — rejeitada: a tela mostraria uma coluna que não existe na planilha.

### Consequências
- ⚠️ Se alguém gravar o código como número no Excel, o zero à esquerda se perde na planilha, antes de o programa ler.
- O teste usa `test/exemplo.xls`, inventado: os `.xls` reais trazem custo e fornecedor, e o repositório é legível sem senha.

---

## FIX-013 — Unidade elétrica e peso lidos como código de produto
**Data:** 2026-12-23 · **Status:** resolvida na 0.13.0

- **Sintoma:** `SCHNEIDER - DR … 4P 30MA … EZ9R33425`, produto não cadastrado, casava com nota 100 no 2P `EZ9R33225`.
- **Causa raiz:** a lista do FIX-010 não tinha `MA`, `VA`, `GR` nem polos com amperagem (`3P16A`). `30MA` virava código e batia com qualquer linha que o tivesse.
- **Solução:** as quatro formas entram em `REGEX_NAO_CODIGO`.
- **Medição** *[medido por instrumento]*: 1.051 nomes contra oito planilhas; só esse arquivo mudou.
- **Lição:** cada catálogo novo traz unidades novas. Planilha nova se mede antes de confiar nela.

---

## FIX-014 — O executável não abria e esquecia as preferências
**Data:** 2026-12-25 · **Status:** resolvida na 0.13.1

- **Sintomas** *[medidos por instrumento, no Linux]*: gerado com o comando documentado, o executável parava em `No module named 'matching_engine'`. Gerado certo, ignorava o `config.json` ao lado dele.
- **Causa raiz:** as duas vêm de contar com a pasta do código. (1) `UTILITÁRIOS/` entra no `sys.path` em tempo de execução, e o PyInstaller só vê os imports que consegue seguir antes. (2) `__file__`, no `--onefile`, fica numa pasta temporária recriada a cada abertura.
- **Solução:** `--paths UTILITÁRIOS` no comando, e `pasta_do_programa()`, que usa a pasta do `.exe` quando `sys.frozen` existe.
- **Prova:** executável gerado e aberto com um `config.json` ao lado, apontando para um `.xls`: leu, abriu a planilha e gravou. Antes do conserto, o arquivo ficava intocado. No Windows, abriu e lembrou a planilha *[relatado pelo dono]*, e o `config.json` está ao lado do `.exe` *[medido por instrumento, 2026-12-26]*.
- **Lição:** o comando de build estava escrito em três documentos e ninguém o rodava. Comando documentado se testa.

---

## DEC-020 — Licença MIT
**Data:** 2026-12-26 · **Status:** aceita (escolha do dono)

### Contexto
O repositório é público e não tinha licença: qualquer um lia, ninguém tinha permissão clara para usar.

### Decisão
Licença MIT, em `LICENSE`, com o crédito em nome de `joaolucas-nds`, o autor de todos os commits.

### Alternativas consideradas
- **Nenhuma licença** — rejeitada: serve a quem pensa em vender o programa.

### Consequências
- Qualquer um pode usar, copiar e vender, mantendo o crédito.
- ⚠️ A MIT cobre só o código daqui. O `.exe` leva junto bibliotecas de terceiros, como o PySide6, com licenças próprias: conferir antes de distribuir o executável.

---

## DEC-021 — F2 concluída, versão 1.0.0 e descanso do projeto
**Data:** 2026-12-26 · **Status:** aceita (pedido do dono: «Pode fechar a fase 2, fazer a rodada final e preparar a 1.0.0»)

### Contexto
O critério da F2 está cumprido: golden set com 106 de 106, nota alta com semelhança real, nenhuma regressão. Restavam dois itens de ajuste fino, sem pedido do uso.

### Decisão
1. F2 concluída. «Dois thresholds» e «`PesosScore` editável» passam para a F3.
2. A versão 1.0.0 marca o programa completo para o uso previsto.
3. Depois dela, o projeto descansa. Volta por defeito, planilha nova que case errado, ou incômodo no uso; não para esvaziar a lista de ideias.

### Alternativas consideradas
- **Fazer a F3 antes** — rejeitada: são melhorias que ninguém pediu no uso.
- **Esperar o piloto para dar o 1.0.0** — não seguida: o dono pediu a versão. O que o piloto mostrar vira 1.0.1.

### Consequências
- ⚠️ O dono disse que fez o piloto *[relatado pelo dono]*, mas o disco não tinha rastro dele às 11:57: `destino` vazia e `config.json` do `.exe` sem mudança desde 02:52 *[medido por instrumento]*. O uso no Windows segue sem confirmação.
- **2026-12-29:** o descanso fica para depois da 1.0.1, por causa dos defeitos FIX-015 e FIX-016, achados na revisão de fecho *[proposto pelo assistente]*.

---

## DEC-022 — O histórico do git fica como está
**Data:** 2026-12-29 · **Status:** aceita (escolha do dono)

O `test/planilha_referencia.csv`, retirado na 1.0.0, continua acessível nos commits antigos. O dono foi avisado do que o arquivo contém e decidiu não reescrever o histórico. Não reabrir sem fato novo.

---

## DEC-023 — O sufixo sai como está escrito; `_face2` de fábrica revogado
**Data:** 2026-12-29 · **Status:** aceita (escolha do dono; emenda a DEC-004)

### Contexto
`face 2` → `_face2` nunca foi decisão registrada: era só o valor de fábrica da tabela de sufixos, desde o começo. O FIX-016 tratava como defeito ele não funcionar. O dono discordou: `face 2` deve sair `face 2`, e quem quiser `_face2` escreve `_face2` no campo.

### Decisão
1. O programa escreve o que está em «Reescrever como», e nada além.
2. De fábrica, `face 2`, `face 3`, `face2` e `face3` saem iguais ao que são. O dono citou os dois primeiros; os outros dois seguem a mesma regra *[estendido pelo assistente]*.
3. O `config.json` ganha `versao_config`. Sem ela, os valores de fábrica revogados são trocados na abertura, uma vez só.

### Alternativas consideradas
- **Mudar só o valor de fábrica** — rejeitada: o programa grava a tabela inteira, então o `_face2` já estava no `config.json` do dono sem ele ter escolhido. Com o FIX-016 corrigido, passaria a sair `_face2`.
- **Trocar `_face2` em toda abertura** — rejeitada: desfaria a escolha de quem o escrever de propósito.

### Consequências
- `v2` → `_v2` e `v3` → `_v3` ficam: funcionam desde o início e o dono não os citou. Pergunta aberta no STATUS.
- Nenhum arquivo de `prod-imagens` tem `face` no nome *[medido por instrumento, 2026-12-29]*: nada já feito muda.

---

## FIX-015 — O programa cai no segundo clique em «Escanear» e ao ser fechado durante uma ação
**Data:** 2026-12-29 · **Status:** resolvida (1.0.1)

- **Sintomas** *[medidos por instrumento, no Linux, sem monitor]*, os dois com `QThread: Destroyed while thread is still running` e saída 134:
  - (a) `_escanear()` chamado de novo com a primeira varredura rodando (1.500 arquivos): o programa morre. O log da sessão, que só vive na memória, vai junto, e com ele o desfazer.
  - (b) janela fechada com «Renomear» em andamento: o programa morre no meio do lote. Parte dos arquivos fica renomeada, sem registro e sem desfazer.
- **Causa raiz:** `_escanear` troca `self.thread_varredura` sem ver se a anterior terminou, e o Python destrói a thread viva. `closeEvent` aceita o fechamento sem olhar `thread_acao` nem `thread_varredura`. O `_executar_acao` já se protege da segunda ação; faltou o mesmo nos outros dois.
- **Solução:** `_em_andamento()` diz se há ação ou varredura rodando. Escanear e agir recusam com aviso enquanto houver qualquer uma das duas; `closeEvent` recusa durante a ação e, durante a varredura, pede que ela pare e espera.
- **Conferido** *[medido por instrumento, no Linux, sem monitor]*: com 1.500 arquivos, os cenários (a), (b) e fechar durante a varredura davam saída 134 na 1.0.0; na 1.0.1, terminam normalmente, com o lote inteiro no log.
- **Testes:** `test_gui.py` («Varredura em andamento») e `test_actions.py` («Fechar e escanear durante uma ação»). Falham sem a correção.
- **Não verificado:** o comportamento no Windows. O esperado é o mesmo, porque a regra é do Qt.
- **Lição:** a proteção existia numa das três portas. Ao proteger uma thread, procurar todos os lugares que a trocam ou destroem.

---

## FIX-016 — Sufixo com espaço ignora o campo «Reescrever como»
**Data:** 2026-12-29 · **Status:** resolvida (1.0.1)

- **Sintoma** *[medido por instrumento]*: `… PISO face 2.webp` sai com `face 2` no fim, não `_face2`. `face2`, sem espaço, funciona.
- **Causa raiz:** `separar_sufixos` junta os sufixos achados com espaço, e `reescrever_sufixo` os separa por espaço: `face 2` vira `face` e `2`, e nenhum dos dois está na configuração. Vale para qualquer sufixo com espaço que o dono cadastrar.
- **Solução:** `_destacar_sufixos` acha as entradas da configuração, e as duas funções a usam: nada mais é separado por espaço. O valor que sai mudou com a DEC-023.
- **Conferido** *[medido por instrumento]*: golden set 106 de 106; motor novo e antigo iguais em 402 nomes contra 7 planilhas (2.814 comparações, 196 com sufixo).
- **Por que nenhum teste pegou:** o golden set confere a linha escolhida, não o sufixo reescrito. O teste novo, em `test_gui.py`, confere o nome final.
