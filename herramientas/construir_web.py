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

import guias_tai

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
    "telegram": "https://t.me/supuestotai_comprobado",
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
    # Canal de Telegram propio (decisión de Izan, 11-dic-2026): solo en las páginas del TAI
    canal = (f'<p>Una pregunta del supuesto, comprobada en máquina, cada lunes, miércoles y viernes en el '
             f'<a href="{CONFIG["telegram"]}" data-goatcounter-click="canal-telegram">canal de Telegram</a>.</p>\n'
             if CONFIG.get("telegram") and ruta.startswith("tai/") else "")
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
{canal}<p><a href="{raiz}aviso-legal/">Aviso legal</a> · <a href="{raiz}privacidad/">Privacidad</a> · Esta web no usa cookies.</p>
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
<li>¿Primera vez? <a href="como-es-el-supuesto-practico/">Cómo es el supuesto práctico según el BOE</a>: tiempo, penalización y nota mínima.</li>
<li>Guías comprobadas de lo que más cae: <a href="subnetting-ejercicios-resueltos/">subnetting</a>, <a href="comandos-linux-red/">órdenes de Linux de red</a> y <a href="puertos-y-protocolos-seguros/">puertos y TLS</a> y <a href="comandos-docker/">Docker</a>.</li>
<li>Plazo de inscripción al TAI de la convocatoria de 2026: hasta el 29 de diciembre de 2026 (BOE de 26-11-2026).</li>
</ul>

<section class="oferta">
<h2>¿Qué te ayudaría más a preparar el supuesto?</h2>
<p>Estamos preparando más material. Pulsa el que te interese: así sabemos qué hacer primero. Nada está a la venta todavía.</p>
<div class="puertas">
<div class="puerta"><h2>Exámenes reales de años anteriores, comprobados en máquina</h2><p>Los supuestos de los bloques II y IV de convocatorias pasadas del TAI, con cada respuesta ejecutada en una máquina de verdad y por qué fallan las otras opciones.</p><p><a class="boton" href="lista/?oferta=examenes-reales" data-goatcounter-click="lo-quiero-tai-examenes-reales">Me interesa</a></p></div>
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


def guia_supuesto():
    pagina("tai/como-es-el-supuesto-practico/index.html",
           "Supuesto práctico del TAI 2026: cómo es y cómo prepararlo",
           "Cómo es el supuesto práctico del TAI según el BOE de 26-11-2026: 20 preguntas, bloques II+III o II+IV, penalización, nota mínima y cómo prepararlo.", """
<h1>Supuesto práctico del TAI: cómo es y cómo prepararlo</h1>
<p class="entradilla">Todo lo que sigue sale de las bases oficiales (<a href="https://www.boe.es/diario_boe/txt.php?id=BOE-A-2026-24839">BOE-A-2026-24839</a>, anexo V, ingreso libre), salvo donde decimos que es nuestra opinión. Actualizado el 11-12-2026.</p>

<h2>El examen en cifras</h2>
<ul>
<li><strong>Plazas:</strong> 1.103 por ingreso libre, de ellas 183 reservadas a personas con discapacidad igual o superior al 33 %.</li>
<li><strong>Un solo ejercicio de 120 minutos</strong> con dos partes, las dos obligatorias y eliminatorias.</li>
<li><strong>Primera parte:</strong> test de hasta 80 preguntas sobre todo el programa, más 5 de reserva.</li>
<li><strong>Segunda parte, el supuesto práctico:</strong> eliges uno de dos supuestos, uno de los bloques <strong>II y III</strong> (tecnología básica y desarrollo) y otro de los bloques <strong>II y IV</strong> (tecnología básica y sistemas y comunicaciones). Cada uno tiene 20 preguntas, más 5 de reserva. Solo contestas uno: si marcas los dos, o ninguno, la segunda parte no se corrige.</li>
<li><strong>Penalización:</strong> cada error resta un tercio de un acierto. Las preguntas en blanco no restan.</li>
<li><strong>Nota:</strong> cada parte va de 0 a 50 y hay que sacar al menos 25 en cada una.</li>
<li><strong>Plazo de solicitud:</strong> 20 días hábiles desde el 27-11-2026; según las webs de preparación, hasta el 29-12-2026. Compruébalo en la sede del INAP antes de confiarte.</li>
</ul>

<h2>Tres detalles de las bases que mucha gente pasa por alto</h2>
<p><strong>1. El supuesto desempata primero.</strong> Si dos personas empatan en la nota total, gana la que tenga más puntuación directa en la segunda parte. Después cuentan los aciertos de la segunda parte y, solo después, los de la primera. Con miles de aspirantes, que dos personas saquen la misma nota es perfectamente posible.</p>
<p><strong>2. El mínimo tiene un suelo conocido.</strong> La Comisión Permanente de Selección fija cuántos aciertos netos hacen falta para el 25, pero las bases dicen que ese mínimo no puede ser inferior al 30 % de la puntuación directa máxima. En un supuesto de 20 preguntas, eso son al menos 6 aciertos netos (aciertos menos un tercio de los errores). El mínimo real lo fija la Comisión y puede ser bastante más alto: no te prepares para el suelo.</p>
<p><strong>3. Arriesgar o dejar en blanco es pura cuenta.</strong> Si cada pregunta tiene 4 opciones (las bases no dicen cuántas; nuestro supuesto usa 4) y contestas al azar, ganas de media 1/4 − 3/4 × 1/3 = 0: ni ganas ni pierdes. Si puedes descartar una opción con seguridad, la media pasa a 1/3 − 2/3 × 1/3 = +1/9 de acierto por pregunta. Si descartas dos, +1/3. Por eso, si de verdad puedes eliminar alguna opción, contestar sale a cuenta.</p>

<h2>Qué entra en el supuesto de los bloques II y IV</h2>
<p>El programa oficial (anexo V, apartado 3) tiene 6 temas en el bloque II y 10 en el bloque IV. Resumidos:</p>
<ul>
<li><strong>Bloque II, tecnología básica:</strong> arquitectura de ordenadores, periféricos, estructuras de datos y ficheros, sistemas operativos (Windows, Unix y Linux, móviles), bases de datos relacionales y NoSQL, e inteligencia artificial e inteligencia de negocio.</li>
<li><strong>Bloque IV, sistemas y comunicaciones:</strong> administración del sistema operativo; bases de datos, almacenamiento, copias de seguridad y virtualización; correo, contenedores y nube; redes de área local; seguridad (criptografía, firma digital, CPD); medios y equipos de comunicaciones; TCP/IP y modelo OSI; Internet y HTTP, HTTPS y TLS; seguridad perimetral y VPN; tipos y dispositivos de redes locales.</li>
</ul>
<p><em>Nuestra opinión, no algo oficial:</em> en un supuesto práctico de estos bloques es razonable esperar preguntas aplicadas a un caso, como calcular subredes y máscaras, decidir qué regla de cortafuegos deja pasar un tráfico, interpretar la salida de una orden de Linux o elegir un nivel de RAID o una política de copias. Es lo que hemos trabajado en el supuesto gratuito.</p>

<h2>Cómo prepararlo</h2>
<ol>
<li><strong>Decide pronto qué supuesto vas a hacer.</strong> II+III premia a quien programa y conoce SQL y desarrollo web; II+IV, a quien administra sistemas y redes. Prepararte los dos a fondo te quita tiempo para el test.</li>
<li><strong>Haz supuestos completos con reloj.</strong> 120 minutos para unas 110 preguntas si contestas también las de reserva: algo más de un minuto por pregunta, y el supuesto pide leer un enunciado largo.</li>
<li><strong>No te quedes en la letra: entiende por qué.</strong> En un supuesto la misma idea aparece con otros números. Si sabes por qué una máscara o una regla es la correcta, la próxima vez no dependes de haber visto la pregunta.</li>
<li><strong>Cuidado con las soluciones sin comprobar.</strong> Las preguntas de redes y sistemas tienen respuestas que se pueden probar. En nuestro supuesto, cada respuesta se ha comprobado ejecutando órdenes reales, y si aun así encontramos un error lo publicamos en la <a href="../../erratas/">fe de erratas</a>.</li>
</ol>

<section class="oferta">
<h2>Empieza por un supuesto de los bloques II y IV gratis</h2>
<p>20 preguntas y 3 de reserva, con cada solución comprobada en máquina y explicada. Sin registrarte.</p>
<p><a class="boton" href="../supuesto-01/" data-goatcounter-click="guia-a-supuesto">Hacer el supuesto n.º 1</a></p>
<p class="nota">¿Te interesan más supuestos así? <a href="../">Mira qué estamos preparando</a>.</p>
</section>
<h2>Guías de los temas que más se repiten</h2>
<ul>
<li><a href="../subnetting-ejercicios-resueltos/">Subnetting: 8 ejercicios resueltos y comprobados</a></li>
<li><a href="../comandos-linux-red/">Órdenes de Linux de red que caen en el supuesto</a></li>
<li><a href="../puertos-y-protocolos-seguros/">Puertos y protocolos seguros: tabla comprobada</a></li>
<li><a href="../comandos-docker/">Órdenes de Docker: stop, kill, rm y volúmenes</a></li>
</ul>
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
<li><strong>Práctica 4.</strong> Servidor DHCP con isc-dhcp-server: rangos, opciones, reserva por MAC y agente relay para otra red.</li>
<li><strong>Práctica 5.</strong> DNS con BIND: zona directa e inversa, servidor secundario con transferencia de zona y dos medidas de seguridad.</li>
<li><strong>Práctica 6.</strong> NAT y cortafuegos con iptables: salida a Internet, publicar un servidor interno (DNAT) y política DROP con estado.</li>
</ul>
<p><a class="boton" href="../descargas/practicas-linux.zip" data-goatcounter-click="descarga-fp">Descargar las prácticas (zip)</a></p>
<p class="nota">Probadas en Ubuntu 24.04. Necesitas un Linux con permisos de administrador (VirtualBox, PC o WSL2).</p>
<section class="oferta">
<h2>Pack de 40 prácticas Linux de redes y servicios</h2>
<ul><li>OSPF multiárea, cortafuegos, servicios y más.</li><li>Todas con autocorrección, solución explicada y errores típicos.</li></ul>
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
                       f'<p>Soluciones con la orden ejecutada y su salida real: <a href="{CONFIG["url"]}tai/soluciones-01/?ref=pdf">{CONFIG["url"]}tai/soluciones-01/</a></p>'
                       f'<p>¿Quieres el supuesto n.º 2 cuando salga? Apúntate a la lista de espera: <a href="{CONFIG["url"]}tai/lista/?ref=pdf">{CONFIG["url"]}tai/lista/</a></p>'
                       f'<p>Guías y más material para el supuesto práctico del TAI: <a href="{CONFIG["url"]}tai/?ref=pdf">{CONFIG["url"]}tai/</a></p>'
                       f'<p>Erratas y dudas: {CONFIG["email"]}</p></div>'
                       '<p><a class="boton secundario" href="../../descargas/supuesto-tai-01.pdf" '
                       'data-goatcounter-click="descarga-pdf-tai-01">Descargar en PDF</a></p>')
        if origen == "soluciones.md":
            cuerpo += ('<section class="oferta"><h2>¿Te ha servido? Hay más en camino</h2>'
                       '<p>Estamos preparando más supuestos de los bloques II y IV comprobados igual que este. '
                       'Si quieres que te avisemos cuando salgan, apúntate: solo un email, sin spam, y te das de baja cuando quieras.</p>'
                       '<p><a class="boton" href="../lista/" data-goatcounter-click="soluciones-a-lista">Avisadme del supuesto n.º 2</a></p>'
                       f'<p>Mientras tanto, subimos una pregunta comprobada cada lunes, miércoles y viernes al '
                       f'<a href="{CONFIG["telegram"]}" data-goatcounter-click="soluciones-a-telegram">canal de Telegram</a>.</p>'
                       '<p class="nota">¿Has visto un error o una respuesta discutible? Escríbenos y lo comprobamos en máquina: '
                       '<a href="../../erratas/">fe de erratas</a>.</p></section>')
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
    portada(); tai(); guia_supuesto(); fp(); supuesto_paginas(); guias_tai.construir(pagina); legales(); erratas(); descargas(); mapa_del_sitio()
    faltan = [k for k in ("goatcounter", "tally_tai", "tally_fp") if not CONFIG[k]]
    faltan += [k for k in ("responsable", "email") if CONFIG[k].startswith("[")]
    print("Web construida en docs/.", "PENDIENTE antes de publicar: " + ", ".join(faltan) if faltan else "Lista para publicar.")


if __name__ == "__main__":
    main()
