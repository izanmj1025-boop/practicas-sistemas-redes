# Práctica 2: solución

Intenta la práctica antes de leer esto. Esta solución se ha probado tal cual sobre un kernel de Ubuntu 24.04: aplicada sobre una red recién preparada, `sudo ./lab.sh comprobar` da 24 de 24.

## Tareas 1, 2 y 3: el switch

#### En sw
```bash
# Tarea 1: el puente con filtrado de VLAN
ip link add br0 type bridge vlan_filtering 1
for p in p1 p2 p3 p4 p5; do ip link set "$p" master br0; done
ip link set br0 up

# Tarea 2: puertos de acceso (PVID y sin etiqueta)
bridge vlan add dev p1 vid 10 pvid untagged
bridge vlan add dev p3 vid 10 pvid untagged
bridge vlan add dev p2 vid 20 pvid untagged
bridge vlan add dev p4 vid 20 pvid untagged

# Tarea 3: troncal con las dos VLAN etiquetadas
bridge vlan add dev p5 vid 10
bridge vlan add dev p5 vid 20

for p in p1 p2 p3 p4 p5; do bridge vlan del dev "$p" vid 1; done
```

`bridge vlan show` debe quedar así:

```
port              vlan-id
p1                10 PVID Egress Untagged
p2                20 PVID Egress Untagged
p3                10 PVID Egress Untagged
p4                20 PVID Egress Untagged
p5                10
                  20
br0               1 PVID Egress Untagged
```

La línea de `br0` es el propio puente como interfaz del sistema. No afecta a los puertos.

## Tarea 4: el router

#### En r1
```bash
ip link add link eth0 name eth0.10 type vlan id 10
ip link add link eth0 name eth0.20 type vlan id 20
ip addr add 192.168.10.1/24 dev eth0.10
ip addr add 192.168.20.1/24 dev eth0.20
ip link set eth0.10 up
ip link set eth0.20 up
sysctl -w net.ipv4.ip_forward=1
```

Lo que sale por `eth0.10` sale por el cable con la etiqueta 802.1Q de la VLAN 10, y lo que llega con esa etiqueta entra por `eth0.10`. Es exactamente lo que hace un router Cisco con `interface g0/0.10` y `encapsulation dot1Q 10`.

## Tarea 5: verificación

Desde pc1:

```
ping -c 1 192.168.10.13   ->  ttl=64   (misma VLAN, directo por el switch)
ping -c 1 192.168.20.12   ->  ttl=63   (otra VLAN, pasa por r1)
```

## Respuestas a las preguntas

1. **Sin quitar la VLAN 1.** pc1 y pc2 siguen aislados entre sí: una trama sin etiqueta entra en la VLAN del PVID del puerto, y el PVID ya es 10 o 20. Pero cada puerto sigue siendo miembro de la VLAN 1 y deja salir sus tramas sin etiqueta. Si alguien conecta un equipo a un puerto sin configurar (que está en la VLAN 1), sus difusiones, por ejemplo las peticiones ARP, llegan a los cuatro PC. Las respuestas, en cambio, no le llegan, porque entran en la VLAN 10 o 20: es una fuga en un solo sentido. Por eso cada puerto de acceso debe estar solo en su VLAN y no se usa la VLAN 1 para usuarios. Para verlo, sin quitar la VLAN 1, crea un pc5 en un puerto nuevo p6:

```bash
sudo ip netns add lab-pc5
sudo ip link add tmpA type veth peer name tmpB
sudo ip link set tmpA netns lab-sw && sudo ip -n lab-sw link set tmpA name p6
sudo ip -n lab-sw link set p6 master br0 up
sudo ip link set tmpB netns lab-pc5 && sudo ip -n lab-pc5 link set tmpB name eth0 up
sudo ip -n lab-pc5 addr add 192.168.10.99/24 dev eth0
```

Con `sudo ip netns exec lab-pc1 tcpdump -n -i eth0 arp` abierto (y lo mismo en pc2), ejecuta en pc5 `ping -c 2 192.168.10.11`: a los dos les llega «ARP, Request who-has 192.168.10.11», y el ping de pc5 falla.
2. **Troncal etiquetado.** Por el troncal viajan tramas de varias VLAN por el mismo cable, y la etiqueta (4 bytes con el VLAN ID) es lo único que dice a qué VLAN pertenece cada una. Solo una VLAN puede ir sin etiqueta (la nativa). Si p5 enviara la VLAN 10 sin etiqueta, r1 la recibiría en `eth0` y no en `eth0.10`, y no la enrutaría.
3. **Captura en el troncal.** Verás `vlan 10` en la petición que llega de pc1 y `vlan 20` en la que r1 reenvía a pc2. Cada paquete aparece dos veces porque cruza el mismo cable dos veces: sube por la VLAN 10 y baja por la VLAN 20. Es el cuello de botella de router-on-a-stick.
4. **Mucho tráfico entre VLAN.** Todo el tráfico entre VLAN sube y baja por un único enlace y lo procesa un único router. En redes grandes se usa un **switch de capa 3**, que enruta entre VLAN con interfaces virtuales (SVI) a velocidad de hardware.
