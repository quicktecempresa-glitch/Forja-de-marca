# Correções óticas

A régua acerta a medida; o olho lê outra coisa. Estas correções são o que separa um desenho construído de um desenho terminado. Aplique na Têmpera, sempre comparando antes e depois.

| Ilusão | O que acontece | Correção de partida |
|---|---|---|
| **Redondo parece menor** | círculo da mesma altura do quadrado parece encolhido | aumente 2 a 4% (passa da linha em cima e embaixo) |
| **Ponta parece mais curta** | triângulo e ápice do A parecem baixos | passe da linha 3 a 5%, mais quanto mais aguda |
| **Horizontal parece mais grossa** | travessa igual à haste pesa mais | afine a horizontal 5 a 12% |
| **Encontro escurece** | onde duas hastes se juntam forma mancha | afine as hastes perto do encontro, ou abra um corte pequeno |
| **Centro parece baixo** | o meio exato parece cair | suba 1 a 3% |
| **Triângulo no círculo** | o botão de tocar parece torto | alinhe pelo `.centroide`, não pela caixa |
| **Reta que vira curva** | a emenda mostra um tranco | comece a curva antes e com raio crescente; em caixas use `superelipse` |
| **Claro parece maior** | logo branca no preto engorda | emagreça 1 a 2% no negativo: `.deslocar(-0.1)` |
| **Inclinado cai** | forma em itálico parece tombar | centralize pela base e mova 1 a 2% para trás |
| **Espaço entre letras** | distância igual parece desigual | iguale a área, não a distância: `otico=0.8` |

## Como aplicar no forja.py
```python
import sys; sys.path.insert(0, "SKILL/scripts")
from forja import *
H = 100                                                     # altura de referência
bola = circulo(0, 0, H/2).escalar(1.03)                     # passa 1,5 em cima e embaixo
quadro = retangulo(70, -H/2, H, H)
travessa = retangulo(0, 0, 60, 20*.92)                      # 8% mais fina que a haste de 20
tri = poligono([(0, 0), (40, 23), (0, 46)])
cx, cy = tri.centroide
tocar = circulo(0, 0, 50) - tri.mover(-cx, -cy)             # centro do peso no centro do círculo
```

`Marca.svg(lado=..., otico=True)` centraliza o símbolo num quadro pelo centro do peso. Os ícones do pacote já fazem isso.

## Procedimento
1. Exporte em 900 px e em 32 px, lado a lado.
2. Borre a grande até perder o detalhe. Manchas escuras são encontros pesados; buracos claros são vãos grandes demais.
3. Vire de cabeça para baixo e espelhe. O que incomodar nessas posições estava errado antes.
4. Corrija **uma coisa por vez** e compare. Passou do ponto? Use metade.

A correção certa não se percebe. Se alguém nota que o círculo está maior, foi demais.
