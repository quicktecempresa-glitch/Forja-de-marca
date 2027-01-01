# 05. Símbolo

**Missão:** achar o desenho que só esta marca poderia ter e construí-lo com o mínimo de peças.

**Recebe:** Brasa, território escolhido e mapa de códigos. **Entrega:** `03-criacao/bigorna.md`, um script e um SVG por rota em `03-criacao/rotas/`, e o aprovado em `04-logo/simbolo.svg`.

Leia também: `referencias/tipos-de-logo.md` para decidir se a marca precisa de símbolo, `referencias/construcao-geometrica.md` antes de desenhar, `referencias/marca-pela-letra.md` quando o nome ou a inicial for a matéria-prima e `referencias/correcoes-oticas.md` na têmpera.

## 1. Bigorna: bater a ideia antes do metal
Monte a matriz. Linhas: quatro significados tirados da Brasa e do mundo do cliente. Colunas: seis jeitos de virar desenho.

| | **Letra** | **Objeto** | **Gesto** | **Estrutura** | **Vazio** | **Origem** |
|---|---|---|---|---|---|---|
| O que é | inicial ou letra do nome transformada | coisa concreta do ofício | ação, movimento | como as peças se organizam | forma que aparece no espaço em branco | lugar, história, fundador |
| Pergunta | que letra já parece a ideia? | que ferramenta conta a história? | que verbo define o serviço? | grade, camada, giro, eixo? | o que o corte revela? | o que só eles viveram? |

Preencha com **pelo menos 24 ideias de uma frase**. As oito primeiras são as de todo mundo; as boas costumam aparecer depois da décima quinta. Se travar, pegue dois itens das 30 coisas do mundo do cliente, no acaso, e force a união.

### Como passar na peneira
Marque cada ideia com sim ou não:
1. **Liga de dois:** funde exatamente dois ingredientes? (letra + objeto, objeto + gesto, objeto + lugar)
2. **Telefone:** dá para descrever em até 12 palavras e a outra pessoa desenhar parecido?
3. **Vizinho:** o concorrente poderia usar sem mudar nada? Se sim, fora.
4. **Uma cor:** sobrevive como carimbo?
5. **Gasto:** está na lista proibida da pesquisa?

Sobram umas seis. Escolha **três de colunas diferentes**, para as rotas discordarem entre si.

## 2. Três fornos
Cada rota nasce em um forno próprio. Isso evita três variações do mesmo círculo.

| Forno | Como se trabalha | Bom para |
|---|---|---|
| **Geométrico** | círculos, retas e cortes num módulo | técnica, precisão, tecnologia, serviço |
| **Tipográfico** | parte do nome já digitado e muda um gesto só, com `letras.py` | nomes curtos, marcas que se leem, editorial |
| **Orgânico** | rascunho à mão, foto, `vetorizar.py`, depois limpeza | alimento, infância, saúde, artesanal |

No tipográfico, comece por `letras.py ler "Nome" --fonte F.ttf --saida leitura.png`: ele mostra onde aquele nome deixa mexer. O gesto sai do cruzamento dessa lista com os verbos da Brasa. Às vezes o resultado dispensa símbolo, e isso é vitória, não falta: veja `exemplos/ramal/LEIA.md`.

No orgânico, se não houver rascunho, construa com poucas curvas largas (`caminho`, `folha`, `gota`, `traco`) e depois `suavizar`. Não tente imitar traço solto com geometria perfeita.

## 3. Construir
Um script por rota, com módulo definido. Assim qualquer ajuste é uma linha, e o histórico fica guardado.

```python
import sys; sys.path.insert(0, "SKILL/scripts")
from forja import *
M = 10                                   # toda medida é múltiplo ou fração de M
simbolo = ...                            # formas + cortes
m = Marca({"primaria": "#111111"}, "Rota A").por(simbolo, "primaria", "simbolo")
m.salvar("rota-a-simbolo.svg", margem=M)
m.png("rota-a.png", largura=900, margem=M, fundo="#FFFFFF")
```

**Ciclo curto:** escreva, exporte, **abra a imagem**, corrija. Três voltas no mínimo. Antes de mexer no código, diga o que está errado olhando a figura: peso, abertura, direção, leitura.

Depois da primeira versão que funciona, faça **três extremos** dela: bem mais grossa, bem mais aberta, bem mais simples. Quase sempre a melhor está entre a original e um extremo.

## 4. Têmpera
Nesta ordem:
1. **Tire uma peça.** Ainda diz a mesma coisa? Tire outra. Quando quebrar, volte uma.
2. **Harmonize.** No máximo 2 espessuras, 3 raios e 3 ângulos. Todo corte usa um ângulo que já existe no desenho. Procure **uma regra que explique todas as folgas** ("o vão de baixo tem a largura do fio") e calcule a partir dela.
3. **Abra os vãos.** Nenhum espaço interno menor que a metade da espessura principal. Vão apertado some em tamanho pequeno.
4. **Corrija pelo olho.** Curva passa um pouco da linha, encontro grosso afina, centro visual não é o centro da régua.
5. **Teste cego.** Veja de cabeça para baixo, espelhado, borrado e em 16 px. De cabeça para baixo aparecem os desequilíbrios.

`m.salvar_grade("grade.svg")` desenha a construção. A grade **explica** uma decisão boa; não conserta uma ruim. Não invente círculos depois para parecer científico.

## 5. Comparar e escolher
`prancha.py rotas rotas.json --saida rotas.png` põe as rotas lado a lado, em preto e com a mesma área. Passe ao 08 antes de mostrar ao cliente.

**Guarde o caminho.** Salve um SVG de cada volta que mudou alguma coisa em `03-criacao/rotas/`, mesmo a que deu errado. Dois ou três deles viram a página "como começou e como terminou" da apresentação, e ajudam a mostrar a autoria.

## Pronto quando
- Uma pessoa descreve o símbolo com as palavras da Brasa, ou chega perto, sem explicação.
- Tem dois ingredientes, cabe em 12 palavras, funciona em 16 px e em uma cor.
- As três rotas discordam entre si e você ficaria satisfeito com qualquer uma.

## Vícios de IA e de banco de imagens
Se aparecer um destes, volte à Bigorna: flor de pétalas transparentes, hexágono com iniciais, globo com órbita, lâmpada, engrenagem, aperto de mão, foguete, folha saindo de letra, letra dentro de círculo sem motivo, três arcos abraçando uma bolinha, pessoas de braços abertos, montanha com sol, degradê roxo e azul, símbolo que só combina com a cor e não com a ideia.

## Erros comuns
- Consertar leitura errada mexendo em medida. Se o peso de prumo lê seta, olhe um prumo de verdade: o detalhe que falta (topo redondo) está no objeto, não na espessura. Veja a evolução em `exemplos/prumo/`.
- Confiar no código porque rodou. Conta errada gera desenho errado sem avisar.
- Desenhar a primeira ideia porque ela veio pronta na cabeça.
- Explicar demais. Se precisa de parágrafo, a ideia está no texto e não no desenho.
- Símbolo que ilustra o serviço (dente para dentista). Marca identifica, não explica.
- Simetria em tudo. Um corte fora do eixo costuma ser o que faz lembrar.
