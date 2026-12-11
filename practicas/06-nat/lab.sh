#!/usr/bin/env bash
# Práctica 6: NAT y cortafuegos con iptables en el router de salida
cd "$(dirname "$0")" || exit 1
. ../comun.sh

TITULO="Práctica 6: NAT (salida y publicación de un servidor) y cortafuegos con iptables"
NODOS="r1 pc1 srv ext sw"

requisitos() { requiere_cmd ip iproute2 bridge iproute2 ping iputils-ping iptables iptables python3 python3 ss iproute2; }

esquema() {
  cat <<'FIN'
        LAN de la clínica 192.168.1.0/24                          «Internet» 203.0.113.0/24

   pc1  192.168.1.10              --p1--+
   srv  192.168.1.20 (web :80)    --p2--+-- sw --p3-- eth0 r1 eth1 ------------------ eth0 ext
                                                  192.168.1.1  203.0.113.2            203.0.113.1
                                                  (panel de administración :2222)    (web «¿cuál es mi IP?» :80)
FIN
}

# Servidor web mínimo: contesta quién es y con qué IP ve al cliente (así se ve el NAT)
servidor_web() {  # equipo ip puerto texto
  cat > "$ESTADO/web.py" <<'FIN'
import socketserver, sys
ip, puerto, nombre = sys.argv[1], int(sys.argv[2]), sys.argv[3]
class Web(socketserver.StreamRequestHandler):
    def handle(self):
        self.rfile.readline()
        cuerpo = f"{nombre}. Te veo con la IP {self.client_address[0]}\n".encode()
        self.wfile.write(b"HTTP/1.0 200 OK\r\nContent-Type: text/plain; charset=utf-8\r\n"
                         + f"Content-Length: {len(cuerpo)}\r\n\r\n".encode() + cuerpo)
socketserver.TCPServer.allow_reuse_address = True
socketserver.ThreadingTCPServer(("" if ip == "*" else ip, puerto), Web).serve_forever()
FIN
  en "$1" setsid python3 "$ESTADO/web.py" "$2" "$3" "$4" >/dev/null 2>&1 < /dev/null &
}
escucha() { en "$1" ss -Hltn "sport = :$2" 2>/dev/null | grep -q .; }

preparar_red() {
  local n i
  for n in $NODOS; do crear_nodo "$n"; done
  en sw ip link add br0 type bridge
  en sw ip link set br0 up
  enlazar pc1 eth0 sw p1
  enlazar srv eth0 sw p2
  enlazar r1 eth0 sw p3
  enlazar r1 eth1 ext eth0
  for n in p1 p2 p3; do en sw ip link set "$n" master br0; done
  # Direcciones y rutas ya puestas: esta práctica va de NAT y cortafuegos
  ip -n "$(ns pc1)" addr add 192.168.1.10/24 dev eth0; ip -n "$(ns pc1)" route add default via 192.168.1.1
  ip -n "$(ns srv)" addr add 192.168.1.20/24 dev eth0; ip -n "$(ns srv)" route add default via 192.168.1.1
  ip -n "$(ns r1)" addr add 192.168.1.1/24 dev eth0
  ip -n "$(ns r1)" addr add 203.0.113.2/24 dev eth1
  ip -n "$(ns r1)" route add default via 203.0.113.1
  ip -n "$(ns ext)" addr add 203.0.113.1/24 dev eth0   # «Internet»: no sabe llegar a 192.168.1.0/24
  en r1 sysctl -qw net.ipv4.ip_forward=0
  servidor_web ext 203.0.113.1 80 "Hola desde Internet (ext)"
  servidor_web srv '*' 80 "Web de la clínica (srv)"
  servidor_web r1 '*' 2222 "Panel de administración de r1"
  for i in $(seq 1 50); do escucha ext 80 && escucha srv 80 && escucha r1 2222 && break; sleep 0.1; done
}

# ---------- Comprobaciones ----------
web() {  # equipo ip puerto -> respuesta (cuerpo) o nada
  en "$1" timeout 3 bash -c "exec 3<>/dev/tcp/$2/$3 && printf 'GET / HTTP/1.0\r\n\r\n' >&3 && cat <&3" 2>/dev/null | tail -n 1
}
web_contiene() { web "$1" "$2" "$3" | grep -qF "$4"; }
# Se acepta tanto iptables como nftables escrito a mano (nft list ruleset muestra los dos)
politica() {  # FORWARD o INPUT
  en r1 iptables -S "$1" 2>/dev/null | grep -qx -- "-P $1 DROP" && return 0
  local gancho; gancho=$(echo "$1" | tr 'A-Z' 'a-z')
  en r1 nft list ruleset 2>/dev/null | grep -Eq "type filter hook $gancho .*policy drop;"
}
contador_dnat() {  # la regla DNAT ha contado algún paquete
  en r1 iptables -t nat -L PREROUTING -v -n -x 2>/dev/null | awk '/DNAT/ && $1 > 0 {ok=1} END {exit !ok}' && return 0
  en r1 nft list ruleset 2>/dev/null | grep -Eq "counter packets [1-9][0-9]* bytes [0-9]+ dnat to"
}
con_ruta_atacante() {  # ext «conoce» la ruta a la LAN mientras dura la orden
  local r
  ip -n "$(ns ext)" route add 192.168.1.0/24 via 203.0.113.2 2>/dev/null
  "$@"; r=$?
  ip -n "$(ns ext)" route del 192.168.1.0/24 via 203.0.113.2 2>/dev/null
  return $r
}
sale_pc1() { alcanza pc1 203.0.113.1; }
dnat_ok() { web_contiene ext 203.0.113.2 8080 "Web de la clínica"; }
panel_lan() { web_contiene pc1 192.168.1.1 2222 "Panel"; }

comprobar_red() {
  seccion "1. Router (r1)"
  prueba "r1 reenvía paquetes (ip_forward = 1)" "sysctl -w net.ipv4.ip_forward=1" reenvia r1
  prueba "Cadena FORWARD con política DROP" "iptables -P FORWARD DROP: lo que no se permite expresamente, se descarta" politica FORWARD
  prueba "Cadena INPUT con política DROP" "iptables -P INPUT DROP (antes, permite lo y lo que viene de la LAN)" politica INPUT

  seccion "2. Salida a Internet (NAT de origen)"
  prueba "pc1 hace ping a ext (203.0.113.1)" "ext no sabe volver a 192.168.1.0/24: hace falta NAT de origen (MASQUERADE) en eth1" sale_pc1
  prueba "pc1 abre la web de ext" "¿Deja pasar FORWARD las respuestas? -m conntrack --ctstate ESTABLISHED,RELATED" web_contiene pc1 203.0.113.1 80 "Hola desde Internet"
  prueba "ext ve a pc1 con la IP pública de r1 (203.0.113.2)" "iptables -t nat -A POSTROUTING -s 192.168.1.0/24 -o eth1 -j MASQUERADE" web_contiene pc1 203.0.113.1 80 "IP 203.0.113.2"
  prueba "srv también sale a Internet" "La regla de NAT y la de FORWARD deben valer para toda la LAN" web_contiene srv 203.0.113.1 80 "IP 203.0.113.2"

  seccion "3. Publicación de la web de srv (NAT de destino)"
  prueba "Desde Internet, http://203.0.113.2:8080 lleva a la web de srv" "PREROUTING ... --dport 8080 -j DNAT --to-destination 192.168.1.20:80, y permítelo en FORWARD" dnat_ok
  prueba "srv ve la IP real del cliente (203.0.113.1), no la de r1" "¿Tu MASQUERADE se aplica a todo? Limítalo a la salida por eth1 (-o eth1)" web_contiene ext 203.0.113.2 8080 "IP 203.0.113.1"
  prueba "La regla DNAT ha contado paquetes (iptables -t nat -L -v -n)" "Si el contador está a 0, los paquetes no llegan a tu regla: revisa interfaz, protocolo y puerto" contador_dnat

  seccion "4. Cortafuegos"
  prueba "Desde Internet no se llega directamente a srv:80, aunque se conozca la ruta" \
         "En FORWARD, permite hacia srv solo lo que llega por el DNAT: -m conntrack --ctstate DNAT" \
         eval 'dnat_ok && ! con_ruta_atacante web_contiene ext 192.168.1.20 80 "Web"'
  prueba "Desde Internet no se llega a pc1, aunque se conozca la ruta" "Desde eth1 hacia la LAN solo pasan respuestas y lo publicado" \
         eval 'sale_pc1 && ! con_ruta_atacante alcanza ext 192.168.1.10'
  prueba "pc1 llega al panel de administración de r1 (puerto 2222)" "En INPUT permite lo que entra por eth0 (la LAN)" panel_lan
  prueba "Desde Internet no se llega al panel de r1" "INPUT con política DROP y sin abrir nada en eth1" eval 'panel_lan && ! web_contiene ext 203.0.113.2 2222 "Panel"'
}

principal "$@"
