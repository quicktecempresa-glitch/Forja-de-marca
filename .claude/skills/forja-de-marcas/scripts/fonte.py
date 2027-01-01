#!/usr/bin/env python3
"""
fonte.py - busca, prova e mede fontes para a marca.

  python fonte.py baixar "Space Grotesk" --pesos 500,700 --em fontes
  python fonte.py pesos "Space Grotesk"
  python fonte.py provar "Prumo" fontes/*.ttf --saida prova-fontes.png
  python fonte.py medir fontes/SpaceGrotesk-700.ttf

`baixar` usa o Google Fonts e, se ele não responder, os pacotes @fontsource do npm.
Só fontes de licença aberta; a licença de cada arquivo fica em LICENCAS-DAS-FONTES.md.
Fontes do Adobe Fonts não saem como arquivo: use-as direto no Illustrator.
"""
from __future__ import annotations

import argparse
import io
import json
import re
import sys
import tarfile
import threading
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

PESOS = (100, 200, 300, 400, 500, 600, 700, 800, 900)
_TRAVA = threading.Lock()


def _ler(url, tempo=40):
    with urllib.request.urlopen(url, timeout=tempo) as r:  # noqa: S310 - só endereços fixos abaixo
        return r.read()


def _css(familia, eixo):
    q = urllib.parse.quote_plus(familia) + (f":{eixo}" if eixo else "")
    return _ler(f"https://fonts.googleapis.com/css2?family={q}").decode()


def pesos(familia):
    """Pesos disponíveis no Google Fonts."""
    bons = []
    for p in PESOS:
        try:
            _css(familia, f"wght@{p}")
            bons.append(p)
        except urllib.error.HTTPError as e:
            if e.code not in (400, 404):
                raise
    return bons


def _do_google(familia, peso, italico, spec):
    eixo = spec or (f"ital,wght@1,{peso}" if italico else f"wght@{peso}")
    css = _css(familia, eixo)
    urls = re.findall(r"url\((https://fonts\.gstatic\.com/[^)]+)\)", css)
    if not urls:
        raise ValueError("resposta sem arquivo de fonte")
    return _ler(urls[-1])


def _do_npm(familia, peso, italico):
    nome = re.sub(r"[^a-z0-9]+", "-", familia.lower()).strip("-")
    meta = json.loads(_ler(f"https://registry.npmjs.org/@fontsource%2f{nome}/latest"))
    pacote = io.BytesIO(_ler(meta["dist"]["tarball"]))
    alvo = f"{nome}-latin-{peso}-{'italic' if italico else 'normal'}"
    with tarfile.open(fileobj=pacote, mode="r:gz") as tar:
        for m in tar.getmembers():
            if m.isfile() and m.name.endswith((alvo + ".woff2", alvo + ".woff")):
                return tar.extractfile(m).read()
    raise ValueError(f"peso {peso} não existe no pacote @fontsource/{nome}")


def baixar(familia, lista=(400, 700), italico=False, destino="fontes", spec=None):
    """Baixa a família nos pesos pedidos, como TTF. Devolve os caminhos."""
    from fontTools.ttLib import TTFont
    pasta = Path(destino)
    pasta.mkdir(parents=True, exist_ok=True)
    feitos = []
    for p in lista if not spec else [None]:
        erros, dados, origem = [], None, None
        for rotulo, fn in (("Google Fonts", lambda: _do_google(familia, p, italico, spec)),
                           ("@fontsource (npm)", lambda: _do_npm(familia, p, italico))):
            try:
                dados, origem = fn(), rotulo
                break
            except Exception as e:  # noqa: BLE001 - tenta a próxima fonte e relata tudo no fim
                erros.append(f"{rotulo}: {e}")
        if dados is None:
            print(f"não baixou {familia} {p or spec}: {' | '.join(erros)}", file=sys.stderr)
            continue
        f = TTFont(io.BytesIO(dados))
        f.flavor = None
        sufixo = re.sub(r"[^0-9A-Za-z]+", "-", spec) if spec else f"{p}{'i' if italico else ''}"
        arq = pasta / f"{re.sub(r'[^0-9A-Za-z]', '', familia)}-{sufixo}.ttf"
        f.save(arq)
        with _TRAVA:  # o cardápio baixa várias ao mesmo tempo
            _anotar(pasta, familia, arq, f, origem)
        feitos.append(arq)
    return feitos


def _nome(f, i):
    n = f["name"].getDebugName(i)
    return (n or "").strip().replace("\n", " ")


def _anotar(pasta, familia, arq, f, origem):
    doc = pasta / "LICENCAS-DAS-FONTES.md"
    lic = _nome(f, 13)[:120] or ("SIL Open Font License 1.1" if "OFL" in _nome(f, 14) else "confira no site")
    linha = (f"| {familia} | `{arq.name}` | {_nome(f, 5) or '-'} | {(_nome(f, 0) or '-')[:140]} | "
             f"{lic} {_nome(f, 14)} | {origem} |")
    velho = doc.read_text(encoding="utf-8").splitlines() if doc.exists() else [
        "# Licenças das fontes", "",
        "Guarde este arquivo junto do pacote da marca. Confirme a licença no site da fonte antes de redistribuir.", "",
        "| Família | Arquivo | Versão | Autoria | Licença | Origem |", "|---|---|---|---|---|---|"]
    velho = [v for v in velho if f"`{arq.name}`" not in v] + [linha]
    doc.write_text("\n".join(velho) + "\n", encoding="utf-8")


def medir(arquivo):
    """Medidas que importam para casar símbolo e letra."""
    from fontTools.ttLib import TTFont
    from forja import texto, _extremos_x
    f = TTFont(str(arquivo))
    em = 1000
    def alt(c):
        try:
            return -texto(c, arquivo, em).caixa[1]
        except ValueError:
            return 0
    x, h, l = alt("x"), alt("H"), alt("l")
    o = texto("o", arquivo, em)
    meio = _extremos_x(o, o.centro[1])
    t = texto("l", arquivo, em)
    e = _extremos_x(t, t.centro[1])
    haste = e[1] - e[0]
    furo = min(o.contornos, key=lambda c: abs(_area(c))) if len(o.contornos) > 1 else None
    topo = None
    if furo:
        from forja import Forma
        topo = Forma([furo]).caixa[1] - o.caixa[1]
    rec = sorted({r.FeatureTag for t_ in ("GSUB",) if t_ in f for r in f[t_].table.FeatureList.FeatureRecord})
    return {
        "familia": _nome(f, 16) or _nome(f, 1), "estilo": _nome(f, 17) or _nome(f, 2),
        "altura_x_em": round(x / em, 3), "maiuscula_em": round(h / em, 3), "ascendente_em": round(l / em, 3),
        "x_sobre_maiuscula": round(x / h, 3) if h else None,
        "haste_em": round(haste / em, 3), "haste_sobre_x": round(haste / x, 3) if x else None,
        "contraste": round(haste / topo, 2) if topo else None,
        "largura_o_sobre_x": round((meio[1] - meio[0]) / x, 3) if meio and x else None,
        "eixos": {a.axisTag: [a.minValue, a.defaultValue, a.maxValue] for a in f["fvar"].axes} if "fvar" in f else {},
        "recursos": rec, "licenca": (_nome(f, 13) or "não informada")[:160],
    }


def _area(c):
    from forja import _area_contorno
    return _area_contorno(c)


def provar(palavra, fontes, saida, caixa="como-esta", colunas=2, espaco=0):
    """Prancha de comparação: o nome em cada fonte, com a mesma altura de x, e em tamanho pequeno."""
    from forja import texto, renderizar
    p = {"minusculas": palavra.lower(), "maiusculas": palavra.upper(), "titulo": palavra.title()}.get(caixa, palavra)
    cw, ch, mg = 760, 230, 40
    itens, pulados = [], []
    for arq in fontes:
        try:
            t = texto(p, arq, 100, espaco)
            ref = t.metricas["altura_maiuscula"] if p.isupper() else t.metricas["altura_x"]
            k = min(68 / max(ref, 1) if not p.isupper() else 84 / max(ref, 1), (cw - 190) / t.largura)
            itens.append((Path(arq).stem, t.escalar(k, centro=(0, 0)), arq))
        except Exception as e:  # noqa: BLE001
            pulados.append(f"{Path(arq).name}: {e}")
    if not itens:
        raise SystemExit("Nenhuma fonte pôde ser usada.\n" + "\n".join(pulados))
    linhas = (len(itens) + colunas - 1) // colunas
    W, H = cw * colunas + mg * 2, ch * linhas + mg * 2
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}"><rect width="{W}" height="{H}" fill="#fff"/>']
    for i, (rot, t, arq) in enumerate(itens):
        x0, y0 = mg + (i % colunas) * cw, mg + (i // colunas) * ch
        o.append(f'<path d="M{x0} {y0}H{x0 + cw - 30}" stroke="#ddd"/>')
        try:
            o.append(f'<path fill="#8a8580" d="{texto(f"{i + 1}  {rot}", arq, 15, 10, x=x0, y=y0 + 26).d()}"/>')
        except ValueError:
            pass
        base = y0 + 150
        o.append(f'<path fill="#14110F" d="{t.mover(x0 - t.caixa[0], base - t.metricas["linha_base"]).d()}"/>')
        mini = t.escalar(0.2, centro=(0, 0))
        o.append(f'<path fill="#14110F" d="{mini.mover(x0 + cw - 60 - mini.caixa[2], base).d()}"/>')
    o.append("</svg>")
    renderizar("".join(o), saida, largura=W)
    for m in pulados:
        print("pulada ->", m, file=sys.stderr)
    return saida


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = a.add_subparsers(dest="cmd", required=True)
    b = s.add_parser("baixar"); b.add_argument("familias", nargs="+")
    b.add_argument("--pesos", default="400,700"); b.add_argument("--italico", action="store_true")
    b.add_argument("--em", default="fontes"); b.add_argument("--spec", help='eixos crus, ex.: "wdth,wght@125,800"')
    w = s.add_parser("pesos"); w.add_argument("familia")
    p = s.add_parser("provar"); p.add_argument("palavra"); p.add_argument("fontes", nargs="+")
    p.add_argument("--saida", default="prova-fontes.png"); p.add_argument("--espaco", type=float, default=0)
    p.add_argument("--caixa", choices=["como-esta", "minusculas", "maiusculas", "titulo"], default="como-esta")
    p.add_argument("--colunas", type=int, default=2)
    m = s.add_parser("medir"); m.add_argument("arquivos", nargs="+")
    n = a.parse_args()
    if n.cmd == "baixar":
        for fam in n.familias:
            for arq in baixar(fam, [int(x) for x in n.pesos.split(",")], n.italico, n.em, n.spec):
                print(arq)
    elif n.cmd == "pesos":
        print(", ".join(map(str, pesos(n.familia))) or "família não encontrada no Google Fonts")
    elif n.cmd == "provar":
        print(provar(n.palavra, n.fontes, n.saida, n.caixa, n.colunas, n.espaco))
    else:
        for arq in n.arquivos:
            print(json.dumps({"arquivo": str(arq), **medir(arq)}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
