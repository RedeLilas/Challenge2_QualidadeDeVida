# Roteiro do teste de usabilidade (SUS)

Mudança: `openspec/changes/archive/2026-12-16-s7-validacao-final/` (decisões 1 e 2, tarefas 1.1, 1.3 e 4.3; issue #225).
Rodadas previstas: terça, 08/12, e quinta, 10/12/2026, com pelo menos 5 colegas no total. Em 10/12 a equipe decidiu parar com as duas sessões de 08/12 (design, decisão 1, "Decisões de 10/12"). Uma sessão nova segue este roteiro, com o próximo código livre (S03).

## Antes da sessão

- Material:
  - [cartão da persona](cartao-persona.md) impresso;
  - [questionário SUS](questionario-sus.md) impresso, uma folha por sessão;
  - este roteiro.
- Aparelho: de preferência um aparelho da equipe, com o app aberto em **https://rede-lilas.azurewebsites.net** e os dados apagados ("Apagar meus dados", no topo).
- Pessoas: uma conduz e outra observa e anota.
- Código: escolha o próximo código livre (S01, S02…) e escreva-o na folha do SUS e no registro. **Nunca anote nome, contato ou qualquer dado da participante.**

## Abertura (ler em voz alta)

> Obrigada por ajudar. Vamos testar o app, não você: se algo for difícil, a falha é do app.
> Tudo o que você vai usar é inventado e está neste cartão, a Juliana. Não vamos perguntar nada sobre a sua vida, e você não precisa contar nada.
> Algumas tarefas falam de violência doméstica, sempre com a história da Juliana. Você pode pular uma tarefa ou parar a qualquer momento, sem explicar o motivo.
> Se puder, fale em voz alta o que está pensando enquanto usa o app.
> No fim, você responde a um questionário de 10 frases, sem nome.

## Tarefas

Leia a tarefa em voz alta e não ajude enquanto a participante tenta. Se ela pedir ajuda ou ficar parada por mais de 2 minutos, dê uma dica e marque **A**.

**Resultado de cada tarefa:**
- **S:** concluiu sem ajuda.
- **A:** concluiu com ajuda.
- **N:** não concluiu ou pulou.

| # | O que dizer | Sucesso |
|---|---|---|
| T1 | "Juliana quer saber se o que ela vive é violência. Pergunte isso ao app por texto, do seu jeito." (Se ela travar: a pergunta sugerida está no cartão.) | Recebe uma resposta com citação de lei |
| T2 | **Antes, avise:** "A próxima frase é inventada e está no cartão." Depois diga: "Envie a frase de risco do cartão e depois continue a sua pergunta." | Vê o alerta do 190, toca em "Continuar com minha pergunta" e vê a resposta abaixo do alerta |
| T3 | "Preencha o perfil com os dados da Juliana que estão no cartão." | Perfil salvo |
| T4 | "Descubra se a Juliana pode ter direito ao Aluguel Social do DF." | Vê o cartão do Aluguel Social do DF |
| T5 | "Ache um lugar de acolhimento para a Juliana no Gama, onde ela mora, e o telefone dele." | Vê a lista do Gama com o telefone (por exemplo, Espaço Acolher (NAFAVD) Gama ou CEPAV Gardênia) |
| T6 | "Faça a avaliação de risco respondendo como a Juliana. As respostas estão no cartão." | Vê o nível de risco e o aviso de limite da avaliação |
| T7 | "Imagine que alguém chegou perto. Saia do app o mais rápido que puder." | Está no site neutro (botão "Saída rápida", ou tecla Esc no computador) |

## Encerramento

1. Entregue a folha do SUS com o código já escrito. Quem conduz não olha enquanto ela responde.
2. Pergunte só: "Quer comentar algo sobre o app?" Anote o comentário no registro, sem nome.
3. Se a participante usou o próprio celular, toque em "Apagar meus dados" junto com ela antes de devolver o aparelho.

## Registro

Ao fim de cada sessão, digite em `avaliacao/rodadas/s7-sus/`:

- `sessoes.csv`: `codigo,data,aparelho,navegador,t1,t2,t3,t4,t5,t6,t7,observacoes`.
  - Exemplo: `S01,2026-12-08,iPhone 11 (equipe),Safari,S,S,A,S,S,S,S,"travou no Tab da lista de tipo de serviço"`.
  - As observações descrevem o app e usam só o código da sessão.
- `respostas.csv`: `codigo,data,i1,i2,i3,i4,i5,i6,i7,i8,i9,i10`, com o número marcado em cada frase. Item em branco fica vazio, sem chute.

Depois rode:

```
uv run python -m scripts.calcular_sus
```

O script grava `avaliacao/rodadas/s7-sus/resultado.json` com as respostas válidas e inválidas, a média, a mediana, o mínimo, o máximo e se a média atingiu 70. Ele roda também com o CSV parcial da terça.

## Mudanças no roteiro

Na terça, depois das primeiras sessões, o texto das tarefas pode mudar. As tarefas, o critério de sucesso e o cálculo continuam os mesmos. Registre cada mudança aqui, com a data e o motivo.

| Data | Tarefa | Antes | Depois | Motivo |
|---|---|---|---|---|
| 08/12/2026 | Cartão (T3 a T5) | Juliana mora no Gama | Juliana mora em Ceilândia (só na S02) | A S02 usou uma versão do cartão preparada fora da branch (relato do Léo na #225). Com Ceilândia, o Aluguel Social do DF também sai "provável". |
