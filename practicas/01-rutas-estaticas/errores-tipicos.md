# Práctica 1: errores típicos

Cada error de esta lista se ha provocado a propósito sobre la solución correcta para comprobar que `sudo ./lab.sh comprobar` lo detecta (ver `verificacion.md`).

## 1. Olvidar activar el reenvío en un router
**Síntoma (si el router sin reenvío es r2):** pc1 llega a r1 y a r2, pero no más allá. **Por qué:** sin `ip_forward=1`, Linux descarta los paquetes que no van dirigidos a él. **Cómo se ve:** `sysctl net.ipv4.ip_forward` devuelve 0. **Arreglo:** `sysctl -w net.ipv4.ip_forward=1`.

#### Provocar en r2
```bash
sysctl -w net.ipv4.ip_forward=0
```
<!-- espera: r2 reenvía paquetes | pc1 hace ping a r3 | pc1 hace ping a pc3 -->

## 2. Configurar solo la ida
**Síntoma:** el ping de pc1 a pc3 falla, pero con `tcpdump` en pc3 ves llegar las peticiones. **Por qué:** la respuesta no sabe volver. Cada router decide solo, con su tabla, y la vuelta necesita sus propias rutas. **Arreglo:** revisa la ruta por defecto de r3 y la ruta de r2 hacia 192.168.10.0/24.

#### Provocar en r3
```bash
ip route del default
```
<!-- espera: r3: ruta por defecto hacia r2 | pc1 hace ping a pc3 -->

## 3. Poner /24 en un enlace entre routers
**Síntoma:** todo funciona, y por eso pasa desapercibido. **Por qué está mal:** r1 cree que toda la red 10.0.12.0/24 está conectada directamente a eth1. Si mañana se añade detrás de r2 una red 10.0.12.64/26, r1 intentará entregar esos paquetes directamente por eth1 (preguntará por ARP y nadie responderá) en vez de mandarlos a r2 por su ruta por defecto, porque la ruta /24 es más específica que la ruta por defecto. **Cómo se ve:** `ip -br addr` en r1 muestra 10.0.12.1/24. **Arreglo:** borra la dirección y ponla con /30. Ojo: al borrar una dirección, Linux borra también las rutas que dependían de ella. Compruébalo con `ip route` y vuelve a añadir la ruta por defecto.

#### Provocar en r1
```bash
ip addr del 10.0.12.1/30 dev eth1
ip addr add 10.0.12.1/24 dev eth1
ip route add default via 10.0.12.2   # al borrar la dirección, Linux borró también esta ruta
```
<!-- espera solo: r1 eth1 = 10.0.12.1/30 -->

## 4. Una ruta que no llegó a crearse
**Síntoma:** al escribir en r2 `ip route add 192.168.10.0/24 via 192.168.10.1`, Linux responde `Error: Nexthop has invalid gateway.` y la ruta no existe. **Por qué:** el siguiente salto tiene que ser un vecino directo (una dirección de una red conectada), no la puerta de enlace de la red remota. **Arreglo:** el siguiente salto de r2 hacia la Sede Norte es r1 por el enlace: 10.0.12.1. Lee siempre los mensajes de error: un comando que falla no deja nada configurado.

#### Provocar en r2
```bash
ip route del 192.168.10.0/24
```
<!-- espera: r2: ruta a 192.168.10.0/24 por r1 | pc3 hace ping a pc1 -->

## 5. Puerta de enlace equivocada en un PC
**Síntoma:** pc3 hace ping a su router (192.168.30.1), porque está en su misma red, pero no llega a nada que esté fuera de ella. **Por qué:** para salir de su red, pc3 manda los paquetes a 192.168.30.254, que no existe: la petición ARP no tiene respuesta. La puerta de enlace tiene que ser la dirección del router en la misma red (192.168.30.1). **Cómo se ve:** `ip route` muestra `default via 192.168.30.254` e `ip neigh` muestra 192.168.30.254 como `INCOMPLETE` o `FAILED`. **Arreglo:** `ip route replace default via 192.168.30.1`.

#### Provocar en pc3
```bash
ip route replace default via 192.168.30.254
```
<!-- espera: pc3: puerta de enlace 192.168.30.1 | pc3 hace ping a pc1 -->
