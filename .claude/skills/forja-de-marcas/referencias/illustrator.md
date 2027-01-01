# Illustrator

O Illustrator entra para **refinar à mão, montar o mestre e fechar impressão**. O desenho pode nascer nele ou no `forja.py`; o que importa é existir um mestre só.

## Como rodar os scripts

| Situação | Jeito |
|---|---|
| Claude trabalhando no computador da pessoa | `python SKILL/scripts/rodar_adobe.py NOME argumentos` |
| A pessoa roda | Illustrator > **Arquivo > Scripts > Outro script...** e escolhe o `.jsx` |
| Uso frequente | copiar os `.jsx` para a pasta Scripts do programa e reiniciar; passam a aparecer no menu |

`rodar_adobe.py --lista` mostra todos; `--mostrar` exibe o comando sem executar. No macOS, a primeira vez pede permissão para controlar o programa. Os scripts só abrem janelas de escolha quando não recebem argumentos, e terminam com um resumo do que fizeram.

**Diga a verdade sobre testes:** estes scripts foram verificados por sintaxe, por comparação com a API e em simulador. Na primeira vez no computador de alguém, rode em cópia e confira o resultado.

## Os cinco scripts

| Script | Entrada | Saída |
|---|---|---|
| `montar-mestre` | pasta `08-editavel` | `NOME-mestre-tela.ai` (RGB) e `NOME-mestre-impressao.ai` (CMYK): uma prancheta por versão, cores globais, camada de proteção |
| `refinar-pontos` | desenho selecionado | pontos nos extremos, retas endireitadas, sobras removidas. Original em camada escondida |
| `grade-e-protecao` | logo selecionada; opcional: módulo e fração | camada "Construção" com módulo, círculos, alinhamentos e área livre |
| `vetorizar-rascunho` | foto ou scan | traçado expandido sobre a foto clara e bloqueada |
| `exportar-pacote` | mestre aberto | RGB: SVG, PNG, JPG. CMYK: PDF, EPS. Nome do arquivo = nome da prancheta |

## Fluxos

**Do rascunho ao vetor.** Photoshop `preparar-rascunho` → Illustrator `vetorizar-rascunho` → redesenhar por cima com formas exatas → `refinar-pontos` → `grade-e-protecao` → salvar SVG em `04-logo/`.

**Do forja.py ao .ai.** `cunhar.py` → `montar-mestre` na pasta `08-editavel` → ajustes finos → `exportar-pacote` nos dois mestres.

**Ajuste feito à mão.** O `.ai` vira o mestre. Exporte os SVG, traga para `04-logo/` e confira com `projeto.py checar`. SVG do Illustrator perde a marca `data-cor`: releia com `ler_svg`, aponte as cores e salve de novo, ou o negativo sai de uma cor só.

```python
import sys; sys.path.insert(0, "SKILL/scripts")
from forja import *
avisos = []
m = ler_svg("do-illustrator.svg", avisos)
print(avisos, [(i["cor"], i["grupo"]) for i in m.itens])
papel = {"#FF5A1F": "primaria", "#14110F": "texto"}         # hex do arquivo: papel na marca
nova = Marca({"primaria": "#FF5A1F", "texto": "#14110F"}, "Nome")
for i in m.itens:
    nova.por(i["forma"], papel[m.hex(i["cor"]).upper()], i["grupo"])
nova.salvar("principal.svg", margem=10)
```

## Técnicas que valem ensinar

| Para | No Illustrator |
|---|---|
| Somar e recortar formas | **Shape Builder** (Shift+M) ou painel Pathfinder |
| Engordar por igual | Objeto > Caminho > **Deslocar caminho** |
| Traço virar forma | Objeto > Caminho > **Contorno do traçado** |
| Letra virar forma | Tipo > **Criar contornos** (guarde uma cópia com a letra viva) |
| Tirar pontos demais | Objeto > Caminho > **Simplificar** |
| Arredondar só um canto | Seleção direta e arrastar o marcador do canto |
| Repetir em volta | Objeto > Repetir > **Radial** |
| Trocar a cor de tudo | amostra **global**: um duplo clique muda a logo inteira |
| Ver a logo em produtos | Objeto > **Mockup** |
| Conferir sobreposição e preto | Janela > Visualização de separações |

Para mexer em letra (alongar, continuar, trançar, trocar por alternativa da fonte), veja a seção 8 de `marca-pela-letra.md`.

Recursos com IA do programa (vetor a partir de texto, preenchimento de forma, rascunho para vetor) servem para explorar. Saem com muitos pontos e podem lembrar trabalho alheio: refaça com formas exatas, passe pelo `--comparar` e registre no diário.

## Exportar certo
- **SVG:** Exportar como > SVG, estilo em atributos, 2 casas decimais, sem "responsivo" quando o sistema pedir tamanho fixo.
- **PDF para gráfica:** o padrão que ela pedir, com sangria e marcas só se pedirem.
- **EPS:** só para quem ainda precisa (bordado, recorte).
- Antes de exportar: Selecionar > Objeto > **Pontos isolados**, apagar; Objeto > **Expandir aparência**.
