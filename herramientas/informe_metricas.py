#!/usr/bin/env python3
"""Informe del experimento de 14 días a partir de la API de GoatCounter (solo lectura).

Uso: GOATCOUNTER_TOKEN=... python3 herramientas/informe_metricas.py [--desde 2026-12-10] [--hasta AAAA-MM-DD]

- El token se crea en GoatCounter (Settings → API) con el único permiso «Read statistics».
  En GitHub va como secreto del repositorio (GOATCOUNTER_TOKEN): nunca en el código.
- Solo saca cifras agregadas (visitantes por página, por origen ?ref= y clics). GoatCounter no
  guarda IP ni datos personales, así que el informe no contiene datos de nadie.
- Las altas de la lista están en Tally, no en GoatCounter: se cuentan a mano (o con --altas N).
Sin dependencias: solo la biblioteca estándar de Python.
"""
import argparse
import datetime as dt
import json
import math
import os
import sys
import urllib.parse
import urllib.request

SITIO = os.environ.get("GOATCOUNTER_URL", "https://practicascomprobadas.goatcounter.com")
INICIO_EXPERIMENTO = "2026-12-10"
# Umbrales decididos el 10-dic-2026 (memoria del proyecto: experimento-14-dias.md)
UMBRAL_VISITAS = 150
UMBRAL_ALTAS_TAI = 20
UMBRAL_CLICS = 0.10


def api(ruta, **params):
    token = os.environ.get("GOATCOUNTER_TOKEN", "")
    consulta = urllib.parse.urlencode(params, doseq=True)
    pet = urllib.request.Request(f"{SITIO}/api/v0/{ruta}?{consulta}",
                                 headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json",
                                          "User-Agent": "informe-metricas"})
    with urllib.request.urlopen(pet, timeout=30) as r:
        return json.load(r)


def todas(ruta, clave, **params):
    """Pide páginas de resultados hasta que «more» sea falso (límite de seguridad: 20 páginas)."""
    salida, offset = [], 0
    for _ in range(20):
        datos = api(ruta, limit=100, offset=offset, **params) if offset else api(ruta, limit=100, **params)
        lote = datos.get(clave) or []
        salida += lote
        if not datos.get("more") or not lote:
            break
        offset += len(lote)
        if ruta == "stats/hits":  # hits pagina con exclude_paths, no con offset
            params["exclude_paths"] = [h["path_id"] for h in salida]
            offset = 0
    return salida


def wilson_inferior(exitos, total, z=1.96):
    """Límite inferior del intervalo de Wilson al 95 %: lo mínimo que la tasa real es, con poca muestra."""
    if total == 0:
        return 0.0
    p = exitos / total
    centro = p + z * z / (2 * total)
    margen = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total))
    return max(0.0, (centro - margen) / (1 + z * z / total))


def pct(x):
    return f"{x * 100:.1f} %".replace(".", ",")


def informe(desde, hasta, altas):
    rango = {"start": f"{desde}T00:00:00Z", "end": f"{hasta}T23:59:59Z"}
    total = api("stats/total", **rango)
    hits = todas("stats/hits", "hits", **rango)
    refs = todas("stats/toprefs", "stats", **rango)

    paginas = sorted([h for h in hits if not h.get("event")], key=lambda h: -h.get("count", 0))
    eventos = sorted([h for h in hits if h.get("event")], key=lambda h: -h.get("count", 0))
    visitas = {h["path"]: h.get("count", 0) for h in paginas}
    visitas_tai = sum(v for p, v in visitas.items() if p.rstrip("/").endswith("/tai"))
    clics = {h["path"]: h.get("count", 0) for h in eventos}
    lo_quiero = {p: c for p, c in clics.items() if p.startswith("lo-quiero-tai")}
    total_visitantes = total.get("total", 0) - total.get("total_events", 0)

    l = [f"# Informe del experimento ({desde} a {hasta})", "",
         f"Generado el {dt.datetime.now(dt.timezone.utc):%d-%m-%Y %H:%M} UTC con la API de GoatCounter. "
         "Las cifras son visitantes únicos por página (GoatCounter no usa cookies ni guarda IP).", "",
         "## Contra los umbrales del GO", "",
         "| Métrica | Valor | Umbral | Estado |", "|---|---|---|---|",
         f"| Visitantes en toda la web | {total_visitantes} | ≥ {UMBRAL_VISITAS} | "
         f"{'✅' if total_visitantes >= UMBRAL_VISITAS else '⏳'} |"]
    for puerta, c in sorted(lo_quiero.items(), key=lambda x: -x[1]):
        tasa = c / visitas_tai if visitas_tai else 0
        l.append(f"| Clics «{puerta}» / visitas a /tai/ | {c} / {visitas_tai} = {pct(tasa)} "
                 f"(mín. probable {pct(wilson_inferior(c, visitas_tai))}) | ≥ {pct(UMBRAL_CLICS)} | "
                 f"{'✅' if tasa >= UMBRAL_CLICS else '⏳'} |")
    if not lo_quiero:
        l.append(f"| Clics «lo-quiero-tai-*» | 0 de {visitas_tai} visitas a /tai/ | ≥ {pct(UMBRAL_CLICS)} | ⏳ |")
    l.append(f"| Altas en la lista TAI (Tally) | {altas if altas is not None else 'mirar en Tally'} | "
             f"≥ {UMBRAL_ALTAS_TAI} | {'✅' if altas is not None and altas >= UMBRAL_ALTAS_TAI else '⏳'} |")
    l += ["", "«Mín. probable» es el límite inferior del intervalo de Wilson al 95 %: con pocas visitas, "
          "una tasa alta puede ser suerte; si el mínimo probable también supera el umbral, la señal es sólida.", "",
          "## Visitantes por origen (?ref= y webs que enlazan)", "", "| Origen | Visitantes |", "|---|---|"]
    l += [f"| {r.get('name') or '(directo o desconocido)'} | {r.get('count', 0)} |" for r in refs] or ["| (sin datos) | 0 |"]
    l += ["", "## Visitantes por página", "", "| Página | Visitantes |", "|---|---|"]
    l += [f"| {h['path']} | {h.get('count', 0)} |" for h in paginas] or ["| (sin datos) | 0 |"]
    l += ["", "## Clics medidos (botones con data-goatcounter-click)", "", "| Evento | Clics |", "|---|---|"]
    l += [f"| {h['path']} | {h.get('count', 0)} |" for h in eventos] or ["| (sin clics) | 0 |"]
    return "\n".join(l) + "\n"


def main():
    hoy = dt.date.today().isoformat()
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("--desde", default=INICIO_EXPERIMENTO)
    a.add_argument("--hasta", default=hoy)
    a.add_argument("--altas", type=int, help="altas de la lista TAI contadas en Tally (opcional)")
    args = a.parse_args()
    if not os.environ.get("GOATCOUNTER_TOKEN"):
        print("Falta GOATCOUNTER_TOKEN: créalo en GoatCounter (Settings → API, solo «Read statistics») "
              "y guárdalo como secreto del repositorio. No hay informe todavía.")
        return 0
    texto = informe(args.desde, args.hasta, args.altas)
    print(texto)
    resumen = os.environ.get("GITHUB_STEP_SUMMARY")
    if resumen:
        with open(resumen, "a") as f:
            f.write(texto)
    return 0


if __name__ == "__main__":
    sys.exit(main())
