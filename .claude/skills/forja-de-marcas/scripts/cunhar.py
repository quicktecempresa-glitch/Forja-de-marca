#!/usr/bin/env python3
"""
cunhar.py - gera o pacote final da marca a partir do marca.json.

  python cunhar.py marca-prumo              pacote completo em 07-entrega/
  python cunhar.py marca-prumo --so-logo    o mesmo, sem o manual
  python cunhar.py marca-prumo --sem-zip

Organizado por uso, para quem não é designer: tela (RGB), impressão (CMYK), ícones, cores,
fontes, manual, registro no INPI e editável. Confere cada arquivo gerado antes de terminar.
"""
from __future__ import annotations

import argparse
import io
import json
import re
import shutil
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from PIL import Image  # noqa: E402

from forja import ler_svg, primeira_letra, renderizar  # noqa: E402
from paleta import gerar as gerar_paleta, receita, rgb  # noqa: E402
from projeto import FAMILIA, SKILL, carregar, contraste, fundo_escuro, mapa_cores, versoes  # noqa: E402

MM = 72 / 25.4


# --------------------------------------------------------------------------
# Escritores vetoriais
# --------------------------------------------------------------------------
def _escala(marca, maior_mm):
    k = maior_mm * MM / max(marca.largura, marca.altura)
    x0, y0, x1, y1 = marca.caixa
    return k, lambda p: ((p[0] - x0) * k, (y1 - p[1]) * k), (x1 - x0) * k, (y1 - y0) * k


def pdf(marca, arquivo, tinta, maior_mm=100, titulo=None, autor=None):
    """PDF vetorial. tinta(cor) devolve ('rgb', r, g, b), ('cmyk', c, m, y, k) ou ('spot', nome, c, m, y, k)."""
    from reportlab.lib.colors import CMYKColor, CMYKColorSep, Color
    from reportlab.pdfgen import canvas
    k, P, W, H = _escala(marca, maior_mm)
    c = canvas.Canvas(str(arquivo), pagesize=(W, H), pageCompression=1)
    c.setTitle(titulo or marca.nome)
    c.setAuthor(autor or marca.nome)
    c.setCreator("Forja de Marcas")
    for i in marca.itens:
        t = tinta(i["cor"])
        if t[0] == "rgb":
            c.setFillColor(Color(*(v / 255 for v in t[1:])))
        elif t[0] == "cmyk":
            c.setFillColor(CMYKColor(*(v / 100 for v in t[1:])))
        else:
            c.setFillColor(CMYKColorSep(*(v / 100 for v in t[2:]), spotName=t[1], density=1))
        p = c.beginPath()
        for ini, segs in i["forma"].contornos:
            p.moveTo(*P(ini))
            for s in segs:
                p.lineTo(*P(s[1])) if s[0] == "L" else p.curveTo(*P(s[1]), *P(s[2]), *P(s[3]))
            p.close()
        c.drawPath(p, stroke=0, fill=1, fillMode=1)
    c.showPage()
    c.save()
    return str(arquivo)


def eps(marca, arquivo, tinta, maior_mm=100, titulo=None):
    """EPS nível 2, aceito por gráfica, bordado e recorte antigos."""
    k, P, W, H = _escala(marca, maior_mm)
    nome = re.sub(r"[^\x20-\x7e]", "", titulo or marca.nome)
    o = ["%!PS-Adobe-3.0 EPSF-3.0", f"%%BoundingBox: 0 0 {int(W + .999)} {int(H + .999)}",
         f"%%HiResBoundingBox: 0 0 {W:.4f} {H:.4f}", f"%%Title: {nome}", "%%Creator: Forja de Marcas",
         "%%LanguageLevel: 2", "%%Pages: 1", "%%EndComments", "%%Page: 1 1", "gsave"]

    def n(p): return f"{p[0]:.3f} {p[1]:.3f}"
    for i in marca.itens:
        t = tinta(i["cor"])
        if t[0] == "rgb":
            o.append(" ".join(f"{v / 255:.4f}" for v in t[1:]) + " setrgbcolor")
        else:
            o.append(" ".join(f"{v / 100:.4f}" for v in t[-4:]) + " setcmykcolor")
        o.append("newpath")
        for ini, segs in i["forma"].contornos:
            o.append(n(P(ini)) + " moveto")
            for s in segs:
                o.append(n(P(s[1])) + " lineto" if s[0] == "L" else f"{n(P(s[1]))} {n(P(s[2]))} {n(P(s[3]))} curveto")
            o.append("closepath")
        o.append("fill")
    o += ["grestore", "showpage", "%%Trailer", "%%EOF", ""]
    Path(arquivo).write_text("\n".join(o), encoding="ascii")
    return str(arquivo)


# --------------------------------------------------------------------------
# Tintas por versão
# --------------------------------------------------------------------------
def tintas(m, marca, troca, modo):
    """Função cor -> tinta para a versão pedida. modo: 'rgb', 'cmyk' ou 'spot'."""
    por_hex = {c["hex"].upper(): c for c in m["cores"]}

    def f(cor):
        h = marca.hex(cor, troca)
        if modo == "rgb":
            return ("rgb", *rgb(h))
        c = por_hex.get(h, {})
        if h == "#000000":
            v = [0, 0, 0, 100]
        elif h == "#FFFFFF":
            v = [0, 0, 0, 0]
        else:
            v = receita(h, "couche", c.get("cmyk"))["cmyk"]
        if modo == "spot" and c.get("pantone"):
            return ("spot", c["pantone"], *v)
        return ("cmyk", *v)
    return f


def icone(m):
    """Fundo e cor do símbolo no ícone. Pode ser fixado em versoes.icone."""
    v = m["versoes"].get("icone")
    if v:
        return v["fundo"], v.get("cores", {"*": "#FFFFFF"})
    cs = mapa_cores(m)
    prim = cs.get("primaria") or next(iter(cs.values()), "#111111")
    escuro = fundo_escuro(m)
    ops = [(contraste(prim, "#FFFFFF") + 0.8, prim, {"*": "#FFFFFF"}), (contraste(prim, escuro), escuro, versoes(m)["negativo"])]
    _, f, c = max(ops, key=lambda o: o[0])
    return f, c


def quadrado(marca, lado, fundo, cores=None, ocupa=0.62, redondo=0):
    """Marca centralizada pela massa em um quadrado colorido."""
    im = Image.open(io.BytesIO(renderizar(
        marca.svg(lado=1000, margem=1000 * (1 - ocupa) / 2, fundo=fundo, cores=cores, otico=True), largura=max(lado, 64)))).convert("RGBA")
    if im.width != lado:
        im = im.resize((lado, lado), Image.LANCZOS)
    if redondo:
        from PIL import ImageDraw
        mk = Image.new("L", (lado * 4, lado * 4))
        ImageDraw.Draw(mk).rounded_rectangle([0, 0, lado * 4 - 1, lado * 4 - 1], lado * 4 * redondo, fill=255)
        im.putalpha(mk.resize((lado, lado), Image.LANCZOS))
    return im


# --------------------------------------------------------------------------
# Pacote
# --------------------------------------------------------------------------
def cunhar(caminho, so_logo=False, fazer_zip=True):
    m = carregar(caminho)
    raiz, sl = m["_raiz"], m["slug"]
    if not m["logos"]:
        raise SystemExit("marca.json sem logos. Preencha 'logos' com os SVG mestres.")
    dest = raiz / "07-entrega" / f"{sl}-marca"
    if dest.exists():
        shutil.rmtree(dest)
    vs = versoes(m)
    escuro = fundo_escuro(m)
    avisos = []
    spot = any(c.get("pantone") for c in m["cores"])

    for qual, arq in m["logos"].items():
        if qual not in FAMILIA and qual != "favicon":
            avisos.append(f"logo '{qual}' fora do padrão: incluída com esse nome")
        if qual == "favicon":
            continue
        marca = ler_svg(raiz / arq, avisos)
        marca.cores.update({k: v for k, v in mapa_cores(m).items() if k in marca.cores})
        marca.nome = m["nome"]
        tela, imp = dest / "01-tela" / qual, dest / "02-impressao" / qual
        for d in (tela / "svg", tela / "png", tela / "jpg", imp / "pdf", imp / "eps"):
            d.mkdir(parents=True, exist_ok=True)
        cores_usadas = {marca.hex(i["cor"]) for i in marca.itens}
        for v, troca in vs.items():
            base = f"{sl}_{qual}_{v}"
            limpo = re.sub(r' data-cor="[^"]*"', "", marca.svg(cores=troca))
            (tela / "svg" / f"{base}.svg").write_text(limpo, encoding="utf-8")
            for maior in (2400, 1200, 600):
                larg = maior if marca.largura >= marca.altura else maior * marca.largura / marca.altura
                renderizar(limpo, tela / "png" / f"{base}_{maior}px.png", largura=round(larg))
            pdf(marca, imp / "pdf" / f"{base}_cmyk.pdf", tintas(m, marca, troca, "cmyk"), titulo=m["nome"])
            eps(marca, imp / "eps" / f"{base}_cmyk.eps", tintas(m, marca, troca, "cmyk"), titulo=m["nome"])
            if v == "cor" and spot and any(c.get("pantone") and c["hex"].upper() in cores_usadas for c in m["cores"]):
                pdf(marca, imp / "pdf" / f"{base}_cor-especial.pdf", tintas(m, marca, troca, "spot"), titulo=m["nome"])
        for v, fundo in (("cor", "#FFFFFF"), ("negativo", escuro)):
            mg = min(marca.largura, marca.altura) * 0.35
            bruto = renderizar(marca.svg(cores=vs[v], margem=mg, fundo=fundo), largura=2000)
            Image.open(io.BytesIO(bruto)).convert("RGB").save(tela / "jpg" / f"{sl}_{qual}_{v}_fundo.jpg", quality=94, dpi=(300, 300))

    # ícones: usa a versão simplificada se existir
    chave = next((k for k in ("favicon", "simbolo", "principal") if k in m["logos"]), None)
    simb = ler_svg(raiz / m["logos"][chave], [])
    simb.cores.update({k: v for k, v in mapa_cores(m).items() if k in simb.cores})
    if chave == "principal" and simb.largura > 2.2 * simb.altura:
        letra = primeira_letra(simb)
        avisos.append("marca sem símbolo nem favicon: " + ("os ícones e a foto de perfil usam só a primeira letra" if letra else "a logo inteira fica ilegível no ícone")
                      + ". Desenhe um favicon e aponte em logos.favicon")
        simb = letra or simb
    f, cs = icone(m)
    ico = dest / "03-icones"
    ico.mkdir(parents=True, exist_ok=True)
    quadrado(simb, 48, f, cs, 0.72, 0.2).save(ico / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)],
                                              append_images=[quadrado(simb, n, f, cs, 0.76, 0.2) for n in (16, 32)])
    (ico / "favicon.svg").write_text(re.sub(r' data-cor="[^"]*"', "", simb.svg(lado=64, margem=9, fundo=f, cores=cs, otico=True)), encoding="utf-8")
    for nome, lado, ocupa in (("apple-touch-icon", 180, .6), ("icone-192", 192, .62), ("icone-512", 512, .62), ("icone-512-maskable", 512, .48)):
        quadrado(simb, lado, f, cs, ocupa).convert("RGB").save(ico / f"{nome}.png")
    quadrado(simb, 1080, f, cs, 0.5).convert("RGB").save(ico / f"{sl}_foto-de-perfil_1080.png")

    pal, _ = gerar_paleta(raiz)
    shutil.copytree(pal, dest / "04-cores", dirs_exist_ok=True)
    fontes = [p for p in (raiz / "fontes").glob("*") if p.is_file()]
    usados = {Path(t["arquivo"]).name for t in m["tipografia"].values() if t.get("arquivo")}
    if fontes:
        (dest / "05-fontes").mkdir(exist_ok=True)
        for p in fontes:
            if p.suffix == ".md" or p.name in usados or not usados:
                shutil.copy2(p, dest / "05-fontes")
    man = raiz / "06-apresentacao" / "manual.pdf"
    tem_manual = man.exists() and not so_logo
    if tem_manual:
        (dest / "06-manual").mkdir(exist_ok=True)
        shutil.copy2(man, dest / "06-manual" / f"{sl}_manual-da-marca.pdf")
    elif not so_logo:
        avisos.append("manual.pdf ainda não existe: rode manual.py e depois cunhar.py de novo")
    # INPI: JPG, RGB, 945x945 px (8x8 cm a 300 dpi), até 2 MB
    inpi = dest / "07-registro-inpi"
    inpi.mkdir(exist_ok=True)
    for k, rot in (("principal", "mista"), ("simbolo", "figurativa")):
        if k in m["logos"]:
            mk = ler_svg(raiz / m["logos"][k], [])
            mk.itens = [i for i in mk.itens if i["grupo"] != "complemento"] or mk.itens
            mk.cores.update({c: h for c, h in mapa_cores(m).items() if c in mk.cores})
            im = Image.open(io.BytesIO(renderizar(mk.svg(lado=945, margem=70, fundo="#FFFFFF"), largura=945))).convert("RGB")
            im.save(inpi / f"{sl}_inpi_{rot}.jpg", quality=95, dpi=(300, 300))
    # editável
    ed = dest / "08-editavel"
    (ed / "logos").mkdir(parents=True, exist_ok=True)
    for k, arq in m["logos"].items():
        shutil.copy2(raiz / arq, ed / "logos" / f"{k}.svg")
    ficha = {k: v for k, v in m.items() if not k.startswith("_")}
    ficha["logos"] = {k: f"logos/{k}.svg" for k in m["logos"]}
    for c in ficha["cores"]:
        c["cmyk"] = receita(c["hex"], "couche", c.get("cmyk"))["cmyk"]
    ficha["versoes"] = {**m["versoes"], "negativo": vs["negativo"], "fundo_escuro": escuro}
    (ed / "marca.json").write_text(json.dumps(ficha, ensure_ascii=False, indent=2), encoding="utf-8")
    for j in (SKILL / "adobe" / "illustrator").glob("*.jsx"):
        shutil.copy2(j, ed)

    texto = (SKILL / "modelos" / "leia-me-cliente.txt").read_text(encoding="utf-8")
    espaco = (m.get("area_protecao") or {}).get("texto") or "Metade da altura do símbolo em todos os lados"
    oque = {**{k: q[0].lower() + q[1:] for k, (_, q) in FAMILIA.items()},
            "principal": ("símbolo e nome juntos" if "simbolo" in m["logos"] else "o nome desenhado") + ". Na dúvida, use esta."}
    usos = "\n".join(f"  {k:<11} {oque.get(k, 'versão extra.')}" for k in m["logos"] if k != "favicon")
    for k, v in (("{{NOME}}", m["nome"]), ("{{SLUG}}", sl), ("{{VERSOES}}", usos),
                 ("{{ESPACO}}", "A medida está no manual" if tem_manual else espaco.rstrip(".")),
                 ("{{REGRAS}}", "Regras completas, cores, letras e exemplos: 06-manual." if tem_manual else "Cores com todos os códigos: 04-cores.")):
        texto = texto.replace(k, v)
    (dest / "00-COMECE-AQUI.txt").write_text(texto, encoding="utf-8-sig")
    avisos += conferir(dest)
    saida = [dest]
    if fazer_zip:
        z = dest.with_suffix(".zip")
        with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zp:
            for p in sorted(dest.rglob("*")):
                zp.write(p, p.relative_to(dest.parent))
        saida.append(z)
    return saida, list(dict.fromkeys(avisos))


def conferir(pasta):
    """Abre cada arquivo gerado e aponta o que estiver errado."""
    f = []
    for p in Path(pasta).rglob("*"):
        if not p.is_file():
            continue
        s = p.suffix.lower()
        if p.stat().st_size == 0:
            f.append(f"vazio: {p.name}")
        elif s in (".png", ".jpg", ".ico"):
            with Image.open(p) as im:
                im.load()
                if s == ".png" and im.mode == "RGBA" and im.getchannel("A").getextrema()[1] == 0:
                    f.append(f"imagem transparente por inteiro: {p.name}")
                if "_inpi_" in p.name and (min(im.size) < 945 or im.mode != "RGB" or p.stat().st_size > 2_000_000):
                    f.append(f"fora do padrão do INPI: {p.name}")
        elif s == ".pdf" and "manual" not in p.name:
            try:
                from pypdf import PdfReader
                cont = PdfReader(str(p)).pages[0].get_contents().get_data()
                if b"/Image" in cont or (b" k" not in cont and b" scn" not in cont):
                    f.append(f"PDF sem CMYK vetorial: {p.name}")
            except ImportError:
                pass
        elif s == ".svg" and ("<image" in (t := p.read_text(encoding="utf-8")) or "<text" in t):
            f.append(f"SVG com imagem ou texto vivo: {p.name}")
    return f


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("projeto", nargs="?", default=".")
    a.add_argument("--so-logo", action="store_true")
    a.add_argument("--sem-zip", action="store_true")
    n = a.parse_args()
    saida, av = cunhar(n.projeto, n.so_logo, not n.sem_zip)
    total = sum(1 for p in saida[0].rglob("*") if p.is_file())
    print(f"{total} arquivos em {saida[0]}")
    if len(saida) > 1:
        print(f"zip: {saida[1]} ({saida[1].stat().st_size / 1e6:.1f} MB)")
    for x in av:
        print("-", x)


if __name__ == "__main__":
    main()
