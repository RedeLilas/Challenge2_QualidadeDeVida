"""Orquestrador da conversa (s4-orquestrador-agentes): contrato do POST /orquestrar e etapa de regra.

O contrato está em openspec/changes/archive/2026-11-24-s4-orquestrador-agentes/design.md ("Contrato do POST /orquestrar").
O navegador (web/conversa.js) trabalha com as respostas de exemplo em tests/orquestrar_exemplos.json,
validadas contra estes modelos por tests/test_orquestrar_contrato.py.

A primeira etapa (por_regra) usa as palavras de regras/roteamento.json e só decide quando casa
exatamente um agente numa mensagem sem marca de várias perguntas; nos demais casos, quem escolhe é o LLM.

Desde a s7-orquestrador-langgraph, as etapas são nós de um grafo de estados do LangGraph (fim do módulo).
O grafo é compilado sem checkpointer: nada da conversa fica guardado entre pedidos.
"""
import json
import logging
import re
import typing
from collections.abc import Callable
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Any, Literal, TypedDict

import langsmith
from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app import llm, risco
from app.rag import resposta as rag
from app.risco import normalizar

ARQUIVO_ROTEAMENTO = Path(__file__).resolve().parents[1] / "regras" / "roteamento.json"

# O langsmith vem com o LangGraph. O rastreamento fica desligado pelo código para o processo inteiro, mesmo
# com LANGSMITH_TRACING definida: o texto das conversas nunca vai para o LangSmith (spec privacidade-seguranca,
# "Sem rastreamento externo da conversa"; revisão do PR #239). As chamadas ao grafo também usam
# tracing_context(enabled=False), como segunda barreira.
langsmith.configure(enabled=False)

Agente = Literal["juridico", "beneficios", "triagem", "rede", "fora_do_tema"]
TipoBeneficio = Literal["direito", "explicacao"]
DecididoPor = Literal["regra", "llm", "reserva"]

# Os ids de regras/beneficios.json, mais "outro" para um benefício citado que não tem regra.
Beneficio = Literal["bolsa_familia", "bpc", "auxilio_aluguel", "aluguel_social_df", "outro"]

# As 37 RAs do DF, na mesma ordem de RAS_DF em web/dados.js (s6-ajustes-perfil, tarefa 2.2).
RAS_DO_SITE = (
    "Água Quente",
    "Águas Claras",
    "Arapoanga",
    "Arniqueira",
    "Brazlândia",
    "Candangolândia",
    "Ceilândia",
    "Cruzeiro",
    "Estrutural (SCIA)",
    "Fercal",
    "Gama",
    "Guará",
    "Itapoã",
    "Jardim Botânico",
    "Lago Norte",
    "Lago Sul",
    "Núcleo Bandeirante",
    "Paranoá",
    "Park Way",
    "Planaltina",
    "Plano Piloto",
    "Ponte Alta",
    "Recanto das Emas",
    "Riacho Fundo",
    "Riacho Fundo II",
    "Samambaia",
    "Santa Maria",
    "São Sebastião",
    "SIA",
    "Sobradinho",
    "Sobradinho II",
    "Sol Nascente/Pôr do Sol",
    "Sudoeste/Octogonal",
    "Taguatinga",
    "Varjão",
    "Vicente Pires",
    "26 de Setembro",
)
RaDoSite = Literal[RAS_DO_SITE]  # type: ignore[valid-type]

# Recusa padrão quando o orquestrador escolhe "fora do tema": sem buscar trechos e sem gerar texto com o LLM.
FORA_DO_TEMA = (
    "Esse assunto está fora do que consigo responder aqui. Posso ajudar com direitos e leis sobre "
    "violência contra a mulher, benefícios, avaliação de risco e serviços de atendimento no DF. "
    "Para conversar com alguém, ligue 180 (gratuito, 24 horas) ou procure a Defensoria Pública do DF, "
    "que atende de graça."
)


class PedidoOrquestrar(BaseModel):
    """Só o texto e duas indicações. Campos a mais (perfil, histórico) são recusados com 422."""

    model_config = ConfigDict(extra="forbid")

    texto: str = Field(min_length=1, max_length=2000)
    alerta_visto: bool = False
    ajudando: bool = False


class Campos(BaseModel):
    """Campos tirados do texto da mensagem (nunca do perfil)."""

    model_config = ConfigDict(extra="forbid")

    beneficio: Beneficio | None = None
    ra: RaDoSite | None = None
    # True: violência sexual recente ou sem dizer quando; False: dita como antiga; None: sem menção.
    violencia_sexual_recente: bool | None = None


class Citacao(BaseModel):
    model_config = ConfigDict(extra="forbid")

    lei: str
    artigo: str
    citacao: str
    url: str
    data_acesso: str
    # Começo do texto do artigo citado, para a usuária ler o que a lei diz (#197).
    trecho: str | None = None


class RespostaAgente(BaseModel):
    """O mesmo formato de app.rag.resposta.responder(), mais o aviso da explicação de benefícios."""

    model_config = ConfigDict(extra="forbid")

    resposta: str = Field(min_length=1)
    citacoes: list[Citacao]
    recusada: bool
    # s4-rag-beneficios: "Valores e regras podem mudar por decreto. Norma consultada em DD/MM/AAAA."
    aviso: str | None = None


class RespostaOrquestrar(BaseModel):
    model_config = ConfigDict(extra="forbid")

    risco_imediato: bool
    categoria_risco: str | None
    alerta: str | None
    agente: Agente | None
    tipo: TipoBeneficio | None
    campos: Campos
    resposta: RespostaAgente | None
    outras_perguntas: list[str] = Field(max_length=2)
    excedeu: bool
    decidido_por: DecididoPor | None

    @model_validator(mode="after")
    def _coerente(self):
        so_alerta = self.agente is None
        if self.risco_imediato:
            if not self.alerta or not self.categoria_risco:
                raise ValueError("com risco imediato, alerta e categoria_risco são obrigatórios")
        elif self.alerta is not None or self.categoria_risco is not None:
            raise ValueError("sem risco imediato, alerta e categoria_risco vêm nulos")
        if so_alerta:
            # Sem alerta_visto: só o alerta, nada mais é feito.
            if not self.risco_imediato:
                raise ValueError("agente nulo só na resposta que traz apenas o alerta")
            if (
                self.tipo or self.resposta or self.decidido_por or self.outras_perguntas or self.excedeu
                or self.campos != Campos()
            ):
                raise ValueError("a resposta só com o alerta não traz agente, campos nem resposta")
            return self
        if self.decidido_por is None:
            raise ValueError("decidido_por é obrigatório quando há agente")
        if (self.tipo is not None) != (self.agente == "beneficios"):
            raise ValueError("tipo só é preenchido, e é obrigatório, quando o agente é beneficios")
        no_servidor = self.agente in ("juridico", "fora_do_tema") or self.tipo == "explicacao"
        if no_servidor != (self.resposta is not None):
            raise ValueError("resposta preenchida só para juridico, explicação de benefícios e fora do tema")
        if self.excedeu and len(self.outras_perguntas) != 2:
            raise ValueError("com excedeu, as duas sugestões possíveis são devolvidas")
        return self


class ErroOrquestrar(BaseModel):
    """Resposta 503 quando o LLM não responde ao gerar a resposta jurídica."""

    model_config = ConfigDict(extra="forbid")

    erro: str = Field(min_length=1)


class Decisao(BaseModel):
    """Agente escolhido para uma pergunta, com o tipo (só em benefícios) e os campos tirados do texto."""

    model_config = ConfigDict(extra="forbid")

    agente: Agente
    tipo: TipoBeneficio | None = None
    campos: Campos = Field(default_factory=Campos)

    @model_validator(mode="after")
    def _tipo_so_em_beneficios(self):
        if (self.tipo is not None) != (self.agente == "beneficios"):
            raise ValueError("tipo só é preenchido, e é obrigatório, quando o agente é beneficios")
        return self


@cache
def _roteamento() -> dict:
    dados = json.loads(ARQUIVO_ROTEAMENTO.read_text(encoding="utf-8"))

    def compilar(padroes: list[str]) -> list[re.Pattern]:
        return [re.compile(p) for p in padroes]

    sexual = dados["violencia_sexual"]
    return {
        "minimo_interrogacoes": dados["minimo_interrogacoes_para_varias"],
        "varias": compilar(dados["marcas_varias_perguntas"]),
        "direito": compilar(dados["marcas_direito"]),
        "auxilio_aluguel": compilar(dados["auxilio_aluguel"]),
        "explicar_fonar": compilar(dados["explicar_fonar"]),
        "agentes": {agente: compilar(p) for agente, p in dados["agentes"].items()},
        "beneficios": {beneficio: compilar(p) for beneficio, p in dados["beneficios"].items()},
        "ras": {ra: compilar([p.replace("{pista}", dados["pista_de_lugar"]) for p in ps]) for ra, ps in dados["ras"].items()},
        "relato": compilar([dados["relato_de_violencia"]["quem"] + p for p in dados["relato_de_violencia"]["o_que_faz"]]),
        "sexual": compilar(sexual["menciona"]),
        "sexual_antiga": compilar(sexual["antiga"]),
    }


def _casa(padroes: list[re.Pattern], texto: str) -> bool:
    return any(p.search(texto) for p in padroes)


def _unico(encontrados: list[str]) -> str | None:
    # Mais de um valor citado: não dá para saber qual vale, então fica nulo.
    return encontrados[0] if len(encontrados) == 1 else None


def varias_perguntas(texto: str) -> bool:
    """Marcas de mais de uma pergunta: 2+ "?" separados por texto, "e também", "outra coisa", "além disso" etc."""
    regras, normalizado = _roteamento(), normalizar(texto)
    interrogacoes = len(re.findall(r"\?+", normalizado))
    return interrogacoes >= regras["minimo_interrogacoes"] or _casa(regras["varias"], normalizado)


def campos_do_texto(texto: str) -> Campos:
    """Benefício, RA e violência sexual recente tirados só do texto (nunca do perfil)."""
    regras, normalizado = _roteamento(), normalizar(texto)
    beneficios = [b for b, padroes in regras["beneficios"].items() if _casa(padroes, normalizado)]
    ras = [ra for ra, padroes in regras["ras"].items() if _casa(padroes, normalizado)]
    violencia_sexual_recente = None
    if _casa(regras["sexual"], normalizado):
        # Sem dizer quando, conta como recente: na dúvida, a saúde vem primeiro.
        violencia_sexual_recente = not _casa(regras["sexual_antiga"], normalizado)
    return Campos(beneficio=_unico(beneficios), ra=_unico(ras), violencia_sexual_recente=violencia_sexual_recente)


def por_regra(texto: str) -> Decisao | None:
    """Agente pela regra de palavras-chave, ou None quando a regra não decide (o LLM escolhe)."""
    if varias_perguntas(texto):
        return None
    regras, normalizado = _roteamento(), normalizar(texto)
    if _casa(regras["explicar_fonar"], normalizado):
        return None  # "o que é o Fonar?" não é fazer a avaliação (triagem) nem buscar a delegacia que o aplica (#202)
    direito = _casa(regras["direito"], normalizado)
    agentes, resto = set(), normalizado
    if _casa(regras["auxilio_aluguel"], normalizado):
        # A norma do auxílio-aluguel (Lei 11.340/2006, art. 23, VI) está no eixo jurídico: a explicação vai
        # para o jurídico, e "tenho direito?" vai para a regra de benefícios. O apelido sai do texto para
        # "maria da penha", "juiz" e "auxílio" dentro dele não contarem como outros agentes.
        agentes.add("beneficios" if direito else "juridico")
        for padrao in regras["auxilio_aluguel"]:
            resto = padrao.sub(" ", resto)
    agentes |= {agente for agente, padroes in regras["agentes"].items() if _casa(padroes, resto)}
    if len(agentes) != 1:
        return None
    agente = agentes.pop()
    tipo = ("direito" if direito else "explicacao") if agente == "beneficios" else None
    return Decisao(agente=agente, tipo=tipo, campos=campos_do_texto(texto))


# --- Segunda etapa: classificação pelo LLM (tarefas 2.3 e 2.4) ----------------------------------

# Até 3 perguntas são tratadas: uma respondida e até 2 sugeridas. Com mais, `excedeu`.
MAXIMO_PERGUNTAS = 3

INSTRUCOES_CLASSIFICACAO = (
    "Você encaminha mensagens de um serviço de apoio a mulheres em situação de violência doméstica "
    "no Distrito Federal. Não responda à mensagem: só classifique.\n"
    "Separe a mensagem em perguntas, na ordem em que foram escritas. Reescreva cada uma para ser "
    "entendida sozinha, trocando pronomes pelo assunto (\"onde eu peço ela?\" vira \"Onde peço medida "
    "protetiva?\"), sem acrescentar fatos. Uma mensagem com uma pergunta só gera uma pergunta.\n"
    "Para cada pergunta, escolha um agente desta lista fechada:\n"
    "- juridico: leis, direitos, crimes, medida protetiva, processo, guarda, divórcio, Lei Maria da Penha. "
    "Inclui explicar o auxílio-aluguel da Lei Maria da Penha (\"aluguel da Maria da Penha\", "
    "\"aluguel do juiz\"), o que é o Formulário Nacional de Avaliação de Risco, o Fonar (para que serve, "
    "quem aplica, sigilo), e a mulher que descreve o que o parceiro faz, mesmo sem perguntar nada (\"ele controla meu "
    "dinheiro e não me deixa trabalhar\", \"ele me humilha\"): isso é do tema, nunca fora_do_tema. "
    "Se ela conta o que ele faz e pergunta outra coisa, vale a pergunta: onde pedir ajuda é rede, e medo do que "
    "ele pode fazer é triagem.\n"
    "- beneficios: benefícios sociais (Bolsa Família, BPC, Aluguel Social do DF, Cartão Gás, Prato Cheio "
    "e outros). Use tipo \"direito\" só quando a pessoa pergunta se ela (ou a família dela) tem direito, "
    "pode receber ou se encaixa num benefício. Use tipo \"explicacao\" quando quer saber o que é, como "
    "funciona, quem pode receber ou se existe ajuda ou benefício para uma situação. Exemplos: \"tenho direito "
    "ao bolsa família?\" é direito; \"o governo ajuda quando nasce um bebê?\" e \"tem ajuda pra pagar "
    "enterro?\" são explicacao. O que é preciso para pedir um benefício é beneficios, mesmo citando "
    "medida protetiva ou boletim de ocorrência (\"precisa ter medida protetiva pra pedir o aluguel social?\").\n"
    "- triagem: a pessoa quer saber se ela corre perigo ou qual o nível de risco dela, ou quer fazer a "
    "avaliação de risco.\n"
    "- rede: onde buscar atendimento (delegacia, CRAS, Defensoria, hospital, Casa da Mulher Brasileira).\n"
    "- fora_do_tema: qualquer assunto sem relação com a violência, com os direitos de quem passa por ela ou "
    "com benefícios sociais, como atendimento de banco, risco de investimento ou problema com o chefe.\n"
    "Campos tirados só do texto da mensagem, nunca supostos:\n"
    "- beneficio: \"bolsa_familia\", \"bpc\", \"auxilio_aluguel\", \"aluguel_social_df\", \"outro\" "
    "(benefício citado fora desses) ou null.\n"
    "- ra: a Região Administrativa do DF citada, escrita exatamente como um destes valores: "
    + ", ".join(f'"{ra}"' for ra in RAS_DO_SITE)
    + "; ou null.\n"
    "- violencia_sexual_recente: true se a mensagem fala de violência sexual recente ou sem dizer quando; "
    "false se diz que foi há mais tempo; null se não fala de violência sexual.\n"
    "Responda só com JSON, sem texto fora dele, neste formato:\n"
    '{"perguntas": [{"agente": "juridico", "tipo": null, "pergunta": "...", "beneficio": null, '
    '"ra": null, "violencia_sexual_recente": null}]}\n'
    "O campo tipo é null em todos os agentes, menos em beneficios."
)


class PerguntaClassificada(BaseModel):
    """Um item da saída do LLM. Agente ou tipo inválidos invalidam a saída inteira (vai para a reserva)."""

    agente: Agente
    tipo: TipoBeneficio | None = None
    pergunta: str = Field(min_length=1, max_length=2000)
    beneficio: str | None = None
    ra: str | None = None
    violencia_sexual_recente: bool | None = None

    def decisao(self) -> Decisao:
        # Valores fora do contrato nos campos viram nulos (spec conversa: "RA fora da lista do site").
        beneficio = self.beneficio if self.beneficio in typing.get_args(Beneficio) else None
        ra = self.ra if self.ra in RAS_DO_SITE else None
        campos = Campos(beneficio=beneficio, ra=ra, violencia_sexual_recente=self.violencia_sexual_recente)
        return Decisao(agente=self.agente, tipo=self.tipo, campos=campos)


class SaidaClassificacao(BaseModel):
    perguntas: list[PerguntaClassificada] = Field(min_length=1)


class Classificacao(BaseModel):
    """Resultado das duas etapas: quem decidiu, o agente da pergunta respondida e as sugestões."""

    model_config = ConfigDict(extra="forbid")

    decidido_por: DecididoPor
    decisao: Decisao
    # Texto que o agente recebe: o original com uma pergunta; a pergunta reescrita com várias.
    pergunta: str
    outras_perguntas: list[str] = Field(default_factory=list, max_length=MAXIMO_PERGUNTAS - 1)
    excedeu: bool = False


def montar_mensagens_classificacao(texto: str) -> list[dict]:
    return [
        {"role": "system", "content": INSTRUCOES_CLASSIFICACAO},
        {"role": "user", "content": f"Mensagem: {texto}"},
    ]


def _ler_saida(saida: str) -> list[tuple[Decisao, str]] | None:
    """Perguntas da saída do LLM, ou None se ela não seguir o formato (aceita cercas de código em volta)."""
    bloco = re.search(r"\{.*\}", saida, re.S)
    if bloco is None:
        return None
    try:
        lidas = SaidaClassificacao.model_validate_json(bloco[0])
        return [(p.decisao(), p.pergunta.strip()) for p in lidas.perguntas]
    except ValueError:  # JSON quebrado, agente fora da lista, tipo inválido ou tipo fora de benefícios
        return None


def por_llm(texto: str, cliente) -> list[tuple[Decisao, str]] | None:
    """Perguntas classificadas pelo LLM, na ordem escrita, ou None (saída inválida ou LLM indisponível)."""
    try:
        saida = cliente.responder(montar_mensagens_classificacao(texto), temperatura=0)
    except llm.LLMIndisponivel:
        return None
    return _ler_saida(saida)


# Os benefícios que têm regra de elegibilidade no aparelho (regras/beneficios.json).
BENEFICIOS_COM_REGRA = {"bolsa_familia", "bpc", "auxilio_aluguel", "aluguel_social_df"}


def _ajustar_tipo(decisao: Decisao, pergunta: str) -> Decisao:
    """Trava sobre a saída do LLM: "direito" só vale para um benefício com regra ou com marca de "tenho direito?".

    Os cartões de elegibilidade só existem para os 4 benefícios com regra. Uma pergunta como "o governo ajuda
    quando nasce um bebê?", sem benefício com regra e sem marca de "tenho direito?", vira explicação (RAG de
    benefícios), em vez de mostrar cartões que não respondem a ela.
    """
    if (
        decisao.agente == "beneficios"
        and decisao.tipo == "direito"
        and decisao.campos.beneficio not in BENEFICIOS_COM_REGRA
        and not _casa(_roteamento()["direito"], normalizar(pergunta))
    ):
        return decisao.model_copy(update={"tipo": "explicacao"})
    return decisao


def _nao_recusar_relato(decisao: Decisao, pergunta: str) -> Decisao:
    """Trava sobre a saída do LLM: um relato do que o parceiro ou um familiar faz nunca é fora do tema (#202).

    O LLM vê a pergunta inteira e pode escolher qualquer agente; a trava só troca a recusa pelo jurídico.
    """
    if decisao.agente == "fora_do_tema" and _casa(_roteamento()["relato"], normalizar(pergunta)):
        return Decisao(agente="juridico", campos=decisao.campos)
    return decisao


# --- Grafo da classificação (s7-orquestrador-langgraph, tarefa 2.1) -----------------------------
#
#   START → regra ─(decidiu)→ END
#             └─(não decidiu)→ llm ─(saída válida)→ travas → END
#                                 └─(inválida ou indisponível)→ reserva → END


@dataclass(frozen=True)
class Contexto:
    """O que muda a cada pedido e não entra no estado do grafo: o cliente do LLM e a função do índice."""

    cliente: Any
    indice: Callable | None = None


class EstadoClassificacao(TypedDict, total=False):
    texto: str
    # Saída do LLM: (decisão, pergunta reescrita) na ordem escrita, ou None (inválida ou indisponível).
    perguntas_llm: list[tuple[Decisao, str]] | None
    classificacao: Classificacao


def _no_regra(estado: EstadoClassificacao) -> EstadoClassificacao:
    texto = estado["texto"]
    if decisao := por_regra(texto):
        return {"classificacao": Classificacao(decidido_por="regra", decisao=decisao, pergunta=texto)}
    return {}


def _depois_da_regra(estado: EstadoClassificacao) -> str:
    return "decidiu" if estado.get("classificacao") else "nao_decidiu"


def _no_llm(estado: EstadoClassificacao, runtime: Runtime[Contexto]) -> EstadoClassificacao:
    return {"perguntas_llm": por_llm(estado["texto"], runtime.context.cliente)}


def _depois_do_llm(estado: EstadoClassificacao) -> str:
    return "invalida" if estado["perguntas_llm"] is None else "valida"


def _no_reserva(estado: EstadoClassificacao) -> EstadoClassificacao:
    # O jurídico já tem a própria recusa (similaridade e citação).
    texto = estado["texto"]
    decisao = Decisao(agente="juridico", campos=campos_do_texto(texto))
    return {"classificacao": Classificacao(decidido_por="reserva", decisao=decisao, pergunta=texto)}


def _no_travas(estado: EstadoClassificacao) -> EstadoClassificacao:
    texto, perguntas = estado["texto"], estado["perguntas_llm"]
    # Ordenação estável: triagem primeiro, depois a ordem em que a usuária escreveu.
    ordenadas = sorted(perguntas, key=lambda item: item[0].agente != "triagem")
    decisao, reescrita = ordenadas[0]
    pergunta = texto if len(perguntas) == 1 else reescrita
    decisao = _nao_recusar_relato(_ajustar_tipo(decisao, pergunta), pergunta)
    classificacao = Classificacao(
        decidido_por="llm",
        decisao=decisao,
        # Com uma pergunta só, a reescrita não altera o que a usuária escreveu.
        pergunta=pergunta,
        outras_perguntas=[p for _, p in ordenadas[1:MAXIMO_PERGUNTAS]],
        excedeu=len(perguntas) > MAXIMO_PERGUNTAS,
    )
    return {"classificacao": classificacao}


def _montar_classificacao():
    grafo = StateGraph(EstadoClassificacao, context_schema=Contexto)
    grafo.add_node("regra", _no_regra)
    grafo.add_node("llm", _no_llm)
    grafo.add_node("reserva", _no_reserva)
    grafo.add_node("travas", _no_travas)
    grafo.add_edge(START, "regra")
    grafo.add_conditional_edges("regra", _depois_da_regra, {"decidiu": END, "nao_decidiu": "llm"})
    grafo.add_conditional_edges("llm", _depois_do_llm, {"valida": "travas", "invalida": "reserva"})
    grafo.add_edge("travas", END)
    grafo.add_edge("reserva", END)
    # Sem checkpointer e sem store: o estado de um pedido não fica guardado para o próximo.
    return grafo.compile(name="classificacao")


GRAFO_CLASSIFICACAO = _montar_classificacao()


def classificar(texto: str, cliente) -> Classificacao:
    """Regra, depois LLM, depois reserva no jurídico. A checagem de risco é feita antes, pela rota."""
    # Rastreamento desligado pelo código, mesmo com LANGSMITH_TRACING definida (revisão do PR #239).
    with langsmith.tracing_context(enabled=False):
        saida = GRAFO_CLASSIFICACAO.invoke({"texto": texto}, context=Contexto(cliente=cliente))
    return saida["classificacao"]


# --- Rota: risco, classificação e resposta no mesmo pedido (tarefas 3.1 a 3.3) ------------------

logger = logging.getLogger("rede_lilas.orquestrador")

# Ponto de troca da explicação de benefícios (s4-rag-beneficios, tarefa 3.4): recebe
# (pergunta, indice, cliente) -> dict no formato de app.rag.resposta.responder(). Se for None,
# a explicação volta ao jurídico, como antes da S4: cortar o RAG de benefícios não quebra o orquestrador.
explicar_beneficio: Callable[..., dict] | None = rag.explicar_beneficio

# Jurídico na conversa (fechamento da S4, #84): as instruções do jurídico, sem tirar nenhuma regra, mais o
# limite de tamanho pedido no teste manual. O /juridico continua com INSTRUCOES, como foi avaliado na S3
# (tests/test_instrucoes_sem_rag.py).
LIMITE_TAMANHO = (
    "\n- Responda em no máximo 5 frases curtas. Se o assunto for maior, diga o essencial e indique "
    "a Defensoria Pública do DF ou o Ligue 180 para o resto."
)
INSTRUCOES_JURIDICO_CONVERSA = rag.INSTRUCOES + LIMITE_TAMANHO

# Modo "ajudando outra pessoa" (tarefa 3.4): as instruções do jurídico na conversa mais estas linhas.
# O /juridico nunca usa esta versão.
INSTRUCOES_AJUDANDO = INSTRUCOES_JURIDICO_CONVERSA + (
    "\n- Quem pergunta está ajudando outra mulher, que é a vítima. Fale da vítima em terceira pessoa "
    "(\"ela\") e fale com quem pergunta em segunda pessoa (\"você\").\n"
    "- Além do que os trechos de lei preveem, inclua em uma ou duas frases, sem citar artigo, como apoiar "
    "sem expor a vítima ao agressor: ouvir sem julgar, não confrontar o agressor, não deixar mensagens "
    "sobre o assunto no celular dela e combinar com ela uma forma segura de contato.\n"
    "- Respeite as decisões da vítima: não oriente quem pergunta a agir no lugar dela sem o consentimento "
    "dela. Se ela estiver em perigo agora, diga para ligar 190 e informar o endereço dela."
)


# --- Grafo principal (s7-orquestrador-langgraph, tarefa 2.2) -------------------------------------
#
#   START → risco ─(sinal e sem "Continuar")→ so_alerta → END
#             └─(sem sinal ou com "Continuar")→ classificacao (subgrafo) ─(agente)→ fora_do_tema
#                                                                                │ juridico
#                                                                                │ explicacao_beneficios
#                                                                                │ no_aparelho → montar → END


class EstadoOrquestrar(TypedDict, total=False):
    pedido: PedidoOrquestrar
    texto: str
    sinal: dict | None
    # Chaves do subgrafo de classificação, que roda como um nó deste grafo.
    perguntas_llm: list[tuple[Decisao, str]] | None
    classificacao: Classificacao
    # Resposta gerada no servidor, ou None para os agentes que rodam no aparelho (com o perfil).
    resposta: dict | None
    corpo: dict


def _comum(sinal: dict | None) -> dict:
    return {
        "risco_imediato": sinal is not None,
        "categoria_risco": sinal["categoria"] if sinal else None,
        "alerta": risco.ALERTA if sinal else None,
    }


def _no_risco(estado: EstadoOrquestrar) -> EstadoOrquestrar:
    # Risco imediato antes de tudo, por regra, sem LLM (spec triagem-risco).
    texto = estado["pedido"].texto
    return {"texto": texto, "sinal": risco.avaliar(texto)}


def _depois_do_risco(estado: EstadoOrquestrar) -> str:
    return "so_alerta" if estado["sinal"] and not estado["pedido"].alerta_visto else "classificar"


def _no_so_alerta(estado: EstadoOrquestrar) -> EstadoOrquestrar:
    # Sem o toque em "Continuar com minha pergunta" (ou página antiga): só o alerta, e o texto
    # nunca chega ao LLM. alerta_visto não é controle de segurança: a proteção principal é o
    # alerta no aparelho, antes do envio (design, "Alerta e Continuar com minha pergunta").
    corpo = RespostaOrquestrar(
        **_comum(estado["sinal"]), agente=None, tipo=None, campos=Campos(), resposta=None,
        outras_perguntas=[], excedeu=False, decidido_por=None,
    )  # fmt: skip
    return {"corpo": corpo.model_dump()}


def _escolher_agente(estado: EstadoOrquestrar) -> str:
    decisao = estado["classificacao"].decisao
    explicacao = decisao.agente == "beneficios" and decisao.tipo == "explicacao"
    if decisao.agente == "fora_do_tema":
        return "fora_do_tema"
    if explicacao and explicar_beneficio is not None:
        return "explicacao_beneficios"
    if decisao.agente == "juridico" or explicacao:
        return "juridico"
    return "no_aparelho"  # benefícios ("tenho direito?"), triagem e rede


def _no_fora_do_tema(estado: EstadoOrquestrar) -> EstadoOrquestrar:
    # Recusa padrão: sem índice e sem LLM de resposta.
    return {"resposta": {"resposta": FORA_DO_TEMA, "citacoes": [], "recusada": True}}


def _no_explicacao_beneficios(estado: EstadoOrquestrar, runtime: Runtime[Contexto]) -> EstadoOrquestrar:
    contexto = runtime.context
    return {"resposta": explicar_beneficio(estado["classificacao"].pergunta, contexto.indice(), contexto.cliente)}


def _no_juridico(estado: EstadoOrquestrar, runtime: Runtime[Contexto]) -> EstadoOrquestrar:
    # Pode lançar llm.LLMIndisponivel: a exceção sobe do grafo até a rota, que devolve 503.
    contexto = runtime.context
    instrucoes = INSTRUCOES_AJUDANDO if estado["pedido"].ajudando else INSTRUCOES_JURIDICO_CONVERSA
    pergunta = estado["classificacao"].pergunta
    return {"resposta": rag.responder(pergunta, contexto.indice(), contexto.cliente, instrucoes=instrucoes)}


def _no_aparelho(estado: EstadoOrquestrar) -> EstadoOrquestrar:
    return {"resposta": None}


def _no_montar(estado: EstadoOrquestrar) -> EstadoOrquestrar:
    classificacao = estado["classificacao"]
    # Só o rótulo de quem decidiu e o agente: nunca o texto, as perguntas reescritas ou os campos.
    logger.info("roteamento decidido_por=%s agente=%s", classificacao.decidido_por, classificacao.decisao.agente)
    corpo = RespostaOrquestrar(
        **_comum(estado["sinal"]),
        agente=classificacao.decisao.agente,
        tipo=classificacao.decisao.tipo,
        campos=classificacao.decisao.campos,
        resposta=estado["resposta"],
        outras_perguntas=classificacao.outras_perguntas,
        excedeu=classificacao.excedeu,
        decidido_por=classificacao.decidido_por,
    )
    return {"corpo": corpo.model_dump()}


AGENTES_DO_GRAFO = ("fora_do_tema", "juridico", "explicacao_beneficios", "no_aparelho")


def _montar_orquestrar():
    grafo = StateGraph(EstadoOrquestrar, context_schema=Contexto)
    grafo.add_node("risco", _no_risco)
    grafo.add_node("so_alerta", _no_so_alerta)
    grafo.add_node("classificacao", GRAFO_CLASSIFICACAO)
    grafo.add_node("fora_do_tema", _no_fora_do_tema)
    grafo.add_node("juridico", _no_juridico)
    grafo.add_node("explicacao_beneficios", _no_explicacao_beneficios)
    grafo.add_node("no_aparelho", _no_aparelho)
    grafo.add_node("montar", _no_montar)
    grafo.add_edge(START, "risco")
    grafo.add_conditional_edges("risco", _depois_do_risco, {"so_alerta": "so_alerta", "classificar": "classificacao"})
    grafo.add_edge("so_alerta", END)
    grafo.add_conditional_edges("classificacao", _escolher_agente, {a: a for a in AGENTES_DO_GRAFO})
    for agente in AGENTES_DO_GRAFO:
        grafo.add_edge(agente, "montar")
    grafo.add_edge("montar", END)
    # Sem checkpointer e sem store (spec privacidade-seguranca, "Sem estado da conversa no servidor").
    return grafo.compile(name="orquestrar")


GRAFO_ORQUESTRAR = _montar_orquestrar()


def orquestrar(pedido: PedidoOrquestrar, *, indice: Callable, cliente) -> dict:
    """Corpo da resposta do POST /orquestrar. `indice` é chamado só se algum agente precisar dele.

    Pode lançar llm.LLMIndisponivel ao gerar a resposta: a rota devolve 503.
    """
    # Rastreamento desligado pelo código, mesmo com LANGSMITH_TRACING definida: o texto nunca vai para o
    # LangSmith (spec privacidade-seguranca, "Sem rastreamento externo da conversa"; revisão do PR #239).
    with langsmith.tracing_context(enabled=False):
        saida = GRAFO_ORQUESTRAR.invoke({"pedido": pedido}, context=Contexto(cliente=cliente, indice=indice))
    return saida["corpo"]
