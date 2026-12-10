#!/usr/bin/env python3
"""Comprueba en máquina cada respuesta del supuesto y guarda la evidencia (orden + salida real).

Uso (como root):
  python3 verificar.py              # todas las comprobaciones que se pueden hacer en este kernel
  python3 verificar.py dot1q raid5  # solo esas (necesitan un kernel con 8021q, loop y raid456)

Cada comprobación escribe evidencias/<id>.json con:
  ok: si la máquina confirma la respuesta marcada como correcta (y refuta los distractores comprobables)
  evidencia: las órdenes ejecutadas y su salida, sin editar
"""
import datetime
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
EVID = AQUI / "evidencias"
TMP = Path("/tmp/tai")


# ---------------------------------------------------------------- utilidades
def sh(cmd, ns=None, mostrar=None, timeout=60):
    """Ejecuta una orden y devuelve (código, texto de evidencia con prompt y salida)."""
    full = ["bash", "-c", cmd] if ns is None else ["ip", "netns", "exec", ns, "bash", "-c", cmd]
    try:
        r = subprocess.run(full, capture_output=True, text=True, timeout=timeout)
        rc, out = r.returncode, (r.stdout + r.stderr).rstrip()
    except subprocess.TimeoutExpired:
        rc, out = 124, "(tiempo agotado)"
    prompt = f"{ns.replace('tai-', '')}# " if ns else "$ "
    return rc, f"{prompt}{mostrar or cmd}\n{out}".rstrip()


def py(codigo):
    """Ejecuta un fragmento de Python y devuelve (salida, evidencia)."""
    r = subprocess.run([sys.executable, "-I", "-c", codigo], capture_output=True, text=True, timeout=60)
    out = (r.stdout + r.stderr).rstrip()
    return out, f"$ python3 <<'EOF'\n{codigo.strip()}\nEOF\n{out}"


def limpiar_ns():
    r = subprocess.run(["ip", "netns", "list"], capture_output=True, text=True)
    for l in r.stdout.splitlines():
        n = l.split()[0]
        if n.startswith("tai-"):
            subprocess.run(f"ip netns pids {n} | xargs -r kill -9", shell=True)
            subprocess.run(["ip", "netns", "del", n])


def ns(*nombres):
    for n in nombres:
        subprocess.run(["ip", "netns", "add", f"tai-{n}"], check=True)
        subprocess.run(["ip", "-n", f"tai-{n}", "link", "set", "lo", "up"], check=True)


def cable(a, ia, b, ib):
    subprocess.run(f"ip link add tmpx type veth peer name tmpy && "
                   f"ip link set tmpx netns tai-{a} && ip -n tai-{a} link set tmpx name {ia} up && "
                   f"ip link set tmpy netns tai-{b} && ip -n tai-{b} link set tmpy name {ib} up",
                   shell=True, check=True)


SERVIDOR = """import http.server, socketserver, sys
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, fmt, *a):
        print(self.client_address[0], fmt % a, flush=True)
socketserver.TCPServer.allow_reuse_address = True
socketserver.TCPServer((sys.argv[1], int(sys.argv[2])), H).serve_forever()
"""


def servidor_web(ip, puerto, ns_, log="/dev/null"):
    """Servidor HTTP mínimo que registra la IP de origen (sin resolución inversa, arranca al instante)."""
    TMP.mkdir(exist_ok=True)
    (TMP / "servidor.py").write_text(SERVIDOR)
    p = fondo(f"python3 {TMP}/servidor.py {ip} {puerto}", ns_, log)
    for _ in range(40):
        time.sleep(0.1)
        if f"{ip}:{puerto}" in subprocess.run(["ip", "netns", "exec", ns_, "ss", "-tln"], capture_output=True, text=True).stdout:
            break
    return p


def fondo(cmd, ns_=None, log="/dev/null"):
    full = cmd if ns_ is None else f"ip netns exec {ns_} {cmd}"
    return subprocess.Popen(f"exec {full} > {log} 2>&1", shell=True)


# ---------------------------------------------------------------- comprobaciones
def c_mascara():
    out, ev = py('''
import ipaddress
red = ipaddress.ip_network("10.20.64.0/18")
print("Prefijo  Máscara           Equipos/subred  Subredes")
for p in range(21, 26):
    m = ipaddress.ip_network(f"0.0.0.0/{p}").netmask
    print(f"/{p}      {str(m):<17} {2**(32-p)-2:>14}  {2**(p-18):>8}")
validos = [p for p in range(18, 31) if 2**(32-p) - 2 >= 400]
mejor = max(validos)
print("Prefijo más largo con al menos 400 equipos: /%d = %s" % (mejor, ipaddress.ip_network(f"0.0.0.0/{mejor}").netmask))
''')
    return out.strip().endswith("255.255.254.0"), ev


def c_difusion():
    out, ev = py('''
import ipaddress
subredes = list(ipaddress.ip_network("10.20.64.0/18").subnets(new_prefix=23))
for i, s in enumerate(subredes[:4], 1):
    print(f"Subred {i}: {s.network_address}/23  difusión {s.broadcast_address}")
''')
    return "Subred 3: 10.20.68.0/23  difusión 10.20.69.255" in out, ev


def c_dot1q():
    limpiar_ns()
    ns("a", "b")
    cable("a", "eth0", "b", "eth0")
    evs = []
    for n, x in (("a", 1), ("b", 2)):
        subprocess.run(f"ip -n tai-{n} addr add 192.0.2.{x}/24 dev eth0 && "
                       f"ip -n tai-{n} link add link eth0 name eth0.10 type vlan id 10 && "
                       f"ip -n tai-{n} addr add 198.51.100.{x}/24 dev eth0.10 && ip -n tai-{n} link set eth0.10 up",
                       shell=True, check=True)
    evs.append("# Dos equipos unidos por un cable: 192.0.2.0/24 sin etiqueta y 198.51.100.0/24 en la VLAN 10")
    cap = fondo("tcpdump -e -n -l -c 2 -i eth0 icmp[icmptype]==icmp-echo", "tai-b", "/tmp/tai-cap.txt")
    time.sleep(1.5)
    sh("ping -c 1 -W 1 192.0.2.2", "tai-a")
    sh("ping -c 1 -W 1 198.51.100.2", "tai-a")
    cap.wait(timeout=10)
    captura = Path("/tmp/tai-cap.txt").read_text().strip()
    evs.append("b# tcpdump -e -n -c 2 -i eth0 'icmp[icmptype]==icmp-echo'   (mientras a hace ping a .2 sin VLAN y en la VLAN 10)\n" + captura)
    lens = [int(l.split("length ")[1].split(":")[0]) for l in captura.splitlines() if "ethertype" in l]
    rc4095, e1 = sh("ip link add link eth0 name eth0.4095 type vlan id 4095", "tai-a")
    rc4094, e2 = sh("ip link add link eth0 name eth0.4094 type vlan id 4094 && echo 'creada'", "tai-a")
    rc0, e0 = sh("ip link add link eth0 name eth0.0 type vlan id 0 && echo 'creada'", "tai-a")
    evs += [e1, e2, e0, "# Linux deja crear una interfaz con id 0: sirve para tramas con solo prioridad (priority-tagged), "
                        "que la norma no cuenta como VLAN asignable. El 4095 lo rechaza el propio kernel."]
    limpiar_ns()
    ok = len(lens) == 2 and lens[1] - lens[0] == 4 and rc4095 != 0 and rc4094 == 0
    evs.append(f"# Diferencia de longitud entre la trama etiquetada y la normal: {lens[1] - lens[0] if len(lens) == 2 else '?'} bytes")
    return ok, "\n\n".join(evs)


def c_relay():
    limpiar_ns()
    d = TMP / "dhcp"
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    (d / "dhcpd.conf").write_text(
        "authoritative;\ndefault-lease-time 600;\nmax-lease-time 7200;\n"
        "# Red del CPD, donde está srv-exp: se declara para que dhcpd escuche en ella\n"
        "subnet 10.20.1.0 netmask 255.255.255.0 { }\n"
        "# Ámbito de la VLAN de Registro\n"
        "subnet 10.20.10.0 netmask 255.255.255.0 {\n  range 10.20.10.100 10.20.10.150;\n"
        "  option routers 10.20.10.1;\n  option domain-name-servers 10.20.1.10;\n}\n")
    (d / "dhcpd.leases").write_text("")
    (d / "dhclient.conf").write_text("timeout 6;\n")
    ns("pc", "rt", "srv")
    cable("pc", "eth0", "rt", "eth0")
    cable("rt", "eth1", "srv", "eth0")
    for c in ["ip -n tai-rt addr add 10.20.10.1/24 dev eth0", "ip -n tai-rt addr add 10.20.1.1/24 dev eth1",
              "ip netns exec tai-rt sysctl -qw net.ipv4.ip_forward=1",
              "ip -n tai-srv addr add 10.20.1.10/24 dev eth0", "ip -n tai-srv route add 10.20.10.0/24 via 10.20.1.1"]:
        subprocess.run(c, shell=True, check=True)
    evs = ["# pc (VLAN de Registro) --- rt (10.20.10.1 | 10.20.1.1) --- srv-exp (10.20.1.10)",
           "$ cat dhcpd.conf\n" + (d / "dhcpd.conf").read_text().strip()]
    srv = fondo(f"dhcpd -4 -f -d -cf {d}/dhcpd.conf -lf {d}/dhcpd.leases -pf {d}/dhcpd.pid eth0", "tai-srv", str(d / "servidor.log"))
    time.sleep(2)
    pedir = (f"dhclient -4 -1 -v -cf {d}/dhclient.conf -sf /bin/true -pf {d}/cli.pid -lf {d}/cli.leases eth0 2>&1 "
             f"| grep -E '^(DHCP|No DHCPOFFERS)'; dhclient -x -pf {d}/cli.pid 2>/dev/null; true")
    rc, e1 = sh(pedir, "tai-pc", mostrar="dhclient -4 -1 -v eth0     (sin agente de retransmisión; líneas DHCP)", timeout=40)
    evs.append(e1)
    log_antes = [l for l in (d / "servidor.log").read_text().splitlines() if l.startswith("DHCP")]
    evs.append("srv# (registro de dhcpd: peticiones recibidas)\n" + ("\n".join(log_antes) or "(ninguna)"))
    rel = fondo("dhcrelay -4 -d -id eth0 -iu eth1 10.20.1.10", "tai-rt", str(d / "relay.log"))
    time.sleep(1.5)
    evs.append("rt# dhcrelay -4 -d -id eth0 -iu eth1 10.20.1.10     (agente de retransmisión hacia srv-exp)")
    rc, e2 = sh(pedir, "tai-pc", mostrar="dhclient -4 -1 -v eth0     (con agente de retransmisión; líneas DHCP)", timeout=40)
    evs.append(e2)
    rel.terminate(); srv.terminate()
    time.sleep(0.5)
    log = [l for l in (d / "servidor.log").read_text().splitlines() if l.startswith("DHCP")]
    evs.append("srv# (registro de dhcpd)\n" + "\n".join(log))
    if "xid=" in e2:
        evs.append("# Si el xid del REQUEST aparece con los bytes al revés, es una rareza del registro de dhclient: la transacción es la misma.")
    rc, e3 = sh("getent services bootps bootpc domain", mostrar="getent services bootps bootpc domain     (puertos de DHCP y de DNS)")
    evs.append(e3)
    limpiar_ns()
    orden = [w for l in e2.splitlines() for w in ("DHCPDISCOVER", "DHCPOFFER", "DHCPREQUEST", "DHCPACK") if l.startswith(w)]
    ok = ("No DHCPOFFERS" in e1 and not log_antes and orden[:4] == ["DHCPDISCOVER", "DHCPOFFER", "DHCPREQUEST", "DHCPACK"]
          and any("via 10.20.10.1" in l for l in log))
    return ok, "\n\n".join(evs)


ZONA = """$TTL 3600
@            IN SOA   ns1.iad.test. hostmaster.iad.test. (
                      2026121001 3600 900 604800 300 )
             IN NS    ns1.iad.test.
             IN MX    10 correo.iad.test.
ns1          IN A     10.20.1.10
srv-exp      IN A     10.20.1.10
correo       IN A     10.20.1.25
expedientes  IN CNAME srv-exp.iad.test.
"""
INVERSA = """$TTL 3600
@    IN SOA ns1.iad.test. hostmaster.iad.test. ( 2026121001 3600 900 604800 300 )
     IN NS  ns1.iad.test.
10   IN PTR srv-exp.iad.test.
25   IN PTR correo.iad.test.
"""


def _named(d, con_inversa):
    conf = (f'options {{ directory "{d}"; listen-on {{ 127.0.0.1; }}; listen-on-v6 {{ none; }};\n'
            f'  recursion no; allow-query {{ any; }}; dnssec-validation no; pid-file "{d}/named.pid"; }};\n'
            f'zone "iad.test" {{ type primary; file "{d}/db.iad.test"; }};\n')
    if con_inversa:
        conf += f'zone "1.20.10.in-addr.arpa" {{ type primary; file "{d}/db.10.20.1"; }};\n'
    (d / "named.conf").write_text(conf)
    p = fondo(f"named -g -c {d}/named.conf", "tai-dns", str(d / "named.log"))
    for _ in range(40):
        time.sleep(0.25)
        if subprocess.run(["ip", "netns", "exec", "tai-dns", "dig", "+short", "+time=1", "+tries=1",
                           "@127.0.0.1", "SOA", "iad.test"], capture_output=True, text=True).stdout.strip():
            break
    return p


def _dns_preparar():
    limpiar_ns()
    d = TMP / "dns"
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    (d / "db.iad.test").write_text(ZONA)
    (d / "db.10.20.1").write_text(INVERSA)
    ns("dns")
    return d


def c_ptr():
    d = _dns_preparar()
    evs = []
    p = _named(d, False)
    rc, e = sh("dig -x 10.20.1.10 @127.0.0.1 +noall +comments +answer | grep -E 'status|PTR'", "tai-dns",
               mostrar="dig -x 10.20.1.10 @127.0.0.1     (solo con la zona iad.test)")
    evs.append(e)
    antes = "PTR" in e.split("\n", 1)[1]
    p.terminate(); p.wait()
    rc, e = sh(f"named-checkzone 1.20.10.in-addr.arpa {d}/db.10.20.1", mostrar="named-checkzone 1.20.10.in-addr.arpa db.10.20.1")
    evs.append(f"$ cat db.10.20.1\n{INVERSA.strip()}")
    evs.append(e)
    p = _named(d, True)
    rc, e = sh("dig -x 10.20.1.10 @127.0.0.1 +noall +answer", "tai-dns",
               mostrar="dig -x 10.20.1.10 @127.0.0.1 +noall +answer     (con la zona inversa)")
    evs.append(e)
    despues = "PTR\tsrv-exp.iad.test." in e
    p.terminate(); p.wait()
    limpiar_ns()
    return (not antes) and despues, "\n\n".join(evs)


def c_mx():
    d = _dns_preparar()
    p = _named(d, False)
    rc, e = sh("dig MX iad.test @127.0.0.1 +noall +answer", "tai-dns")
    p.terminate(); p.wait()
    limpiar_ns()
    ok = "MX\t10 correo.iad.test." in e
    nota = ("# El DNS devuelve el número tal cual. Su significado lo fija el RFC 5321, apartado 5.1: los MX se ordenan\n"
            "# por preferencia y los de número más bajo son los preferidos.")
    return ok, "\n\n".join([e, nota])


def c_ss():
    d = _dns_preparar()
    p = _named(d, False)
    rc, e1 = sh("ss -tlnp", "tai-dns")
    rc, e2 = sh("ss -ulnp", "tai-dns")
    p.terminate(); p.wait()
    limpiar_ns()
    ok = "LISTEN" in e1 and "named" in e1 and "127.0.0.1:53" in e1 and "UNCONN" in e2 and "LISTEN" not in e2
    return ok, "\n\n".join([e1, e2])


def c_submission():
    rc, e = sh(r"grep -E '^(smtp|submission|submissions|pop3|imaps)\s' /etc/services")
    ok = "submission\t587/tcp" in e or "submission            587/tcp" in e or any(
        l.split()[0] == "submission" and l.split()[1] == "587/tcp" for l in e.splitlines()[1:])
    return ok, e + "\n\n# Norma: RFC 6409 (message submission, puerto 587) y RFC 8314 (465 con TLS implícito)."


def c_chmod():
    base = TMP / "srv"
    shutil.rmtree(base, ignore_errors=True)
    base.mkdir(parents=True)
    subprocess.run("getent group expedientes >/dev/null || groupadd expedientes", shell=True, check=True)
    evs, grupos = [], {}
    for modo in ("2770", "0770", "1770", "4770"):
        dd = base / f"exp-{modo}"
        dd.mkdir()
        cmd = (f"chgrp expedientes {dd} && chmod {modo} {dd} && touch {dd}/informe.txt && "
               f"stat -c '%a %A %G  %n' {dd} {dd}/informe.txt")
        rc, e = sh(cmd, mostrar=f"chgrp expedientes exp-{modo}; chmod {modo} exp-{modo}; touch exp-{modo}/informe.txt; stat -c '%a %A %G  %n' ...")
        evs.append(e.replace(str(base) + "/", ""))
        grupos[modo] = e.splitlines()[-1].split()[2]
    ok = grupos["2770"] == "expedientes" and all(grupos[m] != "expedientes" for m in ("0770", "1770", "4770"))
    evs.append("# Ejecutado como root (grupo principal root). Solo con 2770 el fichero nuevo hereda el grupo expedientes.")
    return ok, "\n\n".join(evs)


def c_umask():
    d = TMP / "umask"
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    rc, e = sh(f"cd {d} && umask 027 && touch fichero && mkdir carpeta && stat -c '%a %A  %n' fichero carpeta",
               mostrar="umask 027; touch fichero; mkdir carpeta; stat -c '%a %A  %n' fichero carpeta")
    return "640 -rw-r-----  fichero" in e, e


def c_cron():
    out, ev = py('''
from datetime import datetime
from croniter import croniter
dias = ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"]
inicio = datetime(2026, 12, 11, 0, 0)   # viernes
for expr in ["30 23 * * 1-5", "23 30 * * 1-5", "30 23 1-5 * *", "30 23 * 1-5 *"]:
    try:
        it = croniter(expr, inicio)
        sig = [it.get_next(datetime) for _ in range(6)]
        print(f"{expr:<15} ->", ", ".join(f"{dias[x.weekday()]} {x:%d-%m %H:%M}" for x in sig))
    except Exception as e:
        print(f"{expr:<15} -> ERROR: {e}")
''')
    linea = [l for l in out.splitlines() if l.startswith("30 23 * * 1-5")][0]
    ok = ("sáb" not in linea and "dom" not in linea and "23:30" in linea and
          "ERROR" in [l for l in out.splitlines() if l.startswith("23 30")][0])
    subprocess.run("id copias >/dev/null 2>&1 || useradd -M copias", shell=True)
    evs = [ev + "\n\n# croniter interpreta la sintaxis de cron. Las 6 próximas ejecuciones desde el viernes 11-12-2026."]
    for i, linea in enumerate(["23 30 * * 1-5 /usr/local/bin/copia.sh", "30 23 * * 1-5 /usr/local/bin/copia.sh"]):
        f = TMP / f"crontab{i}"
        f.write_text(linea + "\n")
        rc, e = sh(f"crontab -u copias {f} && crontab -u copias -l", mostrar=f"crontab -u copias  (instalar «{linea}»)")
        evs.append(e)
        if i == 0:
            ok = ok and rc != 0 and "bad hour" in e
        else:
            ok = ok and rc == 0
    sh("crontab -u copias -r")
    return ok, "\n\n".join(evs)


def c_raid5():
    d = TMP / "raid"
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    evs = ["# Cuatro discos simulados de 128 MiB (en lugar de 2 TB): la proporción es la misma"]
    subprocess.run("modprobe loop; modprobe raid456", shell=True)
    loops = []
    for i in range(4):
        subprocess.run(["truncate", "-s", "128M", str(d / f"disco{i}.img")], check=True)
        loops.append(subprocess.run(["losetup", "-f", "--show", str(d / f"disco{i}.img")],
                                    capture_output=True, text=True, check=True).stdout.strip())
    rc, e = sh(f"mdadm --create /dev/md0 --level=5 --raid-devices=4 --assume-clean --run {' '.join(loops)} 2>&1 | tail -1",
               mostrar="mdadm --create /dev/md0 --level=5 --raid-devices=4 --assume-clean --run (4 discos)")
    evs.append(e)
    rc, e = sh("mdadm --detail /dev/md0 | grep -E 'Raid Level|Array Size|Used Dev Size|Raid Devices|State :'")
    evs.append(e)
    tam = {l.split(":")[0].strip(): int(l.split(":")[1].split()[0]) for l in e.splitlines()[1:] if "Size" in l}
    sh(f"dd if=/dev/urandom of={d}/datos bs=1M count=16 status=none && dd if={d}/datos of=/dev/md0 bs=1M oflag=direct status=none")
    rc, e = sh(f"sha256sum {d}/datos | cut -c1-16; head -c 16M /dev/md0 | sha256sum | cut -c1-16",
               mostrar="# huella de 16 MiB de datos: el original y lo que se lee del RAID")
    evs.append(e)
    h0 = e.splitlines()[1:]
    rc, e = sh(f"mdadm /dev/md0 --fail {loops[1]} 2>&1; mdadm --detail /dev/md0 | grep -E 'State :|Failed Devices'; "
               f"echo 3 > /proc/sys/vm/drop_caches; dd if=/dev/md0 bs=1M count=16 iflag=direct status=none | sha256sum | cut -c1-16",
               mostrar=f"mdadm /dev/md0 --fail (disco 2); mdadm --detail; leer de nuevo los 16 MiB")
    evs.append(e)
    leido_degradado = e.splitlines()[-1]
    sh("mdadm --stop /dev/md0")
    rc3, e = sh(f"mdadm --assemble /dev/md0 --run {loops[0]} {loops[2]} {loops[3]} 2>&1; "
                f"dd if=/dev/md0 bs=1M count=16 iflag=direct status=none | sha256sum | cut -c1-16",
                mostrar="mdadm --stop /dev/md0; mdadm --assemble con 3 de los 4 discos; leer los 16 MiB")
    evs.append(e)
    tres_ok = e.splitlines()[-1] == h0[0]
    sh("mdadm --stop /dev/md0")
    rc2, e = sh(f"mdadm --assemble /dev/md0 --run {loops[0]} {loops[3]} 2>&1",
                mostrar="mdadm --stop /dev/md0; mdadm --assemble con 2 de los 4 discos")
    evs.append(e)
    fallo2 = e
    capacidad_ok = tam.get("Array Size") == 3 * tam.get("Used Dev Size", -1)
    ok = capacidad_ok and h0[0] == h0[1] == leido_degradado and tres_ok and "not enough" in fallo2.lower()
    evs.append(f"# Array Size = {tam.get('Array Size')} KiB = 3 × Used Dev Size ({tam.get('Used Dev Size')} KiB): (n − 1) discos útiles")
    return ok, "\n\n".join(evs)


def c_iptables():
    limpiar_ns()
    ns("srv", "madrid", "sevilla")
    cable("srv", "m0", "madrid", "eth0")
    cable("srv", "s0", "sevilla", "eth0")
    for c in ["ip -n tai-srv addr add 10.20.1.10/32 dev m0", "ip -n tai-srv addr add 10.20.1.10/32 dev s0",
              "ip -n tai-srv route add 10.20.5.5/32 dev m0", "ip -n tai-srv route add 10.20.70.15/32 dev s0",
              "ip -n tai-madrid addr add 10.20.5.5/32 dev eth0", "ip -n tai-madrid route add 10.20.1.10/32 dev eth0",
              "ip -n tai-sevilla addr add 10.20.70.15/32 dev eth0", "ip -n tai-sevilla route add 10.20.1.10/32 dev eth0"]:
        subprocess.run(c, shell=True, check=True)
    reglas = ("iptables -P INPUT DROP; iptables -A INPUT -i lo -j ACCEPT; "
              "iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT; "
              "iptables -A INPUT -p tcp --dport 22 -s 10.20.0.0/18 -j ACCEPT; "
              "iptables -A INPUT -p tcp --dport 22 -j REJECT; iptables -A INPUT -p tcp --dport 443 -j ACCEPT")
    subprocess.run(["ip", "netns", "exec", "tai-srv", "bash", "-c", reglas], check=True)
    srv = servidor_web("10.20.1.10", 22, "tai-srv")
    prueba = ("python3 -c \"import socket,time; s=socket.socket(); s.settimeout(5); t=time.time()\n"
              "try:\n s.connect(('10.20.1.10',22)); print('Conexión establecida')\n"
              "except Exception as e: print(type(e).__name__, e)\n"
              "print('tiempo: %.2f s' % (time.time()-t))\"")
    rc, e1 = sh(prueba, "tai-madrid", mostrar="conectar a 10.20.1.10:22 desde 10.20.5.5 (Madrid)")
    rc, e2 = sh(prueba, "tai-sevilla", mostrar="conectar a 10.20.1.10:22 desde 10.20.70.15 (Sevilla)")
    rc, e3 = sh("iptables -L INPUT -v -n --line-numbers", "tai-srv")
    srv.terminate()
    limpiar_ns()
    ok = "Conexión establecida" in e1 and "ConnectionRefusedError" in e2
    return ok, "\n\n".join([f"srv# {reglas.replace('; ', chr(10) + 'srv# ')}", e1, e2, e3])


def c_nat():
    limpiar_ns()
    ns("pc", "rt", "inet")
    cable("pc", "eth0", "rt", "eth0")
    cable("rt", "eth1", "inet", "eth0")
    for c in ["ip -n tai-pc addr add 10.20.70.15/18 dev eth0", "ip -n tai-pc route add default via 10.20.64.1",
              "ip -n tai-rt addr add 10.20.64.1/18 dev eth0", "ip -n tai-rt addr add 203.0.113.2/24 dev eth1",
              "ip netns exec tai-rt sysctl -qw net.ipv4.ip_forward=1",
              "ip -n tai-inet addr add 203.0.113.10/24 dev eth0"]:
        subprocess.run(c, shell=True, check=True)
    log = TMP / "web.log"
    TMP.mkdir(exist_ok=True)
    web = servidor_web("203.0.113.10", 80, "tai-inet", str(log))
    pedir = ("python3 -c \"import urllib.request\ntry:\n print(urllib.request.urlopen('http://203.0.113.10/', timeout=3).status, 'OK')\n"
             "except Exception as e: print('Fallo:', e)\"")
    evs = []
    rc, e = sh(pedir, "tai-pc", mostrar="pedir http://203.0.113.10/ (sin NAT)")
    evs.append(e)
    sin_nat = "Fallo" in e
    rcs = {}
    for clave, regla in [("pre", "iptables -t nat -A PREROUTING -i eth1 -j MASQUERADE"),
                         ("fwd", "iptables -A FORWARD -o eth1 -j MASQUERADE"),
                         ("dnat", "iptables -t nat -A POSTROUTING -o eth1 -j DNAT --to-destination 10.20.64.1"),
                         ("ok", "iptables -t nat -A POSTROUTING -o eth1 -j MASQUERADE")]:
        rcs[clave], e = sh(regla + " && echo 'regla aceptada'", "tai-rt", mostrar=regla)
        evs.append(e)
    rc, e = sh(pedir, "tai-pc", mostrar="pedir http://203.0.113.10/ (con MASQUERADE)")
    evs.append(e)
    con_nat = "200 OK" in e
    web.terminate()
    time.sleep(0.3)
    visto = [l for l in log.read_text().splitlines() if "GET /" in l]
    evs.append("inet# (registro del servidor web: IP de origen que ve Internet)\n" + "\n".join(visto))
    limpiar_ns()
    ok = (sin_nat and con_nat and rcs["ok"] == 0 and all(rcs[k] != 0 for k in ("pre", "fwd", "dnat"))
          and visto and visto[-1].startswith("203.0.113.2 "))
    return ok, "\n\n".join(evs)


SQL_DATOS = """
DROP TABLE IF EXISTS expedientes; DROP TABLE IF EXISTS unidades;
CREATE TABLE unidades (id_unidad INTEGER PRIMARY KEY, nombre VARCHAR(50));
CREATE TABLE expedientes (id INTEGER PRIMARY KEY, id_unidad INTEGER REFERENCES unidades(id_unidad),
                          estado VARCHAR(10), fecha_alta DATE);
INSERT INTO unidades VALUES (1,'Registro'),(2,'Archivo'),(3,'Digitalización'),(4,'Préstamos');
INSERT INTO expedientes VALUES
 (1,1,'ABIERTO','2026-10-01'),(2,1,'ABIERTO','2026-10-02'),(3,1,'ABIERTO','2026-10-03'),(4,1,'CERRADO','2026-09-01'),
 (5,2,'ABIERTO','2026-10-04'),(6,2,'ABIERTO','2026-10-05'),(7,2,'CERRADO','2026-09-02'),
 (8,3,'ABIERTO','2026-10-06'),(9,3,'ABIERTO','2026-10-07'),(10,3,'ABIERTO','2026-10-08'),(11,3,'ABIERTO','2026-10-09'),
 (12,3,'CERRADO','2026-09-03'),(13,3,'CERRADO','2026-09-04');
"""


def _psql(sql):
    subprocess.run("pg_ctlcluster 16 main status >/dev/null 2>&1 || pg_ctlcluster 16 main start", shell=True)
    subprocess.run(["su", "postgres", "-c", "psql -X -q -tAc \"SELECT 1 FROM pg_database WHERE datname='tai'\" | grep -q 1 || createdb tai"])
    r = subprocess.run(["su", "postgres", "-c", "psql -X -q -d tai -P pager=off"], input=sql,
                       capture_output=True, text=True, timeout=60)
    return (r.stdout + r.stderr).rstrip()


def _consultas(pid, orden_extra=""):
    from datos import PREGUNTAS
    p = [q for q in PREGUNTAS if q["id"] == pid][0]
    opciones = [p["correcta"]] + [t for t, _ in p["distractores"]]
    _psql(SQL_DATOS)
    evs, res = [f"$ psql   (datos de prueba)\n{SQL_DATOS.strip()}"], []
    for q in opciones:
        ejecutada = q.rstrip(";") + (f" {orden_extra};" if orden_extra else ";")
        out = _psql(ejecutada)
        res.append(out)
        evs.append(f"tai=# {ejecutada}\n{out}")
    return res, "\n\n".join(evs)


def c_having():
    res, ev = _consultas("having", "ORDER BY 1")
    correcta, sin_where, en_where, en_having = res[0], res[2], res[1], res[3]
    ok = ("1 |     3" in correcta and "3 |     4" in correcta and "2 |" not in correcta
          and "ERROR" in en_where and "ERROR" in en_having and "2 |     3" in sin_where)
    return ok, ev + "\n\n# Se añade ORDER BY 1 a cada consulta solo para que la salida salga ordenada."


def c_leftjoin():
    res, ev = _consultas("leftjoin", "ORDER BY 1")
    ok = ("Préstamos      |     0" in res[0] and "Préstamos" not in res[1]
          and "Préstamos      |     1" in res[2] and "Préstamos" not in res[3])
    return ok, ev + "\n\n# Se añade ORDER BY 1 a cada consulta solo para que la salida salga ordenada."


def c_hex():
    rc, e = sh("printf '%d\\n' 0x1F4")
    out, ev = py('print(int("1F4", 16), "=", 1*16**2, "+", 15*16, "+", 4)')
    return e.splitlines()[-1] == "500" and out.startswith("500"), e + "\n\n" + ev


def c_pila():
    out, ev = py('''
pila = []
for x in ["E1", "E2", "E3"]:
    pila.append(x)
print("apilar E1, E2, E3 ->", pila)
print("desapilar        ->", pila.pop(), "sale; queda", pila)
pila.append("E4")
print("apilar E4        ->", pila)
print("desapilar dos    ->", pila.pop(), "y", pila.pop(), "salen; queda", pila)
print("cima:", pila[-1])
''')
    return out.strip().endswith("cima: E1"), ev


def c_estado():
    d = TMP / "estado"
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    rc, e = sh(f"mkfifo {d}/tuberia; sleep 30 > {d}/tuberia & sleep 0.3; cat {d}/tuberia & sleep 1; "
               f"ps -o pid,stat,wchan:16,cmd -p $!; kill %1 %2 2>/dev/null",
               mostrar="mkfifo tuberia; sleep 30 > tuberia &   # alguien la abre para escribir, pero no escribe\n"
                       "$ cat tuberia &                          # el lector espera datos\n"
                       "$ ps -o pid,stat,wchan:16,cmd -p <pid de cat>")
    linea = e.splitlines()[-1].split()
    return len(linea) >= 3 and linea[1].startswith("S"), e + "\n\n# S = sueño interrumpible (bloqueado). WCHAN: la función del kernel en la que espera."


def c_precision():
    out, ev = py('''
from sklearn.metrics import precision_score, recall_score, f1_score
# 1 = urgente. VP = 45, FP = 15, FN = 5 y, por ejemplo, 935 verdaderos negativos
real = [1]*45 + [0]*15 + [1]*5 + [0]*935
pred = [1]*45 + [1]*15 + [0]*5 + [0]*935
print("precisión     =", round(precision_score(real, pred), 4))
print("sensibilidad  =", round(recall_score(real, pred), 4))
print("F1            =", round(f1_score(real, pred), 4))
''')
    return "precisión     = 0.75" in out, ev


def c_sigterm():
    rc, e = sh("python3 -c 'import signal, sys, time\n"
               "def fin(s, f):\n    print(\"recibida la señal\", s, signal.Signals(s).name, flush=True); sys.exit(0)\n"
               "signal.signal(signal.SIGTERM, fin); time.sleep(30)' & sleep 0.5; kill $!; wait $!; kill -l 15",
               mostrar="(proceso de prueba que informa de la señal que recibe) & ; kill <PID> ; kill -l 15")
    return "recibida la señal 15 SIGTERM" in e and e.splitlines()[-1].strip() == "TERM", e


def c_sha256():
    d = TMP / "hash"
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    rc, e = sh(f"cd {d} && printf 'a' > pequeno && truncate -s 100M grande && "
               "for f in pequeno grande; do for h in sha256sum sha1sum md5sum; do "
               "printf '%-10s %-8s %s caracteres\\n' $h $f $($h $f | cut -d' ' -f1 | tr -d '\\n' | wc -c); done; done",
               mostrar="contar los caracteres del resumen de un fichero de 1 byte y de otro de 100 MB")
    lineas = [l.split() for l in e.splitlines()[1:]]
    ok = all(l[2] == {"sha256sum": "64", "sha1sum": "40", "md5sum": "32"}[l[0]] for l in lineas) and len(lineas) == 6
    return ok, e


def c_fdb():
    limpiar_ns()
    ns("sw", "pc1", "pc2")
    cable("pc1", "eth0", "sw", "p1")
    cable("pc2", "eth0", "sw", "p2")
    for c in ["ip -n tai-sw link add br0 type bridge", "ip -n tai-sw link set p1 master br0",
              "ip -n tai-sw link set p2 master br0", "ip -n tai-sw link set br0 up",
              "ip -n tai-pc1 addr add 10.20.2.11/24 dev eth0", "ip -n tai-pc2 addr add 10.20.2.12/24 dev eth0"]:
        subprocess.run(c, shell=True, check=True)
    sh("ping -c 2 -i 0.2 -W 1 10.20.2.12", "tai-pc1")
    rc, e1 = sh("ip -br link show eth0", "tai-pc1")
    rc, e2 = sh("ip -br link show eth0", "tai-pc2")
    rc, e3 = sh("bridge fdb show br br0 | grep -v permanent", "tai-sw",
                mostrar="bridge fdb show br br0 | grep -v permanent     (MAC aprendidas por el switch)")
    limpiar_ns()
    mac1, mac2 = e1.splitlines()[-1].split()[2], e2.splitlines()[-1].split()[2]
    ok = f"{mac1} dev p1" in e3 and f"{mac2} dev p2" in e3
    return ok, "\n\n".join([e1, e2, e3])


CHECKS = {n[2:]: f for n, f in globals().items() if n.startswith("c_")}
NECESITAN_KERNEL = {"dot1q", "raid5"}


def main():
    if os.geteuid() != 0:
        sys.exit("Ejecuta como root")
    sys.path.insert(0, str(AQUI))
    EVID.mkdir(exist_ok=True)
    TMP.mkdir(exist_ok=True)
    pedidas = sys.argv[1:] or [k for k in CHECKS if k not in NECESITAN_KERNEL]
    fallos = 0
    for k in pedidas:
        try:
            ok, ev = CHECKS[k]()
        except Exception as e:  # una comprobación que revienta cuenta como fallo
            ok, ev = False, f"EXCEPCIÓN: {type(e).__name__}: {e}"
        fallos += not ok
        (EVID / f"{k}.json").write_text(json.dumps({
            "ok": ok, "evidencia": ev,
            "fecha": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
            "kernel": platform.release()}, ensure_ascii=False, indent=1))
        print(f"{'OK   ' if ok else 'FALLO'} {k}")
    limpiar_ns()
    sys.exit(1 if fallos else 0)


if __name__ == "__main__":
    main()
