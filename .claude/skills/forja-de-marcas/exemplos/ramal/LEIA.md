# Exemplo pela letra: Ramal

Marca **fictícia**. O `exemplos/prumo/` mostra o caminho do símbolo; este mostra o outro: **não há símbolo ao lado do nome, o nome faz o serviço**. O passo a passo geral está em `referencias/marca-pela-letra.md`. Não reaproveite o desenho em outro cliente.

## Fundamento, observação e rota, em resumo
- **Negócio:** caminhadas guiadas por ferrovias desativadas, com ida e volta no mesmo dia, para quem anda pouco.
- **Frase que mudou o rumo:** "o pessoal acha que trilha é coisa de atleta".
- **Gasto no ramo:** montanha com sol, bota e bússola, verde com marrom. **Vago:** o mundo do trem, o amarelo de sinalização e, principalmente, **a volta**. Todo concorrente promete a chegada; ninguém fala que às 16h você está em casa.
- **Brasa:** Sair da linha e voltar.

A Brasa é um verbo, e o nome tem cinco letras. Os dois sinais apontam para começar pela letra.

## Ler o nome
`letras.py ler "RAMAL" --fonte Archivo-700.ttf` achou três lugares para mexer:

| Lugar | Força na letra | Serve à Brasa? |
|---|---|---|
| travessa dos A: sai, abre, sobe | ●●○ | não: tirar travessa não conta ida nem volta |
| L no fim, com o pé livre | ●●○ | pela metade: quem sai é a última letra, e a história começaria pelo fim |
| **R no começo, com a perna livre** | ●○○ | **sim:** sai da linha do texto logo na primeira letra e tem a palavra inteira como percurso |

Ganhou o lugar que a ferramenta achava mais fraco. Ela mede o que a letra permite; quem sabe o que a marca precisa dizer é a Brasa.

## O estudo
![Estudo](estudo.png)

1. **Nome digitado.** Correto e de ninguém.
2. **Perna que afina.** Bonita, e vira sublinhado de assinatura. Trilho não afina.
3. **Só a ida.** Já é caminho, mas promete o que o concorrente promete: ir.
4. **Ida e volta, vão de 0,6.** A ideia apareceu inteira. Em 16 px o branco entre as duas linhas enfraquece.
5. **Vão de 0,85.** O branco aguenta. Com 1,1 aguenta ainda mais, mas a trilha começa a se soltar da palavra e vira moldura.
6. **Símbolo.** O mesmo R, a mesma perna, percurso curto. De longe lembra um pé, o que aqui ajuda.

O gesto foi provado em seis fontes. Ficou a Archivo: perna reta, larga o bastante para virar trilha, e família com peso de placa e de texto.

## Uma medida só
A espessura da perna que o R já tinha (`medir_traco`) decide tudo: a trilha tem essa largura, todo vão vale 0,85 dela, o raio da curva sai da distância entre as duas linhas. Por isso a trilha parece nascida com a letra, e por isso trocar de fonte não quebra o desenho. Está em `medidas()`, no `logo.py`.

## A família
![Painel](painel.png)

| Versão | O que muda |
|---|---|
| `principal` | nada: é o nome com a trilha inteira |
| `descricao` | a volta para antes, e "caminhadas guiadas" anda **na mesma faixa da trilha**. O apoio ocupa um lugar que o desenho já tinha |
| `simbolo` | só o R, para perfil e app |
| `selo` | o R no círculo, para adesivo e carimbo de 25 mm para cima |

Não há versão vertical: o R sozinho resolve o quadrado. Menos arquivo para o cliente escolher errado.

No corte gigante, `estilo.foco` vale `"baixo direita"` no `marca.json`: é onde a trilha faz a curva. Sem isso o corte pegava o bojo do R, que é de qualquer um.

## Cor
Dormente (a madeira do trilho), Sinaleira (amarelo de aviso), Bilhete (papel de passagem), Brita (a pedra da via). Nenhum verde.

## Crítica
Símbolo 88, nome 87, aprovados. Onde perdeu ponto:
- **Única, 3 de 5.** Letra que vira linha é recurso conhecido, comum em marca de transporte. Passa porque a volta é específica deste negócio. Num cliente real, a busca de semelhança decide se fica.
- **Ideia e memória, 4.** "Um R que sai andando e volta" cabe em 12 palavras, mas a volta pede um segundo olhar.

## Como mostrar ao cliente
![Como começou e como terminou](percurso.png)

Três dos seis quadros do estudo bastam: o nome digitado, a tentativa que ensinou alguma coisa e o final. Está em `historia.percurso`, no `marca.json`; a imagem sai de `prancha.py percurso`. Os outros três ficam no diário.

## O que levar daqui
1. A ferramenta mostra onde dá; a Brasa mostra por quê.
2. O gesto bonito (2) perdeu para o gesto certo (5).
3. Meça o que a letra já tem e tire dali todas as outras medidas.
4. Texto de apoio fica melhor dentro do desenho do que embaixo dele.
5. Quando o nome resolve, não invente símbolo.
