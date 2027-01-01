# A marca que nasce da letra

Muita marca boa não tem símbolo ao lado do nome: tem o nome, com **um gesto** que só ele poderia ter. O gesto volta na inicial, no selo e no padrão, e a marca inteira sai de uma letra mexida. Este guia mostra como achar o gesto, fazê-lo com exatidão e levá-lo para a família toda. Exemplo completo: `exemplos/ramal/LEIA.md`.

Sumário: 1. Quando começar pela letra · 2. O caminho · 3. Doze mexidas (veja `mexidas.png`) · 4. Letra por letra · 5. Monograma · 6. Família de formatos · 7. Quando a ferramenta recusa · 8. No Illustrator

## 1. Quando começar pela letra

| Comece pela letra | Comece pelo símbolo |
|---|---|
| nome curto, até 8 letras, ou nome de pessoa | nome comprido, ou que muda de idioma |
| a marca vive escrita: fachada, rótulo, capa, assinatura | a marca vive em quadradinho: app, avatar, botão |
| a Brasa é um **verbo** (sair, juntar, abrir, guardar) | a Brasa é uma **coisa** do ofício |
| o ramo inteiro usa iconezinho: o nome puro já é diferença | o ramo inteiro usa só nome |

Na dúvida, mande um dos três fornos por este caminho e compare as rotas.

**A regra que separa marca de enfeite:** tire o gesto e conte a história da marca. Se ela continua igual, o gesto era enfeite. Cauda bonita em marca de contabilidade é só uma cauda.

## 2. O caminho
1. **Nome cru.** Digite em preto, em 6 a 10 fontes, e em três caixas: `fonte.py provar`. Nada de efeito.
2. **Ler.** `letras.py ler "Nome" --fonte F.ttf --saida leitura.png` mostra onde aquele nome, naquela fonte, deixa mexer.
3. **Cruzar.** À esquerda, o que `ler` achou. À direita, os verbos da Brasa. O gesto mora onde os dois se encontram: "sair e voltar" com um R de perna livre virou uma trilha.
4. **Mexer.** Uma operação da seção 3. No máximo duas no nome inteiro.
5. **Uma medida.** Meça o traço que já existe (`medir_traco(letra)["e"]`) e tire dele todo vão, raio e comprimento novo. É o que faz o gesto parecer que sempre esteve ali.
6. **Família.** O mesmo gesto na inicial, no selo e no padrão (seção 6).
7. **Prova.** Nome a 80 px de largura, inicial a 16 px, uma cor. Mostre por dois segundos e escreva o que foi lido. Leu outra palavra? Volte ao passo 4.

## 3. Doze mexidas
Todas continuam deste começo. `SKILL` é a pasta da skill.

```python
import sys; sys.path.insert(0, "SKILL/scripts")
from letras import *                                     # traz junto tudo de forja.py
F = "SKILL/recursos/fontes/Archivo-700.ttf"
T = lambda t, **k: texto(t, F, 100, **k)
```

### Alongar: um braço ou uma haste cresce
Diz alcance, abrigo, altura, raiz. A serifa vai junto. Comece com metade do que parece certo.
```python
t = T("Tora").letras
falta = t[-1].caixa[2] - t[0].caixa[2]
alongada = unir([alongar(t[0], falta, "direita", "cima")] + t[1:])    # a barra do T cobre a palavra
```

### Continuar: o traço vira caminho, com a mesma largura
Diz percurso, rede, fio, ligação. O meio da linha passa pelos pontos. Vão mínimo: 0,8 da espessura. Para voltar em U, o raio é metade da distância entre as linhas.
```python
r = T("R")
e = medir_traco(r, corte=.3)["e"]
ida, volta = 1.35 * e, 3.2 * e
continuada = continuar(r, [(110, ida), (110, volta), (0, volta)], (volta - ida) / 2, corte=.3)
```

### Cauda: o traço afina e vira movimento
Diz mão, ritmo, delicadeza. Em letra de muito contraste, use `meio` entre .5 e .6. Em letra pesada, deixe a ponta com alguma largura (`fim`), senão parece rabisco.
```python
com_cauda = cauda(T("K"), (72, 20), meio=.7, fim=3)
```

### Tirar: some a peça que o olho completa
Diz leveza, o essencial. Travessa do A, braço do meio do E, pingo do i. Cubra com o dedo e peça para alguém ler.
```python
sem_travessa = unir(Texto([abrir_travessa(a, "tudo") if i == 1 else a for i, a in enumerate(T("LARGO").letras)], {}).letras)
```

### Abrir um vão: a peça se solta
Diz luz entrando, encaixe, precisão. Todos os vãos da marca com a mesma largura.
```python
vao_aberto = abrir_travessa(T("A"), "esquerda", vao=9)
```

### Cortar: uma linha só atravessa tudo
Diz virada, horizonte, antes e depois. Uma linha, um ângulo, e de preferência um ângulo que já existe em alguma letra do nome.
```python
n = unir(T("NORTE").letras)
x0, y0, x1, y1 = n.caixa
cortada = n - traco([(x0 - 5, y1 - 22), (x1 + 5, y0 + 22)], 6)
```

### Juntar: a haste serve às duas
Diz sociedade, família, casamento. As duas precisam continuar legíveis sozinhas.
```python
juntas = juntar_haste(T("H"), T("E"))
```

### Trançar: uma passa por cima, a outra por baixo
Diz vínculo, trama, contrato. Só vale **cruzamento de verdade**: o traço entra por um lado e sai pelo outro. Letra que apenas encosta vira recorte sem sentido.
```python
nota, a, b = encaixes(T("R"), T("B"), folga=4, dy=(30, 62))[0]        # a melhor posição; lista vazia: nenhuma serviu
trancadas = a + b
```

### Guardar: uma letra mora na outra
Diz cuidado, casa, proteção. A de dentro com pelo menos um terço da altura da de fora; menor que isso, some.
```python
c, s = T("C"), T("s")
cx, cy, raio = maior_vazio(c)
guardada = c + s.ajustar(altura=raio * 1.25).centralizar(cx, cy)
```

### Subir ou descer: a linha de base deixa de ser regra
Diz música, leveza, desobediência. Uma letra só, ou uma escada inteira. Duas letras soltas parecem defeito.
```python
p = T("pulo").letras
saltando = unir([l.mover(0, -20 if i == 1 else 0) for i, l in enumerate(p)])
```

### Trocar a peça solta: til, cedilha, acento, pingo
É a mexida mais nossa: poucas línguas têm til e cedilha, e quase ninguém usa. A peça vira o sinal da marca e continua cumprindo a função de acento.
```python
p, a, o = T("pão").letras
til, corpo = sorted(partes(a), key=lambda q: q.area)
asa = folha(0, 0, 46, -12, .5)                                        # no lugar do til, a folha
trocada = p + corpo + asa.centralizar(til.centro[0], til.centro[1] - 3) + o
```

### Encaixar numa forma: arco, círculo, selo
Diz origem, ofício, lugar. É uma **versão**, não a logo única: some em tamanho pequeno.
```python
no_selo = selo(alongar(T("h"), 26, "cima", "esquerda"), "CASA HERA", "CERÂMICA", F, ocupar=.7)
```

**A décima terceira, para evitar:** trocar uma letra por um desenho (o "o" vira xícara, laranja, olho). É o recurso mais gasto que existe. Só passa se a letra ainda se lê como letra e a forma for mesmo a da Brasa.

## 4. Letra por letra
O que cada uma oferece. Em *itálico*, o que já cansou.

| Letra | Onde mexer |
|---|---|
| **A** | travessa sai, abre, sobe, desce. Dois A seguidos viram ritmo. *A sem travessa como montanha, telhado ou seta* |
| **B** | bojos de tamanhos bem diferentes; haste separada dos bojos (confira se não lê 13) |
| **C** | a boca abraça a letra seguinte; a ponta de baixo segue como linha |
| **D** | haste e bojo separados; o bojo como porta, lua, prato |
| **E** | braço do meio curto, solto ou comprido. *Três riscos sem haste: lê menu de site* |
| **F** | o braço de cima cobre a palavra; no `f`, o gancho cresce |
| **G** | a entrada vira degrau, anzol, chave |
| **H** | travessa como ponte, prateleira, horizonte, nível; hastes de alturas diferentes |
| **I, i** | haste como pilar, vela, pessoa; pingo que muda de forma ou de lugar |
| **J, j** | gancho por baixo da palavra; pingo |
| **K** | perna e braço soltos da haste; a perna segue para fora |
| **L** | o pé passa por baixo da palavra; o vão em cima do pé recebe a vizinha |
| **M** | o vértice do meio toca o chão ou fica no ar; virado, é W. *M de montanha* |
| **m** | dois arcos: portas, pontes, cadernos de um livro. Separou os arcos, lê `nn` |
| **N, n** | a diagonal vira caminho; `n` é porta, arco, ponte |
| **O** | eixo inclinado, menor e suspenso, dois O como elos. *O com desenho dentro* |
| **P** | bojo aberto, haste que desce; o miolo recebe o segundo ingrediente (veja a Prumo) |
| **Q** | o rabo é peça livre: ângulo, comprimento, travessia |
| **R** | a mais generosa: a perna estica, curva, afina, vira caminho (veja a Ramal) |
| **S** | mexa só nas pontas ou corte ao meio. Desenhar um S do zero é o teste mais difícil que há |
| **T** | a barra cobre a palavra, vira mesa, teto, balança; haste partida em trechos iguais (costura, degrau, conta-gotas); serifa de um lado só |
| **U** | um lado mais alto; copo, vale. *Sorriso* |
| **V** | encaixa dentro de A, L, W. *V de visto* |
| **W** | hastes que se cruzam no meio; um lado sobe |
| **X** | os dois traços com larguras diferentes, trançados |
| **Y, y** | braços que seguram; a cauda do `y` volta por baixo |
| **Z** | pé comprido, diagonal solta. *Raio* |
| **~ ç ´ ·** | as peças mais livres do português |
| **&** | o único lugar em que floreio cai bem em nome sério |

Pares que já vêm prontos: `AV` e `LY` encaixam, `OO` e `CO` formam elos, `TT` e `ff` dividem a barra, `HE` e `ND` dividem a haste, `RA` e `KA` trançam.

## 5. Monograma
`letras.py monograma RB --fontes fontes/*.ttf --saida estudo.png --em estudos` tenta 14 arranjos por fonte e mostra, numerados, os que servem para aquelas letras. São pontos de partida: escolha um código, abra o SVG e refine.

| Arranjo | Escolha quando | Cuidado |
|---|---|---|
| haste comum, costas com costas | sócios, casal, duas marcas que viraram uma | costas com costas inverte uma letra: teste a leitura |
| trançadas | vínculo, trama, ofício | pede traço de largura parecida |
| degrau, haste longa | moda, arquitetura, editorial | ocupa quadro alto |
| uma na outra | uma parte cuida da outra | a ordem de leitura é de fora para dentro |
| pilha | lombada, etiqueta, placa estreita | letras de larguras muito diferentes pedem ajuste |
| corte comum | movimento, tecnologia | some em 16 px se o corte for fino |
| no círculo, na cápsula, em negativo | avatar, carimbo, lacre | a moldura não salva letra fraca: tire-a e veja se ainda vale |
| minúsculas | proximidade, criança, casa | perde peso em fachada |
| centro maior, triângulo | três iniciais de família ou escritório | no centro maior, a letra do meio é lida primeiro |

**Como escolher, nesta ordem:**
1. Mostre sem contexto e pergunte que letras são. Ordem trocada ou letra errada: fora.
2. Veja em 16 px e bordado de 12 mm.
3. Iniciais de marca famosa (LV, CC, GG, YSL, HP, LG, VW) pedem outro arranjo que não o trançado, e busca de semelhança antes de mostrar.
4. O gesto do monograma tem que ser o mesmo do nome. Dois gestos, duas marcas.

**Refinar o trançado.** Amplie os cruzamentos. Onde o vão corre rente à borda de uma letra sobra um degrauzinho; onde um traço corta outro de raspão sobra uma farpa. A busca evita os dois, mas nem sempre há posição limpa. Mova a letra 2 ou 3 unidades, até a borda coincidir com a do vão ou o corte entrar de vez.

## 6. Família de formatos
Do mais comprido ao mais fechado. `letras.py formatos "Nome" --fonte F.ttf --apoio "o que faz" --saida formatos.png` dá a folha de partida.

| Versão | Onde vive | Como nasce |
|---|---|---|
| `principal` | tudo que couber | o nome com o gesto |
| `linha` | topo do site, lápis, fita | gesto contido na altura da letra |
| `vertical` | etiqueta, placa em pé | duas linhas: `linhas([...], F, "bloco")`, procurando haste sobre haste |
| `descricao` | placa, cartão, anúncio de marca nova | o texto de apoio entra num vão que **já existe** no desenho, e não solto embaixo |
| `simbolo` | avatar, app, botão | a letra mexida sozinha, ou o monograma |
| `selo` | adesivo, carimbo, tampa | `selo(simbolo, em_cima, em_baixo, F)` |

Duas ou três dessas bastam para o dono do negócio pequeno. Faça a que ele vai usar, não a lista inteira.

**Tamanho do selo.** A letra do anel tem cerca de 6% do diâmetro. Para 1,5 mm de letra impressa, o selo precisa de 25 mm. Bordado, a letra pede 7,5 mm, e o selo teria de medir 120 mm: no boné e no peito da camisa, use o símbolo.

## 7. Quando a ferramenta recusa
Ela para quando o resultado sairia ruim. A mensagem diz o motivo.

| Recusa | O que fazer |
|---|---|
| "sem ponta livre" | aquele traço termina preso em outro (N, perna curva de certos R). Tente outra ponta (`"cima"`, `"direita"`), outra letra ou outra fonte |
| "curto demais para receber uma emenda" | aumente `corte`, ou escolha fonte de perna mais longa |
| "não serve nesta fonte" no monograma | o arranjo pede um traço que a letra não tem. Prove em fonte com e sem serifa antes de desistir |
| a cauda engorda ou dobra | baixe `meio`; aumente a distância de `ate`; mude `chegada` |

Recusou em três fontes diferentes? O gesto não é daquela letra. Troque a letra, ou desenhe por cima com `pincel` ou no Illustrator.

## 8. No Illustrator
Guarde sempre uma cópia da palavra viva antes de **Tipo > Criar contornos**.

| Mexida | Caminho |
|---|---|
| alongar | Seleção direta (A) nos pontos da ponta, arrastar com Shift |
| continuar | caneta com traço da mesma espessura sobre a perna; cantos com marcador de raio; **Contorno do traçado**; Pathfinder > Unir |
| cauda | ferramenta Largura (Shift+W) sobre o traço, depois contorno e união |
| tirar, abrir vão, cortar | **Deslocar caminho** na peça da frente e Pathfinder > Menos frente |
| trançar | Objeto > **Entrelaçar** para achar quem passa na frente; no final, refaça o vão com Deslocar caminho, para funcionar em uma cor |
| alternativas da fonte | Janela > Tipo > **Glifos**: muita fonte já traz R de perna longa e & diferente |
| arco, selo | ferramenta Tipo no caminho |
