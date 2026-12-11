# Práctica 3: solución

Intenta la práctica antes de leer esto. Esta solución se ha probado tal cual (ver `verificacion.md`): aplicada sobre una red recién preparada, `sudo ./lab.sh comprobar` da 27 de 27.

Cada bloque «(vtysh)» se escribe dentro de `vtysh` del router (`sudo ./lab.sh entrar r1` y luego `vtysh`). Las líneas que empiezan por `!` son comentarios.

## Por qué este orden

Primero se declaran los enlaces como punto a punto y después se activa OSPF. Si lo haces al revés también funciona, pero las interfaces arrancan como «broadcast», eligen DR y BDR (con una espera de hasta 40 segundos) y al cambiarlas se reinician las adyacencias. En un enlace con solo dos routers no hace falta DR: punto a punto es más rápido y más simple.

## Tareas 1, 2 y 3: r1

#### En r1 (vtysh)
```
configure terminal
! Tarea 2 (parte): la LAN se anuncia, pero no se mandan hellos a los PC
interface eth0
 ip ospf passive
exit
! Tarea 3: los enlaces entre routers son punto a punto
interface eth1
 ip ospf network point-to-point
exit
interface eth2
 ip ospf network point-to-point
exit
! Tarea 1: OSPF con un router-id fijo
router ospf
 ospf router-id 1.1.1.1
 ! Tarea 2: anunciar la LAN y los dos enlaces en el área 0
 network 192.168.1.0/24 area 0
 network 10.0.12.0/30 area 0
 network 10.0.13.0/30 area 0
exit
end
write memory
```

## r2

#### En r2 (vtysh)
```
configure terminal
interface eth0
 ip ospf passive
exit
interface eth1
 ip ospf network point-to-point
exit
interface eth2
 ip ospf network point-to-point
exit
router ospf
 ospf router-id 2.2.2.2
 network 192.168.2.0/24 area 0
 network 10.0.12.0/30 area 0
 network 10.0.23.0/30 area 0
exit
end
write memory
```

## r3

#### En r3 (vtysh)
```
configure terminal
interface eth0
 ip ospf passive
exit
interface eth1
 ip ospf network point-to-point
exit
interface eth2
 ip ospf network point-to-point
exit
router ospf
 ospf router-id 3.3.3.3
 network 192.168.3.0/24 area 0
 network 10.0.23.0/30 area 0
 network 10.0.13.0/30 area 0
exit
end
write memory
```

## Tarea 4: espera a que converja

OSPF tarda unos segundos en formar las adyacencias y calcular las rutas.

#### Anfitrión
```bash
sleep 30
```

## Tarea 5: verificación

En r1, `show ip ospf neighbor` debe mostrar a 2.2.2.2 y 3.3.3.3 en estado `Full/-` (el guion indica que no hay DR: es punto a punto). `show ip route ospf` muestra las dos LAN remotas con la marca `O>*`.

Desde pc1, `ping 192.168.3.10` responde con `ttl=62`: pc3 responde con 64 y la respuesta cruza r3 y r1. Si cortas el enlace r1-r3 con `sudo ./lab.sh averia cortar`, los dos extremos ven caer la interfaz, OSPF borra la adyacencia al momento y recalcula: en nuestra prueba el ping volvió con `ttl=61` (ahora a través de r2) en unos 6 segundos. Si el cable no se cayera del todo (por ejemplo, un switch en medio que sigue encendido), el router tendría que esperar el *dead interval*: 40 segundos sin hellos. `sudo ./lab.sh averia reparar` lo deja como estaba.

## Por qué cada cosa

- **router-id fijo.** Si no lo pones, FRR elige la IP más alta de las interfaces. Funciona, pero cambia si cambias una dirección, y en `show ip ospf neighbor` es mucho más fácil leer 2.2.2.2 que 10.0.23.1.
- **network ... area 0.** En FRR, el comando `network` dice en qué interfaces se activa OSPF: toda interfaz cuya IP caiga dentro de ese prefijo. Se usa la máscara normal (en Cisco IOS se usa una wildcard: `network 10.0.12.0 0.0.0.3 area 0`).
- **ip ospf passive en eth0.** La red de la LAN se anuncia a los demás routers, pero no se envían hellos por ella: en la LAN no hay routers, solo PC. Así nadie de la LAN puede montar una adyacencia falsa con el router y se ahorra tráfico. En Cisco IOS se escribe `passive-interface g0/0` dentro de `router ospf`; FRR 8.4 (la versión con la que lo hemos probado) también acepta esa forma, pero avisa de que está obsoleta y recomienda `ip ospf passive` en la interfaz.
- **Área única (0).** Con tres routers no hace falta dividir en áreas. Las áreas sirven para que redes grandes no recalculen todo ante cada cambio.
