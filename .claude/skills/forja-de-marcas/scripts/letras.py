#!/usr/bin/env python3
"""
letras.py - a marca que nasce da letra: ler o nome, mexer nas letras, juntar iniciais, fazer selo.

  python letras.py ler "Casa Lume" --fonte fontes/Gloock-400.ttf --saida leitura.png
  python letras.py monograma CL --fontes fontes/*.ttf --saida estudo.png --em estudos
  python letras.py formatos "Casa Lume" --fonte fontes/Gloock-400.ttf --apoio "cerâmica" --saida formatos.png

`ler` aponta onde o nome deixa mexer. `monograma` e `formatos` são folhas de estudo: pontos de partida
numerados para escolher e refinar à mão, não logos prontas. Com --em, cada quadro sai também em SVG.

Como biblioteca (traz junto tudo de forja.py):

    from letras import *
    a = texto("A", "fonte.ttf", 100)
    a = abrir_travessa(a, "esquerda", vao=6)          # vão entre a travessa e a haste
    r = alongar(r, 40, "baixo", "esquerda")           # a haste cresce com a serifa junto
    r = cauda(r, (80, 14))                            # a perna vira uma cauda que afina, sem emenda
    r = continuar(r, [(300, 25), (300, 55), (0, 55)], 15)   # a perna vira um caminho de largura constante
    a, b = trancar(a, b.mover(40, 20), folga=4)       # uma passa por cima, a outra por baixo

Guia de uso e catálogo por letra: referencias/marca-pela-letra.md
"""
from __future__ import annotations

import argparse
import math
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import forja as _f  # noqa: E402
from forja import *  # noqa: E402,F403
from forja import Forma, Texto, _bez, _dist, _extremos_x, _soma, _tangente, _unit, _vezes  # noqa: E402

__all__ = _f.__all__ + ["vaos", "haste", "partes", "puxar", "travessa", "abrir_travessa", "pincel", "em_arco", "selo",
                        "juntar_haste", "trancar", "encaixes", "maior_vazio", "linhas", "alongar", "cauda", "continuar",
                        "medir_traco", "encostar"]

ROTULO = Path(__file__).resolve().parent.parent / "recursos/fontes/Archivo-400.ttf"


# --------------------------------------------------------------------------
# Medir uma letra
# --------------------------------------------------------------------------
def vaos(forma, y):
    """Trechos com tinta na altura y: [(x0, x1), ...]. Serve para achar hastes, travessas e vazios."""
    return _varrer(forma)(y)


def _varrer(forma):
    """O mesmo que `vaos`, com a conta pesada feita uma vez só: use quando for medir muitas alturas."""
    lados = [(p[0], p[1], q[0], q[1]) for pts in forma._poligonos(24) for p, q in zip(pts, pts[1:] + pts[:1]) if p[1] != q[1]]

    def em(y):
        xs = sorted(x0 + (y - y0) * (x1 - x0) / (y1 - y0) for x0, y0, x1, y1 in lados if (y0 <= y < y1) or (y1 <= y < y0))
        return [(a, b) for a, b in zip(xs[::2], xs[1::2]) if b - a > 1e-6]
    return em


def haste(letra, lado="esquerda"):
    """(x0, x1) da haste reta vertical desse lado, ou None se ali a letra é curva ou inclinada."""
    c, n = letra.caixa, 41
    alt, tol = c[3] - c[1], max(.012 * (c[3] - c[1]), .01)
    em = _varrer(letra)
    linhas_ = [em(c[1] + alt * (.18 + .64 * i / (n - 1))) for i in range(n)]
    pares = [(v[0] if lado == "esquerda" else v[-1]) for v in linhas_ if v]
    if len(pares) < n * .6:
        return None
    fora = sorted(p[0] if lado == "esquerda" else p[1] for p in pares)[len(pares) // 2]
    bons = [p for p in pares if abs((p[0] if lado == "esquerda" else p[1]) - fora) <= tol]
    if len(bons) < len(pares) * .45:
        return None
    esp = sorted(p[1] - p[0] for p in bons)[len(bons) // 5]  # a menor espessura que se repete
    if sum(abs(p[1] - p[0] - esp) <= tol for p in bons) < len(pares) * .3 or esp > .45 * alt:
        return None
    return (fora, fora + esp) if lado == "esquerda" else (fora - esp, fora)


def partes(forma):
    """Separa pedaços soltos, cada um com os próprios furos, da esquerda para a direita."""
    if not forma.contornos:
        return []
    dados = [(c, _f._area_contorno(c)) for c in forma.contornos]
    sinal = max(dados, key=lambda d: abs(d[1]))[1] > 0
    fora = [[c, abs(a), [c]] for c, a in dados if (a > 0) == sinal]
    for c, a in dados:
        if (a > 0) != sinal:
            dono = [d for d in fora if d[1] > abs(a) and _dentro(c[0], d[0])]
            if dono:
                min(dono, key=lambda d: d[1])[2].append(c)
    return sorted((Forma(d[2]) for d in fora), key=lambda f: (f.caixa[0], f.caixa[1]))


def _dentro(p, contorno):
    pts, dentro = next(Forma([contorno])._poligonos(12)), False
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        if (y0 > p[1]) != (y1 > p[1]) and p[0] < x0 + (p[1] - y0) * (x1 - x0) / (y1 - y0):
            dentro = not dentro
    return dentro


def maior_vazio(forma, n=72):
    """Maior círculo vazio dentro da caixa da letra: (cx, cy, r). É onde outra letra ou um objeto cabe."""
    import numpy as np
    x0, y0, x1, y1 = forma.caixa
    passo = max(x1 - x0, y1 - y0) / n
    gx, gy = np.arange(x0 + passo / 2, x1, passo), np.arange(y0 + passo / 2, y1, passo)
    tinta, em = np.zeros((len(gy), len(gx)), bool), _varrer(forma)
    for i, y in enumerate(gy):
        for a, b in em(y):
            tinta[i] |= (gx >= a) & (gx <= b)
    bordas = []
    for pts in forma._poligonos(16):  # retas longas entram em pedaços: a distância vale até o meio da haste
        for p, q in zip(pts, pts[1:] + pts[:1]):
            m = max(1, math.ceil(_dist(p, q) / passo))
            bordas += [(p[0] + (q[0] - p[0]) * j / m, p[1] + (q[1] - p[1]) * j / m) for j in range(m)]
    bordas = np.array(bordas)
    Y, X = np.nonzero(~tinta)
    if not len(X):
        return None
    P = np.stack([gx[X], gy[Y]], 1)
    d = np.min(np.hypot(P[:, None, 0] - bordas[None, :, 0], P[:, None, 1] - bordas[None, :, 1]), 1)
    # não deixa o círculo sair da caixa: o vazio precisa ser da letra
    d = np.minimum(d, np.minimum(np.minimum(P[:, 0] - x0, x1 - P[:, 0]), np.minimum(P[:, 1] - y0, y1 - P[:, 1])))
    i = int(d.argmax())
    return float(P[i, 0]), float(P[i, 1]), float(d[i])


# --------------------------------------------------------------------------
# Mexer em uma letra
# --------------------------------------------------------------------------
def puxar(letra, caixa, dx=0.0, dy=0.0):
    """
    Seleção direta: move só os pontos dentro da caixa (x0, y0, x1, y1), com as alças de cada um.
    None em um lado quer dizer "sem limite". Serve para alongar haste, perna, serifa e travessa.
    """
    lim = [(-math.inf if v is None else v) if i < 2 else (math.inf if v is None else v) for i, v in enumerate(caixa)]
    pega = lambda p: lim[0] <= p[0] <= lim[2] and lim[1] <= p[1] <= lim[3]  # noqa: E731
    anda = lambda p, sim: (p[0] + dx, p[1] + dy) if sim else p  # noqa: E731

    def mover(l):
        novos = []
        for ini, segs in l.contornos:
            atual, lista = pega(ini), []
            for s in segs:
                fim = pega(s[-1])
                lista.append(("L", anda(s[1], fim)) if s[0] == "L"
                             else ("C", anda(s[1], atual), anda(s[2], fim), anda(s[3], fim)))
                atual = fim
            novos.append((anda(ini, pega(ini)), lista))
        return Forma(novos, list(l.guias))
    return Texto([mover(l) for l in letra.letras], dict(letra.metricas)) if isinstance(letra, Texto) else mover(letra)


_LADO = {"esquerda": 0, "direita": -1, "baixo": 0, "cima": -1}


def _ponta_livre(letra, ponta, lado):
    """
    Segue um traço, linha por linha, até onde ele termina solto. Devolve a posição e a largura dele em cada altura
    (fração da letra contada a partir da ponta), a inclinação perto da ponta e a faixa de x que a ponta ocupa.
    """
    c, k = letra.caixa, _LADO.get(lado, lado)
    alt, varre = c[3] - c[1], _varrer(letra)
    em = lambda f: (c[3] - alt * f) if ponta == "baixo" else (c[1] + alt * f)  # noqa: E731
    larg = lambda v: v[1] - v[0]  # noqa: E731
    cobre = lambda u, v: min(u[1], v[1]) - max(u[0], v[0])  # noqa: E731

    def seguir(f, v, passo):
        trilha, bom, incl, junta, abre = {f: v}, (f, v), 0.0, False, 1.0
        antes = varre(em(f))
        while -.005 < f + passo < .62:
            f = round(f + passo, 3)
            agora = [w for w in varre(em(f)) if cobre(w, v) > 0]
            if not agora:
                break
            alvo = sum(bom[1]) / 2 + incl * (f - bom[0])  # onde o traço deveria estar, se seguir reto
            w = min(agora, key=lambda w: abs(sum(w) / 2 - alvo))
            # outro traço se junta no caminho da ponta, ou ela se abre em dois logo para dentro: é vértice, pé ou bojo
            if len(agora) > 1 and not junta and larg(v) < 1.6 * larg(trilha[min(trilha)]):
                abre = min(abre, f)
            junta = junta or any(u != v and cobre(u, w) > .003 * alt for u in antes)
            antes, v = [u for u in varre(em(f))], w
            trilha[f] = w
            if .8 < larg(w) / larg(bom[1]) < 1.25:
                if abs(f - bom[0]) >= .03:
                    incl = (sum(w) - sum(bom[1])) / 2 / (f - bom[0])
                    bom = (f, w)
        return trilha, junta, abre

    def vertice(t, f0):  # no N a diagonal entra aos poucos: o traço engorda e, de uma linha para a outra, se parte
        fs = [f for f in sorted(t) if f <= f0 + .46]
        for f1, f2 in zip(fs, fs[1:]):
            g = [larg(t[f]) for f in fs if f0 + .03 <= f <= f1]
            if larg(t[f2]) < .85 * larg(t[f1]) and len(g) > 4 and g[-1] > 1.12 * min(g) and max(abs(u - v) for u, v in zip(g, g[1:])) < .05 * alt:
                return True
        return False
    partidas = [(f, varre(em(f))) for f in (.18, .24, .3, .36, .1)]  # .1 por último: A de travessa baixa
    if isinstance(lado, int):  # braço do meio: vale a altura em que aparecem mais traços
        partidas.sort(key=lambda p: -len(p[1]))
    for inicio, v in partidas:
        if not v or not -len(v) <= k < len(v) or larg(v[k]) > .42 * alt:
            continue
        (desce, junta, _), (sobe, _, abre) = seguir(inicio, v[k], -.01), seguir(inicio, v[k], .01)
        t = {**sobe, **desce}
        f0 = min(t)
        if junta or abre < f0 + .34 or f0 > .3 or vertice(t, f0):
            continue
        incl = lambda p, q: (sum(t[p]) - sum(t[q])) / 2 / (em(p) - em(q))  # noqa: E731,B023
        pares = [(round(f0 + p, 3), round(f0 + q, 3)) for p, q in ((.13, .19), (.16, .22), (.2, .26), (.08, .14), (.25, .32), (.3, .38), (.36, .44), (.42, .5))]
        # as duas bordas andam juntas: em vértice de V, M e N elas se afastam
        bons = [(p, q) for p, q in pares if p in t and q in t and abs(larg(t[p]) - larg(t[q])) < max(.2 * (q - p) * alt, .03 * larg(t[q]))
                and larg(t[q]) < 1.4 * larg(v[k])]
        if not bons:
            continue
        perto = bons[0]
        e, m = larg(t[perto[1]]), incl(*perto)
        # traço de verdade: a inclinação se mantém. Em O, C e S ela muda o tempo todo
        if not any(abs(incl(*o) - m) < (.22 if abs(o[0] - perto[0]) > .1 else .1) and .7 < larg(t[o[1]]) / e < 1.4
                   for o in bons[1:] if abs(o[0] - perto[0]) > .045):
            continue
        fim = [(f, t[f]) for f in sorted(t) if f <= f0 + .13]
        reto = lambda f: sum(t[perto[0]]) / 2 + m * (em(f) - em(perto[0]))  # noqa: E731,B023
        sobra = max(max(reto(f) - e / 2 - w[0], w[1] - reto(f) - e / 2) for f, w in fim)
        if sobra > max(.8 * e, .24 * alt) or larg(fim[-1][1]) > 1.7 * e:
            continue
        # borda reta manda: em braço que abre na ponta o meio do traço desvia, mas a barra continua deitada
        trecho = [w for f, w in t.items() if perto[0] <= f <= max(perto[1], perto[0] + .08)]
        reta = any(max(w[i] for w in trecho) - min(w[i] for w in trecho) < .0015 * alt for i in (0, 1))
        m = 0.0 if reta or abs(m) < .03 else m
        folga = alt * (.015 + .02 * abs(m))
        return {"trilha": t, "f0": f0, "e": e, "m": m, "reta": reta, "em": em, "alt": alt,
                "x0": min(w[0] for _, w in fim) - folga, "x1": max(w[1] for _, w in fim) + folga}
    raise ValueError("A ponta desse traço não está livre.")


def _de_lado(fn, letra, ponta, *a, **k):
    """Ponta 'direita' ou 'esquerda' (pé do L, braço do E, barra do T): gira, faz e desgira."""
    g, p = (90, "baixo") if ponta == "direita" else (90, "cima")
    return fn(_forma(letra).girar(g, (0, 0)), *a, ponta=p, **k).girar(-g, (0, 0))


def alongar(letra, quanto, ponta="baixo", lado="esquerda", so_reta=False, _deitado=False):
    """
    Alonga uma haste, perna ou braço pela ponta livre, na direção do próprio traço e com a serifa junto.
    ponta: 'baixo', 'cima', 'direita' ou 'esquerda'. lado: qual traço, se houver mais de um ('esquerda',
    'direita', 'cima', 'baixo' ou o número, contando da esquerda ou de baixo). so_reta=True recusa diagonais.
    Dá erro se ali não há ponta livre (a curva do B ou o pé do L estão no caminho).
    """
    if ponta in ("direita", "esquerda"):
        return _de_lado(alongar, letra, ponta, quanto, lado=lado, so_reta=so_reta, _deitado=True)
    t = _ponta_livre(letra, ponta, lado)
    if _deitado and abs(t["m"]) < .1:  # braço de letra, até 6 graus: o olho espera uma linha na horizontal
        t["m"] = 0.0
    if t["m"] and so_reta:
        raise ValueError("Esse traço é inclinado.")
    d = quanto if ponta == "baixo" else -quanto
    y = t["em"](t["f0"] + .15)
    fino = None if t["m"] else _mais_fino(t)
    if fino:  # braço que engorda na ponta: emenda no lugar mais fino, com espessura igual, e leva a ponta inteira
        corte, (e0, e1) = fino
        y, f, g = t["em"](corte), _forma(letra), 2 * t["alt"]
        ate = [w for q, w in t["trilha"].items() if q <= corte]
        x0, x1 = min(w[0] for w in ate) - .5, max(w[1] for w in ate) + .5
        fora = retangulo(x0, y if ponta == "baixo" else y - g, x1 - x0, g)
        return unir([f - fora, retangulo(e0, min(y, y + d) - .02, e1 - e0, abs(d) + .04), (f & fora).mover(0, d)])
    caixa = (t["x0"], y, t["x1"], None) if ponta == "baixo" else (t["x0"], None, t["x1"], y)
    return puxar(letra, caixa, t["m"] * d, d)


def _mais_fino(t):
    """Onde emendar um traço que engorda na ponta: (altura, bordas) do trecho mais fino. None se ele já tem largura igual."""
    tr, f0 = t["trilha"], t["f0"]
    larg = lambda f: tr[f][1] - tr[f][0]  # noqa: E731
    onde = min(tr, key=lambda f: abs(f - f0 - .15))
    firmes = [f for f in tr if f >= f0 + .08 and all(round(f + h, 3) in tr and abs(larg(round(f + h, 3)) - larg(f)) < .03 * larg(f) for h in (-.02, .02))]
    if not firmes:
        return None
    menor = min(map(larg, firmes))
    corte = min(f for f in firmes if larg(f) <= 1.02 * menor)
    return (corte, tr[corte]) if larg(onde) > 1.04 * menor else None


def medir_traco(letra, ponta="baixo", lado="direita", corte=.2, _deitado=False):
    """
    Mede um traço solto na altura do corte (de 0 a 1, da ponta para dentro da letra), em esquadro com ele.
    Devolve {"x", "y": o meio do traço, "dx", "dy": para onde ele vai, "e": a espessura, "p", "q": as duas bordas}.
    """
    if ponta in ("direita", "esquerda"):
        m = medir_traco(_forma(letra).girar(90, (0, 0)), "baixo" if ponta == "direita" else "cima", lado, corte, True)
        volta = lambda v: (v[1], -v[0])  # noqa: E731
        (x, y), (dx, dy) = volta((m["x"], m["y"])), volta((m["dx"], m["dy"]))
        return {"x": x, "y": y, "dx": dx, "dy": dy, "e": m["e"], "p": volta(m["p"]), "q": volta(m["q"])}
    t = _ponta_livre(letra, ponta, lado)
    tr, alt, s = t["trilha"], t["alt"], 1 if ponta == "baixo" else -1
    topo = t["f0"]  # até onde o traço corre sozinho: acima disso ele já entrou no bojo ou na travessa
    while round(topo + .01, 3) in tr and (topo < t["f0"] + .13 or tr[round(topo + .01, 3)][1] - tr[round(topo + .01, 3)][0] < 1.22 * t["e"]):
        topo = round(topo + .01, 3)
    f = min(t["f0"] + corte, topo - .03)
    while f > t["f0"] + .04:  # desce até achar um lugar em que as duas bordas correm juntas
        m = _esquadro(letra, tr, t["em"], alt, min(tr, key=lambda g: abs(g - f)), topo, s, t["reta"])  # noqa: B023
        if m:
            break
        f -= .02
    else:
        raise ValueError("Esse traço é curto demais para receber uma emenda.")
    x, y, d, e = m
    if _deitado and abs(d[0]) < .1:
        d = (0.0, float(s))
    r = (d[1] * e / 2, -d[0] * e / 2)
    return {"x": x, "y": y, "dx": d[0], "dy": d[1], "e": e, "p": (x - r[0], y - r[1]), "q": (x + r[0], y + r[1])}


def _esquadro(letra, tr, em, alt, onde, topo, s, reta=False):
    """Mede o traço em pé, de borda a borda. Devolve (x, y, direção, espessura), ou None se ali ele não corre sozinho."""
    if reta:  # uma das bordas já está em esquadro: o traço também está
        w = [tr.get(round(onde + h, 3)) for h in (-.02, 0, .02)]
        if None in w or min(max(v[i] for v in w) - min(v[i] for v in w) for i in (0, 1)) > .0015 * alt:
            return None
        e = w[1][1] - w[1][0]
        abre = (w[2][1] - w[2][0]) - (w[0][1] - w[0][0])
        return None if abs(abre) > .12 * e + .008 * alt else (sum(w[1]) / 2, em(onde), (0.0, float(s)), e)
    a, b = (min(tr, key=lambda f: abs(f - v)) for v in (onde - .05, min(onde + .05, topo - .01)))
    if a == b:
        return None
    d = _unit(((sum(tr[a]) - sum(tr[b])) / 2 / (em(a) - em(b)) * s, s))
    x, y, e = sum(tr[onde]) / 2, em(onde), (tr[onde][1] - tr[onde][0]) * abs(d[1])
    d0, e0 = d, e
    for _ in range(4):
        v = _varrer(_forma(letra).girar(90 - math.degrees(math.atan2(d[1], d[0])), (x, y)))
        w = [min(v(y + h * alt), key=lambda q: abs(sum(q) / 2 - x), default=None) for h in (-.02, 0, .02)]  # noqa: B023
        if None in w:
            return None
        anda, vira, e = sum(w[1]) / 2 - x, (sum(w[2]) - sum(w[0])) / 2 / (.04 * alt), w[1][1] - w[1][0]
        abre = (w[2][1] - w[2][0]) - (w[0][1] - w[0][0])
        if abs(anda) > .25 * e0 or abs(vira) > .25 or abs(abre) > .12 * e0 + .008 * alt or not .85 < e / e0 < 1.18:
            return None
        x, y = x + anda * d[1], y - anda * d[0]
        d = _unit((d[0] + vira * d[1], d[1] - vira * d[0]))
    return (x, y, d, e) if d[0] * d0[0] + d[1] * d0[1] > .985 else None


def cauda(letra, ate, ponta="baixo", lado="direita", corte=.25, fim=0.0, chegada=None, forca=(.36, .42), meio=.8):
    """
    Troca a ponta de um traço por uma cauda que nasce com a mesma direção e a mesma largura dele.

    ate       (dx, dy): onde a cauda termina, a partir do corte
    corte     altura do corte, de 0 a 1, medida da ponta para dentro da letra
    fim       largura na ponta; 0 termina em bico
    chegada   ângulo em que a cauda chega (0 = para a direita, -90 = subindo). Padrão: subindo de leve
    forca     quanto a curva segue reto na saída e na chegada
    meio      largura no meio do caminho, em relação à do traço. Letra de muito contraste pede .5 a .6
    """
    letra, c = _cortar(letra, ponta, lado, corte)
    x, y, vai = c["x"], c["y"], math.hypot(*ate)
    fx, fy = x + ate[0], y + ate[1]
    r = math.radians(chegada if chegada is not None else (-25 if ate[0] >= 0 else -155))
    d = (f"M{x:.5f} {y:.5f}C{x + c['dx'] * vai * forca[0]:.4f} {y + c['dy'] * vai * forca[0]:.4f} "
         f"{fx - math.cos(r) * vai * forca[1]:.4f} {fy - math.sin(r) * vai * forca[1]:.4f} {fx:.4f} {fy:.4f}")
    return _soldar(letra, c, pincel(d, [(0, c["e"]), (.06, c["e"]), (.5, c["e"] * meio), (1, fim)]))


def continuar(letra, pontos, raio, ponta="baixo", lado="direita", corte=.2, fim="reta"):
    """
    O traço segue por um caminho de retas e arcos, com a mesma largura: trilha, rua, rio, cabo, linha de costura.

    pontos  [(x, y), ...] em coordenadas da folha. O traço segue reto até a altura (ou o x) do primeiro
            ponto, dobra e passa pelos demais
    raio    raio das curvas, medido no meio do traço. Uma volta de retorno pede metade da distância entre as retas
    fim     'reta', 'redonda' ou 'quadrada'
    """
    letra, c = _cortar(letra, ponta, lado, corte)
    (ax, ay), x, y, dx, dy = pontos[0], c["x"], c["y"], c["dx"], c["dy"]
    k = (ay - y) / dy if abs(dy) >= abs(dx) else (ax - x) / dx
    if k <= 0:
        raise ValueError("O primeiro ponto fica antes do corte: leve-o mais para fora da letra.")
    dobra = (x + dx * k, y + dy * k)
    limpo = [(x, y), dobra] + [tuple(p) for p in pontos[_dist(dobra, pontos[0]) < .6 * c["e"]:]]
    tronco = traco(_filetes(limpo, raio), c["e"])
    if fim != "reta":
        (px, py), (qx, qy) = limpo[-1], limpo[-2]
        ux, uy = _unit((px - qx, py - qy))
        bola = circulo(px, py, c["e"] / 2) if fim == "redonda" else traco([(px - ux, py - uy), (px + ux * c["e"] / 2, py + uy * c["e"] / 2)], c["e"])
        tronco = tronco + bola
    return _soldar(letra, c, tronco)


def _cortar(letra, ponta, lado, corte):
    """Tira a ponta de um traço com um corte em esquadro. Devolve a letra cortada e as medidas do corte."""
    c = medir_traco(letra, ponta, lado, corte)
    letra, x, y, dx, dy = _forma(letra), c["x"], c["y"], c["dx"], c["dy"]
    g = 4 * max(letra.largura, letra.altura)
    fora = poligono([(x - dy * g, y + dx * g), (x + dy * g, y - dx * g), (x + dy * g + dx * g, y - dx * g + dy * g),
                     (x - dy * g + dx * g, y + dx * g + dy * g)])
    alvo = (x + dx * .3 * c["e"], y + dy * .3 * c["e"])
    for p in partes(letra & fora):  # só o pedaço desse traço, mesmo que o corte passe por outros
        if any(u <= alvo[0] <= v for u, v in vaos(p, alvo[1])):
            letra = letra - (p.deslocar(.05, "vivo") & fora)
            break
    return letra, c


def _soldar(letra, c, tronco):
    """Junta o traço novo ao corte. As bordas dele já nascem nos dois cantos do corte, então não há degrau."""
    z, dx, dy = min(1.0, .15 * c["e"]), c["dx"], c["dy"]
    m = c["e"] / 2 - z
    cunha = poligono([(c["x"] + k * dy * m + h * dx * z, c["y"] - k * dx * m + h * dy * z) for k, h in ((-1, -2), (1, -2), (1, 2), (-1, 2))])
    f, novos = unir([letra, cunha, tronco]), []
    for ini, segs in f.contornos:  # tira o nó que sobra quando a emenda é quase reta
        segs, i = list(segs), 0
        while i < len(segs) and len(segs) > 3:
            antes, no, depois = segs[i - 2][-1], segs[i - 1][-1], segs[i][-1]
            if segs[i - 1][0] == segs[i][0] == "L" and min(_dist(no, c["p"]), _dist(no, c["q"])) < .15:
                u = _unit((depois[0] - antes[0], depois[1] - antes[1]))
                if abs((no[0] - antes[0]) * u[1] - (no[1] - antes[1]) * u[0]) < .12:
                    if i:
                        segs[i - 1:i + 1] = [("L", depois)]
                    else:
                        segs, ini = [("L", depois)] + segs[1:-1], antes
                    continue
            i += 1
        novos.append((ini, segs))
    return Forma(novos, list(f.guias))


def _filetes(pontos, raio):
    """Linha quebrada com os cantos em arco de círculo, como `d` de SVG."""
    d = f"M{pontos[0][0]:.4f} {pontos[0][1]:.4f}"
    for i in range(1, len(pontos) - 1):
        p, a, c = pontos[i], pontos[i - 1], pontos[i + 1]
        u, v = _unit(_f._sub(p, a)), _unit(_f._sub(c, p))
        ang = math.acos(max(-1, min(1, u[0] * v[0] + u[1] * v[1])))
        if ang < math.radians(1):
            continue
        t = min(raio * math.tan(ang / 2), _dist(a, p) * (.5 if i > 1 else .98), _dist(p, c) * (.5 if i < len(pontos) - 2 else .98))
        r = t / math.tan(ang / 2)
        h = 4 / 3 * math.tan(ang / 4) * r
        e, s = _f._sub(p, _vezes(u, t)), _soma(p, _vezes(v, t))
        q, w = _soma(e, _vezes(u, h)), _f._sub(s, _vezes(v, h))
        d += "L{:.4f} {:.4f}C{:.4f} {:.4f} {:.4f} {:.4f} {:.4f} {:.4f}".format(*e, *q, *w, *s)
    return d + f"L{pontos[-1][0]:.4f} {pontos[-1][1]:.4f}"


def travessa(letra):
    """
    Acha a travessa (o traço entre duas hastes, como em A e H). Devolve
    {"y0", "y1", "esquerda": (x em cima, x embaixo), "direita": (...)} ou None.
    """
    c, n = letra.caixa, 240
    alt = c[3] - c[1]
    ys, linha = [c[1] + alt * (i + .5) / n for i in range(n)], _varrer(letra)
    q = [len(linha(y)) for y in ys]
    i, achados = 0, []
    while i < n:
        j = i
        while j + 1 < n and (q[j + 1] == 1) == (q[i] == 1):
            j += 1
        if q[i] == 1 and i > 2 and j < n - 3 and min(q[i - 1], q[i - 3], q[j + 1], q[j + 3]) >= 2 and j - i < n * .3:
            achados.append((i, j))
        i = j + 1
    if not achados:
        return None
    i, j = min(achados, key=lambda a: abs((a[0] + a[1]) / 2 / n - .58))

    def borda(a, b):  # refina a linha em que o traço começa: a está fora dele, b está dentro
        for _ in range(18):
            m = (a + b) / 2
            a, b = (a, m) if len(linha(m)) == 1 else (m, b)
        return a
    y0, y1 = borda(ys[i - 1], ys[i]), borda(ys[j + 1], ys[j])
    cima, baixo = linha(y0 - alt * .002), linha(y1 + alt * .002)
    return {"y0": y0, "y1": y1, "esquerda": (cima[0][1], baixo[0][1]), "direita": (cima[1][0], baixo[1][0])}


def abrir_travessa(letra, lado="tudo", vao=None):
    """
    Corta a travessa de A ou H. lado: 'tudo' tira inteira; 'esquerda', 'direita' ou 'dois' abre só um vão
    junto da haste (corte de estêncil). vao: largura do corte; padrão, a espessura da própria travessa.
    """
    t = travessa(letra)
    if not t:
        raise ValueError("Não achei travessa nessa letra. Recorte com poligono([...]) no lugar certo.")
    f = (t["y1"] - t["y0"]) * .01 + .02
    y0, y1, (ea, eb), (da, db) = t["y0"] - f, t["y1"] + f, t["esquerda"], t["direita"]
    v = vao if vao is not None else max(t["y1"] - t["y0"], .03 * letra.altura)
    corte = {"tudo": [[(ea, y0), (da, y0), (db, y1), (eb, y1)]],
             "esquerda": [[(ea, y0), (ea + v, y0), (eb + v, y1), (eb, y1)]],
             "direita": [[(da - v, y0), (da, y0), (db, y1), (db - v, y1)]]}
    corte["dois"] = corte["esquerda"] + corte["direita"]
    if lado not in corte:
        raise ValueError("lado: 'tudo', 'esquerda', 'direita' ou 'dois'")
    r = Forma(list(letra.contornos), list(letra.guias))
    for p in corte[lado]:
        r = r - poligono(p)
    return r


def _pchip(pares):
    """Interpolação suave que não passa do ponto: a largura cresce e diminui sem barriga."""
    xs, ys = [p[0] for p in pares], [p[1] for p in pares]
    n = len(xs)
    d = [(ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]) for i in range(n - 1)]
    m = [d[0]] + [0 if a * b <= 0 else 2 * a * b / (a + b) for a, b in zip(d, d[1:])] + [d[-1]]

    def f(x):
        i = max(0, min(n - 2, sum(x >= v for v in xs) - 1))
        h = xs[i + 1] - xs[i]
        t = (x - xs[i]) / h
        return ((1 + 2 * t) * (1 - t) ** 2 * ys[i] + t * (1 - t) ** 2 * h * m[i]
                + t * t * (3 - 2 * t) * ys[i + 1] + t * t * (t - 1) * h * m[i + 1])
    return f


def pincel(d, larguras, ponta="reta", tolerancia=None):
    """
    Traço de largura variável ao longo de um caminho aberto (d de SVG): caudas, laços, ligações entre letras.

    larguras  [0, 9, 2]                  espaçadas por igual do começo ao fim
              [(0, 2), (.4, 11), (1, 0)] posição (0 a 1) e largura
              ("pena", 12, 1.5, 30)      pena chata: grossa, fina e ângulo. Combina com letra de alto contraste
    ponta     'reta' ou 'redonda'. Largura 0 na ponta termina em bico.
    """
    from fontTools.pens.recordingPen import RecordingPen
    from fontTools.svgLib.path import parse_path
    pen = RecordingPen()
    parse_path(d, pen)
    P, T, atual = [], [], None
    for op, a in pen.value:
        if op == "moveTo":
            if P:
                raise ValueError("Um caminho por pincel: chame uma vez para cada traço")
            atual = a[0]
            continue
        if op == "lineTo":
            c = (atual, _soma(atual, _vezes(_f._sub(a[0], atual), 1 / 3)), _soma(atual, _vezes(_f._sub(a[0], atual), 2 / 3)), a[0])
        elif op == "curveTo":
            c = (atual, *a)
        elif op == "qCurveTo":
            q = a[0]
            c = (atual, _soma(atual, _vezes(_f._sub(q, atual), 2 / 3)), _soma(a[-1], _vezes(_f._sub(q, a[-1]), 2 / 3)), a[-1])
        else:
            continue
        n = 40
        for i in range(0 if not P else 1, n + 1):
            t = i / n
            P.append(_bez(*c, t))
            u = [_vezes(_f._sub(c[k + 1], c[k]), w) for k, w in enumerate(((1 - t) ** 2, 2 * t * (1 - t), t * t))]
            v = _soma(_soma(u[0], u[1]), u[2])
            T.append(_unit(v) if math.hypot(*v) > 1e-9 else (T[-1] if T else _unit(_f._sub(c[3], c[0]))))
        atual = c[3]
    s = [0.0]
    for a, b in zip(P, P[1:]):
        s.append(s[-1] + _dist(a, b))
    if s[-1] <= 0:
        return Forma()
    if larguras[0] == "pena":
        _, grossa, fina, ang = larguras
        bruta = [math.hypot(grossa * math.sin(math.atan2(t[1], t[0]) - math.radians(ang)),
                            fina * math.cos(math.atan2(t[1], t[0]) - math.radians(ang))) for t in T]
        larg = []
        for v in s:  # a largura muda aos poucos: sem isso a curva fechada ganha uma quina
            pesos = [math.exp(-((w - v) / (1.1 * grossa)) ** 2) for w in s]
            larg.append(sum(a * b for a, b in zip(pesos, bruta)) / sum(pesos))
    else:
        pares = ([tuple(p) for p in larguras] if isinstance(larguras[0], (tuple, list))
                 else [(i / (len(larguras) - 1), w) for i, w in enumerate(larguras)] if len(larguras) > 1
                 else [(0, larguras[0]), (1, larguras[0])])
        f = _pchip(sorted(pares))
        larg = [max(0.0, f(v / s[-1])) for v in s]
    esq = [(p[0] - t[1] * w / 2, p[1] + t[0] * w / 2) for p, t, w in zip(P, T, larg)]
    dire = [(p[0] + t[1] * w / 2, p[1] - t[0] * w / 2) for p, t, w in zip(P, T, larg)]
    # um pedaço novo a cada meia-volta, para o laço que passa por cima de si mesmo somar em vez de vazar
    cortes, giro = [0], 0.0
    for i in range(1, len(T)):
        giro += abs(math.degrees(math.atan2(T[i - 1][0] * T[i][1] - T[i - 1][1] * T[i][0], T[i - 1][0] * T[i][0] + T[i - 1][1] * T[i][1])))
        if giro > 150:
            cortes.append(i)
            giro = 0.0
    if len(P) - 1 - cortes[-1] < 3 and len(cortes) > 1:
        cortes.pop()
    pecas = []
    for i, j in zip(cortes, cortes[1:] + [len(P) - 1]):
        i0 = max(0, i - 1)
        volta = esq[i0:j + 1] + dire[i0:j + 1][::-1]
        limpa = [q for k, q in enumerate(volta) if _dist(q, volta[k - 1]) > 1e-6]
        if len(limpa) > 2:
            pecas.append(Forma([(limpa[0], [("L", q) for q in limpa[1:]] + [("L", limpa[0])])]))
    r = unir(pecas).suavizar(tolerancia if tolerancia is not None else .0003 * s[-1] + .001 * max(larg))
    if ponta == "redonda":
        r = unir([r] + [circulo(*P[k], larg[k] / 2) for k in (0, -1) if larg[k] > .05])
    r.guias = []
    return r


# --------------------------------------------------------------------------
# Texto em arco e selo
# --------------------------------------------------------------------------
def em_arco(conteudo, fonte, tamanho, cx, cy, r, centro=-90, espaco=60, por_dentro=False, eixos=None):
    """
    Texto apoiado em um círculo. r é o raio da linha de base.
    Em cima: centro=-90. Embaixo, legível sem virar o papel: centro=90, por_dentro=True.
    """
    t = conteudo if isinstance(conteudo, Texto) else texto(conteudo, fonte, tamanho, espaco, eixos)
    h = t.metricas.get("altura_maiuscula") or t.altura
    base, meio, letras = t.metricas.get("linha_base", 0), t.centro[0], []
    rm = r - h / 2 if por_dentro else r + h / 2  # mede no meio da letra: nem aberto em cima, nem apertado embaixo
    for l in t.letras:
        x = l.centro[0]
        g = math.degrees((x - meio) / rm)
        g = centro - g if por_dentro else centro + g
        p = l.mover(-x, -base + (r if por_dentro else -r)).girar(g - 90 if por_dentro else g + 90, (0, 0))
        letras.append(p.mover(cx, cy))
    return Texto(letras, {**t.metricas, "linha_base": cy})


def _graus(t, r, por_dentro):
    h = t.metricas.get("altura_maiuscula") or t.altura
    return math.degrees(t.largura / (r - h / 2 if por_dentro else r + h / 2))


def selo(miolo, em_cima, em_baixo="", fonte=None, r=100.0, faixa=None, fio=None, espaco=120, separador="ponto",
         ocupar=.8, eixos=None):
    """
    Selo redondo: miolo no centro, texto em cima e embaixo, fio por fora e por dentro.

    miolo      Forma (símbolo, inicial, monograma) ou None
    faixa      largura da faixa do texto; padrão .3 do raio
    fio        espessura dos fios; padrão .018 do raio; 0 tira os fios
    separador  'ponto', None ou uma Forma pequena, repetida nos dois lados
    ocupar     quanto do círculo de dentro o miolo usa (0 a 1)
    """
    faixa, fio = faixa or .3 * r, .018 * r if fio is None else fio
    tam, alvo, folga = faixa, faixa * .42, 14.0  # o texto ocupa 42% da faixa
    cima = texto(em_cima, fonte, 100, espaco, eixos)
    k = alvo / (cima.metricas["altura_maiuscula"] or cima.altura)
    tam = 100 * k
    rb = r - fio - (faixa - fio) / 2
    while True:
        a = texto(em_cima, fonte, tam, espaco, eixos)
        b = texto(em_baixo, fonte, tam, espaco, eixos) if em_baixo else None
        h = a.metricas["altura_maiuscula"] or a.altura
        usado = _graus(a, rb - h / 2, False) + (_graus(b, rb + h / 2, True) if b else 0)
        if usado <= 360 - 2 * folga - (20 if separador else 0):
            break
        tam *= .97
        if h < .085 * r:
            raise ValueError("Texto longo demais para o selo: corte palavras ou aumente a faixa.")
    pecas = [em_arco(a, None, tam, 0, 0, rb - h / 2)]
    if b:
        pecas.append(em_arco(b, None, tam, 0, 0, rb + h / 2, centro=90, por_dentro=True))
    if separador is not None:
        g0 = _graus(a, rb - h / 2, False) / 2
        g1 = _graus(b, rb + h / 2, True) / 2 if b else 0
        meio = g0 + (180 - g0 - g1) / 2  # no meio do vão entre os dois textos
        for g in ((-90 + meio), (-90 - meio)) if b else (90,):
            x, y = rb * math.cos(math.radians(g)), rb * math.sin(math.radians(g))
            pecas.append(circulo(x, y, .11 * alvo + .012 * r) if separador == "ponto"
                         else separador.ajustar(altura=alvo * .8).centralizar(x, y))
    if fio:
        pecas += [anel(0, 0, r, fio), anel(0, 0, r - faixa, fio)]
    if miolo is not None:
        x0, y0, x1, y1 = miolo.caixa
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        longe = max(math.hypot(px - cx, py - cy) for pts in miolo._poligonos(8) for px, py in pts)
        pecas.append(miolo.escalar((r - faixa - fio) * ocupar / longe, centro=(cx, cy)).centralizar(0, 0))
    return Forma([c for p in pecas for c in p.contornos])


# --------------------------------------------------------------------------
# Juntar letras
# --------------------------------------------------------------------------
def juntar_haste(a, b):
    """A haste direita de `a` vira a haste esquerda de `b`. Devolve uma Forma, ou None se não houver haste."""
    ha, hb = haste(a, "direita"), haste(b, "esquerda")
    if not ha or not hb:
        return None
    return _forma(a) + _forma(b).mover((ha[0] + ha[1]) / 2 - (hb[0] + hb[1]) / 2)


def trancar(a, b, folga, frente="ab"):
    """
    Entrelaça duas formas sobrepostas: em cada cruzamento uma passa na frente e a outra abre um vão.
    `frente` diz quem fica na frente em cada cruzamento, de cima para baixo ("ab" alterna; "aab" repete).
    Devolve (a, b) já recortadas.
    """
    a, b = _forma(a), _forma(b)
    cruz = sorted(partes(a & b), key=lambda p: (round(p.centro[1], 1), p.centro[0]))
    tira_b, tira_a = partes(a.deslocar(folga, "vivo") & b), partes(b.deslocar(folga, "vivo") & a)
    corta_a, corta_b = [], []
    for i, c in enumerate(cruz):
        if c.area < 1e-3 * min(a.area, b.area):
            continue
        da_frente = frente[i % len(frente)]
        for p in (tira_b if da_frente == "a" else tira_a):
            if (p & c).area > .5 * c.area:
                (corta_b if da_frente == "a" else corta_a).append(p)
    for p in corta_a:
        a = a - p
    for p in corta_b:
        b = b - p
    return a, b


def _atravessa(c, pa, pb, x=0.0, y=0.0):
    """
    Verdadeiro quando um traço passa mesmo por cima do outro: andando na borda do cruzamento, ela troca de dono
    quatro vezes (a, b, a, b). Com duas trocas as letras só se encostam, e o vão vira um recorte sem sentido.
    """
    def em(q, polis):
        dentro = False
        for pts in polis:
            for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
                if (y0 > q[1]) != (y1 > q[1]) and q[0] < x0 + (q[1] - y0) * (x1 - x0) / (y1 - y0):
                    dentro = not dentro
        return dentro
    trechos, pts = [], next(c._poligonos(5))
    fora = 1 if sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(pts, pts[1:] + pts[:1])) > 0 else -1
    for p, q in zip(pts, pts[1:] + pts[:1]):
        d = _dist(p, q)
        if d < 1e-6:
            continue
        m = ((p[0] + q[0]) / 2 + fora * .05 * (q[1] - p[1]) / d, (p[1] + q[1]) / 2 - fora * .05 * (q[0] - p[0]) / d)
        na, nb = em(m, pa), em((m[0] - x, m[1] - y), pb)
        if na != nb:  # do lado de fora ainda é tinta de b: a borda era de a
            dono = "a" if nb else "b"
            if trechos and trechos[-1][0] == dono:
                trechos[-1][1] += d
            else:
                trechos.append([dono, d])
    total = sum(t[1] for t in trechos) or 1
    donos = [t[0] for t in trechos if t[1] > .04 * total]
    return sum(u != v for u, v in zip(donos, donos[1:] + donos[:1])) == 4


def _mossas(cortada, original, folga):
    """
    Defeitos que o corte criou e que se veem de perto: degrau (aresta curta entre duas viradas opostas, onde o vão
    passou rente à borda da letra) e farpa (ponta nova muito aguda). Devolve (degraus, farpas).
    """
    velhos = {(round(x, 1), round(y, 1)) for ini, segs in original.contornos for x, y in [ini] + [g[-1] for g in segs]}
    novo = lambda q: not any((round(q[0] + i * .1, 1), round(q[1] + j * .1, 1)) in velhos for i in (-1, 0, 1) for j in (-1, 0, 1))
    lado = 1 if sum(p[0] * q[1] - q[0] * p[1] for pts in cortada._poligonos(3) for p, q in zip(pts, pts[1:] + pts[:1])) > 0 else -1
    degraus = farpas = 0
    for ini, segs in cortada.contornos:
        pts = [ini] + [g[-1] for g in segs]
        arestas = [(p, g) for p, g in zip(pts, segs) if _dist(p, g[-1]) > .05]
        if _dist(pts[-1], ini) > .05:
            arestas.append((pts[-1], ("L", ini)))
        viradas = []
        for k, (p, g) in enumerate(arestas):  # virada no começo de cada aresta: positiva é canto para fora
            (x0, y0), (x1, y1) = _tangente(*arestas[k - 1], True), _tangente(p, g, False)
            viradas.append(lado * math.degrees(math.atan2(x0 * y1 - y0 * x1, x0 * x1 + y0 * y1)))
        for k, (p, g) in enumerate(arestas):
            a, b = viradas[k], viradas[(k + 1) % len(arestas)]
            if _dist(p, g[-1]) < 1.5 * folga and a * b < 0 and min(abs(a), abs(b)) > 25 and (novo(p) or novo(g[-1])):
                degraus += 1
            if a > 145 and novo(p):
                farpas += 1
    return degraus, farpas


def encaixes(a, b, folga, dx=(.1, .9), dy=(-15, 60), passo=7, quantos=1):
    """
    Procura onde duas letras se entrelaçam bem e devolve [(nota, a, b), ...], da melhor para a pior.
    dx em larguras de `a`, dy em unidades. Bom encaixe: um a três cruzamentos de verdade (um traço entra de um lado
    do outro e sai do lado oposto), nenhum caco, as duas legíveis.
    """
    a, b = _forma(a), _forma(b)
    menor = min(a.area, b.area)
    b = b.mover(a.caixa[0] - b.caixa[0])
    pa, pb = list(a._poligonos(8)), list(b._poligonos(8))
    ra, rb = (Forma([(pts[0], [("L", q) for q in pts[1:]]) for pts in pp]) for pp in (pa, pb))  # só retas: a busca fica leve

    def provar(x, y):
        c = [p for p in partes(ra & rb.mover(x, y)) if p.area > .002 * menor]
        tinta = sum(p.area for p in c) / menor
        if not 1 <= len(c) <= 4 or tinta > .3 or not all(_atravessa(p, pa, pb, x, y) for p in c):
            return None
        maior = max(max(p.largura, p.altura) for p in c)
        w, h = max(a.caixa[2], b.caixa[2] + x) - min(a.caixa[0], b.caixa[0] + x), max(a.caixa[3], b.caixa[3] + y) - min(a.caixa[1], b.caixa[1] + y)
        return tinta * 2 + {1: .22, 2: 0, 3: .06, 4: .3}[len(c)] + maior / 130 + .35 * abs(math.log(w / h))
    vistos = {}
    for i in range(int((dx[1] - dx[0]) * a.largura / passo) + 1):
        for j in range(int((dy[1] - dy[0]) / passo) + 1):
            vistos[(2 * i, 2 * j)] = provar(dx[0] * a.largura + i * passo, dy[0] + j * passo)
    for i, j in sorted((k for k, n in vistos.items() if n is not None), key=vistos.get)[:5]:  # meio passo em volta das melhores
        for k in ((i + u, j + v) for u in (-1, 0, 1) for v in (-1, 0, 1)):
            if k not in vistos:
                vistos[k] = provar(dx[0] * a.largura + k[0] * passo / 2, dy[0] + k[1] * passo / 2)
    provas = [(n, dx[0] * a.largura + i * passo / 2, dy[0] + j * passo / 2) for (i, j), n in vistos.items() if n is not None]
    saida = []
    for nota, x, y in sorted(provas)[:36]:
        if len(saida) >= quantos and nota >= sorted(t[0] for t in saida)[quantos - 1]:
            break  # os defeitos só somam: daqui para a frente ninguém passa na frente
        try:
            u, v = trancar(a, b.mover(x, y), folga)
        except RuntimeError:
            continue  # curvas coincidentes: outra posição resolve
        pu, pv = partes(u), partes(v)
        if not pu or not pv or len(pu) + len(pv) > 6 or min(min(p.largura, p.altura) for p in pu + pv) < 1.5 * folga \
                or min(p.area for p in pu + pv) < .012 * menor:
            continue  # sobrou uma lasca
        # a maior parte de cada letra precisa bastar para reconhecer a letra
        inteira = min(max(p.area for p in pu) / a.area, max(p.area for p in pv) / b.area)
        if inteira < .5:
            continue
        cacos = sum(p.area < .06 * f0.area for f, f0 in ((pu, a), (pv, b)) for p in f)
        (d0, f0), (d1, f1) = _mossas(u, a, folga), _mossas(v, b.mover(x, y), folga)
        saida.append((nota + .4 * cacos + 1.2 * max(0, .85 - inteira) + .4 * (d0 + d1) + .1 * (f0 + f1), u, v))
    return sorted(saida, key=lambda t: t[0])[:quantos]


def linhas(textos, fonte, modo="centro", tamanho=100, entrelinha=.34, espaco=0, recuo=.5, eixos=None, otico=.6):
    """
    Nome em duas ou mais linhas. modo: 'centro', 'esquerda', 'bloco' (todas com a mesma largura)
    ou 'degrau' (cada linha começa `recuo` x altura mais à direita). entrelinha é vão sobre a altura da letra.
    """
    ts = [texto(t, fonte, tamanho, espaco, eixos, otico=otico) for t in textos]
    if modo == "bloco":
        alvo = max(t.largura for t in ts)
        ts = [t.escalar(alvo / t.largura, centro=(0, 0)) for t in ts]
    y, postas = 0.0, []
    for i, t in enumerate(ts):
        sobe = max(t.metricas["linha_base"] - t.caixa[1], 0)
        x = {"esquerda": 0, "bloco": 0, "degrau": i * recuo * sobe, "centro": -t.largura / 2}[modo]
        postas.append(t.mover(x - t.caixa[0], y + sobe - t.metricas["linha_base"]))
        y += sobe + entrelinha * (t.metricas["altura_maiuscula"] or sobe) * (1 if modo != "bloco" else .8)
    return Texto([l for t in postas for l in t.letras], dict(postas[-1].metricas))


def _forma(f):
    return Forma(list(f.contornos), list(f.guias))


# --------------------------------------------------------------------------
# Folha de estudo de iniciais
# --------------------------------------------------------------------------
def encostar(a, b, folga, dy=0.0):
    """Leva b o mais perto possível de a, à direita, deixando `folga` no ponto mais próximo."""
    b = b.mover(0, dy)
    ca, cb, perto = a.caixa, b.caixa, []
    y0, y1 = max(ca[1], cb[1]), min(ca[3], cb[3])
    for i in range(48):
        y = y0 + (y1 - y0) * (i + .5) / 48
        ea, eb = _extremos_x(a, y), _extremos_x(b, y)
        if ea and eb:
            perto.append(eb[0] - ea[1])
    d = min(perto) if perto and y1 > y0 else cb[0] - ca[2]
    return b.mover(folga - d)


def _cabe_no_circulo(f, r):
    cx, cy = f.centro
    longe = max(math.hypot(x - cx, y - cy) for pts in f._poligonos(8) for x, y in pts)
    return f.escalar(r / longe, centro=(cx, cy)).centralizar(0, 0)


def estudo_monograma(iniciais, fonte, eixos=None, trancar=("trançadas", "trançadas em degrau")):
    """
    Pontos de partida para duas ou três iniciais. Devolve [(nome, Forma ou None), ...].
    trancar: quais trançados calcular; são a parte demorada.
    """
    letra = lambda c: _normal(texto(c, fonte, 100, eixos=eixos))  # noqa: E731
    try:
        L = [letra(c) for c in iniciais]
    except ValueError:
        return []
    a, b, dois = L[0], L[1], len(L) == 2
    h = haste(a) or haste(b) or haste(a, "direita") or haste(b, "direita")
    e = (h[1] - h[0]) if h else 14.0
    f = max(2.4, .2 * e)  # folga: acompanha o peso da letra
    fio = max(2.5, min(.45 * e, 7))

    def fila(ls, folga=f * 1.6):
        r = [ls[0]]
        for l in ls[1:]:
            r.append(encostar(r[-1], l, folga))
        return r

    def melhor(**k):
        r = encaixes(a, b, f, **k)
        return Forma(r[0][1].contornos + r[0][2].contornos) if r and r[0][0] < 1.25 else None
    junto = unir(fila(L))
    op = [("lado a lado", junto)]

    jh = a
    for l in L[1:]:
        jh = juntar_haste(jh, l) if jh is not None else None
    op.append(("haste comum", jh))
    costas = None
    if dois and haste(a) and haste(b) and iniciais[0].upper() not in "HIMNU":
        costas = juntar_haste(a.espelhar("vertical"), b)
    op.append(("costas com costas", costas))

    d = [a]
    for l in L[1:]:
        d.append(encostar(d[-1], l, f * 1.4, d[-1].caixa[3] + 42))
    degrau = unir(d)
    op.append(("degrau", degrau))
    if dois:
        for rot, dy in (("trançadas", (-14, 24)), ("trançadas em degrau", (31, 62))):
            op.append((rot, melhor(dy=dy) if rot in trancar else None))
    else:
        m = L[1].escalar(1.3, centro=(0, 0)).centralizar(0, 0)
        esq, dir_ = (l.escalar(.72, centro=(0, 0)).centralizar(0, 0) for l in (L[0], L[2]))
        op.append(("centro maior", unir([esq.mover(m.caixa[0] - f * 1.8 - esq.caixa[2]), m, dir_.mover(m.caixa[2] + f * 1.8 - dir_.caixa[0])])))
        baixo = unir(fila(L[1:])).centralizar(0, 0)
        topo = L[0].centralizar(0, 0)
        op.append(("triângulo", topo.mover(0, baixo.caixa[1] - f * 2.2 - topo.caixa[3]) + baixo))

    longa = None
    for reta, i in [(r, i) for r in (True, False) for i in ([0, 1] if dois else [0, 2, 1])]:
        for ponta, lado in (("baixo", "esquerda"), ("baixo", "direita"), ("cima", "esquerda"), ("cima", "direita")):
            if longa is None:  # a haste com ponta livre cresce; o resto fica
                try:
                    longa = unir(fila(L[:i] + [alongar(L[i], 46, ponta, lado, reta)] + L[i + 1:]))
                except ValueError:
                    continue
    op.append(("haste longa", longa))

    alvo, pilha, y = max(l.largura for l in L), [], 0.0
    for l in L:
        s = l.escalar(alvo / l.largura, centro=(0, 0)) if .6 < alvo / l.largura < 1.5 else l
        pilha.append(s.mover(-s.centro[0], y - s.caixa[1]))
        y += s.altura + f * 1.8
    pilha = unir(pilha)
    op.append(("pilha", pilha))

    dentro = None
    if dois:
        for g, p in sorted(((a, b), (b, a)), key=lambda q: -(maior_vazio(q[0]) or (0, 0, 0))[2]):
            v = maior_vazio(g)
            if v and v[2] > 20:
                dentro = Forma(g.contornos + _cabe_no_circulo(p, v[2] - f * .8).mover(v[0], v[1]).contornos)
                break
    op.append(("uma na outra", dentro))

    meio = junto.centro
    reto = traco([(junto.caixa[0] - 20, meio[1] + 26), (junto.caixa[2] + 20, meio[1] - 26)], f * 1.25)
    op.append(("corte comum", junto - reto))
    op.append(("no círculo", Forma(anel(0, 0, 100, fio).contornos + _cabe_no_circulo(degrau if dois else junto, 89 - fio).contornos)))
    q = pilha.escalar(min(74 / pilha.largura, 158 / pilha.altura), centro=(0, 0)).centralizar(0, 0)
    oval = capsula(-62, -108, 124, 216) - capsula(-62 + fio, -108 + fio, 124 - 2 * fio, 216 - 2 * fio)
    op.append(("na cápsula", Forma(oval.contornos + q.contornos)))
    op.append(("em negativo", circulo(0, 0, 100) - _cabe_no_circulo(junto, 84)))
    try:
        op.append(("minúsculas", unir(fila([_normal(texto(c.lower(), fonte, 130, eixos=eixos), False) for c in iniciais], f * 1.4))))
    except ValueError:
        op.append(("minúsculas", None))
    return op


def _normal(t, altura=True):
    """Letra solta com a base em y=0, começando em x=0 e com 100 de altura de maiúscula."""
    f = _forma(t)
    k = 100 / (t.metricas["altura_maiuscula"] or t.altura) if altura else 1
    f = f.escalar(k, centro=(0, 0))
    return f.mover(-f.caixa[0], 0)


def _folha(quadros, colunas, saida, lado=300, titulo=None, alto=None):
    """quadros: [(código, rótulo, Forma)]. Tudo em preto, com o mesmo peso de tinta. alto: altura do quadro, se não for quadrado."""
    alto, linhas_ = alto or lado, -(-len(quadros) // colunas)
    mg, topo = 40, 70 if titulo else 30
    W, H = mg * 2 + colunas * lado, topo + linhas_ * (alto + 34) + mg
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}"><rect width="{W}" height="{H}" fill="#F4F3F0"/>']
    esc = lambda t, x, y, s, cor: o.append(f'<path fill="{cor}" d="{texto(t, ROTULO, s, x=x, y=y).d()}"/>')  # noqa: E731
    if titulo:
        esc(titulo, mg, 46, 20, "#111")
    for i, (cod, rot, f) in enumerate(quadros):
        x, y = mg + (i % colunas) * lado, topo + (i // colunas) * (alto + 34)
        if not cod:
            continue
        o.append(f'<rect x="{x + 4}" y="{y + 4}" width="{lado - 8}" height="{alto - 8}" fill="#fff"/>')
        esc(f"{cod}  {rot}", x + 6, y + alto + 14, 14, "#111" if f is not None else "#9a958e")
        if f is None or not f.contornos:
            esc("não serve nesta fonte", x + 20, y + alto / 2, 13, "#9a958e")
            continue
        k = min(lado * .66 / f.largura, alto * .66 / f.altura, (lado * alto * .13 / max(f.area, 1)) ** .5 * 1.35)
        g = f.escalar(k, centro=(0, 0)).centralizar(x + lado / 2, y + alto / 2)
        o.append(f'<path fill="#111" d="{g.d()}"/>')
    o.append("</svg>")
    renderizar("".join(o), saida, largura=round(W * 1.5))
    return saida


def _guardar(quadros, pasta):
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    for cod, rot, f in quadros:
        if f is not None and f.contornos:
            Marca({"primaria": "#111111"}, rot).por(f, "primaria", "simbolo").salvar(pasta / f"{cod}-{_arq(rot)}.svg", margem=10)


def _arq(t):
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")


# --------------------------------------------------------------------------
# Família de formatos do nome
# --------------------------------------------------------------------------
def estudo_formatos(nome, fonte, quebra=None, apoio="", eixos=None):
    """O mesmo nome do formato mais largo ao mais fechado: linha, duas linhas, bloco, degrau, arco, selo, iniciais."""
    ls = [p.strip() for p in quebra.split("|")] if quebra else _quebrar(nome)
    ini = [p[0].upper() for p in re.split(r"[\s&+]+", nome) if p and p.lower() not in ("de", "da", "do", "das", "dos", "e", "a", "o", "the")][:3]
    linha = texto(nome, fonte, 100, eixos=eixos, otico=.7)
    op = [("uma linha", linha)]
    if len(ls) > 1:
        op += [("centro", linhas(ls, fonte, "centro", eixos=eixos)), ("bloco", linhas(ls, fonte, "bloco", eixos=eixos)),
               ("degrau", linhas(ls, fonte, "degrau", eixos=eixos))]
    gr = math.degrees(linha.largura / 300)
    r = 300 if gr < 120 else linha.largura / math.radians(120)
    op.append(("arco", em_arco(linha, None, 100, 0, 0, r)))
    m = None
    if len(ini) > 1:
        m = dict(estudo_monograma(ini[:2], fonte, eixos, trancar=())).get("degrau")
    m = m or _normal(texto(nome.strip()[0], fonte, 100, eixos=eixos), False)
    try:
        op.append(("selo", selo(m, nome, apoio, fonte, 100, eixos=eixos, ocupar=.72)))
    except ValueError as er:
        print(f"selo: {er}", file=sys.stderr)
    op.append(("iniciais" if len(ini) > 1 else "inicial", m))
    op.append(("ícone", superelipse(0, 0, 200, 200, 4.4) - _cabe_no_circulo(m, 74)))
    return op


def _quebrar(nome):
    p = nome.split()
    if len(p) < 2:
        return [nome]
    corte = min(range(1, len(p)), key=lambda i: abs(len(" ".join(p[:i])) - len(" ".join(p[i:]))))
    return [" ".join(p[:corte]), " ".join(p[corte:])]


# --------------------------------------------------------------------------
# Ler o nome: onde dá para mexer
# --------------------------------------------------------------------------
_REDONDAS = set("OCGQDoecdbpqg")
_DIAGONAIS = {"A": "/\\", "V": "\\/", "W": "\\/", "Y": "\\/", "X": "\\/", "v": "\\/", "w": "\\/", "y": "\\/", "M": "||", "N": "||"}
_FIM = {"R": "a perna", "K": "a perna", "Q": "o rabo", "L": "o pé", "E": "o pé", "A": "a perna direita", "S": "a ponta", "C": "a ponta",
        "G": "a ponta", "Y": "a haste", "T": "a barra", "N": "a haste final", "M": "a haste final", "H": "a haste final", "Z": "o pé",
        "J": "o gancho", "F": "o braço de cima", "I": "a haste", "a": "a saída", "e": "a saída", "g": "a cauda", "y": "a cauda",
        "r": "a ponta", "k": "a perna", "t": "a saída", "n": "a perna", "m": "a perna", "h": "a perna", "j": "o gancho", "q": "a haste",
        "z": "o pé", "s": "a ponta", "l": "a saída", "p": "a haste", "f": "a travessa"}
_ACENTOS = {"\u0303": "o til", "\u0327": "a cedilha", "\u0301": "o acento agudo", "\u0302": "o circunflexo", "\u0300": "a crase"}
_GIRO = {"H": "H", "I": "I", "N": "N", "O": "O", "S": "S", "X": "X", "Z": "Z", "M": "W", "W": "M"}


def ler_nome(nome, fonte=None, quebra=None):
    """
    Lista onde o nome deixa mexer: [{"onde", "indices", "o_que", "como", "forca"}, ...].
    Força 3 é a oportunidade mais própria deste nome. Com a fonte, mede hastes, vãos e buracos de verdade.
    """
    letras_ = [c for c in nome if not c.isspace()]
    pos = [i for i, c in enumerate(nome) if not c.isspace()]
    nu, op, formas = [unicodedata.normalize("NFD", c)[0] for c in letras_], [], None
    junto, n = "".join(nu), len(nu)

    def add(onde, idx, o_que, como, forca):
        op.append({"onde": onde, "indices": idx, "o_que": o_que, "como": como, "forca": forca})
    if fonte:
        t = texto(nome, fonte, 100)
        formas = t.letras if len(t.letras) == n else None

    for i, c in enumerate(letras_):  # peças soltas
        d = unicodedata.normalize("NFD", c)
        if len(d) > 1:
            add(c, [i], f"{_ACENTOS.get(d[1], 'o acento')} é uma peça solta: pode ser o sinal da marca, desenhado a partir da ideia", "partes", 3)
        elif c in "ij":
            add(c, [i], "o pingo é uma peça solta: trocar a forma, mudar de lugar ou sumir", "partes", 2)
    brancos = []
    for i in range(n - 1):  # pares vizinhos
        a, b, par = nu[i], nu[i + 1], letras_[i] + letras_[i + 1]
        if pos[i + 1] != pos[i] + 1:
            continue
        if a == b:
            add(par, [i, i + 1], "letra dobrada: entrelaçar, encaixar uma na outra ou espelhar", "trancar, juntar_haste", 3)
        elif a in _REDONDAS and b in _REDONDAS and a + b not in ("do", "de", "po", "pe", "ed"):
            add(par, [i, i + 1], "duas redondas vizinhas: argolas, ou uma curva só para as duas", "trancar", 2)
        if a in _DIAGONAIS and b in _DIAGONAIS and _DIAGONAIS[a][1] == _DIAGONAIS[b][0] != "|":
            add(par, [i, i + 1], "diagonais paralelas: encostar, dividir o traço ou abrir um vão igual entre elas", "mover, deslocar", 3)
        if a == "L" and b in "TYVWOCGQA":
            add(par, [i, i + 1], "o vão em cima do pé do L recebe a letra seguinte: encaixe ou pé mais longo por baixo dela", "alongar, trancar", 3)
        if a == "T" and b != "T" and (b.islower() or b in "AOCJ"):
            add(par, [i, i + 1], f"a barra do T pode cobrir o {b}, ou crescer sobre a palavra", "alongar, cauda", 2)
        if par in ("ff", "fi", "fl", "ft", "tt", "rt", "TT"):
            add(par, [i, i + 1], "as travessas podem virar uma só", "retangulo, unir", 2)
        if formas and a != b and haste(formas[i], "direita") and haste(formas[i + 1], "esquerda"):
            add(par, [i, i + 1], "haste com haste: uma só serve às duas letras", "juntar_haste", 2 if a.isupper() and b.isupper() else 1)
        if formas:
            x, y = formas[i], formas[i + 1]  # quanto branco o olho vê entre as duas
            topo, pe = max(x.caixa[1], y.caixa[1]), min(x.caixa[3], y.caixa[3])
            ex, ey = ([_extremos_x(f, topo + (pe - topo) * (j + .5) / 24) for j in range(24)] for f in (x, y))
            brancos.append((sum(min(60, (q[0] if q else y.caixa[2]) - (p[1] if p else x.caixa[0])) for p, q in zip(ex, ey)) / 24, i, par))
    for i, c in enumerate(nu):  # dentro da letra
        if c in "AH":
            add(c, [i], "a travessa pode sair, abrir um vão, subir, descer ou virar um sinal", "abrir_travessa", 2 if nu.count(c) < 3 else 1)
        elif c in "EF":
            add(c, [i], "o braço do meio pode encurtar, soltar da haste ou atravessar", "alongar, retangulo", 1)
        elif c == "O":
            add(c, [i], "o O vazio recebe um desenho. É o gesto mais usado de todos: só vale se a ideia for mesmo redonda", "maior_vazio", 1)
    if nu[-1] in _FIM:
        add(letras_[-1], [n - 1], f"fim do nome, com espaço livre: {_FIM[nu[-1]]} pode seguir para fora ou voltar por baixo", "alongar, cauda, continuar", 2)
    if nu[0] in "RKLCSTFPBJQGEAHNMVY" and n > 2:
        add(letras_[0], [0], "começo do nome, com espaço livre: a inicial pode crescer, descer, abraçar as outras ou seguir por baixo delas", "alongar, cauda, continuar", 1)
    buraco = max(brancos) if len(brancos) > 2 else None
    if buraco and buraco[0] > 1.35 * sorted(brancos)[len(brancos) // 2][0] + 2:
        add(buraco[2], [buraco[1], buraco[1] + 1], "o maior buraco branco da palavra: aproximar, encaixar ou usar como espaço de um sinal", "mover, alongar", 2)
    ls = [p.strip() for p in quebra.split("|")] if quebra else _quebrar(nome)
    if len(ls) > 1 and fonte:  # em duas linhas: haste de cima sobre haste de baixo
        try:
            t, conta = linhas(ls, fonte, "centro"), [len([c for c in l if not c.isspace()]) for l in ls]
            cima, baixo = (list(zip([c for c in l if not c.isspace()], fs)) for l, fs in
                           ((ls[0], t.letras[:conta[0]]), (ls[1], t.letras[conta[0]:conta[0] + conta[1]])))
            for i, (ca, fa) in enumerate(cima):
                for j, (cb, fb) in enumerate(baixo):
                    try:
                        p, q = _ponta_livre(fa, "baixo", "esquerda"), _ponta_livre(fb, "cima", "esquerda")
                    except ValueError:
                        continue
                    dist = abs((p["x0"] + p["x1"]) - (q["x0"] + q["x1"])) / 2
                    if not p["m"] and not q["m"] and dist < 16:
                        add(f"{ca}/{cb}", [i, conta[0] + j], "em duas linhas, a haste de cima cai quase em cima da de baixo: pode virar uma só", "alongar", 3)
        except ValueError:
            pass
    if n > 2 and junto.lower() == junto.lower()[::-1]:
        add("palavra", list(range(n)), "lê igual de trás para a frente: a simetria pode ser a ideia", "espelhar", 3)
    elif n > 2 and all(c.upper() in "AHIMOTUVWXY" for c in junto):
        add("palavra", list(range(n)), "em maiúsculas, toda letra é simétrica: lê bem empilhado, em vitrine e no verso do vidro", "linhas", 2)
    if n > 2 and "".join(_GIRO.get(c, "?") for c in junto.upper()[::-1]) == junto.upper():
        add("palavra", list(range(n)), "em maiúsculas, lê igual de cabeça para baixo", "girar", 3)
    for c in sorted({c for c in junto if junto.count(c) >= 3}):
        add(f"{junto.count(c)}x {c}", [i for i, v in enumerate(nu) if v == c], "letra repetida: mexa em uma só, ou em todas do mesmo jeito", "", 1)
    if nome.islower() and not set(junto) & set("bdfhkltgjpqy"):
        add("palavra", [], "silhueta lisa, sem subida nem descida: o gesto tem que vir de dentro da palavra", "", 1)
    vistos, unicos = set(), []
    for o in sorted(op, key=lambda o: -o["forca"]):
        if (o["onde"], o["o_que"]) not in vistos:
            vistos.add((o["onde"], o["o_que"]))
            unicos.append(o)
    return unicos


def _imagem_leitura(nome, fonte, op, saida):
    t = texto(nome, fonte, 150)
    W, y0 = max(900, round(t.largura + 160)), 110
    t = t.mover(W / 2 - t.centro[0], y0 - t.caixa[1])
    H = t.caixa[3] + 130
    o, usados = [], []
    for n, item in enumerate(op[:9], 1):
        idx = item["indices"]
        if not idx or len(idx) > 3 or max(idx) >= len(t.letras):
            continue
        juntas = idx[-1] - idx[0] == len(idx) - 1  # letras distantes: o mesmo número embaixo de cada uma
        for grupo in ([idx] if juntas else [[i] for i in idx]):
            x0, x1 = min(t.letras[i].caixa[0] for i in grupo), max(t.letras[i].caixa[2] for i in grupo)
            x = round((x0 + x1) / 2)
            nivel = next(k for k in range(20) if all(k != q or x1 < a - 4 or x0 > b + 4 for q, a, b in usados))
            usados.append((nivel, min(x0, x - 15), max(x1, x + 15)))
            y = t.caixa[3] + 40 + nivel * 40
            o.append(f'<path d="M{x0 + 2:.1f} {y - 22:.1f}H{x1 - 2:.1f}" stroke="#E5482D" stroke-width="3"/><circle cx="{x}" cy="{y:.1f}" r="13" fill="#E5482D"/>')
            o.append(f'<path fill="#fff" d="{texto(str(n), ROTULO, 17).centralizar(x, y).d()}"/>')
            H = max(H, y + 40)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H:.0f}"><rect width="{W}" height="{H:.0f}" fill="#fff"/>'
           f'<path fill="#111" d="{t.d()}"/>{"".join(o)}</svg>')
    renderizar(svg, saida, largura=W * 2)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = a.add_subparsers(dest="cmd", required=True)
    l = s.add_parser("ler"); l.add_argument("nome"); l.add_argument("--fonte"); l.add_argument("--saida")
    l.add_argument("--linhas", help='quebra em linhas, ex.: "Casa|Lume"')
    m = s.add_parser("monograma"); m.add_argument("iniciais"); m.add_argument("--fontes", nargs="+", required=True)
    m.add_argument("--saida", default="monograma.png"); m.add_argument("--em", help="pasta para salvar cada quadro em SVG")
    f = s.add_parser("formatos"); f.add_argument("nome"); f.add_argument("--fonte", required=True); f.add_argument("--linhas")
    f.add_argument("--apoio", default=""); f.add_argument("--saida", default="formatos.png"); f.add_argument("--em")
    n = a.parse_args()
    for arq in ([n.fonte] if getattr(n, "fonte", None) else getattr(n, "fontes", None) or []):
        if not Path(arq).is_file():
            raise SystemExit(f"Não achei a fonte {arq}. Baixe com: python {Path(__file__).with_name('fonte.py')} baixar \"Nome da família\"")
    if n.cmd == "ler":
        op = ler_nome(n.nome, n.fonte, n.linhas)
        print(f'Onde "{n.nome}" deixa mexer (do mais próprio deste nome ao mais comum):\n')
        for i, o in enumerate(op[:12], 1):
            print(f"{i:2d}. {'●' * o['forca']}{'○' * (3 - o['forca'])}  {o['onde']:<8} {o['o_que']}{'  -> ' + o['como'] if o['como'] else ''}")
        print("\nA mesma leitura em outra caixa (só o que muda):")
        ja = {(o["onde"], o["o_que"]) for o in op}
        for rotulo, outra in (("MAIÚSCULAS", n.nome.upper()), ("minúsculas", n.nome.lower())):
            if outra != n.nome:
                novas = [o for o in ler_nome(outra, n.fonte, n.linhas and (n.linhas.upper() if outra.isupper() else n.linhas.lower()))
                         if o["forca"] > 1 and (o["onde"], o["o_que"]) not in ja][:4]
                print(f"  {rotulo}: " + ("; ".join(f"{o['onde']} ({o['o_que'].split(':')[0]})" for o in novas) or "nada de novo"))
        print("\nEscolha um gesto, no máximo dois. Ele precisa servir à ideia da marca, não só caber na letra.")
        if n.fonte and n.saida:
            _imagem_leitura(n.nome, n.fonte, op, n.saida)
            print(n.saida)
    elif n.cmd == "monograma":
        ini = [c for c in n.iniciais if c.isalnum()][:3]
        if len(ini) < 2:
            raise SystemExit("Mande duas ou três iniciais. Para uma letra só, use `ler` e a Bigorna.")
        estudos = []
        for arq in n.fontes:
            op = estudo_monograma(ini, arq)
            if op:
                estudos.append((Path(arq).stem, op))
            else:
                print(f"pulada: {Path(arq).name} não tem essas letras", file=sys.stderr)
        if not estudos:
            raise SystemExit("Nenhuma fonte pôde ser usada.")
        # só entram as montagens que servem para estas letras em pelo menos uma fonte
        nomes = [r for i, (r, _) in enumerate(estudos[0][1]) if any(op[i][1] is not None for _, op in estudos)]
        colunas = next((c for c in (6, 7, 5) if len(nomes) % c == 0), 6 if len(nomes) <= 12 else 7)
        quadros = []
        for i, (fonte, op) in enumerate(estudos):
            fam, bloco = chr(65 + i % 26) + (str(i // 26) if i > 25 else ""), dict(op)
            print(f"{fam} = {fonte}")
            quadros += [(f"{fam}{j}", r, bloco[r]) for j, r in enumerate(nomes, 1)]
            quadros += [("", "", None)] * (-len(nomes) % colunas)
        fora = [r for r, _ in estudos[0][1] if r not in nomes]
        if fora:
            print(f"Não servem para estas letras: {', '.join(fora)}")
        print(_folha(quadros, colunas, n.saida, titulo=f"Estudo de iniciais: {' + '.join(ini)}"))
        if n.em:
            _guardar(quadros, n.em)
    else:
        op = estudo_formatos(n.nome, n.fonte, n.linhas, n.apoio)
        quadros = [(str(i), r, f_) for i, (r, f_) in enumerate(op, 1)]
        print(_folha(quadros, len(quadros) if len(quadros) <= 5 else 4, n.saida, lado=380, titulo=f"Família de formatos: {n.nome}"))
        if n.em:
            _guardar(quadros, n.em)


if __name__ == "__main__":
    main()
