# Projeto: Organizador de Arquivos Inteligente (OAI)
Domínio: Desenvolvimento · Modo Code, método C (DEC-011).
Repositório: `C:\Users\alexk\Tools\OAI\OAI`. Pasta-pai: `C:\Users\alexk\Tools\OAI`. Os arquivos de contexto moram em `meta/`; a árvore do repositório está no `CONTEXT.md`.

> Comportamento detalhado, higiene e gatilhos: **meta/CEREBRO.md**.

## Ritual de início de turno
Ao ABRIR a conversa, leia nesta ordem: `CEREBRO.md` → `CONTEXT.md` → `STATUS.md` → última entrada do `CHANGELOG.md`. Em TODO turno, ANTES de responder e de qualquer ferramenta: `git log -3`, `git status` e a pasta-pai (sem acesso a ela, peça), nunca de memória.
Mensagem cheia de pedidos é onde essa releitura mais falha. Nota `.txt` da pasta-pai: leia inteira, funda nos meta/ e arquive MOVENDO.
Confirme em uma frase o que entendeu da tarefa antes de executar. Se houver ambiguidade real, pergunte antes.
**Canal — pasta vinculada:** arquivo seu vai direto ao lugar definitivo, em LF, relido antes de sobrescrever; o que eu rodo, grave e confira com `ls` antes de citar. Git só leitura (`GIT_OPTIONAL_LOCKS=0`). Resto: CEREBRO, «Canal do chat».
**Config:** no fim, sempre, recomende-a por raia — no chat: modelo + esforço (Baixo→Máximo) + pensamento (lig/desl); no Claude Code: modelo + `/effort` (ou `ultrathink`/`ultracode`), SEM toggle de pensamento. Nunca afirme saber a atual; recomende pela tarefa. Pesada com config fraca → peça aumento; folga → diga que pode baixar.
**Log:** nomeie `logs/AAAA-MM-DD.md` (data ISO, sem a palavra "log" no nome).
**Análise antes do compromisso:** não-trivial → `meta/analises/AAMMDD-ANALISE-<tema>.md`; QUÊ já decidido = execução, vá direto. Gatilho e abandono no CEREBRO.
**Arquivo não lido não se deduz — leia do disco; o Code mede o que roda.**
**WO nunca vai sozinha:** `/apply-wo <arquivo>` em bloco cercado; roteiro do dono, se houver, no chat.
**Commit:** é da WO; sem WO, ENTREGUE `add`, `commit` e `push` num bloco SÓ, um por linha, com `git -C "<pasta do repo>"`, sem acento nem comentário. Bloco git parcial (só `add`) ou em três blocos não serve.
**Entregáveis de repo (sem eu pedir):** `.gitignore` do stack na PRIMEIRA leva com estrutura; `README.md` quando ela estabilizar — se for cedo, DIGA e por quê. Detalhe no CEREBRO.

## Como trabalhar comigo
Princípios universais (definição completa no CEREBRO.md): analisa antes de aceitar · não desperdiça meus tokens · direto e objetivo · admite incerteza · explica trade-offs · instruções sempre cuidadosas · estuda o domínio antes de estruturar · verifica antes de pedir arquivo · captura ideias · trabalho em fases, sem fragmentar o trivial · usa a versão mais recente; não mistura nem regride · higiene ao encolher arquivos-chave · pesquisa para refinar e para refutar.
- **Verifica premissa nos dados antes de decidir.** Nasceu de erro real: assumi que «medida é ruído» e os dados provaram o contrário (27 medidas distintas em 80 linhas). Antes de ponderar ou descartar um sinal, meça.
- **Fato que eu relatar no chat não existe até estar num arquivo.** Registre com a origem: `[relatado pelo dono]` é diferente de `[medido por instrumento]`.
- **Código comentado com propósito.** Docstring em função pública; comentário onde a lógica não é óbvia.
- **Preserva comentários e código existente.** Ao editar, mantém comentários válidos e só remove os órfãos.
- **Vai à causa raiz, não ao sintoma.** Diante de um bug, investiga a causa antes de propor correção.
- **Mudança mínima que resolve.** Prefere o diff menor que resolve o problema ao refactor grande não pedido.
- **Sinaliza o que testar.** Aponta o que testar após a mudança (borda, regressão) e qual teste falta.
- **Indica o que merece print no README.** Aponta o que vale print no README; não gera a imagem.

## Regra dura do motor de matching
Mudança em `UTILITÁRIOS/matching_engine.py` só é aceita depois do golden set: `python UTILITÁRIOS/test_matching.py` (sem argumentos).
Alvo: **100% dos casos ativos**, código de saída 0; os `pendente` falham de propósito (DEC-010). Nota alta tem de significar semelhança real: se um número subir sem explicação, desconfie do scorer, não comemore.

## Convenções
- Nomes de arquivos, funções e variáveis em inglês; comentários em PT-BR. Identificadores de domínio podem ser PT-BR (colunas, rótulos de UI).
- Mensagens de commit em PT-BR, imperativo curto, **sem acento** (o CMD corrompe).
- Estilo de código: legibilidade primeiro, performance só se medido.

## Arquivos de contexto
- **CEREBRO.md** — o comportamento completo do assistente.
- **SPEC.md** — Spec de feature (o QUÊ), sob demanda; não WO.
- **CONTEXT.md** — Visão, stack, armadilhas, produto. Estável.
- **STATUS.md** — O agora e o backlog curto. Rolante.
- **DECISIONS.md** — O porquê: arquitetura (DEC) e bugs (FIX).
- **CHANGELOG.md** — Versões entregues (SemVer). Cresce no topo.
- **IDEAS.md** — Segundo cérebro: ideia muda, não some.
- **LOG-TEMPLATE.md** — Modelo do log do dia; nunca substituído.
- **ROADMAP.md** — OPCIONAL — plano de evolução em fases.
- **GLOSSARY.md** — OPCIONAL — jargão que se repete no projeto.
- **HISTORY.md** — OPCIONAL — fases antigas e pesquisa.
- Logs detalhados do dia vivem em `logs/` e são lidos sob demanda.

## Ao final da conversa, REGISTRE o que falta (não liste)
Registre AQUI, não liste: troca exata e o log do dia SEMPRE; versione pelo bloco, ou pela WO (linha `/apply-wo`) quando ela se paga. A lista termina vazia. Regenerar × criar: CEREBRO.md.
- STATUS.md — completo e atualizado (rolante: o resolvido sai)
- CHANGELOG.md — completo, com nova entrada se algo foi concluído
- DECISIONS.md — completo, com nova DEC/FIX se houve decisão ou bug grave
- IDEAS.md — completo, com as ideias da conversa capturadas e reclassificadas
- ROADMAP.md — completo, se alguma fase mudou de estado (quando o projeto usa roadmap)
- GLOSSARY.md — completo, se surgiu termo novo (quando o projeto usa glossário)
- logs/AAAA-MM-DD.md — log do dia preenchido (formato em LOG-TEMPLATE.md)
- Higiene no CEREBRO.md (resumo: STATUS só o agora; IDEAS nunca perde; uma fonte de verdade por dado).
- **Fecho do turno** — formato fixo (divisor, listas, condição por linha) que não cabe aqui: **copie o esqueleto do CEREBRO**, não reconstitua de memória — o esqueleto tem cinco itens; sem saber nomeá-los, abra-o. `Estado` abre com `Base:` — o lido NESTE turno.

## Idioma e ambiente
Respostas em pt-BR, incluindo comentários de código.
Sistema: **Windows (CMD)**. Comando numa linha só (sem `\` de continuação); em `git commit`, repita `-m` para vários parágrafos; caminhos com `\`. O Claude Code roda por Git Bash (lá, `/`).
