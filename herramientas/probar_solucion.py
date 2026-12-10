#!/usr/bin/env python3
"""Prueba una práctica Linux de punta a punta y escribe verificacion.md con las evidencias.

Pasos:
 1. Prueba negativa: prepara la red y corrige sin hacer nada (debe suspender).
 2. Prueba positiva: aplica solucion.md tal y como la lee el alumno y corrige (debe sacar 10).
 3. Errores típicos: para cada bloque «#### Provocar en <equipo>» de errores-tipicos.md,
    aplica la solución, provoca el error y comprueba que la corrección lo detecta.
 4. Idempotencia: limpiar deja 0 namespaces y preparar de nuevo vuelve al estado inicial.

Convención de solucion.md (cada encabezado va seguido de un bloque de código):
  #### En r1            -> bash dentro del equipo r1
  #### En r1 (vtysh)    -> cada línea se envía a vtysh de r1
  #### Fichero config/x -> el bloque se escribe en ese fichero (ruta relativa a la práctica)
  #### Anfitrión        -> bash en la máquina, en la carpeta de la práctica

Uso: sudo python3 probar_solucion.py <carpeta_de_la_practica>
"""
import datetime
import re
import subprocess
import sys
from pathlib import Path

ENCABEZADO = re.compile(r"^#### (En (\S+)( \(vtysh\))?|Fichero (\S+)|Anfitrión|Provocar en (\S+))\s*$")
PAQUETES = ["iproute2", "iputils-ping", "frr", "isc-dhcp-server", "isc-dhcp-client", "bind9", "iptables"]


def bloques(texto):
    lineas = texto.splitlines()
    i = 0
    while i < len(lineas):
        m = ENCABEZADO.match(lineas[i])
        i += 1
        if not m:
            continue
        while i < len(lineas) and not lineas[i].startswith("```"):
            i += 1
        i += 1
        cuerpo = []
        while i < len(lineas) and not lineas[i].startswith("```"):
            cuerpo.append(lineas[i])
            i += 1
        i += 1
        yield m, "\n".join(cuerpo) + "\n"


def ejecutar(cmd, cwd, avisar=True):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=300)
    if r.returncode != 0 and avisar:
        print(f"  ! Falló: {' '.join(cmd)[:160]}\n{r.stdout[-800:]}{r.stderr[-800:]}")
    return r


def en_equipo(nodo, cuerpo, lab):
    return ejecutar(["ip", "netns", "exec", f"lab-{nodo}", "bash", "-e", "-c", cuerpo], lab)


def restaurar_plantillas(lab):
    plantillas = lab / "plantillas"
    if plantillas.is_dir():
        (lab / "config").mkdir(exist_ok=True)
        for f in plantillas.iterdir():
            (lab / "config" / f.name).write_text(f.read_text())


def aplicar_solucion(lab):
    ok = True
    for m, cuerpo in bloques((lab / "solucion.md").read_text()):
        if m.group(4):  # Fichero
            destino = lab / m.group(4)
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_text(cuerpo)
        elif m.group(1) == "Anfitrión":
            ok &= ejecutar(["bash", "-e", "-c", re.sub(r"(?m)^sudo ", "", cuerpo)], lab).returncode == 0
        elif m.group(3):  # vtysh
            args = ["ip", "netns", "exec", f"lab-{m.group(2)}", "vtysh", "-N", f"lab-{m.group(2)}"]
            for linea in cuerpo.splitlines():
                linea = linea.strip()
                if linea and not linea.startswith("!"):
                    args += ["-c", linea]
            ok &= ejecutar(args, lab).returncode == 0
        elif m.group(2):
            ok &= en_equipo(m.group(2), cuerpo, lab).returncode == 0
    return ok


def comprobar(lab):
    r = ejecutar([str(lab / "lab.sh"), "comprobar"], lab, avisar=False)
    m = re.search(r"Resultado: (\d+) de (\d+)", r.stdout)
    o, t = (int(m.group(1)), int(m.group(2))) if m else (0, 0)
    return o, t, r.stdout


def preparar(lab):
    restaurar_plantillas(lab)
    return ejecutar([str(lab / "lab.sh"), "preparar"], lab).returncode == 0


def namespaces_lab():
    r = subprocess.run(["ip", "netns", "list"], capture_output=True, text=True)
    return [l.split()[0] for l in r.stdout.splitlines() if l.startswith("lab-")]


def versiones():
    out = [f"- Kernel: {subprocess.run(['uname', '-r'], capture_output=True, text=True).stdout.strip()}"]
    try:
        distro = [l for l in Path("/etc/os-release").read_text().splitlines() if l.startswith("PRETTY_NAME")][0]
        out.append(f"- Sistema: {distro.split('=', 1)[1].strip(chr(34))}")
    except Exception:
        pass
    for p in PAQUETES:
        r = subprocess.run(["dpkg-query", "-W", "-f=${Version}", p], capture_output=True, text=True)
        if r.returncode == 0 and r.stdout:
            out.append(f"- {p}: {r.stdout}")
    return "\n".join(out)


def main():
    lab = Path(sys.argv[1]).resolve()
    ok = True
    informe = [f"# Verificación: {lab.name}", "",
               f"Fecha: {datetime.datetime.now(datetime.timezone.utc):%Y-%m-%d %H:%M} UTC. "
               "Generado por herramientas/probar_solucion.py: nadie ha tocado estos resultados.", "",
               "## Entorno", versiones(), ""]

    print(f"== {lab.name}: prueba negativa")
    preparar(lab)
    o, t, _ = comprobar(lab)
    neg_ok = t > 0 and o < t
    ok &= neg_ok
    print(f"   {o}/{t} sin resolver nada")
    informe += ["## 1. Prueba negativa (red recién preparada, sin resolver nada)",
                f"{o} de {t} comprobaciones superadas. {'Correcto: la corrección suspende una práctica sin hacer.' if neg_ok else 'ERROR: no detecta una práctica sin hacer.'}", ""]

    print(f"== {lab.name}: prueba positiva")
    preparar(lab)
    aplicado = aplicar_solucion(lab)
    o, t, salida = comprobar(lab)
    pos_ok = aplicado and t > 0 and o == t
    ok &= pos_ok
    print(salida)
    informe += ["## 2. Prueba positiva (solucion.md aplicada tal cual)",
                f"{o} de {t}. {'SUPERADA' if pos_ok else 'CON ERRORES'}", "", "```", salida.strip(), "```", ""]

    errores = lab / "errores-tipicos.md"
    if errores.exists():
        informe += ["## 3. Errores típicos: ¿los detecta la corrección?", ""]
        patron = re.compile(r"#### Provocar en (\S+)\n```bash\n(.*?)```\n(?:<!-- espera( solo)?: (.*?) -->)?", re.S)
        for m in patron.finditer(errores.read_text()):
            nodo, cuerpo, solo, espera = m.group(1), m.group(2), m.group(3), m.group(4)
            preparar(lab)
            aplicar_solucion(lab)
            en_equipo(nodo, cuerpo, lab)
            o, t, salida = comprobar(lab)
            fallos = [l.strip().replace("[FALLO] ", "") for l in salida.splitlines() if "[FALLO]" in l]
            esperados = [e.strip() for e in espera.split("|")] if espera else []
            faltan = [e for e in esperados if not any(e in f for f in fallos)]
            sobran = [f for f in fallos if not any(e in f for e in esperados)] if solo else []
            detectado = o < t and esperados and not faltan and not sobran
            ok &= bool(detectado)
            primera = cuerpo.strip().splitlines()[0]
            estado = "detectado como se describe" if detectado else (
                "SIN LISTA DE FALLOS ESPERADOS" if not esperados else f"NO COINCIDE: no falla {faltan}, falla además {sobran}")
            print(f"   Error en {nodo} ({primera}): {estado}")
            informe.append(f"- En {nodo}, `{primera}`: {estado} ({o} de {t}). Fallos reales: " + "; ".join(fallos))
        informe.append("")

    print(f"== {lab.name}: idempotencia")
    ejecutar([str(lab / "lab.sh"), "limpiar"], lab)
    restos1 = namespaces_lab()
    preparar(lab)
    o2, t2, _ = comprobar(lab)
    ejecutar([str(lab / "lab.sh"), "limpiar"], lab)
    restos2 = namespaces_lab()
    idem_ok = not restos1 and not restos2 and o2 < t2
    ok &= idem_ok
    informe += ["## 4. Idempotencia",
                f"Tras limpiar quedan {len(restos1)} namespaces; al volver a preparar la corrección vuelve a {o2} de {t2}; "
                f"tras limpiar otra vez quedan {len(restos2)}. {'Correcto.' if idem_ok else 'ERROR.'}", "",
                f"## Resultado global: {'SUPERADA' if ok else 'CON ERRORES'}", ""]
    (lab / "verificacion.md").write_text("\n".join(informe))
    print("RESULTADO GLOBAL:", "SUPERADA" if ok else "CON ERRORES")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
