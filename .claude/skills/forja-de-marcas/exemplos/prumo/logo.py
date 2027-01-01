"""
Logo da Prumo (marca fictícia), do módulo ao arquivo final. Mudou um número, rode de novo.

  python ../../scripts/fonte.py baixar Archivo --spec "wdth,wght@112,760" --em fontes
  python logo.py            grava em saida/
"""
import math
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parents[1] / "scripts"))
from forja import Marca, assinatura, gota, retangulo, texto  # noqa: E402

M = 10                                      # módulo
HASTE, LARG, ALT, BOJO = 5.5, 12, 16, 11    # parede, largura, altura e altura do bojo, em módulos
FIO, RAIO, TOPO = .9, 2.5, 2.0              # largura do fio, raio do peso, distância do topo até o peso
CORES = {"primaria": "#C8402A", "texto": "#1C1A18"}


def comprimento():
    """Do centro do peso até a ponta, para a abertura na base do bojo ficar igual ao fio."""
    a, b = RAIO * 1.05, RAIO * 9
    for _ in range(60):
        m = (a + b) / 2
        s = RAIO / m
        abertura = 2 * max(0, TOPO + RAIO + m - BOJO) * s / math.sqrt(1 - s * s)
        a, b = (m, b) if abertura < FIO else (a, m)
    return m


def simbolo():
    r = BOJO / 2 * M
    p = retangulo(0, 0, HASTE * M, ALT * M) + retangulo(0, 0, LARG * M, BOJO * M, (0, r, r, 0))
    peso = gota(0, 0, RAIO * M, comprimento() * M).girar(180, (0, 0)).mover(HASTE * M, (TOPO + RAIO) * M)
    fio = retangulo((HASTE - FIO / 2) * M, -M, FIO * M, (TOPO + RAIO + 1) * M)
    return p - peso - fio                   # a ponta cai na linha da haste: o prumo confere a própria letra


def nome():
    return texto("prumo", AQUI / "fontes/Archivo-wdth-wght-112-760.ttf", 100, espaco=-10, otico=.8)


if __name__ == "__main__":
    saida = AQUI / "saida"
    saida.mkdir(exist_ok=True)
    s = Marca(CORES, "Prumo").por(simbolo(), "primaria", "simbolo")
    s.salvar(saida / "simbolo.svg")
    s.salvar_grade(saida / "grade.svg", modulo=M)
    Marca(CORES, "Prumo").por(nome(), "texto", "nome").salvar(saida / "nome.svg")
    assinatura(s, nome(), "horizontal", altura_simbolo=92, folga=24, alinhar="base", cores=CORES).salvar(saida / "principal.svg")
    assinatura(s, nome(), "vertical", altura_simbolo=150, folga=34, cores=CORES).salvar(saida / "vertical.svg")
