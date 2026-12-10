#!/usr/bin/env bash
# Práctica 1: Enrutamiento estático entre dos sedes
cd "$(dirname "$0")" || exit 1
. ../comun.sh

TITULO="Práctica 1: Enrutamiento estático entre dos sedes"
NODOS="pc1 r1 r2 r3 pc3"

requisitos() { requiere_cmd ip iproute2 ping iputils-ping; }

esquema() {
  cat <<'FIN'
  Sede Norte                    Central                     Sede Sur
  192.168.10.0/24     10.0.12.0/30        10.0.23.0/30     192.168.30.0/24

  pc1 ------------ r1 ------------ r2 ------------ r3 ------------ pc3
     eth0      eth0  eth1     eth0   eth1     eth0  eth1     eth0
FIN
}

preparar_red() {
  local n
  for n in $NODOS; do crear_nodo "$n"; done
  enlazar pc1 eth0 r1 eth0
  enlazar r1 eth1 r2 eth0
  enlazar r2 eth1 r3 eth0
  enlazar r3 eth1 pc3 eth0
  # Como un Linux recién instalado: sin direcciones y sin reenvío de paquetes
  for n in r1 r2 r3; do en "$n" sysctl -qw net.ipv4.ip_forward=0; done
}

comprobar_red() {
  seccion "1. Direccionamiento"
  prueba "pc1 eth0 = 192.168.10.10/24" "En pc1: ip addr add 192.168.10.10/24 dev eth0" tiene_ip pc1 eth0 192.168.10.10/24
  prueba "r1 eth0 = 192.168.10.1/24"   "Revisa la tabla de direcciones del enunciado" tiene_ip r1 eth0 192.168.10.1/24
  prueba "r1 eth1 = 10.0.12.1/30"      "Un /30 deja 2 direcciones útiles: .1 y .2"    tiene_ip r1 eth1 10.0.12.1/30
  prueba "r2 eth0 = 10.0.12.2/30"      "Revisa la tabla de direcciones del enunciado" tiene_ip r2 eth0 10.0.12.2/30
  prueba "r2 eth1 = 10.0.23.1/30"      "Revisa la tabla de direcciones del enunciado" tiene_ip r2 eth1 10.0.23.1/30
  prueba "r3 eth0 = 10.0.23.2/30"      "Revisa la tabla de direcciones del enunciado" tiene_ip r3 eth0 10.0.23.2/30
  prueba "r3 eth1 = 192.168.30.1/24"   "Revisa la tabla de direcciones del enunciado" tiene_ip r3 eth1 192.168.30.1/24
  prueba "pc3 eth0 = 192.168.30.10/24" "Revisa la tabla de direcciones del enunciado" tiene_ip pc3 eth0 192.168.30.10/24

  seccion "2. Reenvío de paquetes en los routers"
  for r in r1 r2 r3; do
    prueba "$r reenvía paquetes (ip_forward = 1)" "En $r: sysctl -w net.ipv4.ip_forward=1" reenvia "$r"
  done

  seccion "3. Tablas de enrutamiento"
  prueba "pc1: puerta de enlace 192.168.10.1"  "En pc1: ip route add default via 192.168.10.1" ruta_via pc1 default 192.168.10.1
  prueba "pc3: puerta de enlace 192.168.30.1"  "En pc3: ip route add default via 192.168.30.1" ruta_via pc3 default 192.168.30.1
  prueba "r1: ruta por defecto hacia r2"       "r1 solo tiene una salida: su ruta por defecto apunta a r2 (10.0.12.2)" ruta_via r1 default 10.0.12.2
  prueba "r3: ruta por defecto hacia r2"       "r3 solo tiene una salida: su ruta por defecto apunta a r2 (10.0.23.1)" ruta_via r3 default 10.0.23.1
  prueba "r2: ruta a 192.168.10.0/24 por r1"   "r2 no conoce la Sede Norte: ip route add 192.168.10.0/24 via 10.0.12.1" ruta_via r2 192.168.10.0/24 10.0.12.1
  prueba "r2: ruta a 192.168.30.0/24 por r3"   "r2 no conoce la Sede Sur: ip route add 192.168.30.0/24 via 10.0.23.2" ruta_via r2 192.168.30.0/24 10.0.23.2

  seccion "4. Conectividad"
  prueba "pc1 hace ping a su puerta de enlace"  "Si falla, revisa la IP de pc1 y de r1 eth0" alcanza pc1 192.168.10.1
  prueba "pc1 hace ping a r3 (10.0.23.2)"       "El eco necesita ida y vuelta: ¿sabe r3 volver a 192.168.10.0/24?" alcanza pc1 10.0.23.2
  prueba "pc1 hace ping a pc3"                  "Sigue el paquete salto a salto con 'ip route get 192.168.30.10' en cada equipo" alcanza pc1 192.168.30.10
  prueba "pc3 hace ping a pc1"                  "Comprueba la vuelta: rutas de pc3, r3 y r2" alcanza pc3 192.168.10.10
  prueba "La respuesta de pc3 a pc1 cruza 3 routers (TTL 61)" \
         "pc3 es Linux y responde con TTL 64; cada router resta 1. Si no llega con 61, la respuesta no va por donde crees" \
         test "$(ttl_respuesta pc1 192.168.30.10)" = "61"
}

principal "$@"
