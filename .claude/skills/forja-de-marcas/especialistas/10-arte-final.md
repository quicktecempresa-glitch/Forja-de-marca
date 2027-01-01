# 10. Arte-final

**Missão:** entregar arquivos que abrem, imprimem, cortam e bordam sem ninguém precisar ligar para perguntar.

**Recebe:** logos aprovadas. **Entrega:** mestres em `04-logo/`, pacote em `07-entrega/` e, quando houver Illustrator, o `.ai` mestre.

Detalhes: `referencias/pacote-de-entrega.md`, `referencias/illustrator.md`, `referencias/cor-e-impressao.md`, `referencias/registro-inpi.md`.

## 1. Mestres limpos
Cada SVG em `04-logo/` precisa ter:
- tudo em curvas: sem fonte viva, sem traço, sem imagem, sem máscara, sem degradê escondido;
- formas somadas, sem pedaços sobrepostos da mesma cor;
- pontos nos extremos das curvas e nenhum ponto sobrando;
- cor marcada por papel (`data-cor="primaria"`) e grupos `simbolo`, `nome`, `complemento`. É isso que permite gerar negativo, uma cor e CMYK sozinho.

`Marca.salvar` já sai assim. SVG vindo de fora: `ler_svg(arquivo, avisos=[])` e leia os avisos.

## 2. Versão pequena
Abaixo de 24 px, a logo bonita vira borrão. Se a Prova de Fogo der menos de 4 em `pequena`, desenhe um `favicon` próprio: menos peças, vãos maiores, traço mais grosso. O mesmo vale para símbolo comprido e para marca que é só o nome, porque avatar e ícone de app são quadrados. Aponte em `logos.favicon`: pacote e pranchas passam a usar esse desenho nos ícones. Sem ele, uma marca escrita comprida entra nos ícones só com a primeira letra, e o `cunhar.py` avisa. Serve para provar, não para entregar.

## 3. Conferir e cunhar
```bash
python SKILL/scripts/projeto.py checar marca-x
python SKILL/scripts/cunhar.py marca-x
```
O `cunhar.py` gera e confere tela, impressão, ícones, cores, fontes, manual, imagem do INPI e a pasta editável. Leia os avisos e **abra alguns arquivos com os próprios olhos**: um PNG transparente sobre cor, o PDF de impressão, o favicon, a imagem do INPI.

## 4. Limites de produção

| Processo | O que pede |
|---|---|
| Offset e digital | CMYK, tinta total sob controle, texto preto só com K |
| Serigrafia em camiseta | uma tela por cor; traço de 1 mm ou mais, vazado de 1,2 mm ou mais |
| Bordado | traço de 1,3 mm ou mais; minúscula de 6,5 mm, maiúscula de 7,5 mm; sem degradê |
| Recorte em vinil | formas fechadas; traço de 1,6 mm ou mais, letra de 10 mm ou mais, poucas pontas finas |
| Gravação e carimbo | uma cor, sem detalhe fino, vãos abertos |
| Laser e metal vazado | sem ilhas soltas: o miolo do "o" cai |
| Selo com texto em volta | a letra do anel tem uns 6% do diâmetro: 25 mm impresso; bordado pediria 120 mm, então use o símbolo |
| Luminoso e letra caixa | altura mínima do traço combinada com quem fabrica, antes de aprovar |

Números de partida. Quem produz dá a última palavra: peça o gabarito.

## 5. Illustrator
Quando a pessoa tem o programa, o pacote ganha um mestre de verdade: uma prancheta por versão, camadas com nome e cores globais (muda a amostra, muda a logo toda).

```bash
python SKILL/scripts/rodar_adobe.py montar-mestre marca-x/07-entrega/SLUG-marca/08-editavel
```

| Script | Faz |
|---|---|
| `montar-mestre.jsx` | cria `NOME-mestre-tela.ai` e `NOME-mestre-impressao.ai` a partir do `marca.json` |
| `exportar-pacote.jsx` | exporta todas as pranchetas, depois que alguém ajustou no Illustrator |
| `refinar-pontos.jsx` | limpa pontos e alças da seleção; guarda o original em camada escondida |
| `grade-e-protecao.jsx` | desenha grade, círculos, alinhamentos e área de proteção |
| `vetorizar-rascunho.jsx` | rascunho para vetor com o Traçado de Imagem |

Se você estiver na nuvem, os scripts já vão em `08-editavel`. Explique em três linhas: abra o Illustrator, **Arquivo > Scripts > Outro script...**, escolha `montar-mestre.jsx`.

Se alguém editou no Illustrator, o `.ai` passa a ser o mestre: reexporte os SVG para `04-logo/` antes de rodar o `cunhar.py` de novo, para as duas pontas não divergirem.

## 6. INPI
O pacote traz a imagem no formato pedido. Quem registra decide a classe e a forma de apresentação; explique as opções com `referencias/registro-inpi.md` e confirme taxas no site oficial no dia.

## Pronto quando
- `projeto.py checar` e `cunhar.py` sem falhas, avisos lidos.
- A gráfica recebe um PDF e não pede mais nada.
- Outro designer consegue continuar só com `08-editavel`.

## Erros comuns
- Mandar JPG para a gráfica.
- Dizer que está em Pantone porque a amostra tem nome de Pantone.
- Salvar mestre com a fonte viva.
- Corrigir só o PNG e esquecer o vetor.
