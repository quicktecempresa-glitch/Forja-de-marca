#!/usr/bin/env python3
"""
vetorizar.py - do rascunho, da foto ou da logo antiga para vetor.

  python vetorizar.py tracar rascunho.jpg --papel --saida rascunho.svg     desenho no papel, com sombra
  python vetorizar.py tracar logo.png --saida logo.svg                      uma cor
  python vetorizar.py tracar logo.png --cores 4 --saida logo.svg            cores chapadas
  python vetorizar.py conferir logo.png refeita.svg --saida diferenca.png   o vetor bate com a imagem?

O traçado automático é ponto de partida. Ele copia o tremor da mão e a serrilha da imagem.
Por isso `tracar` também lê a geometria (círculos, retângulos, simetria, peças repetidas) e sugere
o código para refazer o desenho com forja.py. Depois de refazer, use `conferir`.
"""
from __future__ import annotations

import argparse
import io
import json
import math
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parent))
from forja import Forma, Marca, _area_contorno, ler_svg, renderizar, unir  # noqa: E402
from prova_de_fogo import _dist  # noqa: E402

LADO = 2200  # tamanho de trabalho: abaixo disso a serrilha entra na curva


# --------------------------------------------------------------------------
# Preparar a imagem
# --------------------------------------------------------------------------
def abrir(arquivo):
    """Devolve (RGB, alfa ou None) já no tamanho de trabalho."""
    im = ImageOps.exif_transpose(Image.open(arquivo))
    im = im.convert("RGBA")
    k = LADO / max(im.size)
    if abs(k - 1) > .02:
        im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
    a = np.asarray(im.getchannel("A"), dtype=np.float32)
    tem_alfa = (a < 40).mean() > .01
    base = Image.new("RGBA", im.size, "#FFFFFF")
    base.alpha_composite(im)
    return base.convert("RGB"), (im if tem_alfa else None), k


def _otsu(v):
    h, _ = np.histogram(v, 256, (0, 256))
    p = h / h.sum()
    w = np.cumsum(p)
    m = np.cumsum(p * np.arange(256))
    with np.errstate(divide="ignore", invalid="ignore"):
        s = (m[-1] * w - m) ** 2 / (w * (1 - w))
    return int(np.nanargmax(s[:-1]))


def uma_cor(im, rgba, papel=False, inverter=None, suave=1.6):
    """Máscara da tinta: True onde há desenho."""
    if rgba is not None:
        m = np.asarray(rgba.getchannel("A").filter(ImageFilter.GaussianBlur(suave))) > 127
        return m if not inverter else ~m
    g = ImageOps.grayscale(im)
    if papel:  # tira sombra e luz desigual da foto: compara cada ponto com o papel em volta
        larg = max(im.size)
        peq = g.resize((max(1, g.width // 8), max(1, g.height // 8)), Image.BILINEAR)
        fundo = peq.filter(ImageFilter.MaxFilter(2 * (larg // 8 // 40) + 1)).filter(ImageFilter.GaussianBlur(larg / 8 / 22)).resize(g.size, Image.BICUBIC)
        v = np.asarray(g, np.float32) / np.maximum(np.asarray(fundo, np.float32), 1) * 255
        g = Image.fromarray(np.clip(v, 0, 255).astype(np.uint8))
        suave = max(suave, 2.6)
    v = np.asarray(g.filter(ImageFilter.GaussianBlur(suave)))
    t = _otsu(v)
    if papel:
        t = min(t, 205)
    m = v <= t
    b = np.concatenate([m[0], m[-1], m[:, 0], m[:, -1]])
    if inverter or (inverter is None and b.mean() > .5):  # desenho claro em fundo escuro
        m = ~m
    return m


def _lab(a):
    """OKLab: distância entre cores parecida com a do olho."""
    c = a.astype(np.float32) / 255
    c = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
    m1 = np.array([[.4122214708, .5363325363, .0514459929], [.2119034982, .6806995451, .1073969566], [.0883024619, .2817188376, .6299787005]], np.float32)
    m2 = np.array([[.2104542553, .7936177850, -.0040720468], [1.9779984951, -2.4285922050, .4505937099], [.0259040371, .7827717662, -.8086757660]], np.float32)
    return np.cbrt(c @ m1.T) @ m2.T


def varias_cores(im, rgba, n, ampliou=1.0):
    """Separa em cores chapadas. Devolve [(hex, máscara)] e o hex do fundo."""
    a = np.asarray(im.filter(ImageFilter.MedianFilter(3)))
    L = _lab(a)
    # só os pontos dentro de áreas lisas definem a paleta: a borda suavizada inventa cores
    d = np.zeros(L.shape[:2], np.float32)
    for dy, dx in ((0, 3), (3, 0)):
        x = np.sqrt(((L - np.roll(L, (dy, dx), (0, 1))) ** 2).sum(-1))
        d = np.maximum(d, np.maximum(x, np.roll(x, (-dy, -dx), (0, 1))))
    liso = d < .025
    if liso.mean() < .2:
        liso = d < np.quantile(d, .5)
    am = L[liso]
    am = am[:: max(1, len(am) // 60000)]
    rng = np.random.default_rng(7)
    c = am[rng.integers(len(am))][None]
    while len(c) < n + 1:  # começa com cores bem separadas
        dd = ((am[:, None] - c[None]) ** 2).sum(-1).min(1)
        if dd.max() < .0012:
            break
        c = np.vstack([c, am[dd.argmax()]])
    for _ in range(25):
        q = ((am[:, None] - c[None]) ** 2).sum(-1).argmin(1)
        novo = np.stack([am[q == i].mean(0) if (q == i).any() else c[i] for i in range(len(c))])
        if np.abs(novo - c).max() < 1e-4:
            break
        c = novo
    q = np.full(L.shape[:2], -1, np.int16)
    dd = np.stack([((L - k) ** 2).sum(-1) for k in c], -1)
    perto = dd.argmin(-1)
    q[liso & (dd.min(-1) < .01)] = perto[liso & (dd.min(-1) < .01)]
    if rgba is not None:
        vazio = np.asarray(rgba.getchannel("A")) < 128
        q[vazio] = len(c)
    for _ in range(60):  # a borda fica com a área lisa mais próxima
        falta = q < 0
        if not falta.any():
            break
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            v = np.roll(q, (dy, dx), (0, 1))
            usa = (q < 0) & (v >= 0) & falta
            q[usa] = v[usa]
    q[q < 0] = perto[q < 0]
    # alisa a divisa: cada ponto fica com a cor que domina em volta
    raio = min(7.0, max(2.5, 1.1 * ampliou))
    peso = [np.asarray(Image.fromarray(((q == i) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(raio))) for i in range(len(c) + 1)]
    q = np.stack(peso).argmax(0)
    borda = np.concatenate([q[0], q[-1], q[:, 0], q[:, -1]])
    fundo = int(np.bincount(borda).argmax())
    saida = []
    for i in range(len(c)):
        m = q == i
        if i == fundo or m.mean() < .0004:
            continue
        cor = np.median(a[m & liso] if (m & liso).any() else a[m], axis=0).astype(int)
        saida.append(("#%02X%02X%02X" % tuple(cor), m))
    cf = None if fundo == len(c) else "#%02X%02X%02X" % tuple(np.median(a[q == fundo], axis=0).astype(int))
    return sorted(saida, key=lambda x: -x[1].sum()), cf


# --------------------------------------------------------------------------
# Traçar
# --------------------------------------------------------------------------
def _para_forma(mascara, motor="auto"):
    """Máscara para Forma. potracer desenha melhor uma cor; vtracer é mais rápido e mais comum."""
    if motor in ("auto", "potrace"):
        try:
            import potrace
            curvas = potrace.Bitmap(~mascara).trace(  # nele, verdadeiro é papel
                turdsize=8, alphamax=1.05, opticurve=True, opttolerance=.4)
            d = []
            for cv in curvas:
                p = cv.start_point
                s = [f"M{p.x:.3f} {p.y:.3f}"]
                for sg in cv.segments:
                    e = sg.end_point
                    s.append(f"L{sg.c.x:.3f} {sg.c.y:.3f}L{e.x:.3f} {e.y:.3f}" if sg.is_corner
                             else f"C{sg.c1.x:.3f} {sg.c1.y:.3f} {sg.c2.x:.3f} {sg.c2.y:.3f} {e.x:.3f} {e.y:.3f}")
                d.append("".join(s) + "Z")
            svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {mascara.shape[1]} {mascara.shape[0]}"><path fill-rule="evenodd" d="{" ".join(d)}"/></svg>'
            return ler_svg(svg, []).silhueta()
        except ImportError:
            if motor == "potrace":
                raise SystemExit("Falta o potracer: pip install potracer")
    try:
        import vtracer
    except ImportError:
        raise SystemExit("Falta um traçador: pip install vtracer (ou potracer)")
    buf = io.BytesIO()
    Image.fromarray(np.where(mascara, 0, 255).astype(np.uint8)).convert("RGB").save(buf, "PNG")
    op = {"mode": "spline", "filter_speckle": 8, "corner_threshold": 55, "length_threshold": 5.0, "splice_threshold": 50, "path_precision": 3}
    if hasattr(vtracer, "Config"):  # 1.x
        svg = vtracer.convert_bytes(buf.getvalue(), vtracer.Config(clustering="bw", **op), "png")
    else:  # 0.6
        svg = vtracer.convert_raw_image_to_svg(buf.getvalue(), img_format="png", colormode="binary", **op)
    return ler_svg(svg, []).silhueta()


def _sem_sujeira(f, menor):
    return Forma([c for c in f.contornos if abs(_area_contorno(c)) >= menor])


# --------------------------------------------------------------------------
# Ler a geometria do que foi traçado
# --------------------------------------------------------------------------
def _reto(pts, eps):
    """Quinas do contorno (Douglas-Peucker em volta fechada)."""
    def dp(a):
        if len(a) < 3:
            return [a[0]]
        p, q = a[0], a[-1]
        v = q - p
        n = np.hypot(*v)
        d = np.abs(v[0] * (a[:, 1] - p[1]) - v[1] * (a[:, 0] - p[0])) / n if n > 1e-9 else np.hypot(*(a - p).T)
        i = int(d.argmax())
        return [p] if d[i] < eps else dp(a[:i + 1]) + dp(a[i:])
    a = np.array(pts)
    i = int(np.hypot(*(a - a.mean(0)).T).argmax())
    a = np.roll(a, -i, 0)
    j = int(np.hypot(*(a - a[0]).T).argmax())
    return np.array(dp(a[:j + 1]) + dp(np.vstack([a[j:], a[:1]])))


def ler_geometria(f, mascara=None):
    """Lista o que é forma exata disfarçada de curva tremida."""
    g = lambda v: f"{v:.1f}".rstrip("0").rstrip(".")  # noqa: E731
    lado = max(f.largura, f.altura)
    achados, medidas = [], []
    ordem = sorted(f.contornos, key=lambda c: -abs(_area_contorno(c)))
    fora = math.copysign(1, _area_contorno(ordem[0]))  # o maior contorno é sempre tinta
    for c in ordem:
        pts = np.array(next(Forma([c])._poligonos(24)))
        x0, y0 = pts.min(0)
        x1, y1 = pts.max(0)
        w, h = x1 - x0, y1 - y0
        ar = abs(_area_contorno(c))
        papel = "peça" if _area_contorno(c) * fora > 0 else "furo"
        medidas.append((w, h, ar))
        # círculo por mínimos quadrados
        A = np.c_[2 * pts, np.ones(len(pts))]
        cx, cy, k = np.linalg.lstsq(A, (pts ** 2).sum(1), rcond=None)[0]
        r = math.sqrt(max(k + cx * cx + cy * cy, 0))
        erro = np.abs(np.hypot(pts[:, 0] - cx, pts[:, 1] - cy) - r).max() / max(r, 1e-6)
        if erro < .03:
            achados.append(f"{papel}: círculo, erro {erro * 100:.1f}%  ->  circulo({g(cx)}, {g(cy)}, {g(r)})")
            continue
        e = np.abs(((pts[:, 0] - (x0 + x1) / 2) / (w / 2)) ** 2 + ((pts[:, 1] - (y0 + y1) / 2) / (h / 2)) ** 2 - 1).max()
        if e < .06:
            achados.append(f"{papel}: elipse  ->  elipse({g((x0 + x1) / 2)}, {g((y0 + y1) / 2)}, {g(w / 2)}, {g(h / 2)})")
            continue
        q = _reto(pts, max(min(w, h) * .03, lado * .004))
        ang = lambda i: math.degrees(math.atan2(*(q[(i + 1) % len(q)] - q[i])[::-1])) % 90  # noqa: E731
        if len(q) == 4 and ar / (w * h) > .965 and all(min(ang(i), 90 - ang(i)) < 3 for i in range(4)):
            achados.append(f"{papel}: retângulo  ->  retangulo({g(x0)}, {g(y0)}, {g(w)}, {g(h)})")
        elif len(q) <= 8:
            s = abs(np.dot(q[:, 0], np.roll(q[:, 1], -1)) - np.dot(q[:, 1], np.roll(q[:, 0], -1))) / 2
            if abs(s - ar) / ar < .03:
                achados.append(f"{papel}: {len(q)} lados retos  ->  poligono([{', '.join(f'({g(x)}, {g(y)})' for x, y in q)}])")
    iguais = []
    for w, h, a in medidas:
        for i in iguais:
            if abs(i[0] - w) / lado < .012 and abs(i[1] - h) / lado < .012 and abs(i[2] - a) / max(a, 1) < .04:
                i[3] += 1
                break
        else:
            iguais.append([w, h, a, 1])
    for w, h, _, n in iguais:
        if n > 1:
            achados.append(f"{n} partes iguais de {g(w)} x {g(h)}: desenhe uma e repita")
    m = np.asarray(Image.open(io.BytesIO(renderizar(Marca({"p": "#000000"}).por(f, "p").svg(), largura=400))).getchannel("A")) > 127
    for nome, o in (("vertical (esquerda igual à direita)", m[:, ::-1]), ("horizontal (cima igual a baixo)", m[::-1])):
        i = (m & o).sum() / max((m | o).sum(), 1)
        if i > .955:
            achados.append(f"simetria {nome}, {i * 100:.1f}%: desenhe metade e use .espelhar()")
    return achados


def tracar(arquivo, saida, cores=1, papel=False, inverter=None, tolerancia=None, sujeira=.0004, motor="auto"):
    im, rgba, amp = abrir(arquivo)
    marca = Marca({}, Path(arquivo).stem)
    if cores <= 1:
        ms, fundo = [("#111111", uma_cor(im, rgba, papel, inverter))], None
    else:
        ms, fundo = varias_cores(im, rgba, cores, amp)
    tot = sum(m.sum() for _, m in ms)
    if not tot:
        raise SystemExit("Não achei desenho nessa imagem. Tente --inverter ou --papel.")
    brutos = nos = 0
    partes = []
    for i, (h, m) in enumerate(ms):
        m = np.pad(m, 4)
        f = _sem_sujeira(_para_forma(m, motor), tot * sujeira * (3 if papel else 1))
        if not f.contornos:
            continue
        brutos += f.nos
        partes.append((h, f))
    tk = unir([f for _, f in partes])
    k = 1000 / max(tk.largura, tk.altura)
    x0, y0 = tk.caixa[:2]
    tol = tolerancia if tolerancia is not None else (1.6 if papel else .55)
    limpas = []
    for i, (h, f) in enumerate(partes):
        f = f.mover(-x0, -y0).escalar(k, k, (0, 0)).suavizar(tol, 24)
        nos += f.nos
        tok = "primaria" if i == 0 else f"cor{i + 1}"
        marca.cores[tok] = h
        marca.por(f, tok)
        limpas.append((tok, h, f))
    marca.salvar(saida)
    return {"arquivo": str(saida), "cores": marca.cores, "fundo": fundo, "nos_antes": brutos, "nos": nos,
            "geometria": {t: ler_geometria(f) for t, _, f in limpas}}


# --------------------------------------------------------------------------
# Conferir o vetor contra a imagem
# --------------------------------------------------------------------------
def _recorte(m):
    ys, xs = np.where(m)
    return m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def _encaixar(A, vet, w, h):
    """Move e escala o vetor um pouco (até 5%) até cobrir o máximo do rascunho."""
    H, W = A.shape

    def por(k, dx, dy, q):
        t = Image.new("L", (W // q, H // q))
        ww, hh = max(1, round(w * k / q)), max(1, round(h * k / q))
        t.paste(vet.resize((ww, hh), Image.BOX), (round((W / q - ww) / 2 + dx / q), round((H / q - hh) / 2 + dy / q)))
        return np.asarray(t) > 127
    melhor = (1.0, 0.0, 0.0)
    for q, pk, pd, n in ((8, .0125, 16, 4), (4, .005, 6, 3), (2, .0025, 2, 2)):
        alvo = np.asarray(Image.fromarray((A * 255).astype(np.uint8)).resize((W // q, H // q), Image.BOX)) > 127
        k0, x0, y0 = melhor
        nota = -1
        for i in range(-n, n + 1):
            for a in range(-n, n + 1):
                for b in range(-n, n + 1):
                    k, dx, dy = k0 + i * pk, x0 + a * pd, y0 + b * pd
                    t = por(k, dx, dy, q)
                    v = (alvo & t).sum() / max((alvo | t).sum(), 1)
                    if v > nota:
                        nota, melhor = v, (k, dx, dy)
    return por(*melhor, 1)


def conferir(imagem, vetor, saida=None, papel=False, inverter=None):
    """Compara silhuetas, com as caixas alinhadas. Devolve semelhança e maior desvio."""
    im, rgba, _ = abrir(imagem)
    a = _recorte(uma_cor(im, rgba, papel, inverter))
    if rgba is None and not papel:  # logo colorida: tinta é tudo que difere do fundo
        v = np.asarray(im.filter(ImageFilter.GaussianBlur(1.2)))
        L = _lab(v)
        borda = np.concatenate([L[0], L[-1], L[:, 0], L[:, -1]])
        fundo = np.median(borda, axis=0)
        if np.sqrt(((borda - fundo) ** 2).sum(-1)).mean() < .05:
            d = np.sqrt(((L - fundo) ** 2).sum(-1))
            t = _otsu(np.clip(d / max(d.max(), 1e-6) * 255, 0, 255)) / 255 * d.max()
            a = _recorte(d > min(t, .5 * np.quantile(d[d > .04], .5)) if (d > .04).any() else a)
    mk = ler_svg(vetor, [])
    prop = (a.shape[1] / a.shape[0]) / (mk.largura / mk.altura) - 1
    # mesma área de caixa e mesmo centro, sem esticar nenhum dos dois
    ka = 1000 / math.sqrt(a.shape[0] * a.shape[1])
    kb = 1000 / math.sqrt(mk.largura * mk.altura)
    wa, ha, wb, hb = round(a.shape[1] * ka), round(a.shape[0] * ka), round(mk.largura * kb), round(mk.altura * kb)
    W, H = max(wa, wb), max(ha, hb)

    def tela(img, w, h):
        t = Image.new("L", (W, H))
        t.paste(img.resize((w, h), Image.BOX), ((W - w) // 2, (H - h) // 2))
        return np.asarray(t) > 127
    A = tela(Image.fromarray((a * 255).astype(np.uint8)), wa, ha)
    vet = Image.open(io.BytesIO(renderizar(mk.svg(cores={"*": "#000000"}), largura=wb * 2))).getchannel("A")
    B = tela(vet, wb, hb)
    if papel:  # a mão treme e desloca a caixa: procura o melhor encaixe em vez de confiar nela
        B = _encaixar(A, vet, wb, hb)
    iou = (A & B).sum() / max((A | B).sum(), 1)
    dif = np.pad(A ^ B, 3)
    grossura = float(_dist(dif, 60).max()) * 2 if dif.any() else 0.0
    r = {"semelhanca": round(float(iou) * 100, 2), "maior_desvio_pct": round(max(grossura - 1, 0) / max(W, H) * 100, 2), "proporcao_diferente_pct": round(prop * 100, 2)}
    if saida:
        t = np.full((H, W, 3), 255, np.uint8)
        t[A & B] = (210, 210, 210)
        t[A & ~B] = (230, 40, 40)
        t[B & ~A] = (30, 90, 230)
        Path(saida).parent.mkdir(parents=True, exist_ok=True)
        ImageOps.expand(Image.fromarray(t), 40, "#FFFFFF").save(saida)
        r["folha"] = str(saida)
    return r


def quantas_cores(imagem):
    """Cores chapadas que ocupam área de verdade, sem contar o fundo. Ignora serrilha e ruído de JPG."""
    im = Image.open(imagem).convert("RGBA")
    im = Image.alpha_composite(Image.new("RGBA", im.size, "white"), im).convert("RGB")
    im.thumbnail((240, 240))
    q = im.quantize(10, kmeans=3).convert("RGB")
    grupos = []
    for n, c in sorted(q.getcolors(65536), reverse=True):
        perto = next((g for g in grupos if sum((x - y) ** 2 for x, y in zip(g[1], c)) < 55 ** 2), None)
        if perto:
            perto[0] += n
        else:
            grupos.append([n, c])
    canto = im.getpixel((1, 1))
    total = im.width * im.height
    return sum(1 for n, c in grupos if n / total > .025 and sum((x - y) ** 2 for x, y in zip(canto, c)) >= 55 ** 2)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = a.add_subparsers(dest="o_que", required=True)
    t = s.add_parser("tracar")
    t.add_argument("imagem"); t.add_argument("--saida")
    t.add_argument("--cores", type=int, default=1, help="quantas cores chapadas há no desenho, sem contar o fundo")
    t.add_argument("--papel", action="store_true", help="foto ou scan de desenho no papel")
    t.add_argument("--inverter", action="store_true", default=None)
    t.add_argument("--tolerancia", type=float, help="maior = menos pontos e curva mais lisa (padrão 0.55; papel 1.6)")
    t.add_argument("--motor", choices=["auto", "potrace", "vtracer"], default="auto")
    c = s.add_parser("conferir")
    c.add_argument("imagem"); c.add_argument("vetor"); c.add_argument("--saida")
    c.add_argument("--papel", action="store_true"); c.add_argument("--inverter", action="store_true", default=None)
    n = a.parse_args()
    if n.o_que == "tracar":
        r = tracar(n.imagem, n.saida or str(Path(n.imagem).with_suffix(".svg")), n.cores, n.papel, n.inverter, n.tolerancia, motor=n.motor)
        print(r["arquivo"])
        print(f'pontos: {r["nos_antes"]} no traçado bruto, {r["nos"]} depois de limpar')
        print("cores:", ", ".join(f"{k} {v}" for k, v in r["cores"].items()), f'| fundo {r["fundo"]}' if r["fundo"] else "")
        for tok, l in r["geometria"].items():
            for x in l:
                print(f"  [{tok}] {x}")
        if n.cores == 1 and not n.papel and (q := quantas_cores(n.imagem)) > 1:
            print(f"Atenção: a imagem parece ter {q} cores e saiu em uma só. Para separar, rode de novo com --cores {q}.")
        print("Próximo passo: refaça com forja.py usando as medidas acima e rode `conferir`.")
    else:
        if n.imagem.lower().endswith(".svg"):  # vieram na ordem trocada
            n.imagem, n.vetor = n.vetor, n.imagem
        r = conferir(n.imagem, n.vetor, n.saida, n.papel, n.inverter)
        print(json.dumps(r, ensure_ascii=False, indent=2))
        if abs(r["proporcao_diferente_pct"]) > (5 if n.papel else 1):
            print("Atenção: a proporção mudou. Veja se foi de propósito.")
        if n.papel:
            print("fiel ao rascunho: o que sobra de diferença é o tremor da mão" if r["semelhanca"] >= 86 and r["maior_desvio_pct"] < 2 else
                  "perto; veja na folha onde o desenho mudou" if r["semelhanca"] >= 75 else "diferente do rascunho: confira a folha de diferença")
            return
        print("igual para o olho" if r["semelhanca"] >= 98.5 and r["maior_desvio_pct"] < .6 else
              "muito perto; veja a folha de diferença" if r["semelhanca"] >= 95 else "diferente: confira a folha de diferença")


if __name__ == "__main__":
    main()
