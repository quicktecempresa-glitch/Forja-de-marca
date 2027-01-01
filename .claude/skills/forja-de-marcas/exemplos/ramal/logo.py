"""
Logo da Ramal (marca fictícia): a perna do R sai da linha e vira trilha. Mudou um número, rode de novo.

  python logo.py            grava em saida/
"""
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parents[1] / "scripts"))
from letras import Forma, Marca, Texto, continuar, encostar, medir_traco, retangulo, selo, texto  # noqa: E402

FONTE = AQUI.parents[1] / "recursos/fontes/Archivo-700.ttf"
CORTE = .3                                  # onde a perna para de ser letra, da base para cima
VAO = .85                                   # todo vão da logo, em espessuras da trilha
CORES = {"primaria": "#2A211C"}


def medidas(r):
    """Tudo sai de uma medida só: a espessura da perna que a própria letra já tem."""
    e = medir_traco(r, corte=CORTE)["e"]
    ida = e * (VAO + .5)                    # linha de centro da ida, um vão abaixo da base
    return e, ida, ida + e * (1 + VAO)      # e a da volta


def trilha(r, direita, esquerda):
    e, ida, volta = medidas(r)
    return continuar(r, [(direita, ida), (direita, volta), (esquerda, volta)], (volta - ida) / 2, corte=CORTE)


def simbolo():
    r = texto("R", FONTE, 100)
    return trilha(r, r.caixa[2] + 2.4 * medidas(r)[0], r.caixa[0])


def nome(complemento=""):
    t = texto("RAMAL", FONTE, 100, otico=.6)
    r, resto = t.letras[0], Texto(t.letras[1:], t.metricas)
    e, _, volta = medidas(r)
    perna = trilha(r, 900, r.caixa[0]) & retangulo(-50, -200, 2000, 200)
    resto = resto.mover(encostar(perna, resto, e * .62).caixa[0] - resto.caixa[0])  # o A dá passagem para a trilha
    fim, apoio = r.caixa[0], None
    if complemento:                         # o texto de apoio anda na mesma faixa da trilha
        a = texto(complemento, FONTE, 100, espaco=10)
        a = a.escalar(e / a.metricas["altura_x"], centro=(0, 0))
        apoio = a.mover(r.caixa[0] - a.caixa[0], volta + e / 2)
        fim = apoio.caixa[2] + VAO * e
    return Forma(trilha(r, resto.caixa[2] - .4 * e, fim).contornos + resto.contornos), apoio


def so_a_ida():
    """O passo do meio, que ficou para trás: vai e não volta. Entra em historia.percurso."""
    t = texto("RAMAL", FONTE, 100, otico=.6)
    r, resto = t.letras[0], Texto(t.letras[1:], t.metricas)
    e, ida, _ = medidas(r)
    perna = continuar(r, [(900, ida)], e * .9, corte=CORTE) & retangulo(-50, -200, 2000, 200)
    resto = resto.mover(encostar(perna, resto, e * .62).caixa[0] - resto.caixa[0])
    return Forma(continuar(r, [(resto.caixa[2], ida)], e * .9, corte=CORTE).contornos + resto.contornos)


def marca(forma, grupo, apoio=None):
    m = Marca(CORES, "Ramal").por(forma, "primaria", grupo)
    return m.por(apoio, "primaria", "complemento") if apoio is not None else m


if __name__ == "__main__":
    saida = AQUI / "saida"
    saida.mkdir(exist_ok=True)
    marca(simbolo(), "simbolo").salvar(saida / "simbolo.svg")
    marca(nome()[0], "nome").salvar(saida / "principal.svg")
    marca(so_a_ida(), "nome").salvar(saida / "so-a-ida.svg")
    n, a = nome("caminhadas guiadas")
    marca(n, "nome", a).salvar(saida / "descricao.svg")
    marca(selo(simbolo(), "RAMAL", "CAMINHADAS GUIADAS", FONTE, ocupar=.74), "simbolo").salvar(saida / "selo.svg")
