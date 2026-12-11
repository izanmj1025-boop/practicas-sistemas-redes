# Práctica 4: errores típicos

Cada error de esta lista se ha provocado a propósito sobre la solución correcta para comprobar que `sudo ./lab.sh comprobar` lo detecta (ver `verificacion.md`).

Los bloques «Provocar» se ejecutan dentro de srv. Para que el cliente vuelva a pedir IP usan `./lab.sh renovar <pc>`, que suelta la concesión y pide otra (tú puedes hacer lo mismo desde fuera con `sudo ./lab.sh renovar pc1`). Cuando cambias `dhcpd.conf`, dhcpd no lo vuelve a leer solo: hay que pararlo (`kill $(cat /run/dhcpd.pid)`), esperar a que termine y arrancarlo otra vez.

Truco para ver qué hace el servidor: arráncalo en primer plano con `dhcpd -4 -f -d -lf /var/lib/dhcp/dhcpd.leases-lab eth0`. Escribe en pantalla cada DHCPDISCOVER, DHCPOFFER, DHCPREQUEST y DHCPACK (Ctrl+C para pararlo).

## 1. El servidor no tiene puerta de enlace
**Síntoma:** pc1 y pc2 reciben IP, pero pc3 (al otro lado del relay) no. **Por qué:** el relay entrega la petición a srv en unidifusión, desde 192.168.60.1. srv contesta a esa dirección, pero no sabe llegar a 192.168.60.0/24: sin ruta, la respuesta no sale. **Cómo se ve:** en srv, `ip route` no tiene `default`, y `ip route get 192.168.60.1` responde «Network is unreachable». **Arreglo:** `ip route add default via 192.168.50.1`.

#### Provocar en srv
```bash
ip route del default
./lab.sh renovar pc3 || true
```
<!-- espera: srv: puerta de enlace | pc3 recibe por DHCP una IP | pc3 recibe la puerta de enlace | pc3 hace ping a pc1 -->

## 2. Olvidar la subred del almacén
**Síntoma:** igual que el anterior: pc3 no recibe IP y el resto sí. **Por qué:** dhcpd elige la subred por el campo *giaddr* que pone el relay (192.168.60.1). Si no hay ninguna declaración `subnet` que contenga esa dirección, no sabe qué dar y no contesta. **Cómo se ve:** con dhcpd en primer plano: `DHCPDISCOVER from 02:00:00:00:60:13 via 192.168.60.1: unknown network segment`. **Arreglo:** añade el bloque `subnet 192.168.60.0 netmask 255.255.255.0 { ... }`.

#### Provocar en srv
```bash
sed -i '/^subnet 192.168.60.0/,/^}/d' /etc/dhcp/dhcpd.conf
p=$(cat /run/dhcpd.pid); kill "$p"; while kill -0 "$p" 2>/dev/null; do sleep 0.2; done
dhcpd -4 -q -lf /var/lib/dhcp/dhcpd.leases-lab eth0
./lab.sh renovar pc3 || true
```
<!-- espera: pc3 recibe por DHCP una IP | pc3 recibe la puerta de enlace | pc3 hace ping a pc1 -->

## 3. Escribir mal la MAC de la reserva
**Síntoma:** pc2 recibe una IP del rango (192.168.50.10x) en vez de la 192.168.50.20. No sale ningún error. **Por qué:** dhcpd busca la reserva por la MAC exacta del cliente. Si no coincide, pc2 es un cliente más. **Cómo se ve:** compara `ip link show eth0` en pc2 con la línea `hardware ethernet` de dhcpd.conf. **Arreglo:** copia la MAC del equipo, no la escribas de memoria.

#### Provocar en srv
```bash
sed -i 's/02:00:00:00:50:20/02:00:00:00:50:02/' /etc/dhcp/dhcpd.conf
p=$(cat /run/dhcpd.pid); kill "$p"; while kill -0 "$p" 2>/dev/null; do sleep 0.2; done
dhcpd -4 -q -lf /var/lib/dhcp/dhcpd.leases-lab eth0
./lab.sh renovar pc2
```
<!-- espera solo: pc2 recibe siempre 192.168.50.20 -->

## 4. Declarar solo la subred remota y no la del propio servidor
**Síntoma:** nadie recibe IP, ni siquiera por el relay, aunque `dhcpd -t` no da ningún error. **Por qué:** dhcpd solo escucha en las interfaces cuya red está declarada. Si falta la de eth0 (192.168.50.0/24), avisa y se cierra. **Cómo se ve:** al arrancarlo escribe `No subnet declaration for eth0 (192.168.50.2). ** Ignoring requests on eth0.` y el proceso desaparece. Fíjate en la lección: **que la sintaxis esté bien no significa que el servicio funcione**. Comprueba siempre que el proceso sigue vivo. **Arreglo:** declara también `subnet 192.168.50.0 netmask 255.255.255.0`, aunque no quisieras dar IP en esa red (puede ir vacía, sin `range`).

#### Provocar en srv
```bash
sed -i '/^subnet 192.168.50.0/,/^}/d' /etc/dhcp/dhcpd.conf
p=$(cat /run/dhcpd.pid); kill "$p"; while kill -0 "$p" 2>/dev/null; do sleep 0.2; done
dhcpd -4 -q -lf /var/lib/dhcp/dhcpd.leases-lab eth0 || true
./lab.sh renovar pc1 || true
./lab.sh renovar pc3 || true
```
<!-- espera: dhcpd está en marcha en srv | pc1 recibe por DHCP una IP | pc3 recibe por DHCP una IP -->

## 5. Olvidar la opción del servidor DNS
**Síntoma:** los clientes tienen IP y salen a otras redes, pero no resuelven nombres. Lo engañoso: si el cliente ya tenía un DNS de una concesión anterior, su `/etc/resolv.conf` lo conserva, y el fallo no aparece hasta que se configura un equipo nuevo. **Por qué:** si el servidor no envía `domain-name-servers`, dhclient deja los `nameserver` que ya había. **Cómo se ve:** en el fichero de concesiones del cliente (`/var/lib/dhcp/dhclient-pc1.leases`), la última concesión no tiene la línea `option domain-name-servers`. **Arreglo:** `option domain-name-servers 192.168.50.2;`.

#### Provocar en srv
```bash
sed -i '/domain-name-servers/d' /etc/dhcp/dhcpd.conf
p=$(cat /run/dhcpd.pid); kill "$p"; while kill -0 "$p" 2>/dev/null; do sleep 0.2; done
dhcpd -4 -q -lf /var/lib/dhcp/dhcpd.leases-lab eth0
./lab.sh renovar pc1
```
<!-- espera solo: pc1 recibe el DNS 192.168.50.2 -->
