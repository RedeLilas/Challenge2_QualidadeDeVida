"""PWA servida pelo FastAPI, rota de mensagem, perfil local, benefícios e rede de proteção (s2 e s3)."""
import json
import logging
import re
from pathlib import Path

import pytest
import quickjs
from fastapi.testclient import TestClient

from app import llm, main
from app.config import TIMEOUT_PADRAO, ConfigIncompleta
from app.main import app

RAIZ = Path(__file__).resolve().parents[1]
APIS_ARMAZENAMENTO = ("localStorage", "sessionStorage", "indexedDB", "document.cookie")

# Frase fictícia: nunca usar relatos reais em testes.
PERGUNTA = "Pergunta fictícia de teste sobre auxílio"


class LLMFalso:
    def __init__(self, resposta="Resposta fictícia.", erro=None):
        self.resposta, self.erro, self.recebido = resposta, erro, None

    def responder(self, mensagens):
        self.recebido = mensagens
        if self.erro:
            raise self.erro
        return self.resposta


@pytest.fixture
def cliente():
    # As rotas chamam main.cliente_llm() depois da checagem de risco; os testes trocam a função.
    original = main.cliente_llm
    yield TestClient(app)
    main.cliente_llm = original


def usar(llm_falso):
    main.cliente_llm = lambda: llm_falso
    return llm_falso


def _scripts_usam_armazenamento(textos_por_arquivo, permitidos=("perfil.js",)):
    """Retorna os nomes dos scripts fora de `permitidos` que acessam APIs de armazenamento."""
    violacoes = []
    for nome, codigo in textos_por_arquivo.items():
        if nome in permitidos:
            continue
        for api in APIS_ARMAZENAMENTO:
            if f"{api}." in codigo or f"{api}[" in codigo:
                violacoes.append((nome, api))
    return violacoes


def test_raiz_serve_a_tela_de_conversa(cliente):
    resposta = cliente.get("/")
    assert resposta.status_code == 200
    assert "text/html" in resposta.headers["content-type"]
    assert "<title>Anotações</title>" in resposta.text
    assert 'id="sair"' in resposta.text


@pytest.mark.parametrize(
    "caminho",
    [
        "/app.js",
        "/perfil.js",
        "/beneficios.js",
        "/triagem.js",
        "/dados.js",
        "/conversa.js",
        "/rede.js",
        "/risco.js",
        "/audio.js",
        "/styles.css",
        "/sw.js",
        "/regras/beneficios.json",
        "/regras/triagem_fonar.json",
        "/regras/risco_imediato.json",
        "/icones/icone-192.png",
        "/icones/icone-512.png",
    ],
)
def test_arquivos_da_interface(cliente, caminho):
    assert cliente.get(caminho).status_code == 200


def test_manifest_discreto_e_instalavel(cliente):
    resposta = cliente.get("/manifest.webmanifest")
    assert resposta.headers["content-type"].startswith("application/manifest+json")
    manifest = json.loads(resposta.text)
    assert manifest["display"] == "standalone"
    assert {"192x192", "512x512"} <= {icone["sizes"] for icone in manifest["icons"]}
    visivel = " ".join([manifest["name"], manifest["short_name"], manifest["description"]]).lower()
    for palavra in ("violência", "mulher", "denúncia", "lilás", "rede"):
        assert palavra not in visivel


def test_service_worker_nao_guarda_a_conversa_e_inclui_novos_arquivos(cliente):
    sw = cliente.get("/sw.js")
    assert sw.headers["cache-control"] == "no-cache"
    assert '"/mensagem"' not in sw.text
    assert 'pedido.method !== "GET"' in sw.text
    for item in (
        '"/app.js"',
        '"/perfil.js"',
        '"/beneficios.js"',
        '"/triagem.js"',
        '"/dados.js"',
        '"/conversa.js"',
        '"/risco.js"',
        '"/regras/beneficios.json"',
        '"/regras/triagem_fonar.json"',
        '"/regras/risco_imediato.json"',
        '"/rede-protecao"',
        '"/rede.js"',
        '"/cep-ra"',
        '"/audio.js"',
    ):
        assert item in sw.text


def test_interface_permite_armazenamento_apenas_em_perfil_js():
    # s3-frontend-e-perfil (tarefa 2.2) e s4-orquestrador-agentes (tarefa 4.7): verifica todos os scripts de web/
    scripts = {p.name: p.read_text(encoding="utf-8") for p in sorted((RAIZ / "web").glob("*.js"))}
    assert "perfil.js" in scripts and "app.js" in scripts and "beneficios.js" in scripts and "conversa.js" in scripts
    assert _scripts_usam_armazenamento(scripts) == []

    # Em perfil.js, somente localStorage é usado (nunca sessionStorage, indexedDB ou cookies)
    codigo_perfil = scripts["perfil.js"]
    # perfil.js usa localStorage por uma variável ("s = storage || localStorage"), sem "localStorage.".
    # Os comentários saem antes da busca, para a menção no cabeçalho não bastar.
    sem_comentarios = re.sub(r"//[^\n]*", "", codigo_perfil)
    assert re.search(r"\blocalStorage\b", sem_comentarios)
    for api_proibida in ("sessionStorage", "indexedDB", "document.cookie"):
        assert f"{api_proibida}." not in codigo_perfil and f"{api_proibida}[" not in codigo_perfil

    # Confirma que a verificação falha caso app.js ou outro script passe a usar armazenamento
    scripts_Simulados = dict(scripts, **{"app.js": scripts["app.js"] + "\nlocalStorage.setItem('x', '1');"})
    assert _scripts_usam_armazenamento(scripts_Simulados) == [("app.js", "localStorage")]


def test_audio_js_nao_guarda_o_audio_no_aparelho():
    # s5-entrada-audio, tarefa 3.1: o áudio fica só na memória da aba.
    codigo = re.sub(r"//[^\n]*", "", (RAIZ / "web" / "audio.js").read_text(encoding="utf-8"))
    for proibido in ("localStorage", "sessionStorage", "indexedDB", "caches", "document.cookie", "createObjectURL", "download"):
        assert proibido not in codigo, proibido
    # Só fala com o servidor da própria aplicação, sem cache.
    assert re.findall(r'"(/[a-z]+)"', codigo) == ["/transcrever"]
    assert 'cache: "no-store"' in codigo


def test_navegacao_secoes_saida_rapida_e_conversa_inicial(cliente):
    # s3-frontend-e-perfil, tarefa 1.1
    html = cliente.get("/").text
    for secao_id in ("sec-home", "sec-screening", "sec-benefits", "sec-rights", "sec-places", "sec-fonar"):
        assert f'id="{secao_id}"' in html

    # O cabeçalho com Saída rápida, Apagar meus dados e 180/190 fica fora das seções (visível em todas as telas)
    pos_header_fim = html.index("</header>")
    pos_main_inicio = html.index("<main")
    trecho_header = html[:pos_header_fim]
    assert pos_header_fim < pos_main_inicio
    assert 'id="sair"' in trecho_header
    assert 'id="apagar-dados"' in trecho_header
    assert 'href="tel:180"' in trecho_header
    assert 'href="tel:190"' in trecho_header

    # A conversa está presente na página inicial pronta para digitar
    assert 'id="conversa"' in html
    assert 'id="envio"' in html
    assert 'id="texto"' in html


def test_saida_rapida_e_apagar_dados_preservam_service_worker(cliente):
    # s3-frontend-e-perfil, tarefas 2.3 e 2.4
    codigo = cliente.get("/app.js").text
    assert "location.replace(SITE_NEUTRO)" in codigo

    # sair() apaga a conversa e o perfil
    # Até a chave que fecha a função no início da linha: "{}" dentro do corpo não encerra o bloco.
    bloco_sair = re.search(r"function sair\(\)\s*\{(.*?)\n\}", codigo, re.S).group(1)
    assert "apagarConversa()" in bloco_sair
    assert "Perfil.apagar()" in bloco_sair

    # pagehide apaga apenas a conversa em memória (incluindo sugestões, texto em espera e modo ajudando),
    # mantendo o perfil salvo no navegador (s4-orquestrador-agentes, tarefas 4.5 e 4.6)
    assert 'window.addEventListener("pagehide", apagarConversa);' in codigo
    bloco_apagar_conversa = re.search(r"function apagarConversa\(\)\s*\{(.*?)\n\}", codigo, re.S).group(1)
    assert 'textoAguardandoAlerta = "";' in bloco_apagar_conversa
    assert "sugestoesConversa = [];" in bloco_apagar_conversa
    assert "modoAjudando = false;" in bloco_apagar_conversa
    assert "lista.replaceChildren()" in bloco_apagar_conversa

    # apagarMeusDados() remove apenas o perfil e dados em memória, sem apagar o cache do Service Worker
    bloco_apagar = re.search(r"function apagarMeusDados\(\)\s*\{(.*?)\n\}", codigo, re.S).group(1)
    assert "Perfil.apagar()" in bloco_apagar
    assert "caches.delete" not in codigo


def test_perfil_e_respostas_de_beneficios_nunca_saem_do_aparelho(cliente):
    # s3-frontend-e-perfil (tarefa 2.5) e s3-beneficios (tarefa 3.1)
    for caminho_js in sorted((RAIZ / "web").glob("*.js")):
        if caminho_js.name == "sw.js":
            continue
        codigo = caminho_js.read_text(encoding="utf-8")
        # Nenhuma chamada fetch() pode enviar perfilUsuario, respostasEspecificasBeneficios ou respostasFonar
        for chamada_fetch in re.findall(r"fetch\([^;]+", codigo, re.S):
            assert "perfilUsuario" not in chamada_fetch
            assert "respostasEspecificasBeneficios" not in chamada_fetch
            assert "respostasFonar" not in chamada_fetch
            assert "Perfil." not in chamada_fetch

    # A tela de Benefícios avalia localmente com Beneficios.avaliar e mostra referências legais, aviso e CRAS
    app_js = cliente.get("/app.js").text
    html = cliente.get("/").text
    assert 'src="/beneficios.js"' in html
    assert 'src="/triagem.js"' in html
    assert 'id="benefits-specific-questions"' not in html
    assert "Beneficios.avaliar(regrasDeBeneficios, entradaPerfil)" in app_js
    assert "Triagem.avaliar(regrasDeTriagem, respostasFonar)" in app_js
    assert "ordemRespostasFonar.pop()" in app_js
    assert "CRAS mais próximo" in html


def test_beneficios_usa_so_perfil_com_atalho_e_sem_cartao_proprio(cliente):
    # s6-ajustes-perfil, tarefa 3.3 (#178)
    html = cliente.get("/").text
    app_js = cliente.get("/app.js").text
    dados_js = cliente.get("/dados.js").text

    assert "benefits-specific-questions" not in html
    assert "PERGUNTAS_ESPECIFICAS_BENEFICIOS" not in dados_js
    assert "renderizarPerguntasEspecificasBeneficios" not in app_js
    assert "obterEspecificasBeneficios" not in app_js
    assert 'no formulário' in app_js and "nomeAbaEtapa" in app_js
    assert "abrirEtapaFormulario" in app_js

    # Mudar boletim_ocorrencia no formulário recalcula o Aluguel Social DF, atalho abre a etapa certa
    # e Apagar dados limpa tudo do armazenamento
    js = quickjs.Context()
    js.eval("var _s = {}; var localStorage = { getItem: k => _s[k] || null, setItem: (k, v) => _s[k] = String(v), removeItem: k => delete _s[k] };")
    js.eval(dados_js)
    js.eval(cliente.get("/perfil.js").text)
    js.eval(cliente.get("/beneficios.js").text)
    regras = (RAIZ / "regras" / "beneficios.json").read_text(encoding="utf-8")
    js.eval(f"var REGRAS = {regras};")

    # Carrega nomeAbaEtapa e etapaFaltanteParaBeneficio reais do web/app.js
    m_atalho = re.search(
        r"function nomeAbaEtapa\(.*?\n\}\n\nfunction etapaFaltanteParaBeneficio\(.*?\n\}",
        app_js,
        re.S,
    )
    assert m_atalho is not None
    js.eval(m_atalho.group(0))

    base_perfil = {
        "ra": "Ceilândia",
        "moradia": "Preciso sair de casa com urgência para me proteger",
        "renda": "Até R$ 218 por mês",
        "pessoas_casa": "2 pessoas",
        "filhos": "Não tenho filhos ou dependentes",
        "idade": "30 a 59 anos",
        "estado_civil": "Solteira (namoro ou ex-namorado)",
        "cadunico": "Sim, está atualizado (nos últimos 2 anos)",
        "inss": "Desempregada / sem renda própria",
        "medida_protetiva": "Não pedi medida protetiva",
        "deficiencia": "Não",
        "boletim_ocorrencia": "Não",
        "acompanhamento_psicossocial": "Sim",
    }
    js.eval(f"Perfil.salvar({json.dumps(base_perfil)});")
    antes = json.loads(
        js.eval('JSON.stringify(Beneficios.avaliar(REGRAS, Perfil.paraAvaliacaoBeneficios(Perfil.ler())).find(b => b.id === "aluguel_social_df"))')
    )
    assert antes["status"] != "provavel"

    base_perfil["boletim_ocorrencia"] = "Sim"
    js.eval(f"Perfil.salvar({json.dumps(base_perfil)});")
    depois = json.loads(
        js.eval('JSON.stringify(Beneficios.avaliar(REGRAS, Perfil.paraAvaliacaoBeneficios(Perfil.ler())).find(b => b.id === "aluguel_social_df"))')
    )
    assert depois["status"] == "provavel"

    casos_atalho = [
        ("bpc", {**base_perfil, "deficiencia": "Prefiro não informar", "cadunico": "Não sei se tenho"}, "deficiencia", "Deficiência"),
        ("bpc", {**base_perfil, "idade": "Prefiro não informar", "deficiencia": "Não"}, "idade", "Sua idade"),
        ("aluguel_social_df", {**base_perfil, "boletim_ocorrencia": "Sim", "acompanhamento_psicossocial": "Prefiro não informar", "pessoas_casa": "Prefiro não informar"}, "acompanhamento_psicossocial", "Acompanhamento"),
        ("aluguel_social_df", {**base_perfil, "medida_protetiva": "Prefiro não informar", "boletim_ocorrencia": "Não"}, "medida_protetiva", "Medida Protetiva"),
        ("aluguel_social_df", {**base_perfil, "medida_protetiva": "Não pedi medida protetiva", "boletim_ocorrencia": "Prefiro não informar"}, "boletim_ocorrencia", "Boletim de Ocorrência"),
        ("aluguel_social_df", {**base_perfil, "boletim_ocorrencia": "Sim", "moradia": "Prefiro não informar"}, "moradia", "Moradia"),
        ("bolsa_familia", {**base_perfil, "renda": "Prefiro não informar"}, "renda", "Renda da casa"),
        # Faixa que cruza o limite (#217): a renda foi marcada, mas o atalho leva a ela para digitar o valor.
        ("bolsa_familia", {**base_perfil, "renda": "Até R$ 600 por mês"}, "renda", "Renda da casa"),
        ("bolsa_familia", {**base_perfil, "renda": "1500", "pessoas_casa": "5 ou mais pessoas"}, "pessoas_casa", "Pessoas na casa"),
    ]
    for id_ben, perfil_caso, etapa_esperada, aba_esperada in casos_atalho:
        js.eval(f"var _e = Perfil.paraAvaliacaoBeneficios({json.dumps(perfil_caso)});")
        js.eval(f'var _it = Beneficios.avaliar(REGRAS, _e).find(b => b.id === "{id_ben}");')
        assert js.eval(' _it.status ') == "faltam_informacoes", f"{id_ben} deveria dar faltam_informacoes: {perfil_caso}"
        etapa = js.eval("etapaFaltanteParaBeneficio(_it, _e)")
        assert etapa == etapa_esperada, f"Esperado {etapa_esperada} para {id_ben}, veio {etapa}"
        assert js.eval(f"nomeAbaEtapa({json.dumps(etapa)})") == aba_esperada

    js.eval("Perfil.apagar();")
    assert json.loads(js.eval("JSON.stringify(Object.keys(_s))")) == []
    lido_apos_apagar = json.loads(js.eval("JSON.stringify(Perfil.ler())"))
    assert lido_apos_apagar["deficiencia"] == ""
    assert lido_apos_apagar["boletim_ocorrencia"] == ""
    assert lido_apos_apagar["acompanhamento_psicossocial"] == ""


def test_bloqueio_de_beneficios_e_locais_sem_perfil_e_liberacao_de_triagem_e_conversa(cliente):
    # s3-frontend-e-perfil, tarefa 3.1
    codigo = cliente.get("/app.js").text
    assert 'const exigePerfil = ["benefits", "rights", "places"].includes(destino);' in codigo
    assert "const estaCompleto = typeof Perfil !== \"undefined\" && Perfil.completo(perfilUsuario);" in codigo
    assert 'if (exigePerfil && !estaCompleto)' in codigo
    assert 'secaoAtual = "screening";' in codigo


def test_rota_rede_protecao_sem_parametros_e_tela_onde_buscar_ajuda(cliente):
    # s3-frontend-e-perfil, tarefa 3.2
    resposta = cliente.get("/rede-protecao")
    assert resposta.status_code == 200
    assert resposta.headers["cache-control"] == "no-cache"
    servicos = resposta.json()
    assert isinstance(servicos, list) and len(servicos) >= 20
    campos_esperados = {
        "nome",
        "tipo",
        "endereco",
        "ra",
        "cep",
        "telefone",
        "horario",
        "fonte_url",
        "data_verificacao",
    }
    for s in servicos:
        assert campos_esperados <= set(s.keys())

    # Na tela Onde buscar ajuda, a busca é um GET sem parâmetros e ordena a RA do perfil primeiro
    codigo = cliente.get("/app.js").text
    assert 'const ROTA_REDE = "/rede-protecao";' in codigo
    assert "fetch(ROTA_REDE)" in codigo
    assert "s.fonte_url" in codigo
    assert "s.data_verificacao" in codigo
    assert "Confirme por telefone antes de ir" in codigo
    assert "nomeDaRaNoSite(a.ra) === raAlvo ? 0 : 1" in codigo


def test_tela_espera_mais_que_o_servidor(cliente):
    # O servidor desiste primeiro e devolve a mensagem com o Ligue 180; o limite da tela
    # é só a rede de segurança para quando a conexão cai.
    codigo = cliente.get("/app.js").text
    limite_ms = int(re.search(r"const TEMPO_LIMITE_MS = (\d+);", codigo).group(1))
    assert TIMEOUT_PADRAO * 1000 < limite_ms <= TIMEOUT_PADRAO * 1000 + 10_000


def test_mensagem_responde_com_o_llm(cliente):
    falso = usar(LLMFalso("Resposta fictícia."))
    historico = [{"papel": "usuaria", "texto": "Oi"}, {"papel": "assistente", "texto": "Olá"}]
    resposta = cliente.post("/mensagem", json={"texto": PERGUNTA, "historico": historico})

    assert resposta.status_code == 200
    assert resposta.json() == {"resposta": "Resposta fictícia."}
    assert resposta.headers["cache-control"] == "no-store"
    assert resposta.headers["referrer-policy"] == "no-referrer"
    papeis = [m["role"] for m in falso.recebido]
    assert papeis == ["system", "user", "assistant", "user"]
    assert falso.recebido[-1]["content"] == PERGUNTA


def test_llm_indisponivel_indica_o_180(cliente):
    usar(LLMFalso(erro=llm.LLMIndisponivel("APITimeoutError")))
    resposta = cliente.post("/mensagem", json={"texto": PERGUNTA})
    assert resposta.status_code == 503
    assert "180" in resposta.json()["erro"]


def test_sem_configuracao_responde_indisponivel(cliente):
    def sem_config():
        raise ConfigIncompleta("Variável de ambiente não definida: LLM_MODEL")

    main.cliente_llm = sem_config
    resposta = cliente.post("/mensagem", json={"texto": PERGUNTA})
    assert resposta.status_code == 503
    assert "LLM_MODEL" not in resposta.text


@pytest.mark.parametrize(
    "corpo",
    [{"texto": ""}, {"texto": "x" * 2001}, {"texto": "oi", "historico": [{"papel": "sistema", "texto": "x"}]}],
)
def test_mensagem_invalida(cliente, corpo):
    usar(LLMFalso())
    assert cliente.post("/mensagem", json=corpo).status_code == 422


def test_texto_da_mensagem_nao_vai_para_o_log(cliente, caplog):
    usar(LLMFalso())
    with caplog.at_level(logging.DEBUG):
        cliente.post("/mensagem", json={"texto": PERGUNTA})
    log = "\n".join(r.getMessage() for r in caplog.records if not r.name.startswith(("httpx", "httpcore")))
    assert "POST /mensagem 200" in log
    assert "auxílio" not in log


def test_tela_usa_a_rota_juridica_e_mostra_fontes_sem_link(cliente):
    # s4-orquestrador-agentes, tarefas 4.4 e 4.6: toda mensagem do chat vai para /orquestrar via Conversa.montarPedido.
    codigo = cliente.get("/app.js").text
    html = cliente.get("/").text
    assert 'const ROTA = "/orquestrar";' in codigo
    assert "Conversa.montarPedido(semCep.texto, {" in codigo
    assert "body: JSON.stringify(corpoPedido)" in codigo
    assert "texto verificado em" in codigo
    # Botão do modo "ajudando outra pessoa" com aria-pressed e estado apenas em memória
    assert 'id="modo-ajudando"' in html and 'aria-pressed="false"' in html
    assert "modoAjudando" not in (RAIZ / "web" / "perfil.js").read_text(encoding="utf-8")
    # Sem link para sites (a página da lei ficaria no histórico do navegador); só tel:190 e tel:180.
    assert "planalto" not in codigo
    assert set(re.findall(r'\.href = "([^"]*)"', codigo)) == {"tel:190", "tel:180"}


def test_alerta_de_190_na_tela_antes_do_envio_e_offline(cliente):
    # s2-alerta-risco-190 (tarefas 2.2 e 2.3) e s4-orquestrador-agentes (tarefa 4.4).
    html = cliente.get("/").text
    assert html.index('src="/risco.js"') < html.index('src="/app.js"')
    assert html.index('src="/conversa.js"') < html.index('src="/app.js"')
    codigo = cliente.get("/app.js").text
    # A checagem local vem antes do aviso de "sem internet" e do envio ao servidor.
    assert codigo.index("Risco.avaliar(regrasDeRisco, texto)") < codigo.index("if (!navigator.onLine)")
    assert codigo.index("Risco.avaliar(regrasDeRisco, texto)") < codigo.index("await fetch(ROTA")
    # O envio após o alerta só acontece pelo botão "Continuar com minha pergunta" com alertaVisto: true
    assert 'btnContinuar.textContent = "Continuar com minha pergunta";' in codigo
    assert "await enviar(pendente, { alertaVisto: true });" in codigo
    assert "dados.risco_imediato" in codigo  # o servidor também pode mandar o alerta
    sw = cliente.get("/sw.js").text
    assert '"/risco.js"' in sw and '"/regras/risco_imediato.json"' in sw and '"/conversa.js"' in sw
    regras = cliente.get("/regras/risco_imediato.json")
    assert regras.status_code == 200 and regras.json()["regras"]


@pytest.mark.parametrize(
    "caminho",
    [
        "/",
        "/app.js",
        "/perfil.js",
        "/beneficios.js",
        "/triagem.js",
        "/dados.js",
        "/conversa.js",
        "/rede.js",
        "/risco.js",
        "/audio.js",
        "/styles.css",
        "/regras/beneficios.json",
        "/regras/triagem_fonar.json",
        "/regras/risco_imediato.json",
    ],
)
def test_arquivos_da_tela_sempre_conferidos_com_o_servidor(cliente, caminho):
    # Sem Cache-Control, o navegador reaproveitava o app.js antigo depois de uma atualização (05/11).
    assert cliente.get(caminho).headers["cache-control"] == "no-cache"


def test_service_worker_ignora_o_cache_http_ao_atualizar(cliente):
    sw = cliente.get("/sw.js").text
    assert 'new Request(url, { cache: "reload" })' in sw
    assert 'fetch(pedido, { cache: "no-cache" })' in sw


def test_rota_cep_ra_sem_parametros(cliente):
    # s4-rede-atendimento, tarefa 3.1: só as faixas do DF; nenhum CEP da usuária entra ou sai.
    resposta = cliente.get("/cep-ra")
    assert resposta.status_code == 200
    assert resposta.headers["cache-control"] == "no-cache"
    faixas = resposta.json()
    assert [(f["cep_inicio"], f["cep_fim"]) for f in faixas] == [("70000-000", "72799-999"), ("73000-000", "73699-999")]
    assert all(f["fonte_url"] and f["data_verificacao"] for f in faixas)
    # Um parâmetro na URL é ignorado: a resposta é a mesma e não repete o CEP.
    com_parametro = cliente.get("/cep-ra?cep=72215-110")
    assert com_parametro.json() == faixas and "72215-110" not in com_parametro.text
    from app.main import cep_ra
    import inspect
    assert not inspect.signature(cep_ra).parameters


def test_rede_js_carrega_antes_da_conversa_e_da_tela(cliente):
    # s4-rede-atendimento, tarefa 3.4
    html = cliente.get("/").text
    assert html.index('src="/rede.js"') < html.index('src="/conversa.js"') < html.index('src="/app.js"')


# --- s4-rede-atendimento, tarefas 3.2 e 3.3 (CEP só no aparelho) ---


def _funcao_js(codigo: str, nome: str) -> str:
    inicio = codigo.index(f"function {nome}(")
    return codigo[inicio : codigo.index("\n}\n", inicio) + 3]


def test_tela_onde_buscar_ajuda_usa_rede_sem_pedir_cep(cliente):
    # s6-ajustes-perfil, tarefa 2.2: o CEP saiu do formulário e da tela de serviços; fica só na conversa.
    codigo = cliente.get("/app.js").text
    assert "RA_PROXIMAS" not in codigo
    assert "Rede.ordenar(servicosRedeDF" in codigo
    assert "Rede.cepParaRa" not in codigo
    assert "filtro-cep" not in codigo and "wizard-cep" not in codigo
    # Os únicos fetch são GET sem parâmetros; nenhum leva o CEP. As faixas ficam para a conversa.
    for chamada in re.findall(r"fetch\(([^)]*)\)", codigo):
        assert "cep" not in chamada.lower() or chamada.strip() == "ROTA_CEP"
    assert 'const ROTA_CEP = "/cep-ra";' in codigo
    html = cliente.get("/").text
    assert 'id="filtro-cep"' not in html and 'value="CRAS"' in html
    assert "CEP" not in html[html.index('id="filtro-ra"') : html.index('id="places-list"')]


def test_cep_sai_do_texto_antes_do_pedido(cliente):
    codigo = cliente.get("/app.js").text
    corpo = _funcao_js(codigo, "enviar")
    # Risco sobre o texto original, depois o CEP sai, e só então o pedido é montado.
    assert corpo.index("Risco.avaliar(regrasDeRisco, texto)") < corpo.index("tirarCepDoTexto(texto)")
    assert corpo.index("tirarCepDoTexto(texto)") < corpo.index("Conversa.montarPedido(semCep.texto")
    assert "Conversa.montarPedido(texto" not in corpo


@pytest.mark.parametrize("com_rede", [True, False])
def test_corpo_do_pedido_sem_cep(cliente, com_rede):
    contexto = quickjs.Context()
    if com_rede:
        contexto.eval((RAIZ / "web" / "rede.js").read_text(encoding="utf-8"))
    contexto.eval('var faixasCepDF = [{"cep_inicio": "70000-000", "cep_fim": "72799-999"}, {"cep_inicio": "73000-000", "cep_fim": "73699-999"}];')
    contexto.eval(_funcao_js(cliente.get("/app.js").text, "tirarCepDoTexto"))
    for texto, dentro in [
        ("meu cep é 72215-110, onde tem delegacia?", True),
        ("moro no 74000-000", False),
        ("cep 72.215-110", True),
        ("cep 72215110", True),
    ]:
        resultado = json.loads(contexto.eval(f"JSON.stringify(tirarCepDoTexto({json.dumps(texto)}))"))
        assert "[CEP]" in resultado["texto"]
        assert not re.search(r"\d{2}\.?\d{3}-?\d{3}", resultado["texto"])
        assert resultado["dentroDF"] == (dentro if com_rede else None)


def test_cep_de_fora_do_df_responde_no_aparelho(cliente):
    codigo = cliente.get("/app.js").text
    assert "if (semCep.dentroDF === false) adicionar(\"msg--assistente\", TEXTOS.cepForaDoDF);" in codigo
    assert "ligue 180" in codigo.split("cepForaDoDF:")[1].split("\n")[1]


# --- s5-entrada-audio, tarefa 3.2 (botão de microfone na conversa) ---

# Casos fictícios do design da s5-entrada-audio.
AUDIO_A1 = "Ele pode tirar meus filhos de mim?"
AUDIO_A5 = "Ele está aqui na porta com uma faca e disse que vai me matar"


def test_audio_js_carrega_depois_do_risco_e_antes_da_tela(cliente):
    html = cliente.get("/").text
    assert html.index('src="/risco.js"') < html.index('src="/audio.js"') < html.index('src="/app.js"')
    botao = re.search(r'<button[^>]*id="microfone"[^>]*>', html).group(0)
    # Não envia o formulário e começa escondido até o app.js conferir o suporte do navegador.
    assert 'type="button"' in botao and "hidden" in botao and 'aria-pressed="false"' in botao


def test_microfone_so_e_pedido_no_toque(cliente):
    codigo = cliente.get("/app.js").text
    # O app.js nunca chama o microfone direto: só pelo Gravacao.iniciar, uma vez, dentro do toque.
    assert "getUserMedia" not in codigo
    assert codigo.count("Gravacao.iniciar(") == 1
    tratador = codigo[codigo.index('botaoMicrofone?.addEventListener("click"') :]
    tratador = tratador[: tratador.index("\n});\n")]
    assert "Gravacao.iniciar(" in tratador


def test_saida_rapida_e_apagar_conversa_cancelam_a_gravacao(cliente):
    codigo = cliente.get("/app.js").text
    sair = _funcao_js(codigo, "sair")
    assert "Gravacao.cancelar()" in sair
    assert sair.index("Gravacao.cancelar()") < sair.index("location.replace")
    assert "Gravacao.cancelar()" in _funcao_js(codigo, "apagarConversa")


def _tela_falsa(cliente):
    """QuickJS com risco.js, audio.js e as funções da tela que recebem a transcrição, com espiões."""
    contexto = quickjs.Context()
    contexto.eval((RAIZ / "web" / "risco.js").read_text(encoding="utf-8"))
    contexto.eval((RAIZ / "web" / "audio.js").read_text(encoding="utf-8"))
    regras = (RAIZ / "regras" / "risco_imediato.json").read_text(encoding="utf-8")
    contexto.eval(
        f"var regrasDeRisco = Risco.compilar({regras});"
        """
        var chamadas = { fetch: 0, enviar: 0, alertas: [], mensagens: [], removidas: 0 };
        function fetch() { chamadas.fetch += 1; return Promise.resolve({}); }
        function enviar() { chamadas.enviar += 1; return Promise.resolve(true); }
        function mostrarAlerta(opcoes) { chamadas.alertas.push({ comContinuar: !!opcoes.comContinuar, pendente: textoAguardandoAlerta }); }
        function adicionar(classe, texto) {
          chamadas.mensagens.push([classe, texto]);
          return { remove: function () { chamadas.removidas += 1; } };
        }
        function ajustarAltura() {}
        function alternarChat() {}
        function atualizarBotaoMicrofone() {}
        var textoAguardandoAlerta = "";
        var campo = { value: "", focus: function () {} };
        var botaoEnviar = { disabled: false };
        var TEXTOS = { transcrevendo: "Transcrevendo o áudio…" };
        """
    )
    codigo = cliente.get("/app.js").text
    contexto.eval(_funcao_js(codigo, "tratarTranscricao"))
    # _funcao_js corta a partir de "function": o "async" da declaração volta aqui.
    assert "async function receberAudio(" in codigo
    contexto.eval("async " + _funcao_js(codigo, "receberAudio"))
    return contexto


def _estado(contexto):
    return json.loads(contexto.eval("JSON.stringify({c: chamadas, campo: campo.value, pendente: textoAguardandoAlerta})"))


def test_transcricao_com_risco_mostra_o_190_sem_enviar(cliente):
    tela = _tela_falsa(cliente)
    assert tela.eval(f"tratarTranscricao({json.dumps(AUDIO_A5)})") == "alerta"
    estado = _estado(tela)
    assert estado["c"]["alertas"] == [{"comContinuar": True, "pendente": AUDIO_A5}]
    # Nenhuma requisição com o texto antes do toque em "Continuar com minha pergunta".
    assert estado["c"]["fetch"] == 0 and estado["c"]["enviar"] == 0
    assert estado["campo"] == ""


def test_transcricao_sem_risco_vai_para_a_caixa(cliente):
    tela = _tela_falsa(cliente)
    assert tela.eval(f"tratarTranscricao({json.dumps(AUDIO_A1)})") == "caixa"
    estado = _estado(tela)
    assert estado["campo"] == AUDIO_A1
    assert estado["c"]["alertas"] == [] and estado["c"]["fetch"] == 0 and estado["c"]["enviar"] == 0


def test_transcricao_vazia_mostra_nao_entendi(cliente):
    tela = _tela_falsa(cliente)
    assert tela.eval('tratarTranscricao("  ")') == "vazio"
    mensagens = _estado(tela)["c"]["mensagens"]
    assert mensagens == [["msg--erro", "Não entendi o áudio. Tente de novo ou digite sua pergunta."]]


def _receber(tela, resultado_js):
    tela.eval(f"Gravacao.transcrever = function () {{ return Promise.resolve({resultado_js}); }};")
    tela.eval("receberAudio({}, 'audio/webm');")
    while tela.execute_pending_job():
        pass
    return _estado(tela)


def test_audio_com_risco_de_ponta_a_ponta_na_tela(cliente):
    estado = _receber(_tela_falsa(cliente), json.dumps({"ok": True, "texto": AUDIO_A5}))
    assert estado["c"]["alertas"] == [{"comContinuar": True, "pendente": AUDIO_A5}]
    assert estado["c"]["removidas"] == 1  # o "Transcrevendo o áudio…" some
    assert estado["c"]["fetch"] == 0 and estado["c"]["enviar"] == 0


def test_transcricao_cancelada_nao_mostra_nada(cliente):
    # Saída rápida ou "apagar conversa" durante a transcrição: Gravacao.transcrever devolve null.
    estado = _receber(_tela_falsa(cliente), "null")
    assert estado["c"]["mensagens"] == [["msg--pensando", "Transcrevendo o áudio…"]]
    assert estado["c"]["removidas"] == 1
    assert estado["c"]["alertas"] == [] and estado["campo"] == ""


def test_erro_da_transcricao_mostra_a_mensagem_do_servidor(cliente):
    estado = _receber(_tela_falsa(cliente), json.dumps({"ok": False, "mensagem": "O áudio pode ter até 30 segundos."}))
    assert estado["c"]["mensagens"][-1] == ["msg--erro", "O áudio pode ter até 30 segundos."]
    assert estado["campo"] == ""


def test_botao_do_microfone_sem_internet(cliente):
    codigo = cliente.get("/app.js").text
    atualizar = _funcao_js(codigo, "atualizarBotaoMicrofone")
    assert "Gravacao.suportado(" in atualizar and "botaoMicrofone.hidden = true" in atualizar
    assert "botaoMicrofone.disabled = !gravando && !navigator.onLine" in atualizar
    assert "atualizarBotaoMicrofone()" in _funcao_js(codigo, "atualizarConexao")


_DOM_FALSO = r"""
var pedidosDeMicrofone = 0;
function qualquer() {
  return new Proxy(function () {}, {
    get: function (_alvo, chave) {
      if (chave === Symbol.toPrimitive) return function () { return ""; };
      if (chave === Symbol.iterator) return function* () {};
      if (chave === "length") return 0;
      if (chave === "then") return undefined;
      return qualquer();
    },
    set: function () { return true; },
    apply: function () { return qualquer(); },
    construct: function () { return qualquer(); },
    has: function () { return true; },
  });
}
var document = qualquer();
var window = qualquer();
var location = qualquer();
var navigator = {
  onLine: true,
  serviceWorker: qualquer(),
  mediaDevices: { getUserMedia: function () { pedidosDeMicrofone += 1; return new Promise(function () {}); } },
};
var localStorage = { getItem: function () { return null; }, setItem: function () {}, removeItem: function () {} };
function fetch() { return new Promise(function () {}); }
function setTimeout() { return 0; }
function clearTimeout() {}
function setInterval() { return 0; }
function clearInterval() {}
"""


def test_scripts_da_pagina_carregam_sem_erro_e_sem_pedir_o_microfone(cliente):
    # Roda todos os scripts na ordem do index.html, com um DOM falso que aceita qualquer chamada.
    # Pega erros que só aparecem na carga (ex.: usar um const antes da declaração), que quebrariam a tela.
    html = cliente.get("/").text
    scripts = re.findall(r'<script src="/([a-z]+\.js)"', html)
    assert scripts[-1] == "app.js" and "audio.js" in scripts
    contexto = quickjs.Context()
    contexto.eval(_DOM_FALSO)
    for nome in scripts:
        contexto.eval((RAIZ / "web" / nome).read_text(encoding="utf-8"))
    assert contexto.eval("pedidosDeMicrofone") == 0
    assert contexto.eval("Gravacao.gravando()") is False


def test_etapa_localizacao_usa_select_nativo_e_botoes_especiais(cliente):
    # s6-ajustes-perfil, tarefa 2.2: as 37 RAs num select com rótulo; "Moro fora do DF" e "Prefiro não
    # informar" continuam como botões; a caixa de CEP do formulário saiu.
    codigo = cliente.get("/app.js").text
    corpo = _funcao_js(codigo, "renderizarWizard")
    assert 'etapa.tipo === "select_E_opcoes"' in corpo
    assert 'select.id = "wizard-select-ra"' in corpo and 'rotulo.htmlFor = "wizard-select-ra"' in corpo
    assert "if (opcoesDoSelect.includes(opcao)) return;" in corpo
    assert "cep" not in corpo.lower()


# --- Matriz das opções de RA na tela de serviços (s6-ajustes-perfil, tarefa 2.3) ---------------------
# Roda a renderizarLocais de web/app.js com web/rede.js, web/dados.js e os serviços reais, num DOM
# falso mínimo. Para cada uma das 40 opções (37 RAs, "Moro fora do Distrito Federal", "Prefiro não
# informar" e o valor antigo "Outra RA do DF"), mais o perfil sem RA: o aviso, o primeiro cartão e o
# Aluguel Social do DF, que depende de morar no DF. O caso e a ordem ficam em tests/test_rede_js.py.

_DOM_DA_REDE = r"""
function elemento(tag) {
  return {
    tag: tag, value: "", textContent: "", innerHTML: "", className: "", hidden: false, dataset: {},
    options: [], filhos: [],
    append: function (x) { this.filhos.push(x); if (this.tag === "select") this.options.push(x); },
    replaceChildren: function () { this.filhos = []; },
    querySelector: function () { return null; },
  };
}
var PAGINA = {
  "filtro-ra": elemento("select"), "filtro-tipo": elemento("select"),
  "places-ra-notice": elemento("p"), "places-list": elemento("div"),
};
var document = {
  getElementById: function (id) { return PAGINA[id] || null; },
  createElement: elemento,
};
function abrirComPerfil(valorRa, raDoFiltro) {
  PAGINA["filtro-ra"] = elemento("select");
  perfilUsuario = valorRa === undefined ? {} : { ra: valorRa };
  renderizarLocais();
  if (raDoFiltro !== undefined) {
    PAGINA["filtro-ra"].value = raDoFiltro;
    PAGINA["filtro-ra"].dataset.escolhidoManual = "1";
    renderizarLocais();
  }
  var cartoes = PAGINA["places-list"].filhos;
  return {
    aviso: PAGINA["places-ra-notice"].innerHTML,
    avisoOculto: PAGINA["places-ra-notice"].hidden,
    cartoes: cartoes.length,
    primeiro: cartoes[0].innerHTML,
    todos: cartoes.map(function (c) { return c.innerHTML; }),
    filtro: PAGINA["filtro-ra"].value,
  };
}
"""


@pytest.fixture(scope="module")
def tela_da_rede():
    codigo = (RAIZ / "web" / "app.js").read_text(encoding="utf-8")
    servicos = main.rede_protecao()
    contexto = quickjs.Context()
    contexto.eval(_DOM_DA_REDE)
    for nome in ("rede.js", "dados.js", "perfil.js", "beneficios.js"):
        contexto.eval((RAIZ / "web" / nome).read_text(encoding="utf-8"))
    contexto.eval("var perfilUsuario = {};")
    contexto.eval(f"var servicosRedeDF = {json.dumps(servicos, ensure_ascii=False)};")
    contexto.eval(re.search(r"^const RAS_SEM_LOCAL = .*?;$", codigo, re.M).group(0).replace("const ", "var ", 1))
    for constante in ("AVISO_DO_MAPA", "ESTADO_NO_FIM"):
        contexto.eval(re.search(rf"^const {constante} = .*?;$", codigo, re.M).group(0).replace("const ", "var ", 1))
    contexto.eval("var locaisNaTela = [];")
    for funcao in (
        "nomeDaRaNoSite", "formatarFonteUrl", "ordenarLocaisSemRede", "situacaoSemRede", "textoDoAvisoDaRede", "renderizarLocais",
        "dataBrasileira", "enderecoDoServico", "linkDoMapa", "copiarEnderecoDoLocal",
    ):
        contexto.eval(_funcao_js(codigo, funcao))
    contexto.eval(f"var REGRAS_BENEFICIOS = {(RAIZ / 'regras' / 'beneficios.json').read_text(encoding='utf-8')};")
    return contexto, servicos


def _ras_df():
    dados = (RAIZ / "web" / "dados.js").read_text(encoding="utf-8")
    return re.findall(r'"([^"]+)"', re.search(r"var RAS_DF = \[(.*?)\];", dados, re.S).group(1))


RAS_DF_DO_SITE = _ras_df()
FORA_DO_DF = "Moro fora do Distrito Federal"
OPCOES_DE_RA = RAS_DF_DO_SITE + [FORA_DO_DF, "Prefiro não informar", "Outra RA do DF", ""]


def _abrir(contexto, valor, filtro=None):
    argumentos = json.dumps(valor) + ("" if filtro is None else ", " + json.dumps(filtro))
    return json.loads(contexto.eval(f"JSON.stringify(abrirComPerfil({argumentos}))"))


def _aluguel_social(contexto, valor):
    # Caso e-001 da S4 (provável no Aluguel Social do DF), com a localização vinda do perfil.
    import yaml

    caso = yaml.safe_load((RAIZ / "avaliacao" / "conjuntos" / "s4" / "elegibilidade.yaml").read_text(encoding="utf-8"))["casos"][0]
    entrada = {k: v for k, v in caso["perfil"].items() if k != "moradia_df"}
    entrada["localizacao"] = json.loads(contexto.eval(f"JSON.stringify(Perfil.paraAvaliacaoBeneficios({{ra: {json.dumps(valor)}}}).localizacao)"))
    resultados = json.loads(contexto.eval(f"JSON.stringify(Beneficios.avaliar(REGRAS_BENEFICIOS, {json.dumps(entrada)}))"))
    return {r["id"]: r["status"] for r in resultados}["aluguel_social_df"]


def test_matriz_da_tela_tem_as_opcoes_do_formulario():
    assert len(RAS_DF_DO_SITE) == 37 and len(OPCOES_DE_RA) == 41


@pytest.mark.parametrize("valor", OPCOES_DE_RA, ids=lambda v: v or "perfil_sem_ra")
def test_matriz_aviso_primeiro_cartao_e_beneficios(tela_da_rede, valor):
    contexto, servicos = tela_da_rede
    tela = _abrir(contexto, valor)
    situacao = json.loads(contexto.eval(f"JSON.stringify(Rede.situacao({json.dumps(valor)}, servicosRedeDF))"))
    assert tela["cartoes"] == len(servicos) and not tela["avisoOculto"]
    aluguel = _aluguel_social(contexto, valor)
    if valor == FORA_DO_DF:
        assert "mora fora do Distrito Federal" in tela["aviso"] and 'href="tel:180"' in tela["aviso"]
        assert "Plantão 24 horas" in tela["primeiro"]
        assert aluguel == "nao_aplicavel"
    elif situacao["caso"] == "sem_ra":
        assert "Escolha sua RA para ver primeiro os locais da sua região" in tela["aviso"]
        assert "Plantão 24 horas" in tela["primeiro"]
        # "Outra RA do DF" continua contando como morar no DF; sem resposta, faltam informações.
        assert aluguel == ("provavel" if valor == "Outra RA do DF" else "faltam_informacoes")
    elif situacao["caso"] == "ra_com_servico":
        assert f"Região selecionada: {valor}</strong> — No topo, {situacao['proprios']} unidade(s) em {valor}" in tela["aviso"]
        # Depois da própria RA: a RA de ordenação, quando é outra (ex.: Varjão -> Plano Piloto), e as vizinhas.
        vizinhas = "regiões vizinhas por fronteira"
        depois = f"as de {situacao['raOrdenacao']} e das {vizinhas}" if situacao["raOrdenacao"] != valor else f"as das {vizinhas}"
        assert f"Depois, {depois} e as demais do DF." in tela["aviso"]
        assert "Na sua Região Administrativa" in tela["primeiro"]
        assert tela["filtro"] == valor  # o filtro abre na RA do perfil
        assert aluguel == "provavel"
    else:
        assert situacao["caso"] == "ra_sem_servico"
        # O aviso cita a RA do primeiro cartão, a que de fato está no topo (revisão do PR #204).
        ra_do_primeiro = re.search(rf"Perto de {re.escape(valor)} \(([^)]+)\)", tela["primeiro"]).group(1)
        ra_do_primeiro = "Estrutural (SCIA)" if ra_do_primeiro == "SCIA/Estrutural" else ra_do_primeiro
        assert f"Não há unidade em {valor}. No topo, as de {ra_do_primeiro} e das regiões vizinhas por fronteira;" in tela["aviso"]
        assert aluguel == "provavel"


def test_filtro_escolhido_vale_mais_que_o_perfil(tela_da_rede):
    contexto, _ = tela_da_rede
    tela = _abrir(contexto, FORA_DO_DF, "Água Quente")
    assert "Não há unidade em Água Quente. No topo, as de Recanto das Emas e das regiões vizinhas por fronteira" in tela["aviso"]
    assert "Perto de Água Quente (Recanto das Emas)" in tela["primeiro"]
    # "Todas" no filtro volta para o perfil.
    tela = _abrir(contexto, FORA_DO_DF, "todas")
    assert "mora fora do Distrito Federal" in tela["aviso"]


def test_varjao_ve_o_proprio_servico_primeiro_na_tela(tela_da_rede):
    contexto, _ = tela_da_rede
    tela = _abrir(contexto, "Varjão")
    assert "Na sua Região Administrativa (Varjão)" in tela["primeiro"]


def test_aviso_segue_o_filtro_de_tipo(tela_da_rede):
    # Revisão do PR #204: só DEAM, com Água Quente. Não há DEAM no Recanto das Emas nem nas vizinhas dele:
    # o aviso não cita o Recanto das Emas nem diz que o topo está perto.
    contexto, servicos = tela_da_rede
    contexto.eval('PAGINA["filtro-tipo"] = elemento("select"); PAGINA["filtro-tipo"].value = "DEAM";')
    try:
        tela = _abrir(contexto, "Água Quente")
    finally:
        contexto.eval('PAGINA["filtro-tipo"] = elemento("select");')
    assert not any(s["tipo"] == "DEAM" and s["ra"] == "Recanto das Emas" for s in servicos)
    assert tela["cartoes"] == sum(s["tipo"] == "DEAM" for s in servicos)
    assert "Não há unidade em Água Quente nem nas regiões vizinhas por fronteira. No topo, os plantões 24 horas;" in tela["aviso"]
    assert "Perto de" not in tela["primeiro"] and "Plantão 24 horas" in tela["primeiro"]


# --- s7-rede-mapa: "Ver no mapa" e "Copiar endereço" nos cartões ---

TIPOS_QUE_NAO_VAO_PARA_O_MAPA = ("DEAM", "CEAM", "CRAS", "CEPAV", "Juizado", "Defensoria", "Delegacia", "Violência", "Mulher")


def _busca_do_mapa(cartao):
    from urllib.parse import parse_qs, urlparse

    href = re.search(r'<a class="place-action" href="([^"]+)"', cartao).group(1)
    url = urlparse(href)
    assert (url.scheme, url.netloc, url.path) == ("https", "www.google.com", "/maps/search/")
    consulta = parse_qs(url.query)
    assert consulta["api"] == ["1"]
    return consulta["query"][0]


def test_ver_no_mapa_em_todo_cartao_so_com_o_endereco(tela_da_rede):
    contexto, servicos = tela_da_rede
    tela = _abrir(contexto, "")
    nomes = {s["nome"]: s for s in servicos}
    assert len(tela["todos"]) == len(servicos) == 67
    for indice, cartao in enumerate(tela["todos"]):
        nome = re.search(r"<h2>([^<]+)</h2>", cartao).group(1)
        servico = nomes[nome]
        busca = _busca_do_mapa(cartao)
        assert busca.startswith(servico["endereco"].strip())
        if servico["cep"]:
            assert servico["cep"] in busca
        assert nome not in busca
        for tipo in TIPOS_QUE_NAO_VAO_PARA_O_MAPA:
            assert tipo.lower() not in busca.lower(), f"{nome}: a busca do mapa diz {tipo!r}"
        assert re.search(r"\bDF\b|Distrito Federal", busca)
        assert 'target="_blank"' in cartao and 'rel="noopener noreferrer"' in cartao
        assert f'aria-describedby="aviso-mapa-{indice}"' in cartao
        assert f'<p class="place-map-note" id="aviso-mapa-{indice}">' in cartao
        assert "O mapa abre fora deste app, e a busca pode ficar no histórico do Maps." in cartao
        assert f'data-copiar="{indice}">Copiar endereço</button>' in cartao


@pytest.mark.parametrize(
    "inicio_do_nome, busca",
    [
        ("CRAS Paranoá", "Quadra 03, Área Especial 07, S/N Paranoá, DF"),
        # "DF 150" é a rodovia, não o estado; sem o ", DF", o Maps poderia ir para Sobradinho (BA ou RS).
        ("CRAS Fercal", "DF 150 Km 12 – Área Especial, S/N, Engenho Velho – Sobradinho, DF"),
        # "IGES-DF" é a instituição, não o estado.
        ("CEPAV Flor do Cerrado", "Hospital Regional de Santa Maria (IGES-DF), Quadra AC 102, conjuntos A, B, C e D, s/nº, DF"),
        # Com o estado no fim do endereço, não repete.
        ("DEAM I - ", "EQS 204/205, Asa Sul, Brasília - DF, 70234-400"),
        ("CRAS Areal", "Quadra QS 07, Rua 820, Lote 03, Loja Nº 04 - Águas Claras/DF"),
    ],
)
def test_ver_no_mapa_poe_df_quando_o_endereco_nao_termina_com_o_estado(tela_da_rede, inicio_do_nome, busca):
    contexto, _ = tela_da_rede
    cartao = next(c for c in _abrir(contexto, "")["todos"] if f"<h2>{inicio_do_nome}" in c)
    assert _busca_do_mapa(cartao) == busca


def _copiar(contexto, nome, area_de_transferencia):
    contexto.eval(f"var navigator = {area_de_transferencia};")
    contexto.eval(
        f"var STATUS = {{ textContent: 'antes' }}; var COPIOU = null;"
        f"copiarEnderecoDoLocal(servicosRedeDF.filter(function (s) {{ return s.nome.indexOf({json.dumps(nome)}) === 0; }})[0], STATUS)"
        ".then(function (ok) { COPIOU = ok; });"
    )
    while contexto.execute_pending_job():
        pass
    resultado = json.loads(contexto.eval("JSON.stringify({ status: STATUS.textContent, copiou: COPIOU })"))
    contexto.eval("navigator = undefined;")
    return resultado


@pytest.mark.parametrize(
    "inicio_do_nome, copiado",
    [
        ("DEAM I - ", "EQS 204/205, Asa Sul, Brasília - DF, 70234-400"),
        ("CRAS Paranoá", "Quadra 03, Área Especial 07, S/N Paranoá, DF"),
    ],
)
def test_copiar_endereco_igual_a_busca_sem_o_nome_da_unidade(tela_da_rede, inicio_do_nome, copiado):
    # A spec pede o mesmo conteúdo na busca e na cópia: endereço, CEP quando houver e "DF".
    contexto, _ = tela_da_rede
    contexto.eval("var COPIADO = null;")
    resultado = _copiar(contexto, inicio_do_nome, "{ clipboard: { writeText: function (t) { COPIADO = t; return Promise.resolve(); } } }")
    assert resultado == {"status": "Endereço copiado", "copiou": True}
    assert json.loads(contexto.eval("JSON.stringify(COPIADO)")) == copiado
    cartao = next(c for c in _abrir(contexto, "")["todos"] if f"<h2>{inicio_do_nome}" in c)
    assert _busca_do_mapa(cartao) == copiado
    for tipo in TIPOS_QUE_NAO_VAO_PARA_O_MAPA:
        assert tipo.lower() not in copiado.lower()


@pytest.mark.parametrize(
    "area_de_transferencia",
    [
        "{ clipboard: { writeText: function () { return Promise.reject(new Error('NotAllowedError')); } } }",
        "{ clipboard: { writeText: function () { throw new Error('NotAllowedError'); } } }",
        "{}",  # navegador sem a API de área de transferência
        "undefined",
    ],
    ids=["promessa_rejeitada", "erro_na_chamada", "sem_api", "sem_navigator"],
)
def test_copiar_endereco_nao_finge_que_copiou(tela_da_rede, area_de_transferencia):
    contexto, _ = tela_da_rede
    resultado = _copiar(contexto, "DEAM I - ", area_de_transferencia)
    assert resultado == {"status": "Não foi possível copiar. Selecione o endereço acima.", "copiou": False}


def _selo_da_ra(cartao):
    # O primeiro selo do cartão é o da RA; o segundo, o do tipo ou do plantão 24 horas.
    return re.search(r'<span class="status [^"]+">([^<]+)</span>', cartao).group(1)


def _sem_repetir(lista):
    return [item for i, item in enumerate(lista) if i == 0 or lista[i - 1] != item]


def test_planaltina_diz_que_as_vizinhas_sao_por_fronteira(tela_da_rede):
    # Issue #215 (decisão de 08/12/2026): a ordem segue a fronteira entre as RAs, não a distância.
    # Itapoã e Fercal (que ordena como Sobradinho) aparecem como vizinhas por fronteira, e não como "perto".
    contexto, _ = tela_da_rede
    tela = _abrir(contexto, "Planaltina")
    assert "Depois, as das regiões vizinhas por fronteira e as demais do DF." in tela["aviso"]
    selos = [_selo_da_ra(cartao) for cartao in tela["todos"]]
    marcados = [selo for selo in selos if selo.startswith(("Na sua", "Perto de", "Vizinha de"))]
    assert selos[: len(marcados)] == marcados  # as demais do DF vêm depois, só com o nome da RA
    assert _sem_repetir([selo.split(" (")[0] for selo in marcados]) == [
        "Na sua Região Administrativa",
        "Perto de Planaltina",  # Arapoanga, que ordena como Planaltina
        "Vizinha de Planaltina por fronteira",
    ]
    vizinhas = [selo[selo.index("(") + 1 : -1] for selo in marcados if selo.startswith("Vizinha de")]
    assert "Fercal, região de Sobradinho" in vizinhas and "Itapoã" in vizinhas
    # Da maior fronteira para a menor, como em web/rede.js.
    assert _sem_repetir([ra.split("região de ")[-1] for ra in vizinhas]) == ["Sobradinho", "Paranoá", "Itapoã"]
    assert not any("Perto de Planaltina (Itapoã)" in c or "Perto de Planaltina (Fercal)" in c for c in tela["todos"])


@pytest.fixture(scope="module")
def tela_sem_rede(tela_da_rede):
    # Como se web/rede.js não tivesse carregado (falha de rede ou erro num navegador antigo).
    _, servicos = tela_da_rede
    codigo = (RAIZ / "web" / "app.js").read_text(encoding="utf-8")
    contexto = quickjs.Context()
    contexto.eval(_DOM_DA_REDE)
    contexto.eval((RAIZ / "web" / "dados.js").read_text(encoding="utf-8"))
    contexto.eval("var perfilUsuario = {};")
    contexto.eval(f"var servicosRedeDF = {json.dumps(servicos, ensure_ascii=False)};")
    contexto.eval(re.search(r"^const RAS_SEM_LOCAL = .*?;$", codigo, re.M).group(0).replace("const ", "var ", 1))
    for constante in ("AVISO_DO_MAPA", "ESTADO_NO_FIM"):
        contexto.eval(re.search(rf"^const {constante} = .*?;$", codigo, re.M).group(0).replace("const ", "var ", 1))
    contexto.eval("var locaisNaTela = [];")
    for funcao in (
        "nomeDaRaNoSite", "formatarFonteUrl", "ordenarLocaisSemRede", "situacaoSemRede", "textoDoAvisoDaRede", "renderizarLocais",
        "dataBrasileira", "enderecoDoServico", "linkDoMapa", "copiarEnderecoDoLocal",
    ):
        contexto.eval(_funcao_js(codigo, funcao))
    assert contexto.eval("typeof Rede") == "undefined"
    return contexto


@pytest.mark.parametrize(
    "valor, aviso, selo",
    [
        ("Gama", "No topo, 3 unidade(s) em Gama. Depois, os plantões 24 horas e as demais do DF.", "Na sua Região Administrativa (Gama)"),
        ("Água Quente", "Não há unidade em Água Quente. No topo, os plantões 24 horas; depois, as demais do DF.", "Plantão 24 horas"),
        ("Estrutural (SCIA)", "No topo, 1 unidade(s) em Estrutural (SCIA).", "Na sua Região Administrativa (SCIA/Estrutural)"),
    ],
)
def test_tela_sem_rede_js_nao_erra_o_aviso(tela_sem_rede, valor, aviso, selo):
    # Revisão do PR #204: sem web/rede.js, o aviso dizia "0 unidade(s)" em toda RA, e Estrutural não via
    # as próprias unidades primeiro (os dados gravam "SCIA/Estrutural").
    tela = _abrir(tela_sem_rede, valor)
    assert aviso in tela["aviso"]
    assert selo in tela["primeiro"]
