#!/usr/bin/env python3
"""Construye la web estática de docs/ (GitHub Pages) a partir del material del repositorio.

Uso: python3 herramientas/construir_web.py
No necesita nada más que Python 3 y el paquete «markdown» (pip install markdown).
"""
import html
import re
import shutil
import zipfile
from pathlib import Path

import markdown

RAIZ = Path(__file__).resolve().parent.parent
DOCS = RAIZ / "docs"

# ---------------------------------------------------------------- configuración
CONFIG = {
    "sitio": "Prácticas comprobadas",
    "url": "https://izanmj1025-boop.github.io/practicas-sistemas-redes/",
    "lema": "Redes y sistemas en español, con cada respuesta probada en máquina",
    # Datos que hay que rellenar antes de publicar la web
    "goatcounter": "https://practicascomprobadas.goatcounter.com/count",        # p. ej. "https://NOMBRE.goatcounter.com/count"
    "tally_tai": "https://tally.so/r/jeBboY",            # URL del formulario de lista de espera TAI
    "tally_fp": "https://tally.so/r/Z9doa5",             # URL del formulario de lista de espera FP
    "responsable": "Izan Martínez Jiménez",
    "email": "practicascomprobadas@proton.me",
    "search_console": "",      # código de verificación (meta google-site-verification) para el bucle semanal
    # NIF y domicilio (LSSI art. 10): se rellenan el día que haya venta real (decisión de 11-dic-2026)
    "nif": "[NIF]",
    "domicilio": "[DOMICILIO: CALLE, NÚMERO, CÓDIGO POSTAL Y LOCALIDAD]",
}


PAGINAS = []


def mapa_del_sitio():
    """sitemap.xml para Search Console (las listas de espera no se indexan)."""
    hoy = __import__("datetime").date.today().isoformat()
    urls = [u for u in PAGINAS if "/lista/" not in u]
    (DOCS / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"<url><loc>{u}</loc><lastmod>{hoy}</lastmod></url>\n" for u in urls) + "</urlset>\n")
    # robots.txt no sirve en un subdirectorio de github.io: las listas llevan noindex en su <head>


def pagina(ruta, titulo, descripcion, cuerpo):
    verificacion = (f'\n<meta name="google-site-verification" content="{CONFIG["search_console"]}">'
                    if CONFIG["search_console"] and ruta == "index.html" else "")
    nivel = len(Path(ruta).parts) - 1
    url_pagina = CONFIG["url"] + ruta.removesuffix("index.html")
    PAGINAS.append(url_pagina)
    noindex = '\n<meta name="robots" content="noindex">' if "/lista/" in ruta else ""
    raiz = "../" * nivel or "./"
    analitica = (f'<script data-goatcounter="{CONFIG["goatcounter"]}" async src="//gc.zgo.at/count.js"></script>'
                 if CONFIG["goatcounter"] else "<!-- analítica pendiente: falta la URL de GoatCounter -->")
    doc = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(titulo)} · {CONFIG['sitio']}</title>
<meta name="description" content="{html.escape(descripcion)}">{verificacion}
<link rel="canonical" href="{url_pagina}">{noindex}
<meta property="og:type" content="website">
<meta property="og:locale" content="es_ES">
<meta property="og:site_name" content="{CONFIG['sitio']}">
<meta property="og:title" content="{html.escape(titulo)}">
<meta property="og:description" content="{html.escape(descripcion)}">
<meta property="og:url" content="{url_pagina}">
<link rel="stylesheet" href="{raiz}estilos.css">
{analitica}
</head>
<body>
<header><a class="marca" href="{raiz}">{CONFIG['sitio']}</a>
<nav><a href="{raiz}tai/">Opositores TAI</a><a href="{raiz}fp/">SMR y ASIR</a></nav></header>
<main>
{cuerpo}
</main>
<footer>
<p>Material original de elaboración propia. No es material oficial del INAP ni de ningún fabricante, y no promete aprobar nada.
Contenido con licencia <a href="https://creativecommons.org/licenses/by-nc-sa/4.0/deed.es">CC BY-NC-SA 4.0</a>.</p>
<p><a href="{raiz}aviso-legal/">Aviso legal</a> · <a href="{raiz}privacidad/">Privacidad</a> · Esta web no usa cookies.</p>
</footer>
</body>
</html>
"""
    destino = DOCS / ruta
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(doc)


def md_a_html(texto):
    return markdown.markdown(texto, extensions=["tables", "fenced_code", "sane_lists"])


def boton_lista(oferta):
    url = CONFIG[f"tally_{oferta}"]
    if not url:
        return '<p class="aviso">Formulario pendiente de crear.</p>'
    return (f'<p><a class="boton" id="alta" href="{url}?Oferta={oferta}" '
            f'data-goatcounter-click="alta-{oferta}">Apuntarme a la lista de espera</a></p>\n'
            # Pasa a Tally la oferta concreta que se pulsó (p. ej. ?oferta=tai-pack) y el origen (?ref=)
            '<script>(function(){var q=new URLSearchParams(location.search),a=document.getElementById("alta");'
            'var o=q.get("oferta"),r=q.get("ref")||document.referrer;if(!a)return;var u=new URL(a.href);'
            'if(o){u.searchParams.set("Oferta",o);a.dataset.goatcounterClick="alta-"+o;}'
            'if(r){u.searchParams.set("Origen",r.slice(0,80));}a.href=u.toString();})();</script>')


# ---------------------------------------------------------------- páginas
def portada():
    pagina("index.html", "Inicio", CONFIG["lema"], f"""
<h1>{CONFIG['sitio']}</h1>
<p class="entradilla">{CONFIG['lema']}. Sin respuestas «de memoria»: cada solución lleva la orden que se ejecutó y su salida real.</p>
<div class="puertas">
<a class="puerta" href="tai/"><h2>Opositores al TAI</h2><p>Supuestos prácticos de los bloques II y IV resueltos y comprobados en máquina. Uno completo, gratis.</p></a>
<a class="puerta" href="fp/"><h2>Alumnos de SMR y ASIR</h2><p>Prácticas Linux de redes que se corrigen solas: rutas, VLAN y más.</p></a>
</div>
""")


def tai():
    pagina("tai/index.html", "Supuesto práctico TAI bloques II y IV resuelto",
           "Supuesto práctico del TAI (bloques II y IV) gratis, con cada respuesta comprobada ejecutando órdenes reales.", """
<h1>Supuesto práctico del TAI, bloques II y IV, comprobado en máquina</h1>
<p class="entradilla">20 preguntas y 3 de reserva sobre redes, Linux, DNS, DHCP, cortafuegos, RAID y SQL. En cada solución ves <strong>la orden que se ejecutó y lo que respondió la máquina</strong>, no solo la letra.</p>
<div class="ejemplo">
<p class="etiqueta">Así es cada solución (pregunta 13, cortafuegos)</p>
<p>Un técnico de Sevilla (10.20.70.15) intenta entrar por SSH a un servidor cuyo cortafuegos solo admite SSH desde 10.20.0.0/18. ¿Qué ocurre?</p>
<pre>madrid# conectar a 10.20.1.10:22 desde 10.20.5.5 (Madrid)
Conexión establecida
tiempo: 0.00 s

sevilla# conectar a 10.20.1.10:22 desde 10.20.70.15 (Sevilla)
ConnectionRefusedError [Errno 111] Connection refused
tiempo: 0.00 s

srv# iptables -L INPUT -v -n --line-numbers   (fragmento)
num   pkts bytes target     prot opt in     out     source               destination
3        1    60 ACCEPT     6    --  *      *       10.20.0.0/18         0.0.0.0/0            tcp dpt:22
4        1    60 REJECT     6    --  *      *       0.0.0.0/0            0.0.0.0/0            tcp dpt:22 reject-with icmp-port-unreachable</pre>
<p>Salida real, sin editar salvo el recorte. El rechazo es inmediato y el contador de la regla 4 (REJECT) sube a 1: lo dice la máquina, no el autor.</p>
</div>
<p><a class="boton" href="supuesto-01/" data-goatcounter-click="ver-supuesto">Hacer el supuesto gratis</a>
<a class="boton secundario" href="soluciones-01/">Ver soluciones</a></p>
<ul class="nota">
<li>✔ 23 de 23 respuestas comprobadas en máquina, y comprobadas otra vez de forma automática en cada cambio.</li>
<li>Errores encontrados y corregidos: <a href="../erratas/">fe de erratas pública</a>.</li>
<li>Plazo de inscripción al TAI de la convocatoria de 2026: hasta el 29 de diciembre de 2026 (BOE de 26-11-2026).</li>
</ul>

<section class="oferta">
<h2>¿Qué te ayudaría más a preparar el supuesto?</h2>
<p>Estamos preparando más material. Pulsa el que te interese: así sabemos qué hacer primero. Nada está a la venta todavía.</p>
<div class="puertas">
<div class="puerta"><h2>Pack de 10 supuestos</h2><p>200 preguntas de los bloques II y IV, cada respuesta comprobada en máquina, con la salida a la vista y por qué fallan las otras opciones.</p><p><a class="boton" href="lista/?oferta=tai-pack" data-goatcounter-click="lo-quiero-tai-pack">Me interesa</a></p></div>
<div class="puerta"><h2>Supuestos sueltos</h2><p>Elige solo los temas que te cuestan (cortafuegos, DNS, RAID, SQL...). Un supuesto de 20 preguntas.</p><p><a class="boton" href="lista/?oferta=tai-suelto" data-goatcounter-click="lo-quiero-tai-suelto">Me interesa</a></p></div>
<div class="puerta"><h2>Simulador con corrección</h2><p>Haz el supuesto en la web con el reloj del examen y la penalización de −1/3, y ve tu nota y tus fallos al momento.</p><p><a class="boton" href="lista/?oferta=tai-simulador" data-goatcounter-click="lo-quiero-tai-simulador">Me interesa</a></p></div>
<div class="puerta"><h2>Dudas resueltas por escrito</h2><p>Manda tu duda de los bloques II y IV y recibe la respuesta comprobada en máquina en menos de 48 horas.</p><p><a class="boton" href="lista/?oferta=tai-dudas" data-goatcounter-click="lo-quiero-tai-dudas">Me interesa</a></p></div>
</div>
<p class="nota">En la lista de espera te preguntamos cuánto pagarías tú: así decidimos el precio con datos.</p>
</section>
""")
    pagina("tai/lista/index.html", "Lista de espera: pack de supuestos TAI",
           "Apúntate a la lista de espera del pack de supuestos del TAI.", f"""
<h1>Todavía no está a la venta</h1>
<p class="entradilla">Lo estamos preparando para que esté listo antes de mediados de enero. Si te apuntas, te aviso por email cuando salga.</p>
<p class="nota">Solo saldrá si hay interés suficiente. Si no sale, te lo diré por email y borraré tus datos.</p>
{boton_lista('tai')}
<p>Mientras tanto, el <a href="../supuesto-01/">supuesto n.º 1</a> es gratis y completo.</p>
""")


def fp():
    pagina("fp/index.html", "Prácticas Linux de redes con autocorrección",
           "Prácticas Linux de redes para SMR y ASIR que se corrigen solas: rutas estáticas, VLAN, OSPF y más.", """
<h1>Prácticas Linux de redes que se corrigen solas</h1>
<p class="entradilla">Para SMR y ASIR. Cada práctica monta una red virtual dentro de tu Linux (sin máquinas virtuales extra) y un script te corrige con pistas: <code>sudo ./lab.sh comprobar</code>.</p>
<p class="nota">Salida real de <code>comprobar</code> con un error a propósito: a r3 le falta la ruta por defecto (fragmento).</p>
<pre>3. Tablas de enrutamiento
  [OK]    r1: ruta por defecto hacia r2
  [FALLO] r3: ruta por defecto hacia r2
          Pista: r3 solo tiene una salida: su ruta por defecto apunta a r2 (10.0.23.1)

4. Conectividad
  [OK]    pc1 hace ping a su puerta de enlace
  [FALLO] pc1 hace ping a r3 (10.0.23.2)
          Pista: El eco necesita ida y vuelta: ¿sabe r3 volver a 192.168.10.0/24?
  [FALLO] pc3 hace ping a pc1
          Pista: Comprueba la vuelta: rutas de pc3, r3 y r2

Resultado: 17 de 22 comprobaciones superadas. Nota orientativa: 7.7 / 10</pre>
<h2>Gratis</h2>
<ul>
<li><strong>Práctica 1.</strong> Enrutamiento estático entre dos sedes.</li>
<li><strong>Práctica 2.</strong> VLAN 802.1Q y enrutamiento entre VLAN.</li>
<li><strong>Práctica 3.</strong> OSPF de área única entre tres sedes, con FRRouting (incluye una avería para ver cómo OSPF busca otro camino).</li>
</ul>
<p><a class="boton" href="../descargas/practicas-linux.zip" data-goatcounter-click="descarga-fp">Descargar las prácticas (zip)</a></p>
<p class="nota">Probadas en Ubuntu 24.04. Necesitas un Linux con permisos de administrador (VirtualBox, PC o WSL2).</p>
<section class="oferta">
<h2>Pack de 40 prácticas Linux de redes y servicios</h2>
<ul><li>OSPF multiárea, DHCP, DNS, NAT, cortafuegos, servicios y más.</li><li>Todas con autocorrección, solución explicada y errores típicos.</li></ul>
<p><a class="boton" href="lista/" data-goatcounter-click="lo-quiero-fp">Lo quiero</a></p>
</section>
""")
    pagina("fp/lista/index.html", "Lista de espera: pack de prácticas Linux",
           "Apúntate a la lista de espera del pack de prácticas Linux.", f"""
<h1>Todavía no está a la venta</h1>
<p class="entradilla">Si te apuntas, te aviso por email cuando salga el pack.</p>
<p class="nota">Solo saldrá si hay interés suficiente. Si no sale, te lo diré por email y borraré tus datos.</p>
{boton_lista('fp')}
""")


def supuesto_paginas():
    base = RAIZ / "tai" / "supuesto-01"
    for origen, ruta, titulo, desc in [
        ("supuesto.md", "tai/supuesto-01/index.html", "Supuesto práctico n.º 1 TAI (bloques II y IV)",
         "Enunciado y 20 preguntas del supuesto práctico n.º 1 del TAI, bloques II y IV."),
        ("soluciones.md", "tai/soluciones-01/index.html", "Soluciones del supuesto n.º 1 TAI con evidencias",
         "Soluciones del supuesto práctico n.º 1 del TAI con la orden ejecutada y su salida real en cada respuesta.")]:
        texto = (base / origen).read_text()
        texto = texto.replace("`soluciones.md`", "[la página de soluciones](../soluciones-01/)")
        cuerpo = md_a_html(texto)
        if origen == "supuesto.md":
            cuerpo += (f'<div class="solo-imprimir"><h2>Soluciones y más supuestos</h2>'
                       f'<p>Soluciones con la orden ejecutada y su salida real: {CONFIG["url"]}tai/soluciones-01/</p>'
                       f'<p>Más material para el supuesto práctico del TAI: {CONFIG["url"]}tai/</p>'
                       f'<p>Erratas y dudas: {CONFIG["email"]}</p></div>'
                       '<p><a class="boton secundario" href="../../descargas/supuesto-tai-01.pdf" '
                       'data-goatcounter-click="descarga-pdf-tai-01">Descargar en PDF</a></p>')
        pagina(ruta, titulo, desc, cuerpo)


def erratas():
    pagina("erratas/index.html", "Fe de erratas", "Errores encontrados en el material y su corrección.", """
<h1>Fe de erratas</h1>
<p>Si encuentras un error o una pregunta discutible, escríbenos y lo comprobamos en máquina. Respondemos por escrito en menos de 48 horas.</p>
<table><thead><tr><th>Fecha</th><th>Material</th><th>Error</th><th>Corrección</th></tr></thead>
<tbody><tr><td colspan="4">Sin erratas comunicadas por ahora.</td></tr></tbody></table>
""")


def legales():
    extra_lssi = "" if CONFIG["nif"].startswith("[") else (
        f"<li>NIF: {CONFIG['nif']}</li>\n<li>Domicilio: {CONFIG['domicilio']}</li>\n")
    pagina("privacidad/index.html", "Política de privacidad", "Política de privacidad.", f"""
<h1>Política de privacidad</h1>
<p><strong>Responsable:</strong> {CONFIG['responsable']}. Contacto: {CONFIG['email']}.</p>
<p><strong>Qué datos y para qué.</strong> Solo si te apuntas a una lista de espera: tu email y tus respuestas al formulario. Se usan para avisarte cuando salga el pack y enviarte novedades de esta biblioteca de prácticas. Nada más.</p>
<p><strong>Base legal.</strong> Tu consentimiento, que das marcando la casilla del formulario (art. 6.1.a del RGPD). Puedes retirarlo cuando quieras.</p>
<p><strong>Quién más los trata.</strong> El formulario es de Tally BV (Bélgica, UE), que actúa como encargado del tratamiento. No se venden ni se ceden datos a terceros.</p>
<p><strong>Cuánto tiempo.</strong> Hasta que te des de baja o hasta 12 meses después del último envío, lo que ocurra antes.</p>
<p><strong>Tus derechos.</strong> Acceso, rectificación, supresión, oposición, limitación y portabilidad, escribiendo a {CONFIG['email']}. Si no te atendemos bien, puedes reclamar ante la Agencia Española de Protección de Datos (aepd.es).</p>
<p><strong>Estadísticas.</strong> Esta web cuenta visitas con GoatCounter, que no usa cookies ni guarda nada en tu navegador y no identifica a personas.</p>
""")
    pagina("aviso-legal/index.html", "Aviso legal", "Aviso legal.", f"""
<h1>Aviso legal</h1>
<p>Datos del titular:</p>
<ul>
<li>Titular: {CONFIG['responsable']}</li>
{extra_lssi}<li>Email de contacto: {CONFIG['email']}</li>
</ul>
<p>El material es de elaboración propia. Los supuestos usan organismos y datos ficticios y no reproducen exámenes oficiales. Las marcas citadas pertenecen a sus dueños y se mencionan solo como referencia técnica.</p>
<p>El contenido se ofrece con licencia CC BY-NC-SA 4.0 y los scripts con licencia MIT. Se revisa con cuidado, pero puede contener errores: si encuentras uno, escríbenos y se publicará en la fe de erratas.</p>
""")


def descargas():
    zipf = DOCS / "descargas" / "practicas-linux.zip"
    zipf.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zipf, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted((RAIZ / "practicas").rglob("*")):
            if f.is_file() and f.name not in ("verificacion.md",):
                info = zipfile.ZipInfo(str(Path("practicas-linux") / f.relative_to(RAIZ / "practicas")))
                info.external_attr = (0o755 if f.suffix == ".sh" else 0o644) << 16
                info.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(info, f.read_bytes())


def main():
    shutil.copy(RAIZ / "herramientas" / "estilos.css", DOCS / "estilos.css")
    portada(); tai(); fp(); supuesto_paginas(); legales(); erratas(); descargas(); mapa_del_sitio()
    faltan = [k for k in ("goatcounter", "tally_tai", "tally_fp") if not CONFIG[k]]
    faltan += [k for k in ("responsable", "email") if CONFIG[k].startswith("[")]
    print("Web construida en docs/.", "PENDIENTE antes de publicar: " + ", ".join(faltan) if faltan else "Lista para publicar.")


if __name__ == "__main__":
    main()
