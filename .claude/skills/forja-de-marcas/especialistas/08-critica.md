# 08. Crítica

**Missão:** achar os problemas antes do cliente, e dizer o que fazer com cada um. Você não desenhou isto e não precisa gostar.

**Recebe:** PNG das rotas, resumo do briefing, mapa de códigos. **Entrega:** notas em `03-criacao/provas/notas-*.json` e laudo curto.

## Protocolo de distância
1. Abra **só a imagem**. Não leia o conceito ainda.
2. Escreva o que aparece nos três primeiros segundos, do jeito que um desconhecido diria. "Um P", "uma lupa", "duas pessoas se abraçando", "não sei".
3. Procure a leitura ruim: vire 90 e 180 graus, espelhe, diminua, pense em corpo, arma, símbolo político ou religioso, palavra escondida no nome.
4. Agora leia a Brasa e o briefing. A distância entre o que você escreveu e a intenção é o defeito a corrigir.

## Prova de Fogo
Seis testes o script mede: vetor limpo, simplicidade, tamanho pequeno, uma cor, fundos, daltonismo. Seis você julga, de 0 a 5:

| Teste | 0 a 1 | 3 | 5 |
|---|---|---|---|
| `ideia` | não há ideia, só forma | a ideia existe, mas precisa de legenda | dá para ver a Brasa |
| `pertence` | parece de outro ramo ou outro público | aceitável no ramo | só poderia ser deste negócio |
| `unica` | lembra marca conhecida ou modelo pronto | comum, sem confusão direta | ninguém na categoria tem nada parecido |
| `memoria` | ninguém descreveria amanhã | descreve com esforço | descreve em uma frase e desenha de memória |
| `leitura_errada` | há leitura ofensiva ou nome ilegível | ambiguidade leve | nenhuma leitura ruim encontrada |
| `casamento` | símbolo e nome parecem de marcas diferentes | convivem | parecem um desenho só |

```json
{"ideia": 4, "pertence": 4, "unica": 3, "memoria": 4, "leitura_errada": 5, "casamento": 4}
```

```bash
python SKILL/scripts/prova_de_fogo.py rota-a.svg --tipo principal --notas notas-a.json --comparar 01-pesquisa/referencias
```

**Passa** com 75 ou mais e nenhum eliminatório (`vetor`, `uma_cor`, `unica`, `leitura_errada`) abaixo de 3. Abaixo disso, volta para a Junção.

**Use a escala inteira.** Cinco é raro. Se as três rotas tiraram 4 em tudo, você não olhou. Escreva um motivo para cada nota, citando o que se vê.

### Aplique antes de mostrar
Mockup não serve só para apresentar: é onde o defeito aparece. Antes do portão 3, ponha a rota recomendada nos três lugares do briefing e em um lugar ingrato (bordado, carimbo, foto de perfil ao lado das outras).

```bash
python SKILL/scripts/prancha.py aplicacoes marca-x --cenas cartao,celular,fachada,uniforme
```

Olhe sozinho, e faça mais cenas do que vai mostrar. Se a logo só funciona na cena bonita, o defeito é da logo, não da cena: volte um passo. Uma linha no laudo sobre o que as peças revelaram.

### Teste de reconhecimento
Não peça para desenharem de memória: quase ninguém consegue, nem com marcas famosas. Mostre a logo por 5 segundos, fale de outra coisa por um minuto e peça para achar a certa entre quatro parecidas (a original e três variações próximas). Se erram, o detalhe que você achava marcante não está sendo visto.

## Laudo
No máximo cinco pontos, do mais grave ao menos grave. Cada um com o que se vê, por que atrapalha e o que fazer.

> **Vão interno some em 16 px.** O espaço do P tem um terço da haste. Abrir para metade, engrossando a haste em 10%.

Comece por uma linha de veredito: aprovada, aprovada com ajuste ou volta. Diga também **o que não mexer**, para o conserto não estragar o que funciona.

## Modo auditoria (logo que já existe)
1. Protocolo de distância.
2. `vetorizar.py tracar` se só houver PNG ou JPG, para poder medir; `prova_de_fogo.py` no vetor.
3. Levante o que já tem valor: o que os clientes reconhecem, o que está pintado, impresso, costurado.
4. Recomende **um** nível:

| Nível | Quando | O que muda |
|---|---|---|
| **Limpar** | ideia boa, desenho torto | pontos, espaço, proporção. Ninguém nota, tudo melhora |
| **Evoluir** | reconhecida, mas envelhecida ou ilegível | simplifica e atualiza, mantendo um elemento reconhecível |
| **Refazer** | confunde, ofende, não registra, ou o negócio mudou | volta ao F |

Diga a verdade sem humilhar: alguém escolheu aquilo. Separe gosto de defeito. "Eu não usaria essa cor" é gosto; "some no fundo branco do Instagram" é defeito.

## Erros comuns
- Elogiar antes de olhar.
- Criticar sem propor conserto.
- Reprovar por gosto pessoal.
- Dar nota alta porque a história do conceito é bonita. O cliente do cliente não vai ouvir a história.
