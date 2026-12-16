# Medições da versão final (s7-validacao-final, tarefa 5.2; #230)

- Data: 10/12/2026
- Código: `develop` em `45253bf` (merge do PR #245), a mesma da imagem `rede-lilas:45253bf`
- As duas medições rodam localmente: as regras de elegibilidade e de risco rodam em QuickJS sobre `web/` e `regras/`, como na PWA, sem servidor nem LLM.

| Medição | Comando | Resultado | Meta |
|---|---|---|---|
| Elegibilidade (perfil já convertido) | `uv run python -m scripts.medir_s4` | 80/80 (100%), 20 por benefício | ≥ 90% |
| Elegibilidade pelo formulário | `uv run python -m scripts.medir_s6_elegibilidade` | 80/80 (100%) | ≥ 90% |
| Risco alto (sensibilidade) | `uv run python -m scripts.medir_s4` | 82/82 (100%): 77 frases de risco e 5 casos altos da triagem, sem falso negativo nem falso positivo | 100% |
| Suíte de risco/190 | `uv run pytest tests/test_risco.py tests/test_risco_js.py tests/test_rotulos_180_190.py` | 399 passam | todos |

A saída completa de cada script está em `s4.txt` e `s6-elegibilidade.txt`.

O tempo até o 190 da versão final vem da simulação abaixo, por decisão de 10/12 (design da `s7-validacao-final`, decisão 5), sem medição nos celulares.

## Referência por simulação do tempo até o 190 (10/12, 11:50, imagem `45253bf`)

Script: `simular_190.py`; resultado: `simulacao_190.json`. Chromium em tela de celular (390 × 844), na URL publicada, 10 frases de `tests/casos_risco.yaml` (uma a cada 7 da lista "risco"), cada uma numa página recém-aberta. O tempo vai do clique em enviar até o quadro seguinte ao do botão "Ligar 190" no DOM (`requestAnimationFrame`). Ao lado está o tempo até o botão entrar no DOM.

| Situação | Mediana | Máximo | Até o DOM (mediana) | 03/12 (`f0118de`), mediana / máximo |
|---|---:|---:|---:|---:|
| CPU 4× mais lenta | 22 ms | 24 ms | 6 ms | 26 / 34 ms |
| CPU 6× mais lenta e internet lenta | 11 ms | 12 ms | 8 ms | 29 / 49 ms |
| Regras de risco sem carregar (alerta do servidor), CPU 4× | 230 ms | 232 ms | 223 ms | 275 / 282 ms |
| Regras sem carregar, CPU 6× e internet lenta | 622 ms | 629 ms | 615 ms | 683 / 710 ms |

- A simulação de 03/12 não foi versionada, e o critério de "visível" dela não está registrado. Por isso, a comparação é só de ordem de grandeza: tudo continua muito abaixo dos 2 s.
- Com as regras no aparelho, o tempo até o quadro desenhado depende de em que ponto do quadro o clique cai, até ~16 ms. Por isso o caso de 6× sai menor que o de 4×.
- A internet lenta aqui tem 400 ms de latência, 1,5 Mbit/s de download e 750 kbit/s de upload.
- Por decisão de 10/12, esta simulação é o tempo até o 190 da versão final. O relatório declara que ela não é uma medição nos aparelhos e mostra ao lado a de 03/12 (~0,4 s, aproximada).
