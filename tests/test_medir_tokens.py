"""scripts/medir_tokens.py: leitura do usage, soma por pergunta e custo (s7-validacao-final, tarefa 6.4)."""
from types import SimpleNamespace

import pytest

from scripts import medir_tokens

PRECOS = {"cache": 0.006, "entrada": 0.3, "saida": 1.2}


def test_uso_do_deepseek_separa_o_cache():
    usage = SimpleNamespace(prompt_tokens=1000, completion_tokens=200, prompt_cache_hit_tokens=600, prompt_cache_miss_tokens=400)
    assert medir_tokens.uso(usage) == {"entrada": 1000, "entrada_cache": 600, "entrada_sem_cache": 400, "saida": 200}


def test_uso_no_formato_da_openai():
    usage = SimpleNamespace(prompt_tokens=50, completion_tokens=5, prompt_tokens_details=SimpleNamespace(cached_tokens=10))
    assert medir_tokens.uso(usage) == {"entrada": 50, "entrada_cache": 10, "entrada_sem_cache": 40, "saida": 5}


def test_uso_sem_informacao_de_cache_conta_tudo_como_sem_cache():
    usage = SimpleNamespace(prompt_tokens=50, completion_tokens=5)
    assert medir_tokens.uso(usage)["entrada_sem_cache"] == 50


def test_custo_por_milhao_de_tokens():
    tokens = {"entrada": 2_000_000, "entrada_cache": 1_000_000, "entrada_sem_cache": 1_000_000, "saida": 1_000_000}
    assert medir_tokens.custo_usd(tokens, PRECOS) == pytest.approx(0.006 + 0.3 + 1.2)


def test_resumo_conta_perguntas_sem_llm_na_media():
    com = {"entrada": 1000, "entrada_cache": 0, "entrada_sem_cache": 1000, "saida": 100}
    sem = {"entrada": 0, "entrada_cache": 0, "entrada_sem_cache": 0, "saida": 0}
    resumo = medir_tokens.resumir(
        [{"chamadas_llm": 2, "tokens": com}, {"chamadas_llm": 0, "tokens": sem}], PRECOS)
    assert resumo["perguntas"] == 2 and resumo["chamadas_llm"] == 2 and resumo["perguntas_sem_llm"] == 1
    assert resumo["media_por_pergunta"]["entrada"] == 500
    assert resumo["custo_por_mil_perguntas_usd"] == pytest.approx(1000 * (1000 * 0.3 + 100 * 1.2) / 1e6 / 2, abs=1e-4)


def test_gravador_guarda_o_usage_de_cada_chamada_e_devolve_a_resposta():
    resposta = SimpleNamespace(usage=SimpleNamespace(prompt_tokens=10, completion_tokens=2), choices=[])
    real = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=lambda **_: resposta)))
    gravador = medir_tokens.GravadorDeUso(real)
    assert gravador.chat.completions.create(model="m", messages=[]) is resposta
    assert gravador.chamadas == [{"entrada": 10, "entrada_cache": 0, "entrada_sem_cache": 10, "saida": 2}]
