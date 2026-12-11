# Práctica 3: errores típicos

Cada error de esta lista se ha provocado a propósito sobre la solución correcta para comprobar que `sudo ./lab.sh comprobar` lo detecta (ver `verificacion.md`). Los bloques «Provocar» usan `vtysh -N lab-rX` porque se ejecutan desde fuera de vtysh; dentro del router basta con `vtysh`.

Un detalle que confunde mucho: cuando un vecino deja de responder, OSPF no lo da por muerto hasta que pasa el *dead interval* (40 segundos por defecto). Por eso, tras provocar un error, esperamos 45-50 segundos antes de corregir. Si corriges antes, verás vecinos «Full» que en realidad ya no funcionan.

## 1. Olvidar anunciar la LAN
**Síntoma:** los routers son vecinos, pero nadie llega a pc2. **Por qué:** `network` no solo activa OSPF en los enlaces: también decide qué redes se anuncian. Si la LAN no entra en ningún `network`, OSPF no la conoce, y tampoco puede marcar eth0 como pasiva. **Cómo se ve:** en r1, `show ip route ospf` no tiene 192.168.2.0/24; en r2, `show ip ospf interface eth0` dice que OSPF no está activo en esa interfaz. **Arreglo:** en `router ospf` de r2, `network 192.168.2.0/24 area 0`.

#### Provocar en r2
```bash
vtysh -N lab-r2 -c "configure terminal" -c "router ospf" -c "no network 192.168.2.0/24 area 0"
sleep 15
```
<!-- espera: r2 eth0 (LAN) es pasiva | r1 aprende 192.168.2.0/24 | r3 aprende 192.168.2.0/24 | pc1 hace ping a pc2 | pc2 hace ping a pc3 -->

## 2. Tipo de red distinto en cada extremo del enlace
**Síntoma:** el más traicionero. `show ip ospf neighbor` muestra los dos vecinos en «Full» y todos los ping funcionan, pero el tráfico entre pc2 y pc3 da la vuelta por r1 (TTL 61 en vez de 62). **Por qué:** el tipo de red no viaja en el hello, así que la adyacencia se forma igual. Pero cada router describe el enlace de forma distinta en su LSA (uno como punto a punto y otro como red de tránsito) y el cálculo SPF exige que los dos extremos se vean mutuamente: como no cuadra, descarta ese enlace. **Cómo se ve:** `show ip ospf interface eth1` dice `Network Type BROADCAST` en r3 y `POINTOPOINT` en r2. **Arreglo:** `ip ospf network point-to-point` en los dos extremos.

#### Provocar en r3
```bash
vtysh -N lab-r3 -c "configure terminal" -c "interface eth1" -c "no ip ospf network point-to-point"
sleep 50
```
<!-- espera: r3 eth1 es un enlace punto a punto | La respuesta de pc3 a pc2 va por el enlace directo -->

## 3. Poner un extremo del enlace en otra área
**Síntoma:** r2 y r3 no son vecinos, aunque haya ping entre sus IP. **Por qué:** dos routers solo forman adyacencia si coinciden el área, la máscara de la red, los temporizadores hello y dead y la autenticación. **Cómo se ve:** el registro de r3 repite `ospf_read invalid Area ID 0.0.0.1` cada 10 segundos (un hello rechazado). **Arreglo:** el mismo `network 10.0.23.0/30 area 0` en los dos routers.

#### Provocar en r2
```bash
vtysh -N lab-r2 -c "configure terminal" -c "router ospf" -c "no network 10.0.23.0/30 area 0" -c "network 10.0.23.0/30 area 1"
sleep 45
```
<!-- espera: r2 tiene 2 vecinos | r3 tiene 2 vecinos -->

## 4. Marcar como pasiva una interfaz entre routers
**Síntoma:** r1 y r2 dejan de ser vecinos unos 40 segundos después del cambio, y pc1 llega a pc2 dando la vuelta por r3. **Por qué:** una interfaz pasiva no envía hellos, así que no puede tener vecinos. Pasiva solo tiene sentido donde no hay routers (la LAN). Pasa mucho al usar `passive-interface default` y olvidar las excepciones. **Cómo se ve:** `show ip ospf interface eth1` en r1 dice `No Hellos (Passive interface)`. **Arreglo:** `no ip ospf passive` en eth1 de r1.

#### Provocar en r1
```bash
vtysh -N lab-r1 -c "configure terminal" -c "interface eth1" -c "ip ospf passive"
sleep 45
```
<!-- espera: r1 tiene 2 vecinos | r2 tiene 2 vecinos | La respuesta de pc2 a pc1 va por el enlace directo -->

## 5. Copiar la configuración de un router a otro sin cambiar el router-id
**Síntoma:** caos: vecinos que no llegan a Full y redes que aparecen y desaparecen. **Por qué:** el router-id identifica a cada router en la base de datos de OSPF. Si dos routers usan el mismo, cada uno ve LSA «suyas» que no ha creado y las descarta o las pisa. **Cómo se ve:** `show ip ospf` en r3 dice `Router ID: 1.1.1.1`. Ojo: en FRR el cambio de router-id no se aplica hasta `clear ip ospf process`. **Arreglo:** `ospf router-id 3.3.3.3` y `clear ip ospf process`.

#### Provocar en r3
```bash
vtysh -N lab-r3 -c "configure terminal" -c "router ospf" -c "ospf router-id 1.1.1.1" -c "end" -c "clear ip ospf process"
sleep 30
```
<!-- espera: r3: OSPF activo con router-id 3.3.3.3 | r2 tiene 2 vecinos | r1 aprende 192.168.3.0/24 -->
