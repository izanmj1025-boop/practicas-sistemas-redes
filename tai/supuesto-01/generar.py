#!/usr/bin/env python3
"""Genera supuesto.md (para el opositor), soluciones.md (con la evidencia real de cada respuesta)
y verificacion.md (resumen de las comprobaciones) a partir de datos.py y evidencias/*.json."""
import json
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
from datos import ESCENARIO, PREGUNTAS, RESERVA, TITULO  # noqa: E402

LETRAS = "abcd"
PIE = ("*Supuesto original de elaboración propia. El organismo y los datos son ficticios. No es un examen oficial "
       "ni reproduce preguntas de exámenes del INAP. Licencia CC BY-NC-SA 4.0: puedes usarlo y compartirlo citando "
       "la fuente, sin fines comerciales.*")


def opciones(p):
    """Devuelve {letra: (texto, porqué_si_es_distractor)} con la correcta en p['letra']."""
    resto = iter(p["distractores"])
    out = {}
    for l in LETRAS:
        out[l] = (p["correcta"], None) if l == p["letra"] else next(resto)
    return out


def evidencia(pid):
    f = AQUI / "evidencias" / f"{pid}.json"
    return json.loads(f.read_text()) if f.exists() else None


def fmt_opcion(texto):
    return f"`{texto}`" if texto.startswith(("SELECT", "iptables", "chmod", "ss ", "ip ", "netstat", "30 23", "23 30")) else texto


def supuesto():
    s = [f"# {TITULO}", "",
         "**Instrucciones.** 20 preguntas con cuatro respuestas, de las que solo una es correcta. "
         "Como en el examen, cada respuesta errónea resta un tercio de una correcta y las preguntas en blanco no puntúan. "
         "Tiempo orientativo: 40 minutos. Al final hay 3 preguntas de reserva, que en el examen solo cuentan si se anula alguna de las 20.", "",
         "Las soluciones, con la explicación de cada opción y **la orden ejecutada y su salida real** que demuestran la respuesta, "
         "están en `soluciones.md`.", "",
         "## Enunciado", "", ESCENARIO, "", "## Preguntas", ""]
    for i, p in enumerate(PREGUNTAS, 1):
        s.append(f"**{i}.** {p['texto']}")
        s.append("")
        for l, (t, _) in opciones(p).items():
            s.append(f"- {l}) {fmt_opcion(t)}")
        s.append("")
    s += ["## Preguntas de reserva", ""]
    for i, p in enumerate(RESERVA, 1):
        s.append(f"**R{i}.** {p['texto']}")
        s.append("")
        for l, (t, _) in opciones(p).items():
            s.append(f"- {l}) {fmt_opcion(t)}")
        s.append("")
    s += ["## Hoja de respuestas", "", "| " + " | ".join(str(i) for i in range(1, 11)) + " |",
          "|" + "---|" * 10, "| " + " | ".join(" " for _ in range(10)) + " |", "",
          "| " + " | ".join(str(i) for i in range(11, 21)) + " |",
          "|" + "---|" * 10, "| " + " | ".join(" " for _ in range(10)) + " |", "", "---", PIE, ""]
    return "\n".join(s)


def soluciones():
    s = [f"# {TITULO}: soluciones", "",
         "Cada respuesta se ha comprobado ejecutando órdenes reales. Debajo de cada pregunta tienes las órdenes y su salida. "
         "La salida es real y no se ha editado; la orden se muestra simplificada cuando lleva rutas temporales u opciones "
         "del entorno de prueba. Donde una respuesta depende de una norma (RFC o IEEE), se cita.", "",
         "Entorno: Ubuntu 24.04 (contenedor con kernel 6.18). Las preguntas de VLAN y RAID se han probado en una máquina "
         "virtual con el kernel de Ubuntu 6.8, porque necesitan módulos que el contenedor no tiene.", "",
         "## Plantilla", "", "| Pregunta | " + " | ".join(str(i) for i in range(1, 11)) + " |", "|---|" + "---|" * 10,
         "| Respuesta | " + " | ".join(p["letra"] for p in PREGUNTAS[:10]) + " |", "",
         "| Pregunta | " + " | ".join(str(i) for i in range(11, 21)) + " |", "|---|" + "---|" * 10,
         "| Respuesta | " + " | ".join(p["letra"] for p in PREGUNTAS[10:]) + " |", "",
         "Reserva: " + ", ".join(f"R{i}) {p['letra']}" for i, p in enumerate(RESERVA, 1)) + ".", "",
         "**Cómo puntuarte:** aciertos − errores / 3. Ejemplo: 14 aciertos, 4 errores y 2 en blanco dan 14 − 1,33 = 12,67 puntos netos de 20.", ""]
    for n, p in [(str(i), p) for i, p in enumerate(PREGUNTAS, 1)] + [(f"R{i}", p) for i, p in enumerate(RESERVA, 1)]:
        ops = opciones(p)
        s += [f"## Pregunta {n}. Respuesta correcta: {p['letra']})", "",
              f"*Bloque {p['bloque']} · {p['tema']}*", "", f"{p['texto']}", "",
              f"**Por qué es la {p['letra']}).** {p['porque']}", ""]
        for l, (t, porque) in ops.items():
            if porque:
                s.append(f"- **{l})** {fmt_opcion(t)}: {porque}")
        s.append("")
        if p.get("fuente"):
            s += [f"**Norma:** {p['fuente']}", ""]
        ev = evidencia(p["check"])
        if ev and ev["ok"]:
            s += [f"**Comprobación en máquina** ({ev['fecha']}, kernel {ev['kernel']}):", "", "```", ev["evidencia"], "```", ""]
        else:
            s += ["**Comprobación en máquina:** PENDIENTE", ""]
    s += ["---", PIE, ""]
    return "\n".join(s)


def verificacion():
    filas, ok_total = [], 0
    todas = [(str(i), p) for i, p in enumerate(PREGUNTAS, 1)] + [(f"R{i}", p) for i, p in enumerate(RESERVA, 1)]
    for i, p in todas:
        ev = evidencia(p["check"])
        estado = "OK" if ev and ev["ok"] else ("FALLO" if ev else "PENDIENTE")
        ok_total += estado == "OK"
        filas.append(f"| {i} | {p['id']} | {estado} | {ev['fecha'] if ev else ''} | {ev['kernel'] if ev else ''} |")
    return "\n".join([f"# Verificación: {TITULO}", "",
                      f"{ok_total} de {len(todas)} respuestas (20 + 3 de reserva) confirmadas en máquina por `verificar.py`. "
                      "Cada comprobación confirma la respuesta correcta y, donde se puede ejecutar, refuta los distractores.", "",
                      "| N.º | Comprobación | Resultado | Fecha | Kernel |", "|---|---|---|---|---|"] + filas + [""])


def main():
    letras = [p["letra"] for p in PREGUNTAS]
    print("Reparto de letras:", {l: letras.count(l) for l in LETRAS}, "| preguntas:", len(PREGUNTAS))
    (AQUI / "supuesto.md").write_text(supuesto())
    (AQUI / "soluciones.md").write_text(soluciones())
    (AQUI / "verificacion.md").write_text(verificacion())
    print((AQUI / "verificacion.md").read_text())
    pendientes = [p["id"] for p in PREGUNTAS + RESERVA if not (evidencia(p["check"]) or {}).get("ok")]
    if pendientes:
        sys.exit(f"NO PUBLICAR: comprobaciones sin OK: {', '.join(pendientes)}")


if __name__ == "__main__":
    main()
