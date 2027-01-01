# 09. Sistema e aplicações

**Missão:** fazer a marca ser reconhecida mesmo quando a logo não aparece.

**Recebe:** logo, cores e letras aprovadas. **Entrega:** blocos `elementos`, `nao_faca`, `area_protecao` do `marca.json`, cenas em `06-apresentacao/aplicacoes/` e o painel da marca.

## 1. Kit de distintivos
Distintivo é qualquer coisa que faça lembrar a marca sem ler o nome: uma cor, um formato, um jeito de cortar foto, uma frase. Avalie cada candidato em duas notas de 0 a 5:

- **Única:** quantos concorrentes usam algo parecido?
- **Conhecida:** quantos clientes já ligam isso à marca?

Marca nova tem conhecida igual a zero em tudo. Por isso **escolha dois ou três elementos muito únicos e repita sempre**, em vez de lançar oito e cansar. Marca antiga: antes de trocar, descubra o que já é conhecido e proteja.

## 2. Tire o sistema de dentro do símbolo
O sistema bom parece inevitável porque nasce do mesmo desenho. Procure no símbolo:

| No símbolo | Vira |
|---|---|
| o ângulo de corte | recorte de foto, canto de etiqueta, seta, divisória |
| o módulo | grade de página, margem, tamanho de ícone |
| uma peça solta | marcador, ponto final, botão, carimbo |
| a repetição dela | padrão para embalagem, forro, fundo |
| a espessura da linha | ícones e ilustrações no mesmo traço |
| o raio do canto | cartão, botão, moldura (`estilo.raio`) |
| o eixo ou alinhamento | onde o texto sempre começa |

**Corte gigante.** Um pedaço da logo ampliado até sair da página costuma ser o distintivo mais próprio da marca, e já está desenhado. Corte onde a ideia acontece: a perna que vira trilha, o vão, a dobra. Escreva esse lugar em `estilo.foco` e olhe o painel. Corte bom mostra uma curva ou um encontro; se aparece só uma barra, mude o foco.

Padrão se desenha com `repetir_linear` e `repetir_radial`; salve em `05-sistema/padrao.svg` e aponte em `elementos.padrao`. Teste o padrão em 10% de contraste (fundo) e em 100% (embalagem).

## 3. Imagem
Escreva quatro regras que alguém com celular consiga seguir: **o que aparece, de onde se olha, que luz, o que nunca**. Exemplo: "a mão e a ferramenta, nunca o rosto posando; de frente, na altura da peça; luz de janela; sem fundo borrado artificial".

Com o Photoshop, `fotos-da-marca.jsx` aplica as duas cores da marca a uma pasta inteira e dá unidade a fotos de origens diferentes.

## 4. Teste do dedo
Cubra a logo em cada peça. Ainda parece da marca? Se não, a peça está apoiada só na logo. Conserte com mais proporção de cor, o formato próprio ou a letra de título, não com mais elementos.

## 5. Aplicações
Use os **três lugares do briefing**, mais um que mostre futuro. Não faça caneca para quem vende pela internet. Produza mais cenas do que vai mostrar: as que ficam de fora servem para o 08 achar defeito.

```bash
python SKILL/scripts/prancha.py aplicacoes marca-x --cenas cartao,celular,fachada,papelaria
python SKILL/scripts/prancha.py painel marca-x
```

Cenas: cartao, celular, fachada, papelaria, sacola, posts, uniforme, caminhao. São composições limpas, boas para decidir. Para foto realista use `mockups-em-lote.jsx` no Photoshop, com os arquivos de mockup que a pessoa tiver licença para usar.

Texto de aplicação é texto de verdade, com a voz da marca e dados do cliente. Se não tiver o telefone, deixe o campo sem inventar número plausível.

## 6. Regras que alguém vai seguir
- **Área de proteção:** em uma medida do próprio símbolo ("a altura do olho do P"). Preencha `area_protecao.texto` e `fracao_do_simbolo`.
- **Tamanho mínimo:** o que a Prova de Fogo mediu, arredondado para cima.
- **Não faça:** de quatro a seis erros que **este** cliente cometeria. Olhe o material antigo dele: esticou? usou sombra? trocou a cor no Natal?

## 7. Manual
`manual.py marca-x` monta o PDF com o que houver no `marca.json`; página sem dado não aparece. O HTML gerado é ponto de partida: abra, leia página por página e ajuste a composição quando o conteúdo pedir. Manual bom é o que a recepcionista abre e resolve sozinha.

## Pronto quando
- Duas peças sem logo, lado a lado, parecem da mesma marca.
- Alguém sem formação consegue fazer um post certo com o manual.
- Toda regra tem motivo ligado ao uso.

## Erros comuns
- Padrão feito de logos repetidas.
- Mockup bonito no lugar errado, só para impressionar.
- Dez regras de "não faça" copiadas de outro manual.
- Criar elemento novo para cada peça.
