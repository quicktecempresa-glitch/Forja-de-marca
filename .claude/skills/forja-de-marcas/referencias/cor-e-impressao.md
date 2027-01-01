# Cor e impressão

## Como o paleta.py decide
- Converte o hex para CMYK com perfil ICC real: **FOGRA39** para papel com revestimento (couché) e **FOGRA47** para papel sem revestimento (offset, sulfite).
- Mostra como a cor volta do papel para a tela e a diferença em CIEDE2000 (ΔE00).
- Mede contraste entre todos os pares e simula três tipos de daltonismo.
- Gera amostras `.ase` para Illustrator, Photoshop e InDesign, variáveis CSS e tons de 50 a 950.

| ΔE00 entre tela e papel | Leitura |
|---|---|
| até 2 | igual para quase todo mundo |
| 2 a 4 | percebe lado a lado |
| 4 a 6 | percebe sem comparar |
| acima de 6 | parece outra cor: decida o que fazer |

Laranja, verde e azul muito vivos são os que mais perdem. É limite físico da tinta, não erro de arquivo.

## Quando a cor não chega no papel
1. **Aceitar** e mostrar a versão impressa no manual, para ninguém se assustar.
2. **Aproximar:** escurecer ou aquecer um pouco a cor da tela até as duas conversarem.
3. **Tinta especial** na peça que mais importa: cartão, embalagem.
4. **Preto e papel:** deixar a cor viva para a tela e imprimir em uma cor.

## Regras de arquivo

| Item | Regra de partida |
|---|---|
| Tinta total | a soma de C+M+Y+K tem teto: o padrão FOGRA39 mais comum trabalha com 330%, e a variante mais segura com 300%. Papel sem revestimento e jornal pedem menos. Pergunte à gráfica |
| Preto de texto | só K 100. Nunca preto composto em letra pequena: borra se o registro escapar |
| Preto grande | composto, com a mistura que a gráfica recomendar |
| Cinza de texto | porcentagem de K, não mistura de CMY |
| Traço mínimo | 0,25 pt positivo, 0,5 pt vazado. Camiseta, bordado e vinil pedem bem mais: veja 10-arte-final |
| Sangria | 3 mm em volta, salvo pedido diferente |
| Margem de segurança | 3 a 5 mm para dentro do corte |
| Imagem | 300 dpi no tamanho final; grandes formatos de 100 a 150 |
| Formato | PDF com as fontes em curvas, no padrão que a gráfica pedir (PDF/X-1a ou X-4) |

A prova impressa e assinada vale mais que qualquer número na tela.

## Cor especial (Pantone)
- Escolha no leque físico, com luz do dia, no papel certo: C é com revestimento, U é sem.
- Desde 2022, a Adobe tirou a maior parte das bibliotecas Pantone do Illustrator e do Photoshop; o acesso completo passou para o Pantone Connect, pago.
- O campo `pantone` do `marca.json` cria a amostra com esse nome, e o `cunhar.py` faz um PDF com a tinta separada. A **aparência** na tela continua sendo o hex: o nome é que manda na máquina.
- Não sabe o código? Deixe vazio. Um código errado custa uma tiragem.

## Tela
- Trabalhe em sRGB. Monitores de gama ampla mostram a cor mais viva do que o cliente vai ver.
- Contraste mínimo: 4,5:1 para texto comum; 3:1 para texto grande, ícone e a logo.
- Modo escuro: teste a logo em `#121212`, não só em preto puro.

## Proporção
Ponto de partida: fundo 60, texto e áreas escuras 15, primária 20, apoio 5. Mude com motivo. Marca com 80% da cor principal grita, e às vezes é isso que ela precisa.

## Nomes de cor
Dê nomes do mundo do cliente: "Barro de Obra", "Giz", "Folha Molhada". Nome próprio faz a equipe cuidar da cor e evita "aquele laranja mais clarinho".
