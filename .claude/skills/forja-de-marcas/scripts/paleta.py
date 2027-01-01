#!/usr/bin/env python3
"""
paleta.py - leva a cor da marca da tela para o papel, com aviso quando ela não chega lá.

  python paleta.py marca-prumo                    gera tudo em 05-sistema/paleta/
  python paleta.py --cor "#FF5A1F" "#0B3D2E"      só mostra os números
  python paleta.py --escala "#FF5A1F"             tons de 50 a 950 para interface

Saídas: paleta.png (prancha), paleta.json, paleta.css, paleta-rgb.ase e paleta-cmyk.ase
(abrem no painel Amostras do Illustrator, Photoshop e InDesign).

A conversão usa perfis ICC reais: FOGRA39 (papel com revestimento) e FOGRA47 (papel sem
revestimento). O CMYK é ponto de partida: quem aprova a cor é a prova impressa da gráfica.
"""
from __future__ import annotations

import argparse
import io
import json
import math
import struct
import sys
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from projeto import APOIO, SKILL, carregar, contraste  # noqa: E402

ICC = SKILL / "recursos" / "icc"
PERFIS = {"couche": ICC / "FOGRA39L_coated.icc", "offset": ICC / "FOGRA47L_uncoated.icc"}


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def hexa(c):
    return "#%02X%02X%02X" % tuple(max(0, min(255, round(v))) for v in c)


# --------------------------------------------------------------------------
# Espaços de cor
# --------------------------------------------------------------------------
def _lin(v):
    v /= 255
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def _deslin(v):
    return 255 * (12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055)


def lab(h):
    """sRGB para Lab D50 (o espaço usado para medir diferença de cor em impressão)."""
    r, g, b = (_lin(v) for v in rgb(h))
    x = 0.4360747 * r + 0.3850649 * g + 0.1430804 * b
    y = 0.2225045 * r + 0.7168786 * g + 0.0606169 * b
    z = 0.0139322 * r + 0.0971045 * g + 0.7141733 * b
    f = [v ** (1 / 3) if v > 0.008856 else 7.787 * v + 16 / 116 for v in (x / 0.96422, y, z / 0.82521)]
    return 116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])


def delta_e(a, b):
    """CIEDE2000: diferença percebida. Até 2 quase não se nota; acima de 6 é outra cor."""
    L1, a1, b1 = lab(a)
    L2, a2, b2 = lab(b)
    c = (math.hypot(a1, b1) + math.hypot(a2, b2)) / 2
    g = 0.5 * (1 - math.sqrt(c ** 7 / (c ** 7 + 25 ** 7)))
    a1, a2 = a1 * (1 + g), a2 * (1 + g)
    c1, c2 = math.hypot(a1, b1), math.hypot(a2, b2)
    h1, h2 = (math.degrees(math.atan2(y, x)) % 360 if (x or y) else 0 for x, y in ((a1, b1), (a2, b2)))
    dL, dC = L2 - L1, c2 - c1
    dh = 0 if c1 * c2 == 0 else (h2 - h1 + 180) % 360 - 180
    dH = 2 * math.sqrt(c1 * c2) * math.sin(math.radians(dh / 2))
    Lm, Cm = (L1 + L2) / 2, (c1 + c2) / 2
    hm = h1 + h2 if c1 * c2 == 0 else (h1 + dh / 2) % 360
    T = (1 - 0.17 * math.cos(math.radians(hm - 30)) + 0.24 * math.cos(math.radians(2 * hm))
         + 0.32 * math.cos(math.radians(3 * hm + 6)) - 0.20 * math.cos(math.radians(4 * hm - 63)))
    sl = 1 + 0.015 * (Lm - 50) ** 2 / math.sqrt(20 + (Lm - 50) ** 2)
    sc, sh = 1 + 0.045 * Cm, 1 + 0.015 * Cm * T
    rt = (-2 * math.sqrt(Cm ** 7 / (Cm ** 7 + 25 ** 7))
          * math.sin(math.radians(60 * math.exp(-(((hm - 275) / 25) ** 2)))))
    return math.sqrt((dL / sl) ** 2 + (dC / sc) ** 2 + (dH / sh) ** 2 + rt * (dC / sc) * (dH / sh))


def oklch(h):
    r, g, b = (_lin(v) for v in rgb(h))
    l = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
    m = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    s = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    L = 0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s
    a = 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s
    b_ = 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s
    return L, math.hypot(a, b_), math.degrees(math.atan2(b_, a)) % 360


def de_oklch(L, C, H):
    """OKLCH para hex; reduz a saturação até caber no sRGB."""
    for _ in range(60):
        a, b_ = C * math.cos(math.radians(H)), C * math.sin(math.radians(H))
        l, m, s = ((L + 0.3963377774 * a + 0.2158037573 * b_) ** 3, (L - 0.1055613458 * a - 0.0638541728 * b_) ** 3,
                   (L - 0.0894841775 * a - 1.2914855480 * b_) ** 3)
        c = (4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
             -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
             -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s)
        if all(-0.0008 <= v <= 1.0008 for v in c):
            break
        C *= 0.94
    return hexa([_deslin(max(0, min(1, v))) for v in c])


def escala(h):
    """Tons 50 a 950 na mesma matiz. O tom da marca entra exato no degrau mais próximo."""
    L, C, H = oklch(h)
    alvo = {50: .975, 100: .945, 200: .89, 300: .82, 400: .74, 500: .655, 600: .565, 700: .475, 800: .385, 900: .30, 950: .21}
    perto = min(alvo, key=lambda k: abs(alvo[k] - L))
    saida = {}
    for k, l in alvo.items():
        c = C * (1 - max(0, abs(l - L) - 0.05) * 1.25)
        if l > 0.9:
            c = min(c, 0.045)
        saida[k] = h.upper() if k == perto else de_oklch(l, max(c, 0), H)
    return saida


# --------------------------------------------------------------------------
# CMYK
# --------------------------------------------------------------------------
@lru_cache(maxsize=None)
def _trans(papel):
    from PIL import ImageCms
    srgb, alvo = ImageCms.createProfile("sRGB"), str(PERFIS[papel])
    rel = ImageCms.Intent.RELATIVE_COLORIMETRIC
    ida = ImageCms.buildTransform(srgb, alvo, "RGB", "CMYK", renderingIntent=rel, flags=ImageCms.Flags.BLACKPOINTCOMPENSATION)
    volta = ImageCms.buildTransform(alvo, srgb, "CMYK", "RGB", renderingIntent=rel, flags=ImageCms.Flags.BLACKPOINTCOMPENSATION)
    return ida, volta


def para_cmyk(h, papel="couche"):
    from PIL import Image, ImageCms
    px = ImageCms.applyTransform(Image.new("RGB", (1, 1), rgb(h)), _trans(papel)[0]).getpixel((0, 0))
    return tuple(round(v / 2.55) for v in px)


def de_cmyk(c, papel="couche"):
    """Como esse CMYK aparece no papel, simulado em sRGB."""
    from PIL import Image, ImageCms
    im = Image.new("CMYK", (1, 1), tuple(round(v * 2.55) for v in c))
    return hexa(ImageCms.applyTransform(im, _trans(papel)[1]).getpixel((0, 0)))


def receita(h, papel="couche", fixo=None):
    """CMYK redondo para mandar à gráfica, com a diferença para a cor de tela."""
    L, a, b = lab(h)
    if fixo:
        c = tuple(fixo)
    elif L < 20 and math.hypot(a, b) < 7:
        c = (0, 0, 0, 100)  # traço e texto escuros: uma tinta só, sem risco de fora de registro
    elif L > 99.5:
        c = (0, 0, 0, 0)
    else:
        bruto = para_cmyk(h, papel)
        opcoes = []
        for passo in (5, 1):
            r = [round(v / passo) * passo for v in bruto]
            r = [0 if v < 4 else v for v in r]
            opcoes.append((delta_e(h, de_cmyk(r, papel)) + (0 if passo == 5 else 1.2), tuple(r)))
        c = min(opcoes)[1]
    while sum(c) > 300:
        c = tuple(round(v * 0.97) if i < 3 else v for i, v in enumerate(c))
    visto = de_cmyk(c, papel)
    return {"cmyk": list(c), "aparece": visto, "delta_e": round(delta_e(h, visto), 1)}


def aviso(de, de_offset=0):
    """Mesma régua de referencias/cor-e-impressao.md. `de` é papel com brilho; `de_offset`, papel comum."""
    if de > 6:
        return "perde vida no papel: peça cor especial (Pantone) ou ajuste o CMYK em prova impressa"
    t = "chega fiel ao papel com brilho" if de <= 2 else "quase igual no papel: só se nota lado a lado" if de <= 4 else "muda um pouco no papel: dá para notar sem comparar"
    if de_offset > 6:
        t += f"; no papel comum (sulfite, envelope) muda bastante, {str(de_offset).replace('.', ',')}: peça prova"
    return t


# --------------------------------------------------------------------------
# Saídas
# --------------------------------------------------------------------------
def ase(cores, arquivo, modelo="RGB"):
    """Adobe Swatch Exchange. cores = [(nome, valores de 0 a 1)]."""
    blocos = b""
    for nome, v in cores:
        n = nome.encode("utf-16-be") + b"\0\0"
        corpo = struct.pack(">H", len(nome.encode("utf-16-be")) // 2 + 1) + n
        corpo += ("RGB " if modelo == "RGB" else "CMYK").encode() + struct.pack(f">{len(v)}f", *v) + struct.pack(">H", 0)
        blocos += struct.pack(">HI", 1, len(corpo)) + corpo
    Path(arquivo).write_bytes(b"ASEF" + struct.pack(">HHI", 1, 0, len(cores)) + blocos)
    return arquivo


def analisar(cores):
    """cores = lista de dicts com id, nome, hex e, se quiser travar, cmyk."""
    saida = []
    for c in cores:
        h = c["hex"].upper()
        rc, ro = receita(h, "couche", c.get("cmyk")), receita(h, "offset", c.get("cmyk_offset"))
        saida.append({**{k: v for k, v in c.items() if not k.startswith("_")}, "hex": h, "rgb": list(rgb(h)),
                      "couche": rc, "offset": ro, "aviso": aviso(rc["delta_e"], ro["delta_e"]),
                      "contraste_branco": round(contraste(h, "#FFFFFF"), 2),
                      "contraste_preto": round(contraste(h, "#000000"), 2)})
    return saida


def pares(cores):
    """Combinações de texto e fundo (valem nos dois sentidos), da mais legível para a menos."""
    lista = []
    for i, a in enumerate(cores):
        for b in cores[i + 1:]:
            r = contraste(a["hex"], b["hex"])
            lista.append({"cores": [a["id"], b["id"]], "contraste": round(r, 2),
                          "serve_para": "qualquer texto" if r >= 4.5 else "títulos e ícones grandes" if r >= 3 else "não usar para ler"})
    return sorted(lista, key=lambda x: -x["contraste"])


def prancha(analise, arquivo, fonte=APOIO[400]):
    """Prancha da paleta: cor na tela, cor no papel e receitas."""
    from forja import renderizar, texto
    W, n = 1600, len(analise)
    col = (W - 80) / n
    alt = 760
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {alt}"><rect width="{W}" height="{alt}" fill="#fff"/>']

    def escreve(t, x, y, tam, cor="#14110F", lim=None):
        if not t:
            return
        try:
            f = texto(t, fonte, tam)
        except ValueError:
            return
        if lim and f.largura > lim:
            f = f.escalar(lim / f.largura, centro=(0, 0))
        o.append(f'<path fill="{cor}" d="{f.mover(x, y).d()}"/>')

    for i, c in enumerate(analise):
        x = 40 + i * col
        w = col - 16
        tinta = "#FFFFFF" if c["contraste_branco"] >= c["contraste_preto"] * 0.55 else "#14110F"
        o.append(f'<rect x="{x:.1f}" y="40" width="{w:.1f}" height="330" fill="{c["hex"]}" stroke="#00000018"/>')
        escreve(c.get("nome") or c["id"], x + 20, 84, 26, tinta, w - 40)
        escreve(c.get("uso", ""), x + 20, 112, 15, tinta, w - 40)
        for j, (rot, r) in enumerate((("papel couchê", c["couche"]), ("papel offset", c["offset"]))):
            o.append(f'<rect x="{x + j * w / 2:.1f}" y="380" width="{w / 2 - (4 if j == 0 else 0):.1f}" height="90" fill="{r["aparece"]}" stroke="#00000018"/>')
            escreve(rot, x + j * w / 2 + 10, 490, 12, "#6b6560", w / 2 - 16)
        linhas = [c["hex"], "RGB " + " ".join(map(str, c["rgb"])),
                  "couchê C{} M{} Y{} K{}".format(*c["couche"]["cmyk"]), "offset C{} M{} Y{} K{}".format(*c["offset"]["cmyk"]),
                  f"branco {c['contraste_branco']:.1f}:1   preto {c['contraste_preto']:.1f}:1"]
        for j, t in enumerate(linhas):
            escreve(t, x, 540 + j * 32, 19 if j == 0 else 17, lim=w)
        if c["couche"]["delta_e"] > 6:
            escreve("perde vida no papel", x, 540 + len(linhas) * 32 + 6, 15, "#B3261E", w)
    o.append("</svg>")
    return renderizar("".join(o), arquivo, largura=W)


def css(m, analise):
    l = [":root {"]
    for c in analise:
        l.append(f"  --cor-{c['id']}: {c['hex']};" + (f" /* {c['nome']} */" if c.get("nome") else ""))
    for c in analise:
        if c.get("escala"):
            l += [f"  --{c['id']}-{k}: {v};" for k, v in escala(c["hex"]).items()]
    for papel, t in m.get("tipografia", {}).items():
        if t.get("familia"):
            l.append(f"  --fonte-{papel}: \"{t['familia']}\", system-ui, sans-serif;")
    return "\n".join(l + ["}"]) + "\n"


def gerar(caminho, destino=None):
    m = carregar(caminho)
    if not m["cores"]:
        raise SystemExit("Defina as cores no marca.json antes.")
    pasta = Path(destino) if destino else m["_raiz"] / "05-sistema" / "paleta"
    pasta.mkdir(parents=True, exist_ok=True)
    an = analisar(m["cores"])
    nomes = [(c.get("nome") or c["id"]) for c in an]
    ase([(n, [v / 255 for v in c["rgb"]]) for n, c in zip(nomes, an)], pasta / "paleta-rgb.ase")
    ase([(n, [v / 100 for v in c["couche"]["cmyk"]]) for n, c in zip(nomes, an)], pasta / "paleta-cmyk.ase", "CMYK")
    (pasta / "paleta.css").write_text(css(m, an), encoding="utf-8")
    (pasta / "paleta.json").write_text(json.dumps({"cores": an, "pares": pares(m["cores"])}, ensure_ascii=False, indent=1), encoding="utf-8")
    tipo = next((t for t in (m["tipografia"].get("texto"), m["tipografia"].get("titulo")) if t and t.get("arquivo")), None)
    fonte = m["_raiz"] / tipo["arquivo"] if tipo and (m["_raiz"] / tipo["arquivo"]).exists() else APOIO[400]
    prancha(an, pasta / "paleta.png", fonte)
    return pasta, an


def _mostrar(an):
    for c in an:
        print(f"\n{c.get('nome') or c['id']}  {c['hex']}  RGB {c['rgb']}")
        for p, n in (("couche", "couchê"), ("offset", "offset")):
            r = c[p]
            print(f"  {n}: C{r['cmyk'][0]} M{r['cmyk'][1]} Y{r['cmyk'][2]} K{r['cmyk'][3]}  aparece {r['aparece']}  diferença {r['delta_e']}")
        print(f"  {c['aviso']}")
        print(f"  contraste: branco {c['contraste_branco']}:1, preto {c['contraste_preto']}:1")


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("projeto", nargs="?", help="pasta do projeto")
    a.add_argument("--cor", nargs="+", help="hex soltos para consultar")
    a.add_argument("--escala", help="gera tons de 50 a 950 a partir de um hex")
    a.add_argument("--destino")
    n = a.parse_args()
    if n.escala:
        for k, v in escala(n.escala).items():
            print(k, v)
        return
    if n.cor:
        cores = [{"id": f"cor{i + 1}", "hex": h if h.startswith("#") else "#" + h} for i, h in enumerate(n.cor)]
        _mostrar(analisar(cores))
        if len(cores) > 1:
            print("\nTexto sobre fundo:")
            for p in pares(cores):
                print(f"  {' + '.join(p['cores'])}: {p['contraste']}:1, {p['serve_para']}")
        return
    pasta, an = gerar(n.projeto or ".", n.destino)
    _mostrar(an)
    print(f"\nArquivos em {pasta}")


if __name__ == "__main__":
    main()
