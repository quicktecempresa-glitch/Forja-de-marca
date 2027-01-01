# marca.json, campo a campo

Fonte única do projeto. Paleta, prancha, manual, pacote e Illustrator leem daqui: mudou uma cor, rode os scripts de novo e tudo acompanha. Campo vazio não quebra nada; a página correspondente do manual some.

Caminhos são relativos à pasta do projeto. Confira com `projeto.py checar marca-x`.

## Identidade
| Campo | O que é | Exemplo |
|---|---|---|
| `nome` | como se escreve | `"Prumo"` |
| `slug` | nome de arquivo | `"prumo"` |
| `complemento` | o que faz, curto | `"Arquitetura e engenharia"` |
| `tagline` | slogan | `"Do traço à obra, sem desvio"` |
| `brasa` | ideia em até 5 palavras | `"Certeza em linha reta"` |
| `frase_unica` | a diferença, inteira | `"O único escritório que..."` |
| `publico` | quem compra e em que momento | `"Famílias que vão construir pela primeira vez"` |
| `personalidade` | três traços, com freio | `["Firme, mas não dura", ...]` |
| `contato` | site ou @ verdadeiro | `"prumo.arq.br"` |

## Logo
| Campo | O que é |
|---|---|
| `conceito_logo` | a ideia do desenho em uma frase |
| `ingredientes` | os dois da liga: `["A letra P", "O fio de prumo"]` |
| `construcao` | opcional. Texto da página de construção |
| `logos` | a família de formatos: `principal`, `linha`, `vertical`, `descricao`, `simbolo`, `selo`, `nome`. Só as que existirem. Cada uma vira página no manual, pasta no pacote e prancheta no Illustrator |
| `logos.favicon` | desenho próprio para ícone de app, avatar e tamanhos mínimos. Faça quando o símbolo é comprido, tem traço fino ou a marca é só o nome |
| `area_protecao.texto` | a medida em palavras: `"A altura do olho do P em todos os lados"` |
| `area_protecao.fracao_do_simbolo` | a mesma medida em número: 0,5 = metade da altura do símbolo |

Nos SVG, cada forma leva `data-cor` com o `id` da cor, e os grupos se chamam `simbolo`, `nome`, `complemento`. `Marca.salvar` faz isso sozinho.

## Versões
```json
"versoes": {
  "fundo_escuro": "#14110F",
  "negativo": {"texto": "#F4EFE6"},
  "icone": {"fundo": "#FF5A1F", "cores": {"*": "#FFFFFF"}}
}
```
Tudo opcional. Sem isso, o script escolhe: a cor mais escura da paleta vira o fundo escuro, e as cores que somem nele viram branco. `"*"` vale para todas as cores.

## Cores
```json
{"id": "primaria", "nome": "Laranja Obra", "hex": "#FF5A1F", "uso": "símbolo e destaques",
 "proporcao": 15, "escala": true, "pantone": "", "cmyk": [0, 75, 95, 0]}
```
| Campo | Detalhe |
|---|---|
| `id` | papel: `primaria`, `texto`, `fundo`, `apoio`. É o que o `data-cor` usa |
| `proporcao` | quanto aparece. A soma deve dar 100 |
| `escala` | `true` gera tons de 50 a 950 para interface |
| `pantone` | só com código conferido no leque. Vazio se não houver |
| `cmyk` | opcional. Mistura aprovada pela gráfica; vence a conversão automática |
| `cmyk_offset` | opcional. O mesmo para papel sem revestimento |

## Tipografia
```json
"tipografia": {
  "titulo": {"familia": "Archivo", "peso": 700, "arquivo": "fontes/Archivo-700.ttf", "uso": "títulos"},
  "texto":  {"familia": "Archivo", "peso": 400, "arquivo": "fontes/Archivo-400.ttf", "uso": "textos"}
}
```
Fonte paga ou do Adobe Fonts: preencha `familia`, `peso` e `uso`, deixe `arquivo` vazio.

## Voz
```json
"voz": {
  "somos": ["Precisos", "Calmos", "Diretos"],
  "nao_somos": ["Frios", "Lentos", "Secos"],
  "exemplos": [{"antes": "Entre em contato para maiores informações", "depois": "Conte o que você quer construir"}],
  "botao": "Conte sua obra"
}
```
Em `exemplos`, cada item também pode ser só a frase certa, entre aspas, sem o "antes".

## Sistema
| Campo | O que é |
|---|---|
| `nao_faca` | de 4 a 6 frases com os erros prováveis deste cliente |
| `elementos.grade` | SVG de `salvar_grade`, para a página de construção |
| `elementos.padrao` | SVG do padrão. `padrao_texto` explica o uso |
| `elementos.imagens` | fotos ou ilustrações próprias ou licenciadas |
| `estilo.raio` | canto dos blocos no painel da marca, em px. 0 é reto |
| `estilo.foco` | que parte do símbolo aparece quando ele é cortado gigante: `"baixo"`, `"direita"` ou `"baixo direita"`. Vazio mostra o alto à esquerda. Aponte para onde a ideia acontece |

## História (para a apresentação)
```json
"historia": {
  "ouvimos": ["frases do cliente, com as palavras dele"],
  "gasto": ["o que os concorrentes repetem"],
  "vago": ["o espaço que ninguém ocupou"],
  "perguntas": ["o que você quer que ele responda no final"]
}
```
De 2 a 4 itens em cada, curtos. Alimenta `manual.py --roteiro apresentacao`.

O `percurso`, dentro de `historia`, vira a página "como começou e como terminou" e a imagem de `prancha.py percurso`. De 2 a 5 passos, na ordem em que aconteceram:
```json
"percurso": [
  {"texto": "RAMAL", "fonte": "fontes/Archivo-700.ttf", "titulo": "O nome digitado", "nota": "Fonte pronta: qualquer um pode ter"},
  {"arquivo": "03-criacao/rotas/so-a-ida.svg", "titulo": "Só a ida", "nota": "Já é caminho. Falta a volta"},
  {"arquivo": "04-logo/principal.svg", "titulo": "Ida e volta", "nota": "A perna do R sai da linha e retorna"}
]
```
`texto` é digitado na hora, na `fonte` indicada ou na de título. `arquivo` é um SVG. O último passo sai em preto; os outros, em cinza.
