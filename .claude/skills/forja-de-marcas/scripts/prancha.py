#!/usr/bin/env python3
"""
prancha.py - pranchas de apresentação sem depender do Photoshop.

  python prancha.py rotas 03-criacao/rotas/rotas.json --saida rotas.png
  python prancha.py aplicacoes marca-prumo --cenas cartao,celular,fachada
  python prancha.py painel marca-prumo            painel da marca (grade de blocos)
  python prancha.py percurso marca-prumo          como começou e como terminou, em uma imagem

rotas.json: [{"nome": "Fio", "ideia": "frase curta", "simbolo": "a-simbolo.svg", "principal": "a.svg"}, ...]
Os caminhos são relativos ao próprio json. As rotas saem em preto, no mesmo tamanho óptico,
para a escolha ser pela ideia e não pela cor.

Cenas: cartao, celular, fachada, papelaria, sacola, posts, uniforme, caminhao.
Escolha só as que o cliente usa de verdade. Para foto realista, use os scripts do Photoshop.
"""
from __future__ import annotations

import argparse
import html as H
import json
import os
import re
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from PIL import Image  # noqa: E402
from forja import ler_svg  # noqa: E402
from manual import Kit  # noqa: E402
from pagina import fonte_css, html_para_png, imagem_uri  # noqa: E402
from paleta import analisar  # noqa: E402
from projeto import APOIO, contraste, misturar  # noqa: E402

e = lambda t: H.escape(str(t or ""))  # noqa: E731


def _limpo(svg, estilo=""):
    s = re.sub(r' (id|data-cor)="[^"]*"', "", svg)
    s = re.sub(r"<title>.*?</title>", "", s)
    return s.replace("<svg ", f'<svg style="display:block;{estilo}" ', 1)


def _tela(corpo, css, saida, w, h, escala=2):
    with tempfile.TemporaryDirectory() as d:
        arq = Path(d) / "p.html"
        arq.write_text(f'<!doctype html><html lang="pt-BR"><meta charset="utf-8"><style>*{{box-sizing:border-box;margin:0;padding:0}}svg{{overflow:visible}}'
                       f'body{{width:{w}px;height:{h}px;overflow:hidden}}{css}</style><body>{corpo}</body></html>', encoding="utf-8")
        return html_para_png(arq, saida, w, h, escala)


# --------------------------------------------------------------------------
# Rotas lado a lado
# --------------------------------------------------------------------------
def rotas(arquivo, saida):
    arquivo = Path(arquivo)
    lista = json.loads(arquivo.read_text(encoding="utf-8"))
    n = len(lista)
    col = []
    for i, r in enumerate(lista):
        sb = ler_svg(arquivo.parent / r["simbolo"], []) if r.get("simbolo") else None
        pr = ler_svg(arquivo.parent / r["principal"], []) if r.get("principal") else sb
        sb = sb or pr
        # mesmo tamanho óptico: iguala a área de tinta, não a altura
        k = (26000 / max(sb.silhueta().area, 1)) ** .5
        alt = min(sb.altura * k, 300)
        alt = min(alt, 330 * sb.altura / sb.largura)
        preto, branco = {"*": "#111111"}, {"*": "#FFFFFF"}
        mini = "".join(_limpo(sb.svg(cores=preto), f"height:{p}px;width:auto") for p in (56, 32, 20))
        col.append(f'<div class="c"><h2>{chr(65 + i)}. {e(re.sub(r"^[A-Z][.):-]+ +", "", r.get("nome") or ""))}</h2><p>{e(r.get("ideia"))}</p>'
                   f'<div class="a">{_limpo(sb.svg(cores=preto), f"height:{alt:.0f}px;width:auto")}</div>'
                   f'<div class="b">{_limpo(pr.svg(cores=preto), "max-width:78%;max-height:96px;width:78%")}</div>'
                   f'<div class="d"><div class="m">{mini}</div><div class="i">{_limpo(sb.svg(cores=branco), "max-width:58%;max-height:58%;width:58%")}</div></div></div>')
    css = (fonte_css("A", APOIO[400]) + fonte_css("A", APOIO[700], 700)
           + f"body{{font:400 21px/1.4 A;color:#111;background:#fff;padding:56px;display:grid;grid-template-columns:repeat({n},1fr);gap:40px}}"
           ".c{display:flex;flex-direction:column;min-width:0}h2{font-size:30px;line-height:1.15}p{margin-top:8px;min-height:90px;color:#555;max-width:30ch}"
           ".a{height:430px;display:grid;place-items:center;border-top:2px solid #111}.b{height:180px;display:grid;place-items:center;border-top:1px solid #ddd}"
           ".b svg{height:auto}.d{display:grid;grid-template-columns:1fr 150px;height:190px;border-top:1px solid #ddd;align-items:center}"
           ".m{display:flex;align-items:flex-end;gap:30px}.i{width:150px;height:150px;border-radius:34px;background:#111;display:grid;place-items:center}.i svg{height:auto}")
    return _tela("".join(col), css, saida, max(1000, 500 * n + 112), 1100)


# --------------------------------------------------------------------------
# Aplicações
# --------------------------------------------------------------------------
class Cena:
    W, H = 1600, 1000

    def __init__(self, caminho):
        self.k = k = Kit(caminho)
        self.m = k.m
        self.css = (k.fontes() + f'body{{font:{k.peso_texto} 20px/1.45 "Marca texto";color:{k.tinta};background:{k.papel};position:relative}}'
                    f'.t{{font-family:"Marca titulo";font-weight:{k.peso_titulo};line-height:1.04;letter-spacing:-.018em}}'
                    ".x{position:absolute}.s{box-shadow:0 2px 4px #00000014,0 34px 60px -24px #00000059}")
        self.papel_branco = "#FFFFFF"
        self.parede = self._mistura(k.papel, k.tinta, 0.07)
        self.chao = self._mistura(k.papel, k.tinta, 0.16)

    _mistura = staticmethod(misturar)

    def logo(self, fundo, area, larg, alt, qual="principal"):
        """A logo certa para o fundo, com o mesmo peso visual em qualquer proporção, dentro de larg por alt."""
        lg = self.k.logos.get(qual) or self.k.principal
        return self._medir(lg, self.k.versoes[self.k.versao_para(fundo)], area, larg, alt)

    def _medir(self, lg, cores, area, larg, alt):
        w, h = self.k.medida(lg, area, larg, alt)
        return _limpo(lg.svg(cores=cores), f"width:{w:.1f}px;height:{h:.1f}px;flex:none")

    def simbolo(self, cor, estilo):
        return _limpo(self.k.simbolo.svg(cores={"*": cor} if cor else {}), estilo)

    def _caber(self, lg, cor, larg, alt):
        """Logo de uma cor só, no maior tamanho que cabe em larg por alt."""
        f = min(larg / lg.largura, alt / lg.altura)
        return _limpo(lg.svg(cores={"*": cor}), f"width:{lg.largura * f:.1f}px;height:{lg.altura * f:.1f}px")

    def recorte(self, cor, alt, x, y, w, h, x_min=None):
        """Símbolo gigante cortado pela borda de um objeto de w por h."""
        alt, x, y = self.k.corte(alt, x, y, w, h, x_min)
        return f'<div class="x" style="left:{x:.1f}px;top:{y:.1f}px">{self.simbolo(cor, f"height:{alt:.1f}px;width:auto")}</div>'

    def tom(self, fundo):
        """Cor sólida e visível para o símbolo sobre esse fundo."""
        k = self.k
        ops = [c for c in (k.marca, k.tinta, k.papel, "#FFFFFF") if contraste(c, fundo) >= 2.4]
        return ops[0] if ops else k.sobre_marca

    def frase(self):
        return e(self.m.get("tagline") or self.m.get("brasa") or self.m["nome"])

    def padrao(self):
        p = self.k.arquivo("padrao")
        return f"background:url({imagem_uri(p)}) center/cover" if p else ""

    # cada cena devolve (html, cor de fundo)
    def cartao(self):
        k = self.k
        w, h = 800, 444
        tx = f'{e(self.m.get("contato")) or "seusite.com.br"}'
        frente = (f'<div class="x s" style="left:150px;top:130px;width:{w}px;height:{h}px;background:{k.tinta};overflow:hidden">'
                  + self.recorte(self.tom(k.tinta), 760, 340, -60, w, h) + "</div>")
        verso = (f'<div class="x s" style="left:650px;top:430px;width:{w}px;height:{h}px;background:{self.papel_branco};padding:48px 52px;display:flex;flex-direction:column;justify-content:space-between">'
                 f'{self.logo(self.papel_branco, 21900, 696, 170)}'
                 f'<div style="display:flex;justify-content:space-between;align-items:flex-end;font-size:21px;color:{k.tinta}"><div><div class="t" style="font-size:27px;letter-spacing:0;margin-bottom:5px">Nome Sobrenome</div>Função</div>'
                 f'<div style="text-align:right">(00) 00000-0000<br>{tx}</div></div></div>')
        # o fundo não pode ter a cor do recorte, senão a borda do cartão desaparece
        return frente + verso, self._mistura(k.papel, k.tinta, .14) if self.tom(k.tinta) == k.marca else k.marca

    def celular(self):
        k = self.k
        from cunhar import icone
        fundo, cores = icone(self.m)
        ic = _limpo(k.icone.svg(lado=100, margem=20, fundo=fundo, cores=cores, otico=True), "width:100%;height:100%")
        def fone(x, dentro, bg): return (f'<div class="x s" style="left:{x}px;top:90px;width:430px;height:1000px;border-radius:66px;background:#101010;padding:13px"><div style="position:relative;height:100%;border-radius:54px;overflow:hidden;background:{bg}">'
                                         f'{dentro}<div class="x" style="left:50%;top:16px;width:116px;height:32px;border-radius:20px;background:#101010;transform:translateX(-50%)"></div></div></div>')
        claro = self._mistura(k.papel, k.marca, .22)
        vazio = self._mistura(claro, k.tinta, .13)
        apps = "".join(f'<div><div style="width:78px;height:78px;border-radius:19px;overflow:hidden;background:{vazio}">{ic if i == 9 else ""}</div>'
                       f'<div style="font-size:14px;text-align:center;margin:7px -8px 0;height:19px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">{e(self.m["nome"]) if i == 9 else ""}</div></div>' for i in range(20))
        inicio = f'<div style="display:grid;grid-template-columns:repeat(4,78px);justify-content:space-between;row-gap:22px;padding:118px 27px">{apps}</div>'
        site = (f'<div style="padding:84px 32px 0;color:{k.tinta}">{self.logo(k.papel, 7100, 340, 110)}'
                f'<div class="t" style="font-size:54px;margin-top:74px">{self.frase()}</div><p style="font-size:20px;margin-top:22px">{e(self.m.get("frase_unica"))}</p>'
                f'<div style="display:inline-block;background:{k.marca};color:{k.sobre_marca};padding:17px 27px;font-size:20px;margin-top:34px">{e((self.m.get("voz") or {}).get("botao") or "Fale com a gente")}</div></div>')
        return fone(330, inicio, claro) + fone(840, site, k.papel), k.tinta if contraste(k.tinta, "#101010") > 1.25 else k.marca

    def fachada(self):
        k = self.k
        vidro = self._mistura(k.tinta, k.papel, .2)
        v2 = self._mistura(k.tinta, k.papel, .27)
        porta = "".join(f'<div style="background:{vidro};position:relative;overflow:hidden"><div class="x" style="left:-30%;top:-10%;width:60%;height:130%;background:{v2};transform:skewX(-18deg)"></div></div>' for _ in range(4))
        placa = (f'<div class="x" style="left:150px;top:150px;width:1130px;height:190px;background:{k.tinta};display:grid;place-items:center start;padding-left:70px;box-shadow:0 14px 0 #0000001f">{self.logo(k.tinta, 36900, 990, 140, "nome" if k.principal.largura < k.principal.altura else "principal")}</div>')
        marco = f'<div class="x" style="left:150px;top:354px;width:1130px;height:536px;background:{k.tinta};padding:14px;display:grid;grid-template-columns:1.5fr .9fr .9fr 1.5fr;gap:12px">{porta}</div>'
        puxa = f'<div class="x" style="left:706px;top:590px;width:9px;height:130px;background:{k.papel}"></div><div class="x" style="left:727px;top:590px;width:9px;height:130px;background:{k.papel}"></div>'
        cor = k.marca
        aba = (f'<div class="x" style="left:1280px;top:236px;width:70px;height:12px;background:{k.tinta}"></div><div class="x" style="left:1336px;top:150px;width:184px;height:184px;border-radius:50%;background:{cor};display:grid;place-items:center;box-shadow:0 14px 0 #0000001f">'
               f'{self._caber(k.icone, k.sobre_marca, 108, 92)}</div>')
        adesivo = f'<div class="x" style="left:226px;top:560px">{self._caber(k.icone, k.papel, 210, 120)}</div>'
        chao = f'<div class="x" style="left:0;top:890px;width:1600px;height:110px;background:{self.chao}"></div>'
        return placa + marco + puxa + adesivo + aba + chao, self.parede

    def papelaria(self):
        k = self.k
        linha = self._mistura("#FFFFFF", k.tinta, .13)
        txt = "".join(f'<div style="height:9px;width:{w}%;background:{linha};margin-top:{t}px"></div>' for w, t in ((34, 0), (92, 34), (96, 15), (88, 15), (94, 15), (52, 15), (95, 34), (90, 15), (93, 15), (38, 15)))
        carta = (f'<div class="x s" style="left:170px;top:90px;width:640px;height:960px;background:#fff;padding:62px 64px">{self.logo("#FFFFFF", 13500, 512, 140)}<div style="margin-top:88px">{txt}</div></div>')
        env = (f'<div class="x s" style="left:740px;top:210px;width:720px;height:350px;background:{k.tinta};overflow:hidden;padding:44px 48px">{self.logo(k.tinta, 14400, 600, 150)}'
               f'<div style="position:absolute;left:48px;bottom:42px;color:{k.papel};font-size:18px;opacity:.85">{e(self.m.get("contato"))}</div></div>')
        pasta = (f'<div class="x s" style="left:900px;top:610px;width:560px;height:315px;background:{k.papel};display:grid;place-items:center;overflow:hidden">{self.recorte(k.marca, 620, 150, -60, 560, 315)}</div>')
        return carta + env + pasta, self._mistura(k.papel, k.tinta, .12)

    def sacola(self):
        k = self.k
        def bolsa(x, y, w, h, bg, dentro, alca): return (f'<svg class="x" style="left:{x + w * .28}px;top:{y - 148}px" width="{w * .44}" height="160" viewBox="0 0 100 100" preserveAspectRatio="none"><path d="M6 100V46C6 10 94 10 94 46V100" fill="none" stroke="{alca}" stroke-width="10" vector-effect="non-scaling-stroke"/></svg>'
                                                         f'<div class="x s" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;background:{bg};overflow:hidden">{dentro}</div>')
        a = bolsa(230, 250, 540, 660, k.marca, self.recorte(self.tom(k.marca) if self.tom(k.marca) != k.marca else k.tinta, 830, 90, 120, 540, 660), k.tinta)
        b = bolsa(850, 330, 500, 580, self.papel_branco, f'<div style="height:100%;display:grid;place-items:center">{self.logo("#FFFFFF", 70000, 360, 320, "vertical" if "vertical" in k.logos else "principal")}</div>', k.tinta)
        return f'<div class="x" style="left:0;top:800px;width:1600px;height:200px;background:{self.chao}"></div>' + a + b, self.parede

    def posts(self):
        k = self.k
        w, h = 450, 562
        def caixa(i, bg, dentro): return f'<div class="x s" style="left:{85 + i * 490}px;top:{219 if i == 1 else 219}px;width:{w}px;height:{h}px;background:{bg};overflow:hidden">{dentro}</div>'
        sm = k.sobre_marca
        p1 = f'<div style="padding:42px;height:100%;display:flex;flex-direction:column;justify-content:space-between;color:{sm}"><div class="t" style="font-size:60px">{self.frase()}</div>{self._medir(k.principal, {"*": sm}, 7100, 366, 120)}</div>'
        p2 = self.recorte(self.tom(k.tinta), 760, 60, -70, w, h)
        ex = (self.m.get("voz") or {}).get("exemplos") or []
        fr = e(ex[0].get("depois")) if ex else e(self.m.get("frase_unica") or self.frase())
        p3 = f'<div style="padding:42px;height:100%;display:flex;flex-direction:column;justify-content:space-between;color:{k.tinta}">{self._medir(k.simbolo, {"*": k.marca if contraste(k.marca, k.papel) >= 2.4 else k.tinta}, 7400, 366, 130)}<div class="t" style="font-size:42px">{fr}</div></div>'
        return caixa(0, k.marca, p1) + caixa(1, k.tinta, p2) + caixa(2, k.papel, p3), self._mistura(k.papel, k.tinta, .16)

    def uniforme(self):
        k = self.k
        d = "M150 20 C175 46 245 46 270 20 L330 40 C362 52 378 74 388 104 L418 196 L344 224 L328 178 L332 440 C332 448 326 454 318 454 L102 454 C94 454 88 448 88 440 L92 178 L76 224 L2 196 L32 104 C42 74 58 52 90 40 Z"
        gola = "M150 20 C175 46 245 46 270 20 L258 17 C236 36 184 36 162 17 Z"
        def cam(x, bg, dentro, g): return (f'<div class="x" style="left:{x}px;top:140px;width:640px;height:730px"><svg viewBox="0 0 420 460" style="width:100%;height:100%;filter:drop-shadow(0 26px 30px #00000038)"><path d="{d}" fill="{bg}"/><path d="{gola}" fill="{g}"/></svg>{dentro}</div>')
        peito = f'<div class="x" style="left:352px;top:200px">{self.logo(k.tinta, 4100, 150, 90)}</div>'
        costas = f'<div class="x" style="left:0;right:0;top:215px;display:grid;place-items:center">{self._caber(k.simbolo, self.tom(k.tinta), 300, 250)}</div>'
        return cam(140, k.tinta, peito, self._mistura(k.tinta, "#FFFFFF", .16)) + cam(820, k.tinta, costas, self._mistura(k.tinta, "#FFFFFF", .16)), k.papel if contraste(k.papel, k.tinta) > 4 else "#E9E6E1"

    def caminhao(self):
        k = self.k
        roda = lambda x: f'<div class="x" style="left:{x}px;top:706px;width:150px;height:150px;border-radius:50%;background:#17181A;display:grid;place-items:center"><div style="width:72px;height:72px;border-radius:50%;background:#B9BCC0;box-shadow:inset 0 0 0 9px #8F9398"></div></div>'  # noqa: E731
        bau = f'<div class="x" style="left:110px;top:215px;width:980px;height:520px;background:{k.marca};overflow:hidden">{self.recorte(self.tom(k.marca) if self.tom(k.marca) != k.marca else k.tinta, 860, 560, -120, 980, 520, x_min=530)}<div class="x" style="left:56px;top:56px">{self._medir(k.principal, {"*": k.sobre_marca}, 40000, 440, 200)}</div><div class="x" style="left:56px;bottom:50px;color:{k.sobre_marca};font-size:30px">{e(self.m.get("contato"))}</div></div>'
        cab = (f'<svg class="x" style="left:1100px;top:330px" width="400" height="430" viewBox="0 0 400 430"><path d="M0 0H206C236 0 258 14 272 40L344 184L380 204C392 211 400 222 400 236V405H0Z" fill="{k.papel}"/>'
               f'<path d="M150 42H204C218 42 228 48 234 60L296 182H150Z" fill="{self._mistura(k.tinta, k.papel, .2)}"/><path d="M40 42H122V182H40Z" fill="{self._mistura(k.tinta, k.papel, .2)}"/><rect x="150" y="214" width="44" height="10" fill="{self._mistura(k.papel, k.tinta, .5)}"/><rect x="376" y="262" width="24" height="42" fill="#F5D67B"/></svg>')
        base = f'<div class="x" style="left:110px;top:735px;width:1390px;height:34px;background:#26282B"></div>'
        return f'<div class="x" style="left:0;top:846px;width:1600px;height:154px;background:{self.chao}"></div>' + bau + cab + base + roda(250) + roda(1240), self.parede

    def fazer(self, nome, saida):
        corpo, bg = getattr(self, nome)()
        return _tela(corpo, self.css + f"body{{background:{bg}}}", saida, self.W, self.H)


CENAS = ("cartao", "celular", "fachada", "papelaria", "sacola", "posts", "uniforme", "caminhao")


# --------------------------------------------------------------------------
# Painel da marca
# --------------------------------------------------------------------------
def _lateral_lisa(arq):
    """Cor das laterais da imagem quando elas são de uma cor só. Serve para estender o fundo sem emenda."""
    im = Image.open(arq).convert("RGB")
    im = im.resize((max(2, im.width // 8), max(2, im.height // 8)))
    col = [im.getpixel((x, y)) for x in (0, im.width - 1) for y in range(im.height)]
    if max(max(c[i] for c in col) - min(c[i] for c in col) for i in range(3)) > 6:
        return None
    return "#%02X%02X%02X" % col[0]


def painel(caminho, saida=None):
    c = Cena(caminho)
    k, m = c.k, c.m
    raio = (m.get("estilo") or {}).get("raio", 0)
    from cunhar import icone
    fi, ci = icone(m)
    an = analisar(m["cores"])
    tons = "".join(f'<div style="flex:{max(x.get("proporcao") or 20, 14)};background:{x["hex"]};color:{"#FFFFFF" if x["contraste_branco"] > x["contraste_preto"] * .6 else k.tinta};padding:22px;font-size:20px;display:flex;align-items:flex-end;box-shadow:inset 0 0 0 1px #0000000d">{x["hex"]}</div>' for x in an)
    imgs = [k.raiz / i for i in (m.get("elementos", {}).get("imagens") or []) if (k.raiz / i).exists()]
    ap = k.raiz / "06-apresentacao" / "aplicacoes"
    if not imgs and ap.exists():
        imgs = sorted(p for p in ap.glob("*.png"))
    def foto(i, alt, folgado=False):
        if len(imgs) <= i:
            return alt
        lisa = _lateral_lisa(imgs[i]) if folgado else None
        return f"background:{lisa} url({imagem_uri(imgs[i])}) center/contain no-repeat" if lisa else f"background:url({imagem_uri(imgs[i])}) center/cover"
    grade = k.arquivo("grade")
    fam = (m["tipografia"].get("titulo") or {}).get("familia", "")
    bloco = lambda area, estilo, dentro="": f'<div style="grid-area:{area};border-radius:{raio}px;overflow:hidden;position:relative;{estilo}">{dentro}</div>'  # noqa: E731
    centro = "display:grid;place-items:center;"
    papel2 = "#FFFFFF" if contraste(k.papel, "#FFFFFF") < 1.03 else c._mistura(k.papel, "#FFFFFF", .55)
    cor_recorte = c.tom(k.marca) if c.tom(k.marca) != k.marca else k.tinta
    troca = k.versoes[k.versao_para(k.destaque)] if k.destaque else {}
    vivo = k.destaque if k.destaque and min(contraste(k.principal.hex(i["cor"], troca), k.destaque) for i in k.principal.itens) >= 3 else None
    extras = [q for q in ("selo", "descricao", "linha") if q in k.logos]  # versões que ainda não apareceram entram nos quadros livres

    def livre(fundo, padrao_, larg):
        if not extras:
            return f"{centro}background:{fundo}", padrao_
        q = extras.pop(0)
        return f"{centro}background:{fundo}", c.logo(fundo, 120000 if q == "selo" else 46000, larg, 350, q)
    b = [bloco("a", f"{centro}background:{papel2}", c.logo(papel2, 88800, 700, 330)),
         bloco("b", f"background:{k.marca}", c.recorte(cor_recorte, 820, 110, -60, 962, 468)),
         bloco("c", f"background:{k.tinta};color:{k.papel};padding:44px;display:flex;align-items:flex-end", f'<div class="t" style="font-size:66px">{e(m.get("brasa") or c.frase())}</div>'),
         bloco("d", "display:flex", tons),
         bloco("e", f"background:{papel2};padding:36px 40px;display:flex;flex-direction:column;justify-content:space-between", f'<div class="t" style="font-size:230px;line-height:.8">Aa</div><div style="font-size:23px">{e(fam)}</div>') if fam
         else bloco("e", f"{centro}background:{k.marca}", c.logo(k.marca, 60000, 340, 340, "vertical")),
         bloco("f", *((foto(0, "", folgado=True), "") if imgs else livre(vivo or k.papel, c.simbolo(c.tom(vivo) if vivo else k.marca, "height:230px;width:auto;max-width:640px"), 640))),
         bloco("g", f"{centro}background:{c._mistura(k.papel, k.tinta, .1)}", f'<div style="width:210px;height:210px;border-radius:48px;overflow:hidden">{_limpo(k.icone.svg(lado=100, margem=20, fundo=fi, cores=ci, otico=True), "width:100%;height:100%")}</div>'),
         bloco("h", *((foto(1, c.padrao()), "") if len(imgs) > 1 or c.padrao() else livre("#FFFFFF", f'<img src="{imagem_uri(grade)}" style="max-width:78%;max-height:84%">' if grade else c.simbolo(k.tinta, "height:250px;width:auto;max-width:360px"), 370)))]
    css = c.css + (f"body{{background:{c._mistura(k.papel, k.tinta, .2)};padding:28px;display:grid;gap:20px;grid-template-columns:repeat(4,1fr);grid-template-rows:1fr 1fr 1fr;"
                   'grid-template-areas:"a a b b" "c e f f" "d d g h"}')
    saida = Path(saida) if saida else k.raiz / "06-apresentacao" / "painel.png"
    return _tela("".join(b), css, saida, 2000, 1500, 1.5)


def percurso(caminho, saida=None):
    """A página "como começou e como terminou" da apresentação, sozinha, em PNG. Lê historia.percurso do marca.json."""
    from manual import APRESENTACAO, montar
    k, doc, feitas = montar(caminho, [p for p in APRESENTACAO if p != "percurso"], "apresentacao")
    if not feitas:
        raise SystemExit("Faltam pelo menos dois passos em historia.percurso. Veja referencias/ficha-da-marca.md.")
    saida = Path(saida) if saida else k.raiz / "06-apresentacao" / "percurso.png"
    saida.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as d:
        arq = Path(d) / "p.html"
        arq.write_text(re.sub(r'<div class="rod">.*?</div>', "", doc), encoding="utf-8")
        return html_para_png(arq, saida, 1600, 897, 1.5)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("o_que", choices=["rotas", "aplicacoes", "painel", "percurso"])
    a.add_argument("alvo"); a.add_argument("--saida"); a.add_argument("--cenas", default="cartao,celular,fachada,posts")
    n = a.parse_args()
    if n.o_que == "rotas":
        print(rotas(n.alvo, n.saida or Path(n.alvo).with_suffix(".png")))
    elif n.o_que == "painel":
        print(painel(n.alvo, n.saida))
    elif n.o_que == "percurso":
        print(percurso(n.alvo, n.saida))
    else:
        c = Cena(n.alvo)
        pasta = Path(n.saida) if n.saida else c.k.raiz / "06-apresentacao" / "aplicacoes"
        nomes = [x.strip() for x in n.cenas.split(",")]
        for nome in nomes:
            if nome not in CENAS:
                print(f"cena desconhecida: {nome}. Use {', '.join(CENAS)}", file=sys.stderr)
        # cada cena abre um navegador: três por vez aproveitam a máquina sem afogar
        for x in nomes:  # a cena nova substitui a antiga, mesmo que o número tenha mudado: senão ela sai duas vezes no manual
            for velha in pasta.glob(f"[0-9][0-9]-{x}.png"):
                velha.unlink()
        with ThreadPoolExecutor(min(3, os.cpu_count() or 1)) as fila:
            for arq in fila.map(lambda p: c.fazer(p[1], pasta / f"{p[0] + 1:02d}-{p[1]}.png"), [(i, x) for i, x in enumerate(nomes) if x in CENAS]):
                print(arq)


if __name__ == "__main__":
    main()
