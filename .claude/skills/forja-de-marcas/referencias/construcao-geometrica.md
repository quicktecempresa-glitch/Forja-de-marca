# Construção geométrica com forja.py

Leia antes de desenhar. Aqui estão as ferramentas, dez receitas testadas (veja `receitas.png` nesta pasta) e o que fazer quando algo sai torto.

Sumário: 1. Convenções · 2. Ferramentas · 3. Receitas · 4. Letra como matéria-prima · 5. Curva livre · 6. Montar e salvar · 7. Quando algo sai torto

## 1. Convenções
- `M` é o módulo. Toda medida é múltiplo ou fração simples dele (`.5*M`, `1.35*M`). Mudou o módulo, o desenho inteiro acompanha.
- O eixo y **cresce para baixo**. Ângulo 0 aponta para a direita e cresce no sentido horário: -90 é para cima.
- Toda operação devolve uma forma nova. Nada é alterado no lugar.
- Desenhe em preto. Cor é assunto do especialista 07.

## 2. Ferramentas

| Formas | |
|---|---|
| `circulo(cx, cy, r)` `elipse(cx, cy, rx, ry)` | |
| `anel(cx, cy, r_externo, espessura)` | círculo vazado |
| `arco(cx, cy, r, inicio, fim, espessura, ponta="reta")` | faixa em arco, `r` no meio da faixa |
| `setor(cx, cy, r, inicio, fim)` | fatia |
| `retangulo(x, y, l, a, raio=0)` `capsula(x, y, l, a)` | raio único ou `(se, sd, id, ie)` |
| `poligono([(x, y), ...])` `poligono_regular(cx, cy, r, lados)` `estrela(...)` | |
| `superelipse(cx, cy, l, a, n=4)` | quadrado macio de ícone de app |
| `folha(x0, y0, x1, y1, curvatura)` `gota(cx, cy, r, altura)` `onda(...)` | formas orgânicas simples |
| `traco(pontos ou "d", espessura, ponta, junta)` | linha com espessura, já em contorno |
| `caminho("M... C... Z")` | curva livre em sintaxe de SVG |
| `texto("nome", "fonte.ttf", tamanho, espaco, otico=0.8)` | letras em curvas |

| Combinar | Ajustar |
|---|---|
| `a + b` soma | `.mover(dx, dy)` `.girar(graus, centro)` `.escalar(sx, sy)` |
| `a - b` recorta | `.espelhar("vertical" ou "horizontal", em=linha)` |
| `a & b` só onde os dois existem | `.inclinar(graus)` `.ajustar(altura=...)` `.centralizar(x, y)` |
| `a ^ b` tira a interseção | `.arredondar(raio, "externos" ou "internos")` |
| `unir([..])` `intersectar([..])` | `.deslocar(d)` engorda ou emagrece por igual |
| `repetir_radial(f, n, cx, cy)` `repetir_linear(f, n, dx, dy)` | `.suavizar(tolerancia)` redesenha com menos pontos |
| `por_cima(frente, fundo, folga, regiao)` abre o vão da sobreposição | `.sem_furos()` só a silhueta |

Medir: `.caixa` (x0, y0, x1, y1), `.largura`, `.altura`, `.centro`, `.centroide` (centro do peso), `.area`, `.nos` (pontos).

## 3. Receitas
São técnicas, não ideias prontas. Pegue a mecânica e leve para os seus dois ingredientes. Todas continuam do mesmo começo:

```python
import sys; sys.path.insert(0, "SKILL/scripts")
from forja import *
M = 10
```

### Encaixe: a parte de uma coisa é a parte da outra
O pingo do i é a chama; o corpo do i é a vela. Procure onde as duas figuras já coincidem.
```python
vela = retangulo(0, 6.2*M, 3.4*M, 8.8*M)
chama = gota(1.7*M, 3.6*M, 1.7*M, 3.6*M)
encaixe = vela + chama
```

### Vazio: o segundo ingrediente é o que foi cortado
Os arcos do aqueduto são o espaço interno do m. O corte precisa ter forma própria, não ser sobra.
```python
arcada = lambda x: circulo(x, 5.6*M, 2.1*M) + retangulo(x - 2.1*M, 5.6*M, 4.2*M, 8*M)
vazio = retangulo(0, 0, 13.2*M, 11*M) - arcada(3.9*M) - arcada(9.3*M)
```

### Trança: cada peça passa por cima uma vez
Divida o desenho em regiões, uma para cada cruzamento, e alterne quem está na frente. A linha que divide as regiões tem que ficar longe dos cruzamentos; senão aparece um degrau.
```python
a = anel(4*M, 4*M, 4*M, 1.6*M)
b = anel(7.4*M, 4*M, 4*M, 1.6*M)
em_cima, em_baixo = retangulo(0, 0, 13*M, 4*M), retangulo(0, 4*M, 13*M, 4*M)
_, b_cortado = por_cima(a, b, .4*M, regiao=em_cima)    # em cima, a passa na frente
_, a_cortado = por_cima(b, a, .4*M, regiao=em_baixo)   # embaixo, b passa na frente
tranca = a_cortado + b_cortado
```

### Giro: uma peça torta repetida em volta do centro
Peça simétrica dá flor parada. Peça cortada ao meio dá movimento. Deixe um respiro no centro.
```python
meia = folha(0, 0, 0, -6.4*M, .78) & retangulo(0, -7*M, 4*M, 7*M)
giro = repetir_radial(meia.mover(.35*M, -.5*M), 6, 0, 0)
```

### Linha única: espessura constante
Curvas com um ou dois raios, emendadas em retas. `A35 35 0 0 1 x y` é um arco de raio 35.
```python
linha = traco("M0 90 L0 40 A35 35 0 0 1 70 40 L70 65 A25 25 0 0 0 120 65 L120 0", 2.2*M, ponta="reta")
```

### Módulo: quartos de círculo e quadrados numa malha
Com essas duas peças saem letras, bichos e objetos, todos da mesma família. Bom também para o padrão da marca.
```python
def quarto(col, lin, canto, L=4*M):                    # canto onde fica o centro: se, sd, id, ie
    x, y = col*L, lin*L
    cx, cy = {"se": (x, y), "sd": (x+L, y), "id": (x+L, y+L), "ie": (x, y+L)}[canto]
    return circulo(cx, cy, L) & retangulo(x, y, L, L)
cheio = lambda col, lin, L=4*M: retangulo(col*L, lin*L, L, L)
letra_s = unir([quarto(0, 0, "id"), cheio(1, 0), quarto(0, 1, "sd"), quarto(1, 1, "ie"), cheio(0, 2), quarto(1, 2, "se")])
```

### Ritmo: faixas em progressão
Crescimento, som, horizonte. A conta faz as faixas fecharem exatas na altura.
```python
n, alto, folga, razao = 6, 12*M, .55*M, .78
h0 = (alto - folga*(n-1)) * (1-razao) / (1-razao**n)
y, faixas = 0, []
for i in range(n):
    faixas.append(retangulo(0, y, alto, h0 * razao**i))
    y += h0 * razao**i + folga
ritmo = circulo(alto/2, alto/2, alto/2) & unir(faixas)
```

### Corte: todos os cortes no mesmo ângulo
Pegue o ângulo que já existe (a diagonal do N) e use nas pontas. É o que faz a letra parecer desenhada.
```python
W, H, E = 12*M, 12*M, 3*M
desce = H / (W - 1.35*E)                               # inclinação da diagonal
diagonal = poligono([(0, 0), (1.35*E, 0), (W, H), (W - 1.35*E, H)])
n_cheio = retangulo(0, 0, E, H) + retangulo(W - E, 0, E, H) + diagonal
fora = poligono([(W - E, 0), (W + 1, 0), (W + 1, (E + 1)*desce)])
corte = n_cheio - fora - fora.girar(180, (W/2, H/2))
```

### Dobra: a fita vira e uma folga fina mostra onde
Serve para dar profundidade com uma cor só. A folga é a mesma em toda a marca.
```python
braco = poligono([(4.5*M, 5.75*M), (8.1*M, 5.75*M), (12.2*M, 0), (8.6*M, 0)])
dobra = retangulo(0, 0, 4*M, 12*M) + braco + braco.espelhar("horizontal", 6*M)
```

### Recipiente: letra vazada em caixa macia
Nasce pronta para ícone de app. Use quando a letra é boa o bastante para dispensar a caixa; caixa não salva letra fraca.
```python
caixa = superelipse(6*M, 6*M, 12*M, 12*M, 4.2)
fora_e, dentro_e = circulo(6*M, 6*M, 3.7*M), circulo(6*M, 6*M, 2.2*M)
travessa = retangulo(2.5*M, 5.45*M, 8*M, 1.35*M) & fora_e
boca = retangulo(6*M, 6.8*M, 5*M, 1.15*M)
recipiente = caixa - ((fora_e - dentro_e - boca) + travessa)
```

## 4. Letra como matéria-prima
Partir de uma letra boa economiza dias. Pegue a da fonte, corte e funda com o objeto.
```python
t = texto("prumo", "fontes/Archivo-700.ttf", 100, espaco=-6, otico=.8)
p, r, u, m, o = t.letras                               # uma Forma por letra
x0, y0, x1, y1 = u.caixa
u = u - poligono([(x1 - 22, y0 - 1), (x1 + 1, y0 - 1), (x1 + 1, y0 + 14)])   # corte no topo direito
nome = p + r + u + m + o
```
- `t.metricas` traz `altura_x`, `altura_maiuscula`, `linha_base`. Use para alinhar objeto e letra.
- Para saber a espessura da haste: `(p & retangulo(x0, meio, 999, 1)).largura`, medindo numa altura em que só a haste aparece.
- Unir duas letras: aproxime até a haste de uma ser a haste da outra, não até encostar.
- Alongar, continuar um traço, abrir travessa, trançar, texto em arco e selo já estão prontos em `letras.py`, com receitas em `marca-pela-letra.md`. Troque `from forja import *` por `from letras import *` e tudo daqui continua valendo.

## 5. Curva livre
Para forma orgânica, pense em **poucos pontos nos extremos** (topo, base, esquerda, direita) com alças horizontais ou verticais.
```python
seixo = caminho("M0 50 C0 20 22 0 52 0 C84 0 104 22 104 52 C104 80 84 96 54 96 C22 96 0 80 0 50 Z")
```
Veio de rascunho ou foto? `vetorizar.py tracar rascunho.jpg --papel --saida bruto.svg`, leia a geometria que ele sugere e **reconstrua** com as formas acima. O traçado automático é ponto de partida, não arte-final.

Depois confira: `vetorizar.py conferir rascunho.jpg refeita.svg --papel --saida diferenca.png`. Com `--papel`, ele procura o melhor encaixe e aceita o tremor da mão. Na folha, **vermelho** é o que o rascunho tem e o seu desenho não; **azul** é o contrário. Faixas finas que se alternam dos dois lados são tremor. Faixa de um lado só é erro de medida: mova, engrosse ou mude o raio, e rode de novo. Duas ou três voltas bastam.

## 6. Montar e salvar
```python
marca = Marca({"primaria": "#111111", "texto": "#111111"}, "Prumo")
marca.por(corte, "primaria", "simbolo")                # (forma, cor, grupo)
marca.salvar("simbolo.svg", margem=M)
marca.png("simbolo.png", largura=900, margem=M, fundo="#FFFFFF")
marca.salvar_grade("grade.svg", modulo=M)              # construção real

principal = assinatura(marca, nome, "horizontal", altura_simbolo=90, folga=26, cores={"texto": "#111111"})
principal.salvar("principal.svg", margem=M)
print(corte.nos, principal.caixa)
```
Símbolo de duas cores: um `marca.por` para cada parte, com folga entre elas, para funcionar em uma cor.

Padrão para fundo: `repetir_linear(repetir_linear(peca, 8, 2*M), 6, 0, 2*M)`.

## 7. Quando algo sai torto

| O que se vê | Causa comum | Conserto |
|---|---|---|
| farpa fina num encontro | bordas quase coincidentes | sobreponha as formas em 0,1 antes de somar, ou recorte a mais |
| linha branca entre peças da mesma cor | peças encostadas sem soma | some com `+` |
| dezenas de pontos | veio de traçado ou de muitos cortes | `.suavizar(.15)`; se persistir, reconstrua |
| canto arredondado estranho | raio maior que o lado | diminua, ou arredonde antes de cortar |
| curva com calombo | alça longa demais na curva livre | pontos nos extremos, alça perto de 55% do raio |
| parece fora do centro | centro da régua, não do olho | alinhe pelo `.centroide` e confira olhando |
| some em 16 px | vão estreito | abra o vão até meia espessura, ou faça `favicon` próprio |
