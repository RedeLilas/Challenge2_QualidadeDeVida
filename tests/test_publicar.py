"""Publicação com aprovação (s7-validacao-final, decisão 10, tarefa 7.4; #248): workflow, espera e fumaça."""
import json
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest
import yaml

from scripts import esperar_publicacao, fumaca

RAIZ = Path(__file__).resolve().parents[1]
WORKFLOW = RAIZ / ".github" / "workflows" / "publicar.yml"
IMAGEM = "redelilas.azurecr.io/rede-lilas:45253bf"
DESDE = datetime(2026, 12, 10, 14, 29, 57, tzinfo=timezone.utc)


# --- workflow -----------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def workflow():
    return yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))


def test_so_roda_a_mao(workflow):
    assert list(workflow[True]) == ["workflow_dispatch"]  # o PyYAML lê a chave `on` como True


def test_permissoes_minimas_com_oidc(workflow):
    assert workflow["permissions"] == {"contents": "read", "id-token": "write"}


def test_so_a_troca_da_imagem_espera_a_aprovacao(workflow):
    jobs = workflow["jobs"]
    assert jobs["publicar"]["environment"] == "producao" and jobs["publicar"]["needs"] == "imagem"
    assert "environment" not in jobs["imagem"]
    assert jobs["imagem"]["if"] == "github.ref == 'refs/heads/develop'"


def test_sem_segredos_nem_chave_do_llm():
    texto = WORKFLOW.read_text(encoding="utf-8")
    assert "secrets." not in texto and "LLM_API_KEY" not in texto and "appsettings" not in texto


def test_troca_espera_o_container_e_roda_a_fumaca(workflow):
    passos = [p.get("name") for p in workflow["jobs"]["publicar"]["steps"]]
    assert passos[-3:] == ["Trocar a imagem do site", "Esperar o container novo", "Teste de fumaça"]


def test_uma_publicacao_por_vez(workflow):
    assert workflow["concurrency"] == {"group": "publicar", "cancel-in-progress": False}


# --- espera pelo log da plataforma --------------------------------------------------------------

def _log(*mensagens):
    return [f"{quando}.1234567Z {texto}" for quando, texto in mensagens]


def test_pronto_quando_o_container_da_imagem_sobe():
    linhas = _log(("2026-12-10T14:31:24", f"Creating container with image: {IMAGEM} from registry: redelilas.azurecr.io"),
                  ("2026-12-10T14:31:36", "Site started."))
    assert esperar_publicacao.situacao(linhas, DESDE, IMAGEM)[0] == "pronto"


def test_ignora_o_que_veio_antes_da_troca():
    linhas = _log(("2026-12-10T14:00:00", f"Creating container with image: {IMAGEM} from registry: x"),
                  ("2026-12-10T14:00:10", "Site started."))
    assert esperar_publicacao.situacao(linhas, DESDE, IMAGEM)[0] == "esperando"


def test_site_no_ar_com_outra_imagem_nao_conta():
    linhas = _log(("2026-12-10T14:31:24", "Creating container with image: redelilas.azurecr.io/rede-lilas:45253bfa from registry: x"),
                  ("2026-12-10T14:31:36", "Site started."))
    assert esperar_publicacao.situacao(linhas, DESDE, IMAGEM)[0] == "esperando"


def test_partida_que_falha_no_teste_de_saude():
    linhas = _log(("2026-12-10T14:31:24", f"Creating container with image: {IMAGEM} from registry: x"),
                  ("2026-12-10T14:33:00", "Site startup probe failed after 120 seconds."))
    assert esperar_publicacao.situacao(linhas, DESDE, IMAGEM)[0] == "falhou"


# --- teste de fumaça ------------------------------------------------------------------------------

def _servidor(respostas):
    class Tratador(BaseHTTPRequestHandler):
        def _responder(self, corpo):
            dados = json.dumps(corpo).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(dados)

        def do_GET(self):
            self._responder({"status": "ok"})

        def do_POST(self):
            pedido = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            self._responder(respostas(pedido))

        def log_message(self, *_):
            pass

    servidor = HTTPServer(("127.0.0.1", 0), Tratador)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    return servidor


def _versao_certa(pedido):
    texto = pedido["texto"]
    base = {"risco_imediato": False, "alerta": None, "agente": None, "tipo": None, "campos": {}, "resposta": None}
    if texto == fumaca.RISCO and not pedido["alerta_visto"]:
        return {**base, "risco_imediato": True, "alerta": "Ligue 190."}
    if "bolsa" in texto:
        return {**base, "agente": "beneficios", "tipo": "direito"}
    if "ceilandia" in texto:
        return {**base, "agente": "rede", "campos": {"ra": "Ceilândia"}}
    return {**base, "agente": "juridico", "resposta": {"recusada": False, "citacoes": [{"artigo": "7"}]}}


def test_fumaca_passa_na_versao_certa(capsys):
    servidor = _servidor(_versao_certa)
    try:
        assert fumaca.main(["--url", f"http://127.0.0.1:{servidor.server_port}"]) == 0
    finally:
        servidor.shutdown()
    assert "6/6 casos passaram" in capsys.readouterr().out


def test_fumaca_falha_se_um_caso_muda():
    servidor = _servidor(lambda pedido: {**_versao_certa(pedido), "agente": "fora_do_tema"} if "bolsa" in pedido["texto"] else _versao_certa(pedido))
    try:
        assert fumaca.main(["--url", f"http://127.0.0.1:{servidor.server_port}"]) == 1
    finally:
        servidor.shutdown()


def test_fumaca_falha_numa_url_errada(capsys):
    servidor = _servidor(_versao_certa)
    porta = servidor.server_port
    servidor.shutdown()
    servidor.server_close()
    assert fumaca.main(["--url", f"http://127.0.0.1:{porta}", "--tempo-limite", "3"]) == 1
    assert "não respondeu" in capsys.readouterr().out
