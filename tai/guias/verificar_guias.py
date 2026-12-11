#!/usr/bin/env python3
"""Comprueba en máquina cada dato y cada ejemplo de las guías del TAI y guarda la evidencia.

Uso (como root, en Linux con iproute2, iptables, tcpdump, nc de OpenBSD, openssl y tar):
    sudo python3 tai/guias/verificar_guias.py

Escribe tai/guias/evidencias/<guia>.json. Cada entrada lleva «ok»: herramientas/guias_tai.py
se niega a construir una guía si alguna entrada no es OK. Las salidas que se ven en la web
salen de aquí, tal cual las da la máquina (solo recortadas), nunca escritas a mano.
"""
import datetime
import ipaddress
import json
import os
import platform
import shutil
import socket
import subprocess
import tempfile
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
EVID = AQUI / "evidencias"


def sh(orden, ns=None, check=False, timeout=20):
    """Ejecuta una orden (opcionalmente dentro de un namespace) y devuelve (código, salida)."""
    if ns:
        orden = f"ip netns exec {ns} {orden}"
    r = subprocess.run(orden, shell=True, capture_output=True, text=True, timeout=timeout)
    salida = (r.stdout + r.stderr).strip()
    if check and r.returncode:
        raise RuntimeError(f"{orden}\n{salida}")
    return r.returncode, salida


def version(orden):
    return sh(orden)[1].splitlines()[0] if shutil.which(orden.split()[0]) else "no instalado"


# ------------------------------------------------------------------ subredes
def subnetting():
    ej = []

    def ns_brd(cidr_host):
        """Asigna la IP en un namespace con «brd +» y devuelve lo que calcula el kernel."""
        sh("ip netns add guia-sub", check=True)
        try:
            sh("ip link add d0 type veth peer name d1", "guia-sub", check=True)
            sh(f"ip addr add {cidr_host} brd + dev d0", "guia-sub", check=True)
            sh("ip link set d0 up", "guia-sub", check=True)
            _, a = sh("ip -4 -o addr show dev d0", "guia-sub")
            _, r = sh("ip route show dev d0 proto kernel", "guia-sub")
            info = json.loads(sh("ip -j -4 addr show dev d0", "guia-sub")[1])[0]["addr_info"][0]
            return info.get("broadcast"), a, r
        finally:
            sh("ip netns del guia-sub")

    # 1. Hosts y difusión de una /20
    red = ipaddress.ip_network("172.20.32.0/20")
    brd, salida, ruta = ns_brd("172.20.32.1/20")
    ej.append({"id": "hosts-20", "red": str(red), "hosts": red.num_addresses - 2,
               "difusion": str(red.broadcast_address), "primera": str(red.network_address + 1),
               "ultima": str(red.broadcast_address - 1), "maquina_brd": brd,
               "salida": salida + "\n" + ruta,
               "ok": brd == str(red.broadcast_address) and ruta.startswith(str(red))})

    # 2. Primera /25 dentro de la /20
    sub = next(red.subnets(new_prefix=25))
    brd, salida, ruta = ns_brd(f"{sub.network_address + 1}/25")
    ej.append({"id": "primera-25", "red": str(red), "subred": str(sub), "difusion": str(sub.broadcast_address),
               "n_subredes": 2 ** (25 - 20), "maquina_brd": brd, "salida": salida + "\n" + ruta,
               "ok": brd == str(sub.broadcast_address) and ruta.startswith(str(sub))})

    # 3. Tercera de cuatro subredes iguales de una /21
    base = ipaddress.ip_network("172.20.40.0/21")
    cuatro = list(base.subnets(prefixlen_diff=2))
    tercera = cuatro[2]
    brd, salida, ruta = ns_brd(f"{tercera.network_address + 1}/{tercera.prefixlen}")
    ej.append({"id": "tercera-de-4", "red": str(base), "subredes": [str(s) for s in cuatro],
               "tercera": str(tercera), "mascara": str(tercera.netmask), "difusion": str(tercera.broadcast_address),
               "salto": tercera.num_addresses // 256, "maquina_brd": brd, "salida": salida + "\n" + ruta,
               "ok": brd == str(tercera.broadcast_address) and ruta.startswith(str(tercera))})

    # 4. Máscara mínima para 500 equipos
    necesarios = 500
    prefijo = max(p for p in range(1, 31) if 2 ** (32 - p) - 2 >= necesarios)
    ej.append({"id": "mascara-500", "hosts_pedidos": necesarios, "prefijo": prefijo,
               "mascara": str(ipaddress.ip_network(f"0.0.0.0/{prefijo}").netmask),
               "caben": 2 ** (32 - prefijo) - 2, "caben_uno_mas": 2 ** (32 - prefijo - 1) - 2,
               "ok": 2 ** (32 - prefijo) - 2 >= necesarios > 2 ** (32 - prefijo - 1) - 2})

    # 5. ¿Pertenece la IP a la red?
    ip, red22 = ipaddress.ip_address("172.20.39.200"), ipaddress.ip_network("172.20.36.0/22")
    otra = ipaddress.ip_address("172.20.40.7")
    ej.append({"id": "pertenece", "ip": str(ip), "red": str(red22), "pertenece": ip in red22,
               "otra": str(otra), "otra_pertenece": otra in red22,
               "rango": f"{red22.network_address} - {red22.broadcast_address}",
               "ok": (ip in red22) and (otra not in red22)})

    # 6. VLSM de mayor a menor
    pedidos = [("Oficina", 100), ("Atención al público", 50), ("Servidores", 20), ("Enlace WAN", 2)]
    libre = ipaddress.ip_network("192.168.50.0/24")
    siguiente = libre.network_address
    filas = []
    for nombre, n in sorted(pedidos, key=lambda x: -x[1]):
        p = max(q for q in range(1, 31) if 2 ** (32 - q) - 2 >= n)
        s = ipaddress.ip_network(f"{siguiente}/{p}")
        filas.append({"nombre": nombre, "hosts": n, "subred": str(s), "mascara": str(s.netmask),
                      "utiles": s.num_addresses - 2, "difusion": str(s.broadcast_address)})
        siguiente = s.broadcast_address + 1
    redes = [ipaddress.ip_network(f["subred"]) for f in filas]
    sin_solape = all(not a.overlaps(b) for i, a in enumerate(redes) for b in redes[i + 1:])
    ej.append({"id": "vlsm", "red": str(libre), "filas": filas, "sobrante": f"{siguiente} - {libre.broadcast_address}",
               "ok": sin_solape and all(r.subnet_of(libre) for r in redes)})

    # 7. Sumarización
    redes7 = [ipaddress.ip_network(f"10.8.{i}.0/24") for i in range(4, 8)]
    resumen = list(ipaddress.collapse_addresses(redes7))
    ej.append({"id": "resumen", "redes": [str(r) for r in redes7], "resumen": [str(r) for r in resumen],
               "ok": len(resumen) == 1 and str(resumen[0]) == "10.8.4.0/22"})

    # 8. Máscara comodín (wildcard)
    red8 = ipaddress.ip_network("172.20.40.0/21")
    ej.append({"id": "wildcard", "red": str(red8), "mascara": str(red8.netmask), "wildcard": str(red8.hostmask),
               "ok": str(red8.hostmask) == "0.0.7.255"})
    return ej


# ------------------------------------------------------------------ órdenes de Linux
SERVIDOR_TCP = """import socketserver,sys
class H(socketserver.BaseRequestHandler):
    def handle(self): self.request.sendall(b"ok\\n")
socketserver.TCPServer.allow_reuse_address=True
socketserver.TCPServer(("0.0.0.0",int(sys.argv[1])),H).serve_forever()
"""


def linux():
    """web (10.50.1.10) --- router --- db (10.50.2.30). En db escucha un servicio TCP en el 3306."""
    for n in ("guia-web", "guia-rt", "guia-db"):
        sh(f"ip netns del {n}")
    ej = []
    procesos = []
    try:
        for n in ("guia-web", "guia-rt", "guia-db"):
            sh(f"ip netns add {n}", check=True)
            sh("ip link set lo up", n, check=True)
        sh("ip link add eth0 netns guia-web type veth peer name eth1 netns guia-rt", check=True)
        sh("ip link add eth0 netns guia-db type veth peer name eth2 netns guia-rt", check=True)
        for n, dev, ip in [("guia-web", "eth0", "10.50.1.10/24"), ("guia-rt", "eth1", "10.50.1.1/24"),
                           ("guia-rt", "eth2", "10.50.2.1/24"), ("guia-db", "eth0", "10.50.2.30/24")]:
            sh(f"ip addr add {ip} dev {dev}", n, check=True)
            sh(f"ip link set {dev} up", n, check=True)
        sh("ip route add default via 10.50.1.1", "guia-web", check=True)
        sh("ip route add default via 10.50.2.1", "guia-db", check=True)
        sh("sysctl -qw net.ipv4.ip_forward=1", "guia-rt", check=True)

        script = Path(tempfile.mkdtemp()) / "servidor_tcp.py"
        script.write_text(SERVIDOR_TCP)
        procesos.append(subprocess.Popen(["ip", "netns", "exec", "guia-db", "python3", str(script), "3306"],
                                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        for _ in range(50):
            if ":3306" in sh("ss -tln", "guia-db")[1]:
                break
            time.sleep(0.1)

        # 1. Tabla de rutas
        c, s = sh("ip route", "guia-web")
        ej.append({"id": "ip-route", "orden": "ip route", "salida": s,
                   "ok": c == 0 and "default via 10.50.1.1 dev eth0" in s})
        # 2. Ruta efectiva hacia un destino
        c, s = sh("ip route get 10.50.2.30", "guia-web")
        ej.append({"id": "ip-route-get", "orden": "ip route get 10.50.2.30", "salida": s,
                   "ok": c == 0 and "via 10.50.1.1 dev eth0 src 10.50.1.10" in s})
        # 3. Puertos en escucha
        c, s = sh("ss -tlnp", "guia-db")
        ej.append({"id": "ss-tlnp", "orden": "ss -tlnp", "salida": s,
                   "ok": c == 0 and "0.0.0.0:3306" in s and "python3" in s})
        # 4. Prueba de capa 4 sin cliente de la aplicación
        c, s = sh("nc -zv -w 2 10.50.2.30 3306", "guia-web")
        ej.append({"id": "nc-abierto", "orden": "nc -zv -w 2 10.50.2.30 3306", "salida": s,
                   "ok": c == 0 and "succeeded" in s})
        c2, s2 = sh("nc -zv -w 2 10.50.2.30 3307", "guia-web")
        ej.append({"id": "nc-cerrado", "orden": "nc -zv -w 2 10.50.2.30 3307", "salida": s2,
                   "ok": c2 != 0 and "refused" in s2})
        c3, s3 = sh("timeout 3 bash -c '</dev/tcp/10.50.2.30/3306' && echo abierto || echo cerrado", "guia-web")
        ej.append({"id": "dev-tcp", "orden": "timeout 3 bash -c '</dev/tcp/10.50.2.30/3306' && echo abierto || echo cerrado",
                   "salida": s3, "ok": s3.endswith("abierto")})
        # 5. Captura del saludo en tres pasos
        cap = subprocess.Popen("ip netns exec guia-db tcpdump -nn -l -i eth0 -c 3 'tcp port 3306'", shell=True,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        time.sleep(1.5)
        sh("nc -z -w 2 10.50.2.30 3306", "guia-web")
        try:
            salida_cap = cap.communicate(timeout=10)[0].strip()
        except subprocess.TimeoutExpired:
            cap.kill()
            salida_cap = cap.communicate()[0].strip()
        lineas = [l for l in salida_cap.splitlines() if " IP " in l]
        banderas = [l.split("Flags [")[1].split("]")[0] for l in lineas if "Flags [" in l]
        ej.append({"id": "tcpdump", "orden": "tcpdump -nn -i eth0 -c 3 'tcp port 3306'", "salida": "\n".join(lineas),
                   "banderas": banderas, "ok": banderas == ["S", "S.", "."]})
        # 6. Vecinos (ARP)
        sh("ping -c1 -W1 10.50.1.1", "guia-web")
        c, s = sh("ip neigh show dev eth0", "guia-web")
        ej.append({"id": "ip-neigh", "orden": "ip neigh show dev eth0", "salida": s,
                   "ok": c == 0 and "10.50.1.1 lladdr" in s})
        # 7. DROP frente a REJECT en el cortafuegos del router
        sh("iptables -A FORWARD -p tcp --dport 3306 -j DROP", "guia-rt", check=True)
        t0 = time.time()
        c, s = sh("nc -zv -w 3 10.50.2.30 3306", "guia-web")
        tarda = round(time.time() - t0, 1)
        ej.append({"id": "drop", "orden": "nc -zv -w 3 10.50.2.30 3306", "regla": "iptables -A FORWARD -p tcp --dport 3306 -j DROP",
                   "salida": s or "(sin respuesta)", "segundos": tarda, "ok": c != 0 and tarda >= 2.5})
        sh("iptables -F FORWARD", "guia-rt", check=True)
        sh("iptables -A FORWARD -p tcp --dport 3306 -j REJECT --reject-with tcp-reset", "guia-rt", check=True)
        t0 = time.time()
        c, s = sh("nc -zv -w 3 10.50.2.30 3306", "guia-web")
        tarda = round(time.time() - t0, 1)
        _, cont = sh("iptables -L FORWARD -v -n", "guia-rt")
        ej.append({"id": "reject", "orden": "nc -zv -w 3 10.50.2.30 3306",
                   "regla": "iptables -A FORWARD -p tcp --dport 3306 -j REJECT --reject-with tcp-reset",
                   "salida": s, "segundos": tarda, "contadores": cont,
                   "ok": c != 0 and "refused" in s and tarda < 1.5})
        sh("iptables -F FORWARD", "guia-rt", check=True)
        c, s = sh("nc -zv -w 2 10.50.2.30 3306", "guia-web")
        ej.append({"id": "sin-reglas", "orden": "nc -zv -w 2 10.50.2.30 3306", "salida": s,
                   "ok": c == 0 and "succeeded" in s})
    finally:
        for p in procesos:
            p.kill()
        for n in ("guia-web", "guia-rt", "guia-db"):
            sh(f"ip netns del {n}")

    # 8. Copia .tar.gz de un directorio y comprobación de su contenido
    d = Path(tempfile.mkdtemp())
    (d / "srv/app/config").mkdir(parents=True)
    (d / "srv/app/config/app.conf").write_text("puerto=8080\n")
    (d / "srv/app/config/db.conf").write_text("host=10.50.2.30\n")
    c1, s1 = sh(f"cd {d} && tar -czf config_backup.tar.gz srv/app/config/")
    c2, s2 = sh(f"cd {d} && tar -tzf config_backup.tar.gz")
    c3, s3 = sh(f"cd {d} && file config_backup.tar.gz | cut -d, -f1") if shutil.which("file") else (0, "")
    mkdir = d / "restaurar"
    mkdir.mkdir()
    c4, _ = sh(f"tar -xzf {d}/config_backup.tar.gz -C {mkdir}")
    igual = (mkdir / "srv/app/config/db.conf").read_text() == "host=10.50.2.30\n"
    ej.append({"id": "tar", "orden": "tar -czf config_backup.tar.gz srv/app/config/", "listar": "tar -tzf config_backup.tar.gz",
               "salida": s2, "tipo": s3, "ok": c1 == 0 and c2 == 0 and c4 == 0 and igual and "srv/app/config/db.conf" in s2})
    shutil.rmtree(d)
    return ej


# ------------------------------------------------------------------ puertos y TLS
PUERTOS = [  # (servicio en /etc/services, puerto, protocolo, nombre corriente, seguro)
    ("ftp-data", 20, "tcp", "FTP (datos, modo activo)", False), ("ftp", 21, "tcp", "FTP (control)", False),
    ("ssh", 22, "tcp", "SSH, SCP y SFTP", True), ("telnet", 23, "tcp", "Telnet", False),
    ("smtp", 25, "tcp", "SMTP entre servidores", False), ("domain", 53, "udp", "DNS", False),
    ("bootps", 67, "udp", "DHCP (servidor)", False), ("bootpc", 68, "udp", "DHCP (cliente)", False),
    ("tftp", 69, "udp", "TFTP", False), ("http", 80, "tcp", "HTTP", False),
    ("kerberos", 88, "tcp", "Kerberos", True), ("pop3", 110, "tcp", "POP3", False),
    ("ntp", 123, "udp", "NTP", False), ("imap2", 143, "tcp", "IMAP", False),
    ("snmp", 161, "udp", "SNMP", False), ("ldap", 389, "tcp", "LDAP", False),
    ("https", 443, "tcp", "HTTPS", True), ("microsoft-ds", 445, "tcp", "SMB (carpetas compartidas de Windows)", False),
    ("submissions", 465, "tcp", "Envío de correo con TLS directo (SMTPS)", True),
    ("syslog", 514, "udp", "Syslog", False), ("submission", 587, "tcp", "Envío de correo (STARTTLS)", True),
    ("ldaps", 636, "tcp", "LDAPS", True), ("domain-s", 853, "tcp", "DNS sobre TLS", True),
    ("ftps", 990, "tcp", "FTPS implícito", True), ("imaps", 993, "tcp", "IMAPS", True),
    ("pop3s", 995, "tcp", "POP3S", True), ("openvpn", 1194, "udp", "OpenVPN", True),
    ("ms-sql-s", 1433, "tcp", "Microsoft SQL Server", False), ("radius", 1812, "udp", "RADIUS", False),
    ("mysql", 3306, "tcp", "MySQL y MariaDB", False), ("ms-wbt-server", 3389, "tcp", "Escritorio remoto (RDP)", True),
    ("postgresql", 5432, "tcp", "PostgreSQL", False),
]


def puertos():
    ej = []
    filas = []
    for servicio, puerto, proto, nombre, seguro in PUERTOS:
        try:
            real = socket.getservbyname(servicio, proto)
        except OSError:
            real = None
        _, linea = sh(f"getent services {servicio}/{proto}")
        filas.append({"servicio": servicio, "puerto": puerto, "proto": proto, "nombre": nombre, "seguro": seguro,
                      "getent": linea, "ok": real == puerto})
    ej.append({"id": "tabla", "filas": filas, "ok": all(f["ok"] for f in filas)})

    # TLS: un servidor que solo acepta TLS 1.3 rechaza a un cliente que solo habla TLS 1.2
    d = Path(tempfile.mkdtemp())
    sh(f"openssl req -x509 -newkey rsa:2048 -nodes -keyout {d}/k.pem -out {d}/c.pem -days 1 "
       f"-subj /CN=correo.ejemplo.local", check=True)
    srv = subprocess.Popen(["openssl", "s_server", "-quiet", "-accept", "18443", "-tls1_3",
                            "-cert", f"{d}/c.pem", "-key", f"{d}/k.pem"],
                           stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)
    try:
        c13, s13 = sh("openssl s_client -connect 127.0.0.1:18443 -brief </dev/null", timeout=10)
        c12, s12 = sh("openssl s_client -connect 127.0.0.1:18443 -tls1_2 -brief </dev/null", timeout=10)
    finally:
        srv.kill()
    proto13 = [l for l in s13.splitlines() if l.startswith(("Protocol version", "Ciphersuite", "CONNECTION"))]
    err12 = [l for l in s12.splitlines() if "alert" in l.lower() or "error" in l.lower()][:2]
    ej.append({"id": "tls13", "orden": "openssl s_client -connect 127.0.0.1:18443 -brief", "salida": "\n".join(proto13),
               "ok": any("TLSv1.3" in l for l in proto13)})
    ej.append({"id": "tls12-rechazado", "orden": "openssl s_client -connect 127.0.0.1:18443 -tls1_2 -brief",
               "salida": "\n".join(err12), "codigo": c12,
               "ok": c12 != 0 and any("protocol version" in l.lower() for l in err12)})
    c, s = sh(f"openssl x509 -in {d}/c.pem -noout -subject -issuer")
    ej.append({"id": "autofirmado", "orden": "openssl x509 -in c.pem -noout -subject -issuer", "salida": s,
               "ok": c == 0 and s.count("correo.ejemplo.local") == 2})
    shutil.rmtree(d)
    return ej


# ------------------------------------------------------------------ Docker (solo donde hay Docker: GitHub Actions)
def docker():
    """Órdenes de Docker del supuesto, con una imagen pequeña (nginx:alpine) y busybox."""
    def d(orden, timeout=120):
        return sh(orden, timeout=timeout)

    for n in ("web", "lento"):
        d(f"docker rm -f {n}")
    d("docker volume rm -f datos")
    ej = []
    c, s = d("docker pull nginx:alpine")
    ej.append({"id": "pull", "orden": "docker pull nginx:alpine",
               "salida": "\n".join(s.splitlines()[-3:]), "ok": c == 0 and "nginx:alpine" in s})
    d("docker pull busybox:latest")
    c, s = d("docker images nginx:alpine --format 'table {{.Repository}}\\t{{.Tag}}\\t{{.Size}}'")
    ej.append({"id": "images", "orden": "docker images nginx:alpine", "salida": s, "ok": c == 0 and "alpine" in s})
    c, s = d("docker run -d --name web -p 8080:80 nginx:alpine")
    ej.append({"id": "run", "orden": "docker run -d --name web -p 8080:80 nginx:alpine",
               "salida": s[:12] + "…  (identificador del contenedor, recortado)", "ok": c == 0})
    time.sleep(2)
    c, s = d("docker ps --format 'table {{.Names}}\\t{{.Image}}\\t{{.Status}}\\t{{.Ports}}'")
    ej.append({"id": "ps", "orden": "docker ps", "salida": s, "ok": c == 0 and "web" in s and "8080->80/tcp" in s})
    c, s = d("curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8080/")
    ej.append({"id": "curl", "orden": "curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8080/", "salida": s,
               "ok": s.strip() == "200"})
    c, s = d("docker exec web head -n 1 /etc/os-release")
    ej.append({"id": "exec", "orden": "docker exec web head -n 1 /etc/os-release", "salida": s,
               "ok": c == 0 and "Alpine" in s})
    c, s = d("docker logs --tail 1 web")
    ej.append({"id": "logs", "orden": "docker logs --tail 1 web", "salida": s, "ok": c == 0 and '"GET / HTTP' in s})
    # rm sobre un contenedor en marcha falla; rm -f lo para y lo borra
    c, s = d("docker rm web")
    ej.append({"id": "rm-en-marcha", "orden": "docker rm web", "salida": s,
               "ok": c != 0 and "running" in s.lower()})
    # stop: SIGTERM y espera; el proceso termina limpio
    t0 = time.time()
    c, _ = d("docker stop web")
    t_stop = round(time.time() - t0, 1)
    _, cod = d("docker inspect -f '{{.State.ExitCode}}' web")
    ej.append({"id": "stop", "orden": "docker stop web", "segundos": t_stop, "codigo": cod.strip(),
               "ok": c == 0 and cod.strip() == "0"})
    # un proceso que ignora SIGTERM: stop espera el plazo (-t 3) y luego manda SIGKILL
    d("docker run -d --name lento busybox:latest sh -c 'trap \"\" TERM; while true; do sleep 1; done'")
    time.sleep(1)
    t0 = time.time()
    c, _ = d("docker stop -t 3 lento")
    t_lento = round(time.time() - t0, 1)
    _, cod_lento = d("docker inspect -f '{{.State.ExitCode}}' lento")
    ej.append({"id": "stop-ignora-term", "orden": "docker stop -t 3 lento", "segundos": t_lento,
               "codigo": cod_lento.strip(), "ok": c == 0 and t_lento >= 2.5 and cod_lento.strip() == "137"})
    # kill: SIGKILL inmediato
    d("docker start lento")
    time.sleep(1)
    t0 = time.time()
    c, _ = d("docker kill lento")
    t_kill = round(time.time() - t0, 1)
    _, cod_kill = d("docker inspect -f '{{.State.ExitCode}}' lento")
    ej.append({"id": "kill", "orden": "docker kill lento", "segundos": t_kill, "codigo": cod_kill.strip(),
               "ok": c == 0 and t_kill < 2 and cod_kill.strip() == "137"})
    c, s = d("docker ps -a --format 'table {{.Names}}\\t{{.Status}}'")
    ej.append({"id": "ps-a", "orden": "docker ps -a", "salida": s, "ok": c == 0 and "Exited (0)" in s and "Exited (137)" in s})
    c, s = d("docker rm web lento")
    c2, s2 = d("docker ps -a --format '{{.Names}}'")
    ej.append({"id": "rm", "orden": "docker rm web lento", "salida": s,
               "ok": c == 0 and "web" not in s2.split() and "lento" not in s2.split()})
    # los datos de un volumen sobreviven al contenedor
    c1, _ = d("docker run --rm -v datos:/datos busybox:latest sh -c 'echo copia del lunes > /datos/nota.txt'")
    c2, s = d("docker run --rm -v datos:/datos busybox:latest cat /datos/nota.txt")
    ej.append({"id": "volumen", "orden": "docker run --rm -v datos:/datos busybox:latest cat /datos/nota.txt",
               "salida": s, "ok": c1 == 0 and c2 == 0 and s.strip() == "copia del lunes"})
    c, s = d("docker rmi nginx:alpine")
    ej.append({"id": "rmi", "orden": "docker rmi nginx:alpine", "salida": "\n".join(s.splitlines()[:2]),
               "ok": c == 0 and "Untagged: nginx:alpine" in s})
    d("docker volume rm -f datos")
    return ej


def main():
    import sys
    if os.geteuid() != 0:
        raise SystemExit("Hace falta root (namespaces de red e iptables).")
    imprimir = "--imprimir" in sys.argv
    pedidas = [a for a in sys.argv[1:] if not a.startswith("--")]
    todas = [("subnetting", subnetting), ("linux", linux), ("puertos", puertos), ("docker", docker)]
    elegidas = [(n, f) for n, f in todas if not pedidas or n in pedidas]
    EVID.mkdir(exist_ok=True)
    entorno = {"fecha": datetime.date.today().isoformat(), "sistema": platform.platform(),
               "python": platform.python_version(), "iproute2": version("ip -V"),
               "openssl": version("openssl version"), "nc": "OpenBSD netcat", "tar": version("tar --version"),
               "tcpdump": version("tcpdump --version")}
    fallos = 0
    for nombre, funcion in elegidas:
        if nombre == "docker":
            if not shutil.which("docker") or sh("docker info")[0] != 0:
                print("docker: omitido (no hay Docker en esta máquina; se comprueba en GitHub Actions)")
                continue
            entorno = dict(entorno, docker=sh("docker version --format '{{.Server.Version}}'")[1])
        ej = funcion()
        malos = [e["id"] for e in ej if not e["ok"]]
        fallos += len(malos)
        texto = json.dumps({"entorno": entorno, "ejemplos": ej}, ensure_ascii=False, indent=1) + "\n"
        (EVID / f"{nombre}.json").write_text(texto)
        print(f"{nombre}: {len(ej) - len(malos)}/{len(ej)} OK" + (f"  FALLO: {', '.join(malos)}" if malos else ""))
        if imprimir:  # los artefactos de Actions no se pueden descargar desde el contenedor de Claude; el log sí
            print(f"===EVIDENCIA {nombre}===" + json.dumps({"entorno": entorno, "ejemplos": ej}, ensure_ascii=False) + "===FIN===")
    raise SystemExit(1 if fallos else 0)


if __name__ == "__main__":
    main()
