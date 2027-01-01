#!/usr/bin/env python3
"""
cardapio.py - briefing por imagem. A pessoa aponta códigos em vez de explicar gosto com palavras.

  python cardapio.py fazer "Casa Hera" --apoio "cerâmica" --em 00-briefing/cardapio
  python cardapio.py ler 00-briefing/cardapio --gosto L4,L8,C3,J2 --nunca L3,C7

`fazer` desenha três folhas com o nome da própria pessoa: letra.png (12 vozes), cor.png (8 climas) e
jeito.png (8 tipos de logo). Nada ali é proposta: é pergunta em forma de desenho. Os rótulos ficam só no
terminal e no cardapio.json, porque quem lê "elegante" escolhe a palavra, não o desenho.

`ler` traduz os códigos: o que as escolhas têm em comum, para onde apontam os seis ponteiros do briefing,
onde elas se contradizem, que fontes provar e que tipo de logo a pessoa imagina.
"""
from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from letras import (ROTULO, Forma, Texto, _cabe_no_circulo, _forma, _normal, _quebrar, abrir_travessa, alongar, capsula, continuar,  # noqa: E402
                    encostar, estudo_monograma, linhas, medir_traco, renderizar, retangulo, selo, superelipse, texto, traco)
from projeto import APOIO  # noqa: E402

PONTEIROS = (("calma", "agitada"), ("para todos", "para poucos"), ("tradição", "invenção"),
             ("técnica", "humana"), ("séria", "brincalhona"), ("discreta", "barulhenta"))

# nome da voz: família, peso, caixa, espaço, ponteiros de 1 a 5, o que se vê, outras famílias da mesma voz
VOZES = [
    ("próxima", "Figtree", 600, "tudo em minúscula", -12, (2, 1, 4, 4, 3, 2), "sem serifa, peso médio, traço uniforme", ("Onest", "Albert Sans", "Red Hat Display")),
    ("rara", "Cormorant", 500, "tudo em maiúscula", 130, (1, 5, 1, 4, 1, 1), "com serifa, leve, arejada, traço contrastado", ("Gilda Display", "Libre Caslon Display", "Italiana")),
    ("larga", "Unbounded", 700, "tudo em minúscula", -20, (4, 2, 5, 2, 4, 5), "sem serifa, pesada, larga, traço uniforme", ("Special Gothic Expanded One", "Dela Gothic One", "Syne")),
    ("elegante", "Gloock", 400, "só a inicial maiúscula", -8, (2, 5, 2, 3, 1, 3), "com serifa, pesada, traço contrastado", ("Playfair Display", "DM Serif Display", "Bodoni Moda")),
    ("técnica", "JetBrains Mono", 700, "tudo em minúscula", -50, (2, 2, 4, 1, 2, 2), "sem serifa, peso médio, traço uniforme, letras da mesma largura", ("Space Mono", "Chakra Petch", "IBM Plex Mono")),
    ("à mão", "Caveat", 700, "só a inicial maiúscula", 0, (3, 2, 3, 5, 4, 2), "escrita à mão, peso médio", ("Kalam", "Playwrite BR", "Mansalva")),
    ("condensada", "Barlow Condensed", 700, "tudo em maiúscula", 4, (4, 1, 3, 2, 1, 5), "sem serifa, pesada, estreita, traço uniforme", ("Sofia Sans Extra Condensed", "Big Shoulders Display", "League Gothic")),
    ("calorosa", "Fraunces", 600, "só a inicial maiúscula", -14, (2, 2, 2, 5, 3, 3), "com serifa, peso médio, curvas macias", ("Young Serif", "Literata", "Caprasimo")),
    ("arejada", "Jost", 500, "tudo em maiúscula", 170, (1, 4, 3, 2, 1, 1), "sem serifa, leve, arejada, traço uniforme", ("Outfit", "Urbanist", "Tenor Sans")),
    ("brincalhona", "Fredoka", 600, "tudo em minúscula", -8, (4, 1, 4, 5, 5, 4), "sem serifa, pesada, pontas redondas, curvas macias", ("Baloo 2", "Nunito", "Grandstander")),
    ("de oficina", "Zilla Slab", 700, "só a inicial maiúscula", -8, (2, 1, 2, 3, 2, 3), "com serifa, pesada, serifa quadrada, traço uniforme", ("Aleo", "Bitter", "Alfa Slab One")),
    ("com sotaque", "Bricolage Grotesque", 800, "só a inicial maiúscula", -16, (4, 2, 4, 4, 4, 4), "sem serifa, pesada, formas com sotaque", ("Familjen Grotesk", "Gabarito", "Funnel Display")),
]

# nome do clima: fundo, tinta, cor principal, apoio, ponteiros, o que se vê
CLIMAS = [
    ("tijolo e cal", "#F6F1E8", "#211C19", "#C4432A", "#E8B04A", (3, 2, 2, 4, 2, 4), "quente, viva, fundo claro"),
    ("gelo e cobalto", "#EDF3FA", "#0C1E42", "#1F57F0", "#9CC6FF", (2, 2, 5, 1, 2, 3), "fria, viva, fundo claro"),
    ("barro e linho", "#EFE6DA", "#3B2A21", "#A3683F", "#D8C2A3", (1, 4, 1, 5, 1, 1), "quente, calma, fundo claro, tom sobre tom"),
    ("sinal", "#FFFFFF", "#111111", "#FFD21F", "#111111", (5, 1, 4, 1, 3, 5), "quente, viva, fundo claro, contraste máximo"),
    ("mata", "#EEF1E4", "#16251C", "#2C5A40", "#C7D566", (1, 2, 2, 5, 2, 2), "fria, calma, fundo claro"),
    ("noite e âmbar", "#101B2D", "#F3ECDD", "#E5A13A", "#47647F", (2, 4, 3, 3, 1, 3), "fundo escuro, calma"),
    ("feira", "#FFF2DF", "#2B1330", "#F4476F", "#129C8B", (5, 1, 4, 4, 5, 5), "quente, viva, fundo claro, cores opostas"),
    ("vinho e rosa", "#F7E8E4", "#3A0E1B", "#7B1832", "#E59AA6", (2, 5, 2, 4, 2, 3), "quente, calma, fundo claro, tom sobre tom"),
]

PERGUNTAS = {
    "L": ("A letra", "Em qual destas um cliente reconheceria vocês? E em qual nunca?"),
    "C": ("A cor", "Repare no clima e na quantidade de cada cor, não no tom exato. Qual combina com vocês num dia bom?"),
    "J": ("O jeito", "Que tipo de marca você imagina na porta, no perfil e no papel?"),
}
RODAPE = "Responda com os códigos: até três que combinam e uma que nunca. Isto é pergunta, não é proposta de logo."
CINZA, TINTA, FUNDO = "#8B857D", "#171412", "#F1EFEA"


# --------------------------------------------------------------------------
# Desenho
# --------------------------------------------------------------------------
def _na_caixa(nome, caixa):
    return {"tudo em minúscula": nome.lower(), "tudo em maiúscula": nome.upper()}.get(caixa, nome)


def _escrever(nome, fonte, caixa="só a inicial maiúscula", espaco=0, quebrar=13):
    """O nome como a voz pede; comprido e com mais de uma palavra, vai em duas linhas."""
    if len(nome) <= quebrar or len(nome.split()) < 2:
        return texto(_na_caixa(nome, caixa), fonte, 100, espaco, otico=.5)
    return linhas([_na_caixa(x, caixa) for x in _quebrar(nome)], fonte, "centro", espaco=espaco, otico=.5)


def _encaixar(f, cx, cy, larg, alt, tinta):
    """Mesmo peso visual em todos os quadros: limita largura, altura e quantidade de tinta."""
    f = _forma(f)
    k = min(larg / f.largura, alt / f.altura, (tinta / max(f.area, 1)) ** .5)
    return f.escalar(k, centro=(0, 0)).centralizar(cx, cy)


class _Folha:
    """Folha em pé, para ler no celular: título, pergunta, quadros com código, rodapé."""

    def __init__(self, eixo, colunas, linhas_, qw, qh):
        # tudo em múltiplos de 4: na escala de 1,25 nenhuma borda cai em meio pixel, que viraria um fio claro
        self.c, self.qw, self.qh, self.mg, self.vao, self.topo, self.pe = colunas, qw, qh, 48, 16, 172, 56
        self.W = self.mg * 2 + colunas * qw + (colunas - 1) * self.vao
        self.H = self.topo + linhas_ * (qh + self.pe) + 60
        self.o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.W} {self.H}"><rect width="{self.W}" height="{self.H}" fill="{FUNDO}"/>']
        titulo, pergunta = PERGUNTAS[eixo]
        self.eixo = eixo
        self.escreve(titulo, self.mg, 82, 46, TINTA, APOIO[700])
        self.paragrafo(pergunta, self.mg, 124, 23)
        self.paragrafo(RODAPE, self.mg, self.H - 32, 20, CINZA)

    def escreve(self, t, x, y, tam, cor=TINTA, fonte=ROTULO):
        self.forma(texto(t, fonte, tam, x=x, y=y), cor)

    def paragrafo(self, t, x, y, tam, cor="#5C5650"):
        t_ = texto(t, ROTULO, tam)
        if t_.largura > self.W - 2 * self.mg:
            tam *= (self.W - 2 * self.mg) / t_.largura
        self.escreve(t, x, y, tam, cor)

    def forma(self, f, cor):
        self.o.append(f'<path fill="{cor}" d="{f.d()}"/>')

    def quadro(self, i, fundo="#FFFFFF"):
        """Abre o quadro i e devolve (x, y) do canto."""
        x, y = self.mg + (i % self.c) * (self.qw + self.vao), self.topo + (i // self.c) * (self.qh + self.pe)
        self.o.append(f'<rect x="{x}" y="{y}" width="{self.qw}" height="{self.qh}" fill="{fundo}"/>')
        self.escreve(f"{self.eixo}{i + 1}", x, y + self.qh + 33, 28, TINTA, APOIO[700])
        return x, y

    def salvar(self, saida):
        renderizar("".join(self.o) + "</svg>", saida, largura=round(self.W * 1.25))
        return saida


def folha_letra(nome, fontes, saida):
    """fontes: [(índice em VOZES, arquivo)]. Devolve as vozes que entraram, na ordem dos códigos."""
    prontas = []
    for i, arq in fontes:
        _, _, _, caixa, espaco, *_ = VOZES[i]
        try:
            prontas.append((i, _escrever(nome, arq, caixa, espaco)))
        except ValueError as er:
            print(f"fora da folha: {VOZES[i][1]} ({er})", file=sys.stderr)
    f = _Folha("L", 3, -(-len(prontas) // 3), 352, 224)
    for n, (_, t) in enumerate(prontas):
        x, y = f.quadro(n)
        f.forma(_encaixar(t, x + f.qw / 2, y + f.qh / 2, f.qw * .76, f.qh * .5, 9000), TINTA)
    f.salvar(saida)
    return [i for i, _ in prontas]


def folha_cor(nome, saida):
    f = _Folha("C", 2, 4, 536, 248)
    t = _escrever(nome, APOIO[700], espaco=-10)
    ini = texto(_sigla(nome), APOIO[700], 100)
    for n, (_, fundo, tinta, cor, apoio, *_r) in enumerate(CLIMAS):
        x, y = f.quadro(n, fundo)
        lado = 192                                           # a cor principal ocupa pouco mais de um terço
        bloco = retangulo(x + f.qw - lado, y, lado, f.qh)
        f.forma(bloco, cor)
        letra = ini.escalar(f.qh * 1.5 / ini.altura, centro=(0, 0))
        letra = letra.mover(x + f.qw - lado * .86 - letra.caixa[0], y + f.qh * .2 - letra.caixa[1])
        f.forma(letra & bloco, tinta if cor.upper() == "#FFD21F" else fundo)
        f.forma(retangulo(x, y + f.qh - 16, f.qw - lado, 16), apoio)
        f.forma(_encaixar(t, x + (f.qw - lado) / 2, y + f.qh / 2 - 6, (f.qw - lado) * .74, f.qh * .36, 9000), tinta)
    return f.salvar(saida)


def _sigla(nome):
    """A inicial do nome. Número na frente conta inteiro: 54 Studio é 54, não 5."""
    p = nome.split()[0]
    return p if p.isdigit() and len(p) < 4 else p[0].upper()


def _gesto(nome, fonte):
    """Um gesto possível neste nome, só para mostrar o que é 'nome com gesto'. Não é ideia de logo."""
    t = texto(nome, fonte, 100, otico=.6)
    ls, pri, resto = list(t.letras), nome.strip()[0], Texto(t.letras[1:], t.metricas) if len(t.letras) > 1 else None

    def barra():                                              # o T cobre a palavra, se nada sobe até ele
        longa = alongar(ls[0], ls[-1].caixa[2] - ls[0].caixa[2], "direita", "cima")
        return [longa, resto] if (longa & _forma(resto)).area < 1 else None

    def trilha():                                             # a perna do R ou do K sublinha a palavra
        m = medir_traco(ls[0], corte=.3)["e"]
        y = m * 1.35
        longa = continuar(ls[0], [(t.caixa[2], y)], m * .9, corte=.3)
        r = resto.mover(encostar(longa & retangulo(-50, -200, 3000, 200), resto, m * .6).caixa[0] - resto.caixa[0])
        return [continuar(ls[0], [(r.caixa[2], y)], m * .9, corte=.3), r]

    def travessas():                                          # só no A: sem a travessa, o H deixa de ser H
        visiveis = [c for c in nome if not c.isspace()]
        return [abrir_travessa(l, "tudo") if c == "A" else l for c, l in zip(visiveis, ls)] if len(visiveis) == len(ls) and "A" in visiveis else None

    so_uma = len(nome.split()) == 1 and len(ls) > 2
    for op in [barra] * (pri == "T" and len(ls) > 2) + [trilha] * (pri in "RK" and so_uma) + [travessas]:
        try:
            r = op()
        except ValueError:
            continue
        if r:
            return Forma([c for p in r for c in p.contornos])
    n = len(_sigla(nome))                                     # sempre serve: a inicial cresce e desce da linha
    if len(ls) <= n:
        return _forma(t)
    cabeca = Forma([c for l in ls[:n] for c in l.contornos])
    grande = cabeca.escalar(1.62, centro=(cabeca.caixa[0], cabeca.caixa[1]))
    return Forma(grande.contornos + _forma(encostar(grande, Texto(ls[n:], t.metricas), max(9, t.metricas["haste"] * .7))).contornos)


def jeitos(nome, apoio="", fonte=None):
    """[(rótulo, tipo de logo, ponteiros, Forma)] com o nome em oito jeitos."""
    fonte = fonte or APOIO[700]
    t, p = _escrever(nome, fonte, espaco=-10), [q for q in nome.split() if q.lower() not in ("de", "da", "do", "das", "dos", "e", "&")]
    inicial = _normal(texto(_sigla(nome), fonte, 100))
    quadrado = superelipse(0, 0, 200, 200, 4.4)
    peca = quadrado - _cabe_no_circulo(inicial, 78)
    lado = _forma(texto(nome, fonte, 100, -10, otico=.5)) if len(nome) < 22 else _forma(t)
    alto = max(lado.altura * 1.15, 100)
    simb = (retangulo(0, 0, 47, 47) + retangulo(53, 53, 47, 47) + (superelipse(76.5, 23.5, 47, 47, 2)) + superelipse(23.5, 76.5, 47, 47, 2))
    simb = simb.escalar(alto / 100, centro=(0, 0))
    ao_lado = Forma(simb.contornos + lado.mover(simb.caixa[2] + alto * .32 - lado.caixa[0], simb.centro[1] - lado.centro[1]).contornos)
    nomef = _forma(t)
    w, h = nomef.largura + nomef.altura * .9 + 30, nomef.altura + 74
    tarja = capsula(-w / 2, -h / 2, w, h) - nomef.centralizar(0, 0)
    redondo = inicial
    for em_cima, em_baixo in ((nome, apoio), (nome, ""), (p[-1], "")):
        try:
            redondo = selo(inicial, em_cima.upper(), (em_baixo or "").upper(), APOIO[700], ocupar=.62)
            break
        except ValueError:
            continue
    if len(p) > 1 and not p[0].isdigit():
        m = dict(estudo_monograma([q[0].upper() for q in p[:2]], fonte, trancar=("trançadas em degrau",)))
        juntas = next((m[k] for k in ("haste comum", "trançadas em degrau", "degrau") if m.get(k) is not None), inicial)
        iniciais = ("iniciais juntas", "Monograma", (2, 4, 2, 3, 2, 2), juntas)
    else:
        iniciais = ("inicial numa forma", "Inicial", (3, 1, 4, 2, 3, 3), peca)
    if len(nome.split()) > 1:
        sobra = ("empilhado, em bloco", "Só o nome", (3, 2, 3, 2, 2, 4), linhas(_quebrar(nome), fonte, "bloco"))
    else:
        sobra = ("maiúsculas com ar", "Só o nome", (1, 4, 2, 2, 1, 1), texto(nome.upper(), fonte, 100, 190))
    return [
        ("o nome e mais nada", "Só o nome", (2, 3, 3, 3, 2, 2), t),
        ("o nome com um gesto", "Só o nome, com um gesto", (2, 3, 4, 4, 3, 3), _gesto(nome, fonte)),
        ("símbolo ao lado do nome", "Combinada", (3, 1, 3, 2, 2, 3), ao_lado),
        ("só a inicial", "Inicial", (3, 3, 4, 2, 2, 4), inicial),
        iniciais,
        ("selo redondo", "Emblema, de preferência como versão", (2, 2, 1, 4, 3, 3), redondo),
        sobra,
        ("nome dentro de uma forma", "Combinada, com o nome em negativo", (4, 1, 3, 2, 3, 5), tarja),
    ]


def folha_jeito(nome, apoio, saida):
    js = jeitos(nome, apoio)
    f = _Folha("J", 2, 4, 536, 248)
    for n, (_, _, _, d) in enumerate(js):
        x, y = f.quadro(n)
        f.forma(_encaixar(d, x + f.qw / 2, y + f.qh / 2, f.qw * .7, f.qh * (.76 if "selo" in js[n][0] else .6), 17000), TINTA)
    f.salvar(saida)
    return js


# --------------------------------------------------------------------------
# Fazer e ler
# --------------------------------------------------------------------------
def _buscar_fontes(pasta):
    """Baixa as doze vozes ao mesmo tempo. O que já está na pasta não desce de novo."""
    from fonte import baixar
    pasta.mkdir(parents=True, exist_ok=True)

    def uma(i):
        familia, peso = VOZES[i][1:3]
        arq = pasta / f"{familia.replace(' ', '')}-{peso}.ttf"
        if not arq.is_file():
            baixar(familia, (peso,), destino=pasta)
        return (i, arq) if arq.is_file() else None
    with ThreadPoolExecutor(6) as ex:
        return [r for r in ex.map(uma, range(len(VOZES))) if r]


def fazer(nome, pasta, apoio="", curto=None):
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    nome = (curto or nome).strip()
    fontes = _buscar_fontes(pasta / "fontes")
    itens = {}
    if fontes:
        for n, i in enumerate(folha_letra(nome, fontes, pasta / "letra.png"), 1):
            voz, familia, peso, caixa, _, pont, visto, irmas = VOZES[i]
            itens[f"L{n}"] = {"o_que": voz, "se_ve": f"{visto}, {caixa}", "fonte": f"{familia} {peso}", "provar_tambem": irmas, "ponteiros": pont}
    else:
        print("sem rede: a folha de letra ficou de fora. As de cor e jeito saem do mesmo jeito.", file=sys.stderr)
    folha_cor(nome, pasta / "cor.png")
    for n, (clima, *cores, pont, visto) in enumerate(CLIMAS, 1):
        itens[f"C{n}"] = {"o_que": clima, "se_ve": visto, "cores": cores, "ponteiros": pont}
    for n, (rot, tipo, pont, _) in enumerate(folha_jeito(nome, apoio, pasta / "jeito.png"), 1):
        itens[f"J{n}"] = {"o_que": rot, "tipo": tipo, "ponteiros": pont}
    (pasta / "cardapio.json").write_text(json.dumps({"nome": nome, "itens": itens}, ensure_ascii=False, indent=1), encoding="utf-8")
    return itens


def _codigos(t, itens):
    cs = [c.strip().upper() for c in (t or "").replace(";", ",").replace(" ", ",").split(",") if c.strip()]
    ruins = [c for c in cs if c not in itens]
    if ruins:
        raise SystemExit(f"Código que não está no cardápio: {', '.join(ruins)}. Existem {', '.join(itens)}.")
    return cs


def ler(pasta, gosto, nunca=""):
    """Texto com a leitura das escolhas. Serve para conversar e para preencher os ponteiros, não para decidir sozinho."""
    itens = json.loads((Path(pasta) / "cardapio.json").read_text(encoding="utf-8"))["itens"]
    sim, nao = _codigos(gosto, itens), _codigos(nunca, itens)
    if not sim:
        raise SystemExit("Mande ao menos um código em --gosto.")
    o = ["# Leitura do cardápio", ""]
    diz = lambda c: f"{c} ({itens[c]['o_que']})"  # noqa: E731
    o += [f"- **Combina:** {', '.join(map(diz, sim))}", f"- **Nunca:** {', '.join(map(diz, nao)) or 'não disse'}", "", "## O que as escolhas têm em comum"]
    for eixo, rot in (("L", "Letra"), ("C", "Cor")):
        tem = [set(itens[c]["se_ve"].split(", ")) for c in sim if c[0] == eixo]
        if not tem:
            continue
        comum, fora = set.intersection(*tem), set().union(*[set(itens[c]["se_ve"].split(", ")) for c in nao if c[0] == eixo], set())
        ordem = [v for v in itens[next(c for c in sim if c[0] == eixo)]["se_ve"].split(", ") if v in comum]
        o.append(f"- **{rot}:** {', '.join(ordem) if ordem else 'nada em comum no desenho: pergunte o que a pessoa viu em cada uma'}"
                 + (" (só uma escolha: confirme)" if len(tem) == 1 else ""))
        so_fora = sorted(fora - set().union(*tem))
        if so_fora:
            o.append(f"- **{rot}, a evitar:** {', '.join(so_fora)}")
    base = [c for c in sim if c[0] != "J"] or sim             # o tipo de logo diz pouco sobre o jeito de ser
    contra = [c for c in nao if c[0] != "J"]
    o += ["", "## Ponteiros (1 a 5)", "", "| | Leitura | Firmeza |", "|---|---|---|"]
    for k, (a, b) in enumerate(PONTEIROS):
        v = [itens[c]["ponteiros"][k] for c in base]
        m = sum(v) / len(v)
        if contra:  # a recusa empurra para o lado oposto, com menos força que a escolha
            r = [itens[c]["ponteiros"][k] for c in contra]
            m = min(5, max(1, m + .25 * (m - sum(r) / len(r))))
        lado = a if m < 2.6 else b if m > 3.4 else "no meio"
        if max(v) - min(v) >= 3:
            firme = f"dividido: {diz(base[v.index(min(v))])} diz {a}, {diz(base[v.index(max(v))])} diz {b}. Pergunte"
        else:
            firme = "fraca" if abs(m - 3) < 1 or len(v) == 1 else "clara"
        o.append(f"| {a} ↔ {b} | {m:.1f}".replace(".", ",") + f", {lado} | {firme} |")
    o += ["", "## Próximo passo"]
    provar = list(dict.fromkeys(f for c in sim if c[0] == "L" for f in itens[c]["provar_tambem"]))
    if provar:
        o.append(f"- **Provar no nome:** {', '.join(provar)}. A fonte do cardápio é só o exemplo da voz; não precisa ser a da logo.")
    tipos = list(dict.fromkeys(itens[c]["tipo"] for c in sim if c[0] == "J"))
    if tipos:
        o.append(f"- **Tipo de logo que a pessoa imagina:** {'; '.join(tipos)}. Confira em `referencias/tipos-de-logo.md` se serve ao nome e aos lugares de uso.")
    if any(c[0] == "C" for c in sim):
        o.append("- **Cor:** leve o clima e a proporção, não os hex. A cor final sai do mundo do cliente e do que está vago na categoria.")
    o.append("- **Cruzar antes de usar:** (1) o que a pessoa escolheu está gasto na categoria? (2) a Brasa pede a mesma coisa? "
             "Se gosto e Brasa discordam, mostre os dois caminhos e diga o que cada um custa.")
    return "\n".join(o) + "\n"


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = a.add_subparsers(dest="cmd", required=True)
    f = s.add_parser("fazer"); f.add_argument("nome"); f.add_argument("--apoio", default="", help="o que faz, em até 3 palavras")
    f.add_argument("--curto", help="nome curto, se o completo passar de 24 letras"); f.add_argument("--em", default="cardapio")
    l = s.add_parser("ler"); l.add_argument("pasta"); l.add_argument("--gosto", required=True); l.add_argument("--nunca", default="")
    n = a.parse_args()
    if n.cmd == "fazer":
        if len(n.curto or n.nome) > 30:
            raise SystemExit("Nome comprido demais para os quadros. Mande a parte que as pessoas falam em --curto.")
        itens = fazer(n.nome, n.em, n.apoio, n.curto)
        print("O que cada código quer dizer (não mostre antes da resposta):")
        for c, i in itens.items():
            print(f"  {c:<4}{i['o_que']:<26}{i.get('fonte') or i.get('tipo') or ' '.join(i['cores'])}")
        print(f"\nFolhas em {n.em}/: " + ", ".join(q.name for q in sorted(Path(n.em).glob("*.png"))))
    else:
        t = ler(n.pasta, n.gosto, n.nunca)
        (Path(n.pasta) / "leitura.md").write_text(t, encoding="utf-8")
        print(t)


if __name__ == "__main__":
    main()
