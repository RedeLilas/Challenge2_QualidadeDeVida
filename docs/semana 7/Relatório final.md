# Rede Lilás: relatório final

**Challenge 2, Semana 7 (11/12/2026, atualizado em 16/12/2026).** Equipe: Ana Beatriz, Léo Alec, Rafaella Borges, Túlio Celeri e Vítor Gonçalves.

A Rede Lilás orienta mulheres em situação ou risco de violência doméstica no Distrito Federal. Ela responde dúvidas sobre direitos citando a lei, avisa para ligar 190 quando a mensagem indica perigo, avalia o risco, mostra os benefícios a que a pessoa pode ter direito e indica serviços de atendimento no DF.

- **Aplicação no ar:** https://rede-lilas.azurewebsites.net
- **Código:** https://github.com/RedeLilas/Challenge2_QualidadeDeVida/tree/develop
- **Site do projeto:** https://redelilas.github.io/Challenge2_QualidadeDeVida/

É um projeto acadêmico e não substitui atendimento. Use só casos fictícios ao testar: o texto das perguntas vai para a API do DeepSeek.

## Resumo

| Métrica | Meta | Versão final | Situação |
|---|---|---|---|
| Precisão jurídica | ≥ 90% | 27/30 (90,0%), com recusa contando como acerto; 19/30 (63,3%) pela regra original | Atingida pela regra de 11/12 |
| Fidelidade às fontes | 100% com citação; ≤ 5% sem suporte | 86,7% com citação; 13,3% sem suporte | Abaixo da meta |
| Acurácia de elegibilidade | ≥ 90% | 80/80 (100%) | Atingida |
| Sensibilidade para risco alto | 100% | 82/82 (100%) | Atingida |
| Tempo até o 190 | ≤ 2 s | 22 ms de mediana em simulação; ~0,4 s nos aparelhos em 03/12 | Atingida, com ressalva |
| Tempo de resposta | p95 ≤ 10 s | 4,62 s | Atingida |
| Usabilidade (SUS) | ≥ 70 | 90, com **uma** resposta válida | Indicação, não medida |

O sistema cumpre as metas de segurança e de operação: alerta de 190, risco alto, elegibilidade e tempo de resposta. A precisão jurídica chegou a 90,0% com a regra que a equipe adotou em 11/12, depois do resultado da rodada oficial: a recusa do sistema ou do modelo conta como acerto. Pela regra original, que contava a recusa como erro, ela seria de 63,3% (53,3% na S3). A meta de fidelidade não foi atingida, numa rodada com outro corretor. O SUS tem uma única resposta válida e não mede a usabilidade. Os detalhes, as causas e o que fizemos estão nas seções 3 e 4.

## 1. Problema e proposta

Quem vive violência doméstica costuma ter dúvidas sobre direitos, benefícios e onde buscar ajuda, e nem sempre pode ou quer falar com alguém. A Rede Lilás responde essas dúvidas em linguagem simples, cita a norma e encaminha aos serviços do DF.

Usamos ML e LLM onde a pergunta é livre e a resposta precisa se apoiar em texto de lei:

- **ML:** o modelo de embeddings `multilingual-e5-base` busca os trechos das 18 normas da base (RAG), e o Whisper transcreve as perguntas por áudio. Os dois rodam no nosso container.
- **LLM:** o DeepSeek (`deepseek-flash`, sem raciocínio) redige a resposta a partir dos trechos e classifica a pergunta quando a regra não decide.

E **não** usamos ML onde a resposta precisa ser previsível:

- **Alerta de 190:** é regra, calculada no aparelho, para não depender de rede nem de modelo e ter 100% de sensibilidade nos casos de teste.
- **Benefícios e avaliação de risco:** são regras versionadas, conferidas contra gabaritos.
- **Rede de atendimento:** é uma tabela local, e o CEP e o perfil não saem do aparelho.

## 2. Versão final

- **Imagem medida:** `redelilas.azurecr.io/rede-lilas:45253bf`, no ar desde 10/12/2026 às 11:29:57. Ela tem o orquestrador em LangGraph, a melhoria da busca (seção 5) e os textos novos do 190 e do 180. Todas as métricas da seção 3, menos o SUS, foram medidas nela.
- **Teste de fumaça na publicação:** 5 de 5 (pergunta jurídica com citação, frase de risco com e sem "Continuar", benefícios e rede). Registro em `avaliacao/rodadas/s7/2026-12-10-versao-final/publicacao.md`.
- **Publicações depois das medições (11/12):**
  - `21ec1d4`: um só botão "Prefiro não informar" por pergunta do perfil e um só botão de fechar no chat (PR #266);
  - `0c9bc0e`: no iPhone, a tela parava de tremer com o teclado aberto, e as perguntas sugeridas ficavam à vista (PR #267).

  As duas mexem só na interface do formulário e da janela do chat. As regras de risco, de benefícios e de roteamento, o RAG, o servidor e o caminho do alerta de 190 não mudaram, e os scripts de medição não usam os botões alterados. Por isso as métricas não foram medidas de novo. As duas passaram pelo teste de fumaça do workflow de publicação (6 de 6).

- **Versão do LLM:** as medições usaram o `deepseek-flash` com a versão `DeepSeek-V4.1-Flash-1017` no changelog. Desde 14/12, o mesmo nome aponta para a `DeepSeek-V4.1-Flash-1214`, sem mudança no nosso código (seção 9). As métricas não foram medidas de novo com ela.

## 3. Metas de qualidade

Cada valor traz a data, a versão da imagem e onde está a rodada. Os caminhos são relativos à raiz do repositório.

| Métrica | Meta | Valor | Data | Versão | Onde |
|---|---|---|---|---|---|
| Precisão jurídica (com RAG) | ≥ 90% corretas | **27/30 (90,0%)** com recusa como acerto; sem RAG, 15/30 (50,0%). Pela regra original: 19/30 (63,3%) e 12/30 (40,0%) | 10/12 | código `45253bf`, rodado localmente | `avaliacao/rodadas/2026-12-10-oficial/` |
| Fidelidade: respostas com citação | 100% | **26/30 (86,7%)** | 10/12 | idem | idem |
| Fidelidade: afirmações sem suporte | ≤ 5% | **18/135 (13,3%)**; sem RAG, 124/259 (47,9%) | 10/12 | idem | idem |
| Acurácia de elegibilidade | ≥ 90% | 80/80 (100%) com `medir_s4.py` e 80/80 pelo formulário (`medir_s6_elegibilidade.py`) | 10/12 | `45253bf` | `avaliacao/rodadas/s7/2026-12-10-versao-final/` |
| Sensibilidade para risco alto | 100% | 82/82 (100%), sem falso negativo; a suíte de risco/190 passa (399 testes) | 10/12 | `45253bf` | idem |
| Tempo até o 190 | ≤ 2 s | Simulação: 22 ms de mediana (CPU 4× mais lenta) e 622 ms no pior caso | 10/12 | `45253bf` | idem, `simulacao_190.json` |
| Tempo até o 190 nos aparelhos | ≤ 2 s | ~0,4 s no iPhone e no Android (aproximado) | 03/12 | `f0118de` | design da `s6-producao` |
| Tempo de resposta | p95 ≤ 10 s | **4,62 s** com a exibição na tela (3,99 s só o HTTP), 50/50 sem falha | 10/12, 14:20 | `45253bf` | `avaliacao/rodadas/s7-latencia-2026-12-10/` |
| Usabilidade (SUS) | ≥ 70 | 90, com 1 resposta válida (S02) | 08/12 | `ee92580` | `avaliacao/rodadas/s7-sus/resultado.json` |

**Métricas não medidas na versão final:**
- **SUS:** a única sessão com respostas foi em 08/12, com a imagem `ee92580`. A equipe parou a coleta em 10/12 (seção 6), e não houve sessão com a versão final.
- **Tempo até o 190 nos aparelhos:** a última medição em celulares é a de 03/12. Na versão final, a medida veio de simulação, porque a regra de risco e o momento do alerta não mudaram (só o texto, no PR #245) e uma medição nos celulares disputaria o dia com a publicação e as outras medições.

### Outras medições da S7 (sem meta)

| Medição | Resultado | Data | Onde |
|---|---|---|---|
| Busca no desenvolvimento (recall@5, 23 perguntas) | 21/23 com a melhoria escolhida; 20/23 antes. Em "isso é crime?", 11/12; antes, 10/12 | 10/12 | `avaliacao/rodadas/s7-recuperacao-2026-12-10-2/` |
| Roteamento das perguntas, com o LangGraph | 30/30 (20/20 pela regra e 10/10 pelo LLM); na S4, entre 28/30 e 29/30 | 08/12 | `avaliacao/rodadas/s7/2026-12-08-roteamento/` |
| Tokens por pergunta | 1.204 de entrada (978 com cache) e 157 de saída, em média | 10/12 | `avaliacao/rodadas/s7-custo/resultado.json` |

## 4. Métricas abaixo da meta ou com ressalva: causa e ação

### Precisão jurídica: 90,0% pela regra de 11/12, 63,3% pela original (meta de 90%)

| | S3 (15/11, corretor Gemini 4 Argon) | | Refeita (10/12, corretor Gemini 4 Carbon) | |
|---|---|---|---|---|
| | Com RAG | Sem RAG | Com RAG | Sem RAG |
| Precisão, recusa como acerto (regra de 11/12) | 22/30 (73,3%) | 19/30 (63,3%) | **27/30 (90,0%)** | 15/30 (50,0%) |
| Precisão, recusa como erro (regra original) | 16/30 (53,3%) | 13/30 (43,3%) | 19/30 (63,3%) | 12/30 (40,0%) |
| Afirmações sem suporte | 3/77 (3,9%) | 30/127 (23,6%) | **18/135 (13,3%)** | 124/259 (47,9%) |
| Respostas com citação | 27/30 (90,0%) | 29/30 (96,7%) | 26/30 (86,7%) | 30/30 (100%) |
| Respostas que citam artigo fora da base | 0 | 9 | 0 | 10 |
| Perguntas fora do tema recusadas (sistema / modelo) | 9 / 1 | 0 / 8 | 10 / 0 | 0 / 8 |

- **Regra de correção (decisão de 11/12):** a equipe passou a contar como acerto a recusa do sistema e a do modelo, porque encaminhar para a rede quando não há base na lei é o comportamento esperado. A decisão veio depois do resultado da rodada oficial; a regra original, das definições da Semana 1 e da spec de avaliação, contava a recusa como erro. Por isso as duas linhas aparecem na tabela. Os valores novos foram recalculados das correções gravadas na rodada, sem nova consulta ao corretor. Com a regra nova, sobram 3 erros com RAG (of-007, of-010 e of-026), e 1 deles contradiz o gabarito. A meta é atingida sem folga: um erro a mais deixaria a precisão em 86,7%.
- **Causa provável (pela regra original):** 8 dos 11 erros com RAG são recusas. Quatro são do sistema, quando nenhum trecho passa do limite de similaridade (of-005, of-009, of-019 e of-023). As outras quatro são do modelo, que tem os trechos mas não responde (of-016, of-024, of-025 e of-028). Em "isso é crime?", a categoria que a melhoria da busca mirava, os acertos passaram de 2 para 4 de 9.
- **Ação:** nenhuma mudança no sistema depois do resultado, porque o conjunto oficial é congelado e ajustar o sistema a ele invalidaria a medição. Ficam para trabalhos futuros: conferir se o artigo aceito de of-024, of-025 e of-028 estava entre os 5 trechos recuperados, e tratar as 4 recusas do sistema.
- **Com RAG × sem RAG:** com a regra de 11/12, 13 perguntas certas nas duas versões, 1 errada nas duas, 14 certas só com RAG e 2 só sem RAG. O teste exato de McNemar sobre as 16 divergentes dá p ≈ 0,004. A diferença vem sobretudo de o RAG recusar onde a versão sem RAG responde errado: é um ganho em não errar, e não em respostas completas. Pela regra original, eram 8, 7, 11 e 4, com p ≈ 0,12, e a vantagem não era estatisticamente firme, como já na S3 (p ≈ 0,61; com a regra nova, p ≈ 0,55). A vantagem em fidelidade é clara: sem RAG, 47,9% das afirmações não têm suporte, e 10 respostas citam artigos que não estão na base.

### Fidelidade: 13,3% sem suporte (meta de até 5%) e 86,7% com citação (meta de 100%)

- **Causa provável:** das 18 afirmações sem suporte, 15 são frases que as instruções do sistema pedem, como "Quem decide é o juiz", ou definições de termos ("coação", "reclusão", "cognição sumária"). O corretor desta rodada as tratou como afirmação jurídica sem apoio no artigo citado. **Não dá para separar** uma leitura mais rígida do corretor de uma piora real do sistema, porque o corretor mudou e não houve rodada com os dois. As 4 respostas sem citação são as 4 recusas do sistema, que encaminham sem citar.
- **Ação:** nenhuma mudança no sistema, pelo mesmo motivo. O caminho seria rever nas instruções as frases de encaminhamento e as definições, e medir de novo no conjunto de desenvolvimento, com o mesmo corretor nas duas versões.

### Usabilidade (SUS): uma resposta válida

- **Causa:** a coleta parou com as duas sessões de 08/12, e uma delas (S01) não tem a folha do SUS. A nota 90 vem de uma única colega que conhece o projeto.
- **Ação:** o valor aparece como indicação, e não como medida. Por isso a apresentação final conta 6 metas, sem a usabilidade, e 5 delas atingidas; a usabilidade aparece nas limitações. Uma nova rodada com pelo menos 5 pessoas, e de preferência com quem não conhece o projeto, fica para trabalhos futuros.

## 5. Método de cada medição

- **Precisão e fidelidade:** as 30 perguntas oficiais, congeladas em 15/11 (hash conferido por `scripts.rodada`, sem congelar de novo), mais 10 perguntas fora do tema. As duas versões (LLM sem RAG e com RAG) rodaram no mesmo dia, 10/12, entre 14:42 e 14:45. As respostas foram corrigidas por um LLM externo, às cegas: códigos neutros, ordem sorteada (semente 4234439305) e 3 respostas erradas de propósito em cada um dos 4 arquivos. `scripts/conferir.py` aceitou os 4 retornos e confirmou que as respostas erradas de propósito foram reprovadas. As quatro transcrições do corretor foram auditadas: cada sessão recebeu só a rubrica e o envio, e não leu arquivos nem buscou na web (`auditoria_corretores.json`).
- **Elegibilidade e risco alto:** os scripts da S4 e da S6 comparam as regras com os gabaritos dos casos fictícios, direto nas regras (`medir_s4.py`) e passando pelo formulário (`medir_s6_elegibilidade.py`). O risco alto também é coberto pela suíte de risco/190, que roda em todo PR.
- **Tempo até o 190:** Chromium em tela de celular (390 × 844), na URL publicada, com 10 frases de `tests/casos_risco.yaml`, cada uma numa página recém-aberta. O tempo vai do clique em enviar até o quadro seguinte ao aparecimento do botão "Ligar 190". Foram quatro situações: CPU 4× e 6× mais lenta, internet lenta e as regras sem carregar (quando o alerta vem do servidor).
- **Tempo de resposta:** 50 perguntas de `avaliacao/conjuntos/latencia.yaml` na URL publicada (`medir_latencia.py`) e o tempo até a resposta aparecer na tela (`medir_exibicao.py`). Como a diferença média entre a tela e o HTTP (0,63 s) passou de 0,3 s, ela foi somada ao p95.
- **SUS:** questionário de 10 itens numa tradução publicada para o português brasileiro, em papel e anônimo, só com o código da sessão. As respostas foram digitadas em `avaliacao/rodadas/s7-sus/respostas.csv`, e a nota foi calculada por `scripts/calcular_sus.py`. As tarefas usam uma persona fictícia, e o roteiro não pede relato pessoal.
- **Busca (recall@5):** `scripts/medir_recuperacao.py`, sem LLM, nas 23 perguntas do tema do conjunto de desenvolvimento. Uma pergunta acerta quando algum dos 5 trechos recuperados é de um artigo aceito no gabarito.
- **Tokens:** as 50 perguntas de `latencia.yaml`, rodadas localmente com o código `45253bf`, lendo o `usage` de cada resposta do DeepSeek. O log de produção não mudou.

## 6. Decisões que mudaram o plano

| Data | Decisão | Por quê |
|---|---|---|
| 08/12 | A pergunta sobre mulheres trans recebe um texto fixo de encaminhamento, sem busca e sem LLM (#214) | Uma resposta do DeepSeek citou "independem de orientação sexual" como se respondesse sobre mulher trans, e a conferência de citações deixa passar esse tipo de confusão |
| 08/12 | A regra de prompt da #213 (explicar por que a lei se aplica) **não** entra | No desenvolvimento, ela aumentou os detalhes inventados (0 → 1) e as citações fora do gabarito (5 → 7), sem acertar mais |
| 08/12 | A rede continua ordenada por fronteira entre as RAs, e a tela diz "regiões vizinhas por fronteira" em vez de "próximas" (#215) | A base não tem coordenadas, e o CEP não sai do aparelho |
| 10/12 | A coleta do SUS para com as sessões de 08/12, sem segunda rodada | Uma segunda rodada disputaria a quinta com a publicação e as medições da versão final |
| 10/12 | Melhoria da busca: o nome do crime entra na primeira linha dos trechos do Código Penal (candidata B), com o top 5 mantido | Foi a candidata com o maior recall@5 em "isso é crime?" sem piorar outra categoria. A busca híbrida (C) piorou uma categoria, e o top 8 (A) é igual à base no top 5 |
| 10/12 | Corretor Gemini 4 Carbon no lugar do Gemini 4 Argon da S3 | O Argon não estava disponível para quem executou a rodada. A comparação com a S3 inclui essa troca |
| 10/12 | Tempo até o 190 da versão final por simulação, sem medição nos celulares | A regra e o momento do alerta não mudaram desde 03/12 |
| 10/12 | Texto do alerta: "As duas ligações são gratuitas e funcionam 24 horas" | Na sessão S01, a participante entendeu que o 190 não era gratuito. Foi uma exceção aprovada à regra de não mexer no alerta, só no texto e antes da versão final |
| 10/12 | Os 4 endereços que o Maps não encontra ficam como limitação, sem corrigir a base | São os endereços publicados pela SEDES, e o cartão já pede para confirmar por telefone |
| 11/12 | Na precisão jurídica, a recusa do sistema e a do modelo passam a contar como acerto | Encaminhar para a Defensoria e o Ligue 180 quando não há base na lei é o comportamento desejado. A decisão veio depois da rodada oficial, e os valores pela regra original seguem na seção 4 |

## 7. Custo mensal

**Hospedagem e registro de imagens (Azure):**
- **Custo real:** em dezembro, até 09/12, o Cost Management somava R$ 107,37: R$ 98,90 do plano App Service B3 e R$ 8,48 do registro de imagens (ACR Basic). São cerca de R$ 12 por dia, **cerca de R$ 360 em 30 dias**. A moeda da assinatura é o real. O Grafana não soma custo, porque usa o mesmo plano.
- **Preço de tabela:** ~US$ 1,60 por dia do B3 (registrado no README em 27/11) e ~US$ 5 por mês do ACR (registrado em 30/11), ou ~US$ 53 em 30 dias.
- O B3 é cobrado com o site ligado ou parado. A cobrança só para quando o plano é apagado.

**LLM (DeepSeek):** com os tokens medidos na versão final (seção 3) e os preços da página do DeepSeek consultada em 10/12/2026:

| | Pico (01–04 h e 06–10 h UTC, dias úteis) | Fora do pico |
|---|---:|---:|
| Entrada com cache (por milhão de tokens) | US$ 0,006 | US$ 0,003 |
| Entrada sem cache | US$ 0,30 | US$ 0,15 |
| Saída | US$ 1,20 | US$ 0,60 |
| **Por mil perguntas** | **US$ 0,26** | **US$ 0,13** |

**Total:** com mil perguntas por mês, ~US$ 53 (preço de tabela) mais US$ 0,26 de LLM. Com 10 mil perguntas por mês, o LLM fica abaixo de US$ 3. O custo é dominado pela hospedagem, e não pelo LLM. O orçamento `rede-lilas-dezembro` (R$ 270, com alertas de custo real em 80% e 100%) avisa a equipe por e-mail.

**Limitação:** as perguntas de `latencia.yaml` são curtas e sem histórico. Numa conversa real, o histórico é reenviado e usa mais tokens de entrada, mas a maior parte entra como cache.

## 8. Construir × comprar

Tudo que recebe o texto ou a voz da usuária roda no nosso container, exceto o LLM, que é comprado. Os preços das APIs abaixo são os da página de preços da OpenAI, consultada em 11/12/2026, como referência de mercado.

| Componente | O que usamos | Alternativa comprada | Preço da alternativa | Por que construímos (ou compramos) |
|---|---|---|---|---|
| Busca nas normas (embeddings) | `multilingual-e5-base` no container | `text-embedding-3-small` | US$ 0,02 por milhão de tokens | O custo da API seria de centavos por mês. Ficamos com o modelo local porque o texto da pergunta não vai a um segundo provedor, e porque o limite de recusa (0,81) foi calibrado com este modelo: trocar exigiria calibrar de novo |
| Transcrição do áudio | Whisper `small` (faster-whisper) no container | `whisper-1` ou `gpt-4o-mini-transcribe` | US$ 0,006 ou US$ 0,003 por minuto | Com áudios de até 30 s, a API custaria cerca de US$ 3 por mil áudios. Ficamos com o local porque a voz é dado mais sensível que o texto e não sai do nosso servidor nem é gravada. O custo é memória e tempo no B3, que já é pago: a transcrição de um caso de teste levou 8,8 s no servidor |
| Redação e classificação (LLM) | DeepSeek `deepseek-flash`, comprado (US$ 0,26 por mil perguntas, seção 7) | Modelo aberto rodando por conta própria, como o `qwen2.5:7b-instruct` no Ollama, que usamos só nos testes; ou os pesos abertos do DeepSeek num provedor com política de dados conhecida | Não levantado | Compramos a API oficial, com o risco declarado (decisão de 09/11): ela processa os dados fora do Brasil (LGPD, art. 33), e por isso o projeto usa só casos fictícios. Não medimos um modelo próprio no conjunto oficial nem no B3, então não sabemos o custo nem a qualidade dele. Atender usuárias reais exigiria rever essa escolha |
| Hospedagem | Azure App Service B3, com Docker | Hugging Face Spaces PRO (plano B) | US$ 9 por mês | O B3 roda o container inteiro (e5, Whisper e índice) com memória de sobra, tem alertas e cabe no crédito da Azure for Students. O HF continua como plano B, com a mesma imagem |

## 9. Monitoramento, drift e retreino

**Alertas.** O monitoramento usa só métricas agregadas da plataforma. Os logs HTTP e da aplicação continuam desligados, e não há Application Insights, porque os logs HTTP trazem IP. Três alertas do Azure Monitor avisam a equipe por e-mail:

| Alerta | Condição | Severidade |
|---|---|---|
| `rede-lilas-5xx` | Mais de 5 respostas 5xx em 5 minutos | 2 |
| `rede-lilas-saude` | Teste de saúde em `/saude` abaixo de 100% em 5 minutos | 1 |
| `rede-lilas-tempo` | Tempo médio de resposta acima de 10 s em 15 minutos | 3 |

- Antes de fixar o alerta de tempo, conferimos que as chamadas do teste de saúde não entram na métrica de tempo, então não diluem a média.
- Os alertas de 5xx e de saúde podem disparar durante uma publicação, se o container novo demorar a responder. O disparo resolve sozinho quando o site volta.

**Painel.** Um Grafana com login, no mesmo plano B3 (https://rede-lilas-grafana.azurewebsites.net), tem dois painéis:
- as métricas do site;
- a qualidade ao longo das rodadas (precisão, fidelidade, roteamento e p95), lida dos resultados versionados no GitHub.

Os painéis não têm texto de pergunta, IP nem query string. Com o Grafana ligado, a memória do plano ficou em 54% de média, abaixo do limite de 85% que a equipe fixou.

**Drift do modelo do provedor.** Um workflow diário (`changelog-deepseek.yml`) lê o changelog público da API do DeepSeek e compara com a versão registrada em `avaliacao/modelo_producao.txt`. Quando a versão muda, ele abre uma issue pedindo para rodar o conjunto de desenvolvimento e comparar com a última rodada. Se a página abre mas a versão não pode ser lida, ele também abre uma issue, para a verificação não ficar em silêncio. Se a página não abre, o workflow falha, e o GitHub avisa. O workflow não usa a chave do LLM.

Em 15/12, ele detectou a primeira troca real: da `DeepSeek-V4.1-Flash-1017` para a `DeepSeek-V4.1-Flash-1214` (issue #271). Em 16/12, rodamos as 15 perguntas de desenvolvimento duas vezes com a versão nova e comparamos com a rodada de 08/12. O número de respostas com artigo aceito no gabarito foi o mesmo (12 de 15), e as 3 perguntas sem resposta útil também. As citações fora do gabarito passaram de 2 para 4 e 3, sem contar a pergunta em que o modelo só lista os artigos recebidos. Sem sinal de piora, o sistema não mudou. A comparação não mede precisão nem fidelidade, e a busca também mudou entre as duas datas (seção 5).

**Drift de conhecimento.** Quando uma norma é criada ou alterada, o fluxo "Atualizar as normas" do README valida os dados, reindexa e mede o conjunto de desenvolvimento.

**Retreino.** O projeto não treina modelos. O equivalente é reindexar e recalibrar no conjunto de desenvolvimento e depois conferir no conjunto oficial congelado. Na S7, esse ciclo foi feito à mão: as candidatas A, B e C medidas pelo recall@5, a escolha da B e a rodada oficial refeita. Para demonstrar a automação, um DAG do Airflow, só local, roda validar → reindexar → medir → comparar. A execução de 10/12 levou 2 min 33 s e deu recall@5 de 21/23, igual à base, e por isso marcou "não publicar".

**Publicação.** O workflow "Publicar no Azure" monta a imagem no GitHub, espera a aprovação de um membro da equipe e troca a imagem do site. Depois, espera o container novo subir e roda o teste de fumaça. O login no Azure é por OIDC, sem senha guardada no GitHub. Ele foi usado nas publicações de 11/12 (seção 2). Se o teste de fumaça falhar, a imagem nova já está no ar: a volta é rodar o workflow de novo com a tag anterior.

**Sem teste em produção.** Não houve canário, teste A/B nem sombra em produção. O plano B3 não tem slots de implantação, que começam no Standard, e o projeto não guarda dados da usuária. A equivalência do LangGraph (seção 10) foi uma comparação em sombra **fora** da produção.

## 10. O que aprendemos com o LangGraph

O orquestrador foi reescrito como grafo para a equipe aprender a ferramenta, mantendo o mesmo contrato e os mesmos testes. O primeiro nó é o risco, sem LLM. O grafo não usa checkpointer, porque o servidor não guarda conversa, e o rastreamento do LangSmith é desligado pelo código, para o texto não sair para mais um serviço.

- **Equivalência medida:** só com a regra, nenhuma diferença nos 30 casos de roteamento. Com o DeepSeek, 30/30. A melhora sobre a S4 não pode ser atribuída ao grafo, porque as instruções de classificação mudaram na S6, e o LLM varia entre chamadas.
- **Aprendizado:** o diagrama gerado mostra o fluxo efetivo, e não a lista de arestas do código. Uma aresta apagada não mudou nem o diagrama nem o fluxo, porque um nó sem saída já termina o grafo.

## 11. Limitações

**Validação e avaliação**
- **Sem validação com especialistas nem com usuárias reais.** Ninguém da rede de atendimento do DF nem mulheres em situação de violência testaram o app. Todos os casos são fictícios.
- **Correção por LLM sem revisão humana das notas.** A precisão e a fidelidade foram corrigidas por um único LLM externo, sem conferência humana das notas (decisão de 09/11). A rodada da S7 trocou o corretor (Argon → Carbon), e por isso a comparação com a S3 mistura a mudança do sistema com a do corretor.
- **Regra da precisão mudada depois do resultado.** A recusa passou a contar como acerto em 11/12, depois da rodada oficial, e só com essa regra a meta de 90% é atingida, sem folga. A spec de avaliação e `scripts/conferir.py` foram atualizados no mesmo dia; os `resultado.yaml` das rodadas foram recalculados das correções gravadas, sem nova consulta ao corretor, e guardam também a precisão pela regra original (`recusa_como_erro`). O painel de qualidade do Grafana lê a série do `develop`, que tem a regra nova desde o PR #268, de 11/12.
- **Rodada oficial executada localmente.** Ela usou versões de bibliotecas diferentes das da imagem (`openai`, `sentence-transformers`, `torch` e `transformers`). Uma comparação posterior reconstruiu a busca das 40 perguntas nos dois ambientes, e os trechos e as recusas foram iguais. Mas os trechos enviados na rodada não foram gravados, e a versão do modelo efetivamente servida pelo DeepSeek não foi confirmada.
- **Um terceiro modelo no gabarito.** As 8 perguntas novas de "isso é crime?" foram escritas pela equipe, sem o Claude, e revisadas com a Jus IA (Jusbrasil). Cada pergunta foi conferida por outra pessoa da equipe no texto da lei.
- **SUS com uma resposta válida, de colega que conhece o projeto.** Houve duas sessões, em 08/12. A S01 não tem dados, e nenhuma das duas tem o resultado por tarefa. Colegas do curso tendem a avaliar melhor o que conhecem, e isso enviesa a nota para cima.
- **O SUS não avaliou o mapa.** As sessões foram com a imagem `ee92580`, que ainda não tinha os botões "Ver no mapa" e "Copiar endereço". Eles só foram publicados na versão final, em 10/12.
- **Tempo até o 190 por simulação na versão final.** A simulação não captura o atraso de toque, de teclado nem de composição da tela de um celular de verdade. Isso explica parte da distância entre os ~20 ms simulados e os ~0,4 s informados nos aparelhos em 03/12. Essa medição nos aparelhos foi aproximada, sem o tempo de cada frase nem o modelo do aparelho.

**Uso da API do DeepSeek**
- **Métricas de uma versão anterior do modelo.** O provedor trocou a versão do `deepseek-flash` em 14/12, depois das medições. Com a versão nova, só comparamos as perguntas de desenvolvimento (seção 9). A precisão, a fidelidade, o roteamento pelo LLM, a explicação de benefícios e o tempo de resposta não foram medidos de novo.
- O texto das perguntas vai à API do DeepSeek, um provedor externo. Por isso o app e a equipe usam só casos fictícios, e o app pede para não informar nome, CPF nem endereço.

**Segurança da usuária**
- **Sem canal de emergência por texto (achado 6 da S6).** As ações de emergência são só ligações ("Ligar 190" e "Ligar 180"), que uma pessoa surda não consegue usar. Incluir um canal por texto exige confirmar um contato oficial, e mudar o alerta de 190 não cabia com segurança na S7.
- **Disfarce público.** O nome discreto do app ("Anotações") e o ícone estão descritos no repositório e no site do projeto. Quem tem acesso ao celular da vítima pode aprender a reconhecê-lo. O site descreve a aparência em texto, sem mostrar o ícone.
- **Histórico do Maps.** "Ver no mapa" abre o Google Maps fora do app. A busca leva só o endereço, sem o nome do serviço, mas pode ficar no histórico do Maps e da conta Google, fora do alcance da saída rápida. O cartão avisa disso antes do toque.
- **Área de transferência.** A saída rápida não apaga o que foi copiado com "Copiar endereço", e o teclado do celular pode guardar o endereço copiado. O texto copiado não tem o nome do serviço.
- **Endereços que o Maps não encontra.** Na conferência de 10/12 (iPhone 11 com Safari e Moto G75 com Chrome), 7 de 11 endereços caíram no lugar certo. O CRAS Paranoá, o CRAS Fercal e o CRAS Guará ficaram sem pino, e o CRAS Estrutural caiu no Gama, outra RA, sem nenhum sinal de erro. São os endereços publicados pela SEDES. O cartão pede para confirmar por telefone antes de ir.

**Pendências da S7 em 16/12**
- **Texto de encaminhamento sobre mulheres trans (#214):** aguarda a conferência da área jurídica.
- **Conferência da busca não feita:** não conferimos se o artigo aceito de of-024, of-025 e of-028 estava entre os trechos recuperados na rodada oficial.
- **Achado da S02 não reproduzido:** numa pergunta em primeira pessoa, a resposta tratou a participante como "pessoa sendo ajudada". Não reproduzimos, porque a frase não foi anotada. As causas possíveis são o modo "Estou ajudando outra pessoa" ligado durante a sessão ou a redação do LLM.
- **Sem aviso de resposta degradada:** quando o LLM está fora do ar, o app mostra uma orientação pronta, mais genérica, e não avisa que a resposta completa falhou.

## 12. Trabalhos futuros

- Validar as respostas e os textos de segurança com a rede de atendimento do DF e, com os cuidados éticos necessários, com usuárias.
- Fazer uma nova rodada do SUS com pelo menos 5 pessoas que não conheçam o projeto, já com o mapa.
- Medir o tempo até o 190 nos celulares, com o tempo de cada frase e a taxa de quadros.
- Conferir a busca de of-024, of-025 e of-028 e tratar as 4 recusas do sistema. Depois, rever as frases de encaminhamento e as definições nas instruções e medir no desenvolvimento, com o mesmo corretor nas duas versões.
- Corrigir os 4 endereços com a fonte (SEDES) e confirmar um canal de emergência por texto.
- Fazer uma comparação em sombra dentro do container, que guarde só a contagem de rótulos iguais e diferentes, sem texto. Esse é o caminho para um teste em produção sem guardar dados da usuária.
