# Questionário SUS

**Código da sessão:** ________ (S01, S02…). Não escreva seu nome.

Para cada frase, marque um número de 1 a 5:
**1 = Discordo totalmente** e **5 = Concordo totalmente**.
Responda pelo que achou do app hoje. Não há resposta certa.

| # | Frase | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|
| 1 | Eu acho que gostaria de usar esse sistema frequentemente. | ☐ | ☐ | ☐ | ☐ | ☐ |
| 2 | Eu achei esse sistema desnecessariamente complexo. | ☐ | ☐ | ☐ | ☐ | ☐ |
| 3 | Eu achei esse sistema fácil de usar. | ☐ | ☐ | ☐ | ☐ | ☐ |
| 4 | Eu achei que precisaria de ajuda de uma pessoa técnica para ser capaz de usar esse sistema. | ☐ | ☐ | ☐ | ☐ | ☐ |
| 5 | Eu achei que as várias funções desse sistema foram bem integradas. | ☐ | ☐ | ☐ | ☐ | ☐ |
| 6 | Eu acho que o sistema apresenta muita inconsistência. | ☐ | ☐ | ☐ | ☐ | ☐ |
| 7 | Eu imagino que a maioria das pessoas pode aprender a usar esse sistema rapidamente. | ☐ | ☐ | ☐ | ☐ | ☐ |
| 8 | Eu achei esse sistema muito pesado para usar. | ☐ | ☐ | ☐ | ☐ | ☐ |
| 9 | Eu me senti muito seguro usando o sistema. | ☐ | ☐ | ☐ | ☐ | ☐ |
| 10 | Eu precisei aprender muitas coisas antes que pudesse utilizar esse sistema. | ☐ | ☐ | ☐ | ☐ | ☐ |

---

## Fonte da tradução (para a equipe, não precisa imprimir)

As 10 frases são da "Escala de Usabilidade de Sistema — versão brasileira". O texto foi copiado da Tabela 1 (versão pré-final, a mesma aplicada no pré-teste do artigo) de:

> LOURENÇO, D. F.; CARMONA, E. V.; LOPES, M. H. B. M. Translation and Cross-Cultural Adaptation of the System Usability Scale to Brazilian Portuguese. *Aquichan*, v. 22, n. 2, e2228, 2022. DOI: [10.5294/aqui.2022.22.2.8](https://doi.org/10.5294/aqui.2022.22.2.8).

Observações:
- **Texto lido numa cópia.** A Tabela 1 foi lida numa cópia do artigo (distantreader.org). Antes de imprimir, confira o texto no artigo da revista.
- **Divergências no próprio artigo.** No item 1, o texto dos resultados não traz "Eu acho que". No item 7, traz "muito rapidamente". Aqui vale a Tabela 1.
- **Rótulos da escala.** O artigo só descreve a escala em inglês ("strongly disagree" = 1 e "strongly agree" = 5). "Discordo totalmente" e "Concordo totalmente" foram traduzidos pela equipe.
- **Item 9.** O artigo escreve "seguro", no masculino, e o texto foi mantido como está publicado.
- **Original:** BROOKE, J. SUS: a "quick and dirty" usability scale. In: JORDAN, P. W. et al. (ed.). *Usability Evaluation in Industry*. London: Taylor & Francis, 1996.

A nota é calculada por `scripts/calcular_sus.py`. Cada item ímpar vale (resposta − 1), cada item par vale (5 − resposta), e a soma é multiplicada por 2,5. A meta é média ≥ 70.
