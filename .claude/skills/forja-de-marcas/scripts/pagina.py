#!/usr/bin/env python3
"""
pagina.py - transforma HTML em PDF ou PNG usando um navegador da máquina (Chrome, Chromium ou Edge).

  python pagina.py manual.html --pdf manual.pdf
  python pagina.py prancha.html --png prancha.png --tamanho 1600x1200
"""
from __future__ import annotations

import argparse
import base64
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

CANDIDATOS = ["/opt/pw-browsers/chromium", "chromium", "chromium-browser", "google-chrome", "google-chrome-stable", "msedge",
              "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
              "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
              "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
              r"C:\Program Files\Google\Chrome\Application\chrome.exe",
              r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
              r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
              r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"]


def navegador():
    for c in ([os.environ["CHROME_PATH"]] if os.environ.get("CHROME_PATH") else []) + CANDIDATOS:
        achado = c if Path(c).is_file() else shutil.which(c)
        if achado:
            return achado
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            return p.chromium.executable_path
    except Exception:  # noqa: BLE001
        return None


def _rodar(args, saida):
    nav = navegador()
    if not nav:
        raise SystemExit("Não achei Chrome, Chromium ou Edge. Abra o HTML no navegador e use Imprimir > Salvar em PDF.")
    saida = Path(saida).resolve()
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.unlink(missing_ok=True)
    for limite in (60, 120, 240):  # às vezes o navegador trava sem motivo: desiste cedo e tenta de novo
        r = _tentar(nav, args, limite)
        if saida.exists() and saida.stat().st_size:
            return str(saida)
        if r is not None:
            break
    raise RuntimeError(f"O navegador não gerou {saida.name}:\n{(r.stderr if r else 'travou três vezes seguidas')[-800:]}")


def _tentar(nav, args, limite):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as perfil:
        base = [nav, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run", "--disable-extensions",
                "--disable-background-networking", "--disable-component-update", "--disable-sync", "--no-default-browser-check",
                f"--user-data-dir={perfil}", "--allow-file-access-from-files", "--virtual-time-budget=6000"]
        if platform.system() == "Linux" and hasattr(os, "geteuid") and os.geteuid() == 0:
            base.append("--no-sandbox")  # exigido quando se roda como root dentro de contêiner
        try:
            return subprocess.run(base + args, capture_output=True, text=True, timeout=limite)
        except subprocess.TimeoutExpired:
            return None


def html_para_pdf(html, pdf):
    return _rodar([f"--print-to-pdf={Path(pdf).resolve()}", "--no-pdf-header-footer", Path(html).resolve().as_uri()], pdf)


# Sem isto, com a máquina ocupada o navegador fotografa antes de pintar tudo e a imagem sai com um quadrado faltando
PINTAR_TUDO = ["--run-all-compositor-stages-before-draw", "--disable-checker-imaging", "--disable-partial-raster", "--num-raster-threads=1"]


def html_para_png(html, png, largura=1600, altura=1000, escala=2):
    return _rodar([*PINTAR_TUDO, f"--screenshot={Path(png).resolve()}", f"--window-size={largura},{altura}",
                   f"--force-device-scale-factor={escala}", Path(html).resolve().as_uri()], png)


def fonte_css(nome, arquivo, peso=400):
    """@font-face com o arquivo embutido: o HTML funciona em qualquer máquina."""
    tipo = {".otf": "opentype", ".woff": "woff", ".woff2": "woff2"}.get(Path(arquivo).suffix.lower(), "truetype")
    dados = base64.b64encode(Path(arquivo).read_bytes()).decode()
    return f'@font-face{{font-family:"{nome}";font-weight:{peso};src:url(data:font/{tipo};base64,{dados}) format("{tipo}")}}'


def imagem_uri(arquivo):
    tipo = {".svg": "svg+xml", ".jpg": "jpeg", ".jpeg": "jpeg", ".webp": "webp"}.get(Path(arquivo).suffix.lower(), "png")
    return f"data:image/{tipo};base64," + base64.b64encode(Path(arquivo).read_bytes()).decode()


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("html"); a.add_argument("--pdf"); a.add_argument("--png")
    a.add_argument("--tamanho", default="1600x1000"); a.add_argument("--escala", type=float, default=2)
    n = a.parse_args()
    if n.pdf:
        print(html_para_pdf(n.html, n.pdf))
    if n.png:
        w, h = (int(v) for v in n.tamanho.split("x"))
        print(html_para_png(n.html, n.png, w, h, n.escala))
    if not (n.pdf or n.png):
        sys.exit("Diga --pdf ou --png")


if __name__ == "__main__":
    main()
