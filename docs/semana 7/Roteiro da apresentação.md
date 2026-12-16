# Roteiro da apresentação: Rede Lilás (meta de 14 minutos)

Roteiro para os slides de `Rede-Lilas-Slides-Atualizados.pdf` (12 slides). Os números são os da versão final e são iguais aos do `Relatório final.md` (a seção do relatório aparece entre parênteses). O tempo total previsto é de **14:00**, com 1 minuto de folga para o limite de 15.

**Divisão entre as pessoas da equipe (~2:45 a 2:50 cada):**

| Integrante | Slides | Tempo |
|---|---|---|
| 1. Ana | 1 a 4: abertura, problema, proposta e por que regras, ML e LLM | 2:40 |
| 2. Túlio | 5: arquitetura no mapa interativo, decisões e alternativas | 2:45 |
| 3. Rafaella | 6: demonstração | 2:50 |
| 4. Léo | 7 e 8: produção, CI/CD, custos, monitoramento, drift e retreino | 2:50 |
| 5. Vítor | 9 a 12: resultados, comparação com a linha de base, limitações e fechamento | 2:55 |

---

## Slide 1: Capa *(0:20, Ana)*

**Na tela:** "Rede Lilás: apoio seguro, discreto e verificável para mulheres no Distrito Federal", os selos *PWA offline*, *Multiagente + RAG* e *Privacidade por desenho*, e as fotos da equipe.

> "Bom dia! Nós somos a equipe **Rede Lilás**: Ana Beatriz, Léo Alec, Rafaella Borges, Túlio Celeri e Vítor Gonçalves. Fizemos uma aplicação web instalável, uma PWA, para orientar mulheres em situação ou risco de violência doméstica no Distrito Federal, com foco em privacidade, discrição e informação verificável."

---

## Slide 2: Tragédias anunciadas *(0:35, Ana)*

**Na tela:** 1.571 feminicídios no Brasil em 2025 · 62,5% dentro de casa · 79,8% por parceiro ou ex · 28 casos no DF (+27% sobre 2024). Fonte no rodapé: Dossiê Feminicídio (Instituto Patrícia Galvão), FBSP e SSP-DF.

> "Por que esse tema? Segundo o Dossiê Feminicídio do Instituto Patrícia Galvão, com dados do Fórum Brasileiro de Segurança Pública e da SSP-DF, o Brasil teve **1.571 feminicídios** em 2025, cerca de 4 mulheres mortas por dia. Mais de **62% aconteceram dentro de casa**, e quase **80% foram cometidos por parceiros ou ex-parceiros**. No Distrito Federal foram **28 casos**, **27%** a mais que em 2024."

> **Antes do ensaio:** conferir cada número no documento original.

---

## Slide 3: A rede existe. O acesso falha. *(1:00, Ana)*

**Na tela:** quatro limites de hoje, cada um com a resposta da Rede Lilás, e a faixa com as **6 metas de sucesso**: precisão jurídica · fidelidade · elegibilidade · risco alto · tempo até o 190 · tempo de resposta.

| Limite de hoje | Rede Lilás |
|---|---|
| Informação dispersa e burocrática | 67 serviços em 37 RAs do DF |
| Falta de triagem no primeiro contato | Fonar + alerta de 190 offline |
| Barreiras ao acesso a benefícios | Elegibilidade para 4 benefícios |
| Risco de exposição | Sem histórico salvo · aparência de Anotações |

> "Os serviços existem: Ligue 180, 190, delegacias e centros da mulher, Defensoria e benefícios. Mas o acesso falha. A **Rede Lilás** não substitui esses serviços, ela facilita o acesso:
> - contra a informação dispersa, **67 serviços** do DF, com filtro pelas **37 RAs**;
> - contra a falta de triagem, o Fonar e o alerta de 190, que funciona **sem internet**;
> - contra as barreiras aos benefícios, a elegibilidade para **4 benefícios**;
> - e contra o risco de exposição, nenhum histórico salvo e a aparência discreta de 'Anotações'.
>
> Medimos o sucesso com **6 metas**: precisão jurídica, fidelidade às fontes, elegibilidade, risco alto, tempo até o 190 e tempo de resposta."

---

## Slide 4: A tecnologia certa para cada risco *(0:45, Ana)*

**Na tela:** 3 colunas: **Regras** (erro inaceitável) × **ML local** (privacidade exige) × **LLM + RAG** (linguagem importa).

> "Uma decisão central foi **não usar LLM em tudo**.
> Onde errar é inaceitável, usamos **regras** auditáveis: o 190 offline, os benefícios, o Fonar, a rede de serviços e a verificação das citações.
> Onde a privacidade não deixa mandar o dado para fora, usamos **ML no nosso servidor**: o Whisper transcreve o áudio, e o `e5-base` faz a busca nas normas.
> E usamos o **LLM com RAG** só onde a linguagem livre faz diferença: responder perguntas jurídicas e rotear a pergunta quando a regra não decide."

---

## Slide 5: Celular × servidor *(2:45, Túlio)*

**Na tela:** à esquerda, o celular (perfil de 13 etapas, saída rápida, retirada do CEP, regra do 190 e 3 agentes no aparelho); no meio, a fronteira (texto ou áudio, sem CEP no envio de texto); à direita, o servidor FastAPI com `/transcrever`, `/orquestrar` e o agente jurídico com RAG. Embaixo, as decisões de arquitetura e o botão **Abrir mapa interativo ↗**.

**Ação:** clicar em **Abrir mapa interativo ↗** (`redelilas.github.io/Challenge2_QualidadeDeVida/arquitetura/mapa.html`). No menu, em "Fluxos guiados", escolher **01 Celular × servidor** e recolher o menu pela aba **‹**. Avançar com **→** ou com o passador (Page Down); voltar com **←**. Não ler a caixa do passo: a fala a completa. Se o mapa não abrir, fazer a mesma fala no slide, da esquerda para a direita.

| Tempo | Momento |
|---|---|
| 0:00–0:15 | No slide: abertura e abrir o mapa |
| 0:15–2:35 | Passos 1 a 10, cerca de 14 s cada |
| 2:35–2:45 | Passagem para a Rafaella |

Com 10 passos, a fala sem os trechos entre [colchetes] já ocupa os 2:45 (cerca de 360 palavras). Treinar **sem** os colchetes; eles servem de resposta nas perguntas, ou entram se o ensaio sobrar tempo.

**No slide:**
> "A Ana mostrou qual tecnologia usamos. Eu mostro onde cada uma roda, seguindo o caminho de uma pergunta. A regra é uma fronteira de privacidade entre o **celular** e o **servidor**."

**Passo 1. Usuária → Áudio e Conversa**
> "Tudo começa no celular, numa PWA em JavaScript puro, sem login. [Escolhemos JavaScript puro no lugar do React pela leveza e para o app abrir sem internet.] Ela escreve ou grava a pergunta."

**Passo 2. Áudio → Transcrição → Conversa**
> "O áudio vai para o **nosso** servidor, e não para o Google ou a Apple. O Whisper transcreve na memória, e o texto volta para ela conferir antes de enviar."

**Passo 3. Conversa → Regra de risco → Alerta 190**
> "Antes de qualquer envio, a regra do 190 roda no celular, sem LLM e sem internet. Se há perigo, o botão de ligar aparece na hora, e nada é enviado."

**Passo 4. Regra de risco → Entrada (a fronteira)**
> "Sem perigo, a pergunta atravessa a fronteira. Só passa o texto, sem o CEP, e nunca o perfil. No servidor, um FastAPI sem banco de dados, o 190 é conferido de novo[, como segunda defesa]."

**Passo 5. Entrada → Orquestrador → LLM**
> "O orquestrador é um grafo **LangGraph** que escolhe qual dos 4 agentes responde. Primeiro tenta uma regra por palavras-chave; o LLM só entra na dúvida. [Isso dá menos latência e menos custo.]"

**Passo 6. Orquestrador → Benefícios, Triagem e Rede (setas do Perfil)**
> "Três desses agentes rodam no celular, sem LLM: o servidor só diz qual é, e o celular responde. Benefícios cruza o perfil com as regras do benefício. A triagem faz as 13 perguntas do Fonar. A rede filtra os 67 serviços do DF pela região. Renda, filhos e endereço nunca saem do aparelho."

**Passo 7. Orquestrador → Jurídico → Banco vetorial**
> "A dúvida sobre direitos vai para o agente jurídico, que usa **RAG**: primeiro a gente busca a lei, depois o LLM escreve. O `e5-base`, no nosso servidor, transforma a pergunta em números que representam o sentido e acha os **5 trechos de lei mais parecidos**[: só entre os 155 trechos jurídicos, da Maria da Penha e dos Códigos Penal e Civil, num índice em memória, sem Chroma]."

**Passo 8. Banco vetorial ← Vetores ← Trechos ← Coleta ← Planalto e SINJ-DF**
> "E de onde vêm esses trechos? Não da internet na hora da pergunta. A coleta baixa o texto oficial no Planalto e no SINJ-DF, e uma pessoa da equipe revisa cada mudança. Cada artigo vira um trecho com o link oficial[, 581 de 18 normas no total], e os vetores já vão prontos na imagem[: é a parte batch que o Léo mostra no slide 7]."

**Passo 9. Banco vetorial → Recusa, ou LLM → DeepSeek**
> "Se nenhum trecho passa de 0,81 de similaridade, o sistema recusa sem chamar o LLM. Senão, o DeepSeek redige só a partir dos trechos."

**Passo 10. LLM → Conferência → Recusa**
> "Por fim, o código confere cada artigo citado. Se um não está nos trechos, a resposta vira recusa e encaminha para o Ligue 180 e a Defensoria. [O ganho disso sobre o LLM sozinho, o Vítor mostra no slide 10.]"

**Passagem:**
> "Agora a Rafaella mostra esse caminho funcionando ao vivo."

---

## Slide 6: Rede Lilás em produção *(2:50, Rafaella)*

**Na tela:** 3 prints (interface discreta, RAG com lei citada, alerta 190 offline), o roteiro ao vivo (áudio → Whisper, recusa fora do tema, benefícios e rede locais, modo degradado) e o botão **Abrir app ↗** (`rede-lilas.azurewebsites.net`). Só casos fictícios.

**Antes da apresentação:**
- Fazer **uma transcrição de aquecimento**. A primeira depois de cada publicação leva ~25 s.
- Deixar aberta uma **instância local sem a chave do LLM**, para o modo degradado. **Nunca** derrubar a versão publicada.
- Se a rede oscilar, mostrar os 3 prints do slide ou os prints do ensaio (`ensaio-demonstracao/`).
- Para o passo de benefícios mostrar um resultado, preencher antes um **perfil fictício** no aparelho da demonstração. Sem perfil, o agente pede o formulário.
- No modo degradado, dizer em voz alta que a tela mostra a orientação guardada, mas não avisa que a resposta completa falhou (limitação conhecida).

**Ensaio da demonstração (11/12):** todos os passos funcionaram na URL publicada (imagem `0c9bc0e`) e na instância local sem a chave. Resultados, tempos e prints em `Ensaio da demonstração.md`.

> "Vamos ver o app funcionando no Azure, só com casos fictícios.
> 1. **Tela discreta e pergunta por áudio:** a tela inicial é neutra e tem a saída rápida. Falo a pergunta, o Whisper transcreve no servidor, e o texto volta para a caixa, para eu conferir antes de enviar.
> 2. **Pergunta jurídica com lei citada:** sobre medida protetiva, o agente jurídico responde curto, com a lei e o artigo conferidos nos trechos recuperados.
> 3. **Recusa fora do tema:** quando pergunto algo que não é sobre os direitos dela, o sistema recusa e encaminha, em vez de inventar.
> 4. **Benefícios e rede locais:** sobre um CRAS em Ceilândia ou um benefício, o navegador cruza com o perfil local. Nenhum dado pessoal vai ao servidor.
> 5. **Alerta 190 offline:** com uma frase de risco, o botão **Ligar 190** aparece na hora, calculado no aparelho. O texto só vai ao servidor se a pessoa tocar em 'Continuar'.
> 6. **Modo degradado** *(na instância local, sem a chave)*: sem o LLM, o app mostra uma orientação pronta, mais genérica, e os agentes do aparelho continuam funcionando."

---

## Slide 7: Deploy reprodutível. Custo mensurável. *(1:30, Léo)*

**Na tela:** da alteração à publicação (CI em todo PR → build batch → CD com aprovação; online: transcrição, roteamento e RAG), **~R$ 12/dia** de Azure com orçamento de R$ 270 e alertas, e **US$ 0,26** de LLM por mil perguntas.

> "Em produção, tudo roda num **único container Docker** no Azure App Service B3. Da alteração à publicação:
> - a **CI** roda os testes em todo PR, incluindo a suíte de risco do 190;
> - o **build** é a parte batch: a imagem já leva os modelos e os vetores das leis;
> - o **CD**, o workflow 'Publicar no Azure', **espera a aprovação** de uma pessoa da equipe, troca a imagem e roda um teste de fumaça. O login no Azure é por OIDC, sem senha guardada.
>
> A transcrição, o roteamento e o RAG rodam online.
>
> **Custo**, pelo Cost Management:
> - Azure: cerca de **R$ 12 por dia**, entre o B3 e o registro de imagens, com orçamento de **R$ 270** e alertas por e-mail em 80% e 100%;
> - LLM: medido por pergunta, **US$ 0,26 por mil perguntas**. O custo é a hospedagem, não o LLM.
>
> **Construir × comprar:** construímos as regras, o RAG e o Whisper local pela privacidade. Uma API de transcrição seria barata, mas a voz sairia do nosso servidor. Compramos só o LLM, com o risco declarado: por isso, só casos fictícios."

---

## Slide 8: Observabilidade sem dados pessoais *(1:20, Léo)*

**Na tela:** 0 logs com texto ou IP · 3 alertas Azure · memória do B3 em 54% (2 painéis no Grafana com login) · changelog diário · DAG no Airflow de 10/12 (21/23 de recall@5, "não publicar") · "sem teste em produção".

> "O desafio foi monitorar **sem violar a privacidade**. Os logs HTTP e da aplicação ficam desligados, e não há Application Insights: nunca guardamos IP, texto nem áudio.
> Usamos só **métricas agregadas** do Azure Monitor, com **3 alertas** por e-mail:
> - mais de 5 erros 5xx em 5 minutos;
> - o teste de saúde abaixo de 100%;
> - tempo médio acima de 10 segundos em 15 minutos.
>
> Um **Grafana com login** mostra o site, com a memória do B3 em **54%**, e a qualidade ao longo das rodadas.
> Para o **drift do modelo**, um workflow diário lê o changelog do DeepSeek e abre uma issue se a versão mudar.
> Nosso **retreino** é reindexar e medir de novo, porque não treinamos modelos. Ele virou um **DAG no Airflow**: validar, reindexar, medir o recall@5 e comparar com a linha de base. Na execução de 10/12, o recall@5 deu **21 de 23**, igual à base, e o DAG marcou 'não publicar'.
> E com franqueza: **não fizemos teste em produção**, nem canário, nem A/B, nem sombra. O plano B3 não tem slots de implantação, e não guardamos dados da usuária."

---

## Slide 9: 5 de 6 metas atingidas *(1:05, Vítor)*

**Na tela:** título "5 de 6 metas atingidas"; em cima, 4 metas atingidas (risco alto, elegibilidade, tempo até o 190 e resposta p95); em "Transparência", a precisão jurídica e o sem suporte.

| Métrica | Valor | Situação |
|---|---|---|
| Risco alto | 82/82 (100%), nenhum falso negativo | Atingida |
| Elegibilidade | 80/80 (100%), meta ≥ 90% | Atingida |
| Tempo até o 190 | 22 ms em simulação; ~0,4 s nos celulares em 03/12 | Atingida |
| Resposta (p95) | 4,62 s, meta ≤ 10 s | Atingida |
| Precisão jurídica | 27/30 (90%), com recusa contando como acerto; meta ≥ 90% | Atingida, sem folga |
| Sem suporte | 13,3%, meta ≤ 5%, com outro corretor | Abaixo da meta |

A usabilidade (SUS) não está entre as 6 metas: teve uma única resposta, então não vale como medida. Ela aparece no slide 11.

> "Das 6 metas, **batemos 5**. As 4 de segurança e de operação:
> - nenhum falso negativo em risco alto, **82 de 82**;
> - **80 de 80** na elegibilidade;
> - o 190 em **22 milissegundos** na simulação, e cerca de **0,4 segundo** nos celulares, em 03/12;
> - **4,62 segundos** de p95, com a meta em 10.
>
> E a **precisão jurídica**: **90%**, 27 de 30, exatamente na meta e sem folga. Contamos a recusa como acerto: sem base na lei, o sistema encaminha para a Defensoria e o Ligue 180, em vez de arriscar uma resposta.
>
> A que não batemos foi a **fidelidade**: **13%** de afirmações sem suporte, acima do limite de 5%, numa rodada com outro corretor, mais rígido. Não dá para separar os dois efeitos."

---

## Slide 10: Menos afirmações sem suporte *(0:55, Vítor)*

**Na tela:** barras sem RAG × com RAG, com a precisão (50,0% → 90%, recusa contando como acerto) e o sem suporte (47,9% → 13,3%); contradições 12 → 1; artigo fora da base 10 → 0; "Precisão: McNemar p ≈ 0,004". À direita: 3/30 erros com RAG, só 1 contradiz o gabarito · recall@5 em "isso é crime?" de 10/12 para 11/12 · 10/10 fora do tema recusadas · 30/30 de roteamento correto.

| | Sem RAG | Com RAG |
|---|---|---|
| Precisão (recusa como acerto) | 50,0% | 90,0% |
| Sem suporte | 47,9% | 13,3% |
| Contradiz o gabarito | 12 | 1 |
| Cita artigo fora da base | 10 | 0 |

> "Com o mesmo modelo e as mesmas 30 perguntas, o RAG reduz as afirmações sem suporte de **48% para 13%**, as contradições ao gabarito, o erro mais perigoso, de **12 para 1**, e zera as citações de artigos fora da base.
> Na precisão, contando a recusa como acerto, vai de **50% para 90%**, com diferença significativa: McNemar dá p de **0,004**. O ganho vem sobretudo de o RAG recusar onde a versão sem RAG erra. Sobram **3 erros**, e só 1 contradiz o gabarito.
> Na S7, melhoramos a busca: o nome do crime entrou nos trechos do Código Penal, e o recall@5 de 'isso é crime?' foi de **10 para 11 de 12**."

---

## Slide 11: O que ainda precisa evoluir *(0:40, Vítor)*

**Na tela:** 4 cards: avaliação · casos fictícios e API externa · segurança da usuária · emergência por texto.

> "Com franqueza, as nossas limitações:
> 1. **Avaliação:** um LLM corrigiu, sem revisão humana das notas. O SUS teve uma única resposta, e o 190 final foi simulado.
> 2. **Casos fictícios e API externa:** não testamos com usuárias reais nem com especialistas, porque o texto vai à API do DeepSeek.
> 3. **Segurança da usuária:** o disfarce é público, e a busca do 'Ver no mapa' pode ficar no histórico do Maps.
> 4. **Emergência por texto:** hoje, só por ligação. Falta um canal acessível por texto."

---

## Slide 12: Fechamento *(0:15, Vítor)*

**Na tela:** *"Tecnologia só protege quando privacidade vem antes do modelo."*, os QR codes e os links do app (`rede-lilas.azurewebsites.net`) e da documentação e mapa (`redelilas.github.io/Challenge2_QualidadeDeVida`).

> "Numa frase, o que aprendemos: **tecnologia só protege quando a privacidade vem antes do modelo**. Nos QR codes estão o app e a documentação. Obrigado, e estamos à disposição para perguntas!"

---

## Critérios da rubrica × slides

| Critério | Onde |
|---|---|
| 1. Problema e proposta | Slides 2 e 3 (problema, público, metas de sucesso e impacto) e 4 (por que regras, ML e LLM) |
| 2. Arquitetura | Slide 5 (celular × servidor, mapa interativo, fluxo de dados, papel do ML e do LLM, decisões) |
| 3. Demonstração | Slide 6 (ao vivo, com os prints do slide de reserva) |
| 4. Produção, automação e custos | Slide 7 (container, batch × online, CI, CD com aprovação, custo e construir × comprar) |
| 5. Monitoramento, drift e retreino | Slide 8 (alertas, Grafana, changelog, DAG e ausência de teste em produção) |
| 6. Avaliação e resultados | Slides 9 (metas), 10 (linha de base e análise de erro) e 11 (limitações) |
| 7. Respostas às perguntas | Lista abaixo, com uma pessoa responsável por área |
| 8. Comunicação e tempo | Divisão de ~2:50 por pessoa, total de 14:00 e ensaio cronometrado registrado |

## Perguntas prováveis

Cada área tem uma pessoa responsável: por padrão, quem apresenta os slides da área. Segurança fica com a Rafaella, que mostra a tela discreta e a saída rápida na demonstração. As respostas se apoiam no relatório final.

| Área | Pergunta | Base da resposta | Responde |
|---|---|---|---|
| Problema | Por que não deixar tudo com o LLM? | O alerta de 190 e os benefícios precisam ser previsíveis e auditáveis; regra dá 100% de sensibilidade nos casos de teste (seção 1) | Ana |
| Arquitetura | Por que DeepSeek, se o texto sai do país? | Decisão de 09/11: API oficial com o risco declarado e só casos fictícios. Atender usuárias reais exige rever essa escolha (seção 8) | Túlio |
| Arquitetura | Para que o LangGraph, se a função já funcionava? | Para a equipe aprender a ferramenta, com a equivalência medida: nenhuma diferença nos 30 casos só com a regra (seção 10) | Túlio |
| Avaliação | Por que a recusa conta como acerto? | Quando não há base na lei, encaminhar para a Defensoria e o Ligue 180 é o comportamento correto: é melhor que arriscar uma resposta errada sobre direitos (seção 4) | Vítor |
| Avaliação | O ganho do RAG na precisão é significativo? | Sim: 50,0% → 90,0%, McNemar p ≈ 0,004, e o ganho vem de o RAG recusar onde a versão sem RAG erra. Na fidelidade, a diferença também é grande: 47,9% → 13,3% (seção 4) | Vítor |
| Avaliação | Quais são os 3 erros com RAG? | of-007, of-010 e of-026; só 1 contradiz o gabarito. Um erro a mais deixaria a precisão em 86,7%, abaixo da meta (seção 4) | Vítor |
| Avaliação | Por que a fidelidade piorou de 3,9% para 13,3%? | O corretor mudou (Argon → Carbon); 15 das 18 afirmações são frases de encaminhamento e definições; não dá para separar os efeitos (seção 4) | Vítor |
| Avaliação | Por que não ajustaram o sistema depois da rodada? | O conjunto oficial é congelado; ajustar a ele invalidaria a medição (seção 4) | Vítor |
| Avaliação | O relatório fala em 7 metas; por que a apresentação mostra 6? | A usabilidade (SUS ≥ 70) também era meta, mas teve uma única resposta válida (nota 90), o que não basta para medir; por isso ficou fora da conta e aparece nas limitações (seção 4) | Vítor |
| Avaliação | SUS com 1 resposta vale? | Não como medida: é indicação. A coleta parou em 10/12 para não disputar o dia da versão final (seções 4 e 6) | Vítor |
| Avaliação | O 190 em 22 ms é real? | É simulação; nos celulares, ~0,4 s em 03/12. A simulação não pega o atraso de toque e de tela (seção 11) | Vítor |
| Produção | Quanto custa por mês? | ~R$ 12 por dia de Azure (~R$ 360 em 30 dias) e US$ 0,26 por mil perguntas de LLM (seção 7) | Léo |
| Produção | E se a publicação quebrar o site? | Teste de fumaça no CD; a volta é rodar o workflow com a tag anterior (seção 9) | Léo |
| Monitoramento | Como sabem se o modelo do DeepSeek mudou? | Workflow diário no changelog, que abre issue; a issue pede rodar o desenvolvimento (seção 9) | Léo |
| Monitoramento | Por que não fizeram canário ou A/B? | O B3 não tem slots, e não guardamos dados da usuária; a sombra dentro do container é trabalho futuro (seções 9 e 12) | Léo |
| Segurança | E se a pessoa agressora vir o app? | Disfarce, saída rápida e nenhum histórico; limites: disfarce público, histórico do Maps e área de transferência (seção 11) | Rafaella |
| Segurança | E pessoas surdas? | Ainda falta o canal por texto (achado 6), que exige confirmar um contato oficial (seção 11) | Rafaella |

## Antes de apresentar

- [ ] Conferir os números do slide 2 no Dossiê.
- [ ] Opcional: nos slides 9 e 10, indicar que a recusa conta como acerto ("27/30 · recusa = acerto · meta ≥ 90%" e "Precisão (recusa = acerto)").
- [x] Preencher os nomes da divisão e os responsáveis pelas perguntas (11/12; a equipe confirma os responsáveis).
- [x] Fazer o ensaio cronometrado (no máximo 15 minutos) e registrar o tempo (15 minutos, no limite; `Ensaio da demonstração.md`).
- [x] Ensaiar os passos da demonstração na URL publicada e o modo degradado na instância local (11/12, `Ensaio da demonstração.md`).
- [ ] No dia, fazer uma transcrição de aquecimento, preencher um perfil fictício e deixar a instância local sem a chave aberta.
- [ ] Testar os QR codes do slide 12 e o botão do mapa no computador da apresentação. O mapa foi atualizado para a versão final em 11/12: conferir que o site publicado já mostra "versão final, 11/12/2026" no topo do menu.
