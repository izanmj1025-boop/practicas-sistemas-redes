#!/usr/bin/env bash
# Práctica 3: OSPF de área única con FRRouting
cd "$(dirname "$0")" || exit 1
. ../comun.sh

TITULO="Práctica 3: OSPF de área única entre tres sedes"
NODOS="pc1 pc2 pc3 r1 r2 r3"

requisitos() { requiere_cmd ip iproute2 ping iputils-ping vtysh frr; [ -x /usr/lib/frr/ospfd ] || error "Falta ospfd: sudo apt install frr"; }

esquema() {
  cat <<'FIN'
          Sede 1: 192.168.1.0/24                  Sede 2: 192.168.2.0/24
          pc1 (.10) --eth0-- r1 (.1)              r2 (.1) --eth0-- pc2 (.10)
                       eth1 |  \ eth2            / eth1
                            |   \ 10.0.12.0/30  /
                            |    +-------------+
              10.0.13.0/30  |      r1 .1   r2 .2
                            |
                       eth2 |  r1 .1   r3 .2         10.0.23.0/30: r2 eth2 .1 -- r3 eth1 .2
                            r3 (.1) --eth0-- pc3 (.10)
          Sede 3: 192.168.3.0/24

  Enlaces entre routers:  r1 eth1 -- r2 eth1  10.0.12.0/30
                          r2 eth2 -- r3 eth1  10.0.23.0/30
                          r1 eth2 -- r3 eth2  10.0.13.0/30
FIN
}

preparar_red() {
  local n
  for n in $NODOS; do crear_nodo "$n"; done
  enlazar pc1 eth0 r1 eth0
  enlazar pc2 eth0 r2 eth0
  enlazar pc3 eth0 r3 eth0
  enlazar r1 eth1 r2 eth1
  enlazar r2 eth2 r3 eth1
  enlazar r1 eth2 r3 eth2
  # Direcciones ya puestas: esta práctica va de OSPF, no de direccionamiento
  for n in 1 2 3; do
    ip -n "$(ns pc$n)" addr add 192.168.$n.10/24 dev eth0
    ip -n "$(ns pc$n)" route add default via 192.168.$n.1
    ip -n "$(ns r$n)" addr add 192.168.$n.1/24 dev eth0
    en "r$n" sysctl -qw net.ipv4.ip_forward=1
  done
  ip -n "$(ns r1)" addr add 10.0.12.1/30 dev eth1
  ip -n "$(ns r2)" addr add 10.0.12.2/30 dev eth1
  ip -n "$(ns r2)" addr add 10.0.23.1/30 dev eth2
  ip -n "$(ns r3)" addr add 10.0.23.2/30 dev eth1
  ip -n "$(ns r1)" addr add 10.0.13.1/30 dev eth2
  ip -n "$(ns r3)" addr add 10.0.13.2/30 dev eth2
  for n in r1 r2 r3; do arrancar_frr "$n" ospfd; done
}

vecinos_full() { vtysh_en "$1" -c "show ip ospf neighbor" | grep -c "Full/"; }
router_id()    { vtysh_en "$1" -c "show ip ospf" | grep -q "Router ID: $2\b"; }
pasiva()       { vtysh_en "$1" -c "show ip ospf interface $2" | grep -q "Passive"; }
p2p()          { vtysh_en "$1" -c "show ip ospf interface $2" | grep -q "Network Type POINTOPOINT"; }
ruta_ospf()    { ip -n "$(ns "$1")" -4 route show "$2" proto ospf 2>/dev/null | grep -q .; }

comprobar_red() {
  seccion "1. OSPF en marcha"
  local n i
  for n in 1 2 3; do
    prueba "r$n: OSPF activo con router-id $n.$n.$n.$n" \
      "En vtysh de r$n: configure terminal / router ospf / ospf router-id $n.$n.$n.$n" router_id "r$n" "$n.$n.$n.$n"
  done

  seccion "2. Interfaces"
  for n in 1 2 3; do
    prueba "r$n eth0 (LAN) es pasiva: no manda hellos a los PC" \
      "En vtysh de r$n: interface eth0 / ip ospf passive" pasiva "r$n" eth0
  done
  for i in "r1 eth1" "r1 eth2" "r2 eth1" "r2 eth2" "r3 eth1" "r3 eth2"; do
    set -- $i
    prueba "$1 $2 es un enlace punto a punto" \
      "En vtysh de $1: interface $2 / ip ospf network point-to-point (en los dos extremos)" p2p "$1" "$2"
  done

  seccion "3. Vecinos (adyacencias Full)"
  for n in 1 2 3; do
    prueba "r$n tiene 2 vecinos en estado Full" \
      "Revisa en r$n y en sus vecinos que las redes de los enlaces estén en el área 0: show ip ospf neighbor" \
      test "$(vecinos_full r$n)" = 2
  done

  seccion "4. Rutas aprendidas por OSPF"
  for n in 1 2 3; do
    for i in 1 2 3; do
      [ "$n" = "$i" ] && continue
      prueba "r$n aprende 192.168.$i.0/24 por OSPF" \
        "¿Anuncia r$i su LAN? network 192.168.$i.0/24 area 0 (aunque la interfaz sea pasiva)" ruta_ospf "r$n" "192.168.$i.0/24"
    done
  done

  seccion "5. Conectividad"
  prueba "pc1 hace ping a pc2" "Sigue el camino con 'ip route get 192.168.2.10' en r1" alcanza pc1 192.168.2.10
  prueba "pc1 hace ping a pc3" "Sigue el camino con 'ip route get 192.168.3.10' en r1" alcanza pc1 192.168.3.10
  prueba "pc2 hace ping a pc3" "Sigue el camino con 'ip route get 192.168.3.10' en r2" alcanza pc2 192.168.3.10
  local par
  for par in "pc1 pc2 192.168.2.10 r2-r1 r3" "pc1 pc3 192.168.3.10 r3-r1 r2" "pc2 pc3 192.168.3.10 r3-r2 r1"; do
    set -- $par
    prueba "La respuesta de $2 a $1 va por el enlace directo $4 (TTL 62)" \
      "$2 responde con TTL 64 y cada router resta 1: por el camino corto cruza 2 routers. Si llega 61, da la vuelta por $5: revisa ese enlace" \
      test "$(ttl_respuesta $1 $3)" = "62"
  done
}

# Simula una avería del enlace r1-r3 (y la repara) para la pregunta de convergencia
accion_averia() {
  case "${1:-}" in
    cortar)  ip -n "$(ns r1)" link set eth2 down; echo "Enlace r1-r3 cortado. Espera unos segundos y mira las rutas." ;;
    reparar) ip -n "$(ns r1)" link set eth2 up;   echo "Enlace r1-r3 reparado." ;;
    *) echo "Uso: sudo ./lab.sh averia cortar|reparar" ;;
  esac
}

AYUDA_EXTRA="  averia cortar|reparar  corta o repara el enlace r1-r3 (pregunta 2 del enunciado)"

principal "$@"
