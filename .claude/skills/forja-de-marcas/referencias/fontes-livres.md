# Fontes livres por voz

Todas estão no Google Fonts, com licença aberta, e foram conferidas pelo `fonte.py`. Servem para logo, site, impressão e podem ir no pacote. A lista é ponto de partida: prove sempre no nome da marca.

```bash
python SKILL/scripts/fonte.py pesos "Bricolage Grotesque"
python SKILL/scripts/fonte.py baixar "Bricolage Grotesque" --pesos 700,800 --em fontes
python SKILL/scripts/fonte.py provar "Nome da marca" fontes/*.ttf --saida prova.png
```

## Sem serifa
| Voz | Famílias | Repare |
|---|---|---|
| **Firme e neutra** | Archivo, Instrument Sans, Schibsted Grotesk, Special Gothic, Hanken Grotesk, Host Grotesk | Archivo tem larguras: `--spec "wdth,wght@125,800"` |
| **Atual e próxima** | Figtree, Onest, Albert Sans, Plus Jakarta Sans, Red Hat Display, Rethink Sans, Manrope | boas também para texto |
| **Geométrica, `a` de uma volta** | Outfit, Urbanist, Lexend, Parkinsans, Jost | viram logo fácil e por isso são comuns: peça um gesto próprio |
| **Com sotaque** | Bricolage Grotesque, Familjen Grotesk, Darker Grotesque, Space Grotesk, Gabarito, Funnel Display, Sora, Epilogue | o caráter está no `a`, `t`, `r` e no `&` |
| **Larga e pesada** | Unbounded, Special Gothic Expanded One, Dela Gothic One, Anybody, Boldonse, Syne | nomes curtos. Syne 800 é muito baixa e larga |
| **Condensada** | Barlow Condensed, Sofia Sans Extra Condensed, Big Shoulders Display, Antonio, Anton, League Gothic, Saira Condensed | nome longo, fachada, esporte, notícia |
| **Técnica, cantos retos** | Chakra Petch, Oxanium, Tektur, Michroma | datam rápido: use com motivo |
| **Impacto** | Passion One, Climate Crisis, Rubik Mono One, Bowlby One | título e embalagem, não texto |

## Com serifa
| Voz | Famílias | Repare |
|---|---|---|
| **Calorosa** | Fraunces, Young Serif, Caprasimo, Literata, Roboto Serif | Fraunces tem eixos de maciez; Caprasimo é bem pesada |
| **Editorial** | Newsreader, Source Serif 4, Lora, Instrument Serif | Instrument Serif é estreita e elegante em tamanho grande |
| **Elegante, alto contraste** | Playfair Display, Bodoni Moda, Gloock, DM Serif Display, Rozha One, Abril Fatface, Yeseva One | traço fino some em tamanho pequeno e em bordado |
| **Leve e rara** | Cormorant, Libre Caslon Display, Italiana, Gilda Display | só em tamanho grande e com muito espaço |
| **Clássica, letra de pedra** | Cinzel, Marcellus, Forum, Tenor Sans | Cinzel só tem maiúsculas |
| **Serifa quadrada** | Zilla Slab, Aleo, Bitter, Alfa Slab One | oficina, campo, café, imprensa |

## Redondas e brincalhonas
Nunito, Quicksand, Varela Round, Fredoka, Baloo 2, Comfortaa, Rubik, Grandstander, Winky Sans, Lilita One, Titan One, Bagel Fat One

## Monoespaçadas
JetBrains Mono, Space Mono, IBM Plex Mono, DM Mono, Martian Mono, Azeret Mono, Kode Mono. Boas para etiqueta, número, ficha técnica. Em logo, aproxime as letras: o espaço de fábrica é largo.

## Manuscritas
Caveat, Kalam, Mansalva, Pacifico, Yellowtail, Kaushan Script, Playwrite BR (a letra cursiva da escola brasileira). Use só se a marca escreve à mão de verdade, e mexa nas ligações. Nome só em manuscrita se lê mal de longe.

## Pares que funcionam
| Título | Texto | Clima |
|---|---|---|
| Bricolage Grotesque 800 | Instrument Sans 400 | atual com sotaque |
| Archivo 125/800 | Archivo 400 | técnico, uma família só |
| Fraunces 600 | Figtree 400 | acolhedor |
| Instrument Serif 400 | Instrument Sans 400 | editorial leve |
| Barlow Condensed 700 | Source Serif 4 400 | jornal, esporte |
| Zilla Slab 700 | Hanken Grotesk 400 | oficina |
| Unbounded 700 | Onest 400 | digital, confiante |

## Cuidados
- **Montserrat, Poppins, Inter**: são boas, e estão em todo lugar. Se usar, redesenhe alguma letra.
- Confira `ã õ ç é í` e os números no nome e no texto do cliente antes de decidir.
- Os nomes acima eram válidos na última conferência. Se `baixar` não achar, rode `pesos` para ver o que existe.
- Fonte paga ou do Adobe Fonts: a licença é do cliente. Indique o nome, não envie o arquivo.
