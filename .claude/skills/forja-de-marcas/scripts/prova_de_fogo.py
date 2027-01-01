#!/usr/bin/env python3
"""
prova_de_fogo.py - estressa a logo antes do cliente ver.

  python prova_de_fogo.py marca-prumo                         testa as logos do marca.json
  python prova_de_fogo.py rota-a.svg --tipo simbolo           testa um arquivo solto
  python prova_de_fogo.py rota-a.svg --comparar referencias/  alerta de semelhança
  python prova_de_fogo.py rota-a.svg --notas notas.json       junta as notas de quem julga

São 12 testes de 0 a 5. Seis o script mede; seis quem julga é o especialista 08-critica:
ideia, pertence, unica, memoria, leitura_errada e casamento. Quatro são eliminatórios:
vetor, uma_cor, unica e leitura_errada. Passa com 75 ou mais e nenhum eliminatório abaixo de 3.
"""
from __future__ import annotations

import argparse
import io
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont  # noqa: E402

from forja import Forma, Marca, _area_contorno, _comprimento, _tangente, ler_svg, renderizar, unir  # noqa: E402
from paleta import delta_e, hexa, rgb  # noqa: E402
from projeto import APOIO, carregar, contraste, fundo_escuro, versoes  # noqa: E402

PESOS = {"vetor": 1, "simples": 2, "pequena": 2, "uma_cor": 2, "fundos": 1, "daltonismo": 1,
         "ideia": 3, "pertence": 2, "unica": 3, "memoria": 3, "leitura_errada": 2, "casamento": 2}
ELIMINAM = ("vetor", "uma_cor", "unica", "leitura_errada")
JULGADOS = ("ideia", "pertence", "unica", "memoria", "leitura_errada", "casamento")
NOMES = {"vetor": "Vetor limpo", "simples": "Poucas partes", "pequena": "Funciona pequena", "uma_cor": "Funciona em uma cor",
         "fundos": "Claro e escuro", "daltonismo": "Olho daltônico", "ideia": "Ideia em 12 palavras", "pertence": "Pertence ao negócio",
         "unica": "Única no setor", "memoria": "Fica na memória", "leitura_errada": "Sem leitura errada", "casamento": "Símbolo e nome casam"}
DALTONISMO = {  # Machado, Oliveira e Fernandes (2009), severidade total
    "protanopia": ((.152286, 1.052583, -.204868), (.114503, .786281, .099216), (-.003882, -.048116, 1.051998)),
    "deuteranopia": ((.367322, .860646, -.227968), (.280085, .672501, .047413), (-.011820, .042940, .968881)),
    "tritanopia": ((1.255528, -.076749, -.178779), (-.078411, .930809, .147602), (.004733, .691367, .303900))}


# --------------------------------------------------------------------------
# Medidas de espessura
# --------------------------------------------------------------------------
def _dist(mascara, r):
    """Distância de cada pixel verdadeiro ao falso mais próximo, limitada a r."""
    r = int(math.ceil(r)) + 1
    g = np.where(mascara, np.float32(r), np.float32(0))
    for y in range(1, g.shape[0]):
        np.minimum(g[y], g[y - 1] + 1, out=g[y])
    for y in range(g.shape[0] - 2, -1, -1):
        np.minimum(g[y], g[y + 1] + 1, out=g[y])
    g2 = g * g
    d = g2.copy()
    for k in range(1, r + 1):
        k2 = np.float32(k * k)
        np.minimum(d[:, k:], g2[:, :-k] + k2, out=d[:, k:])
        np.minimum(d[:, :-k], g2[:, k:] + k2, out=d[:, :-k])
    return np.sqrt(d)


def _abrir(mascara, d, r):
    """Abertura morfológica: o que sobra depois de passar um disco de raio r por dentro."""
    nucleo = d > r
    return _dist(~nucleo, r + 1) <= r if nucleo.any() else nucleo


def _mascara(marca, alt, margem):
    """Silhueta em pixels com a altura pedida e respiro em volta."""
    larg = max(1, alt * marca.largura / marca.altura)
    u = marca.altura / alt  # unidades por pixel
    svg = marca.svg(margem=margem * u, cores={"*": "#000000"})
    im = Image.open(io.BytesIO(renderizar(svg, largura=round(larg + 2 * margem)))).convert("RGBA")
    return np.asarray(im.split()[3]) > 127, u


def _cantos(forma):
    """Ângulos internos dos cantos vivos: (da tinta, do vão)."""
    tinta, vao = [], []
    maior = max((abs(_area_contorno(c)), _area_contorno(c)) for c in forma.contornos)[1]
    for ini, segs in forma.contornos:
        p = [ini] + [s[-1] for s in segs[:-1]]
        for i in range(len(segs)):
            a, b = _tangente(p[i - 1], segs[i - 1], True), _tangente(p[i], segs[i], False)
            cruz = a[0] * b[1] - a[1] * b[0]
            giro = math.acos(max(-1, min(1, a[0] * b[0] + a[1] * b[1])))
            if giro > 0.14:
                (tinta if cruz * maior > 0 else vao).append(max(math.pi - giro, 0.06))
    return tinta, vao


def _menor_faixa(mascara, u, cantos, teto):
    """Menor espessura (em pixels) que some quando se passa um disco por dentro."""
    area = mascara.sum()
    borda = np.logical_xor(mascara, _dist(mascara, 2) > 1).sum()
    d = _dist(mascara, teto / 2 + 2)
    diam = 2.0
    while diam <= teto:
        r = diam / 2
        sobra = _abrir(mascara, d, r)
        perdido = np.logical_and(mascara, ~sobra).sum()
        perdoa = sum(r * r * (1 / math.tan(t / 2) - (math.pi - t) / 2) for t in cantos)
        if perdido > perdoa * 1.35 + 0.006 * area + 0.12 * borda:
            return diam
        diam += 0.5 if diam < 12 else 1
    return float(teto)


def espessuras(marca, forma):
    """Menor traço e menor vão, como fração da altura da marca."""
    alt = int(min(420, 1700 * marca.altura / marca.largura)) if marca.largura > marca.altura * 4 else 420
    teto = alt * 0.2
    margem = math.ceil(teto) + 4  # fundo em volta largo: fora da marca não existe aperto
    m, u = _mascara(marca, alt, margem)
    tinta, vao = _cantos(forma)
    t = _menor_faixa(m, u, tinta, teto)
    v = _menor_faixa(~m, u, vao, teto)
    sinal = max((abs(_area_contorno(c)), _area_contorno(c)) for c in forma.contornos)[1]
    for c in forma.contornos:  # pontos e furinhos isolados
        cx = Forma([c]).caixa
        menor = min(cx[2] - cx[0], cx[3] - cx[1]) / u
        if _area_contorno(c) * sinal > 0:
            t = min(t, menor)
        else:
            v = min(v, menor)
    return t / alt, v / alt, m, alt, margem


# --------------------------------------------------------------------------
# Medição completa
# --------------------------------------------------------------------------
def _perimetro(f):
    t = 0
    for ini, segs in f.contornos:
        at = ini
        for s in segs:
            t += _comprimento(at, s, 12)
            at = s[-1]
    return t


def _iou(a, b):
    return float(np.logical_and(a, b).sum() / max(1, np.logical_or(a, b).sum()))


def _some_pequeno(marca, px):
    """Quanto da forma sobrevive quando a marca tem `px` de altura (0 a 1)."""
    grande = renderizar(marca.svg(cores={"*": "#000000"}), largura=max(8, round(8 * px * marca.largura / marca.altura)))
    g = Image.open(io.BytesIO(grande)).convert("RGBA").split()[3]
    w, h = max(1, round(g.width / 8)), max(1, round(g.height / 8))
    mini = g.resize((w, h), Image.BOX)
    volta = np.asarray(mini.resize(g.size, Image.BICUBIC)) > 127
    return _iou(volta, np.asarray(g) > 127)


def _simular(h, m):
    lin = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in (c / 255 for c in rgb(h))]
    s = [sum(k * v for k, v in zip(l, lin)) for l in m]
    return hexa([255 * (12.92 * v if v <= .0031308 else 1.055 * v ** (1 / 2.4) - .055) for v in (max(0, min(1, x)) for x in s)])


def medir(marca, tipo="simbolo", avisos=(), claro="#FFFFFF", escuro=None, negativo=None):
    """Roda os seis testes medidos. Devolve dicionário com medidas, notas e recados."""
    notas, rec, med = {}, [], {}
    forma = marca.silhueta()
    cores = list(dict.fromkeys(marca.hex(i["cor"]) for i in marca.itens))
    nos, conts = sum(i["forma"].nos for i in marca.itens), sum(len(i["forma"].contornos) for i in marca.itens)
    med.update(nos=nos, contornos=conts, cores=cores, proporcao=round(marca.largura / marca.altura, 2))

    # 1. vetor limpo
    n = 5
    graves = [a for a in avisos if "imagem" in a or "<text>" in a or "máscara" in a or "<use>" in a]
    if graves:
        n = 0
    leves = [a for a in avisos if a not in graves]
    n -= min(2, len(leves))
    limite = 60 if tipo == "simbolo" else 34 * max(conts, 1)
    if nos > limite * 2:
        n -= 2
        rec.append(f"{nos} nós é muito: redesenhe com formas geométricas ou passe .suavizar()")
    elif nos > limite:
        n -= 1
        rec.append(f"{nos} nós: dá para simplificar")
    # compara com a própria peça: o pingo do "i" de um texto pequeno não é sujeira
    lixo = [c for i in marca.itens for c in i["forma"].contornos if abs(_area_contorno(c)) < i["forma"].area * 0.0004]
    if lixo:
        n -= 1
        rec.append(f"{len(lixo)} fragmento(s) minúsculo(s) esquecido(s) no desenho")
    notas["vetor"] = max(0, n)
    rec += list(avisos)

    # 2. poucas partes (complexidade = perímetro² / 4π·área; círculo vale 1)
    comp = _perimetro(forma) ** 2 / (4 * math.pi * max(forma.area, 1e-9))
    med["complexidade"] = round(comp, 1)
    if tipo == "simbolo":
        notas["simples"] = 5 if comp <= 9 else 4 if comp <= 15 else 3 if comp <= 24 else 2 if comp <= 40 else 1
        if comp > 24:
            rec.append(f"complexidade {comp:.0f}: tire uma parte e veja se a ideia continua de pé")
        pecas = sum(1 for c in forma.contornos if _area_contorno(c) * (1 if forma.area else 1) != 0)
        med["pecas"] = pecas
        if pecas > 9:
            notas["simples"] = max(1, notas["simples"] - 1)
            rec.append(f"{pecas} contornos soltos: difícil de lembrar e de bordar")
    if len(cores) > 3:
        rec.append(f"{len(cores)} cores na logo: mais de 3 encarece impressão e atrapalha a memória")

    # 3. funciona pequena
    traco, vao, mascara, alt, margem = espessuras(marca, forma)
    fino = min(traco, vao)
    med["traco_min_pct"], med["vao_min_pct"] = round(traco * 100, 1), round(vao * 100, 1)
    px = max(16, math.ceil(1 / max(fino, 1e-3)))  # parte mais fina com 1 pixel
    mm = max(5, math.ceil(0.2 / max(fino, 1e-3) * 2) / 2)  # 0,2 mm impresso
    bordado = math.ceil(1.3 / max(fino, 1e-3))  # 1,3 mm: menos que isso o ponto de bordado não fecha
    med["tamanho_minimo"] = {"tela_altura_px": px, "impresso_altura_mm": mm, "bordado_altura_mm": bordado,
                             "tela_largura_px": math.ceil(px * marca.largura / marca.altura),
                             "impresso_largura_mm": math.ceil(mm * marca.largura / marca.altura * 2) / 2}
    med["sobrevive"] = {f"{p}px": round(_some_pequeno(marca, p), 2) for p in (16, 24, 32, 48)}
    alvo = 24 if tipo == "simbolo" else 32
    s = med["sobrevive"][f"{alvo}px"]
    notas["pequena"] = 5 if px <= alvo and s > .86 else 4 if px <= alvo * 1.4 and s > .8 else 3 if px <= alvo * 2 and s > .72 else 2 if px <= alvo * 3 else 1
    base = marca.grupo("simbolo").itens + marca.grupo("nome").itens
    if tipo != "simbolo" and base and len(base) < len(marca.itens):  # sem o texto de apoio, desce até quanto?
        so = Marca(marca.cores, marca.nome)
        so.itens = base
        t2, v2, *_ = espessuras(so, so.silhueta())
        px2 = max(16, math.ceil(1 / max(min(t2, v2), 1e-3)))
        med["sem_complemento"] = {"tela_altura_px": px2, "impresso_altura_mm": max(5, math.ceil(0.4 / max(min(t2, v2), 1e-3)) / 2)}
        rec.append(f"abaixo de {px} px de altura use sem o texto de apoio (essa versão aguenta até {px2} px)")
        if px2 <= alvo * 1.4:
            notas["pequena"] = max(notas["pequena"], 4)
    if notas["pequena"] < 4:
        onde = "o vão mais apertado" if vao < traco else "o traço mais fino"
        rec.append(f"{onde} tem {fino * 100:.1f}% da altura: some abaixo de {px} px. Engrosse/abra ou crie versão simplificada para uso pequeno")

    # 4. uma cor só
    soma = sum(_perimetro(i["forma"]) for i in marca.itens)
    funde = 1 - _perimetro(forma) / max(soma, 1e-9)
    med["bordas_que_somem_em_mono"] = round(funde * 100, 1)
    notas["uma_cor"] = 5 if funde < .04 else 4 if funde < .1 else 3 if funde < .2 else 1
    if funde >= .1:
        rec.append(f"em uma cor, {funde * 100:.0f}% das bordas somem porque as partes encostam: abra uma folga com por_cima() ou desenhe versão mono própria")

    # 5. fundos
    escuro = escuro or "#111111"
    neg = negativo if negativo is not None else {h: "#FFFFFF" for h in cores if contraste(h, escuro) < 3}
    pior_claro = min(contraste(h, claro) for h in cores)
    hneg = [neg.get(h, neg.get("*", h)) for h in cores]
    pior_escuro = min(contraste(h, escuro) for h in hneg)
    med["contraste"] = {"no_claro": round(pior_claro, 2), "no_escuro": round(pior_escuro, 2)}
    pior = min(pior_claro, pior_escuro)
    notas["fundos"] = 5 if pior >= 4.5 else 4 if pior >= 3 else 3 if pior >= 2.3 else 2 if pior >= 1.6 else 0
    if pior < 3:
        rec.append(f"uma cor tem contraste {pior:.1f}:1 no fundo {'claro' if pior_claro <= pior_escuro else 'escuro'}: defina versão própria para esse fundo")

    # 6. daltonismo
    notas["daltonismo"] = 5
    for a in range(len(cores)):
        for b in range(a + 1, len(cores)):
            normal = delta_e(cores[a], cores[b])
            for nome, mat in DALTONISMO.items():
                d = delta_e(_simular(cores[a], mat), _simular(cores[b], mat))
                if normal > 15 and d < 10:
                    notas["daltonismo"] = min(notas["daltonismo"], 2 if nome != "tritanopia" else 3)
                    rec.append(f"{cores[a]} e {cores[b]} ficam quase iguais para quem tem {nome}: separe também pelo claro/escuro")

    # extras que ajudam a decidir
    cx, cy = forma.centroide
    bx, by = forma.centro
    med["massa_desvio_pct"] = [round((cx - bx) / marca.largura * 100, 1), round((cy - by) / marca.altura * 100, 1)]
    if tipo == "simbolo" and not 0.5 <= med["proporcao"] <= 2:
        rec.append(f"proporção {med['proporcao']}:1: vai ficar pequena dentro de avatar e ícone de app")
    if tipo != "simbolo" and med["proporcao"] > 7:
        rec.append(f"assinatura {med['proporcao']}:1, muito comprida: prepare versão vertical ou em duas linhas")
    return {"tipo": tipo, "medidas": med, "notas": notas, "recados": list(dict.fromkeys(rec)), "_mascara": mascara, "_alt": alt, "_margem": margem}


def veredito(notas):
    """Junta medidos e julgados. Sem as notas de julgamento, o resultado é parcial."""
    usados = {k: v for k, v in notas.items() if k in PESOS and v is not None}
    total = sum(PESOS[k] for k in usados)
    nota = round(100 * sum(PESOS[k] * usados[k] for k in usados) / (5 * total)) if total else 0
    caiu = [NOMES[k] for k in ELIMINAM if k in usados and usados[k] < 3]
    faltam = [NOMES[k] for k in PESOS if k not in usados and k in JULGADOS]
    if caiu:
        v = "VOLTA PARA A JUNÇÃO: " + ", ".join(caiu)
    elif faltam:
        v = "PARCIAL: faltam as notas de quem julga"
    else:
        v = "APROVADA" if nota >= 75 else "REFINAR: some pontos antes de mostrar"
    return {"nota": nota, "veredito": v, "parcial": bool(faltam)}


# --------------------------------------------------------------------------
# Semelhança
# --------------------------------------------------------------------------
def _silhueta_de(arq, lado=128):
    """Silhueta quadrada normalizada de SVG, PNG ou JPG."""
    arq = Path(arq)
    if arq.suffix.lower() == ".svg":
        a = Image.open(io.BytesIO(renderizar(arq, largura=512))).convert("RGBA")
        m = np.asarray(a.split()[3]) > 127
        if m.mean() > 0.97:
            m = None
    else:
        a = Image.open(arq).convert("RGBA")
        a.thumbnail((700, 700))
        alfa = np.asarray(a.split()[3])
        m = alfa > 127 if (alfa < 128).mean() > 0.03 else None
    if m is None:  # fundo opaco: é fundo o que tem a cor da borda
        px = np.asarray(a.convert("RGB")).astype(int)
        borda = np.concatenate([px[0], px[-1], px[:, 0], px[:, -1]])
        m = np.abs(px - np.median(borda, axis=0)).sum(axis=2) > 90
    ys, xs = np.where(m)
    if len(xs) < 20:
        return None
    im = Image.fromarray((m[ys.min():ys.max() + 1, xs.min():xs.max() + 1] * 255).astype("uint8"))
    k = (lado - 8) / max(im.size)
    im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
    tela = Image.new("L", (lado, lado))
    tela.paste(im, ((lado - im.width) // 2, (lado - im.height) // 2))
    return tela


def comparar(arquivo, pasta):
    """Compara silhuetas (inclusive espelhada). Alerta, não substitui busca de marca."""
    alvo = _silhueta_de(arquivo)
    a = np.asarray(alvo) > 127
    res = []
    exts = (".svg", ".png", ".jpg", ".jpeg", ".webp")
    for f in sorted(p for p in Path(pasta).rglob("*") if p.suffix.lower() in exts and p.resolve() != Path(arquivo).resolve()):
        try:
            s = _silhueta_de(f)
        except Exception as e:  # noqa: BLE001
            print(f"pulada {f.name}: {e}", file=sys.stderr)
            continue
        if s is None:
            continue
        melhor = 0
        for v in (s, s.transpose(Image.FLIP_LEFT_RIGHT)):
            for dx in (-4, 0, 4):
                for dy in (-4, 0, 4):
                    melhor = max(melhor, _iou(a, np.asarray(ImageChops.offset(v, dx, dy)) > 127))
        res.append((round(melhor, 2), str(f)))
    return sorted(res, reverse=True)


# --------------------------------------------------------------------------
# Folha visual
# --------------------------------------------------------------------------
def _fonte(t, forte=False):
    return ImageFont.truetype(str(APOIO[700 if forte else 400]), t)


def _png(marca, caixa, cores=None, fundo=None, encher=0.8):
    """Marca dentro de uma caixa (w, h), centralizada."""
    w, h = caixa
    k = min(w * encher / marca.largura, h * encher / marca.altura)
    im = Image.open(io.BytesIO(renderizar(marca.svg(cores=cores), largura=max(1, round(marca.largura * k))))).convert("RGBA")
    t = Image.new("RGBA", (w, h), fundo or (255, 255, 255, 255))
    t.alpha_composite(im, ((w - im.width) // 2, (h - im.height) // 2))
    return t.convert("RGB")


def folha(marca, r, saida, escuro="#111111", negativo=None, titulo=""):
    W, H = 1600, 1480
    im = Image.new("RGB", (W, H), "#FFFFFF")
    d = ImageDraw.Draw(im)
    d.text((40, 28), f"Prova de Fogo  {titulo}", font=_fonte(30, True), fill="#14110F")
    v = veredito(r["notas"])
    d.text((40, 68), f"{v['nota']}/100 {'(parcial)' if v['parcial'] else ''}  {v['veredito']}"[:150], font=_fonte(18), fill="#6b6560")

    def quadro(x, y, w, h, rot, conteudo):
        im.paste(conteudo.resize((w, h)) if conteudo.size != (w, h) else conteudo, (x, y))
        d.rectangle([x, y, x + w - 1, y + h - 1], outline="#DDD8D2")
        d.text((x, y + h + 6), rot, font=_fonte(15), fill="#6b6560")

    quadro(40, 110, 480, 360, "em cor", _png(marca, (480, 360)))
    quadro(540, 110, 320, 170, "uma cor", _png(marca, (320, 170), {"*": "#000000"}))
    quadro(540, 310, 320, 160, "negativo de uma cor", _png(marca, (320, 160), {"*": "#FFFFFF"}, "#000000"))
    quadro(880, 110, 320, 170, "no fundo escuro da marca", _png(marca, (320, 170), negativo or {}, escuro))
    cinza = _png(marca, (320, 160)).convert("L").convert("RGB")
    quadro(880, 310, 320, 160, "tons de cinza", cinza)
    borr = _png(marca, (340, 170), {"*": "#000000"}).filter(ImageFilter.GaussianBlur(9))
    quadro(1220, 110, 340, 170, "olho semicerrado", borr)
    vira = _png(marca, (340, 160), {"*": "#000000"}).rotate(180)
    quadro(1220, 310, 340, 160, "de cabeça para baixo: lê outra coisa?", vira)

    # tamanhos reais e ampliação em pixels
    y = 520
    d.text((40, y), "Tamanho real (pixels de altura) e a mesma imagem ampliada", font=_fonte(18, True), fill="#14110F")
    x = 40
    for p in (64, 48, 32, 24, 16):
        larg = max(1, round(p * marca.largura / marca.altura))
        mini = Image.open(io.BytesIO(renderizar(marca.svg(), largura=larg))).convert("RGBA")
        b = Image.new("RGBA", mini.size, "#FFFFFF")
        b.alpha_composite(mini)
        if x + larg > W - 40:
            break
        im.paste(b.convert("RGB"), (x, y + 40 + 64 - mini.height))
        z = min(150 / mini.height, 270 / mini.width)
        zoom = b.convert("RGB").resize((max(1, round(mini.width * z)), max(1, round(mini.height * z))), Image.NEAREST)
        im.paste(zoom, (x, y + 130))
        d.text((x, y + 290), f"{p} px", font=_fonte(15), fill="#6b6560")
        x += max(larg, zoom.width, 150) + 34

    # partes finas
    y = 850
    alt, m = r["_alt"], r["_mascara"]
    alvo = alt / (24 if r["tipo"] == "simbolo" else 32)
    fino_t = np.logical_and(m, ~_abrir(m, _dist(m, alvo / 2 + 2), alvo / 2))
    nm = ~m
    fino_v = np.logical_and(nm, ~_abrir(nm, _dist(nm, alvo / 2 + 2), alvo / 2))
    px = np.full((*m.shape, 3), 255, "uint8")
    px[m] = (205, 200, 194)
    px[fino_t] = (230, 60, 20)
    px[fino_v] = (30, 90, 230)
    sobra = max(0, r["_margem"] - 12)
    mapa = Image.fromarray(px).crop((sobra, sobra, px.shape[1] - sobra, px.shape[0] - sobra))
    mapa.thumbnail((620, 260))
    t = Image.new("RGB", (640, 280), "#FFFFFF")
    t.paste(mapa, ((640 - mapa.width) // 2, (280 - mapa.height) // 2))
    quadro(40, y, 640, 280, f"some a {24 if r['tipo'] == 'simbolo' else 32} px: vermelho = traço fino, azul = vão apertado", t)

    # ícones e daltonismo
    for i, (nome, raio) in enumerate((("avatar redondo", 99), ("ícone de app", 44))):
        f = _png(marca, (200, 200), {"*": "#FFFFFF"} if len(r["medidas"]["cores"]) == 1 else negativo or {}, escuro, 0.58)
        mas = Image.new("L", (800, 800))
        ImageDraw.Draw(mas).rounded_rectangle([0, 0, 799, 799], raio * 4, fill=255)
        t = Image.new("RGB", (200, 200), "#FFFFFF")
        t.paste(f, (0, 0), mas.resize((200, 200), Image.LANCZOS))
        quadro(710 + i * 220, y, 200, 200, nome, t)
    if len(r["medidas"]["cores"]) > 1:
        for i, (nome, mat) in enumerate(DALTONISMO.items()):
            troca = {t_: _simular(h, mat) for t_, h in marca.cores.items()}
            troca.update({h: _simular(h, mat) for h in r["medidas"]["cores"]})
            mm = Marca({**marca.cores, **troca}, marca.nome)
            mm.itens = [{**i_, "cor": troca.get(i_["cor"], i_["cor"])} for i_ in marca.itens]
            quadro(1160 + (i % 2) * 205, y + (i // 2) * 145, 195, 112, nome, _png(mm, (195, 112)))

    # placar
    y = 1190
    d.text((40, y), "Placar", font=_fonte(20, True), fill="#14110F")
    for i, k in enumerate(PESOS):
        cx, cy = 40 + (i % 3) * 300, y + 38 + (i // 3) * 30
        n = r["notas"].get(k)
        cor = "#8a8580" if n is None else "#B3261E" if n < 3 else "#14110F"
        txt = f"{n}/5" if n is not None else "julgar" if k in JULGADOS else "não se aplica"
        d.text((cx, cy), f"{NOMES[k]}: {txt}{' *' if k in ELIMINAM else ''}", font=_fonte(16), fill=cor)
    d.text((40, y + 166), "* eliminatório", font=_fonte(14), fill="#6b6560")
    md = r["medidas"]
    tm = md["tamanho_minimo"]
    linhas = [f"{md['nos']} nós, {md['contornos']} contornos, complexidade {md['complexidade']}, proporção {md['proporcao']}:1",
              f"traço mais fino {md['traco_min_pct']}% e vão mais apertado {md['vao_min_pct']}% da altura",
              f"altura mínima: {tm['tela_altura_px']} px na tela, {tm['impresso_altura_mm']} mm impresso, {tm['bordado_altura_mm']} mm bordado",
              f"contraste: {md['contraste']['no_claro']}:1 no claro, {md['contraste']['no_escuro']}:1 no escuro"] + r["recados"]
    yy = y
    for l in linhas:
        palavras, at = l.split(), ""
        for p in palavras + [None]:
            if p is None or d.textlength(at + " " + p, font=_fonte(15)) > 590:
                d.text((960, yy), at, font=_fonte(15), fill="#14110F" if linhas.index(l) < 4 else "#B3261E")
                yy += 21
                at = p or ""
            else:
                at = (at + " " + p).strip()
        yy += 4
        if yy > H - 30:
            break
    Path(saida).parent.mkdir(parents=True, exist_ok=True)
    im.save(saida)
    return str(saida)


def testar(arquivo, tipo, saida, m=None, notas=None, ref=None):
    avisos = []
    marca = ler_svg(arquivo, avisos)
    escuro, neg = "#111111", None
    if m:
        escuro = fundo_escuro(m)
        neg = versoes(m)["negativo"]
    r = medir(marca, tipo, avisos, escuro=escuro,
              negativo=None if neg is None else {**{marca.hex(k): v for k, v in neg.items() if k in marca.cores}, **neg})
    if notas:
        r["notas"].update({k: v for k, v in notas.items() if k in JULGADOS})
    if tipo == "nome":
        r["notas"].setdefault("casamento", 5)
    if ref:
        par = comparar(arquivo, ref)
        r["semelhantes"] = par[:5]
        for s, f in par[:3]:
            if s >= 0.72:
                r["recados"].append(f"silhueta {s * 100:.0f}% igual a {Path(f).name}: compare lado a lado")
    r["resultado"] = veredito(r["notas"])
    neg_cores = neg if neg is not None else {t: "#FFFFFF" for t in list(marca.cores) + r["medidas"]["cores"]
                                             if contraste(marca.hex(t), escuro) < 3}
    folha(marca, r, saida, escuro, neg_cores, Path(arquivo).stem)
    limpo = {k: v for k, v in r.items() if not k.startswith("_")}
    Path(saida).with_suffix(".json").write_text(json.dumps(limpo, ensure_ascii=False, indent=1), encoding="utf-8")
    return limpo


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("alvo", help="arquivo .svg ou pasta do projeto")
    a.add_argument("--tipo", choices=["simbolo", "principal", "nome"], default="simbolo")
    a.add_argument("--saida"); a.add_argument("--notas"); a.add_argument("--comparar")
    n = a.parse_args()
    notas = json.loads(Path(n.notas).read_text(encoding="utf-8")) if n.notas else None
    alvo = Path(n.alvo)
    if alvo.suffix.lower() == ".svg":
        saida = Path(n.saida) if n.saida else alvo.with_name(alvo.stem + "-prova.png")
        if saida.is_dir() or not saida.suffix:  # deram uma pasta
            saida = saida / f"{alvo.stem}-prova.png"
        saida.parent.mkdir(parents=True, exist_ok=True)
        trab, m = [(alvo, n.tipo, saida)], None
    else:
        m = carregar(alvo)
        pasta = m["_raiz"] / "03-criacao" / "provas"
        so_nome = "simbolo" not in m["logos"]
        trab = [(m["_raiz"] / m["logos"][k], "simbolo" if k in ("simbolo", "favicon") else "nome" if so_nome else "principal", pasta / f"{k}.png")
                for k in ("simbolo", "principal", "vertical", "favicon") if k in m["logos"]]
    for arq, tipo, saida in trab:
        r = testar(arq, tipo, saida, m, notas, n.comparar)
        print(f"\n{arq.name} ({tipo}): {r['resultado']['nota']}/100  {r['resultado']['veredito']}")
        print("  " + "  ".join(f"{NOMES[k]} {v}" for k, v in r["notas"].items()))
        t = r["medidas"]["tamanho_minimo"]
        print(f"  altura mínima: {t['tela_altura_px']} px, {t['impresso_altura_mm']} mm impresso, {t['bordado_altura_mm']} mm bordado")
        for x in r["recados"]:
            print("  -", x)
        for s, f in r.get("semelhantes", []):
            print(f"  semelhança {s:.2f}  {f}")
        print(f"  folha: {saida}")


if __name__ == "__main__":
    main()
