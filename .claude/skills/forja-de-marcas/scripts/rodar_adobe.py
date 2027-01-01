#!/usr/bin/env python3
"""
rodar_adobe.py - roda um script .jsx no Illustrator ou no Photoshop deste computador.

  python rodar_adobe.py --lista
  python rodar_adobe.py montar-mestre marca-prumo/07-entrega/prumo-marca/08-editavel
  python rodar_adobe.py mockups-em-lote ~/mockups ~/marca/principal_cor.png ~/saida

Funciona no Windows (pelo PowerShell) e no macOS (pelo osascript), com o programa instalado.
O Claude só consegue rodar isto quando trabalha no computador da pessoa. Em outro caso, a pessoa
roda o .jsx à mão: Arquivo > Scripts > Outro script... (Illustrator) ou Procurar... (Photoshop).
Na primeira vez, o macOS pede permissão para controlar o programa: é preciso aceitar.
"""
from __future__ import annotations

import argparse
import os
import platform
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1] / "adobe"
ALVOS = {"illustrator": ("Illustrator.Application", "com.adobe.illustrator"), "photoshop": ("Photoshop.Application", "com.adobe.Photoshop")}


def scripts():
    return {p.stem: (app, p) for app in ALVOS for p in sorted((RAIZ / app).glob("*.jsx"))}


def resumo(p):
    for lin in p.read_text(encoding="utf-8").splitlines()[2:8]:
        if lin.strip():
            return lin.strip()
    return ""


def achar(nome):
    p = Path(nome)
    if p.suffix == ".jsx" and p.exists():
        txt = p.read_text(encoding="utf-8", errors="ignore")[:4000].lower()
        return ("photoshop" if "#target photoshop" in txt else "illustrator"), p.resolve()
    t = scripts()
    if p.stem not in t:
        raise SystemExit(f"Script desconhecido: {nome}. Opções: {', '.join(t)}")
    return t[p.stem]


def _caminho(a):
    """Se for caminho que existe, manda absoluto: o programa não sabe em que pasta estamos."""
    p = Path(a).expanduser()
    return str(p.resolve()) if p.exists() or os.sep in a or "/" in a else a


def comando(sistema, app, arq, args):
    com, bundle = ALVOS[app]
    if sistema == "Windows":
        q = lambda s: "'" + str(s).replace("'", "''") + "'"  # noqa: E731
        lista = "[object[]]@(" + ",".join(q(a) for a in args) + ")"
        extra = ", 1" if app == "photoshop" else ""  # 1 = nunca abrir o depurador
        ps = (f"$ErrorActionPreference='Stop'; [Console]::OutputEncoding=[Text.Encoding]::UTF8; "
              f"$a = New-Object -ComObject {com}; $a.DoJavaScriptFile({q(arq)}, {lista}{extra})")
        return ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps]
    if sistema == "Darwin":
        q = lambda s: '"' + str(s).replace("\\", "\\\\").replace('"', '\\"') + '"'  # noqa: E731
        lista = f" with arguments {{{', '.join(q(a) for a in args)}}}" if args else ""
        fim = " show debugger never" if app == "photoshop" else ""
        return ["osascript", "-e", "with timeout of 3600 seconds", "-e", f"tell application id {q(bundle)}", "-e", "activate",
                "-e", f"do javascript (POSIX file {q(arq)}){lista}{fim}", "-e", "end tell", "-e", "end timeout"]
    raise SystemExit("Illustrator e Photoshop só rodam em Windows e macOS. Entregue o .jsx para a pessoa rodar no programa dela.")


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("script", nargs="?"); a.add_argument("args", nargs="*")
    a.add_argument("--lista", action="store_true"); a.add_argument("--mostrar", action="store_true", help="mostra o comando sem rodar")
    n = a.parse_args()
    if n.lista or not n.script:
        for nome, (app, p) in scripts().items():
            print(f"{app:12} {nome:24} {resumo(p)}")
        return
    app, arq = achar(n.script)
    if not n.args:
        print("Sem argumentos, o script abre janelas e espera a pessoa responder.", file=sys.stderr)
    cmd = comando(platform.system(), app, arq, [_caminho(x) for x in n.args])
    if n.mostrar:
        print(cmd)
        return
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    print((r.stdout or "").strip())
    if r.returncode:
        raise SystemExit(f"{app} recusou o script:\n{(r.stderr or '').strip()}")


if __name__ == "__main__":
    main()
