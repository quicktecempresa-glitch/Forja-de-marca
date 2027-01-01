# Exemplo completo: Prumo

Marca **fictícia**, feita com esta skill do briefing ao pacote. Serve para calibrar o nível: quantas ideias caem, por que caem, quantas voltas o desenho dá e como o sistema sai de dentro do símbolo. Não reaproveite as formas em outro cliente.

## Fundamento
Escritório de arquitetura e engenharia de duas pessoas, cidade média. O mesmo responsável assina o projeto e toca a obra. Quem contrata vai construir pela primeira vez. Frase do dono que mudou o rumo: **"meu cliente tem medo de obra, não de arquiteto"**. Três lugares onde a marca mais aparece: placa na obra, perfil no Instagram, orçamento em PDF.

## Observação
| Obrigatório | Gasto | Vago |
|---|---|---|
| cara de quem entende de medida | telhado e casinha | ferramenta do dia a dia da obra |
| letra firme, fácil de ler de longe | capacete, régua T, prédio em linha | cor quente usada com calma |
| | azul-escuro com cinza | nome em minúsculas |

## Rota
**Frase única:** o único escritório que entrega projeto e obra com o mesmo responsável, do primeiro traço à chave.
**Brasa:** Certeza em linha reta.
**Critérios:** passa certeza sem ser frio; funciona pintado numa placa de madeira; não usa nada da coluna "gasto".

## Junção

### Bigorna: 27 ideias, 3 sobreviventes
| De onde | Ideia | Peneira |
|---|---|---|
| Letra | a perna do "p" desce e vira o fio de prumo | **rota A** |
| Letra | "p" com bolha de nível no olho | nível não é prumo; gasto |
| Letra | P riscado com linha de giz | some pequeno |
| Letra | símbolo P seguido de "rumo" | lê outra palavra |
| Letra | "m" como três paredes | bonito, não diz nada do nome |
| Objeto | o peso de latão que foi do avô | boa história, mas é ilustração |
| Objeto | trena enrolada formando P | gasto |
| Objeto | nível de bolha deitado | gasto |
| Objeto | peso que também é alfinete de mapa | lê endereço |
| Objeto | tijolo com furo em P | fala de material, não de certeza |
| Gesto | mão segurando o fio | detalhe demais |
| Gesto | estalo da linha de giz na parede | não vive em uma cor |
| Gesto | X de giz no chão | lê "errado" |
| Gesto | linha torta que se endireita | vira gráfico |
| Gesto | fio parando de balançar | serve para animação, guardar |
| Estrutura | parede em pé + arco da porta, como na planta, formando P | **rota B** |
| Estrutura | lajes empilhadas e alinhadas | lê menu de site |
| Estrutura | duas colunas e o eixo entre elas | lê pausa |
| Estrutura | escala de arquiteto | gasto |
| Vazio | o miolo do P é o peso do prumo | **rota C** |
| Vazio | o peso no vão entre duas paredes | perde a letra |
| Vazio | porta entreaberta com luz | lê saída |
| Vazio | quadrado com porta aberta | qualquer imobiliária usaria |
| Origem | pó vermelho de marcar parede | **virou a cor** |
| Origem | ladrilho hidráulico da cidade | padrão, não logo |
| Origem | sombra do meio-dia, quando tudo está a prumo | precisa de explicação |
| Origem | o verbo "aprumar" | **virou a voz:** "sem desvio" |

Repare que as rotas vieram de três colunas e de três fornos diferentes: tipográfico, geométrico e vazio.

### Rotas e crítica
![Rotas](rotas.png)

| Teste julgado | A. O fio | B. A porta | C. O miolo |
|---|---|---|---|
| ideia | 5, vê-se o prumo | 4, arquiteto vê; cliente vê só um P | 5, vê-se o prumo |
| pertence | 4 | 4 | 5, só serve para quem se chama Prumo |
| única | 3, perna que vira objeto é recurso conhecido | **2, barra com quarto de círculo é um P comum** | 4 |
| memória | 4 | 4 | 5, "um P com um peso dentro" |
| leitura errada | 4, de longe lembra caneta | 4 | 4, a versão anterior lia seta |
| casamento | 4 | 4 | 4 |
| **nota** | 84, pede 35 px de altura | 82, **volta: eliminada em "única"** | **94**, vive em 16 px |

### Têmpera: quatro voltas
![Evolução](evolucao.png)

1. O peso com ombro reto lia **seta**. O conserto não foi engrossar nem diminuir: foi olhar um prumo de verdade, que é redondo em cima.
2. Com o topo redondo a ideia apareceu, mas as folgas tinham medidas soltas.
3. Uma conta errada alongou a ponta e a haste virou perna de calça. Só deu para ver abrindo a imagem; o código rodava sem erro.
4. **Uma regra amarrou tudo:** a abertura embaixo do bojo tem a largura do fio, e a ponta cai na linha da haste. Código em `logo.py`, 16 pontos no total.

### Letra e cor
- **Letra:** Archivo na largura 112 e peso 760. De doze testadas na palavra, foi a que tinha haste parecida com a do símbolo. Símbolo apoiado na linha de base, com 1,75 vez a altura do "o".
- **Cor:** vermelhão do pó de marcar parede, grafite, cal e massa. Todas têm origem na obra e nenhuma é azul. A cor entrou depois da forma aprovada em preto.

## Acabamento
![Painel](painel.png)

O sistema saiu do símbolo: o peso gigante cortado vira capa, sacola e cartão; os fios pendurados em alturas diferentes viram o padrão. Cubra a logo no cartão: ainda parece da Prumo.

`marca.json` nesta pasta é a ficha preenchida. Com ela saíram manual de 24 páginas, apresentação de 18 e pacote de 133 arquivos.

## O que levar daqui
1. A melhor ideia foi a vigésima da lista. Parar nas oito primeiras daria trena, nível e casinha.
2. Leitura errada se conserta voltando ao **objeto real**, não mexendo em medida.
3. Abra a imagem a cada volta. Erro de conta não avisa.
4. Procure a regra que explica todas as folgas. Quando ela aparece, o desenho para de parecer chute.
5. O que não vira símbolo pode virar cor, voz ou padrão. Nada da Bigorna é perdido.
