import pytest


@pytest.fixture(scope="session")
def indice_real():
    """O índice de todas as normas, montado na hora com o modelo de verdade, uma vez por execução.

    Montar leva cerca de 30 s na CPU; compartilhar evita pagar isso em cada arquivo de teste.
    """
    # Import tardio: rodar só os testes que não usam o índice não carrega o torch.
    from app.rag.indice import Indice, carregar_trechos

    return Indice(carregar_trechos())


@pytest.fixture(scope="session")
def endereco():
    """Sobe o servidor local da interface sem os modelos (lifespan off) para testes de navegador."""
    import socket
    import threading
    import time

    import uvicorn

    from app.main import app

    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        porta = s.getsockname()[1]
    servidor = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=porta, lifespan="off", log_level="warning"))
    thread = threading.Thread(target=servidor.run, daemon=True)
    thread.start()
    for _ in range(100):
        if servidor.started:
            break
        time.sleep(0.05)
    if not servidor.started:
        servidor.should_exit = True
        thread.join(5)
        pytest.fail("servidor local de teste não subiu a tempo")
    yield f"http://127.0.0.1:{porta}/"
    servidor.should_exit = True
    thread.join(5)


@pytest.fixture(scope="session")
def navegador():
    """Instância compartilhada do Chromium via Playwright para os testes marcados com `navegador`."""
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        try:
            chromium = p.chromium.launch()
        except Exception as erro:  # navegador não instalado nesta máquina
            pytest.skip(
                f"Chromium do Playwright indisponível ({type(erro).__name__}): rode `uv run playwright install chromium`"
            )
        yield chromium
        chromium.close()
