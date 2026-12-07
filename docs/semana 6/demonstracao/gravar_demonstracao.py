"""Grava a demonstração da Semana 6: a jornada completa no app, com os logs reais do servidor ao lado.

Sobe a aplicação duas vezes nesta máquina: uma normal e outra com o endereço do LLM errado, para mostrar o
tratamento de erro. Um Chromium faz o percurso, com o áudio fictício A3 no lugar do microfone. Só há casos
fictícios. Gasta poucas chamadas do LLM configurado no .env.

Na raiz do repositório:
    uv run playwright install chromium        # uma vez por máquina
    uv run --env-file .env python "docs/semana 6/demonstracao/gravar_demonstracao.py"

Grava nesta pasta: demonstracao.mp4, logs-do-servidor.txt, integracao.json e imagens/.
"""
import asyncio
import base64
import io
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import wave
from fractions import Fraction
from pathlib import Path

import av
import httpx
from playwright.async_api import async_playwright

PASTA = Path(__file__).resolve().parent
RAIZ = PASTA.parents[2]
IMAGENS = PASTA / "imagens"
LARGURA, ALTURA, FPS = 1280, 720, 15
# Linhas da aplicação e das chamadas ao LLM, sem os arquivos da interface nem as barras de progresso dos modelos.
DO_PERCURSO = ("POST /", "roteamento", "chat/completions")

PERFIL = {
    "ra": "Ceilândia", "moradia": "Preciso sair de casa com urgência para me proteger",
    "renda": "Até R$ 600 por mês", "pessoas_casa": "3 pessoas", "filhos": "Sim, crianças de 0 a 6 anos",
    "idade": "30 a 59 anos", "estado_civil": "Casada ou em união estável",
    "cadunico": "Sim, está atualizado (nos últimos 2 anos)", "inss": "Desempregada / sem renda própria",
    "medida_protetiva": "Não pedi medida protetiva", "deficiencia": "Não", "boletim_ocorrencia": "Sim",
    "acompanhamento_psicossocial": "Sim",
}  # fmt: skip

MOLDURA = """<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>Demonstração</title><style>
*{box-sizing:border-box}body{margin:0;width:1280px;height:720px;display:flex;gap:28px;padding:20px 28px;
background:#f3eefb;font-family:-apple-system,Segoe UI,Roboto,sans-serif;color:#2c223e;overflow:hidden}
iframe{width:400px;height:680px;border:8px solid #2c223e;border-radius:28px;background:#fff;flex:none}
main{flex:1;min-width:0;display:flex;flex-direction:column}
#n{font-size:15px;font-weight:700;color:#6d46b3;margin-top:4px}h1{font-size:30px;line-height:1.2;margin:6px 0 10px}
#t{font-size:19px;line-height:1.45;margin:0;min-height:112px}h2{font-size:14px;margin:14px 0 8px;color:#574873}
#l{flex:1;min-height:0;margin:0;padding:14px 16px;border-radius:14px;background:#1d1729;color:#e9e1fa;
font:12.5px/1.6 ui-monospace,Menlo,monospace;white-space:pre-wrap;overflow:hidden;overflow-wrap:anywhere;
display:flex;flex-direction:column;justify-content:flex-end}#l div.novo{color:#ffd479}
</style><iframe id="app" src="/" allow="microphone"></iframe><main><div id="n">Rede Lilás · Semana 6</div>
<h1 id="h">Aplicação funcional de ponta a ponta</h1><p id="t"></p><h2>Logs do servidor, em tempo real</h2>
<div id="l"></div></main><script>
function passo(n,h,t){document.getElementById("n").textContent=n;document.getElementById("h").textContent=h;
document.getElementById("t").textContent=t}
function log(linhas){const l=document.getElementById("l");l.querySelectorAll(".novo").forEach(e=>e.className="");
for(const x of linhas){const d=document.createElement("div");d.className="novo";d.textContent=x;l.append(d)}
while(l.children.length>14)l.firstChild.remove()}
</script></html>"""


def porta_livre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Servidor:
    def __init__(self, nome: str, pasta: Path, **env):
        self.url = f"http://127.0.0.1:{porta_livre()}"
        self.arquivo = pasta / f"{nome}.log"
        self._saida = self.arquivo.open("w", encoding="utf-8")
        self._lido = 0
        self.percurso: list[str] = []
        self.processo = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "app.main:app", "--port", self.url.rsplit(":", 1)[1], "--no-access-log"],
            cwd=RAIZ, env={**os.environ, "HF_HUB_OFFLINE": "1", **env}, stdout=self._saida, stderr=subprocess.STDOUT,
        )  # fmt: skip

    def esperar(self) -> None:
        for _ in range(180):
            time.sleep(1)
            if self.processo.poll() is not None:
                raise RuntimeError(f"o servidor parou: {self.arquivo.read_text(encoding='utf-8')[-800:]}")
            try:
                # 422 = Whisper carregado (o corpo vazio é recusado); 503 = ainda carregando.
                whisper = httpx.post(f"{self.url}/transcrever", timeout=5).status_code == 422
            except httpx.HTTPError:
                continue
            if whisper and "índice pronto" in self.arquivo.read_text(encoding="utf-8"):
                return
        raise RuntimeError("o servidor não ficou pronto em 3 minutos")

    def novas_linhas(self) -> list[str]:
        texto = self.arquivo.read_text(encoding="utf-8")
        novas, self._lido = texto[self._lido :], len(texto)
        linhas = [linha for linha in novas.splitlines() if any(trecho in linha for trecho in DO_PERCURSO)]
        self.percurso += linhas
        return linhas


def preparar_audio(destino: Path) -> float:
    """A3 em WAV, com silêncio antes e depois, para o Chromium usar como microfone. Devolve a duração."""
    reamostrar = av.AudioResampler(format="s16", layout="mono", rate=48000)
    pcm = b""
    with av.open(str(RAIZ / "tests" / "audios" / "a3.webm")) as origem:
        for quadro in origem.decode(audio=0):
            pcm += b"".join(q.to_ndarray().tobytes() for q in reamostrar.resample(quadro))
    silencio = b"\0\0" * 24000
    with wave.open(str(destino), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(48000)
        w.writeframes(silencio + pcm + silencio * 60)
    return len(pcm) / 96000


def gravar_mp4(quadros: list[tuple[float, bytes]], fim: float, destino: Path) -> None:
    """Os quadros chegam só quando a tela muda: cada um é repetido até o próximo."""
    inicio = quadros[0][0]
    with av.open(str(destino), "w", options={"movflags": "faststart"}) as saida:
        video = saida.add_stream("libx264", rate=FPS)
        video.width, video.height, video.pix_fmt = LARGURA, ALTURA, "yuv420p"
        video.options = {"crf": "20", "preset": "medium"}
        # BT.709 em faixa limitada, como os players esperam; o JPEG vem em faixa completa.
        cor = video.codec_context
        cor.colorspace, cor.color_range, cor.color_primaries, cor.color_trc = 1, 1, 1, 1
        posicao, atual, imagem = 0, -1, None
        for i in range(int((fim - inicio) * FPS)):
            while posicao < len(quadros) and quadros[posicao][0] - inicio <= i / FPS:
                posicao += 1
            if posicao - 1 != atual:
                atual = posicao - 1
                with av.open(io.BytesIO(quadros[atual][1]), format="mjpeg") as jpeg:
                    rgb = next(jpeg.decode(video=0)).reformat(LARGURA, ALTURA, "rgb24").to_ndarray()
                imagem = av.VideoFrame.from_ndarray(rgb, format="rgb24").reformat(
                    format="yuv420p", dst_colorspace="ITU709", dst_color_range="MPEG"
                ).to_ndarray()  # fmt: skip
            quadro = av.VideoFrame.from_ndarray(imagem, format="yuv420p")
            quadro.pts, quadro.time_base = i, Fraction(1, FPS)
            saida.mux(video.encode(quadro))
        saida.mux(video.encode())


async def percorrer(normal: Servidor, sem_llm: Servidor, audio: Path, duracao: float) -> tuple[list, float, list]:
    quadros, trocas, linhas_de_erro = [], [], []
    async with async_playwright() as p:
        navegador = await p.chromium.launch(args=[
            "--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream",
            f"--use-file-for-fake-audio-capture={audio}%noloop",
        ])  # fmt: skip
        contexto = await navegador.new_context(
            viewport={"width": LARGURA, "height": ALTURA}, service_workers="block", permissions=["microphone"]
        )
        pagina = await contexto.new_page()
        pagina.on("pageerror", lambda erro: linhas_de_erro.append(str(erro)))
        await contexto.route("**/__demonstracao", lambda r: r.fulfill(body=MOLDURA, content_type="text/html"))
        await pagina.goto(f"{normal.url}/__demonstracao")
        app = next(f for f in pagina.frames if f != pagina.main_frame)
        await app.wait_for_load_state("networkidle")
        await app.evaluate("(p) => Perfil.salvar(p)", PERFIL)
        await app.evaluate("location.reload()")
        await pagina.wait_for_timeout(1500)
        await app.wait_for_load_state("networkidle")
        for servidor in (normal, sem_llm):  # descarta o que veio antes da gravação
            servidor.novas_linhas()
            servidor.percurso.clear()

        async def registrar(resposta):
            if resposta.request.method != "POST":
                return
            corpo = await resposta.json()
            pedido = resposta.request.post_data if "orquestrar" in resposta.url else "(áudio)"
            trocas.append({"rota": "POST /" + resposta.url.split("/", 3)[3], "status": resposta.status,
                           "pedido": json.loads(pedido) if pedido != "(áudio)" else pedido, "resposta": corpo})

        pagina.on("response", registrar)
        cdp = await contexto.new_cdp_session(pagina)

        async def quadro(evento):
            quadros.append((evento["metadata"]["timestamp"], base64.b64decode(evento["data"])))
            await cdp.send("Page.screencastFrameAck", {"sessionId": evento["sessionId"]})

        cdp.on("Page.screencastFrame", quadro)
        await cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 92})

        async def pausa(segundos: float):
            """Espera e leva ao painel as linhas novas do log."""
            fim = time.monotonic() + segundos
            while True:
                novas = normal.novas_linhas() + sem_llm.novas_linhas()
                if novas:
                    # Sem a data: só a hora e o resto da linha.
                    await pagina.evaluate("(l) => log(l)", [l.split(" ", 1)[1] if l[:2] == "20" else l for l in novas])
                if time.monotonic() >= fim:
                    return
                await pagina.wait_for_timeout(250)

        async def passo(numero: int, titulo: str, texto: str, segundos: float = 4):
            await pagina.evaluate("(a) => passo(...a)", [f"Passo {numero} de 9", titulo, texto])
            await pausa(segundos)

        async def foto(nome: str):
            # Só o celular: o vídeo tem a tela inteira.
            celular = {"x": 28, "y": 20, "width": 400, "height": 680}
            await pagina.screenshot(path=IMAGENS / f"{nome}.png", clip=celular)

        async def ate_responder():
            # O botão de enviar fica desabilitado enquanto o pedido está em andamento.
            for _ in range(160):
                await pausa(0.25)
                if not await app.locator(".msg--pensando").count() and await app.locator("#enviar").is_enabled():
                    return
            raise RuntimeError("a resposta não chegou em 40 s")

        async def mostrar(nome: str, seletor: str = ".msg--usuaria"):
            """Leva a pergunta ao topo da conversa, fotografa e depois desce até o fim da resposta."""
            rolar = "([s, b]) => { const m = [...document.querySelectorAll(s)].at(-1); const l = document.getElementById('mensagens');" \
                "l.scrollTo({ top: b ? l.scrollHeight : l.scrollTop + m.getBoundingClientRect().top - l.getBoundingClientRect().top - 8, behavior: 'smooth' }); }"
            # A resposta aparece aos poucos e puxa a conversa para o fim: espera o texto parar de crescer.
            tamanho = -1
            while tamanho != (atual := await app.evaluate("document.getElementById('mensagens').scrollHeight")):
                tamanho = atual
                await pausa(1.8)
            await app.evaluate(rolar, [seletor, False])
            await pausa(4)
            await foto(nome)
            await app.evaluate(rolar, [seletor, True])
            await pausa(3.5)

        async def perguntar(texto: str):
            await app.locator("#texto").press_sequentially(texto, delay=35)
            await pausa(0.6)
            await app.locator("#enviar").click()
            await pausa(0.4)
            await ate_responder()

        await pagina.evaluate("(a) => passo(...a)", ["Rede Lilás · Semana 6", "Aplicação funcional de ponta a ponta",
            "À esquerda, o app no celular. À direita, o que o servidor registra enquanto responde. Todos os casos são fictícios."])
        await pausa(6)
        await passo(1, "Interface", "O app abre no navegador, sem cadastro. O perfil fica só no aparelho, e a saída rápida está sempre no topo.", 5)
        await foto("1-interface")

        await app.locator("#chat-trigger").click()
        await passo(2, "Pergunta por áudio", "Ela grava a pergunta. O Whisper transcreve no próprio servidor, sem serviço externo e sem guardar o áudio.", 3)
        await app.locator("#microfone").click()
        await pausa(duracao + 1.5)
        await app.locator("#microfone").click()
        await ate_responder()
        await pausa(2.5)
        await foto("2-audio-transcrito")

        await passo(3, "Resposta com a lei citada", "O orquestrador escolhe o agente jurídico. O RAG busca os artigos, o LLM escreve, e o sistema confere cada citação.", 2)
        await app.locator("#enviar").click()
        await pausa(0.4)
        await ate_responder()
        await mostrar("3-resposta-juridica")
        await app.locator("#mensagens details summary").first.click()
        await pausa(4)

        await passo(4, "Agente de benefícios", '"Tenho direito?" é respondido no aparelho, com as regras dos benefícios e o perfil. O perfil não vai ao servidor.', 2)
        await perguntar("Tenho direito ao Bolsa Família?")
        await mostrar("4-beneficios")

        await passo(5, "Agente da rede de atendimento", "O app mostra serviços verificados do DF, com endereço e telefone, a partir da região citada na pergunta.", 2)
        await perguntar("Onde tem CRAS em Ceilândia?")
        await mostrar("5-rede")

        await passo(6, "Agente de triagem", "A regra não decide sozinha, e o LLM classifica a pergunta. A avaliação de risco roda no aparelho.", 2)
        await perguntar("Quero saber se estou correndo perigo")
        await mostrar("6-triagem")

        await passo(7, "Perigo imediato", "O alerta de 190 aparece na hora, por regra, antes de qualquer envio. Nenhuma linha nova aparece no log.", 2)
        await perguntar("Ele disse que vai me matar")
        await pausa(6)
        await foto("7-alerta-190")

        # Daqui em diante, os pedidos vão ao segundo servidor, que não consegue falar com o LLM.
        await contexto.route("**/orquestrar", lambda r: r.continue_(url=f"{sem_llm.url}/orquestrar"))
        await passo(8, "Erro: LLM fora do ar", "O LLM foi desligado de propósito. O servidor responde 503, e o app mostra uma orientação pronta, guardada no aparelho.", 2)
        await perguntar("O que é violência patrimonial?")
        await mostrar("8-llm-fora-do-ar")

        await contexto.set_offline(True)
        await passo(9, "Erro: sem internet", "O app avisa que a mensagem não foi enviada e mostra uma orientação local. O alerta de 190 continua funcionando.", 2)
        await perguntar("Como peço medida protetiva?")
        await mostrar("9-sem-internet")
        await pagina.wait_for_timeout(500)
        fim = time.time()
        await cdp.send("Page.stopScreencast")
        await navegador.close()
    if linhas_de_erro:
        raise RuntimeError(f"erros na página: {linhas_de_erro}")
    return quadros, fim, trocas


def main() -> None:
    IMAGENS.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as temporaria:
        pasta = Path(temporaria)
        audio = pasta / "pergunta.wav"
        duracao = preparar_audio(audio)
        servidores = [Servidor("normal", pasta), Servidor("sem-llm", pasta, LLM_BASE_URL="http://127.0.0.1:9")]
        try:
            for servidor in servidores:
                servidor.esperar()
            quadros, fim, trocas = asyncio.run(percorrer(*servidores, audio, duracao))
        finally:
            for servidor in servidores:
                servidor.processo.terminate()
                servidor.processo.wait()
        nomes = ("Servidor normal (passos 1 a 7)", "Servidor sem acesso ao LLM (passo 8)")
        logs = ["\n".join([f"===== {nome} =====", *s.percurso, ""]) for nome, s in zip(nomes, servidores)]
        (PASTA / "logs-do-servidor.txt").write_text("\n".join(logs), encoding="utf-8")
        (PASTA / "integracao.json").write_text(json.dumps(trocas, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        gravar_mp4(quadros, fim, PASTA / "demonstracao.mp4")
    print(f"{len(quadros)} quadros, {fim - quadros[0][0]:.0f} s de vídeo, {len(trocas)} pedidos registrados")


if __name__ == "__main__":
    main()
