# Pacote de entrega

`cunhar.py marca-x` cria `07-entrega/SLUG-marca/` e um zip ao lado. A organização é por **uso**, porque quem abre não sabe o que é CMYK.

```
SLUG-marca/
  00-COMECE-AQUI.txt        qual arquivo usar em cada situação
  01-tela/                  RGB
    principal/ simbolo/ ...   uma pasta por versão que existir em `logos`
      svg/                  cor, negativo, preto, branco
      png/                  fundo transparente, 600, 1200 e 2400 px
      jpg/                  com fundo, para quem não lida com transparência
  02-impressao/             CMYK: pdf/ e eps/ de cada logo
  03-icones/                favicon.ico e .svg, ícones de app, foto de perfil
  04-cores/                 prancha, CSS, JSON e amostras .ase
  05-fontes/                só as livres, com licença
  06-manual/                manual-da-marca.pdf
  07-registro-inpi/         JPG no formato pedido
  08-editavel/              SVG mestres, marca.json e scripts do Illustrator
```

## Nomes
`slug_logo_versão_detalhe.ext`: `prumo_principal_cor_1200px.png`, `prumo_simbolo_negativo_cmyk.pdf`. Minúsculas, sem acento nem espaço: abre em qualquer sistema e a pessoa acha pela busca.

| Versão | Para |
|---|---|
| `cor` | fundo claro |
| `negativo` | fundo escuro, com as cores que sobrevivem |
| `preto` e `branco` | uma tinta só |
| `cor-especial` | PDF com tinta separada, quando há `pantone` no `marca.json` |

## Conferência
O script confere se os arquivos abrem, se têm conteúdo e as medidas certas, e lista avisos. Depois dele, abra você:
1. um PNG `negativo` sobre fundo escuro, e um `branco` sobre foto;
2. o PDF de impressão, para ver se as tintas são as esperadas;
3. `favicon.ico` em tamanho real;
4. a imagem do INPI: uma marca só, bem enquadrada, sem slogan;
5. `00-COMECE-AQUI.txt`, com o nome certo.

## Opções
- `--so-logo`: tudo menos o manual. Para o modo Só logo.
- `--sem-zip`: quando a pasta vai direto para um Drive.
- `logos.favicon` no `marca.json`: desenho próprio para tamanhos mínimos.
- `versoes.icone`: fundo e cores do ícone de app, se o padrão não servir.

## Entregar também
- O `.ai` mestre, se foi montado no Illustrator.
- Cenas e painel de `06-apresentacao/`, se o cliente quiser divulgar a mudança.
- O `diario.md`, quando houver pedido de registro ou mais de um designer no caminho.

## Não entregar
- Arquivo de fonte paga ou do Adobe Fonts.
- Imagens de referência de terceiros.
- Rotas recusadas, a não ser que o combinado inclua: ficam guardadas em `03-criacao/`.
