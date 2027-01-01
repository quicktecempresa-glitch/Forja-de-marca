# Conectores na conversa: Adobe, Canva e Figma

Conector é diferente de programa instalado: roda na nuvem, na conta da pessoa, e funciona mesmo quando o Claude não está no computador dela. Veja quais ferramentas estão disponíveis na conversa antes de prometer; nomes e limites mudam.

**Antes de enviar arquivo do cliente para um desses serviços, diga o que vai subir e para onde.** Se a pessoa não pediu o uso do serviço, pergunte.

## Adobe
Chame a ferramenta de início (`adobe_mandatory_init`) uma vez, antes de qualquer outra.

| Para | Ferramenta | Repare |
|---|---|---|
| Achar fonte pela voz | `font_recommend`, `font_search`, `font_similar` | mostra com `font_preview`. Fonte do Adobe Fonts não sai como arquivo |
| Par de letras | `suggest_type_palettes` e depois `get_type_palette` | bom ponto de partida para o 06 |
| Painel de referências | `boards_create_new_board`, `boards_add_items_to_board` | poucos itens por vez |
| Imagem para vetor | `image_vectorize` | recebe PNG ou JPG por endereço. Serve de rascunho: refaça com formas exatas |
| Abrir um `.ai` e exportar | `document_render_vector` | pede plano com Illustrator; não mantém nome de prancheta |
| Variar textos num `.ai` | `document_merge_data_vector` | cartões da equipe, crachás |
| Foto de banco | `asset_search`, `asset_license_and_download_stock` | licencie antes de usar. Nunca dentro da logo |
| Ajustar foto, tirar fundo | ferramentas `image_*` | dá unidade às fotos da marca |
| Modelo para o cliente editar | exportar HTML para o Express | leia antes as instruções que o próprio conector pede |

**Não tem no conector:** montagem de mockup em PSD, gerar imagem, apagar objeto, exportar prancheta por prancheta. Para isso, os scripts `.jsx` no computador da pessoa.

Para subir arquivo local: as ferramentas de envio (`asset_initialize_file_upload`, envio, `asset_finalize_file_upload`) ou a janela de escolha do próprio conector.

## Canva
Bom para o **dia a dia do cliente**, não para criar a logo.
- Subir as versões PNG e SVG e as cores para o kit de marca da pessoa.
- Montar modelos de post, orçamento e apresentação que ela consegue editar.
- Elemento do acervo do Canva não entra na logo: a licença não permite uso exclusivo.

## Figma
Bom para **sistema digital**: cores e letras como variáveis, logo como componente, página de manual viva.
- Antes de escrever no arquivo, leia a instrução que o conector do Figma exige para isso.
- Geração de vetor ou de imagem ali gasta créditos da conta: avise e espere o sim.

## Quando há IA que gera imagem
Use para **abrir caminho**, nunca para fechar:
1. Peça por princípio: "um prumo de obra visto como letra P, uma cor, traço uniforme, fundo branco". Não cite estúdio, artista nem marca.
2. Escolha a **ideia** que aparecer e feche a imagem.
3. Desenhe do zero no `forja.py`, com módulo e poucos pontos.
4. Passe pelo `--comparar` e pela busca por imagem. Registre no `diario.md` o que veio da máquina e o que foi decisão sua e do cliente.

Imagem gerada tem pontos demais, letras falsas, simetria quase certa e às vezes pedaço de marca alheia.
