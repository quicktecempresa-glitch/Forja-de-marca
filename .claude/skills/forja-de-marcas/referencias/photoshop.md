# Photoshop

No projeto de marca, o Photoshop serve para **preparar rascunho, montar painel, tratar fotos e mostrar a marca em uso**. Logo não nasce nem é entregue nele: vira pixel.

## Como rodar
Photoshop > **Arquivo > Scripts > Procurar...** e escolher o `.jsx`; ou, com o Claude no computador da pessoa, `python SKILL/scripts/rodar_adobe.py NOME argumentos`. Rode primeiro em cópia.

## Os quatro scripts

| Script | Argumentos | O que faz |
|---|---|---|
| `preparar-rascunho` | foto, corte (padrão 176) | tira sombra, limpa o papel, deixa preto no branco. Salva `NOME-limpo.png` |
| `painel-de-referencias` | pasta | organiza as imagens em linhas justificadas, uma camada por imagem. Salva `painel.psd` e `painel.jpg` |
| `fotos-da-marca` | pasta, cor escura, cor clara | dá às fotos as duas cores da marca. Salva em `na-marca/` |
| `mockups-em-lote` | pasta de mockups, arte, pasta de saída | troca a arte dentro do objeto inteligente de cada PSD e salva JPG. Não altera os originais |

`corte` do rascunho: menor deixa o traço mais fino, maior deixa mais cheio. Teste 150 e 200 se o padrão falhar.

## Mockups em lote
1. Junte em uma pasta os PSD que a pessoa tem direito de usar.
2. A camada que recebe a arte precisa ser **objeto inteligente incorporado**. Se houver mais de uma e nenhuma se chamar algo como LOGO, ARTE ou DESIGN, renomeie a certa para `LOGO`.
3. Use PNG grande com fundo transparente, ou PDF. Para fundo escuro, a versão negativa.
4. Artes diferentes por lugar: escreva um `mockups.json` na pasta.

```json
{
  "padrao":  {"arte": "C:/marca/principal_cor.png", "ocupa": 0.6},
  "camadas": {
    "frente": {"arte": "C:/marca/simbolo_branco.png", "fundo": "#14110F", "ocupa": 1.4},
    "verso":  {"arte": "C:/marca/principal_cor.png", "fundo": "#FFFFFF", "ocupa": 0.5}
  }
}
```
`ocupa` é a fração da área; acima de 1 a arte é cortada de propósito. O script avisa quais arquivos pulou e por quê.

## Mockup que convence
- Um por lugar real de uso, com a proporção real.
- A mesma luz e temperatura em todas as imagens.
- Sem sombra, relevo ou brilho na logo que não exista no material.
- Diga que é simulação. Não mostre fachada, cliente ou prêmio que não existe como se fosse verdade.

## Sem Photoshop
`prancha.py aplicacoes` cobre oito cenas em desenho limpo. Para tirar fundo ou ajustar foto, o conector da Adobe também serve (`conector-adobe.md`).
