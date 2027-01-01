#!/usr/bin/env python3
"""
manual.py - monta o manual da marca ou a apresentação de aprovação (HTML editável e PDF).

  python manual.py marca-prumo                  06-apresentacao/manual.html e manual.pdf
  python manual.py marca-prumo --roteiro apresentacao    a história para o cliente aprovar
  python manual.py marca-prumo --pular voz      deixa páginas de fora
  python pagina.py .../manual.html --pdf ...    refaz só o PDF depois de editar o HTML à mão

Páginas sem dados no marca.json não aparecem. O manual usa as cores e as letras da própria marca;
trate o HTML como ponto de partida e ajuste composição e texto para cada cliente.
"""
from __future__ import annotations

import argparse
import html as H
import math
import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from forja import Marca, _area_contorno, ler_svg, primeira_letra, retangulo, texto  # noqa: E402
from pagina import fonte_css, html_para_pdf, imagem_uri  # noqa: E402
from paleta import analisar, pares  # noqa: E402
from projeto import APOIO, FAMILIA, carregar, contraste, fundo_escuro, mapa_cores, misturar, versoes  # noqa: E402

e = lambda t: H.escape(str(t or ""))  # noqa: E731


def viveza(h):
    """0 é cinza, 1 é cor pura."""
    v = [int(h.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return max(v) - min(v)


class Kit:
    """Tudo que as páginas usam: cores, fontes e logos prontas para colar no HTML."""

    def __init__(self, caminho):
        self.m = m = carregar(caminho)
        self.raiz = m["_raiz"]
        self.cores = mapa_cores(m)
        self.marca = self.cores.get("primaria") or next(iter(self.cores.values()), "#111111")
        self.tinta = fundo_escuro(m)
        claro = self.cores.get("fundo") or max(self.cores.values(), key=lambda h: contraste(h, "#000000"), default="#FFFFFF")
        self.papel = claro if contraste(claro, self.tinta) >= 7 else "#FFFFFF"
        # a segunda cor viva da paleta, se houver: dá fundo às peças quando a logo é escura ou neutra
        vivas = [(viveza(c["hex"]), c["hex"]) for c in m["cores"] if c["hex"].upper() != self.marca.upper() and (c.get("proporcao") or 0) >= 10]
        self.destaque = max(vivas)[1] if vivas and max(vivas)[0] > max(.35, viveza(self.marca)) else None
        if self.destaque and viveza(self.marca) < .35:  # logo escura: quem dá cor às peças é a cor viva da paleta
            self.marca, self.destaque = self.destaque, None
        self.sobre_marca = "#FFFFFF" if contraste(self.marca, "#FFFFFF") >= contraste(self.marca, self.tinta) * 0.75 else self.tinta
        self.versoes = versoes(m)
        self.logos = {}
        for k, arq in m["logos"].items():
            if (self.raiz / arq).exists():
                lg = ler_svg(self.raiz / arq, [])
                lg.cores.update({c: h for c, h in self.cores.items() if c in lg.cores})
                self.logos[k] = lg
        # marca que é só o nome: o desenho do ícone faz o papel do símbolo nos recortes e nas peças
        self.simbolo = self.logos.get("simbolo") or self.logos.get("favicon") or self.logos.get("principal")
        self.principal = self.logos.get("principal") or self.simbolo
        self.icone = self.logos.get("favicon") or self.simbolo
        self.tem_simbolo = "simbolo" in self.logos or "favicon" in self.logos
        if not self.tem_simbolo and self.principal and self.principal.largura > 2.2 * self.principal.altura:
            self.simbolo = self.icone = primeira_letra(self.principal) or self.principal  # nome comprido não cabe em quadrado
        self.neutro = False  # verdadeiro nas páginas da apresentação que vêm antes da cor

    def svg(self, qual="principal", versao="cor", classe="", cores=None, margem=0):
        lg = self.logos.get(qual) if isinstance(qual, str) else qual
        if lg is None:
            return ""
        s = lg.svg(cores=cores if cores is not None else self.versoes[versao], margem=margem)
        s = re.sub(r' (id|data-cor)="[^"]*"', "", s)
        s = re.sub(r"<title>.*?</title>", "", s)
        return s.replace("<svg ", f'<svg class="{classe}" ', 1)

    @staticmethod
    def medida(lg, area, larg, alt):
        """Largura e altura em px com o mesmo peso visual para qualquer proporção: mesma área, dentro de larg por alt."""
        r = lg.largura / lg.altura
        w = min(math.sqrt(area * r), larg, alt * r)
        return w, w / r

    def corte(self, alt, x, y, w, h, x_min=None):
        """Onde pôr o símbolo gigante em um quadro de w por h. Parte da posição pedida e anda o mínimo
        até o corte ficar bom: sem lasca no canto e sem virar chapado. Devolve (altura, x, y)."""
        sil = self.simbolo.silhueta()
        quadro, total = retangulo(0, 0, w, h), w * h
        foco, larg = (self.m.get("estilo") or {}).get("foco", ""), alt * sil.largura / sil.altura
        if "baixo" in foco:  # a parte que conta a ideia fica dentro do quadro
            y = h - alt - y
        if "direita" in foco:
            x = min(x, w - larg - min(x, .08 * w)) if x_min is None else x
        x = x if x_min is None else max(x, x_min)
        fio = .012 * h

        def rente(f):
            """Borda do desenho correndo junto à borda do quadro: sobraria um fio. Compara a tinta na beirada e logo depois."""
            pior = 0
            for deitada, fundo in ((True, 0), (True, h), (False, 0), (False, w)):
                tinta = []
                for k in range(3):
                    a = fio * k if not fundo else fundo - fio * (k + 1)
                    tinta.append((f & (retangulo(0, a, w, fio) if deitada else retangulo(a, 0, fio, h))).area / (fio * (w if deitada else h)))
                pior = max(pior, abs(tinta[0] - tinta[1]), abs(tinta[0] - tinta[2]))
            return pior
        melhor = (-1e9, alt, x, y)
        passos = sorted(((f, a, b) for f in (1, 1.08, .92, 1.16, .84, 1.28) for a in (0, -.05, .05, -.1, .1) for b in (0, -.06, .06, -.12, .12)),
                        key=lambda p: abs(p[0] - 1) * 1.2 + abs(p[1]) + abs(p[2]))
        for f, a, b in passos:
            px, py = x + a * w, y + b * h
            if x_min is not None and px < x_min:
                continue
            s = sil.ajustar(altura=alt * f, x=px, y=py)
            dentro = s & quadro
            lasca = min((abs(_area_contorno(c)) / total for lado in (dentro, quadro - s) for c in lado.contornos), default=0)
            cheio = dentro.area / total
            nota = min(lasca, .02) * 50 - max(0, .18 - cheio) * 6 - max(0, cheio - .8) * 6 - max(0, rente(s) - .03) * 8
            if nota > melhor[0] + 1e-6:
                melhor = (nota, alt * f, px, py)
            if nota >= .999:
                break
        return melhor[1:]

    def versao_para(self, fundo):
        """Melhor versão da logo para um fundo qualquer."""
        def pior(v):
            lg = self.principal
            return min(contraste(lg.hex(i["cor"], self.versoes[v]), fundo) for i in lg.itens)
        boas = [v for v in ("cor", "negativo") if pior(v) >= 2.6]
        return boas[0] if boas else ("branco" if contraste("#FFFFFF", fundo) >= contraste("#000000", fundo) else "preto")

    def fontes(self):
        t, css = self.m["tipografia"], []
        for papel in ("titulo", "texto"):
            f = t.get(papel) or {}
            arq = self.raiz / f["arquivo"] if f.get("arquivo") else None
            peso = int(f.get("peso") or (700 if papel == "titulo" else 400))
            if not arq or not arq.exists():
                arq, peso = APOIO[700 if papel == "titulo" else 400], 700 if papel == "titulo" else 400
            css.append(fonte_css(f"Marca {papel}", arq, peso))
            setattr(self, f"peso_{papel}", peso)
        return "\n".join(css)

    def arquivo(self, chave):
        v = self.m.get("elementos", {}).get(chave)
        return self.raiz / v if v and (self.raiz / v).exists() else None


# 237.49 mm (898 px): com 900 px redondos o navegador arredonda a página do PDF e sobra um fio branco no pé
CSS = """
@page{size:1600px 237.49mm;margin:0}
*{box-sizing:border-box;margin:0;padding:0}
html{-webkit-print-color-adjust:exact;print-color-adjust:exact}
body{background:#8b8b8b;color:var(--tinta);font:var(--peso-texto) 22px/1.5 "Marca texto",sans-serif;text-wrap:pretty}
.pg{width:1600px;height:237.49mm;position:relative;overflow:hidden;background:var(--papel);padding:72px 80px 84px;break-after:page;display:flex;flex-direction:column}
.pg:last-child{break-after:auto}
h1,h2,h3,.t{font-family:"Marca titulo",sans-serif;font-weight:var(--peso-titulo);line-height:1.04;letter-spacing:-.018em;text-wrap:balance}
h2{font-size:56px;max-width:20ch}
h3{font-size:25px;letter-spacing:-.005em;line-height:1.2}
.lead{font-size:26px;line-height:1.45;max-width:46ch}
.leg{font-size:17px;line-height:1.4;color:var(--suave)}
.rod{position:absolute;left:80px;right:80px;bottom:34px;display:flex;justify-content:space-between;font-size:15px;color:var(--suave)}
.escuro{background:var(--tinta);color:var(--claro);--suave:color-mix(in srgb,var(--claro) 62%,var(--tinta));--linha:color-mix(in srgb,var(--claro) 22%,var(--tinta))}
.neutro{--papel:#F4F4F2;--tinta:#111;--marca:#111;--sobre:#fff;--claro:#fff;--marca-legivel:#111;--suave:#6B6B68;--linha:#D8D8D4;background:var(--papel);color:var(--tinta)}
.neutro.escuro{background:var(--tinta);color:var(--claro);--suave:#A9A9A6;--linha:#3A3A39}
.neutro img{filter:grayscale(1)}
.cor{background:var(--marca);color:var(--sobre);--suave:color-mix(in srgb,var(--sobre) 78%,var(--marca))}
.corpo{flex:1;min-height:0;margin-top:44px;display:grid;gap:28px}
.g2{grid-template-columns:1fr 1fr}.g3{grid-template-columns:repeat(3,1fr)}.g4{grid-template-columns:repeat(4,1fr)}
.cel{display:flex;flex-direction:column;min-height:0;min-width:0}
.palco{flex:1;min-height:0;display:grid;grid-template:minmax(0,100%)/minmax(0,100%);place-items:center;border:1px solid var(--linha);background:#fff;overflow:hidden;position:relative}
.palco svg{max-width:68%;max-height:58%;width:auto;height:auto;display:block}
.palco>div{position:absolute;inset:0;margin:auto;display:grid;place-items:center}
.palco>div svg{position:absolute;inset:0;width:100%;height:100%;max-width:none;max-height:none}
.cel .leg{margin-top:12px}
.cel h3+.leg{margin-top:4px}
.cel h3{margin-top:14px}
svg{display:block;overflow:visible}
"""


def pagina(k, n, conteudo, classe="", rodape=True):
    r = f'<div class="rod"><span>{e(k.m["nome"])}, {k.rodape}</span><span>{n}</span></div>' if rodape else ""
    return f'<section class="pg {classe}">{conteudo}{r}</section>'


# --------------------------------------------------------------------------
# Páginas: cada uma devolve (conteúdo, classe, rodapé) ou None
# --------------------------------------------------------------------------
def capa(k):
    s = k.simbolo
    alt0 = 1180
    alt, x, y = k.corte(alt0, 1600 - alt0 * s.largura / s.altura * .84, -96, 1600, 898, x_min=720)
    cor = k.tinta if contraste(k.tinta, k.marca) >= 2.2 else k.sobre_marca
    fundo_svg = k.svg(s, cores={"*": cor}).replace("<svg ", f'<svg style="position:absolute;height:{alt:.0f}px;width:{alt * s.largura / s.altura:.0f}px;left:{x:.0f}px;top:{y:.0f}px" ', 1)
    lg = k.logos.get("nome") or k.principal
    lw, lh = k.medida(lg, 11600, 580, 110)
    logo = k.svg(lg, cores={"*": k.sobre_marca}, classe="lg")
    return (f'<style>.capa .lg{{width:{lw:.0f}px;height:{lh:.0f}px}}.capa h1{{font-size:118px;position:absolute;left:80px;bottom:128px;max-width:6.4ch}}</style>'
            f'{fundo_svg}<div style="position:relative">{logo}</div><h1>Manual da marca</h1>'
            f'<div class="rod" style="color:var(--sobre);font-size:18px"><span>Versão 1, {date.today().strftime("%m/%Y")}</span></div>', "cor capa", False)


def essencia(k):
    m = k.m
    if not m.get("brasa"):
        return None
    cols = []
    if m.get("frase_unica"):
        cols.append(("O que só nós fazemos", e(m["frase_unica"])))
    if m.get("publico"):
        cols.append(("Para quem", e(m["publico"])))
    if m.get("personalidade"):
        tr = m["personalidade"]
        cols.append(("Nosso jeito", "<br>".join(map(e, tr)) if any("," in t for t in tr) else e(", ".join(tr))))
    blocos = "".join(f'<div><h3>{a}</h3><p style="margin-top:12px;max-width:34ch">{b}</p></div>' for a, b in cols)
    return (f'<p class="leg" style="font-size:20px">A ideia que guia tudo</p>'
            f'<h1 style="font-size:{150 if len(m["brasa"]) < 24 else 112}px;margin-top:22px;max-width:11ch">{e(m["brasa"])}</h1>'
            f'<div style="margin-top:auto;padding-bottom:26px;display:grid;grid-template-columns:repeat({max(1, len(cols))},1fr);gap:56px">{blocos}</div>', "escuro", True)


def conceito(k):
    m = k.m
    if not m.get("conceito_logo"):
        return None
    ing = [i for i in m.get("ingredientes", []) if i]
    soma = ""
    if ing:
        def item(i):
            nome, arq = (i.get("nome", ""), i.get("arquivo")) if isinstance(i, dict) else (i, None)
            arte = f'<img src="{imagem_uri(k.raiz / arq)}" style="height:112px;display:block;margin-bottom:16px" alt="">' if arq and (k.raiz / arq).exists() else ""
            return f'<div>{arte}<h3>{e(nome)}</h3></div>'
        soma = ('<div style="display:flex;align-items:flex-end;gap:34px;margin-top:56px">'
                + '<div class="t" style="font-size:44px;line-height:1;color:var(--marca-legivel)">+</div>'.join(item(i) for i in ing) + "</div>")
    return (f'<div style="display:grid;grid-template-columns:760px 1fr;gap:88px;position:absolute;inset:0">'
            f'<div style="background:#fff;display:grid;place-items:center">{k.svg(k.logos.get("simbolo") or k.principal, "preto" if k.neutro else "cor", "gr")}</div>'
            f'<div style="padding:72px 80px 84px 0;display:flex;flex-direction:column;justify-content:center"><h2>O desenho</h2>'
            f'<p class="lead" style="margin-top:28px">{e(m["conceito_logo"])}</p>{soma}</div></div>'
            f'<style>.gr{{max-width:{430 if "simbolo" in k.logos else 560}px;max-height:520px;width:{430 if "simbolo" in k.logos else 560}px;height:auto}}</style>', "", True)


def construcao(k):
    g = k.arquivo("grade")
    if not g:
        return None
    return (f'<div style="display:grid;grid-template-columns:1fr 760px;gap:88px;position:absolute;inset:0">'
            f'<div style="padding:72px 0 84px 80px;display:flex;flex-direction:column;justify-content:center"><h2>Como foi construído</h2>'
            f'<p class="lead" style="margin-top:28px">{e(k.m.get("construcao") or "Cada curva vem de um círculo ou reta exatos, medidos pelo mesmo módulo. As linhas mostram as formas que geraram o desenho.")}</p></div>'
            f'<div style="background:#fff;display:grid;place-items:center"><img src="{imagem_uri(g)}" style="max-width:640px;max-height:720px" alt="Desenho construtivo"></div></div>', "", True)


def percurso(k):
    """Como começou, as voltas e como terminou: o nome digitado ou o primeiro rascunho ao lado da logo pronta."""
    artes = []
    for p in ((k.m.get("historia") or {}).get("percurso") or [])[:5]:
        if p.get("texto"):
            tit = k.raiz / ((k.m["tipografia"].get("titulo") or {}).get("arquivo") or "-")
            arq = next((q for q in (k.raiz / (p.get("fonte") or "-"), tit) if q.is_file()), APOIO[700])
            artes.append((p, Marca({}).por(texto(p["texto"], arq, 100), "#111111")))
        elif p.get("arquivo") and (k.raiz / p["arquivo"]).is_file():
            artes.append((p, ler_svg(k.raiz / p["arquivo"], [])))
    n = len(artes)
    if n < 2:
        return None
    larg = (1440 - 64 * (n - 1)) / n * (.9 if n == 2 else 1)
    fatores = [min(larg / lg.largura, 330 / lg.altura) for _, lg in artes]
    alto, cel = max(f * lg.altura for f, (_, lg) in zip(fatores, artes)), []
    for i, (f, (p, lg)) in enumerate(zip(fatores, artes)):
        arte = k.svg(lg, cores={"*": "#111111" if i == n - 1 else "#8C8C88"}).replace("<svg ", f'<svg style="width:{f * lg.largura:.1f}px;height:{f * lg.altura:.1f}px" ', 1)
        padrao_ = "O nome digitado" if p.get("texto") else "Final" if i == n - 1 else "Volta"
        cel.append(f'<div><div style="height:{alto:.0f}px">{arte}</div><h3 style="margin-top:52px">{i + 1}. {e(p.get("titulo") or padrao_)}</h3>'
                   f'<p style="font-size:20px;line-height:1.4;margin-top:10px;max-width:32ch;color:var(--suave)">{e(p.get("nota"))}</p></div>')
    return (f'<h2 style="max-width:none">Como começou e como terminou</h2><div style="margin:auto 0;display:grid;grid-template-columns:repeat({n},1fr);gap:64px">{"".join(cel)}</div>'
            '<style>.branco{--papel:#fff}</style>', "branco", True)


def versoes_logo(k):
    itens = [q for q in FAMILIA if q in k.logos]
    n = len(itens)
    if n < 2:
        return None
    forma = lambda q: k.logos[q].largura / k.logos[q].altura  # noqa: E731
    if n == 4:  # o quadro largo do alto é da versão mais comprida
        itens = itens[:1] + sorted(itens[1:], key=forma, reverse=True)
    iguais = n > 5  # seis ou mais: todas do mesmo tamanho, em duas fileiras
    cel = []
    for i, q in enumerate(itens):
        vao = "" if iguais else "grid-row:span 2" if i == 0 and n > 2 else "grid-column:span 2" if i == 1 and n == 4 else ""
        alt = 58 if i == 0 and not iguais else 34 if forma(q) > 3.4 else 46 if forma(q) > 2 else 64
        cel.append(f'<div class="cel" style="{vao}"><div class="palco">{k.svg(q).replace("<svg ", f'<svg style="max-height:{alt}%" ', 1)}</div>'
                   f'<h3>{FAMILIA[q][0]}</h3><p class="leg" style="min-height:{24 if i == 0 and not iguais else 48}px">{FAMILIA[q][1]}</p></div>')
    colunas = f"repeat({(n + 1) // 2},1fr)" if iguais else "1fr 1fr" if n == 2 else "1.55fr 1fr" if n == 3 else "1.55fr 1fr 1fr"
    return (f'<h2>Versões da logo</h2><div class="corpo" style="grid-template-columns:{colunas};grid-template-rows:{"1fr" if n == 2 else "1fr 1fr"}">{"".join(cel)}</div>', "", True)


def fundos(k):
    caixas = [("cor", k.papel if k.versao_para(k.papel) == "cor" else "#FFFFFF", "Em cores", "Fundo claro. É a versão mais usada."),
              ("negativo", k.tinta, "Negativa", "Fundo escuro da marca."),
              ("preto", "#FFFFFF", "Preta", "Uma tinta só: carimbo, nota fiscal, gravação."),
              ("branco", "#000000", "Branca", "Uma tinta só sobre escuro, foto ou cor forte.")]
    cel = "".join(f'<div class="cel"><div class="palco" style="background:{f}">{k.svg("principal", v)}</div><h3>{t}</h3><p class="leg">{d}</p></div>' for v, f, t, d in caixas)
    return f'<h2>A logo em cada fundo</h2><div class="corpo g2" style="grid-template-rows:1fr 1fr">{cel}</div>', "", True


def espaco(k):
    from prova_de_fogo import medir
    p, s = k.principal, k.simbolo
    fr = float(k.m.get("area_protecao", {}).get("fracao_do_simbolo") or 0.5)
    gs = p.grupo("simbolo")
    ref = (gs.altura if gs.itens else p.altura) * fr
    w, h = p.largura + 2 * ref, p.altura + 2 * ref
    mini = s.ajustar(altura=ref)
    c = k.tinta
    quad = "".join(f'<rect x="{x:.2f}" y="{y:.2f}" width="{ref:.2f}" height="{ref:.2f}" fill="{c}" opacity=".16"/>' for x in (0, w - ref) for y in (0, h - ref)) if not k.tem_simbolo else "".join(f'<g transform="translate({x:.2f} {y:.2f})" opacity=".3">' + "".join(f'<path fill="{c}" d="{i["forma"].d()}"/>' for i in mini.itens) + "</g>"
                   for x in (max(0, (ref - mini.largura) / 2), w - mini.largura - max(0, (ref - mini.largura) / 2)) for y in (0, h - ref))
    dentro = p.ajustar(largura=p.largura, x=ref, y=ref)
    formas = "".join(f'<path fill="{dentro.hex(i["cor"])}" d="{i["forma"].d()}"/>' for i in dentro.itens)
    esp = w / 700
    des = (f'<svg viewBox="{-esp} {-esp} {w + 2 * esp:.2f} {h + 2 * esp:.2f}" style="max-width:78%;max-height:74%;width:78%">'
           f'<rect width="{w:.2f}" height="{h:.2f}" fill="none" stroke="{c}" stroke-opacity=".45" stroke-width="{esp:.2f}" stroke-dasharray="{esp * 5:.2f} {esp * 4:.2f}"/>'
           f'<rect x="{ref:.2f}" y="{ref:.2f}" width="{p.largura:.2f}" height="{p.altura:.2f}" fill="none" stroke="{c}" stroke-opacity=".28" stroke-width="{esp:.2f}"/>{quad}{formas}</svg>')
    linhas = []
    for nome, lg, tipo in (("Principal", p, "principal" if k.tem_simbolo else "nome"), ("Símbolo", s, "simbolo"))[:2 if k.tem_simbolo else 1]:
        md = medir(lg, tipo)["medidas"]
        t = md.get("sem_complemento") or md["tamanho_minimo"]
        px = max(t["tela_altura_px"], 20)
        extra = "sem o texto de apoio" if md.get("sem_complemento") else ""
        so = lg
        if md.get("sem_complemento"):
            from forja import Marca
            so = Marca(lg.cores, lg.nome)
            so.itens = [i for i in lg.itens if i["grupo"] != "complemento"]
        col = "190px 1fr" if px * so.largura / so.altura <= 190 else "1fr"  # nome comprido vai em cima do texto
        linhas.append(f'<div style="display:grid;grid-template-columns:{col};gap:{24 if col != "1fr" else 14}px;align-items:center;padding:22px 0;border-top:1px solid var(--linha)">'
                      f'<div style="height:{px}px">{k.svg(so).replace("<svg ", f"<svg style=height:{px}px;width:auto ", 1)}</div>'
                      f'<div><h3>{nome}</h3><p class="leg">{px} px de altura na tela, {str(t["impresso_altura_mm"]).replace(".", ",")} mm impresso {extra}</p></div></div>')
    txt = k.m.get("area_protecao", {}).get("texto") or (f"Deixe em volta da logo um espaço igual a {str(round(fr * 100))}% da altura {"do símbolo" if gs.itens else "da logo"}. Nada entra ali: nem texto, nem foto, nem borda.")
    return (f'<h2>Espaço livre e tamanho mínimo</h2><div class="corpo" style="grid-template-columns:1.45fr 1fr;gap:64px">'
            f'<div class="palco">{des}</div><div style="display:flex;flex-direction:column;justify-content:center"><p class="lead" style="margin-bottom:38px">{e(txt)}</p>'
            f'{"".join(linhas)}<p class="leg" style="margin-top:20px">{"Ao lado, cada logo" if len(linhas) > 1 else "Acima, a logo"} no menor tamanho permitido.</p></div></div>', "", True)


def nao_faca(k):
    from forja import Marca
    pr = k.svg("principal")
    usadas = {k.principal.hex(i["cor"]) for i in k.principal.itens}
    # fundo que apaga uma parte e deixa o resto à vista; em logo de uma cor só, um tom vizinho dela
    semelhante = next((h for h in k.cores.values() if h != k.papel and min(contraste(u, h) for u in usadas) < 1.9 and max(contraste(u, h) for u in usadas) > 1.15), None)
    if not semelhante:
        u = next(iter(usadas))
        alvo = "#FFFFFF" if contraste(u, "#FFFFFF") > 1.6 else "#000000"
        semelhante = next(h for h in (misturar(u, alvo, t / 50) for t in range(1, 51)) if contraste(u, h) >= 1.42)
    troca = {t: c for t, c in zip(k.principal.cores, ("#7A3FF2", "#12B5A5", "#E5B800"))}
    contorno = re.sub(r'fill="#[0-9A-F]{6}"', f'fill="none" stroke="{k.tinta}" stroke-width="{k.principal.altura / 50:.2f}"', pr)
    gs, resto = k.principal.grupo("simbolo"), Marca(k.principal.cores, "x")
    resto.itens = [i for i in k.principal.itens if i["grupo"] != "simbolo"]
    virada, erro = f'<span style="font-size:{46 if len(k.m["nome"]) < 12 else 30}px;line-height:1.15;text-align:center;padding:0 24px">{e(k.m["nome"])}</span>', "Digitar o nome em vez de usar o arquivo"
    if gs.itens and resto.itens:
        erro = "Mudar a ordem das partes"
        mm = Marca(k.principal.cores, "x")
        r0 = resto.mover(-resto.caixa[0], 0)
        mm.por(r0).por(gs.mover(r0.largura + k.principal.altura * .25 - gs.caixa[0], 0))
        virada = k.svg(mm)
    foto = ("background:repeating-linear-gradient(37deg,#c9b79c 0 14px,#7d8f69 14px 31px,#45586b 31px 43px,#d9d2c5 43px 60px)")
    itens = [(f'<div style="transform:scaleX(1.5) scaleY(.8);width:64%;height:62%">{pr}</div>', "", "Esticar ou achatar"),
             (f'<div style="transform:rotate(-14deg);width:82%;height:64%">{pr}</div>', "", "Girar"),
             (k.svg("principal", cores=troca), "", "Trocar as cores"),
             (f'<div style="filter:drop-shadow(7px 8px 5px #0008);width:82%;height:64%">{pr}</div>', "", "Pôr sombra ou efeito"),
             (contorno, "", "Deixar só o contorno"),
             (k.svg("principal"), f"background:{semelhante}", "Usar sem contraste"),
             (k.svg("principal"), foto, "Jogar sobre fundo confuso"),
             (virada, "", erro)]
    cel = "".join(f'<div class="cel"><div class="palco" style="{b}">{a}</div><p class="leg" style="color:var(--tinta)">{t}</p></div>' for a, b, t in itens)
    extra = "".join(f"<li>{e(x)}</li>" for x in k.m.get("nao_faca", []))
    return (f'<h2>O que não fazer</h2><div class="corpo g4" style="grid-template-rows:1fr 1fr;gap:26px">{cel}</div>'
            + (f'<ul class="leg" style="margin-top:14px;display:grid;grid-template-columns:repeat({len(k.m["nao_faca"])},1fr);gap:28px;list-style:none">{extra}</ul>' if extra else ""), "", True)


def cores(k):
    an = analisar(k.m["cores"])
    if not an:
        return None
    b = []
    for c in an:
        tx = "#FFFFFF" if c["contraste_branco"] >= c["contraste_preto"] * .6 else k.tinta
        pt = f'<br>{e(c["pantone"])}' if c.get("pantone") else ""
        nota = '<p style="margin-top:10px;font-size:16px;line-height:1.35">Fica mais apagada no papel comum: peça cor especial ou prova de cor.</p>' if c["couche"]["delta_e"] > 6 and not c.get("pantone") else ""
        b.append(f'<div style="flex:{max(c.get("proporcao") or 20, 17)} 1 0;min-width:0;background:{c["hex"]};color:{tx};padding:30px 26px;display:flex;flex-direction:column;justify-content:space-between;box-shadow:inset 0 0 0 1px #0000000d">'
                 f'<div><h3 style="font-size:30px;overflow-wrap:anywhere">{e(c.get("nome") or c["id"])}</h3><p style="font-size:18px;margin-top:6px">{e(c.get("uso"))}</p>{nota}</div>'
                 f'<p style="font-size:18px;line-height:1.55">{c["hex"]}<br>RGB {" ".join(map(str, c["rgb"]))}<br>CMYK {" ".join(map(str, c["couche"]["cmyk"]))}{pt}'
                 + (f'<br><span class="t" style="font-size:40px;line-height:1.5">{c["proporcao"]}%</span>' if c.get("proporcao") else "") + "</p></div>")
    return f'<h2>Cores</h2><p class="leg" style="margin-top:12px">A largura de cada faixa mostra quanto dela usar.</p><div style="flex:1;display:flex;margin-top:34px;min-height:0">{"".join(b)}</div>', "", True


def combinar(k):
    cs = {c["id"]: c for c in k.m["cores"]}
    if len(cs) < 2:
        return None
    ps = pares(k.m["cores"])
    bons, maus = [p for p in ps if p["contraste"] >= 3], [p for p in ps if p["contraste"] < 3][:3]
    frase = e(k.m.get("tagline") or k.m.get("brasa") or k.m["nome"])
    nome = lambda i: e(cs[i].get("nome") or i)  # noqa: E731

    def cel(f, t, p, ruim=False, tam=34):
        pe = "" if ruim else f'<span style="font-size:17px">{e(p["serve_para"][0].upper() + p["serve_para"][1:])}</span>'
        return (f'<div class="cel"><div style="flex:1;background:{cs[f]["hex"]};color:{cs[t]["hex"]};padding:26px;display:flex;flex-direction:column;justify-content:space-between;min-height:0;box-shadow:inset 0 0 0 1px #0000000d">'
                f'<span class="t" style="font-size:{24 if ruim else tam}px">{frase}</span>{pe}</div><p class="leg">{nome(t)} sobre {nome(f)}, contraste {str(p["contraste"]).replace(".", ",")}</p></div>')
    # primeiro cada par com a cor mais usada de fundo; depois os mesmos pares invertidos, até completar a grade
    peso = lambda i: cs[i].get("proporcao") or 0  # noqa: E731
    ida = [(*sorted(p["cores"], key=peso, reverse=True), p) for p in bons[:8]]
    limite = 4 if len(bons) == 2 else 6 if len(bons) in (1, 3) else 8
    todos = (ida + [(t, f, p) for f, t, p in ida])[:limite]
    col = 2 if len(todos) == 2 else 3 if len(todos) in (3, 5, 6) else 4
    cels = [cel(f, t, p, tam=34 if len(todos) <= col else 25) for f, t, p in todos]
    ruins = (f'<h3 style="margin-top:26px">Não escreva com estas</h3><div style="display:grid;grid-template-columns:repeat({max(2, len(maus))},1fr);gap:28px;height:150px;margin-top:12px">{"".join(cel(*p["cores"], p, True) for p in maus)}</div>' if maus else "")
    return f'<h2 style="max-width:none">Combinações que dão para ler</h2><div class="corpo" style="grid-template-columns:repeat({col},1fr);grid-auto-rows:1fr;margin-top:32px">{"".join(cels)}</div>{ruins}', "", True


def letras(k):
    t = k.m["tipografia"]
    if not (t.get("titulo") or {}).get("familia"):
        return None
    def bloco(papel, tam):
        f = t.get(papel) or {}
        if not f.get("familia"):
            return ""
        peso = getattr(k, f"peso_{papel}")
        return (f'<div style="border-top:2px solid var(--tinta);padding-top:22px;min-width:0"><div style="display:flex;justify-content:space-between;align-items:baseline"><h3>{e(f["familia"])}</h3>'
                f'<span class="leg">{e(f.get("uso"))}, peso {peso}</span></div>'
                f'<div style="font-family:\'Marca {papel}\';font-weight:{peso};margin-top:20px"><div style="font-size:{tam}px;line-height:.95;letter-spacing:-.02em">Aa</div>'
                f'<div style="font-size:31px;line-height:1.35;margin-top:26px;overflow-wrap:anywhere">ABCDEFGHIJKLMNOPQRSTUVWXYZ<br>abcdefghijklmnopqrstuvwxyz<br>áâãç éê í óôõ ú 0123456789 R$ %&amp;?!</div></div></div>')
    return f'<h2>Letras</h2><div class="corpo g2" style="gap:72px">{bloco("titulo", 250)}{bloco("texto", 250)}</div>', "", True


def hierarquia(k):
    m = k.m
    if not (m.get("tagline") or m.get("brasa")):
        return None
    titulo = m.get("tagline") or m["brasa"]
    linhas = [("Título", "4 vezes o texto, entrelinha 105%", f'<div class="t" style="font-size:{88 if len(titulo) < 34 else 66}px;max-width:{12 if len(titulo) < 17 else 20}ch">{e(titulo)}</div>'),
              ("Chamada", "1,4 vez o texto", f'<div style="font-size:31px;line-height:1.35;max-width:38ch">{e(m.get("frase_unica"))}</div>'),
              ("Texto", "tamanho base, entrelinha 150%", f'<div style="font-size:22px;max-width:58ch">{e(m.get("publico") or m.get("conceito_logo"))}</div>'),
              ("Destaque", "cor da marca, uma vez por peça", f'<div style="display:inline-block;background:var(--marca);color:var(--sobre);font-size:22px;padding:15px 28px">{e((m.get("voz") or {}).get("botao") or "Fale com a gente")}</div>')]
    corpo = "".join(f'<div style="display:grid;grid-template-columns:270px 1fr;gap:40px;align-items:center;border-top:1px solid var(--linha);padding:24px 0"><div><h3>{a}</h3><p class="leg">{b}</p></div><div>{c}</div></div>'
                    for a, b, c in linhas if c)
    return f'<h2>A ordem de leitura</h2><div style="margin-top:36px">{corpo}</div>', "", True


def padrao(k):
    p = k.arquivo("padrao")
    if not p:
        return None
    return (f'<div style="position:absolute;inset:0;background:url({imagem_uri(p)}) center/cover"></div>'
            f'<div style="position:absolute;left:0;bottom:0;background:var(--papel);padding:44px 64px 56px 80px;max-width:760px"><h2>Padrão gráfico</h2>'
            f'<p style="margin-top:16px;color:var(--tinta)">{e(k.m["elementos"].get("padrao_texto") or "Nasce das mesmas formas da logo. Use em fundos, embalagem e papelaria, sempre grande ou cortado, nunca atrás de texto corrido.")}</p></div>', "", False)


def voz(k):
    v = k.m.get("voz") or {}
    ex = (v.get("exemplos") or [])[:4]
    if not (v.get("somos") or ex):
        return None
    def lista(t, xs): return f'<div style="display:grid;grid-template-columns:auto 1fr;gap:36px;border-top:1px solid var(--linha);padding:18px 0 0;align-items:baseline"><h3 style="white-space:nowrap">{t}</h3><p style="font-size:25px;line-height:1.35">{e(", ".join(x[0].lower() + x[1:] if i else x for i, x in enumerate(xs)))}.</p></div>' if xs else ""
    tam = 40 if len(ex) <= 2 else 33 if len(ex) == 3 else 28
    par = any(x.get("antes") for x in ex)  # sem nenhum "antes", a tabela fica com uma coluna só
    col = "1fr 1.45fr" if par else "1fr"
    lin = "".join(f'<div style="border-top:1px solid var(--linha);display:grid;grid-template-columns:{col};gap:64px;align-items:center">' + (f'<p style="font-size:24px;line-height:1.4;color:var(--suave);text-decoration:line-through;text-decoration-thickness:1px">{e(x.get("antes"))}</p>' if par else "") + f'<p class="t" style="font-size:{tam}px;line-height:1.14">{e(x.get("depois"))}</p></div>' for x in ex)
    tabela = f'<div style="flex:1;margin-top:40px;display:grid;grid-template-rows:auto repeat({len(ex)},1fr)"><div style="display:grid;grid-template-columns:{col};gap:64px;padding-bottom:14px">{"<h3>Em vez disto</h3><h3>Diga isto</h3>" if par else "<h3>Falamos assim</h3>"}</div>{lin}</div>' if ex else '<div style="flex:1"></div>'
    return (f'<h2>Como a marca fala</h2>{tabela}<div style="display:grid;grid-template-columns:1fr 1fr;gap:64px;margin:10px 0 26px">{lista("Somos", v.get("somos"))}{lista("Não somos", v.get("nao_somos"))}</div>', "", True)


def aplicacoes(k):
    """Devolve várias páginas: imagens declaradas e as da pasta 06-apresentacao/aplicacoes."""
    arqs = [k.raiz / i for i in (k.m.get("elementos", {}).get("imagens") or []) if (k.raiz / i).exists()]
    if not arqs:
        pasta = k.raiz / "06-apresentacao" / "aplicacoes"
        arqs = sorted(p for p in pasta.glob("*") if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")) if pasta.exists() else []
    return [(f'<div style="position:absolute;inset:0;background:url({imagem_uri(a)}) center/cover"></div>', "", False) for a in arqs]


def arquivos(k):
    sl = k.m["slug"]
    l = [("Site, sistema, e-mail", "01-tela, pasta svg ou png"), ("Instagram, WhatsApp, apresentação", "01-tela, pasta png"), ("Documento simples", "01-tela, pasta jpg"),
         ("Cartão, panfleto, banner, fachada", "02-impressao, pasta pdf"), ("Bordado, recorte, carimbo, gravação", "02-impressao, pasta eps"),
         ("Foto de perfil e ícone de app", "03-icones"), ("Registro no INPI", "07-registro-inpi"), ("Designer que vai continuar o trabalho", "08-editavel")]
    lin = "".join(f'<div style="display:grid;grid-template-columns:1fr 1fr;border-top:1px solid var(--linha);padding:17px 0;font-size:23px"><span>{a}</span><span>{b}</span></div>' for a, b in l)
    return (f'<h2>Qual arquivo usar</h2><div style="margin-top:40px">{lin}</div><p class="leg" style="margin-top:26px">O nome do arquivo diz tudo: {sl}_principal_negativo_cmyk.pdf é a logo principal, para fundo escuro, pronta para impressão.</p>', "", True)


def fim(k):
    logo = k.svg("principal", k.versao_para(k.tinta), "fl")
    return (f'<style>.fl{{max-width:560px;max-height:260px;width:560px;height:auto}}</style><div style="flex:1;display:grid;place-items:center">{logo}</div>'
            f'<p style="position:absolute;left:80px;bottom:60px;color:var(--suave)">{e(k.m.get("contato"))}</p>', "escuro", False)


def capa_apresentacao(k):
    """Sem logo e sem cor: quem abre o arquivo não pode ver o final antes da história."""
    return (f'<p style="font-size:30px">{e(k.m["nome"])}</p><h1 style="font-size:168px;position:absolute;left:80px;bottom:150px;max-width:7ch">A nova marca</h1>'
            f'<div class="rod" style="font-size:18px"><span>{date.today().strftime("%m/%Y")}</span></div>', "", False)


def contexto(k):
    xs = ((k.m.get("historia") or {}).get("ouvimos") or [])[:3]
    if not xs:
        return None
    lin = "".join(f'<div class="t" style="font-size:{50 if len(xs) < 3 else 44}px;line-height:1.14;border-top:1px solid var(--linha);display:flex;align-items:center"><span style="max-width:30ch">{e(x)}</span></div>' for x in xs)
    return f'<h2 style="font-size:30px">O que ouvimos de vocês</h2><div style="flex:1;margin-top:40px;display:grid;grid-auto-rows:1fr">{lin}</div>', "", True


def mercado(k):
    h = k.m.get("historia") or {}
    if not (h.get("gasto") or h.get("vago")):
        return None
    def bloco(t, xs, d, est): return (f'<div style="padding:64px 72px 84px;display:flex;flex-direction:column;{est}"><h2 style="font-size:44px">{t}</h2><p style="font-size:20px;margin-top:12px;opacity:.78;max-width:38ch">{d}</p>'
                                      f'<div style="margin-top:auto">{"".join(f"<div class=t style='font-size:33px;line-height:1.16;padding:22px 0;border-top:1px solid color-mix(in srgb,currentColor 24%,transparent)'>{e(x)}</div>" for x in xs[:4])}</div></div>')
    bl = (bloco("O que já cansou", h.get("gasto") or [], "Quase todos do ramo usam. Por isso ninguém é lembrado por essas coisas.", "background:var(--papel);color:var(--tinta)")
          + bloco("O que está livre", h.get("vago") or [], "Ninguém ocupou ainda, e combina com vocês.", "background:var(--marca);color:var(--sobre)"))
    return f'<div style="position:absolute;inset:0;display:grid;grid-template-columns:1fr 1fr">{bl}</div>', "", False


def logo_preto(k):
    return f'<style>.lp{{max-width:900px;max-height:470px;width:900px;height:auto}}</style><div style="position:absolute;inset:0;background:#fff;display:grid;place-items:center">{k.svg("principal", "preto", "lp")}</div>', "", False


def logo_cor(k):
    f = k.papel if k.versao_para(k.papel) == "cor" else "#FFFFFF"
    return f'<div style="position:absolute;inset:0;background:{f};display:grid;place-items:center">{k.svg("principal", "cor", "lp")}</div>', "", False


def pequeno(k):
    s, cabe = k.simbolo, 1160
    r = s.largura / s.altura
    alturas = [260, 130, 64, 32, 16]
    if r * sum(alturas) > cabe:  # larga demais: mesma quantidade de degraus, com saltos menores
        for n in (5, 4, 3):
            a, b = 1.0, 2.1
            for _ in range(40):
                q = (a + b) / 2
                a, b = (q, b) if r * sum(16 * q ** i for i in range(n)) < cabe else (a, q)
            alturas = [round(16 * a ** i) for i in reversed(range(n))]
            if a >= 1.4:
                break
    it = "".join(f'<div style="display:flex;flex-direction:column;align-items:center;gap:26px;justify-content:flex-end">{k.svg(k.simbolo, "preto" if k.neutro else "cor").replace("<svg ", f"<svg style=height:{h}px;width:auto ", 1)}<span class="leg">{h} px</span></div>' for h in alturas)
    return f'<h2>Do outdoor ao ícone do navegador</h2><div style="flex:1;display:flex;justify-content:space-between;align-items:flex-end;padding:0 60px 70px">{it}</div>', "", True


def decisao(k):
    h = k.m.get("historia") or {}
    ps = h.get("perguntas") or [f'Ela passa a ideia de "{k.m.get("brasa") or "nossa marca"}"?', "Ela se separa dos concorrentes que você conhece?", "Ela funciona nos lugares onde você mais aparece?"]
    lin = "".join(f'<div class="t" style="font-size:46px;border-top:1px solid var(--linha);padding:34px 0">{e(x)}</div>' for x in ps[:3])
    return f'<h2 style="font-size:30px;font-weight:var(--peso-texto)">Para decidir hoje</h2><div style="margin-top:auto;margin-bottom:40px">{lin}</div>', "escuro", True


PAGINAS = {"capa": capa, "essencia": essencia, "conceito": conceito, "construcao": construcao, "versoes": versoes_logo, "fundos": fundos, "espaco": espaco,
           "nao-faca": nao_faca, "cores": cores, "combinar": combinar, "letras": letras, "hierarquia": hierarquia, "padrao": padrao, "voz": voz,
           "aplicacoes": aplicacoes, "arquivos": arquivos, "fim": fim}
APRESENTACAO = {"capa": capa_apresentacao, "contexto": contexto, "mercado": mercado, "essencia": essencia, "logo-preto": logo_preto, "conceito": conceito,
                "construcao": construcao, "percurso": percurso, "pequeno": pequeno, "logo-cor": logo_cor, "aplicacoes": aplicacoes, "decisao": decisao}
ROTEIROS = {"manual": (PAGINAS, "manual da marca"), "apresentacao": (APRESENTACAO, "apresentação da marca")}


def montar(caminho, pular=(), roteiro="manual"):
    k = Kit(caminho)
    if not k.principal:
        raise SystemExit("Sem logo principal: preencha 'logos' no marca.json.")
    paginas, k.rodape = ROTEIROS[roteiro]
    fontes = k.fontes()
    leg = k.marca if contraste(k.marca, k.papel) >= 3 else k.tinta
    raiz = (f":root{{--papel:{k.papel};--tinta:{k.tinta};--marca:{k.marca};--sobre:{k.sobre_marca};--claro:{k.papel};--marca-legivel:{leg};"
            f"--peso-titulo:{k.peso_titulo};--peso-texto:{k.peso_texto};--suave:color-mix(in srgb,{k.tinta} 66%,{k.papel});--linha:color-mix(in srgb,{k.tinta} 16%,{k.papel})}}")
    corpo, n, feitas, em_cor = [], 0, [], roteiro != "apresentacao"
    for nome, fn in paginas.items():
        if nome in pular:
            continue
        em_cor = em_cor or nome in ("logo-cor", "aplicacoes")  # na apresentação, a cor só aparece na hora dela
        k.neutro = not em_cor
        r = fn(k)
        for p in (r if isinstance(r, list) else [r] if r else []):
            n += 1
            feitas.append(nome)
            corpo.append(pagina(k, n, p[0], p[1] + (" neutro" if k.neutro else ""), *p[2:]))
    doc = (f'<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>{e(k.m["nome"])}: {k.rodape}</title>'
           f"<style>{fontes}\n{raiz}\n{CSS}</style><body>{''.join(corpo)}</body></html>")
    return k, doc, feitas


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("projeto", nargs="?", default=".")
    a.add_argument("--roteiro", choices=list(ROTEIROS), default="manual")
    a.add_argument("--pular", default="", help="nomes separados por vírgula: " + ", ".join(dict.fromkeys([*PAGINAS, *APRESENTACAO])))
    a.add_argument("--so-html", action="store_true")
    n = a.parse_args()
    k, doc, feitas = montar(n.projeto, [x.strip() for x in n.pular.split(",") if x.strip()], n.roteiro)
    pasta = k.raiz / "06-apresentacao"
    pasta.mkdir(exist_ok=True)
    alvo = pasta / f"{n.roteiro}.html"
    alvo.write_text(doc, encoding="utf-8")
    print(alvo)
    if not n.so_html:
        print(html_para_pdf(alvo, alvo.with_suffix(".pdf")))
    print(f"{len(feitas)} páginas: {', '.join(dict.fromkeys(feitas))}")
    faltam = [p for p in ROTEIROS[n.roteiro][0] if p not in feitas]
    if faltam:
        print("fora por falta de dados:", ", ".join(faltam))


if __name__ == "__main__":
    main()
