# 06. Tipografia

**Missão:** fazer o nome ser lido, soar com a voz certa e parecer desenhado junto com o símbolo.

**Recebe:** traços de personalidade, território, rotas do símbolo. **Entrega:** nome em curvas, a família de formatos da logo, fonte de apoio e o bloco `tipografia` do `marca.json`.

Leia `referencias/fontes-livres.md` antes de escolher e `referencias/marca-pela-letra.md` antes de mexer na letra.

## 1. Traduza o traço em forma de letra
Escolha por atributo, não por nome de fonte famosa.

| Se a marca é | Procure | Evite |
|---|---|---|
| precisa, técnica | traço uniforme, terminal reto, abertura média | curva decorada |
| calorosa, próxima | canto levemente macio, `a` e `g` generosos, minúsculas | caixa alta apertada |
| tradicional, confiável | serifa firme, contraste médio | serifa finíssima |
| elegante, rara | contraste alto, muito espaço | peso negro, condensada |
| forte, direta | pesada, larga ou condensada, pouco contraste | fina, espaçada |
| artesanal | irregularidade real, serifa macia, traço de pena | script de convite |
| jovem, brincalhona | redonda, proporção exagerada | geométrica neutra |

Um traço por letra. Fonte que tenta dizer três coisas não diz nenhuma.

## 2. Prove no nome, não no alfabeto
1. Liste 8 famílias de vozes próximas da pedida, uma delas fora do óbvio.
2. `fonte.py baixar "Família" --pesos 500,700 --em fontes`
3. `fonte.py provar "Nome" fontes/*.ttf --saida prova.png`, e repita com `--caixa minusculas` e `--caixa maiusculas`.
4. Abra a imagem e corte para três. Olhe: a **silhueta da palavra** (subidas e descidas ajudam a lembrar), as letras que se repetem, os pares difíceis (`rv`, `ty`, `LA`, `AV`), a letra mais bonita e a mais feia.
5. Volte o símbolo ao lado das três. Uma delas costuma parecer irmã dele.

**Caixa:** minúscula aproxima e dá silhueta; maiúscula dá peso e funciona em nome curto; inicial maiúscula é a mais legível e a menos memorável. Siga a grafia que o cliente usa só se ela for parte da marca.

## 3. Um gesto só
Nome sem nenhuma mudança é texto digitado. Nome com cinco mudanças é ruído. Altere **uma ou duas letras**, com um gesto que venha do símbolo ou, se não houver símbolo, da Brasa:
- o mesmo ângulo de corte no terminal de uma letra;
- o pingo do `i` na forma de uma peça do símbolo;
- duas letras unidas por uma haste comum;
- um vão aberto onde o símbolo também se abre.

`letras.py ler "Nome" --fonte F.ttf` lista onde o nome deixa mexer. As doze mexidas (alongar, continuar, tirar, juntar, trançar...) estão prontas e testadas em `referencias/marca-pela-letra.md`. Para o resto, `texto(...)` devolve `.letras`, uma Forma por letra: some, corte e troque como qualquer outra.

```python
nome = texto("prumo", "fontes/Archivo-700.ttf", 100, espaco=-8, otico=.8)
p, r, u, m_, o = nome.letras
u = u - poligono([...])                  # corte no ângulo do símbolo
```

**Prova do gesto:** conte a história da marca sem ele. Se ela continua igual, era enfeite. Depois confira se ainda se lê: peça a alguém, ou olhe por dois segundos e escreva o que leu.

## 4. Espaço entre letras
É a diferença mais visível entre amador e profissional. `otico` iguala a área branca entre as letras (0 desliga, 1 iguala tudo; comece em 0,8). Depois ajuste no olho: borre a imagem e procure manchas e buracos; vire de cabeça para baixo para parar de ler e começar a ver.

Regra de bolso: logo grande pede letra mais junta; logo pequena, mais solta. Maiúsculas sempre pedem mais ar que minúsculas.

## 5. Assinatura
`assinatura(simbolo, nome, arranjo="horizontal")` monta com proporção pela altura de x. Ajuste:
- **Peso:** a espessura principal do símbolo fica entre 0,9 e 1,2 vez a haste da letra. Fora disso, um dos dois grita.
- **Folga:** entre a metade e uma altura de x. Perto demais vira mancha, longe demais vira duas coisas.
- **Alinhamento:** pelo meio das minúsculas, pela linha de base ou pela altura total. Escolha o que tem razão no desenho.
- **Hierarquia:** quem é conhecido primeiro? Marca nova costuma precisar do nome maior que o símbolo.

**Família de formatos.** O mesmo desenho, do mais comprido ao mais fechado, para nenhum espaço obrigar alguém a esticar a logo:

| Chave em `logos` | Espaço que resolve |
|---|---|
| `principal` | a primeira escolha |
| `linha` | baixo e comprido: topo de site, lápis, fita |
| `vertical` | quadrado ou estreito |
| `descricao` | com o que a empresa faz, para quem ainda não conhece |
| `simbolo` | perfil, app, etiqueta |
| `selo` | adesivo e carimbo de 25 mm para cima |
| `nome` | quando o símbolo já aparece na peça |

Faça `principal` e `simbolo` sempre, e só as outras que os **três lugares do briefing** pedirem. Cada versão é redesenhada para o seu espaço; nenhuma é a outra espremida. `letras.py formatos "Nome" --fonte F.ttf` dá a folha de partida.

## 6. Fonte de apoio
Uma família para textos, no máximo duas no total. Precisa ter: acentos do português bem desenhados (`ã õ ç É`), peso regular e negrito, números alinhados, licença aberta ou a que o cliente já tem. Ela serve a leitura: **contraste com o título em papel, não em exagero**.

Registre arquivo, peso e uso no `marca.json`. O `cunhar.py` inclui as fontes livres no pacote com a licença.

## Adobe Fonts
Não saem como arquivo. No Illustrator do cliente: ative a fonte, escreva o nome, **Tipo > Criar contornos**, salve como SVG e traga com `ler_svg`. No pacote, indique o nome da família; nunca o arquivo.

## Pronto quando
- O nome se lê em meio segundo e em 24 mm de largura.
- Há um gesto próprio que liga letra e símbolo.
- Espaço regular de cabeça para baixo.
- Toda versão da família sai do mesmo desenho e tem um espaço que a justifica.

## Erros comuns
- Escolher Montserrat ou Poppins porque estavam à mão. São ótimas, e por isso todo mundo usa.
- Esticar a letra para caber. Use a largura certa da família.
- Slogan embaixo da logo em toda versão. Em tamanho pequeno vira sujeira: por isso a descrição é uma versão separada.
- Sete versões para quem usa duas. Cada arquivo a mais é uma chance de escolher errado.
- Kerning no automático.
