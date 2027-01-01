#!/usr/bin/env python3
"""
forja.py - bancada geométrica do método FORJA.

Constrói logos do jeito que um designer constrói no Illustrator: formas exatas,
operações booleanas (Shape Builder), letras em curvas e medidas em módulos.
O resultado é SVG limpo, com poucos nós, pronto para Illustrator ou produção.

Uso típico (em um script do projeto):

    import sys; sys.path.insert(0, "<pasta da skill>/scripts")
    from forja import *

    M = 10                                   # módulo: toda medida é múltiplo dele
    simbolo = anel(50, 50, 5*M, 2*M) + retangulo(0, 50, 3*M, 9*M)
    nome = texto("prumo", "fonte.ttf", tamanho=90, espaco=-10)

    marca = Marca(cores={"primaria": "#FF5A1F", "texto": "#14110F"}, nome="Prumo")
    marca.por(simbolo, "primaria", "simbolo")
    marca.salvar("simbolo.svg", margem=M)

Convenções: y cresce para baixo (como no SVG); ângulo 0 aponta para a direita e
cresce no sentido horário; toda transformação devolve uma Forma nova.

Dependências: skia-pathops, fonttools, brotli, pillow e um renderizador
(resvg-py, cairosvg ou playwright). uharfbuzz é opcional (kerning e ligaturas).
"""
from __future__ import annotations

import io
import json
import math
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

try:
    import pathops
except ImportError:  # pragma: no cover
    raise SystemExit(
        "Falta a biblioteca skia-pathops. Instale com:\n"
        "  pip install skia-pathops fonttools brotli uharfbuzz resvg-py pillow numpy reportlab"
    )

__all__ = [
    "Forma", "Texto", "Marca", "circulo", "elipse", "anel", "arco", "setor",
    "retangulo", "capsula", "poligono", "poligono_regular", "estrela",
    "superelipse", "folha", "gota", "onda", "traco", "caminho", "texto", "unir",
    "intersectar", "repetir_radial", "repetir_linear", "por_cima", "assinatura",
    "primeira_letra", "ler_svg", "renderizar", "espacar_otico",
]

Ponto = tuple
_AMPLIA = 4000.0  # tamanho de trabalho para contornos e traços


# --------------------------------------------------------------------------
# Álgebra de pontos e curvas
# --------------------------------------------------------------------------
def _soma(a, b): return (a[0] + b[0], a[1] + b[1])
def _sub(a, b): return (a[0] - b[0], a[1] - b[1])
def _vezes(a, k): return (a[0] * k, a[1] * k)
def _dist(a, b): return math.hypot(a[0] - b[0], a[1] - b[1])


def _unit(v):
    n = math.hypot(*v)
    return (v[0] / n, v[1] / n) if n > 1e-12 else (0.0, 0.0)


def _bez(p0, c1, c2, p3, t):
    u = 1 - t
    a, b, c, d = u * u * u, 3 * u * u * t, 3 * u * t * t, t * t * t
    return (a * p0[0] + b * c1[0] + c * c2[0] + d * p3[0],
            a * p0[1] + b * c1[1] + c * c2[1] + d * p3[1])


def _dividir(p0, c1, c2, p3, t):
    """De Casteljau: devolve as duas metades da curva cortada em t."""
    def m(a, b): return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
    a, b, c = m(p0, c1), m(c1, c2), m(c2, p3)
    d, e = m(a, b), m(b, c)
    f = m(d, e)
    return (p0, a, d, f), (f, e, c, p3)


def _seg_pontos(p0, seg, n=16):
    """Pontos ao longo de um segmento, sem repetir o inicial."""
    if seg[0] == "L":
        return [seg[1]]
    return [_bez(p0, seg[1], seg[2], seg[3], i / n) for i in range(1, n + 1)]


def _tangente(p0, seg, fim):
    """Direção unitária do segmento no começo (fim=False) ou no final (fim=True)."""
    if seg[0] == "L":
        return _unit(_sub(seg[1], p0))
    _, c1, c2, p3 = seg
    cands = [(c2, p3), (c1, p3), (p0, p3)] if fim else [(p0, c1), (p0, c2), (p0, p3)]
    for a, b in cands:
        if _dist(a, b) > 1e-6:
            return _unit(_sub(b, a))
    return (0.0, 0.0)


def _arco_segs(cx, cy, rx, ry, g0, g1):
    """Cúbicas que aproximam o arco de g0 até g1 (graus), no máximo 90 por curva."""
    total = g1 - g0
    n = max(1, math.ceil(abs(total) / 90 - 1e-9))
    passo = math.radians(total / n)
    k = 4 / 3 * math.tan(passo / 4)
    a = math.radians(g0)
    segs = []
    for _ in range(n):
        b = a + passo
        p0 = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        p3 = (cx + rx * math.cos(b), cy + ry * math.sin(b))
        segs.append(("C",
                     (p0[0] - k * rx * math.sin(a), p0[1] + k * ry * math.cos(a)),
                     (p3[0] + k * rx * math.sin(b), p3[1] - k * ry * math.cos(b)),
                     p3))
        a = b
    return segs


def _no_arco(cx, cy, rx, ry, g):
    a = math.radians(g)
    return (cx + rx * math.cos(a), cy + ry * math.sin(a))


def _circulo_da_cubica(p0, seg, tol):
    """Se a cúbica for um arco de círculo, devolve (cx, cy, r). Senão, None."""
    if seg[0] != "C":
        return None
    a, b, c = p0, _bez(p0, *seg[1:], 0.5), seg[3]
    d = 2 * (a[0] * (b[1] - c[1]) + b[0] * (c[1] - a[1]) + c[0] * (a[1] - b[1]))
    if abs(d) < 1e-9:
        return None
    a2, b2, c2 = (p[0] ** 2 + p[1] ** 2 for p in (a, b, c))
    cx = (a2 * (b[1] - c[1]) + b2 * (c[1] - a[1]) + c2 * (a[1] - b[1])) / d
    cy = (a2 * (c[0] - b[0]) + b2 * (a[0] - c[0]) + c2 * (b[0] - a[0])) / d
    r = _dist((cx, cy), a)
    for t in (0.2, 0.35, 0.65, 0.8):
        if abs(_dist((cx, cy), _bez(p0, *seg[1:], t)) - r) > tol:
            return None
    return cx, cy, r


# --------------------------------------------------------------------------
# Forma
# --------------------------------------------------------------------------
class Forma:
    """Uma ou mais curvas fechadas. Soma (+), subtrai (-), intersecta (&) e exclui (^)."""

    def __init__(self, contornos=None, guias=None):
        # contorno = (ponto_inicial, [("L", p) | ("C", c1, c2, p), ...])
        self.contornos = contornos or []
        # guias = formas geométricas que originaram o desenho (grade honesta)
        self.guias = guias or []

    # -- conversão com o motor booleano ------------------------------------
    def _skia(self):
        p = pathops.Path()
        pen = p.getPen()
        for ini, segs in self.contornos:
            pen.moveTo(ini)
            for s in segs:
                if s[0] == "L":
                    pen.lineTo(s[1])
                else:
                    pen.curveTo(s[1], s[2], s[3])
            pen.closePath()
        return p

    @staticmethod
    def _do_skia(path, guias=None, limpar=True):
        """Lê o caminho bruto do motor e converte tudo em retas e cúbicas."""
        V = pathops.PathVerb
        contornos, ini, segs, atual = [], None, [], None

        def fecha():
            nonlocal ini, segs
            if ini is not None and segs:
                contornos.append((ini, segs))
            ini, segs = None, []

        for passo in path:
            verbo, pts = passo
            if verbo == V.MOVE:
                fecha()
                ini = atual = pts[0]
                continue
            if verbo == V.CLOSE:
                fecha()
                continue
            if verbo == V.LINE:
                segs.append(("L", pts[0]))
            elif verbo == V.CUBIC:
                segs.append(("C", pts[0], pts[1], pts[2]))
            else:  # quádrica ou cônica (arco de círculo): a cúbica equivalente é direta
                w = pts[2] if verbo == V.CONIC else 1.0
                k = 4 * w / (3 * (1 + w))
                q, f = pts[0], pts[1]
                segs.append(("C", _soma(atual, _vezes(_sub(q, atual), k)),
                             _soma(f, _vezes(_sub(q, f), k)), f))
            atual = segs[-1][-1]
        fecha()
        f = Forma(contornos, guias)
        return f._limpar() if limpar else f

    @staticmethod
    def _simples(path, guias=None):
        """Resolve sobreposições do caminho. O motor não aceita cônicas aqui, então vira cúbica antes."""
        p = Forma._do_skia(path, limpar=False)._skia()
        p.simplify(fix_winding=True)
        return Forma._do_skia(p, guias)

    def _limpar(self, tol=1e-3):
        """Remove nós repetidos, junta retas alinhadas e arcos do mesmo círculo."""
        escala = max(self.largura, self.altura, 1e-6)
        eps = tol * escala / 100 + 1e-4

        def ar(p): return (round(p[0], 4) + 0.0, round(p[1], 4) + 0.0)

        saida = []
        for ini, segs in self.contornos:
            ini = ar(ini)
            lista, atual = [], ini
            for s in segs:
                s = (s[0],) + tuple(ar(p) for p in s[1:])
                fim = s[-1]
                if _dist(atual, fim) < eps and (
                        s[0] == "L" or max(_dist(atual, s[1]), _dist(atual, s[2])) < eps * 4):
                    continue
                if s[0] == "C" and _reta(atual, s, eps):
                    s = ("L", fim)
                lista.append(s)
                atual = fim
            if lista and _dist(atual, ini) > eps:
                lista.append(("L", ini))
            elif lista:
                ult = lista[-1]
                lista[-1] = ult[:-1] + (ini,)
            for ini, lista in _sem_pontes(ini, lista, eps):
                lista, ini = _fundir(lista, ini, eps)
                if len(lista) >= 2:
                    saida.append((ini, lista))
        return type(self)._copiar(self, saida)

    def _copiar(self, contornos):
        return Forma(contornos, list(self.guias))

    # -- operações booleanas ------------------------------------------------
    def _op(self, outra, operador):
        if not isinstance(outra, Forma):
            raise TypeError("Opere Forma com Forma")
        guias = self.guias + outra.guias
        if not self.contornos or not outra.contornos:
            if operador in (pathops.PathOp.UNION, pathops.PathOp.XOR):
                return Forma(self.contornos + outra.contornos, guias)
            return Forma([] if operador == pathops.PathOp.INTERSECTION else list(self.contornos), guias)
        for k in range(4):
            # Arestas coincidentes podem confundir o motor; um empurrão mínimo resolve.
            d = (0, 1.3e-3, -1.7e-3, 2.9e-3)[k]
            b = outra if k == 0 else outra.mover(d, d * 0.7)
            try:
                r = Forma._do_skia(pathops.op(self._skia(), b._skia(), operador), guias)
            except pathops.PathOpsError:
                continue
            if self._confere(outra, r, operador):
                return r
        raise RuntimeError("A operação booleana falhou: afaste um pouco as bordas coincidentes.")

    def _confere(self, outra, r, operador):
        a, b, c = self.area, outra.area, r.area
        folga = 0.004 * max(a, b) + 1e-6
        P = pathops.PathOp
        if operador == P.UNION:
            return max(a, b) - folga <= c <= a + b + folga
        if operador == P.INTERSECTION:
            return c <= min(a, b) + folga
        if operador == P.DIFFERENCE:
            return a - b - folga <= c <= a + folga
        return abs(a - b) - folga <= c <= a + b + folga

    def __add__(self, o): return self._op(o, pathops.PathOp.UNION)
    def __sub__(self, o): return self._op(o, pathops.PathOp.DIFFERENCE)
    def __and__(self, o): return self._op(o, pathops.PathOp.INTERSECTION)
    def __xor__(self, o): return self._op(o, pathops.PathOp.XOR)

    def __radd__(self, o):  # permite sum([...])
        return self if o == 0 else NotImplemented

    # -- transformações -------------------------------------------------------
    def _mapear(self, fn):
        conts = [(fn(i), [(s[0],) + tuple(fn(p) for p in s[1:]) for s in segs])
                 for i, segs in self.contornos]
        guias = [(t, fn(i), [(s[0],) + tuple(fn(p) for p in s[1:]) for s in segs])
                 for t, i, segs in self.guias]
        return Forma(conts, guias)

    def mover(self, dx=0, dy=0):
        return self._mapear(lambda p: (p[0] + dx, p[1] + dy))

    def girar(self, graus, centro=None):
        cx, cy = centro or self.centro
        c, s = math.cos(math.radians(graus)), math.sin(math.radians(graus))
        return self._mapear(lambda p: (cx + (p[0] - cx) * c - (p[1] - cy) * s,
                                       cy + (p[0] - cx) * s + (p[1] - cy) * c))

    def escalar(self, sx, sy=None, centro=None):
        sy = sx if sy is None else sy
        cx, cy = centro or self.centro
        return self._mapear(lambda p: (cx + (p[0] - cx) * sx, cy + (p[1] - cy) * sy))

    def espelhar(self, eixo="vertical", em=None):
        """eixo='vertical' troca esquerda/direita; 'horizontal' troca cima/baixo."""
        cx, cy = self.centro
        if eixo.startswith("v"):
            e = cx if em is None else em
            return self._mapear(lambda p: (2 * e - p[0], p[1]))
        e = cy if em is None else em
        return self._mapear(lambda p: (p[0], 2 * e - p[1]))

    def inclinar(self, graus, base=None):
        """Inclina como itálico: o topo vai para a direita, a base fica parada."""
        y0 = self.caixa[3] if base is None else base
        k = math.tan(math.radians(graus))
        return self._mapear(lambda p: (p[0] - (p[1] - y0) * k, p[1]))

    def ajustar(self, largura=None, altura=None, x=0, y=0):
        """Redimensiona (proporcional) e leva o canto superior esquerdo para (x, y)."""
        x0, y0, x1, y1 = self.caixa
        k = (largura / (x1 - x0)) if largura else (altura / (y1 - y0)) if altura else 1
        return self._mapear(lambda p: (x + (p[0] - x0) * k, y + (p[1] - y0) * k))

    def centralizar(self, cx, cy):
        a, b = self.centro
        return self.mover(cx - a, cy - b)

    # -- refinamento -----------------------------------------------------------
    def arredondar(self, raio, quais="todos", angulo_min=8):
        """Arredonda cantos. quais: 'todos', 'externos' (pontas) ou 'internos' (reentrâncias)."""
        if raio <= 0 or not self.contornos:
            return self
        maior = max(self.contornos, key=lambda c: abs(_area_contorno(c)))
        lado = 1 if _area_contorno(maior) > 0 else -1
        novos = [_arredondar_contorno(c, raio, quais, angulo_min, lado) for c in self.contornos]
        return self._copiar(novos)

    def deslocar(self, d, canto="redondo"):
        """Offset Path: d > 0 engorda, d < 0 emagrece. canto: 'redondo' ou 'vivo'."""
        if d == 0 or not self.contornos:
            return self
        tam = max(self.largura, self.altura, 1e-6)
        k = _AMPLIA / tam  # o motor tem tolerância fixa: ampliar antes dá precisão
        p = self.escalar(k, centro=(0, 0))._skia()
        junta = pathops.LineJoin.ROUND_JOIN if canto == "redondo" else pathops.LineJoin.MITER_JOIN
        p.stroke(abs(d) * 2 * k, pathops.LineCap.ROUND_CAP, junta, 8)
        borda = Forma._simples(p).escalar(1 / k, centro=(0, 0))
        r = (self + borda) if d > 0 else (self - borda)
        r.guias = list(self.guias)
        return r.suavizar(0.0005 * tam)

    def suavizar(self, tolerancia=0.1, canto=18):
        """Redesenha as curvas com o mínimo de nós, mantendo os cantos vivos."""
        novos = [_reajustar(c, tolerancia, canto) for c in self.contornos]
        return self._copiar([c for c in novos if c])

    def sem_furos(self):
        """Só a silhueta externa: bom para contorno de adesivo e para testar a forma."""
        maior = max((abs(_area_contorno(c)), c) for c in self.contornos)[1] if self.contornos else None
        if maior is None:
            return self
        sinal = _area_contorno(maior) > 0
        fora = [c for c in self.contornos if (_area_contorno(c) > 0) == sinal]
        return unir([Forma([c]) for c in fora])

    # -- medidas ----------------------------------------------------------------
    def _poligonos(self, n=16):
        for ini, segs in self.contornos:
            pts, atual = [ini], ini
            for s in segs:
                pts.extend(_seg_pontos(atual, s, n))
                atual = s[-1]
            yield pts

    @property
    def caixa(self):
        xs, ys = [], []
        for pts in self._poligonos(24):
            xs.extend(p[0] for p in pts)
            ys.extend(p[1] for p in pts)
        return (min(xs), min(ys), max(xs), max(ys)) if xs else (0.0, 0.0, 0.0, 0.0)

    @property
    def largura(self): c = self.caixa; return c[2] - c[0]

    @property
    def altura(self): c = self.caixa; return c[3] - c[1]

    @property
    def centro(self): c = self.caixa; return ((c[0] + c[2]) / 2, (c[1] + c[3]) / 2)

    @property
    def area(self): return abs(sum(_area_contorno(c) for c in self.contornos))

    @property
    def centroide(self):
        """Centro de massa da tinta: é o que o olho usa para centralizar."""
        sx = sy = sa = 0.0
        for pts in self._poligonos(16):
            for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
                k = x0 * y1 - x1 * y0
                sa += k
                sx += (x0 + x1) * k
                sy += (y0 + y1) * k
        return (sx / (3 * sa), sy / (3 * sa)) if abs(sa) > 1e-9 else self.centro

    @property
    def nos(self): return sum(len(s) for _, s in self.contornos)

    def d(self, casas=2):
        """Atributo d do SVG."""
        def n(v):
            t = f"{v:.{casas}f}".rstrip("0").rstrip(".") if casas else str(round(v))
            return "0" if t in ("-0", "") else t

        def pt(p): return f"{n(p[0])} {n(p[1])}"
        partes = []
        for ini, segs in self.contornos:
            partes.append("M" + pt(ini))
            for i, s in enumerate(segs):
                if s[0] == "L":
                    if i == len(segs) - 1 and _dist(s[1], ini) < 10 ** -casas:
                        continue  # o Z já fecha com reta
                    partes.append("L" + pt(s[1]))
                else:
                    partes.append("C" + " ".join(pt(p) for p in s[1:]))
            partes.append("Z")
        return "".join(partes)

    def __repr__(self):
        x0, y0, x1, y1 = self.caixa
        return (f"<Forma {x1 - x0:.1f}x{y1 - y0:.1f} em ({x0:.1f}, {y0:.1f}), "
                f"{len(self.contornos)} contorno(s), {self.nos} nós>")


class Texto(Forma):
    """Forma de texto em curvas. `letras` guarda cada letra separada para customizar."""

    def __init__(self, letras, metricas, guias=None):
        conts = [c for l in letras for c in l.contornos]
        super().__init__(conts, guias)
        self.letras = letras
        self.metricas = metricas  # altura_x, altura_maiuscula, haste (medidas reais, no tamanho)

    def _copiar(self, contornos):
        return Forma(contornos, list(self.guias))

    def _mapear(self, fn):
        k = _dist(fn((0, 0)), fn((0, 1)))
        met = {c: (v * k if isinstance(v, (int, float)) else v) for c, v in self.metricas.items()}
        met["linha_base"] = fn((0, self.metricas.get("linha_base", 0)))[1]
        return Texto([l._mapear(fn) for l in self.letras], met,
                     [(t, fn(i), [(s[0],) + tuple(fn(p) for p in s[1:]) for s in segs])
                      for t, i, segs in self.guias])


# --------------------------------------------------------------------------
# Limpeza e ajuste de curvas
# --------------------------------------------------------------------------
def _reta(p0, seg, eps):
    """A cúbica é na prática uma reta?"""
    _, c1, c2, p3 = seg
    base = _dist(p0, p3)
    if base < eps:
        return False
    ux, uy = _unit(_sub(p3, p0))
    for c in (c1, c2):
        v = _sub(c, p0)
        if abs(v[0] * uy - v[1] * ux) > eps or not (-eps <= v[0] * ux + v[1] * uy <= base + eps):
            return False
    return True


def _sem_pontes(ini, segs, eps):
    """
    Separa o contorno onde ele vai e volta pela mesma reta. O motor deixa essa ponte de largura zero quando a borda
    de um corte coincide com a da forma: não aparece na tela, mas a lâmina do plotter passa por ali.
    """
    fila, prontos = [(ini, list(segs))], []
    while fila:
        ini, segs = fila.pop()
        retas, atual = [], ini
        for i, s in enumerate(segs):
            if s[0] == "L" and _dist(atual, s[1]) > eps * 8:
                u = _unit(_sub(s[1], atual))
                retas.append((math.atan2(u[1], u[0]) % math.pi, i, atual, s[1], u))
            atual = s[-1]
        retas.sort(key=lambda r: r[0])
        ponte = None
        for n, (ang, i, a, b, u) in enumerate(retas):
            for k in range(n + 1, len(retas) + min(n, 4)):  # perto de 180 graus a lista dá a volta
                ang2, j, c, d, v = retas[k % len(retas)]
                if min(abs(ang2 - ang), math.pi - abs(ang2 - ang)) > .004:
                    break
                if u[0] * v[0] + u[1] * v[1] > 0 or j == i:
                    continue
                longe = max(abs((q[0] - a[0]) * u[1] - (q[1] - a[1]) * u[0]) for q in (c, d))
                tc, td = ((q[0] - a[0]) * u[0] + (q[1] - a[1]) * u[1] for q in (c, d))
                if longe < eps * 4 and min(_dist(a, b), tc) - max(0, td) > eps * 8:
                    ponte = (i, b, c, d, j) if i < j else (j, d, a, b, i)
                    break
            if ponte:
                break
        if not ponte:
            prontos.append((ini, segs))
            continue
        i, fim_i, ini_j, fim_j, j = ponte  # dois laços: o que fica entre as duas retas e o resto
        inicio_i = ini if i == 0 else segs[i - 1][-1]
        fila.append((fim_i, segs[i + 1:j] + ([("L", fim_i)] if _dist(ini_j, fim_i) > eps else [])))
        fila.append((fim_j, segs[j + 1:] + segs[:i] + ([("L", fim_j)] if _dist(inicio_i, fim_j) > eps else [])))
    if len(prontos) == 1:
        return prontos
    return [(p, s) for p, s in prontos if len(s) >= 2 and abs(_area_contorno((p, s))) > eps]


def _fundir(segs, ini, eps):
    """Junta retas alinhadas e arcos vizinhos do mesmo círculo (até 90 graus)."""
    if not segs:
        return segs, ini

    def tenta(p0, a, b):
        meio, fim = a[-1], b[-1]
        if a[0] == b[0] == "L":
            u, v = _unit(_sub(meio, p0)), _unit(_sub(fim, meio))
            if u[0] * v[0] + u[1] * v[1] > 0 and abs(u[0] * v[1] - u[1] * v[0]) * _dist(p0, fim) < eps * 2:
                return ("L", fim)
        elif a[0] == b[0] == "C":
            ca, cb = _circulo_da_cubica(p0, a, eps * 3), _circulo_da_cubica(meio, b, eps * 3)
            if ca and cb and _dist(ca, cb) < eps * 12 and abs(ca[2] - cb[2]) < eps * 12:
                cx, cy, r = ca
                g0 = math.degrees(math.atan2(p0[1] - cy, p0[0] - cx))
                gm = math.degrees(math.atan2(meio[1] - cy, meio[0] - cx))
                g1 = math.degrees(math.atan2(fim[1] - cy, fim[0] - cx))
                d1 = (gm - g0 + 180) % 360 - 180
                d2 = (g1 - gm + 180) % 360 - 180
                if d1 * d2 > 0 and abs(d1 + d2) <= 90.5:
                    novo = _arco_segs(cx, cy, r, r, g0, g0 + d1 + d2)[0]
                    return ("C", novo[1], novo[2], fim)
        return None

    mudou = True
    while mudou and len(segs) > 2:
        mudou = False
        i, atual, saida = 0, ini, []
        while i < len(segs):
            if i + 1 < len(segs):
                f = tenta(atual, segs[i], segs[i + 1])
                if f:
                    saida.append(f)
                    atual = f[-1]
                    i += 2
                    mudou = True
                    continue
            saida.append(segs[i])
            atual = segs[i][-1]
            i += 1
        segs = saida
        # o ponto inicial também pode ser um nó inútil
        if len(segs) > 2:
            p_ult = segs[-2][-1]
            f = tenta(p_ult, segs[-1], segs[0])
            if f:
                segs = segs[1:-1] + [f]
                ini = f[-1]
                mudou = True
    return segs, ini


def _area_contorno(c):
    ini, segs = c
    a, atual = 0.0, ini
    for s in segs:
        for p in _seg_pontos(atual, s, 16):
            a += atual[0] * p[1] - p[0] * atual[1]
            atual = p
    a += atual[0] * ini[1] - ini[0] * atual[1]
    return a / 2


def _comprimento(p0, seg, n=24):
    if seg[0] == "L":
        return _dist(p0, seg[1])
    t, atual = 0.0, p0
    for p in _seg_pontos(p0, seg, n):
        t += _dist(atual, p)
        atual = p
    return t


def _t_no_comprimento(p0, seg, alvo, n=64):
    """Parâmetro t onde a curva já percorreu `alvo` a partir do começo."""
    if seg[0] == "L":
        return alvo / max(_dist(p0, seg[1]), 1e-9)
    acum, atual = 0.0, p0
    for i in range(1, n + 1):
        p = _bez(p0, *seg[1:], i / n)
        passo = _dist(atual, p)
        if acum + passo >= alvo:
            return (i - 1 + (alvo - acum) / max(passo, 1e-12)) / n
        acum += passo
        atual = p
    return 1.0


def _cortar(p0, seg, t):
    """Divide um segmento em t e devolve (primeira metade, ponto, segunda metade)."""
    if seg[0] == "L":
        m = _soma(p0, _vezes(_sub(seg[1], p0), t))
        return ("L", m), m, ("L", seg[1])
    a, b = _dividir(p0, *seg[1:], t)
    return ("C",) + a[1:], a[3], ("C",) + b[1:]


def _arredondar_contorno(contorno, raio, quais, angulo_min, lado):
    ini, segs = contorno
    n = len(segs)
    if n < 2:
        return contorno
    inicios = [ini] + [s[-1] for s in segs[:-1]]
    comp = [_comprimento(p, s) for p, s in zip(inicios, segs)]
    recuo = [0.0] * n  # recuo no canto entre segs[i-1] e segs[i]
    for i in range(n):
        t_ent = _tangente(inicios[i - 1], segs[i - 1], True)
        t_sai = _tangente(inicios[i], segs[i], False)
        cruz = t_ent[0] * t_sai[1] - t_ent[1] * t_sai[0]
        esc = max(-1, min(1, t_ent[0] * t_sai[0] + t_ent[1] * t_sai[1]))
        giro = math.degrees(math.acos(esc))
        if giro < angulo_min:
            continue
        externo = cruz * lado > 0
        if (quais.startswith("ext") and not externo) or (quais.startswith("int") and externo):
            continue
        recuo[i] = raio * math.tan(math.radians(min(giro, 178)) / 2)
    for i in range(n):  # dois cantos no mesmo lado dividem o espaço disponível
        a, b = i, (i + 1) % n
        total = recuo[a] + recuo[b]
        if total > comp[i] * 0.999 and total > 0:
            k = comp[i] * 0.999 / total
            recuo[a] = min(recuo[a], recuo[a] * k)
            recuo[b] = min(recuo[b], recuo[b] * k)
    novos, primeiro = [], None
    for i in range(n):
        p0, seg, L = inicios[i], segs[i], comp[i]
        d0, d1 = recuo[i], recuo[(i + 1) % n]
        meio, comeco = seg, p0
        if d0 > 1e-6:
            _, comeco, meio = _cortar(p0, meio, _t_no_comprimento(p0, seg, d0))
        if d1 > 1e-6:
            resto = max(L - d0 - d1, 0)
            meio, fim, _ = _cortar(comeco, meio, _t_no_comprimento(comeco, meio, resto))
        if primeiro is None:
            primeiro = comeco
        if _comprimento(comeco, meio) > 1e-4:
            novos.append(meio)
        if d1 > 1e-6:  # filete até o começo do próximo segmento
            prox, p_prox = segs[(i + 1) % n], inicios[(i + 1) % n]
            _, chega, resto_prox = _cortar(p_prox, prox, _t_no_comprimento(p_prox, prox, d1))
            sai = meio[-1]
            t1 = _tangente(comeco, meio, True)
            t2 = _tangente(chega, resto_prox, False)
            esc = max(-1, min(1, t1[0] * t2[0] + t1[1] * t2[1]))
            ang = math.acos(esc)
            corda = _dist(sai, chega)
            if ang < 1e-3 or corda < 1e-9:
                novos.append(("L", chega))
            else:
                r = corda / (2 * math.sin(ang / 2))
                h = 4 / 3 * math.tan(ang / 4) * r
                novos.append(("C", _soma(sai, _vezes(t1, h)), _sub(chega, _vezes(t2, h)), chega))
    return (primeiro, novos)


def _melhor_cubica(pts, t0, t1, tol=0.0, voltas=16):
    """Uma cúbica só para a sequência de pontos. Devolve (segmento, erro, índice do pior ponto)."""
    u = [0.0]
    for a, b in zip(pts, pts[1:]):
        u.append(u[-1] + _dist(a, b))
    u = [v / u[-1] for v in u]
    corda = _dist(pts[0], pts[-1])
    melhor = None
    for _ in range(voltas):
        c00 = c01 = c11 = x0 = x1 = 0.0
        for p, t in zip(pts, u):
            b0, b1 = (1 - t) ** 3, 3 * t * (1 - t) ** 2
            b2, b3 = 3 * t * t * (1 - t), t ** 3
            a0, a1 = _vezes(t0, b1), _vezes(t1, b2)
            c00 += a0[0] * a0[0] + a0[1] * a0[1]
            c01 += a0[0] * a1[0] + a0[1] * a1[1]
            c11 += a1[0] * a1[0] + a1[1] * a1[1]
            r = (p[0] - (pts[0][0] * (b0 + b1) + pts[-1][0] * (b2 + b3)),
                 p[1] - (pts[0][1] * (b0 + b1) + pts[-1][1] * (b2 + b3)))
            x0 += a0[0] * r[0] + a0[1] * r[1]
            x1 += a1[0] * r[0] + a1[1] * r[1]
        det = c00 * c11 - c01 * c01
        al = be = 0.0
        if abs(det) > 1e-12:
            al, be = (x0 * c11 - x1 * c01) / det, (c00 * x1 - c01 * x0) / det
        if al < corda * 1e-3 or be < corda * 1e-3:
            al = be = corda / 3
        cur = (pts[0], _soma(pts[0], _vezes(t0, al)), _soma(pts[-1], _vezes(t1, be)), pts[-1])
        erro, onde = 0.0, len(pts) // 2
        for i, (p, t) in enumerate(zip(pts, u)):
            e = _dist(_bez(*cur, t), p)
            if e > erro:
                erro, onde = e, i
        if melhor is None or erro < melhor[1]:
            melhor = (("C", cur[1], cur[2], cur[3]), erro, onde)
        if erro < tol:
            break
        novo = []
        for p, t in zip(pts, u):  # aproxima cada ponto da curva (Newton-Raphson)
            q = _bez(*cur, t)
            d1 = [_vezes(_sub(cur[i + 1], cur[i]), 3) for i in range(3)]
            d2 = [_vezes(_sub(d1[i + 1], d1[i]), 2) for i in range(2)]
            a = tuple((1 - t) ** 2 * d1[0][k] + 2 * t * (1 - t) * d1[1][k] + t * t * d1[2][k] for k in (0, 1))
            b = tuple((1 - t) * d2[0][k] + t * d2[1][k] for k in (0, 1))
            num = (q[0] - p[0]) * a[0] + (q[1] - p[1]) * a[1]
            den = a[0] ** 2 + a[1] ** 2 + (q[0] - p[0]) * b[0] + (q[1] - p[1]) * b[1]
            novo.append(min(1.0, max(0.0, t - num / den)) if abs(den) > 1e-12 else t)
        u = novo
    return melhor


def _ajuste_schneider(pts, t0, t1, tol, prof=0):
    """Ajusta pontos ao menor número de cúbicas dentro da tolerância (Schneider, Graphics Gems)."""
    if len(pts) == 2:
        h = _dist(pts[0], pts[1]) / 3
        return [("C", _soma(pts[0], _vezes(t0, h)), _soma(pts[1], _vezes(t1, h)), pts[1])]
    seg, erro, onde = _melhor_cubica(pts, t0, t1, tol)
    if erro < tol:
        return [seg]
    if prof > 12:
        return [("L", p) for p in pts[1:]]
    onde = _inflexao(pts) or onde
    onde = min(max(onde, 1), len(pts) - 2)
    tm = _unit(_sub(pts[onde - 1], pts[onde + 1]))
    if tm == (0.0, 0.0):
        tm = _unit(_sub(pts[onde - 1], pts[onde]))
    return (_ajuste_schneider(pts[:onde + 1], t0, tm, tol, prof + 1)
            + _ajuste_schneider(pts[onde:], _vezes(tm, -1), t1, tol, prof + 1))


def _inflexao(pts):
    """Índice onde a curvatura troca de lado de forma clara (melhor lugar para dividir um S)."""
    sinais, acum = [], 0.0
    for i in range(1, len(pts) - 1):
        a, b = _unit(_sub(pts[i], pts[i - 1])), _unit(_sub(pts[i + 1], pts[i]))
        sinais.append(math.degrees(math.asin(max(-1, min(1, a[0] * b[1] - a[1] * b[0])))))
    total = sum(abs(v) for v in sinais)
    if total < 4:
        return None
    for i, v in enumerate(sinais):
        acum += v
        resto = sum(sinais[i + 1:])
        if acum * resto < 0 and min(abs(acum), abs(resto)) > total * 0.2:
            prox = next((w for w in sinais[i + 1:] if abs(w) > 0.05), 0)
            if prox * acum < 0:
                return i + 1
    return None


def _extremos_t(p0, seg):
    """Valores de t em que a curva fica horizontal ou vertical."""
    r = []
    for k in (0, 1):
        a, b, c, d = p0[k], seg[1][k], seg[2][k], seg[3][k]
        A, B, C = -a + 3 * b - 3 * c + d, 2 * (a - 2 * b + c), b - a
        if abs(A) < 1e-9:
            if abs(B) > 1e-9:
                r.append(-C / B)
        elif B * B - 4 * A * C >= 0:
            q = math.sqrt(B * B - 4 * A * C)
            r += [(-B + q) / (2 * A), (-B - q) / (2 * A)]
    return sorted(t for t in r if 0.002 < t < 0.998)


def _reajustar(contorno, tol, canto):
    """
    Redesenha com o mínimo de curvas. Mantém cantos, retas longas e arcos exatos;
    nas curvas, põe os nós nos extremos, como se faz em desenho de letras.
    """
    ini, segs = contorno
    n = len(segs)
    if n < 2:
        return contorno
    inicios = [ini] + [s[-1] for s in segs[:-1]]
    xs, ys = [p[0] for p in inicios], [p[1] for p in inicios]
    tam = max(max(xs) - min(xs), max(ys) - min(ys), 1e-6)

    def giro(i):  # mudança de direção entre segs[i-1] e segs[i]
        a = _tangente(inicios[i - 1], segs[i - 1], True)
        b = _tangente(inicios[i], segs[i], False)
        return math.degrees(math.acos(max(-1, min(1, a[0] * b[0] + a[1] * b[1]))))

    giros = [giro(i) for i in range(n)]
    fixo = []
    for i, (p, s) in enumerate(zip(inicios, segs)):
        if s[0] == "L":
            facetado = all(segs[j][0] == "L" and 0.8 < giros[g] < canto
                           for j, g in ((i - 1, i), ((i + 1) % n, (i + 1) % n)))
            fixo.append(_dist(p, s[1]) > tam * 0.05 and not facetado)
        else:
            c = _circulo_da_cubica(p, s, tol * 0.1)
            fixo.append(bool(c) and _comprimento(p, s) / max(c[2], 1e-9) > math.radians(50))
    cortes = [i for i in range(n) if giros[i] > canto or fixo[i] or fixo[i - 1]]
    fechado = not cortes  # volta inteira sem canto: começa em um extremo
    trechos = []
    for k, c in enumerate(cortes or [0]):
        fim, idx, i = (cortes or [0])[(k + 1) % len(cortes or [0])], [], c
        while True:
            idx.append(i)
            i = (i + 1) % n
            if i == fim:
                break
        trechos.append(idx)
    saida, comeco = [], None
    for idx in trechos:
        if len(idx) == 1 and (fixo[idx[0]] or segs[idx[0]][0] == "L"):
            comeco = comeco or inicios[idx[0]]
            saida.append(segs[idx[0]])
            continue
        pts, marcas = [inicios[idx[0]]], {}
        for i in idx:
            p, s = inicios[i], segs[i]
            if s[0] == "L":
                pts += [_soma(p, _vezes(_sub(s[1], p), t)) for t in (0.5, 1)]
                continue
            ext = _extremos_t(p, s)
            for t in sorted(set(j / 10 for j in range(1, 11)) | set(ext)):
                pts.append(_bez(p, *s[1:], t))
                if t in ext:
                    marcas[len(pts) - 1] = True
        limpos, mapa = [pts[0]], [0]
        for j, p in enumerate(pts[1:], 1):
            if _dist(p, limpos[-1]) > 1e-5:
                limpos.append(p)
                mapa.append(j)
        if len(limpos) < 2:
            continue
        tg = [_unit(_sub(limpos[min(j + 1, len(limpos) - 1)], limpos[max(j - 1, 0)])) for j in range(len(limpos))]
        for j in range(1, len(limpos) - 1):  # extremo que já caía em cima de um nó
            a, b = _sub(limpos[j], limpos[j - 1]), _sub(limpos[j + 1], limpos[j])
            if a[0] * b[0] < 0 or a[1] * b[1] < 0:
                marcas.setdefault(mapa[j], True)
        nos, ultimo = [], limpos[0]
        for j in range(1, len(limpos) - 1):
            if marcas.get(mapa[j]) and _dist(limpos[j], ultimo) > max(tam * 0.015, tol * 5) \
                    and _dist(limpos[j], limpos[-1]) > max(tam * 0.015, tol * 5):
                nos.append(j)
                ultimo = limpos[j]

        def eixo(v):  # num extremo a tangente é exatamente horizontal ou vertical
            return (math.copysign(1, v[0]), 0.0) if abs(v[0]) > abs(v[1]) else (0.0, math.copysign(1, v[1]))

        t_ini = _tangente(inicios[idx[0]], segs[idx[0]], False)
        t_fim = _tangente(inicios[idx[-1]], segs[idx[-1]], True)
        if fechado and nos:
            g = nos[0]
            volta = limpos[:-1] if _dist(limpos[0], limpos[-1]) < 1e-3 else limpos
            limpos = volta[g:] + volta[:g] + [volta[g]]
            t_ini = t_fim = eixo(tg[g])
            tg = tg[g:len(volta)] + tg[:g] + [tg[g]]
            nos = [j - g for j in nos[1:]]
        comeco = comeco or limpos[0]
        limites = [0] + nos + [len(limpos) - 1]
        for a, b in zip(limites, limites[1:]):
            ta = t_ini if a == 0 else eixo(tg[a])
            tb = t_fim if b == len(limpos) - 1 else eixo(tg[b])
            saida += _ajuste_schneider(limpos[a:b + 1], ta, _vezes(tb, -1), tol)
    return (comeco, saida) if saida else contorno


# --------------------------------------------------------------------------
# Formas básicas
# --------------------------------------------------------------------------
def _com_guia(contorno, tipo="circulo"):
    return Forma([contorno], [(tipo, contorno[0], contorno[1])])


def circulo(cx, cy, r):
    return _com_guia((_no_arco(cx, cy, r, r, 0), _arco_segs(cx, cy, r, r, 0, 360)))


def elipse(cx, cy, rx, ry):
    return _com_guia((_no_arco(cx, cy, rx, ry, 0), _arco_segs(cx, cy, rx, ry, 0, 360)))


def anel(cx, cy, r_externo, espessura):
    """Círculo vazado. `espessura` é a largura da faixa."""
    ri = r_externo - espessura
    fora, dentro = circulo(cx, cy, r_externo), circulo(cx, cy, ri)
    furo = (_no_arco(cx, cy, ri, ri, 0), _arco_segs(cx, cy, ri, ri, 0, -360))
    return Forma(fora.contornos + [furo], fora.guias + dentro.guias)


def arco(cx, cy, r, inicio, fim, espessura, ponta="reta"):
    """Faixa em arco centrada no raio r, de `inicio` a `fim` graus. ponta: 'reta' ou 'redonda'."""
    re_, ri, m = r + espessura / 2, r - espessura / 2, espessura / 2
    segs = _arco_segs(cx, cy, re_, re_, inicio, fim)
    sentido = 1 if fim > inicio else -1
    if ponta.startswith("red"):
        c = _no_arco(cx, cy, r, r, fim)
        segs += _arco_segs(*c, m, m, fim, fim + 180 * sentido)
    else:
        segs.append(("L", _no_arco(cx, cy, ri, ri, fim)))
    segs += _arco_segs(cx, cy, ri, ri, fim, inicio)
    p0 = _no_arco(cx, cy, re_, re_, inicio)
    if ponta.startswith("red"):
        c = _no_arco(cx, cy, r, r, inicio)
        segs += _arco_segs(*c, m, m, inicio + 180, inicio + 180 + 180 * sentido)
        segs[-1] = segs[-1][:-1] + (p0,)
    else:
        segs.append(("L", p0))
    g = circulo(cx, cy, re_).guias + circulo(cx, cy, ri).guias
    return Forma([(p0, segs)], g)


def setor(cx, cy, r, inicio, fim):
    """Fatia de pizza."""
    p0 = _no_arco(cx, cy, r, r, inicio)
    segs = _arco_segs(cx, cy, r, r, inicio, fim) + [("L", (cx, cy)), ("L", p0)]
    return Forma([(p0, segs)], circulo(cx, cy, r).guias)


def retangulo(x, y, largura, altura, raio=0):
    """raio pode ser um número ou (sup_esq, sup_dir, inf_dir, inf_esq)."""
    rs = list(raio) if isinstance(raio, (tuple, list)) else [raio] * 4
    lim = min(largura, altura) / 2
    rs = [min(max(r, 0), lim if not isinstance(raio, (tuple, list)) else min(largura, altura)) for r in rs]
    a, b, c, d = rs
    x1, y1 = x + largura, y + altura
    ini = (x + a, y)
    segs = [("L", (x1 - b, y))]
    if b: segs += _arco_segs(x1 - b, y + b, b, b, -90, 0)
    segs.append(("L", (x1, y1 - c)))
    if c: segs += _arco_segs(x1 - c, y1 - c, c, c, 0, 90)
    segs.append(("L", (x + d, y1)))
    if d: segs += _arco_segs(x + d, y1 - d, d, d, 90, 180)
    segs.append(("L", (x, y + a)))
    if a: segs += _arco_segs(x + a, y + a, a, a, 180, 270)
    guia = ("linha", (x, y), [("L", (x1, y)), ("L", (x1, y1)), ("L", (x, y1)), ("L", (x, y))])
    return Forma([(ini, segs)], [guia])._limpar()


def capsula(x, y, largura, altura):
    return retangulo(x, y, largura, altura, min(largura, altura) / 2)


def poligono(pontos):
    pts = [tuple(map(float, p)) for p in pontos]
    cont = (pts[0], [("L", p) for p in pts[1:]] + [("L", pts[0])])
    return _com_guia(cont, "linha")


def poligono_regular(cx, cy, r, lados, rotacao=-90):
    """Polígono inscrito no raio r. rotacao=-90 deixa uma ponta para cima."""
    f = poligono([_no_arco(cx, cy, r, r, rotacao + 360 * i / lados) for i in range(lados)])
    f.guias += circulo(cx, cy, r).guias
    return f


def estrela(cx, cy, r_externo, r_interno, pontas, rotacao=-90):
    pts = [_no_arco(cx, cy, *(2 * (r_externo if i % 2 == 0 else r_interno,)),
                    rotacao + 180 * i / pontas) for i in range(pontas * 2)]
    f = poligono(pts)
    f.guias = circulo(cx, cy, r_externo).guias + circulo(cx, cy, r_interno).guias
    return f


_OITAVOS = {}


def _oitavo_superelipse(n):
    """
    Melhor curva para um oitavo da superelipse de raio 1, de (1, 0) até a diagonal (k, k).
    A segunda alça nunca passa da borda: se passasse, o lado ganharia um calombo no meio.
    """
    if n in _OITAVOS:
        return _OITAVOS[n]
    k = 2 ** (-1 / n)

    def erro(h, u):
        pior = 0.0
        for i in range(1, 20):
            t = i / 20
            c0, c1, c2, c3 = (1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3
            x, y = c0 + c1 + c2 * (k + u) + c3 * k, c1 * h + c2 * (k - u) + c3 * k
            pior = max(pior, abs((abs(x) ** n + abs(y) ** n) ** (1 / n) - 1))
        return pior

    h0, h1, u0, u1 = 0.02, k, 0.01 * (1 - k), 1 - k
    for _ in range(5):
        melhor = min((erro(h0 + (h1 - h0) * a / 14, u0 + (u1 - u0) * b / 14), h0 + (h1 - h0) * a / 14,
                      u0 + (u1 - u0) * b / 14) for a in range(15) for b in range(15))
        _, h, u = melhor
        dh, du = (h1 - h0) / 9, (u1 - u0) / 9
        h0, h1, u0, u1 = max(0.01, h - dh), min(k, h + dh), max(1e-4, u - du), min(1 - k, u + du)
    _OITAVOS[n] = (h, u, k)
    return _OITAVOS[n]


def superelipse(cx, cy, largura, altura, n=4.0):
    """Squircle: entre o círculo (n=2) e o quadrado (n alto). n=4 é o clássico. Sai com 8 nós."""
    a, b = largura / 2, altura / 2
    h, u, k = _oitavo_superelipse(round(float(n), 3))
    quarto = [[(1, h), (k + u, k - u), (k, k)], [(k - u, k + u), (h, 1), (0, 1)]]
    segs = []
    for q in range(4):
        for seg in quarto:
            pts = []
            for x, y in seg:
                for _ in range(q):
                    x, y = -y, x
                pts.append((cx + a * x, cy + b * y))
            segs.append(("C", *pts))
    return Forma([((cx + a, cy), segs)], retangulo(cx - a, cy - b, largura, altura).guias)


def folha(x0, y0, x1, y1, curvatura=0.5):
    """Lente entre dois pontos (pétala, folha, olho). curvatura 1 = dois semicírculos."""
    corda = _dist((x0, y0), (x1, y1))
    flecha = max(1e-3, min(1, curvatura)) * corda / 2
    r = (corda * corda / 4 + flecha * flecha) / (2 * flecha)
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    ux, uy = _unit((x1 - x0, y1 - y0))
    h = r - flecha
    a = circulo(mx - uy * h, my + ux * h, r)
    b = circulo(mx + uy * h, my - ux * h, r)
    return a & b


def gota(cx, cy, r, altura):
    """Gota com a ponta para cima: círculo em (cx, cy) e ponta tangente, `altura` acima do centro."""
    altura = max(altura, r * 1.02)
    a = math.degrees(math.acos(r / altura))
    g0, g1 = -90 + a, -90 - a + 360
    p0 = _no_arco(cx, cy, r, r, g0)
    ponta = (cx, cy - altura)
    segs = _arco_segs(cx, cy, r, r, g0, g1) + [("L", ponta), ("L", p0)]
    return Forma([(p0, segs)], circulo(cx, cy, r).guias)


def traco(pontos, espessura, ponta="reta", junta="viva", fechado=False):
    """Linha com espessura, já expandida. `pontos` é lista de (x, y) ou um `d` de SVG."""
    from fontTools.pens.transformPen import TransformPen
    from fontTools.svgLib.path import parse_path
    caps = {"reta": pathops.LineCap.BUTT_CAP, "redonda": pathops.LineCap.ROUND_CAP,
            "quadrada": pathops.LineCap.SQUARE_CAP}
    joins = {"viva": pathops.LineJoin.MITER_JOIN, "redonda": pathops.LineJoin.ROUND_JOIN,
             "chanfrada": pathops.LineJoin.BEVEL_JOIN}

    def desenhar(pen):
        if isinstance(pontos, str):
            parse_path(pontos, pen)
            return
        pts = [tuple(map(float, q)) for q in pontos]
        pen.moveTo(pts[0])
        for q in pts[1:]:
            pen.lineTo(q)
        pen.closePath() if fechado else pen.endPath()

    medida = pathops.Path()
    desenhar(medida.getPen())
    x0, y0, x1, y1 = medida.bounds
    tam = max(x1 - x0, y1 - y0, espessura)
    k = _AMPLIA / tam
    p = pathops.Path()
    desenhar(TransformPen(p.getPen(), (k, 0, 0, k, 0, 0)))
    p.stroke(espessura * k, caps[ponta], joins[junta], 10)
    f = Forma._simples(p).escalar(1 / k, centro=(0, 0))._limpar()
    return f.suavizar(0.0005 * tam) if (isinstance(pontos, str) or "redonda" in (ponta, junta)) else f


def onda(x, y, largura, amplitude, ciclos, espessura, ponta="redonda"):
    """Faixa ondulada horizontal, da esquerda para a direita."""
    meia = largura / (ciclos * 2)
    d, px = f"M{x} {y}", x
    for i in range(round(ciclos * 2)):
        s = -1 if i % 2 == 0 else 1
        d += (f"C{px + meia * .3642} {y + s * amplitude * 4 / 3} "
              f"{px + meia * .6358} {y + s * amplitude * 4 / 3} {px + meia} {y}")
        px += meia
    return traco(d, espessura, ponta, "redonda")


def caminho(d):
    """Importa um `d` de SVG (todos os comandos). Curvas abertas são fechadas."""
    from fontTools.svgLib.path import parse_path
    p = pathops.Path()
    parse_path(d, p.getPen())
    try:
        p.simplify()
    except pathops.PathOpsError:
        pass
    return Forma._do_skia(p)


# --------------------------------------------------------------------------
# Composição de formas
# --------------------------------------------------------------------------
def unir(formas):
    formas = [f for f in formas if f and f.contornos]
    if not formas:
        return Forma()
    r = Forma(list(formas[0].contornos), list(formas[0].guias))
    for f in formas[1:]:
        r = r + f
    return r


def intersectar(formas):
    r = formas[0]
    for f in formas[1:]:
        r = r & f
    return r


def repetir_radial(forma, n, cx, cy, inicio=0, juntar=True):
    """Repete em volta de um centro. juntar=False devolve a lista (para alternar cores)."""
    copias = [forma.girar(inicio + 360 * i / n, (cx, cy)) for i in range(n)]
    return unir(copias) if juntar else copias


def repetir_linear(forma, n, dx, dy=0, juntar=True):
    copias = [forma.mover(dx * i, dy * i) for i in range(n)]
    return unir(copias) if juntar else copias


def por_cima(frente, fundo, folga, regiao=None):
    """
    Abre uma folga no `fundo` onde a `frente` passa por cima. Devolve (frente, fundo).
    Para entrelaçar de verdade, chame uma vez por cruzamento e limite com `regiao`
    (uma Forma que cobre só aquele cruzamento), alternando quem é a frente.
    """
    corte = frente.deslocar(folga, "vivo")
    return frente, fundo - (corte & regiao if regiao is not None else corte)


# --------------------------------------------------------------------------
# Texto em curvas
# --------------------------------------------------------------------------
def _pen_para_forma(glifos, nome, escala):
    from fontTools.pens.transformPen import TransformPen
    p = pathops.Path()
    # glyphSet permite letras compostas (ã, ç, é, i)
    glifos[nome].draw(TransformPen(p.getPen(glyphSet=glifos), (escala, 0, 0, -escala, 0, 0)))
    try:
        p.simplify(fix_winding=True)
    except pathops.PathOpsError:
        pass
    return Forma._do_skia(p)


def texto(conteudo, fonte, tamanho=100, espaco=0, eixos=None, recursos=None,
          otico=0.0, x=0, y=0):
    """
    Texto em curvas, com a linha de base em y e começando em x.

    fonte     arquivo .ttf, .otf, .woff ou .woff2
    espaco    tracking em milésimos de em (igual ao Illustrator)
    eixos     fonte variável, ex. {"wght": 650}
    recursos  OpenType, ex. {"ss01": True, "liga": False}
    otico     0 a 1: quanto igualar o espaço entre letras pelo desenho
    """
    from fontTools.ttLib import TTFont
    f = TTFont(str(fonte), lazy=True)
    upm = f["head"].unitsPerEm
    k = tamanho / upm
    glifos = f.getGlyphSet(location=eixos) if eixos else f.getGlyphSet()
    ordem = f.getGlyphOrder()
    cmap = f.getBestCmap()
    falta = sorted({c for c in conteudo if ord(c) not in cmap and not c.isspace()})
    if falta:
        raise ValueError(f"A fonte não tem: {' '.join(falta)}")
    corrida = None
    try:
        import uharfbuzz as hb
        buf = io.BytesIO()
        f2 = TTFont(str(fonte))
        f2.flavor = None
        f2.save(buf)
        hbf = hb.Font(hb.Face(buf.getvalue()))
        if eixos:
            hbf.set_variations(eixos)
        b = hb.Buffer()
        b.add_str(conteudo)
        b.guess_segment_properties()
        hb.shape(hbf, b, recursos or {})
        corrida = [(ordem[i.codepoint], q.x_advance, q.x_offset, q.y_offset, conteudo[i.cluster])
                   for i, q in zip(b.glyph_infos, b.glyph_positions)]
    except ImportError:
        print("aviso: sem uharfbuzz, o kerning da fonte não foi aplicado "
              "(use otico=0.6 ou instale uharfbuzz)", file=sys.stderr)
    if corrida is None:
        corrida = [(cmap.get(ord(c), ".notdef"), glifos[cmap.get(ord(c), ".notdef")].width, 0, 0, c)
                   for c in conteudo]
    letras, px, chars, apos_espaco, travados = [], 0.0, [], False, set()
    for nome, avanco, ox, oy, car in corrida:
        g = _pen_para_forma(glifos, nome, k)
        if g.contornos:
            letras.append(g.mover((px + ox) * k, -oy * k))
            # espaço entre palavras e pontuação ficam como a fonte desenhou
            if len(letras) > 1 and (apos_espaco or not car.isalnum() or not chars[-1].isalnum()):
                travados.add(len(letras) - 2)
            chars.append(car)
            apos_espaco = False
        else:
            apos_espaco = True
        px += avanco + espaco * upm / 1000
    if not letras:
        raise ValueError("Nada para desenhar")

    def altura_de(c):
        if ord(c) in cmap:
            g = _pen_para_forma(glifos, cmap[ord(c)], k)
            return -g.caixa[1] if g.contornos else 0
        return 0

    haste = 0.0
    if ord("l") in cmap or ord("I") in cmap:
        g = _pen_para_forma(glifos, cmap.get(ord("l"), cmap.get(ord("I"))), k)
        faixa = _extremos_x(g, (g.caixa[1] + g.caixa[3]) / 2)
        haste = faixa[1] - faixa[0] if faixa else 0
    met = {"altura_x": altura_de("x"), "altura_maiuscula": altura_de("H"), "haste": haste,
           "tamanho": tamanho, "linha_base": 0.0}
    if otico:
        letras = espacar_otico(letras, otico, tamanho, travados=travados)
    dx = x - min(l.caixa[0] for l in letras)
    return Texto(letras, met).mover(dx, y)


def _extremos_x(forma, y):
    """Menor e maior x com tinta na altura y."""
    xs = []
    for pts in forma._poligonos(12):
        for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
            if (y0 <= y < y1) or (y1 <= y < y0):
                xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
    return (min(xs), max(xs)) if xs else None


def espacar_otico(letras, forca=1.0, tamanho=100, alvo=None, travados=()):
    """
    Iguala a área de branco entre as letras (o que o olho lê como espaço regular).
    `travados` são os índices dos pares que não devem mudar (espaço entre palavras, pontuação).
    """
    lim, medidas, minimos = 0.16 * tamanho, [], []
    for a, b in zip(letras, letras[1:]):
        ca, cb = a.caixa, b.caixa
        perto = float("inf")
        y0, y1 = max(ca[1], cb[1]), min(ca[3], cb[3])
        if y1 - y0 < 0.1 * tamanho:
            y0, y1 = min(ca[1], cb[1]), max(ca[3], cb[3])
        soma, n = 0.0, 36
        for i in range(n):
            y = y0 + (y1 - y0) * (i + 0.5) / n
            ea, eb = _extremos_x(a, y), _extremos_x(b, y)
            soma += (min(ca[2] - ea[1], lim) if ea else lim) + (min(eb[0] - cb[0], lim) if eb else lim)
            if ea and eb:
                perto = min(perto, eb[0] - ea[1])
        medidas.append(soma / n + cb[0] - ca[2])
        minimos.append(perto)
    livres = [m for i, m in enumerate(medidas) if i not in travados]
    if not livres:
        return letras
    alvo = alvo if alvo is not None else sorted(livres)[len(livres) // 2]
    saida, desl = [letras[0]], 0.0
    for i, (m, l) in enumerate(zip(medidas, letras[1:])):
        if i not in travados:
            passo = (alvo - m) * forca
            if passo < 0 and minimos[i] != float("inf"):  # nunca deixa duas letras encostarem
                passo = max(passo, -max(0.0, minimos[i] - 0.05 * tamanho))
            desl += passo
        saida.append(l.mover(desl, 0))
    return saida


# --------------------------------------------------------------------------
# Marca: desenho com cores e grupos
# --------------------------------------------------------------------------
class Marca:
    """Conjunto de formas com cor (token ou hex) e grupo (simbolo, nome, assinatura)."""

    def __init__(self, cores=None, nome="logo"):
        self.cores = dict(cores or {"primaria": "#111111"})
        self.nome = nome
        self.itens = []  # {"forma", "cor", "grupo"}

    def por(self, forma, cor="primaria", grupo="simbolo"):
        if isinstance(forma, Marca):
            for i in forma.itens:
                self.itens.append(dict(i))
            for t, h in forma.cores.items():
                self.cores.setdefault(t, h)
            return self
        self.itens.append({"forma": forma, "cor": cor, "grupo": grupo})
        return self

    def hex(self, cor, mapa=None):
        """Valor final da cor. Ordem: troca específica, troca geral ('*'), paleta da marca."""
        mapa = mapa or {}
        c = mapa.get(cor) or mapa.get("*") or self.cores.get(cor, cor)
        if re.fullmatch(r"#[0-9a-fA-F]{3}", str(c)):
            c = "#" + "".join(v * 2 for v in c[1:])
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", str(c)):
            raise ValueError(f"Cor sem valor: {cor!r}. Defina em Marca(cores=...).")
        return c.upper()

    @property
    def caixa(self):
        cs = [i["forma"].caixa for i in self.itens if i["forma"].contornos]
        return (min(c[0] for c in cs), min(c[1] for c in cs), max(c[2] for c in cs), max(c[3] for c in cs))

    @property
    def largura(self): c = self.caixa; return c[2] - c[0]

    @property
    def altura(self): c = self.caixa; return c[3] - c[1]

    def _transformar(self, metodo, *a, **k):
        m = Marca(self.cores, self.nome)
        m.itens = [{**i, "forma": getattr(i["forma"], metodo)(*a, **k)} for i in self.itens]
        return m

    def mover(self, dx=0, dy=0): return self._transformar("mover", dx, dy)

    def escalar(self, s, centro=None):
        c = self.caixa
        return self._transformar("escalar", s, s, centro or ((c[0] + c[2]) / 2, (c[1] + c[3]) / 2))

    def ajustar(self, largura=None, altura=None, x=0, y=0):
        c = self.caixa
        k = largura / self.largura if largura else altura / self.altura if altura else 1
        return self.mover(-c[0], -c[1]).escalar(k, (0, 0)).mover(x, y)

    def grupo(self, nome):
        m = Marca(self.cores, self.nome)
        m.itens = [dict(i) for i in self.itens if i["grupo"] == nome]
        return m

    def silhueta(self):
        return unir([i["forma"] for i in self.itens])

    def svg(self, margem=0, fundo=None, cores=None, lado=None, casas=2, titulo=None, otico=False):
        """
        margem  respiro em unidades do desenho
        lado    tela quadrada desse tamanho, com a marca centralizada dentro da margem
        otico   no quadrado, centraliza pela massa (70%) em vez da caixa
        cores   {"token": "#hex"} para trocar cores; {"*": "#hex"} pinta tudo de uma cor
        """
        x0, y0, x1, y1 = self.caixa
        if lado:
            util = lado - 2 * margem
            k = util / max(x1 - x0, y1 - y0)
            m = self.ajustar(largura=(x1 - x0) * k)
            w, h = m.largura, m.altura
            dx, dy = (lado - w) / 2, (lado - h) / 2
            if otico:
                cx, cy = m.silhueta().centroide
                dx += max(-margem * .5, min(margem * .5, (w / 2 - cx) * 0.7))
                dy += max(-margem * .5, min(margem * .5, (h / 2 - cy) * 0.7))
            m = m.mover(dx, dy)
            W = H = lado
        else:
            m = self.mover(margem - x0, margem - y0)
            W, H = x1 - x0 + 2 * margem, y1 - y0 + 2 * margem

        def n(v): return f"{v:.{casas}f}".rstrip("0").rstrip(".")
        t = titulo or self.nome
        t = t.replace("&", "&amp;").replace("<", "&lt;").replace('"', "&quot;")
        out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {n(W)} {n(H)}" '
               f'role="img" aria-label="{t}">', f"<title>{t}</title>"]
        if fundo:
            out.append(f'<rect id="fundo" width="{n(W)}" height="{n(H)}" fill="{fundo}"/>')
        grupos = []
        for i in m.itens:
            if i["grupo"] not in grupos:
                grupos.append(i["grupo"])
        for g in grupos:
            out.append(f'<g id="{g}">')
            for i in m.itens:
                if i["grupo"] == g and i["forma"].contornos:
                    tok = f' data-cor="{i["cor"]}"' if not str(i["cor"]).startswith("#") else ""
                    out.append(f'<path{tok} fill="{self.hex(i["cor"], cores)}" d="{i["forma"].d(casas)}"/>')
            out.append("</g>")
        out.append("</svg>")
        return "\n".join(out) + "\n"

    def salvar(self, arquivo, **op):
        Path(arquivo).parent.mkdir(parents=True, exist_ok=True)
        Path(arquivo).write_text(self.svg(**op), encoding="utf-8")
        return str(arquivo)

    def png(self, arquivo, largura=1024, **op):
        return renderizar(self.svg(**op), arquivo, largura=largura)

    def salvar_grade(self, arquivo, margem=None, cor="#FF5A1F", modulo=None, preenchimento=0.14):
        """Desenho construtivo real: só mostra as formas que de fato geraram a marca."""
        x0, y0, x1, y1 = self.caixa
        margem = margem if margem is not None else max(x1 - x0, y1 - y0) * 0.18
        m = self.mover(margem - x0, margem - y0)
        W, H = x1 - x0 + 2 * margem, y1 - y0 + 2 * margem
        esp = max(W, H) / 900
        o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.2f} {H:.2f}">', "<title>Grade</title>"]
        if modulo:
            o.append(f'<g id="modulos" stroke="{cor}" stroke-opacity=".22" stroke-width="{esp * .6:.3f}">')
            v = margem % modulo
            while v < W:
                o.append(f'<path d="M{v:.2f} 0V{H:.2f}"/>')
                v += modulo
            v = margem % modulo
            while v < H:
                o.append(f'<path d="M0 {v:.2f}H{W:.2f}"/>')
                v += modulo
            o.append("</g>")
        o.append(f'<g id="marca" fill-opacity="{preenchimento}">')
        for i in m.itens:
            o.append(f'<path fill="{self.hex(i["cor"])}" d="{i["forma"].d()}"/>')
        o.append(f'</g><g id="construcao" fill="none" stroke="{cor}" stroke-width="{esp:.3f}">')
        vistos = set()
        for i in m.itens:
            for tipo, ini, segs in i["forma"].guias:
                d = Forma([(ini, segs)]).d(1)
                cx = Forma([(ini, segs)]).caixa
                chave = (tipo, tuple(round(v, 1) for v in cx))
                if chave in vistos:
                    continue
                vistos.add(chave)
                o.append(f'<path d="{d}"/>')
        o.append(f'</g><g id="contorno" fill="none" stroke="#14110F" stroke-width="{esp * 1.6:.3f}">')
        for i in m.itens:
            o.append(f'<path d="{i["forma"].d()}"/>')
        o.append("</g></svg>")
        Path(arquivo).parent.mkdir(parents=True, exist_ok=True)
        Path(arquivo).write_text("\n".join(o), encoding="utf-8")
        return str(arquivo)


def assinatura(simbolo, nome, arranjo="horizontal", altura_simbolo=None, folga=None,
               alinhar="centro", cor_nome="texto", cor_simbolo="primaria", cores=None,
               titulo="logo", complemento=None, cor_complemento=None, folga_complemento=None):
    """
    Junta símbolo e nome com proporção controlada. Devolve uma Marca.

    arranjo        'horizontal' ou 'vertical'
    altura_simbolo altura final do símbolo; padrão: 1,9x a altura de x (horizontal), 2,6x (vertical)
    folga          distância entre símbolo e nome; padrão: metade da altura de x
    alinhar        horizontal: 'centro' (meio da altura de x), 'base' (linha de base) ou 'caixa'
    complemento    Forma do texto de apoio, já no tamanho final
    """
    met = getattr(nome, "metricas", {})
    alt_x = met.get("altura_x") or nome.altura
    if nome.caixa[1] < (met.get("linha_base", 0) - alt_x * 1.12) and not any(
            abs(l.caixa[1] + alt_x - met.get("linha_base", 0)) < alt_x * .1 for l in getattr(nome, "letras", [])):
        alt_x = met.get("altura_maiuscula", alt_x)  # nome todo em maiúsculas
    base = met.get("linha_base", nome.caixa[3])
    if not isinstance(simbolo, Marca):
        simbolo = Marca(cores).por(simbolo, cor_simbolo, "simbolo")
    m = Marca({**(cores or {}), **simbolo.cores} if cores is None else {**simbolo.cores, **cores}, titulo)
    fol = folga if folga is not None else alt_x * 0.5
    if arranjo.startswith("h"):
        hs = altura_simbolo or alt_x * 1.9
        s = simbolo.ajustar(altura=hs)
        if alinhar == "base":
            s = s.mover(0, base - hs)
        elif alinhar == "caixa":
            s = s.mover(0, nome.centro[1] - hs / 2)
        else:
            s = s.mover(0, base - alt_x / 2 - hs / 2)
        n = nome.mover(s.largura + fol - nome.caixa[0], 0)
        m.por(s).por(n, cor_nome, "nome")
        if complemento is not None:
            fc = folga_complemento if folga_complemento is not None else alt_x * 0.45
            c = complemento.mover(n.caixa[0] - complemento.caixa[0], max(base, n.caixa[3]) + fc - complemento.caixa[1])
            m.por(c, cor_complemento or cor_nome, "complemento")
    else:
        hs = altura_simbolo or alt_x * 2.6
        s = simbolo.ajustar(altura=hs)
        cx = max(s.largura, nome.largura) / 2
        s = s.mover(cx - s.largura / 2, 0)
        n = nome.mover(cx - nome.centro[0], hs + fol - nome.caixa[1])
        m.por(s).por(n, cor_nome, "nome")
        if complemento is not None:
            fc = folga_complemento if folga_complemento is not None else alt_x * 0.45
            c = complemento.mover(cx - complemento.centro[0], n.caixa[3] + fc - complemento.caixa[1])
            m.por(c, cor_complemento or cor_nome, "complemento")
    return m


# --------------------------------------------------------------------------
# Leitura de SVG (de qualquer origem: Illustrator, Figma, vetorização)
# --------------------------------------------------------------------------
_NOMES = {"black": "#000000", "white": "#FFFFFF", "red": "#FF0000", "blue": "#0000FF", "green": "#008000",
          "yellow": "#FFFF00", "orange": "#FFA500", "gray": "#808080", "grey": "#808080", "navy": "#000080",
          "purple": "#800080", "pink": "#FFC0CB", "brown": "#A52A2A", "silver": "#C0C0C0", "gold": "#FFD700"}


def primeira_letra(marca):
    """Só a primeira letra de uma marca escrita, com acento e furos. É o ícone provisório de quem não tem
    símbolo nem favicon. Devolve None quando as letras são ligadas e não dá para separar."""
    todos = [(Forma([c]).caixa, _area_contorno(c), i, c) for i in marca.itens for c in i["forma"].contornos]
    if not todos:
        return None

    def sobra(a, b, e):  # quanto os dois se sobrepõem no eixo e (0 = x, 1 = y), em relação ao menor
        return (min(a[e + 2], b[e + 2]) - max(a[e], b[e])) / max(min(a[e + 2] - a[e], b[e + 2] - b[e]), 1e-6)
    esq = min(todos, key=lambda t: t[0][0])[0]
    cand = [t for t in todos if sobra(t[0], esq, 0) >= .35]
    maior = max(t[0][3] - t[0][1] for t in cand)
    base = max(cand, key=lambda t: (t[0][3] - t[0][1]) / (1 + abs(t[0][1] - esq[1]) / maior))  # a mais alta, na linha de cima
    b, alt = base[0], base[0][3] - base[0][1]

    def dela(t):
        c, h = t[0], t[0][3] - t[0][1]
        if t is base:
            return True
        if t[1] * base[1] < 0:  # furo: dentro da letra
            return c[0] >= b[0] - 1e-3 and c[2] <= b[2] + 1e-3 and c[1] >= b[1] - 1e-3 and c[3] <= b[3] + 1e-3
        perto = max(c[1] - b[3], b[1] - c[3]) <= .35 * alt  # acento, pingo ou cedilha: acima ou abaixo, e menor
        return h <= .6 * alt and perto and sobra(c, b, 0) >= .35 and sobra(c, b, 1) < .35
    pega = [t for t in todos if dela(t)]
    nova = Marca(marca.cores, marca.nome)
    for item in marca.itens:
        cs = [t[3] for t in pega if t[2] is item]
        if cs:
            nova.por(Forma(cs), item["cor"], "simbolo")
    return nova if nova.largura <= 1.9 * nova.altura else None


def _cor_svg(v):
    if v is None:
        return None
    v = v.strip().lower()
    if v in ("none", "transparent"):
        return "none"
    if v in ("currentcolor", "inherit", ""):
        return None
    if v.startswith("url("):
        return "gradiente"
    if re.fullmatch(r"#[0-9a-f]{3}", v):
        return "#" + "".join(c * 2 for c in v[1:]).upper()
    if re.fullmatch(r"#[0-9a-f]{6}([0-9a-f]{2})?", v):
        return v[:7].upper()
    r = re.match(r"rgba?\(([^)]+)\)", v)
    if r:
        n = [float(x.strip().rstrip("%")) * (2.55 if "%" in x else 1) for x in re.split(r"[,\s/]+", r[1].strip())[:3]]
        return "#%02X%02X%02X" % tuple(round(min(255, max(0, x))) for x in n)
    return _NOMES.get(v)


def _matriz(t):
    m = (1, 0, 0, 1, 0, 0)
    for nome, args in re.findall(r"(\w+)\s*\(([^)]*)\)", t or ""):
        a = [float(x) for x in re.findall(r"[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?", args)]
        if nome == "matrix": k = tuple(a)
        elif nome == "translate": k = (1, 0, 0, 1, a[0], a[1] if len(a) > 1 else 0)
        elif nome == "scale": k = (a[0], 0, 0, a[1] if len(a) > 1 else a[0], 0, 0)
        elif nome == "rotate":
            c, s = math.cos(math.radians(a[0])), math.sin(math.radians(a[0]))
            k = (c, s, -s, c, 0, 0)
            if len(a) == 3:
                k = _mult(_mult((1, 0, 0, 1, a[1], a[2]), k), (1, 0, 0, 1, -a[1], -a[2]))
        elif nome == "skewX": k = (1, 0, math.tan(math.radians(a[0])), 1, 0, 0)
        elif nome == "skewY": k = (1, math.tan(math.radians(a[0])), 0, 1, 0, 0)
        else: continue
        m = _mult(m, k)
    return m


def _mult(a, b):
    return (a[0] * b[0] + a[2] * b[1], a[1] * b[0] + a[3] * b[1],
            a[0] * b[2] + a[2] * b[3], a[1] * b[2] + a[3] * b[3],
            a[0] * b[4] + a[2] * b[5] + a[4], a[1] * b[4] + a[3] * b[5] + a[5])


def ler_svg(arquivo, avisos=None):
    """Lê um SVG e devolve uma Marca editável. `avisos` (lista) recebe o que não pôde ser lido."""
    av = avisos if avisos is not None else []
    bruto = Path(arquivo).read_text(encoding="utf-8", errors="replace") if not str(arquivo).lstrip().startswith("<") else str(arquivo)
    bruto = re.sub(r"<!DOCTYPE.*?(\[.*?\])?\s*>", "", bruto, flags=re.S)
    raiz = ET.fromstring(bruto)
    css = {}
    for st in raiz.iter():
        if st.tag.split("}")[-1] == "style" and st.text:
            for sel, corpo in re.findall(r"([^{}]+)\{([^}]*)\}", re.sub(r"/\*.*?\*/", "", st.text, flags=re.S)):
                props = dict(p.split(":", 1) for p in corpo.split(";") if ":" in p)
                for s in sel.split(","):
                    css.setdefault(s.strip(), {}).update({k.strip(): v.strip() for k, v in props.items()})
    marca = Marca({}, "logo")
    t = raiz.find("{http://www.w3.org/2000/svg}title")
    if t is not None and t.text:
        marca.nome = t.text.strip()

    def num(el, a, p=0.0):
        m = re.match(r"[-+]?[\d.]+(?:e[-+]?\d+)?", el.get(a, "") or "", re.I)
        return float(m[0]) if m else p

    def anda(el, herd, mat, grupo):
        tag = el.tag.split("}")[-1] if isinstance(el.tag, str) else ""
        if tag in ("defs", "clipPath", "mask", "symbol", "style", "title", "desc", "metadata", "pattern",
                   "linearGradient", "radialGradient", "namedview"):
            if tag in ("clipPath", "mask"):
                av.append(f"<{tag}> ignorado: expanda máscaras antes (Pathfinder > Crop)")
            return
        est = dict(herd)
        props = {}
        props.update(css.get(tag, {}))
        for c in (el.get("class") or "").split():
            props.update(css.get("." + c, {}))
        if el.get("id"):
            props.update(css.get("#" + el.get("id"), {}))
        for a in ("fill", "stroke", "stroke-width", "stroke-linecap", "stroke-linejoin", "fill-rule", "opacity", "display"):
            if el.get(a) is not None:
                props.setdefault(a, el.get(a)) if a in props else props.__setitem__(a, el.get(a))
        for p in (el.get("style") or "").split(";"):
            if ":" in p:
                k, v = p.split(":", 1)
                props[k.strip()] = v.strip()
        est.update({k: v for k, v in props.items() if k != "display"})
        if props.get("display") == "none":
            return
        if el.get("data-cor"):
            est["data-cor"] = el.get("data-cor")
        m = _mult(mat, _matriz(el.get("transform")))
        if tag in ("svg", "g", "a"):
            if el.get("id") == "fundo":
                return
            g = el.get("id") or grupo
            for f in el:
                anda(f, est, m, g)
            return
        if tag == "text":
            av.append("<text> ignorado: converta em curvas (Type > Create Outlines)")
            return
        if tag == "image":
            av.append("<image> ignorada: a logo tem imagem dentro, vetorize antes")
            return
        if tag == "use":
            av.append("<use> ignorado: expanda símbolos antes")
            return
        if el.get("id") == "fundo":
            return
        d = None
        if tag == "path": d = el.get("d")
        elif tag in ("polygon", "polyline"):
            n = re.findall(r"[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?", el.get("points", ""))
            d = "M" + "L".join(f"{n[i]} {n[i + 1]}" for i in range(0, len(n) - 1, 2)) + ("Z" if tag == "polygon" else "")
        elif tag == "line": d = f"M{num(el, 'x1')} {num(el, 'y1')}L{num(el, 'x2')} {num(el, 'y2')}"
        elif tag == "rect":
            d = retangulo(num(el, "x"), num(el, "y"), num(el, "width"), num(el, "height"),
                          num(el, "rx", num(el, "ry"))).d(4)
        elif tag == "circle": d = circulo(num(el, "cx"), num(el, "cy"), num(el, "r")).d(4)
        elif tag == "ellipse": d = elipse(num(el, "cx"), num(el, "cy"), num(el, "rx"), num(el, "ry")).d(4)
        if not d:
            return
        f = None
        cor = _cor_svg(est.get("fill", "#000000")) or "#000000"
        if cor == "gradiente":
            av.append("gradiente lido como preto: a logo mestre precisa funcionar em cor chapada")
            cor = "#000000"
        if cor != "none" and tag not in ("line",):
            from fontTools.svgLib.path import parse_path
            p = pathops.Path(fillType=pathops.FillType.EVEN_ODD if est.get("fill-rule") == "evenodd"
                             else pathops.FillType.WINDING)
            parse_path(d, p.getPen())
            try:
                p.simplify(fix_winding=True)
            except pathops.PathOpsError:
                av.append("uma curva não pôde ser simplificada")
            f = Forma._do_skia(p)
        traco_cor = _cor_svg(est.get("stroke"))
        lista = [(f, cor)] if f and f.contornos else []
        if traco_cor and traco_cor != "none":
            av.append("traço (stroke) expandido em forma: confira a espessura")
            larg = float(re.match(r"[\d.]+", str(est.get("stroke-width", "1")))[0])
            lista.append((traco(d, larg, {"round": "redonda", "square": "quadrada"}.get(est.get("stroke-linecap"), "reta"),
                                {"round": "redonda", "bevel": "chanfrada"}.get(est.get("stroke-linejoin"), "viva")), traco_cor))
        for forma, c in lista:
            forma = forma._mapear(lambda q: (m[0] * q[0] + m[2] * q[1] + m[4], m[1] * q[0] + m[3] * q[1] + m[5]))
            tok = est.get("data-cor")
            if tok:
                marca.cores[tok] = c
            marca.por(forma, tok or c, grupo)

    anda(raiz, {}, (1, 0, 0, 1, 0, 0), "simbolo")
    if not marca.itens:
        raise ValueError("Nenhuma forma vetorial encontrada. " + "; ".join(dict.fromkeys(av)))
    return marca


# --------------------------------------------------------------------------
# Renderização
# --------------------------------------------------------------------------
def renderizar(svg, saida=None, largura=1024, altura=None, fundo=None):
    """SVG (texto ou arquivo) para PNG. Sem `saida`, devolve os bytes."""
    txt = svg if str(svg).lstrip().startswith("<") else Path(svg).read_text(encoding="utf-8")
    vb = re.search(r'viewBox="([^"]+)"', txt)
    w, h = (float(v) for v in re.split(r"[ ,]+", vb[1].strip())[2:4]) if vb else (1, 1)
    L = int(round(largura if altura is None else altura * w / h))
    A = int(round(L * h / w))
    dados, erros = None, []
    try:
        import resvg_py
        cod = re.sub(r"<svg ", f'<svg width="{w}" height="{h}" ', txt, count=1) if not re.search(r"<svg[^>]*\swidth=", txt) else txt
        dados = bytes(resvg_py.svg_to_bytes(svg_string=cod, width=L, height=A))
        if int.from_bytes(dados[16:20], "big") != L or int.from_bytes(dados[20:24], "big") != A:
            from PIL import Image  # o motor arredonda 1 px às vezes; entrega exata importa
            buf = io.BytesIO()
            Image.open(io.BytesIO(dados)).resize((L, A), Image.LANCZOS).save(buf, "PNG")
            dados = buf.getvalue()
    except Exception as e:  # noqa: BLE001
        erros.append(f"resvg-py: {e}")
    if dados is None:
        try:
            import cairosvg
            dados = cairosvg.svg2png(bytestring=txt.encode(), output_width=L, output_height=A)
        except Exception as e:  # noqa: BLE001
            erros.append(f"cairosvg: {e}")
    if dados is None:
        try:
            dados = _render_chromium(txt, L, A)
        except Exception as e:  # noqa: BLE001
            erros.append(f"playwright: {e}")
    if dados is None:
        for prog, args in (("rsvg-convert", ["-w", str(L), "-h", str(A)]),
                           ("inkscape", ["--pipe", "--export-type=png", "-w", str(L), "-h", str(A), "-o", "-"])):
            if shutil.which(prog):
                r = subprocess.run([prog, *args], input=txt.encode(), capture_output=True)
                if r.returncode == 0 and r.stdout[:4] == b"\x89PNG":
                    dados = r.stdout
                    break
                erros.append(f"{prog}: {r.stderr[:80]!r}")
    if dados is None:
        raise RuntimeError("Sem renderizador de SVG. Instale: pip install resvg-py\n" + "\n".join(erros))
    if fundo:
        from PIL import Image
        im = Image.open(io.BytesIO(dados)).convert("RGBA")
        b = Image.new("RGBA", im.size, fundo)
        b.alpha_composite(im)
        buf = io.BytesIO()
        b.convert("RGB").save(buf, "PNG")
        dados = buf.getvalue()
    if saida is None:
        return dados
    Path(saida).parent.mkdir(parents=True, exist_ok=True)
    Path(saida).write_bytes(dados)
    return str(saida)


def _render_chromium(txt, L, A):
    from playwright.sync_api import sync_playwright
    html = (f'<body style="margin:0;background:transparent">'
            f'<div style="width:{L}px;height:{A}px">{re.sub(r"<svg ", "<svg width=100% height=100% ", txt, count=1)}</div>')
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": L, "height": A})
        pg.set_content(html)
        r = pg.screenshot(omit_background=True)
        b.close()
    return r


if __name__ == "__main__":
    # Autoteste rápido: confirma que o motor e o renderizador funcionam aqui.
    M = 10
    s = (anel(50, 50, 5 * M, 2.2 * M) + retangulo(0, 50, 2.2 * M, 9 * M)) - circulo(50, 50, 2.8 * M)
    print("motor geométrico ok:", s)
    m = Marca({"primaria": "#FF5A1F"}, "teste").por(s)
    alvo = Path(sys.argv[1] if len(sys.argv) > 1 else "forja_teste.png")
    m.png(alvo, 600, margem=20)
    print("renderizador ok:", alvo)
    print(json.dumps({"nos": s.nos, "area": round(s.area, 1)}))
