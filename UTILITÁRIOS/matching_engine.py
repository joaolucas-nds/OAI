"""
matching_engine.py — Motor de correspondência arquivo↔planilha (puro Python, testável).

Separado da GUI (DEC-002 / ROADMAP F2). Não importa PySide6: pode ser testado
isoladamente com um golden set.

Hierarquia de decisão (DEC-001):
  P1. Código de referência (âncora), confiança 100, em duas passadas (DEC-012):
      a) CAMPO: em 'MARCA - INTERNO - CÓDIGO - DESCRIÇÃO' o código está num campo
         próprio; casa por igualdade, qualquer que seja o tamanho (FIX-009).
      b) TEXTO LIVRE: códigos caçados no nome inteiro, sem medidas nem
         especificações (FIX-007/010), por igualdade ou truncamento (FIX-001/008).
      Código que serve a mais de uma linha: a descrição escolhe, e o resultado sai
      marcado como ambíguo (DEC-017, DEC-018).
  P2. Score fuzzy PONDERADO (DEC-002) — substitui o token_set_ratio puro que
      inflava nota para subconjuntos.

O score ponderado combina:
  - token_sort_ratio  : base sensível a conteúdo extra (não infla com subconjunto)
  - WRatio            : reforço que escolhe estratégia conforme razão de comprimento
  - penalização de cobertura : quantos tokens da planilha ficaram "sem par"
                               (mata o efeito subconjunto do token_set_ratio)
  - bônus de medida   : quando dimensões (70X70, 32X62) coincidem nos dois lados
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from rapidfuzz import fuzz


# ─────────────────────────────────────────────────────────────────────────────
# REGEX E CONSTANTES
# ─────────────────────────────────────────────────────────────────────────────

# Código: sequência alfanumérica com 4+ chars contendo ao menos 1 dígito.
# Captura 1660730013300, PR12147, 00611, 32HDA60, R70181.
REGEX_CODIGO = re.compile(r'\b([A-Za-z]{0,4}\d[\dA-Za-z]{3,})\b')

# Medida/dimensão: 70X70, 32X62, 57,3X57,3, 61X120 etc.
REGEX_MEDIDA = re.compile(r'\b(\d{1,3}(?:,\d+)?X\d{1,3}(?:,\d+)?)\b', re.IGNORECASE)

# Trechos que PARECEM código e não são. Saem do texto ANTES da extração: filtrar
# depois não funciona, porque a REGEX_CODIGO corta a medida em pedaços ('100X').
_NUM_UN = r'\d{1,4}(?:[.,]\d+)?(?:MM|CM|M)?'
REGEX_NAO_CODIGO = re.compile(
    r'(?<![A-Z0-9.,])(?:'
    # medida de 2+ componentes: 85X215X60, 213X150X13CM, 100X 120, 100X150X
    rf'{_NUM_UN}(?:\s*X\s*{_NUM_UN})+X?(?:CX)?'
    r'|\d{1,4}(?:MM|CM|KG|GR|KW|W|VA|V|MA|K|LM|ML|PCS?)'  # unidade colada: 160MM, 30MA
    r'|\d{1,3}(?:AH|A|L|G|M)'                      # 200A, 100L
    r'|\d{1,2}P\d{1,3}A'                          # polos + amperagem: 3P16A
    r'|\d{1,2}X[A-Z]\d{2}'                         # lâmpada x soquete: 1XE27
    r'|\d{1,2}[A-Z]{3,}'                           # contagem + palavra: 1FIXA, 2BITS
    r')(?![A-Z0-9])',
    re.IGNORECASE,
)

# Campo que É um código: uma palavra com dígito, mais um rótulo curto opcional
# ('RT57011 MI'). Pontuação interna faz parte: A402.0, 101.120.Q, UT14-16, 591/1.
REGEX_CAMPO_CODIGO = re.compile(r'(?=[^\s]*\d)([A-Z0-9][A-Z0-9./_\-]*)(?: [A-Z]{1,3})?', re.IGNORECASE)

# Tokens comuns demais para discriminar (peso reduzido na cobertura).
# Aparecem em quase toda linha do catálogo de pisos.
STOPWORDS_CATALOGO = {
    "PISO", "CX", "MT", "MT²", "MT2", "RETIF", "BOLD", "HD",
    "POL", "ACET", "BRIL", "SEMIG", "ABS", "GRANIL", "PORC", "IN", "OUT",
}

GUARDA_COMPRIMENTO_CODIGO = 4  # mínimo p/ aceitar truncamento e p/ dispensar a marca
GUARDA_TRUNCADO_NUMERICO = 6   # idem, código só de dígitos: 2335 é prefixo de Interno alheio


# ─────────────────────────────────────────────────────────────────────────────
# NORMALIZAÇÃO
# ─────────────────────────────────────────────────────────────────────────────

def limpar_valor_planilha(texto: str) -> str:
    """Remove marcadores internos `* # + !` do FINAL do valor da planilha."""
    if not isinstance(texto, str):
        texto = str(texto)
    return re.sub(r'[\s*#+!]+$', '', texto).strip()


def normalizar_texto(texto: str) -> str:
    """Maiúsculas, remove especiais, troca hífen/underscore por espaço, colapsa espaços."""
    if not isinstance(texto, str):
        texto = str(texto)
    texto = texto.upper()
    texto = re.sub(r'[*#+!()\[\]{}²³°]', ' ', texto)
    texto = re.sub(r'[-_/\\]', ' ', texto)
    texto = re.sub(r'\s+', ' ', texto)
    return texto.strip()


def extrair_codigos(texto: str) -> list[str]:
    """
    Caça códigos no texto livre (lista em maiúsculas), EXCLUINDO o que só parece código.

    Medidas (85X215X60), unidades coladas (80X80CM, 3000K) e especificações (1XE27,
    1FIXA) não podem ancorar o match: valem confiança 100 e fariam produtos de mesma
    medida casarem entre si (FIX-004, FIX-007, FIX-010).
    """
    limpo = REGEX_NAO_CODIGO.sub(' ', texto)
    # Fragmento de área: '50MT' vem de '2,50MT²', '35M2' vem de '2,35M2'
    return [c for c in (m.upper() for m in REGEX_CODIGO.findall(limpo))
            if not re.fullmatch(r'\d{2}MT?\d*', c)]


def normalizar_codigo(codigo: str) -> str:
    """Uniformiza a pontuação do código: nome de arquivo não aceita '/', vira '_' ou '-'."""
    return re.sub(r'[./_\-]+', '.', codigo.upper()).strip('.')


def sem_zero_esquerda(codigo: str) -> str:
    """'025167' -> '25167'. Só para código numérico; há arquivo antigo com o zero comido (FIX-005)."""
    return codigo.lstrip('0') if codigo.isdigit() else codigo


def extrair_campos(texto: str) -> tuple[str, list[str]]:
    """
    Lê (marca, códigos declarados) de 'MARCA - INTERNO - CÓDIGO - DESCRIÇÃO'.

    Os códigos são os campos logo após a marca que têm forma de código. A leitura para
    no primeiro que não tem, e o último campo é sempre descrição: um ' - ' no meio da
    descrição ('CARRARA CRISTAL - R53 CX') não vira código. Texto de um campo só com
    forma de código é a coluna de código pura, escolhida na GUI.
    """
    campos = [c.strip() for c in texto.split(' - ')]
    if len(campos) == 1:
        m = REGEX_CAMPO_CODIGO.fullmatch(campos[0])
        return "", [m.group(1).upper()] if m else []
    codigos = []
    for campo in campos[1:-1]:
        m = REGEX_CAMPO_CODIGO.fullmatch(campo)
        if not m:
            break
        codigos.append(m.group(1).upper())
    return re.sub(r'[^A-Z0-9]', '', campos[0].upper()), codigos


def extrair_medidas(texto: str) -> set[str]:
    """Extrai dimensões normalizadas (ex: {'70X70'})."""
    return {m.upper().replace(" ", "") for m in REGEX_MEDIDA.findall(texto)}


def tokens_significativos(texto_norm: str) -> set[str]:
    """Tokens do texto normalizado, sem stopwords de catálogo e sem puramente numéricos curtos."""
    brutos = set(texto_norm.split())
    return {t for t in brutos if t not in STOPWORDS_CATALOGO and len(t) > 1}


# ─────────────────────────────────────────────────────────────────────────────
# SUFIXOS DE VARIAÇÃO
# ─────────────────────────────────────────────────────────────────────────────

def _destacar_sufixos(nome: str, sufixos_cfg: list[dict]) -> tuple[str, list[dict]]:
    """
    Tira do fim do nome os sufixos configurados. Retorna (base, entradas achadas, em ordem).

    Devolve as entradas, não o texto: um sufixo pode ter espaço ('face 2'), então
    separar de novo por espaço não recupera quais eram (FIX-016).
    """
    nome = nome.strip()
    achadas = []

    # Ordena do maior para o menor (detecta '(A)v2' antes de 'v2')
    ordenados = sorted(sufixos_cfg, key=lambda s: len(s["detectar"]), reverse=True)

    # Tenta destacar múltiplos sufixos encadeados no fim do nome
    mudou = True
    while mudou:
        mudou = False
        for entrada in ordenados:
            det = entrada["detectar"].strip()
            if not det:
                continue
            padrao = re.compile(re.escape(det) + r'\s*$', re.IGNORECASE)
            m = padrao.search(nome)
            if m:
                achadas.insert(0, entrada)
                nome = nome[:m.start()].strip()
                mudou = True
                break

    return nome, achadas


def separar_sufixos(nome: str, sufixos_cfg: list[dict]) -> tuple[str, str]:
    """
    Separa a base dos sufixos de variação configurados.
    Suporta sufixos COMPOSTOS (ex: '(A)v2' detecta o mais longo primeiro).
    Retorna (base, sufixo_original_concatenado).
    """
    base, achadas = _destacar_sufixos(nome, sufixos_cfg)
    return base, " ".join(e["detectar"].strip() for e in achadas)


def reescrever_sufixo(sufixo_original: str, sufixos_cfg: list[dict]) -> str:
    """
    Troca cada sufixo detectado pelo que está em «reescrever», preservando a ordem.

    Sai exatamente o que foi configurado, sem nada acrescentado (DEC-023). O que não
    estiver na configuração fica como veio.
    """
    resto, achadas = _destacar_sufixos(sufixo_original, sufixos_cfg)
    partes = [resto] + [e["reescrever"].strip() for e in achadas]
    return " ".join(p for p in partes if p)


# ─────────────────────────────────────────────────────────────────────────────
# SCORE PONDERADO (DEC-002)
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class PesosScore:
    """Pesos do score ponderado. Ajustáveis e persistíveis (config futura)."""
    token_sort: float = 0.45
    wratio: float = 0.25
    cobertura: float = 0.30      # quanto da planilha foi coberto pela base do arquivo
    bonus_medida: float = 6.0    # pontos somados quando a medida coincide
    penalidade_medida: float = 25.0  # pontos SUBTRAÍDOS quando a medida diverge
    teto: float = 100.0


def score_ponderado(base_norm: str, planilha_norm: str, pesos: PesosScore) -> tuple[float, dict]:
    """
    Calcula score 0–100 entre a base do arquivo e a entrada da planilha.

    Decomposição por campos com poder discriminante (Fellegi-Sunter / record linkage):
    - similaridade textual (token_sort + WRatio) — base
    - cobertura de tokens significativos — mata o efeito subconjunto
    - MEDIDA como campo discriminante: 27 medidas distintas nos dados reais;
      medida coincidente reforça (bônus), medida DIVERGENTE penaliza forte —
      é o que separa produtos de descrição parecida mas formato diferente.

    Retorna (score, componentes) — componentes serve para transparência na UI.
    """
    if not base_norm or not planilha_norm:
        return 0.0, {}

    s_sort = fuzz.token_sort_ratio(base_norm, planilha_norm)
    s_wratio = fuzz.WRatio(base_norm, planilha_norm)

    # Cobertura: fração dos tokens significativos da planilha presentes na base.
    tok_base = tokens_significativos(base_norm)
    tok_plan = tokens_significativos(planilha_norm)
    if tok_plan:
        cobertos = len(tok_base & tok_plan)
        cobertura = 100.0 * cobertos / len(tok_plan)
    else:
        cobertura = s_sort

    # MEDIDA como campo discriminante (DEC-005): bônus se coincide, penalidade se diverge.
    med_base = extrair_medidas(base_norm)
    med_plan = extrair_medidas(planilha_norm)
    ajuste_medida = 0.0
    estado_medida = "ausente"
    if med_base and med_plan:
        if med_base & med_plan:
            ajuste_medida = pesos.bonus_medida
            estado_medida = "coincide"
        else:
            ajuste_medida = -pesos.penalidade_medida
            estado_medida = "diverge"

    bruto = (
        pesos.token_sort * s_sort +
        pesos.wratio * s_wratio +
        pesos.cobertura * cobertura +
        ajuste_medida
    )
    score = max(0.0, min(pesos.teto, bruto))

    componentes = {
        "token_sort": round(s_sort, 1),
        "wratio": round(s_wratio, 1),
        "cobertura": round(cobertura, 1),
        "medida": estado_medida,
        "ajuste_medida": ajuste_medida,
    }
    return round(score, 1), componentes


# ─────────────────────────────────────────────────────────────────────────────
# RESULTADO
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class Resultado:
    indice: int | None          # índice da linha na planilha, ou None
    score: float
    metodo: str                 # "código" | "fuzzy" | "nenhum"
    base: str
    sufixo_original: str
    componentes: dict = field(default_factory=dict)
    # True se outra linha serve tão bem quanto a escolhida: mesmo código (DEC-017), ou
    # 2º candidato fuzzy com score próximo.
    ambiguo: bool = False
    codigo_casado: str = ""     # qual código bateu (transparência)
    empatadas: list[int] = field(default_factory=list)  # as OUTRAS linhas do mesmo código
    pela_descricao: bool = False  # True se a descrição desfez o empate; False = ficou a 1ª


# ─────────────────────────────────────────────────────────────────────────────
# MOTOR
# ─────────────────────────────────────────────────────────────────────────────

class MotorMatching:
    """
    Motor hierárquico código→fuzzy ponderado. Recebe listas simples (sem pandas),
    o que o torna trivial de testar.
    """

    def __init__(
        self,
        nomes_planilha: list[str],
        sufixos_cfg: list[dict],
        pesos: PesosScore | None = None,
        margem_ambiguidade: float = 5.0,
    ):
        self.sufixos_cfg = sufixos_cfg
        self.pesos = pesos or PesosScore()
        self.margem_ambiguidade = margem_ambiguidade

        # Pré-computa: limpa marcadores, normaliza, extrai códigos.
        self.nomes_planilha = [limpar_valor_planilha(n) for n in nomes_planilha]
        self.nomes_norm = [normalizar_texto(n) for n in self.nomes_planilha]
        self.codigos_planilha = [extrair_codigos(n) for n in self.nomes_planilha]
        self.campos_planilha = [
            (marca, [normalizar_codigo(c) for c in cods])
            for marca, cods in map(extrair_campos, self.nomes_planilha)
        ]

    # ── Match por campo (FIX-009) ──────────────────────────────────────────
    def _match_campo(self, marca: str, codigos: list[str]) -> list[tuple[int, str]]:
        """
        Casa os códigos DECLARADOS em campo próprio, por igualdade.

        Vence a linha com mais campos iguais (Interno + código), depois a de mesma
        marca. Código curto ('10', '191') só vale com a marca igual: sozinho, ele
        coincide com qualquer catálogo.

        Devolve [(linha, código que bateu)] com TODAS as que empatam no melhor resultado,
        na ordem da planilha. Vazia se nenhuma casa.
        """
        originais = {normalizar_codigo(c): c for c in codigos}  # a tela mostra como no nome
        melhores: list[tuple[int, str]] = []
        melhor_peso = (0, 0, False)
        for idx, (marca_plan, cods_plan) in enumerate(self.campos_planilha):
            mesma_marca = bool(marca) and marca == marca_plan
            iguais = [c for c in originais if c in cods_plan]
            # Zero comido no nome do arquivo vale menos que a igualdade exata.
            sem_zero = [] if iguais else [
                c for c in originais if len(c) >= GUARDA_COMPRIMENTO_CODIGO
                and any(sem_zero_esquerda(c) == sem_zero_esquerda(p) for p in cods_plan)
            ]
            achados = [c for c in iguais or sem_zero
                       if mesma_marca or not marca_plan or len(c) >= GUARDA_COMPRIMENTO_CODIGO]
            if not achados:
                continue
            peso = (1 if iguais else 0, len(achados), mesma_marca)
            candidato = (idx, originais[achados[-1]])
            if peso > melhor_peso:
                melhores, melhor_peso = [candidato], peso
            elif peso == melhor_peso:
                melhores.append(candidato)
        return melhores

    # ── Match no texto livre (bidirecional, FIX-001) ──────────────────────
    @staticmethod
    def _truncado(a: str, b: str) -> bool:
        """
        True se um código é o COMEÇO do outro (PR7067 ↔ PR70671), nos dois sentidos.

        Só o começo: no meio, '3001' casa com '15130010', produto sem relação (FIX-008).
        """
        curto, longo = sorted((a, b), key=len)
        minimo = GUARDA_TRUNCADO_NUMERICO if curto.isdigit() else GUARDA_COMPRIMENTO_CODIGO
        return len(curto) >= minimo and longo.startswith(curto)

    def _match_codigo(self, codigos_arquivo: list[str]) -> list[tuple[int, str]]:
        """Procura os códigos no texto das linhas. Devolve o mesmo que `_match_campo`."""
        melhores: list[tuple[int, str]] = []
        melhor_comp = 0
        for cod_arq in codigos_arquivo:
            for idx, cods_plan in enumerate(self.codigos_planilha):
                for cod_plan in cods_plan:
                    exato = (cod_arq == cod_plan)
                    if exato or self._truncado(cod_arq, cod_plan):
                        comp = max(len(cod_arq), len(cod_plan))
                        # match exato tem prioridade sobre continência de mesmo comprimento
                        peso = comp + (1 if exato else 0)
                        candidato = (idx, cod_plan if exato else f"{cod_arq}~{cod_plan}")
                        if peso > melhor_comp:
                            melhores, melhor_comp = [candidato], peso
                        elif peso == melhor_comp and all(idx != i for i, _ in melhores):
                            melhores.append(candidato)
        return melhores

    # ── Empate de código (DEC-017, DEC-018) ───────────────────────────────
    def _resultado_codigo(self, base: str, sufixo: str,
                          candidatos: list[tuple[int, str]]) -> Resultado:
        """
        Escolhe entre as linhas do mesmo código e monta o Resultado.

        Só concorre a linha com alguma palavra que as outras não têm todas E que está no
        nome do arquivo ('UNIDADE', 'SOLEIRA'); entre essas, vence o maior score. Sem essa
        exigência o score decidiria por tamanho de texto, não por sentido: 'DELTA - 2504-A'
        viraria soleira. Se nenhuma concorre, fica a primeira. Aqui não há stopwords: 'PISO'
        é comum no catálogo e mesmo assim separa piso de soleira.
        """
        escolhido, pela_descricao = candidatos[0], False
        if len(candidatos) > 1:
            base_norm = normalizar_texto(base)
            palavras = {i: set(self.nomes_norm[i].split()) for i, _ in candidatos}
            comuns = set.intersection(*palavras.values())
            no_arquivo = {p for p in base_norm.split() if len(p) > 1} - comuns
            concorrentes = [c for c in candidatos if palavras[c[0]] & no_arquivo]
            if concorrentes:
                escolhido = max(concorrentes, key=lambda c: score_ponderado(
                    base_norm, self.nomes_norm[c[0]], self.pesos)[0])
                pela_descricao = True
        empatadas = [i for i, _ in candidatos if i != escolhido[0]]
        return Resultado(
            indice=escolhido[0], score=100.0, metodo="código",
            base=base, sufixo_original=sufixo, codigo_casado=escolhido[1],
            ambiguo=bool(empatadas), empatadas=empatadas, pela_descricao=pela_descricao,
        )

    # ── Busca principal ────────────────────────────────────────────────────
    def buscar(self, nome_arquivo: str, threshold: float) -> Resultado:
        base, sufixo = separar_sufixos(Path(nome_arquivo).stem, self.sufixos_cfg)
        codigos_arquivo = extrair_codigos(base)
        marca, declarados = extrair_campos(base)
        planilha_tem_campos = any(cods for _, cods in self.campos_planilha)
        # Arquivo que DECLARA o código é procurado só por ele. Número solto na descrição
        # não o substitui: 'ULLIAN - 1637.2' casaria com a 1637.1, a porta do outro lado.
        if declarados and planilha_tem_campos:
            codigos_arquivo = declarados

        # P1a — código declarado em campo próprio
        if declarados:
            candidatos = self._match_campo(marca, declarados)
            if candidatos:
                return self._resultado_codigo(base, sufixo, candidatos)

        # P1b — código no texto livre
        if codigos_arquivo:
            candidatos = self._match_codigo(codigos_arquivo)
            if candidatos:
                return self._resultado_codigo(base, sufixo, candidatos)

        # GUARDA DE CÓDIGO AUSENTE (DEC-006, decisão do usuário):
        # Se o arquivo TEM um código de referência claro (não-medida) mas ele não
        # casa com NENHUMA linha, o produto provavelmente não está cadastrado.
        # Bloqueia o fuzzy de "resgatar" com um produto diferente de nome parecido
        # (ex: 39184 casando com 39182). Mas só bloqueia se o código existe nos
        # códigos DA PLANILHA em algum lugar — se nenhuma linha tem código algum,
        # o catálogo é descrição-pura e o fuzzy deve rodar.
        planilha_tem_codigos = planilha_tem_campos or any(self.codigos_planilha)
        if codigos_arquivo and planilha_tem_codigos:
            return Resultado(
                indice=None, score=0.0, metodo="código_ausente",
                base=base, sufixo_original=sufixo,
                componentes={"motivo": "código do arquivo não existe na planilha"},
            )

        # P2 — fuzzy ponderado
        base_norm = normalizar_texto(base)
        if not base_norm:
            return Resultado(None, 0.0, "nenhum", base, sufixo)

        melhor_score = -1.0
        melhor_idx = None
        melhor_comp = {}
        segundo_score = -1.0
        for idx, plan_norm in enumerate(self.nomes_norm):
            sc, comp = score_ponderado(base_norm, plan_norm, self.pesos)
            if sc > melhor_score:
                segundo_score = melhor_score
                melhor_score, melhor_idx, melhor_comp = sc, idx, comp
            elif sc > segundo_score:
                segundo_score = sc

        if melhor_idx is None or melhor_score < threshold:
            return Resultado(None, melhor_score if melhor_idx is not None else 0.0,
                             "nenhum", base, sufixo, melhor_comp)

        ambiguo = (segundo_score >= 0 and (melhor_score - segundo_score) <= self.margem_ambiguidade)
        return Resultado(
            indice=melhor_idx, score=melhor_score, metodo="fuzzy",
            base=base, sufixo_original=sufixo, componentes=melhor_comp, ambiguo=ambiguo,
        )
