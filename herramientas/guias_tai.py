"""Guías del TAI (páginas de búsqueda) generadas a partir de la evidencia de tai/guias/verificar_guias.py.

Cada número y cada salida de orden sale del JSON de evidencias, no del texto. Si alguna
comprobación no dio OK, la guía no se construye (decisión de 11-dic-2026: nada sin prueba real).
Lo llama construir_web.py; también se puede ejecutar solo: python3 herramientas/guias_tai.py
"""
import html
import json
import re
from pathlib import Path

EVID = Path(__file__).resolve().parent.parent / "tai" / "guias" / "evidencias"

FUENTES = {
    2026: "https://oposicionesgratis.com/temario/tai/examenes/2026-libre-A-supuesto-2",
    2024: "https://forjatic.es/testic-2/tai-ingreso-libre-oep-2024-segundo-ejercicio-bloque-iv/",
    2023: "https://oposicionesgratis.com/temario/tai/examenes/2023-libre-supuesto-2",
    2019: "https://forjatic.es/testic-2/tai-ingreso-libre-oep-2019-segundo-ejercicio-bloque-iv/",
}
GUIAS = [  # (ruta, título corto) para enlazarlas entre sí y desde /tai/
    ("tai/subnetting-ejercicios-resueltos/", "Subnetting para el supuesto del TAI: 8 ejercicios resueltos"),
    ("tai/comandos-linux-red/", "Órdenes de Linux de red que caen en el supuesto"),
    ("tai/puertos-y-protocolos-seguros/", "Puertos y protocolos seguros: tabla comprobada"),
    ("tai/comandos-docker/", "Órdenes de Docker del supuesto: stop, kill, rm y volúmenes"),
]
EVIDENCIA_DE = {"tai/comandos-docker/": "docker"}  # guías cuya evidencia solo se genera en GitHub Actions


def guias_disponibles():
    return [(r, t) for r, t in GUIAS if r not in EVIDENCIA_DE or (EVID / f"{EVIDENCIA_DE[r]}.json").exists()]


class GuiaSinEvidencia(Exception):
    pass


def cargar(nombre):
    datos = json.loads((EVID / f"{nombre}.json").read_text())
    malos = [e["id"] for e in datos["ejemplos"] if not e["ok"]]
    if malos:
        raise GuiaSinEvidencia(f"{nombre}: comprobaciones en FALLO {malos}; vuelve a ejecutar verificar_guias.py")
    return datos["entorno"], {e["id"]: e for e in datos["ejemplos"]}


def pre(texto):
    return f"<pre><code>{html.escape(texto)}</code></pre>"


def fecha_es(iso):
    a, m, d = iso.split("-")
    return f"{d}-{m}-{a}"


def fuentes_examenes():
    return ", ".join(f'<a href="{u}" rel="nofollow">{a}</a>' for a, u in sorted(FUENTES.items()))


def cierre(slug):
    """Bloque final: supuesto gratis + lista de espera + otras guías."""
    otras = "".join(f'<li><a href="../../{r}">{t}</a></li>' for r, t in guias_disponibles() if slug not in r)
    return f"""
<section class="oferta">
<h2>Ponlo a prueba en un supuesto completo, gratis</h2>
<p>El supuesto n.º 1 de los bloques II y IV tiene 20 preguntas y 3 de reserva, con cada solución comprobada en máquina y explicada. Sin registrarte.</p>
<p><a class="boton" href="../supuesto-01/" data-goatcounter-click="guia-{slug}-a-supuesto">Hacer el supuesto n.º 1</a></p>
<p class="nota">¿Quieres que te avisemos cuando salgan más supuestos comprobados? <a href="../lista/" data-goatcounter-click="guia-{slug}-a-lista">Apúntate a la lista de espera</a> (solo un email, sin spam y te das de baja cuando quieras).</p>
</section>
<h2>Otras guías del supuesto</h2>
<ul>{otras}<li><a href="../como-es-el-supuesto-practico/">Cómo es el supuesto práctico según el BOE</a></li></ul>
"""


def entradilla(entorno, extra):
    return (f'<p class="entradilla">Revisado el {fecha_es(entorno["fecha"])}. Cada resultado de esta página se ha '
            f'comprobado ejecutándolo en una máquina Linux ({html.escape(entorno["iproute2"].split(",")[1].strip())}, '
            f'{html.escape(entorno["openssl"].split("(")[0].strip())}); las salidas que ves son reales, solo recortadas. '
            f'{extra}</p>')


# ------------------------------------------------------------------ subnetting
def subnetting(pagina):
    entorno, e = cargar("subnetting")
    h20, p25, t4, m500 = e["hosts-20"], e["primera-25"], e["tercera-de-4"], e["mascara-500"]
    pert, vlsm, res, wc = e["pertenece"], e["vlsm"], e["resumen"], e["wildcard"]

    def linea_ip(ej):
        return re.sub(r"\\\s+valid_lft.*", "", ej["salida"].splitlines()[0]).strip()

    filas_vlsm = "".join(f"<tr><td>{f['nombre']}</td><td>{f['hosts']}</td><td>{f['subred']}</td>"
                         f"<td>{f['mascara']}</td><td>{f['utiles']}</td><td>{f['difusion']}</td></tr>"
                         for f in vlsm["filas"])
    cuerpo = f"""
<h1>Subnetting para el supuesto del TAI: 8 ejercicios resueltos y comprobados</h1>
{entradilla(entorno, "Los cálculos se hacen con el módulo <code>ipaddress</code> de Python y, además, se configura la dirección en una interfaz real para que el núcleo de Linux calcule la difusión por su cuenta.")}

<h2>Por qué merece la pena dominarlo</h2>
<p>En el supuesto de los bloques II y IV del examen de mayo de 2026 hubo <strong>3 preguntas seguidas de subredes</strong> sobre la misma red /20, y el cálculo de subredes también aparece en los supuestos II+IV de 2019, 2023 y 2024 según las transcripciones publicadas ({fuentes_examenes()}). Son preguntas que no dependen de memoria: si sabes el método, aciertas con cualquier número. Y como cada error resta un tercio, un fallo por despiste sale caro.</p>

<h2>El método en tres pasos</h2>
<ol>
<li><strong>Cuántas direcciones tiene el bloque:</strong> 2 elevado a (32 − prefijo). Una /20 tiene 2<sup>12</sup> = 4.096 direcciones.</li>
<li><strong>Dónde está el «octeto interesante»:</strong> el que no es 255 ni 0 en la máscara. En una /20 (255.255.240.0) es el tercero, y los bloques avanzan de 256 − 240 = 16 en 16.</li>
<li><strong>Red y difusión:</strong> la red es el múltiplo del salto que queda por debajo de la IP; la difusión, la siguiente red menos uno. Equipos útiles = direcciones − 2.</li>
</ol>

<h2>Ejercicio 1. Equipos y difusión de una /20</h2>
<p><strong>Enunciado:</strong> te asignan la red {h20['red']}. ¿Cuántos equipos admite y cuál es su dirección de difusión?</p>
<p><strong>Solución:</strong> 2<sup>12</sup> − 2 = <strong>{format(h20['hosts'], ',').replace(',', '.')}</strong> equipos. El tercer octeto avanza de 16 en 16 (32, 48…), así que la red acaba justo antes de .48.0: difusión <strong>{h20['difusion']}</strong>. Rango útil: {h20['primera']} a {h20['ultima']}.</p>
<p>Comprobado: al dar a una interfaz la IP {h20['primera']}/20 con <code>brd +</code>, Linux calcula la misma difusión:</p>
{pre(linea_ip(h20))}

<h2>Ejercicio 2. La primera /25 dentro de una /20</h2>
<p><strong>Enunciado:</strong> la VLAN de oficina usa la primera subred con máscara /25 de {p25['red']}. ¿Dirección de red y de difusión?</p>
<p><strong>Solución:</strong> la primera subred empieza donde empieza la red grande: <strong>{p25['subred']}</strong>. Una /25 tiene 128 direcciones, así que la difusión es <strong>{p25['difusion']}</strong>. De una /20 salen 2<sup>25−20</sup> = {p25['n_subredes']} subredes /25.</p>
{pre(linea_ip(p25))}

<h2>Ejercicio 3. La tercera de cuatro subredes iguales</h2>
<p><strong>Enunciado:</strong> divide {t4['red']} en 4 subredes del mismo tamaño. ¿Cuál es la tercera y su máscara?</p>
<p><strong>Solución:</strong> 4 subredes = 2<sup>2</sup>, así que el prefijo sube 2 bits: /23. Cada /23 ocupa {t4['salto']} valores del tercer octeto. Las cuatro son {", ".join(t4['subredes'])}. La tercera es <strong>{t4['tercera']}</strong>, máscara <strong>{t4['mascara']}</strong>, difusión {t4['difusion']}. Error típico: contar la primera como «la 0» y dar la cuarta.</p>
{pre(linea_ip(t4))}

<h2>Ejercicio 4. La máscara mínima para {m500['hosts_pedidos']} equipos</h2>
<p><strong>Solución:</strong> busca la potencia de 2 que, menos 2, llegue a {m500['hosts_pedidos']}. Con /{m500['prefijo'] + 1} caben {m500['caben_uno_mas']} (no basta); con <strong>/{m500['prefijo']} ({m500['mascara']})</strong> caben {m500['caben']}.</p>

<h2>Ejercicio 5. ¿Pertenece la IP a la red?</h2>
<p><strong>Enunciado:</strong> ¿están {pert['ip']} y {pert['otra']} dentro de {pert['red']}?</p>
<p><strong>Solución:</strong> una /22 avanza de 4 en 4 en el tercer octeto, así que la red va de {pert['rango']}. {pert['ip']} <strong>{"sí" if pert['pertenece'] else "no"}</strong> pertenece; {pert['otra']} <strong>{"sí" if pert['otra_pertenece'] else "no"}</strong> (está en la /22 siguiente).</p>

<h2>Ejercicio 6. VLSM: repartir una /24 entre departamentos</h2>
<p><strong>Enunciado:</strong> reparte {vlsm['red']} entre {", ".join(f"{f['nombre'][0].lower() + f['nombre'][1:]} ({f['hosts']} equipos)" for f in vlsm['filas'])}, sin desperdiciar más de lo necesario.</p>
<p><strong>Método:</strong> ordena de mayor a menor y asigna a cada uno la máscara más pequeña en la que quepa, empezando justo donde terminó el anterior. Así nunca se solapan.</p>
<table><thead><tr><th>Departamento</th><th>Pide</th><th>Subred</th><th>Máscara</th><th>Útiles</th><th>Difusión</th></tr></thead>
<tbody>{filas_vlsm}</tbody></table>
<p>Queda libre {vlsm['sobrante']} para crecer. Comprobado: ninguna subred se solapa con otra y todas están dentro de {vlsm['red']}.</p>

<h2>Ejercicio 7. Sumarizar rutas</h2>
<p><strong>Enunciado:</strong> un router tiene rutas a {", ".join(res['redes'])}. ¿Qué única ruta las resume?</p>
<p><strong>Solución:</strong> son 4 redes /24 consecutivas que empiezan en un múltiplo de 4 (el 4), así que caben exactamente en una /22: <strong>{res['resumen'][0]}</strong>. Si empezaran en 5, no se podría resumir en una sola ruta sin incluir redes ajenas.</p>

<h2>Ejercicio 8. Máscara comodín (wildcard) para ACL y OSPF</h2>
<p><strong>Solución:</strong> la wildcard es 255.255.255.255 menos la máscara. Para {wc['red']} (máscara {wc['mascara']}) es <strong>{wc['wildcard']}</strong>.</p>

<h2>Trucos para el examen</h2>
<ul>
<li>Apréndete la tabla de saltos: del /17 al /24 el tercer octeto avanza de 128, 64, 32, 16, 8, 4, 2 y 1; del /25 al /30 el cuarto octeto avanza de 128, 64, 32, 16, 8 y 4.</li>
<li>Comprueba siempre que la red que das es múltiplo del salto: 172.20.44.0/23 sí (44 es par); 172.20.45.0/23 no es una red, es parte de la anterior.</li>
<li>Si te piden «direcciones» son todas; si piden «equipos» o «hosts», resta 2 (salvo /31 y /32, que no suelen salir).</li>
</ul>
{cierre("subnetting")}
"""
    pagina("tai/subnetting-ejercicios-resueltos/index.html",
           "Subnetting TAI: 8 ejercicios resueltos y comprobados",
           "Ejercicios de subnetting tipo supuesto práctico del TAI (bloque IV): equipos, difusión, VLSM, sumarización y wildcard, con el método paso a paso y comprobados en Linux.",
           cuerpo)


# ------------------------------------------------------------------ Linux
def linux(pagina):
    entorno, e = cargar("linux")

    def tcpdump_corto(s):
        return "\n".join(re.sub(r", (seq|ack|win|options).*", "", l) for l in s.splitlines())

    cuerpo = f"""
<h1>Órdenes de Linux de red que caen en el supuesto del TAI</h1>
{entradilla(entorno, "El escenario es una red de prueba con tres máquinas: un servidor web (10.50.1.10), un router y un servidor de base de datos (10.50.2.30) con un servicio escuchando en el puerto 3306.")}

<h2>Por qué esta página</h2>
<p>En el supuesto II+IV del examen de mayo de 2026, 7 de las 20 preguntas pedían elegir la orden de Linux adecuada para una tarea (ver rutas, arrancar un servicio con systemd, consultar el cortafuegos, probar un puerto, listar puertos en escucha o hacer una copia con tar) y otras 3 eran órdenes de Docker. También hubo órdenes de Linux en los de 2019, 2023 y 2024 según las transcripciones publicadas ({fuentes_examenes()}). Las opciones suelen parecerse mucho, así que no basta con «sonarte»: hay que saber qué hace cada una.</p>

<pre class="diagrama"><code>web (10.50.1.10) ──── router (10.50.1.1 | 10.50.2.1) ──── db (10.50.2.30:3306)</code></pre>

<h2>1. Ver la tabla de rutas: <code>ip route</code></h2>
<p>La orden moderna es <code>ip route</code> (o <code>ip r</code>). <code>route -n</code> y <code>netstat -rn</code> hacen lo mismo, pero vienen del paquete antiguo net-tools, que muchas distribuciones ya no instalan.</p>
{pre("$ " + e['ip-route']['orden'] + "\n" + e['ip-route']['salida'])}

<h2>2. Qué ruta usa de verdad el núcleo para un destino: <code>ip route get</code></h2>
<p>Si te preguntan por la ruta efectiva (interfaz y siguiente salto) hacia una IP concreta, la respuesta es <code>ip route get IP</code>: el núcleo hace la misma consulta que para un paquete real. Fíjate en «via» (siguiente salto), «dev» (interfaz) y «src» (IP de origen que usará).</p>
{pre("$ " + e['ip-route-get']['orden'] + "\n" + e['ip-route-get']['salida'])}

<h2>3. Qué puertos están en escucha: <code>ss -tlnp</code></h2>
<p><code>-t</code> TCP, <code>-l</code> solo en escucha, <code>-n</code> números en vez de nombres y <code>-p</code> el proceso (necesita root para ver procesos de otros usuarios). <code>netstat -tlnp</code> es el equivalente antiguo.</p>
{pre("$ " + e['ss-tlnp']['orden'] + "\n" + e['ss-tlnp']['salida'])}

<h2>4. Probar un puerto TCP sin el cliente de la aplicación: <code>nc -zv</code></h2>
<p>Para saber si llegas al puerto 3306 sin instalar el cliente de MySQL, basta con abrir una conexión TCP: <code>nc -zv IP PUERTO</code> (<code>-z</code> solo conecta, <code>-v</code> dice el resultado). Un <code>ping</code> no sirve: comprueba ICMP (capa 3), no el puerto (capa 4).</p>
{pre("$ " + e['nc-abierto']['orden'] + "\n" + e['nc-abierto']['salida'] + "\n$ " + e['nc-cerrado']['orden'] + "\n" + e['nc-cerrado']['salida'])}
<p>Si no hay <code>nc</code>, bash lo hace solo con su pseudo-fichero <code>/dev/tcp</code>:</p>
{pre("$ " + e['dev-tcp']['orden'] + "\n" + e['dev-tcp']['salida'])}

<h2>5. Ver el saludo en tres pasos con <code>tcpdump</code></h2>
<p>Capturando en el servidor mientras el web se conecta se ven las tres banderas del establecimiento TCP: SYN (<code>[S]</code>), SYN-ACK (<code>[S.]</code>) y ACK (<code>[.]</code>). <code>-nn</code> evita traducir IP y puertos a nombres.</p>
{pre("$ " + e['tcpdump']['orden'] + "\n" + tcpdump_corto(e['tcpdump']['salida']))}

<h2>6. Tabla ARP: <code>ip neigh</code></h2>
<p>Muestra qué MAC corresponde a cada IP vecina (lo que antes daba <code>arp -n</code>). «REACHABLE» indica que se confirmó hace poco.</p>
{pre("$ " + e['ip-neigh']['orden'] + "\n" + e['ip-neigh']['salida'])}

<h2>7. Cortafuegos: DROP y REJECT no fallan igual</h2>
<p>Una pregunta clásica de diagnóstico: si el cortafuegos <strong>descarta</strong> (DROP), el cliente no recibe nada y espera hasta agotar el tiempo; si <strong>rechaza</strong> (REJECT), recibe una respuesta y falla al instante con «Connection refused». Lo comprobamos poniendo cada regla en el router:</p>
{pre("# en el router\n" + e['drop']['regla'] + "\n# en web\n$ " + e['drop']['orden'] + "\n" + e['drop']['salida'])}
<p>Tardó {e['drop']['segundos']} s (el límite de espera que le dimos).</p>
{pre("# en el router\n" + e['reject']['regla'] + "\n# en web\n$ " + e['reject']['orden'] + "\n" + e['reject']['salida'])}
<p>Tardó {e['reject']['segundos']} s. Por eso «Connection refused» también puede significar «el servicio no está escuchando», como en el ejemplo del puerto 3307: el síntoma es el mismo y hay que mirar <code>ss</code> en el servidor para distinguirlo. En sistemas Red Hat el cortafuegos se gestiona normalmente con <code>firewall-cmd</code> (firewalld), que por debajo usa nftables.</p>

<h2>8. Copia de seguridad .tar.gz y cómo comprobarla</h2>
<p><code>-c</code> crear, <code>-z</code> comprimir con gzip, <code>-f</code> el nombre del fichero (va justo detrás de la f). Para ver qué contiene sin extraerla, <code>-t</code>; para restaurar, <code>-x</code>. Una copia que no has probado a restaurar no es una copia: nosotros la extrajimos y comparamos el contenido.</p>
{pre("$ " + e['tar']['orden'] + "\n$ " + e['tar']['listar'] + "\n" + e['tar']['salida'])}
{cierre("comandos-linux")}
"""
    pagina("tai/comandos-linux-red/index.html",
           "Comandos de Linux de red para el supuesto del TAI, comprobados",
           "ip route, ip route get, ss, nc, tcpdump, ip neigh, DROP frente a REJECT y tar: las órdenes de Linux que caen en el supuesto TAI bloque IV, con salida real.",
           cuerpo)


# ------------------------------------------------------------------ puertos
def puertos(pagina):
    entorno, e = cargar("puertos")
    filas = "".join(f"<tr><td>{f['puerto']}</td><td>{f['proto'].upper()}</td><td>{html.escape(f['nombre'])}</td>"
                    f"<td>{'Sí' if f['seguro'] else 'No'}</td></tr>" for f in e["tabla"]["filas"])
    cuerpo = f"""
<h1>Puertos y protocolos seguros para el supuesto del TAI</h1>
{entradilla(entorno, "La tabla de puertos se ha contrastado con el registro de servicios del sistema (<code>/etc/services</code>, que sigue el registro oficial de la IANA) y la parte de TLS, con servidores y clientes reales de OpenSSL.")}

<h2>Por qué esta página</h2>
<p>En el supuesto II+IV de mayo de 2026 se preguntó qué puerto estándar de la IANA hay que abrir para IMAP seguro, y las preguntas de puertos, correo seguro y TLS aparecen también en los de 2019, 2023 y 2024 según las transcripciones publicadas ({fuentes_examenes()}). Es memoria pura, pero con trampas: 465 frente a 587, SFTP frente a FTPS, 993 frente a 995.</p>

<h2>Tabla de puertos (comprobada)</h2>
<p>«Cifrado» indica si el protocolo va cifrado por sí mismo en ese puerto. El puerto 587 empieza en claro y pasa a cifrado con STARTTLS; lo marcamos como seguro porque es el puerto de envío recomendado hoy.</p>
<table><thead><tr><th>Puerto</th><th>Protocolo</th><th>Servicio</th><th>Cifrado</th></tr></thead>
<tbody>{filas}</tbody></table>
<p>Comprobado con <code>getent services</code>; por ejemplo:</p>
{pre(chr(10).join("$ getent services " + f['servicio'] + "/" + f['proto'] + chr(10) + f['getent'] for f in e['tabla']['filas'] if f['puerto'] in (465, 993, 995, 990)))}

<h2>Las cuatro trampas que más se repiten</h2>
<ol>
<li><strong>IMAPS 993, POP3S 995.</strong> Truco: en orden alfabético la I va antes que la P, y el 993 antes que el 995. Sin cifrar son el 143 (IMAP) y el 110 (POP3).</li>
<li><strong>465 frente a 587.</strong> Los dos sirven para que un cliente envíe correo autenticado. El 465 usa TLS desde el primer byte (TLS implícito, «submissions» en la IANA desde el RFC 8314); el 587 empieza en claro y sube a TLS con STARTTLS. El 25 es para el correo entre servidores.</li>
<li><strong>SFTP no es FTPS.</strong> SFTP es un subsistema de SSH y va por el puerto <strong>22</strong>. FTPS es el FTP de siempre con TLS: implícito en el <strong>990</strong> o explícito en el 21 con la orden AUTH TLS.</li>
<li><strong>DNS usa UDP y TCP en el 53.</strong> UDP para la mayoría de consultas y TCP para respuestas grandes y transferencias de zona. DNS sobre TLS va por el 853.</li>
</ol>

<h2>TLS: qué versión se negocia y por qué falla</h2>
<p>TLS 1.0 y 1.1 están obsoletos desde el RFC 8996 (marzo de 2021); hoy se usa TLS 1.2 y, mejor, 1.3. Lo comprobamos con un servidor de prueba que solo acepta TLS 1.3. Un cliente normal negocia 1.3:</p>
{pre("$ " + e['tls13']['orden'] + chr(10) + e['tls13']['salida'])}
<p>Un cliente que solo habla TLS 1.2 recibe la alerta «protocol version» (alerta n.º 70) y no conecta:</p>
{pre("$ " + e['tls12-rechazado']['orden'] + chr(10) + e['tls12-rechazado']['salida'])}
<p>Y un certificado autofirmado se reconoce porque el sujeto y el emisor coinciden; un navegador lo marcará como no confiable salvo que lo instales a mano:</p>
{pre("$ " + e['autofirmado']['orden'] + chr(10) + e['autofirmado']['salida'])}
{cierre("puertos")}
"""
    pagina("tai/puertos-y-protocolos-seguros/index.html",
           "Puertos y protocolos seguros para el TAI: tabla comprobada",
           "Tabla de puertos del TAI comprobada con la IANA (IMAPS 993, POP3S 995, 465 y 587, SFTP y FTPS, RDP, LDAPS) y TLS 1.2 frente a 1.3 con salidas reales de OpenSSL.",
           cuerpo)


# ------------------------------------------------------------------ Docker
def docker(pagina):
    if not (EVID / "docker.json").exists():
        print("Guía de Docker omitida: falta tai/guias/evidencias/docker.json (se genera en GitHub Actions).")
        return
    entorno, e = cargar("docker")

    def bloque(*ids):
        return pre("\n".join("$ " + e[i]["orden"] + ("\n" + e[i]["salida"] if e[i].get("salida") else "") for i in ids))

    cuerpo = f"""
<h1>Órdenes de Docker para el supuesto del TAI: stop, kill, rm y volúmenes</h1>
<p class="entradilla">Revisado el {fecha_es(entorno["fecha"])}. Todo lo que ves se ha ejecutado en una máquina limpia de GitHub Actions con Docker {html.escape(entorno.get("docker", ""))}; las salidas son reales, solo recortadas, y se vuelven a comprobar de forma automática en cada cambio.</p>

<h2>Por qué esta página</h2>
<p>En el supuesto II+IV del examen de mayo de 2026 hubo 3 preguntas seguidas de Docker: descargar una imagen, parar un contenedor de inmediato y borrarlo. Docker o Kubernetes salieron en 3 de los 4 supuestos II+IV que hemos revisado según las transcripciones publicadas ({fuentes_examenes()}). Las opciones mezclan órdenes que existen y hacen otra cosa (<code>stop</code> y <code>kill</code>, <code>rm</code> y <code>rmi</code>), así que hay que saber la diferencia exacta.</p>

<h2>1. Descargar una imagen: <code>docker pull</code></h2>
<p><code>docker pull nombre:etiqueta</code> baja la imagen del registro (Docker Hub si no se dice otro) sin arrancar nada. Si no pones etiqueta, usa <code>latest</code>. <code>docker images</code> lista las que tienes en local.</p>
{bloque("pull", "images")}

<h2>2. Arrancar un contenedor y ver los que están en marcha</h2>
<p><code>-d</code> lo deja en segundo plano, <code>--name</code> le pone nombre y <code>-p 8080:80</code> publica el puerto 80 del contenedor en el 8080 de la máquina (primero el de fuera, luego el de dentro). <code>docker ps</code> muestra solo los que están en marcha.</p>
{bloque("run", "ps", "curl")}

<h2>3. Entrar o mirar dentro: <code>docker exec</code> y <code>docker logs</code></h2>
<p><code>docker exec</code> ejecuta una orden dentro de un contenedor que ya está en marcha (con <code>-it ... sh</code> te da una consola). <code>docker logs</code> enseña lo que el proceso escribe por su salida; aquí, la petición que acabamos de hacer.</p>
{bloque("exec", "logs")}

<h2>4. Parar: <code>docker stop</code> frente a <code>docker kill</code></h2>
<p>Es la pregunta con más trampa. <strong><code>docker stop</code></strong> manda SIGTERM, la señal de «termina bien» (la imagen puede cambiarla con la instrucción STOPSIGNAL), y espera (10 s por defecto, <code>-t</code> para cambiarlo); si el proceso no ha terminado, manda SIGKILL. <strong><code>docker kill</code></strong> manda SIGKILL directamente: el proceso muere al instante, sin cerrar nada. Por eso, si te piden interrumpir un contenedor <em>inmediatamente</em>, la respuesta es <code>kill</code>. Lo hemos medido:</p>
<table><thead><tr><th>Orden</th><th>Contenedor</th><th>Tiempo</th><th>Código de salida</th></tr></thead><tbody>
<tr><td><code>{e["stop"]["orden"]}</code></td><td>nginx (termina limpio)</td><td>{e["stop"]["segundos"]} s</td><td>{e["stop"]["codigo"]}</td></tr>
<tr><td><code>{e["stop-ignora-term"]["orden"]}</code></td><td>busybox con un proceso que ignora SIGTERM</td><td>{e["stop-ignora-term"]["segundos"]} s</td><td>{e["stop-ignora-term"]["codigo"]}</td></tr>
<tr><td><code>{e["kill"]["orden"]}</code></td><td>el mismo proceso</td><td>{e["kill"]["segundos"]} s</td><td>{e["kill"]["codigo"]}</td></tr>
</tbody></table>
<p>El código 137 es 128 + 9: el proceso murió por la señal 9 (SIGKILL). Un 0 indica que terminó por su cuenta. <code>docker ps -a</code> enseña también los contenedores parados con ese código:</p>
{bloque("ps-a")}

<h2>5. Borrar: <code>docker rm</code> (contenedores) y <code>docker rmi</code> (imágenes)</h2>
<p><code>docker rm</code> borra contenedores y <code>docker rmi</code>, imágenes. Un contenedor en marcha no se puede borrar sin pararlo antes o sin <code>-f</code>:</p>
{bloque("rm-en-marcha")}
<p>Con los contenedores ya parados, <code>docker rm</code> funciona, y después ya se puede borrar la imagen:</p>
{bloque("rm", "rmi")}

<h2>6. Los datos que deben sobrevivir van en un volumen</h2>
<p>Lo que un contenedor escribe dentro de sí desaparece al borrarlo. Lo que escribe en un volumen (<code>-v nombre:/ruta</code>) se queda. Aquí un contenedor escribe una nota y se borra solo (<code>--rm</code>); otro contenedor nuevo la lee:</p>
{bloque("volumen")}

<h2>Resumen para el examen</h2>
<ul>
<li><code>pull</code> descarga imágenes; <code>run</code> crea y arranca un contenedor; <code>start</code> arranca uno que ya existe.</li>
<li><code>stop</code> = SIGTERM, espera y luego SIGKILL; <code>kill</code> = SIGKILL inmediato (código 137).</li>
<li><code>rm</code> borra contenedores (no en marcha, salvo <code>-f</code>); <code>rmi</code> borra imágenes.</li>
<li><code>ps</code> solo enseña los que están en marcha; <code>ps -a</code>, todos.</li>
<li><code>-p fuera:dentro</code> publica puertos; <code>-v volumen:/ruta</code> guarda datos fuera del contenedor.</li>
</ul>
{cierre("docker")}
"""
    pagina("tai/comandos-docker/index.html",
           "Comandos Docker para el supuesto del TAI, comprobados",
           "docker pull, run, ps, exec, logs, stop frente a kill, rm frente a rmi y volúmenes: las órdenes de Docker que caen en el supuesto TAI bloque IV, con salida real.",
           cuerpo)


def construir(pagina):
    for f in (subnetting, linux, puertos, docker):
        f(pagina)


if __name__ == "__main__":
    import construir_web
    construir_web.main()
