#!/usr/bin/env bash
# Práctica 2: VLAN 802.1Q y enrutamiento entre VLAN (router-on-a-stick)
cd "$(dirname "$0")" || exit 1
. ../comun.sh

TITULO="Práctica 2: VLAN 802.1Q y enrutamiento entre VLAN"
NODOS="sw r1 pc1 pc2 pc3 pc4"

requisitos() { requiere_cmd ip iproute2 bridge iproute2 ping iputils-ping python3 python3; }

esquema() {
  cat <<'FIN'
                          r1
                          | eth0  (troncal: VLAN 10 y 20 etiquetadas)
                          |
                          | p5
        +-----------------sw-----------------+
        | p1          | p2         | p3          | p4
       pc1           pc2          pc3           pc4
     VLAN 10       VLAN 20      VLAN 10       VLAN 20
  192.168.10.11  192.168.20.12 192.168.10.13  192.168.20.14
FIN
}

preparar_red() {
  local n
  for n in $NODOS; do crear_nodo "$n"; done
  enlazar pc1 eth0 sw p1
  enlazar pc2 eth0 sw p2
  enlazar pc3 eth0 sw p3
  enlazar pc4 eth0 sw p4
  enlazar r1 eth0 sw p5
  en r1 sysctl -qw net.ipv4.ip_forward=0
  # Los PC ya vienen configurados: esta práctica va de switch y router
  en pc1 ip addr add 192.168.10.11/24 dev eth0; en pc1 ip route add default via 192.168.10.1
  en pc2 ip addr add 192.168.20.12/24 dev eth0; en pc2 ip route add default via 192.168.20.1
  en pc3 ip addr add 192.168.10.13/24 dev eth0; en pc3 ip route add default via 192.168.10.1
  en pc4 ip addr add 192.168.20.14/24 dev eth0; en pc4 ip route add default via 192.168.20.1
}

# Imprime las VLAN de un puerto del switch, p. ej. "10:PU" (PVID y sin etiqueta) o "10:T 20:T" (etiquetadas)
vlans_puerto() {
  en sw bridge -j vlan show dev "$1" 2>/dev/null | python3 -c '
import json, sys
try:
    datos = json.load(sys.stdin)
except Exception:
    datos = []
res = []
for p in datos:
    for v in p.get("vlans", []):
        f = v.get("flags", [])
        marca = ("P" if "PVID" in f else "") + ("U" if "Egress Untagged" in f else "")
        fin = v.get("vlanEnd", v["vlan"])
        for vid in range(v["vlan"], fin + 1):
            res.append(f"{vid}:{marca or chr(84)}")
print(" ".join(sorted(res, key=lambda x: int(x.split(":")[0]))))'
}

filtra_vlan() { [ "$(en sw cat /sys/class/net/br0/bridge/vlan_filtering 2>/dev/null)" = "1" ]; }
en_puente()   { ip -n "$(ns sw)" link show dev "$1" 2>/dev/null | grep -q "master br0"; }
subinterfaz() { ip -n "$(ns r1)" -d link show dev "$1" 2>/dev/null | grep -q "802.1Q id $2 "; }

# Prueba de aislamiento: pone una IP temporal de la misma red en dos PC y mira si se ven por capa 2
misma_capa2() {
  local r
  en "$1" ip neigh flush dev eth0 to 10.99.99.0/24 2>/dev/null   # sin restos de la prueba anterior
  en "$1" ip addr add 10.99.99.1/24 dev eth0
  en "$2" ip addr add 10.99.99.2/24 dev eth0
  en "$1" ping -c 2 -i 0.2 -W 1 10.99.99.2 >/dev/null 2>&1; r=$?
  en "$1" ip addr del 10.99.99.1/24 dev eth0
  en "$2" ip addr del 10.99.99.2/24 dev eth0
  en "$1" ip neigh flush dev eth0 to 10.99.99.0/24 2>/dev/null
  return $r
}
# El aislamiento solo cuenta si la VLAN 10 funciona: así no puntúa una red sin montar
aislados() { misma_capa2 pc1 pc3 && ! misma_capa2 pc1 pc2; }

comprobar_red() {
  seccion "1. Switch (sw)"
  prueba "Existe el puente br0 con filtrado de VLAN activado" "En sw: ip link add br0 type bridge vlan_filtering 1" filtra_vlan
  for p in p1 p2 p3 p4 p5; do
    prueba "El puerto $p está conectado a br0" "En sw: ip link set $p master br0" en_puente "$p"
  done
  prueba "p1: acceso en VLAN 10 (y sin VLAN 1)" "bridge vlan add dev p1 vid 10 pvid untagged; bridge vlan del dev p1 vid 1" test "$(vlans_puerto p1)" = "10:PU"
  prueba "p2: acceso en VLAN 20 (y sin VLAN 1)" "Igual que p1, pero con la VLAN 20" test "$(vlans_puerto p2)" = "20:PU"
  prueba "p3: acceso en VLAN 10 (y sin VLAN 1)" "Igual que p1" test "$(vlans_puerto p3)" = "10:PU"
  prueba "p4: acceso en VLAN 20 (y sin VLAN 1)" "Igual que p2" test "$(vlans_puerto p4)" = "20:PU"
  prueba "p5: troncal con VLAN 10 y 20 etiquetadas (y sin VLAN 1)" "En un troncal las VLAN van etiquetadas: bridge vlan add dev p5 vid 10 (sin pvid ni untagged)" test "$(vlans_puerto p5)" = "10:T 20:T"

  seccion "2. Router (r1)"
  prueba "r1 tiene la subinterfaz eth0.10 con VLAN ID 10" "ip link add link eth0 name eth0.10 type vlan id 10" subinterfaz eth0.10 10
  prueba "r1 tiene la subinterfaz eth0.20 con VLAN ID 20" "ip link add link eth0 name eth0.20 type vlan id 20" subinterfaz eth0.20 20
  prueba "eth0.10 = 192.168.10.1/24" "La subinterfaz es la puerta de enlace de la VLAN 10" tiene_ip r1 eth0.10 192.168.10.1/24
  prueba "eth0.20 = 192.168.20.1/24" "La subinterfaz es la puerta de enlace de la VLAN 20" tiene_ip r1 eth0.20 192.168.20.1/24
  prueba "r1 reenvía paquetes (ip_forward = 1)" "sysctl -w net.ipv4.ip_forward=1" reenvia r1

  seccion "3. Aislamiento de capa 2"
  prueba "pc1 y pc3 comparten dominio de difusión (VLAN 10)" "Revisa que p1 y p3 tengan la misma VLAN y estén en br0" misma_capa2 pc1 pc3
  prueba "pc2 y pc4 comparten dominio de difusión (VLAN 20)" "Revisa que p2 y p4 tengan la misma VLAN y estén en br0" misma_capa2 pc2 pc4
  prueba "pc1 y pc2 NO comparten dominio de difusión" "Si se ven por capa 2, las VLAN no separan nada: ¿está activado vlan_filtering? ¿tienen p1 y p2 el PVID correcto?" aislados

  seccion "4. Conectividad"
  prueba "La respuesta de pc3 a pc1 no pasa por el router (TTL 64)" "Misma VLAN: el tráfico va directo por el switch" test "$(ttl_respuesta pc1 192.168.10.13)" = "64"
  prueba "pc1 hace ping a su puerta de enlace" "Revisa el troncal p5 y la subinterfaz eth0.10" alcanza pc1 192.168.10.1
  prueba "pc2 hace ping a su puerta de enlace" "Revisa el troncal p5 y la subinterfaz eth0.20" alcanza pc2 192.168.20.1
  prueba "La respuesta de pc2 a pc1 pasa por r1 (TTL 63)" "Entre VLAN distintas el tráfico debe pasar por el router" test "$(ttl_respuesta pc1 192.168.20.12)" = "63"
  prueba "pc4 hace ping a pc3" "Comprueba los dos sentidos" alcanza pc4 192.168.10.13
}

principal "$@"
