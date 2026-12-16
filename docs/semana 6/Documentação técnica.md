# Rede Lilás: aplicação funcional de ponta a ponta

**Challenge 2, Semana 6.** Equipe: Ana Beatriz, Léo Alec, Rafaella Borges, Túlio Celeri e Vítor Gonçalves.

A Rede Lilás orienta mulheres em situação ou risco de violência doméstica no Distrito Federal. Ela responde dúvidas sobre direitos com a lei citada, avalia o risco e mostra benefícios e serviços de atendimento.

- **Aplicação no ar:** https://rede-lilas.azurewebsites.net
- **Código:** https://github.com/RedeLilas/Challenge2_QualidadeDeVida/tree/develop
- **Vídeo da jornada completa (2 min 17 s):** `demonstracao/demonstracao.mp4`

Use só casos fictícios ao testar: o texto das perguntas vai para a API do DeepSeek.

## 1. Componentes obrigatórios

| Componente | Como foi feito | Onde está | No vídeo |
|---|---|---|---|
| Interface | Aplicativo web instalável (PWA), feito para o celular | `web/` | Todos os passos |
| Pipeline RAG | Busca os 5 trechos mais parecidos, gera a resposta e confere se cada artigo citado estava entre eles. Se não estava, recusa | `app/rag/` | Passo 3 |
| Banco vetorial | Índice próprio em memória, com 578 trechos de 18 normas | `app/rag/indice.py`, `dados/leis/` | Passo 3 |
| Integração com LLM | DeepSeek, pela API compatível com a da OpenAI | `app/llm.py` | Passos 3 e 6 |
| Workflow multiagente multimodal | Um orquestrador e quatro agentes, com entrada por texto e por áudio | `app/orquestrador.py`, `app/transcricao.py` | Passos 2 a 6 |
| Logs de monitoramento | Rota, status, duração, tipo de erro e agente escolhido | `app/logs.py` | Painel à direita |
| Tratamento de erros | Orientação pronta quando o LLM cai; aviso quando falta internet ou o áudio é inválido | `app/main.py`, `web/app.js` | Passos 8 e 9 |

**Sobre o banco vetorial:** avaliamos o Chroma e ficamos com um índice próprio. Com 578 trechos, a busca na memória leva milissegundos e dispensa um serviço separado. O índice guarda os vetores e o tema de cada trecho, filtra por tema e pode ser salvo em arquivo. No deploy, ele já vem pronto na imagem.

**Sobre os logs:** eles nunca registram o texto, o áudio ou o perfil da usuária. No Azure, o armazenamento dos logs fica desligado, pelo mesmo motivo. Eles aparecem ao rodar a aplicação localmente, como no vídeo.

## 2. Arquitetura

![Arquitetura da Rede Lilás](arquitetura.svg)

1. A usuária escreve ou grava a pergunta. O áudio vira texto no próprio servidor, e ela confere antes de enviar.
2. O celular verifica se há perigo imediato. Se houver, mostra o botão do 190 na hora e só envia o texto se ela tocar em "Continuar com minha pergunta". O servidor repete a verificação.
3. O orquestrador escolhe o agente por palavras-chave. Se a regra não decide, o LLM classifica a pergunta.
4. Os agentes jurídico e de explicação de benefícios respondem no servidor, com RAG. Os de elegibilidade a benefícios, triagem e rede respondem no celular, sem enviar o perfil.

## 3. Stack tecnológica

| Camada | Tecnologia |
|---|---|
| Interface | HTML, CSS e JavaScript, sem framework; service worker para abrir sem internet |
| Servidor | Python 3.12 ou mais novo, FastAPI e Uvicorn |
| LLM | `deepseek-flash`, sem raciocínio; nos testes locais, `qwen2.5:7b-instruct` no Ollama |
| Embeddings | `intfloat/multilingual-e5-base`, no próprio servidor |
| Busca vetorial | NumPy, com similaridade de cosseno |
| Transcrição | Whisper `small` (faster-whisper), na CPU |
| Implantação | Docker, Azure Container Registry e Azure App Service (plano B3) |
| Testes | pytest, QuickJS e Playwright, com GitHub Actions em cada PR |

## 4. Como executar

Requisitos: Python 3.12 ou mais novo, [uv](https://docs.astral.sh/uv/) e uma chave do DeepSeek ou o [Ollama](https://ollama.com).

```bash
git clone -b develop https://github.com/RedeLilas/Challenge2_QualidadeDeVida.git
cd Challenge2_QualidadeDeVida
uv sync
cp .env.example .env          # preencha o LLM; o arquivo explica as duas opções
uv run --env-file .env uvicorn app.main:app --no-access-log
```

Abra http://localhost:8000. Na primeira vez, os modelos são baixados (cerca de 1,6 GB).

Com Docker, os modelos já ficam na imagem:

```bash
docker build -t rede-lilas .
docker run --rm -p 8000:8000 --env-file .env rede-lilas
```

## 5. Como implantar

A aplicação roda em um único container no Azure App Service. Para publicar uma versão nova:

```bash
TAG=$(git rev-parse --short HEAD)
docker build -t redelilas.azurecr.io/rede-lilas:$TAG .
az acr login --name redelilas
docker push redelilas.azurecr.io/rede-lilas:$TAG
az webapp config container set -g rede-lilas -n rede-lilas \
  --container-image-name redelilas.azurecr.io/rede-lilas:$TAG
```

A chave do LLM entra só como configuração do site, nunca na imagem. O passo a passo para criar o site do zero está no `README.md`, em "Publicar no Azure".

## 6. Demonstração

O vídeo mostra a aplicação rodando numa máquina da equipe, com o mesmo código publicado no site. À direita aparecem os logs reais do servidor. O áudio é voz sintética, e o perfil fictício foi preenchido antes da gravação.

| 1. Interface | 2. Pergunta por áudio | 3. Resposta com a lei citada |
|:---:|:---:|:---:|
| ![Tela inicial](demonstracao/imagens/1-interface.png) | ![Pergunta transcrita na caixa de texto](demonstracao/imagens/2-audio-transcrito.png) | ![Resposta sobre medida protetiva](demonstracao/imagens/3-resposta-juridica.png) |

| 4. Agente de benefícios | 5. Agente da rede | 6. Agente de triagem |
|:---:|:---:|:---:|
| ![Bolsa Família provável](demonstracao/imagens/4-beneficios.png) | ![CRAS de Ceilândia](demonstracao/imagens/5-rede.png) | ![Convite para a avaliação de risco](demonstracao/imagens/6-triagem.png) |

| 7. Perigo imediato | 8. LLM fora do ar | 9. Sem internet |
|:---:|:---:|:---:|
| ![Alerta com o botão do 190](demonstracao/imagens/7-alerta-190.png) | ![Orientação pronta](demonstracao/imagens/8-llm-fora-do-ar.png) | ![Aviso de falta de internet](demonstracao/imagens/9-sem-internet.png) |

### Evidência da integração

Estes são os logs de uma única pergunta por áudio (passos 2 e 3). Ela passou pela transcrição, pelo orquestrador, pelo agente jurídico e pelo LLM:

```text
15:39:23,167 INFO rede_lilas.http POST /transcrever 200 1215ms
15:39:28,037 INFO rede_lilas.orquestrador roteamento decidido_por=regra agente=juridico
15:39:28,981 INFO httpx2 HTTP Request: POST https://api.deepseek.com/chat/completions "HTTP/1.1 200 OK"
15:39:30,116 INFO rede_lilas.http POST /orquestrar 200 2086ms
```

A resposta voltou com os artigos conferidos. O arquivo `demonstracao/integracao.json` tem cada pedido e cada resposta, e `demonstracao/logs-do-servidor.txt` tem os logs do percurso. No passo 7 não há nenhum pedido, porque o alerta de 190 aparece sem enviar o texto.

Para gravar de novo, use `demonstracao/gravar_demonstracao.py`.

### O que veio de cada entrega

| Semana | Entrega | Onde aparece na aplicação |
|---|---|---|
| 1 | Problema, riscos e métricas | Regras de segurança: alerta de 190, saída rápida e conversa sem histórico |
| 2 | Primeiro RAG | Resposta jurídica com as citações conferidas e recusa sem fundamento (passo 3) |
| 3 | Comparação LLM x RAG | Base legal ampliada (passo 3); regras de benefícios e triagem (passos 4 e 6) |
| 4 | Sistema multiagente | Orquestrador e agentes (passos 3 a 6) |
| 5 | Multimodalidade | Pergunta por áudio (passo 2) e site publicado |
| 6 | Integração | Jornada completa, medições e versão final no ar |

## 7. Resultados e limitações

| Medida | Meta | Resultado |
|---|---|---|
| Tempo até o alerta de 190 | até 2 s | cerca de 0,4 s (valor aproximado) |
| Tempo de resposta (p95) | até 10 s | 4,31 s, em 50 perguntas no site publicado (01/12, antes da versão final) |
| Elegibilidade a benefícios | 90% | 80 de 80 casos fictícios, após uma correção (79 de 80 antes) |
| Precisão das respostas jurídicas | 90% | **53,3% (16 de 30), abaixo da meta** |

- A precisão jurídica foi medida na Semana 3. Melhorar a busca dos artigos e medir de novo está previsto para a Semana 7.
- Quando o LLM está fora do ar, o aplicativo mostra uma orientação pronta, mais genérica, e não avisa que a resposta completa falhou (passo 8).
- Não houve teste com usuárias reais. Todos os casos são fictícios.
