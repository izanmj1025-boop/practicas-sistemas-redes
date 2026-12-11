#!/usr/bin/env bash
# Práctica 4: Servidor DHCP con reserva y agente relay
cd "$(dirname "$0")" || exit 1
. ../comun.sh

TITULO="Práctica 4: Servidor DHCP con reserva y agente relay"
NODOS="srv pc1 pc2 pc3 r1 sw"
CONCESIONES="/var/lib/dhcp/dhcpd.leases-lab"   # el perfil AppArmor de dhcpd solo deja escribir dhcpd.leases*

requisitos() {
  requiere_cmd ip iproute2 bridge iproute2 ping iputils-ping dhcpd isc-dhcp-server dhclient isc-dhcp-client dhcrelay isc-dhcp-relay
}

esquema() {
  cat <<'FIN'
            LAN Oficina 192.168.50.0/24                    LAN Almacén 192.168.60.0/24

   srv  (IP fija .2, servidor DHCP) --p1--+
   pc1  (DHCP, rango .100-.150)     --p2--+-- sw --p4-- eth0 r1 eth1 ------------ eth0 pc3
   pc2  (DHCP, reserva .20)         --p3--+          (.1)     (.1, agente relay)       (DHCP)

   MAC fijas: pc1 02:00:00:00:50:11   pc2 02:00:00:00:50:20   pc3 02:00:00:00:60:13
FIN
}

limpiar_extra() {
  rm -f "$CONCESIONES" "$CONCESIONES"~ /var/lib/dhcp/dhclient-pc[0-9].leases /run/dhclient-pc[0-9].pid /run/dhcpd.pid /run/dhcrelay.pid
}

preparar_red() {
  local n
  for n in $NODOS; do crear_nodo "$n"; done
  # El switch ya viene montado: esta práctica va de DHCP
  en sw ip link add br0 type bridge
  en sw ip link set br0 up
  enlazar srv eth0 sw p1
  enlazar pc1 eth0 sw p2
  enlazar pc2 eth0 sw p3
  enlazar r1 eth0 sw p4
  enlazar r1 eth1 pc3 eth0
  for n in p1 p2 p3 p4; do en sw ip link set "$n" master br0; done
  fijar_mac pc1 eth0 02:00:00:00:50:11
  fijar_mac pc2 eth0 02:00:00:00:50:20
  fijar_mac pc3 eth0 02:00:00:00:60:13
  # El router ya está direccionado y reenvía paquetes
  ip -n "$(ns r1)" addr add 192.168.50.1/24 dev eth0
  ip -n "$(ns r1)" addr add 192.168.60.1/24 dev eth1
  en r1 sysctl -qw net.ipv4.ip_forward=1

  # Cada equipo ve su propio /etc/dhcp y su propio /etc/resolv.conf: 'ip netns exec' monta
  # /etc/netns/lab-<equipo>/X encima de /etc/X. Así no se toca la configuración de tu Linux.
  mkdir -p /etc/netns/"$(ns srv)"/dhcp
  cat > /etc/netns/"$(ns srv)"/dhcp/dhcpd.conf <<'FIN'
# /etc/dhcp/dhcpd.conf del servidor srv (práctica 4)
# Escribe aquí la configuración. Comprueba la sintaxis con: dhcpd -t
FIN
  : > "$CONCESIONES"
  for n in pc1 pc2 pc3; do
    mkdir -p /etc/netns/"$(ns $n)"/dhcp
    if [ -f /etc/dhcp/dhclient.conf ]; then cp /etc/dhcp/dhclient.conf /etc/netns/"$(ns $n)"/dhcp/
    else : > /etc/netns/"$(ns $n)"/dhcp/dhclient.conf; fi
    printf '# resolv.conf de %s: lo rellena dhclient\n' "$n" > /etc/netns/"$(ns $n)"/resolv.conf
  done
}

# ---------- Comprobaciones ----------
ip_dhcp() {  # equipo -> IP de eth0 recibida por DHCP (las de DHCP tienen caducidad: "dynamic")
  ip -n "$(ns "$1")" -4 -o addr show dev eth0 2>/dev/null | awk '/dynamic/ {split($4, a, "/"); print a[1]; exit}'
}
en_rango() {  # equipo red_3_octetos min max
  local ip; ip=$(ip_dhcp "$1")
  [ -n "$ip" ] || return 1
  [ "${ip%.*}" = "$2" ] && [ "${ip##*.}" -ge "$3" ] && [ "${ip##*.}" -le "$4" ]
}
proceso_en() {  # equipo programa
  local p
  for p in $(ip netns pids "$(ns "$1")" 2>/dev/null); do
    [ "$(cat /proc/"$p"/comm 2>/dev/null)" = "$2" ] && return 0
  done
  return 1
}
conf_valida() { grep -q '^[[:space:]]*subnet ' /etc/netns/"$(ns srv)"/dhcp/dhcpd.conf && en srv dhcpd -t -q -cf /etc/dhcp/dhcpd.conf; }
ultima_concesion() {  # equipo -> el último bloque lease del fichero de concesiones del cliente (el vigente)
  awk '/^lease \{/ {b=""} {b=b $0 "\n"} END {printf "%s", b}' /var/lib/dhcp/dhclient-"$1".leases 2>/dev/null
}
recibio() { ultima_concesion "$1" | grep -Eq "$2"; }  # equipo patrón
concedida_a() { grep -qi "hardware ethernet $1" "$CONCESIONES" 2>/dev/null; }
ping_a_dhcp() { local ip; ip=$(ip_dhcp "$2"); [ -n "$ip" ] && alcanza "$1" "$ip"; }

comprobar_red() {
  seccion "1. Servidor (srv)"
  prueba "srv eth0 = 192.168.50.2/24 (IP fija)" "Un servidor DHCP no puede pedirse IP a sí mismo: ip addr add 192.168.50.2/24 dev eth0" tiene_ip srv eth0 192.168.50.2/24
  prueba "srv: puerta de enlace 192.168.50.1" "Sin ella, srv no puede contestar a las peticiones que llegan por el relay" ruta_via srv default 192.168.50.1
  prueba "/etc/dhcp/dhcpd.conf de srv declara subredes y no tiene errores" "En srv: dhcpd -t te dice la línea del error" conf_valida
  prueba "dhcpd está en marcha en srv" "En srv: dhcpd -4 -lf $CONCESIONES eth0 (si no arranca, lee lo que escribe)" proceso_en srv dhcpd

  seccion "2. Clientes de la oficina"
  prueba "pc1 recibe por DHCP una IP entre 192.168.50.100 y .150" "En pc1: dhclient -v -lf /var/lib/dhcp/dhclient-pc1.leases -pf /run/dhclient-pc1.pid eth0" en_rango pc1 192.168.50 100 150
  prueba "pc1 recibe la puerta de enlace 192.168.50.1" "Falta 'option routers' en la subred 192.168.50.0" ruta_via pc1 default 192.168.50.1
  prueba "pc1 recibe el DNS 192.168.50.2" "Falta 'option domain-name-servers'" recibio pc1 'option domain-name-servers 192\.168\.50\.2;'
  prueba "pc1 recibe el dominio clinica.internal" "Falta 'option domain-name \"clinica.internal\";'" recibio pc1 'option domain-name "clinica\.internal";'
  prueba "La concesión de pc1 dura 1 hora (3600 s)" "default-lease-time 3600; (después, renueva la concesión de pc1)" recibio pc1 'option dhcp-lease-time 3600;'
  prueba "srv anota la concesión de pc1 en $CONCESIONES" "dhcpd guarda cada concesión en el fichero que le das con -lf" concedida_a 02:00:00:00:50:11
  prueba "pc2 recibe siempre 192.168.50.20 (reserva por MAC)" "Bloque host con 'hardware ethernet 02:00:00:00:50:20;' y 'fixed-address 192.168.50.20;'" test "$(ip_dhcp pc2)" = "192.168.50.20"

  seccion "3. Agente relay (r1) y LAN del almacén"
  prueba "dhcrelay está en marcha en r1" "En r1: dhcrelay -4 -iu eth0 -id eth1 192.168.50.2" proceso_en r1 dhcrelay
  prueba "pc3 recibe por DHCP una IP entre 192.168.60.100 y .150" "¿Hay en dhcpd.conf una subred 192.168.60.0? ¿Sabe srv volver a 192.168.60.1?" en_rango pc3 192.168.60 100 150
  prueba "pc3 recibe la puerta de enlace 192.168.60.1" "Cada subred lleva su propio 'option routers'" ruta_via pc3 default 192.168.60.1
  prueba "srv anota la concesión de pc3 (le llegó por el relay)" "Mira en srv el fichero de concesiones" concedida_a 02:00:00:00:60:13

  seccion "4. Conectividad"
  prueba "pc1 hace ping a srv" "Revisa la IP de pc1" alcanza pc1 192.168.50.2
  prueba "pc3 hace ping a pc1 (atraviesa r1)" "Con IP y puerta de enlace recibidas por DHCP, el ping debe funcionar" ping_a_dhcp pc3 pc1
}

AYUDA_EXTRA="  renovar <pc>      el cliente suelta su concesión y pide otra (útil tras cambiar dhcpd.conf)"
accion_renovar() {
  local n="${1:-}"
  case "$n" in pc1|pc2|pc3) ;; *) error "Indica el cliente: sudo ./lab.sh renovar pc1" ;; esac
  en "$n" dhclient -r -lf /var/lib/dhcp/dhclient-"$n".leases -pf /run/dhclient-"$n".pid eth0 2>/dev/null
  en "$n" timeout 15 dhclient -1 -lf /var/lib/dhcp/dhclient-"$n".leases -pf /run/dhclient-"$n".pid eth0 2>/dev/null
  ip -n "$(ns "$n")" -br -4 addr show dev eth0 | grep -q '\.' || echo "$n no ha recibido IP en 15 segundos."
  ip -n "$(ns "$n")" -br -4 addr show dev eth0
}

principal "$@"
