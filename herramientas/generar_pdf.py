#!/usr/bin/env python3
"""Genera docs/descargas/supuesto-tai-01.pdf a partir de la página ya construida del supuesto.

Uso: python3 herramientas/construir_web.py && python3 herramientas/generar_pdf.py
Necesita Chrome o Chromium. Los enlaces del PDF apuntan a la web publicada con ?ref=pdf
(antes apuntaban al servidor local con el que se imprimió: error corregido el 11-12-2026).
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urlunsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
from construir_web import CONFIG, DOCS  # noqa: E402

PAGINA = "tai/supuesto-01/"
SALIDA = DOCS / "descargas" / "supuesto-tai-01.pdf"


def absoluto(href):
    if href.startswith(("mailto:", "#")):
        return href
    url = urljoin(CONFIG["url"] + PAGINA, href)
    if not url.startswith(CONFIG["url"]) or url.endswith(".pdf"):
        return url
    partes = urlsplit(url)
    if "ref=" in partes.query:
        return url
    consulta = (partes.query + "&" if partes.query else "") + "ref=pdf"
    return urlunsplit((partes.scheme, partes.netloc, partes.path, consulta, partes.fragment))


def main():
    navegador = next((n for n in ("google-chrome", "chromium", "/opt/pw-browsers/chromium/chrome-linux/chrome")
                      if shutil.which(n)), None)
    if not navegador:
        raise SystemExit("No encuentro Chrome ni Chromium.")
    origen = DOCS / PAGINA / "index.html"
    texto = origen.read_text()
    texto = re.sub(r'(<a\b[^>]*?\shref=")([^"]+)(")', lambda m: m[1] + absoluto(m[2]) + m[3], texto)
    texto = re.sub(r'<script[^>]*goatcounter[^>]*></script>', "", texto)  # no contar la impresión como visita
    temporal = origen.with_name("_imprimir.html")
    temporal.write_text(texto)
    try:
        subprocess.run([navegador, "--headless", "--no-sandbox", "--disable-gpu", "--no-pdf-header-footer",
                        f"--print-to-pdf={SALIDA}", temporal.as_uri()], check=True, capture_output=True, timeout=120)
    finally:
        temporal.unlink()
    enlaces = sorted(set(re.findall(rb"/URI \((.*?)\)", SALIDA.read_bytes())))
    malos = [e for e in enlaces if b"127.0.0.1" in e or b"localhost" in e or e.startswith(b"file:")]
    print(f"PDF: {SALIDA.relative_to(DOCS.parent)} ({SALIDA.stat().st_size // 1024} KB), {len(enlaces)} enlaces")
    for e in enlaces:
        print("  ", e.decode(errors="replace"))
    if malos:
        raise SystemExit(f"Enlaces locales en el PDF: {malos}")


if __name__ == "__main__":
    main()
