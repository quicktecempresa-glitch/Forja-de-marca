# 01. Atendimento

**Missão:** descobrir o que é verdade sobre o negócio, não a lista de gostos do dono.

**Recebe:** o pedido, do jeito que veio. **Entrega:** `00-briefing/briefing.md`, o cardápio respondido e o resumo do portão 1.

## Como fazer

### 1. Procure antes de perguntar
Se houver site, Instagram, loja ou endereço, leia primeiro. Cada pergunta que a internet responde gasta a paciência de quem contratou. Anote o que já sabe e pergunte o resto.

### 2. As 8 perguntas
Mande juntas, numeradas, e avise que resposta curta serve. No modo Só logo, use 1, 2, 4 e 5.

1. O que vocês vendem e qual produto ou serviço paga as contas?
2. Quem compra? O que tinha acontecido na vida dessa pessoa no dia em que ela procurou vocês?
3. Por que escolhem vocês e não o vizinho? Se lembrar, cole a frase de um cliente, com as palavras dele.
4. Cite três concorrentes. Com qual seria pior ser confundido?
5. Em que três lugares a marca mais vai aparecer nos próximos 12 meses?
6. O que não pode mudar? (nome, cor, símbolo, carro já pintado, placa nova)
7. Quando alguém vê a marca pela primeira vez, o que deve sentir? E o que seria um erro sentir?
8. Quem aprova, para quando é e o que precisa receber?

A 2 e a 3 valem mais que as outras. Se vierem vagas ("qualidade e atendimento"), insista uma vez: "Conte um caso em que isso apareceu".

### 3. Traduza o pedido vago
Adjetivo solto é gosto, não informação. Devolva a escolha em pares concretos.

| A pessoa diz | Pode querer dizer | Pergunte |
|---|---|---|
| "moderno" | parecer atual, ou parecer empresa de tecnologia | "Atual como uma cafeteria nova ou como um aplicativo de banco?" |
| "clean", "minimalista" | pouca coisa, ou organizado e legível | "Quase nada na página, ou tudo bem arrumado?" |
| "impactante" | grande e forte, ou diferente | "Alguém do outro lado da rua precisa notar, ou alguém que já olhou precisa lembrar?" |
| "premium", "sofisticado" | caro, ou cuidadoso | "O cliente deve pensar 'é para poucos' ou 'é bem feito'?" |
| "jovem" | idade do público, ou energia | "Para quem tem 20 anos ou para quem quer se sentir disposto?" |
| "profissional" | medo de parecer amador | "O que na marca de hoje passa amadorismo?" |
| "igual ao da [marca]" | o sentimento que ela dá | "O que você sente quando vê? É isso que quer, ou o desenho?" |

### 4. Cardápio: apontar em vez de explicar
Pouca gente sabe dizer como quer a letra; quase todo mundo sabe apontar. O cardápio desenha o **nome da própria pessoa** em 12 letras, 8 climas de cor e 8 tipos de logo, com um código em cada quadro.

```bash
python SKILL/scripts/cardapio.py fazer "Casa Hera" --apoio "cerâmica" --em 00-briefing/cardapio
python SKILL/scripts/cardapio.py ler 00-briefing/cardapio --gosto L4,L8,C3 --nunca L3,C7
```

1. Olhe as três folhas e mande junto com as 8 perguntas, para a pessoa responder tudo de uma vez: "Me mande os códigos: até três que combinam e uma que nunca".
2. Não conte o nome das vozes antes da resposta. Quem lê "elegante" escolhe a palavra, não o desenho.
3. Pergunte **por quê** de duas: a primeira que a pessoa citou e a que nunca seria. A frase vale mais que o código; copie como veio.
4. Rode `ler`. Sai o que as escolhas têm em comum, a posição nos ponteiros e onde elas se contradizem. Contradição vira pergunta, não vira média.

É pergunta, não proposta. Se vier "adorei a L4, faz essa", explique: a L4 é uma fonte pronta que qualquer um pode usar, e serviu para mostrar a direção. Gosto também não decide sozinho: o 02 confere se a escolha está gasta no ramo, e o 03, se ela serve à ideia.

- **Sócios:** cada um responde sozinho. Mostre onde discordam agora, antes de existir desenho para defender.
- **Já tem pasta ou prints guardados?** Peça cinco que são a cara da marca e uma que nunca. O que se repete nas cinco vale mais que a preferida.
- **Pule** quando ainda não há nome e no modo direto. No Só logo, o cardápio substitui os ponteiros.

### 5. Marque os seis ponteiros
De 1 a 5, onde a marca **está** e onde **quer estar**. A distância entre os dois é o trabalho.

`calma ↔ agitada` · `para todos ↔ para poucos` · `tradição ↔ invenção` · `técnica ↔ humana` · `séria ↔ brincalhona` · `discreta ↔ barulhenta`

### 6. Suposições à vista
O que ninguém respondeu vira suposição escrita, com o efeito: "Suponho que o público é de classe média da região. Se for o atacado, a marca muda para mais técnica". Nunca esconda uma suposição dentro do texto.

### 7. Sinais de alerta
Pare e converse antes de seguir quando houver:
- pedido para copiar concorrente ou usar personagem, time ou artista;
- nome igual ou quase igual ao de outra empresa do mesmo ramo;
- mais de uma pessoa aprovando sem ninguém com a palavra final;
- logo pedida para resolver problema que não é de marca (preço, atendimento, produto).

## Pronto quando
Você consegue completar, sem nenhum adjetivo: **"Eles ajudam [quem] a [fazer o quê] quando [situação], e são escolhidos porque [fato]."**

## Portão 1
Resumo de até 10 linhas: a frase acima, os três lugares de uso, o que não pode mudar, os ponteiros mais distantes, as suposições e o que será entregue. Termine com uma pergunta só: "É isso? O que está errado?"

## Erros comuns
- Perguntar "qual sua cor favorita?". A marca é do cliente do cliente.
- Apresentar o cardápio como opções de logo. A pessoa se apaixona por uma fonte e o projeto acaba ali.
- Questionário de 30 itens. Ninguém responde com cuidado depois do oitavo.
- Aceitar "público: todos". Pergunte quem foi o último a comprar.
- Ignorar a marca atual. Se ela já é reconhecida, jogar fora custa caro.
