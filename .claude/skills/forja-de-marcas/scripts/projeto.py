#!/usr/bin/env python3
"""
projeto.py - cria e confere a pasta de um projeto de marca.

  python projeto.py criar "Prumo" --em .          cria marca-prumo/ com modelos e marca.json
  python projeto.py ambiente                      mostra o que esta máquina consegue fazer
  python projeto.py checar marca-prumo            confere se o marca.json está coerente

O marca.json é a fonte única: paleta, pacote, manual, prancha e Illustrator leem dele.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import platform
import re
import shutil
import sys
import unicodedata
from datetime import date
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
APOIO = {400: SKILL / "recursos" / "fontes" / "Archivo-400.ttf", 700: SKILL / "recursos" / "fontes" / "Archivo-700.ttf"}
PASTAS = ["00-briefing", "01-pesquisa/referencias", "02-estrategia", "03-criacao/rotas", "03-criacao/provas",
          "04-logo", "05-sistema", "06-apresentacao", "07-entrega", "fontes"]
MODELOS = {"briefing.md": "00-briefing/briefing.md", "pesquisa.md": "01-pesquisa/pesquisa.md",
           "estrategia.md": "02-estrategia/estrategia.md", "bigorna.md": "03-criacao/bigorna.md",
           "diario.md": "03-criacao/diario.md", "marca.json": "marca.json"}

# a família de formatos, do mais usado ao mais raro: nome na página e quando usar
FAMILIA = {
    "principal": ("Principal", "A primeira escolha, sempre que couber."),
    "linha": ("Em linha", "Para espaços baixos e compridos: topo do site, lápis, fita."),
    "vertical": ("Vertical", "Para espaços quadrados ou estreitos."),
    "descricao": ("Com descrição", "Para quem ainda não conhece a marca: placa, cartão, anúncio."),
    "simbolo": ("Símbolo", "Quando o nome já está por perto: perfil, app, etiqueta."),
    "selo": ("Selo", "Para etiqueta, adesivo e carimbo, com 25 mm ou mais."),
    "nome": ("Nome", "Quando o símbolo já aparece na peça."),
}


def slug(nome):
    t = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-") or "marca"


def criar(nome, em="."):
    raiz = Path(em) / f"marca-{slug(nome)}"
    for p in PASTAS:
        (raiz / p).mkdir(parents=True, exist_ok=True)
    for origem, destino in MODELOS.items():
        alvo = raiz / destino
        if alvo.exists():
            print(f"mantido (já existia): {alvo}")
            continue
        txt = (SKILL / "modelos" / origem).read_text(encoding="utf-8")
        txt = txt.replace("{{NOME}}", nome).replace("{{SLUG}}", slug(nome)).replace("{{DATA}}", date.today().strftime("%d/%m/%Y"))
        alvo.write_text(txt, encoding="utf-8")
    return raiz


def achar(caminho="."):
    """Aceita a pasta do projeto ou o próprio marca.json; sobe pastas se precisar."""
    p = Path(caminho).resolve()
    if p.is_file():
        return p
    for d in (p, *p.parents):
        if (d / "marca.json").exists():
            return d / "marca.json"
    raise SystemExit(f"Não achei marca.json em {p}. Crie com: python projeto.py criar \"Nome\"")


def carregar(caminho="."):
    """Lê o marca.json e completa o que os scripts precisam. `_raiz` guarda a pasta."""
    arq = achar(caminho)
    m = json.loads(arq.read_text(encoding="utf-8"))
    m["_raiz"] = arq.parent
    m.setdefault("nome", "Marca")
    m.setdefault("slug", slug(m["nome"]))
    m["cores"] = [c for c in m.get("cores", []) if c.get("hex")]
    m.setdefault("tipografia", {})
    m["logos"] = {k: v for k, v in m.get("logos", {}).items() if v}
    m.setdefault("versoes", {})
    voz = m.get("voz") or {}
    if voz.get("exemplos"):  # frase solta também vale: é o jeito certo, sem o errado ao lado
        voz["exemplos"] = [{"antes": "", "depois": x} if isinstance(x, str) else x for x in voz["exemplos"]]
    return m


def mapa_cores(m):
    return {c["id"]: c["hex"].upper() for c in m["cores"]}


def contraste(a, b):
    def lum(h):
        v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        v = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v]
        return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]
    x, y = sorted((lum(a), lum(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


def misturar(a, b, t):
    """Cor entre a e b: t=0 dá a, t=1 dá b."""
    x, y = ([int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in (a, b))
    return "#%02X%02X%02X" % tuple(round(p + (q - p) * t) for p, q in zip(x, y))


def fundo_escuro(m):
    """Cor escura da marca para mostrar a versão negativa."""
    if m["versoes"].get("fundo_escuro"):
        return m["versoes"]["fundo_escuro"]
    cs = [c["hex"] for c in m["cores"]]
    return max(cs, key=lambda h: contraste(h, "#FFFFFF")) if cs else "#111111"


def versoes(m):
    """Versões de cor da logo: nome -> mapa de troca. Ajuste em marca.json > versoes > negativo."""
    escuro = fundo_escuro(m)
    neg = m["versoes"].get("negativo")
    if neg is None:  # some no fundo escuro? vira branco
        neg = {c["id"]: "#FFFFFF" for c in m["cores"] if contraste(c["hex"], escuro) < 3}
    return {"cor": {}, "negativo": neg, "preto": {"*": "#000000"}, "branco": {"*": "#FFFFFF"}}


def checar(caminho):
    m = carregar(caminho)
    r, falhas = m["_raiz"], []
    if not m["cores"]:
        falhas.append("nenhuma cor definida em 'cores'")
    for c in m["cores"]:
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", c["hex"]):
            falhas.append(f"cor {c.get('id')}: hex inválido {c['hex']}")
    for papel, t in m["tipografia"].items():
        if t.get("arquivo") and not (r / t["arquivo"]).exists():
            falhas.append(f"fonte de {papel} não encontrada: {t['arquivo']}")
    if "principal" not in m["logos"]:
        falhas.append("falta a logo principal em 'logos.principal'")
    for k, v in m["logos"].items():
        if not (r / v).exists():
            falhas.append(f"logo {k} não encontrada: {v}")
            continue
        txt = (r / v).read_text(encoding="utf-8")
        usados = set(re.findall(r'data-cor="([^"]+)"', txt))
        for u in usados - {c["id"] for c in m["cores"]}:
            falhas.append(f"{v} usa a cor '{u}', que não está em 'cores'")
        if not usados:
            falhas.append(f"{v} não tem data-cor: as versões negativa e mono vão pintar tudo de uma cor só")
    icone = next((k for k in ("favicon", "simbolo", "principal") if k in m["logos"] and (r / m["logos"][k]).exists()), None)
    if icone in ("simbolo", "principal"):
        vb = re.search(r'viewBox="\S+ \S+ (\S+) (\S+)"', (r / m["logos"][icone]).read_text(encoding="utf-8"))
        prop = float(vb[1]) / float(vb[2]) if vb else 1
        if not .45 <= prop <= 2.2:
            falhas.append(f"{icone} muito {'largo' if prop > 1 else 'alto'} para ícone e foto de perfil, que são quadrados: desenhe um 'logos.favicon'"
                          + (". Até lá entra só a primeira letra" if icone == "principal" and prop > 1 else ""))
    for campo in ("brasa", "conceito_logo"):
        if not m.get(campo):
            falhas.append(f"campo '{campo}' vazio: o manual sai sem essa explicação")
    foco = (m.get("estilo") or {}).get("foco") or ""
    if foco not in ("", "baixo", "direita", "baixo direita"):
        falhas.append(f"estilo.foco '{foco}' não existe: use 'baixo', 'direita', 'baixo direita', ou deixe vazio para mostrar o alto à esquerda")
    passos = (m.get("historia") or {}).get("percurso") or []
    for p in passos:
        for arq in filter(None, (p.get("arquivo"), p.get("fonte"))):
            if not (r / arq).is_file():
                falhas.append(f"percurso: não achei {arq}")
    if len(passos) == 1:
        falhas.append("percurso com um passo só: mostre pelo menos o começo e o final")
    return falhas


# --------------------------------------------------------------------------
# Ambiente
# --------------------------------------------------------------------------
def _tem(mod):
    return importlib.util.find_spec(mod) is not None


def _apps_adobe():
    achados = {}
    sis = platform.system()
    if sis == "Darwin":
        for d in Path("/Applications").glob("Adobe *"):
            for app in ("Illustrator", "Photoshop"):
                if app in d.name:
                    achados[app] = str(next(d.glob("*.app"), d))
    elif sis == "Windows":
        for base in {os.environ.get("ProgramFiles", r"C:\Program Files"), r"C:\Program Files"}:
            for d in Path(base, "Adobe").glob("Adobe *"):
                for app in ("Illustrator", "Photoshop"):
                    if app in d.name:
                        achados[app] = str(d)
    return achados


def ambiente():
    l = [f"Sistema: {platform.system()} | Python {platform.python_version()}", ""]
    grupos = [
        ("Desenho (obrigatório)", ["pathops", "fontTools", "PIL"], "skia-pathops fonttools brotli pillow"),
        ("Kerning da fonte", ["uharfbuzz"], "uharfbuzz"),
        ("PNG a partir de SVG (um basta)", ["resvg_py|cairosvg|playwright"], "resvg-py"),
        ("PDF e EPS vetoriais", ["reportlab"], "reportlab"),
        ("Medidas da Prova de Fogo", ["numpy"], "numpy"),
        ("Vetorizar rascunho", ["vtracer|potrace"], "vtracer"),
        ("Juntar e conferir PDF", ["pypdf"], "pypdf"),
    ]
    falta = []
    for nome, mods, pip in grupos:
        ok = all(any(_tem(x) for x in m.split("|")) for m in mods)
        l.append(f"[{'ok' if ok else 'falta'}] {nome}")
        if not ok:
            falta += pip.split()
    nav = next((c for c in ("/opt/pw-browsers/chromium", shutil.which("chromium"), shutil.which("google-chrome"),
                            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe") if c and Path(c).exists()), None)
    l.append(f"[{'ok' if nav or _tem('playwright') else 'falta'}] Navegador para o manual em PDF" + (f" ({nav})" if nav else ""))
    l.append("")
    apps = _apps_adobe()
    for a in ("Illustrator", "Photoshop"):
        l.append(f"[{'ok' if a in apps else 'não encontrado'}] Adobe {a}" + (f": {apps[a]}" if a in apps else ""))
    if not apps:
        l += ["    Sem os programas nesta máquina: os scripts .jsx seguem na entrega para rodar no computador",
              "    de quem tem Illustrator/Photoshop (Arquivo > Scripts > Outro script)."]
    if falta:
        l += ["", "Para completar:", f"  python -m pip install {' '.join(dict.fromkeys(falta))}"]
    return "\n".join(l)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = a.add_subparsers(dest="cmd", required=True)
    c = s.add_parser("criar"); c.add_argument("nome"); c.add_argument("--em", default=".")
    s.add_parser("ambiente")
    k = s.add_parser("checar"); k.add_argument("caminho", nargs="?", default=".")
    n = a.parse_args()
    if n.cmd == "criar":
        print(criar(n.nome, n.em))
    elif n.cmd == "ambiente":
        print(ambiente())
    else:
        f = checar(n.caminho)
        print("\n".join(f"- {x}" for x in f) if f else "marca.json coerente.")
        sys.exit(1 if f else 0)


if __name__ == "__main__":
    main()
