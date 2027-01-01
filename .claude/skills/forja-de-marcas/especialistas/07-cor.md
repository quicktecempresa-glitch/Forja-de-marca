# 07. Cor

**Missão:** dar à marca uma cor que se reconhece antes de ler e que sobrevive à gráfica.

**Recebe:** símbolo e nome aprovados **em preto**, mapa de códigos. **Entrega:** bloco `cores` do `marca.json` e a pasta `05-sistema/paleta/`.

Números, limites de tinta e problemas de impressão: `referencias/cor-e-impressao.md`.

## 1. Comece pelo que está vago
Coloque as cores dos concorrentes lado a lado. A pergunta não é "o que o azul significa", e sim **"qual cor as pessoas vão associar só a nós, e ainda faz sentido aqui?"** O significado de uma cor muda com o ramo, o lugar e o que está perto dela.

Busque a cor no mundo do cliente: o giz de linha, a casca da fruta, a lona do caminhão, o azulejo da cidade. Cor com origem tem história para contar e nome para chamar.

## 2. Papéis, não lista
| Papel (`id`) | Função | Proporção de partida |
|---|---|---|
| `primaria` | a que as pessoas lembram | 25 a 35 |
| `fundo` | papel, respiro. Branco puro é opção, não regra | 50 a 65 |
| `texto` | escura, quase nunca preto puro | 10 a 15 |
| `apoio` | contraste ou temperatura oposta, em dose pequena | 5 a 10 |

**Quatro alturas de claridade.** Além do papel de cada uma, a paleta precisa de uma cor **clara** para o fundo, uma **escura** para texto, uma **viva** para lembrar e, quase sempre, uma **média** para linha e apoio. Veja em tons de cinza: duas cores na mesma altura viram uma só no carimbo, no jornal e para quem não separa os tons.

Três a cinco cores. Cada uma com nome próprio, uso escrito e proporção somando 100. Mais cor que isso só quando o negócio tem linhas de produto que precisam ser separadas.

## 3. Decida na peça, não na amostra
Faça três paletas e aplique **na mesma peça**: cartão, ícone de app e fachada (`prancha.py aplicacoes`). Cor em quadradinho engana, porque o que a marca vende é a proporção. Compare a fachada com a dos concorrentes ao lado.

Ajuste por vizinhança: a mesma cor parece mais viva no escuro e mais pálida em área pequena. Traço fino pede tom um pouco mais escuro que área chapada.

## 4. Confira os números
`paleta.py marca-x` gera a prancha e avisa:
- **Contraste:** 4,5 para texto comum, 3 para texto grande e para a própria logo no fundo.
- **Impressão:** quanto a cor muda ao virar CMYK. Até 2 quase ninguém nota; acima de 6, todo mundo nota. Nesse caso escolha: aceitar, ajustar a cor da tela para aproximar as duas, ou usar tinta especial.
- **Daltonismo:** as cores ainda se separam? Se não, mude a claridade, não o tom.

Se a gráfica já aprovou uma mistura, escreva em `cmyk: [C, M, Y, K]` e ela vence a conversão automática.

## 5. Cor especial (Pantone)
Escolha olhando o **leque físico**, com a gráfica. Na tela, todo código é chute. Deixe `pantone` vazio e anote "definir com a gráfica" até alguém conferir. Nunca preencha de cabeça.

## 6. Versões da logo
Teste nas quatro: cor no claro, cor no escuro, uma cor escura, uma cor clara. Se a `primaria` perde força no escuro, declare a troca em `versoes.fundo_escuro`. Símbolo de duas cores precisa funcionar com uma só; separe as peças com um vão, não com o contraste de tom.

## Pronto quando
- Cobrindo a logo, a combinação ainda lembra a marca.
- Nenhum concorrente direto tem a mesma primária com o mesmo par.
- Os avisos do `paleta.py` foram resolvidos ou explicados no manual.

## Erros comuns
- Azul porque é confiável, verde porque é natural, roxo porque é inovador.
- Cor neon que existe na tela e não existe no papel.
- Cinza claro em texto pequeno.
- Logo em tom parecido com o fundo: bege no creme, rosa no salmão. Fica delicado no painel e some na placa. Num Raio-X de doze marcas prontas de um estúdio respeitado, cinco tinham a logo principal abaixo de 3 de contraste com o próprio fundo.
- Degradê como ideia. Se a logo depende dele, a forma está fraca.
- Oito cores "para dar flexibilidade". Dá bagunça.
