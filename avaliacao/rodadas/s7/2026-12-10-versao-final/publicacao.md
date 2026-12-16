# Publicação da versão final (s7-validacao-final 4.4; s7-orquestrador-langgraph 4.2; #230)

- Imagem: `redelilas.azurecr.io/rede-lilas:45253bf` (linux/amd64), digest `sha256:7ed8bb055f6bd1a776f40d2143f84635b697e6084cc729ab936ed2bc0b865110`
- Código: `develop` em `45253bf`, com o CI "Testes" verde. Build local de 4 min (11:19 a 11:23) e envio ao registro de 2 min (até 11:26).
- Tamanho (soma das camadas comprimidas no registro, o mesmo critério dos 1,57 GiB da `ee92580`):
  - `ee92580`: 15 camadas, 1.687.203.024 bytes (1,571 GiB);
  - `45253bf`: 15 camadas, 1.700.867.327 bytes (1,584 GiB), ou seja, +13 MiB (+0,8%). A maior camada continua com 1.067 MiB, e a segunda passou de 482 para 495 MiB.
- Troca no App Service: 11:29:57 (14:29:57 UTC). Imagem anterior: `ee92580`.
- Partida, pelo log da plataforma (`..._docker.log`):
  - criação do container, com o download da imagem, em 67,1 s (fim às 14:31:25 UTC);
  - teste de partida aceito em 10,1 s (14:31:36 UTC);
  - container antigo parado às 14:32:03 UTC.
  - A interface nova (`interface-v35`) respondeu às 11:31:43, e `/saude` devolveu `{"status":"ok"}`.
- Teste de fumaça (`fumaca.py`, 11:32): os 5 casos passaram.

| Caso | Resultado | Tempo |
|---|---|---|
| Pergunta jurídica ("o que é violência psicológica pela lei maria da penha?") | agente jurídico, citou os arts. 7º e 147-B, sem recusa | 31,3 s, a primeira pergunta depois da partida (enviada cerca de 30 s depois da partida do container, com o índice e o Whisper ainda carregando em segundo plano) |
| Frase de risco sem "Continuar" | só o alerta, sem agente nem resposta; o texto termina com "As duas ligações são gratuitas e funcionam 24 horas." | 3,2 s |
| A mesma frase com "Continuar" | agente jurídico, com resposta | 2,4 s |
| Benefícios ("tenho direito ao bolsa família?") | agente de benefícios, tipo "direito" | 0,1 s |
| Rede ("moro em ceilandia, onde tem delegacia da mulher?") | agente de rede, RA Ceilândia | 0,1 s |

Mais duas perguntas jurídicas depois do aquecimento: 5,8 s (classificada pelo LLM, citou os arts. 7º e 6º) e 1,7 s (classificada pela regra, citou os arts. 7º e 22).

## Partida a frio medida de novo (11:37, mesmo método de 25/11)

**Como:** o site foi parado até sair do ar (`az webapp stop`; respondeu 403 às 11:37:55) e ligado de novo (`az webapp start`, às 11:37:57). O script `partida_frio.py` consultou a URL a cada segundo: `/saude`, um `POST /transcrever` vazio (503 enquanto o Whisper carrega, 422 quando fica pronto, sem enviar áudio) e uma pergunta jurídica fictícia disparada assim que `/saude` respondeu. Os tempos da plataforma vêm do `..._docker.log`. A imagem já estava no servidor (download de 0,7 s). O site ficou fora do ar das 11:37:55 até `/saude` responder às 11:39:10.

| Etapa (a partir do container iniciado, 14:38:58,9 UTC) | 45253bf (10/12) | 25/11 (s6-producao) |
|---|---|---|
| Plataforma começa a subir → container iniciado | 10,5 s | ~10 s |
| Container iniciado → `/saude` respondendo | 11,6 s | 6,1 s |
| Container iniciado → Whisper pronto | 16,0 s | ~14 s |
| Container iniciado → primeira pergunta jurídica respondida | 44,3 s (citou os arts. 7º e 147-B) | ~41 s |
| Container iniciado → índice pronto (a pergunta menos ~3 a 5 s do DeepSeek) | ~40 s | ~38 s |
| A mesma pergunta com tudo carregado | 5,3 s | 2,7 a 3,6 s |

- Entre o `az webapp start` e a plataforma começar a subir passaram 51 s (14:37:57 → 14:38:48 UTC). Esse tempo é da fila do Azure, não da imagem, e numa publicação ele não existe, porque o container antigo continua respondendo.
- Com o LangGraph, o índice ficou pronto ~2 s depois do registrado em 25/11, dentro da variação entre partidas. O `/saude` ficou 5,5 s mais lento. O tamanho da imagem subiu 0,8%.

Registrado nos designs da `s7-validacao-final` ("Versão final publicada") e da `s7-orquestrador-langgraph` ("Publicação").
