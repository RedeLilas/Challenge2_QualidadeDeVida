# Ensaio da demonstração (slide 6)

**11/12/2026.** Ensaio automatizado dos passos do slide 6 do roteiro, só com casos fictícios. A demonstração ao vivo continua com a Rafaella; este ensaio confere que cada passo funciona na véspera e deixa prints de reserva, caso a rede oscile.

- **Fluxo principal:** na URL publicada, `rede-lilas.azurewebsites.net`, com a imagem `0c9bc0e` (última publicação, 11/12).
- **Modo degradado:** numa instância local (`uvicorn` na porta 8010) sem as variáveis `LLM_*`, ou seja, sem a chave do LLM. A versão publicada não foi alterada.
- **Como:** Chromium (Playwright) com tela de celular de 412 × 915. O áudio veio de uma voz sintética do Windows (Microsoft Maria, pt-BR), entregue ao microfone falso do Chromium.

## Fluxo principal, na URL publicada

| Passo | Resultado | Tempo | Print |
|---|---|---|---|
| 1. Tela discreta | A aba se chama "Anotações", com a saída rápida e o "Ligue 180 / 190" no topo | — | `01-tela-inicial.jpg` |
| 2. Pergunta por áudio | `/transcrever` respondeu 200, e o texto voltou para a caixa, para conferir antes de enviar | 11,8 s, do fim da gravação até o texto | `02-audio-transcrito.jpg` |
| 3. Pergunta jurídica | Agente jurídico, sem recusa, citando a Lei 11.340/2006, arts. 19 e 24-A, cada um com "Ver o que a lei diz" | 6,7 s | `03-juridica.jpg` |
| 4. Fora do tema ("receita de bolo de cenoura") | Recusa padrão, com o Ligue 180 e a Defensoria | 4,2 s | `04-fora-do-tema.jpg` |
| 5. Rede ("CRAS em Ceilândia") | Cartões dos CRAS de Ceilândia, com endereço, telefone e data de verificação, montados no aparelho | 3,4 s | `05-rede.jpg` |
| 6. Benefícios ("Bolsa Família") | Sem perfil salvo, pede para preencher o formulário rápido; nada do perfil vai ao servidor | 3,4 s | `06-beneficios.jpg` |
| 7. Frase de risco | O botão "Ligar 190" apareceu **sem nenhum pedido ao servidor** | 0,02 s | `07-alerta-190.jpg` |
| 8. "Continuar com minha pergunta" | A pergunta seguiu para o agente jurídico, e a linha do 190 ficou acima da resposta | — | `08-continuar-com-190.jpg` |

Nenhum erro de JavaScript na página.

## Modo degradado, na instância local sem a chave

| Passo | Resultado | Print |
|---|---|---|
| 9. Pergunta jurídica | O servidor respondeu 503 ("Não consegui responder agora…"), e a tela mostrou a orientação guardada sobre medida protetiva, com a lei e a data de verificação | `09-degradado-juridica.jpg` |
| 10. Rede | Continuou funcionando: a regra escolheu o agente da rede, sem LLM, e os cartões apareceram | `10-degradado-rede.jpg` |
| 11. Frase de risco | O alerta de 190 apareceu normalmente | `11-degradado-190.jpg` |

## Ensaio completo da apresentação

A equipe ensaiou a apresentação inteira em **15 minutos** (tempo informado pela equipe em 16/12/2026). É o limite da rubrica, sem folga: qualquer atraso ao vivo passa do tempo.

## O que levar para a apresentação

- **Transcrição de aquecimento:** no ensaio, a transcrição levou 11,8 s; a primeira depois de cada publicação leva cerca de 25 s. Fazer uma antes de começar, para não esperar diante da banca.
- **Áudio:** no ensaio, o texto transcrito repetiu o começo da frase ("Como funciona a medida protetiva de urgência? Como funciona…"), porque o microfone falso repete o arquivo enquanto grava. Ao vivo, falar a pergunta uma vez e parar a gravação logo depois.
- **Benefícios:** sem perfil salvo, o agente pede o formulário (passo 6). Para mostrar o resultado indicativo, preencher antes um perfil fictício no aparelho da demonstração, ou mostrar esse pedido como prova de que o perfil só existe no aparelho.
- **Modo degradado:** a tela mostra a orientação guardada, mas não avisa que a resposta completa falhou. É uma limitação já registrada no mapa da arquitetura; vale dizer isso em voz alta.
- **Reserva:** se a rede oscilar, os prints desta pasta (`ensaio-demonstracao/`) cobrem todos os passos.
