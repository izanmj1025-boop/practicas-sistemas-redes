# Supuesto práctico n.º 1 · TAI · Opción bloques II y IV: soluciones

Cada respuesta se ha comprobado ejecutando órdenes reales. Debajo de cada pregunta tienes las órdenes y su salida. La salida es real y no se ha editado; la orden se muestra simplificada cuando lleva rutas temporales u opciones del entorno de prueba. Donde una respuesta depende de una norma (RFC o IEEE), se cita.

Entorno: Ubuntu 24.04 (contenedor con kernel 6.18). Las preguntas de VLAN y RAID se han probado en una máquina virtual con el kernel de Ubuntu 6.8, porque necesitan módulos que el contenedor no tiene.

## Plantilla

| Pregunta | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| Respuesta | b | d | a | c | a | b | d | c | b | a |

| Pregunta | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 |
|---|---|---|---|---|---|---|---|---|---|---|
| Respuesta | c | d | a | d | b | c | c | a | d | b |

Reserva: R1) b, R2) d, R3) a.

**Cómo puntuarte:** aciertos − errores / 3. Ejemplo: 14 aciertos, 4 errores y 2 en blanco dan 14 − 1,33 = 12,67 puntos netos de 20.

## Pregunta 1. Respuesta correcta: b)

*Bloque IV · TCP/IP y OSI (direccionamiento)*

La delegación de Sevilla quiere dividir su red 10.20.64.0/18 en subredes del mismo tamaño, cada una con capacidad para al menos 400 equipos. ¿Qué máscara permite obtener el mayor número de subredes cumpliendo ese requisito?

**Por qué es la b).** Hacen falta 9 bits de host, porque 2⁹ − 2 = 510 ≥ 400 y con 8 bits solo hay 254. El prefijo queda en 32 − 9 = /23, es decir, 255.255.254.0. Dentro de un /18 eso da 2⁽²³⁻¹⁸⁾ = 32 subredes.

- **a)** 255.255.252.0: Es un /22: admite 1.022 equipos por subred, así que cumple, pero solo da 16 subredes. Desperdicia direcciones.
- **c)** 255.255.255.0: Es un /24: solo admite 254 equipos por subred. No cumple el requisito de 400.
- **d)** 255.255.248.0: Es un /21: cumple de sobra (2.046 equipos), pero solo da 8 subredes.

**Comprobación en máquina** (2026-12-10 19:47 UTC, kernel 6.18.44-fc-v1478):

```
$ python3 <<'EOF'
import ipaddress
red = ipaddress.ip_network("10.20.64.0/18")
print("Prefijo  Máscara           Equipos/subred  Subredes")
for p in range(21, 26):
    m = ipaddress.ip_network(f"0.0.0.0/{p}").netmask
    print(f"/{p}      {str(m):<17} {2**(32-p)-2:>14}  {2**(p-18):>8}")
validos = [p for p in range(18, 31) if 2**(32-p) - 2 >= 400]
mejor = max(validos)
print("Prefijo más largo con al menos 400 equipos: /%d = %s" % (mejor, ipaddress.ip_network(f"0.0.0.0/{mejor}").netmask))
EOF
Prefijo  Máscara           Equipos/subred  Subredes
/21      255.255.248.0               2046         8
/22      255.255.252.0               1022        16
/23      255.255.254.0                510        32
/24      255.255.255.0                254        64
/25      255.255.255.128              126       128
Prefijo más largo con al menos 400 equipos: /23 = 255.255.254.0
```

## Pregunta 2. Respuesta correcta: d)

*Bloque IV · TCP/IP y OSI (direccionamiento)*

Con la máscara de la pregunta anterior, y numerando las subredes desde 10.20.64.0, ¿cuál es la dirección de difusión (broadcast) de la tercera subred?

**Por qué es la d).** Cada /23 ocupa 2 valores del tercer octeto: 10.20.64.0, 10.20.66.0 y 10.20.68.0. La tercera es 10.20.68.0/23, que va de 10.20.68.0 a 10.20.69.255. La última dirección es la de difusión.

- **a)** 10.20.68.255: Sería la difusión de un /24. En un /23 la subred 10.20.68.0 abarca también 10.20.69.x.
- **b)** 10.20.70.255: Es la difusión de 10.20.70.0/24. Con /23, 10.20.70.255 ni siquiera es una difusión: es una dirección de equipo de la cuarta subred (10.20.70.0/23, que termina en 10.20.71.255).
- **c)** 10.20.67.255: Es la difusión de la segunda subred (10.20.66.0/23).

**Comprobación en máquina** (2026-12-10 19:47 UTC, kernel 6.18.44-fc-v1478):

```
$ python3 <<'EOF'
import ipaddress
subredes = list(ipaddress.ip_network("10.20.64.0/18").subnets(new_prefix=23))
for i, s in enumerate(subredes[:4], 1):
    print(f"Subred {i}: {s.network_address}/23  difusión {s.broadcast_address}")
EOF
Subred 1: 10.20.64.0/23  difusión 10.20.65.255
Subred 2: 10.20.66.0/23  difusión 10.20.67.255
Subred 3: 10.20.68.0/23  difusión 10.20.69.255
Subred 4: 10.20.70.0/23  difusión 10.20.71.255
```

## Pregunta 3. Respuesta correcta: a)

*Bloque IV · Redes locales (dispositivos de interconexión, VLAN)*

Por los enlaces troncales entre switches viajan tramas de varias VLAN con la etiqueta IEEE 802.1Q. ¿Cuántos bytes añade esa etiqueta a cada trama y qué identificadores de VLAN se pueden asignar?

**Por qué es la a).** La etiqueta 802.1Q añade 4 bytes: 2 de TPID (0x8100) y 2 de TCI. Dentro del TCI, el VLAN ID ocupa 12 bits (4.096 valores), de los que el 0 y el 4095 están reservados. Quedan 4.094 VLAN asignables.

- **b)** 2 bytes; los VLAN ID válidos van del 0 al 4095: La etiqueta tiene 4 bytes (2 de TPID y 2 de TCI). Además, los valores 0 y 4095 están reservados por la norma.
- **c)** 4 bytes; los VLAN ID válidos van del 0 al 4095: Los 4 bytes son correctos, pero el 0 (solo prioridad) y el 4095 están reservados.
- **d)** 8 bytes; los VLAN ID válidos van del 1 al 1024: Confunde la etiqueta con el doble etiquetado (802.1ad, Q-in-Q). El VLAN ID tiene 12 bits, no 10.

**Norma:** IEEE 802.1Q-2022, apartado 9.6 (VID 0 y FFF reservados).

**Comprobación en máquina** (2026-12-10 20:11 UTC, kernel 6.8.0-155-generic):

```
# Dos equipos unidos por un cable: 192.0.2.0/24 sin etiqueta y 198.51.100.0/24 en la VLAN 10

b# tcpdump -e -n -c 2 -i eth0 'icmp[icmptype]==icmp-echo'   (mientras a hace ping a .2 sin VLAN y en la VLAN 10)
tcpdump: verbose output suppressed, use -v[v]... for full protocol decode
listening on eth0, link-type EN10MB (Ethernet), snapshot length 262144 bytes
20:11:06.086485 72:9c:b4:42:57:6c > da:7a:42:c6:71:98, ethertype IPv4 (0x0800), length 98: 192.0.2.1 > 192.0.2.2: ICMP echo request, id 262, seq 1, length 64
20:11:06.835826 72:9c:b4:42:57:6c > da:7a:42:c6:71:98, ethertype 802.1Q (0x8100), length 102: vlan 10, p 0, ethertype IPv4 (0x0800), 198.51.100.1 > 198.51.100.2: ICMP echo request, id 271, seq 1, length 64
2 packets captured
2 packets received by filter
0 packets dropped by kernel

a# ip link add link eth0 name eth0.4095 type vlan id 4095
Error: 8021q: Invalid VLAN id.

a# ip link add link eth0 name eth0.4094 type vlan id 4094 && echo 'creada'
creada

a# ip link add link eth0 name eth0.0 type vlan id 0 && echo 'creada'
creada

# Linux deja crear una interfaz con id 0: sirve para tramas con solo prioridad (priority-tagged), que la norma no cuenta como VLAN asignable. El 4095 lo rechaza el propio kernel.

# Diferencia de longitud entre la trama etiquetada y la normal: 4 bytes
```

## Pregunta 4. Respuesta correcta: c)

*Bloque IV · Administración de redes de área local*

Los PC de la VLAN de Registro (10.20.10.0/24) no reciben dirección del servidor DHCP de srv-exp, que está en la VLAN del CPD. En srv-exp ya existe un ámbito para 10.20.10.0/24. ¿Qué falta?

**Por qué es la c).** El cliente aún no tiene IP y pide por difusión, que no cruza el router. El agente de retransmisión escucha esa difusión en la VLAN de Registro, la reenvía por unidifusión a srv-exp e incluye su propia dirección (giaddr, 10.20.10.1). Por ella, el servidor sabe de qué ámbito dar la dirección.

- **a)** Abrir el puerto 53/UDP en el cortafuegos de srv-exp: El 53 es DNS. DHCP usa los puertos 67 (servidor) y 68 (cliente) de UDP.
- **b)** Cambiar la máscara de los PC a /16 para que su DHCPDISCOVER llegue al CPD: El DHCPDISCOVER se envía a 255.255.255.255, una difusión limitada que ningún router reenvía, sea cual sea la máscara.
- **d)** Dar a los PC la puerta de enlace por DHCP en la opción 6: La opción 6 es la de servidores DNS (la puerta de enlace es la opción 3). Y el problema es que el DISCOVER ni siquiera llega al servidor.

**Norma:** RFC 2131 (apartados 3.1 y 4.1, giaddr) y RFC 1542 (agentes de retransmisión BOOTP/DHCP).

**Comprobación en máquina** (2026-12-10 20:07 UTC, kernel 6.18.44-fc-v1478):

```
# pc (VLAN de Registro) --- rt (10.20.10.1 | 10.20.1.1) --- srv-exp (10.20.1.10)

$ cat dhcpd.conf
authoritative;
default-lease-time 600;
max-lease-time 7200;
# Red del CPD, donde está srv-exp: se declara para que dhcpd escuche en ella
subnet 10.20.1.0 netmask 255.255.255.0 { }
# Ámbito de la VLAN de Registro
subnet 10.20.10.0 netmask 255.255.255.0 {
  range 10.20.10.100 10.20.10.150;
  option routers 10.20.10.1;
  option domain-name-servers 10.20.1.10;
}

pc# dhclient -4 -1 -v eth0     (sin agente de retransmisión; líneas DHCP)
DHCPDISCOVER on eth0 to 255.255.255.255 port 67 interval 3 (xid=0x36b18727)
DHCPDISCOVER on eth0 to 255.255.255.255 port 67 interval 4 (xid=0x36b18727)
No DHCPOFFERS received.

srv# (registro de dhcpd: peticiones recibidas)
(ninguna)

rt# dhcrelay -4 -d -id eth0 -iu eth1 10.20.1.10     (agente de retransmisión hacia srv-exp)

pc# dhclient -4 -1 -v eth0     (con agente de retransmisión; líneas DHCP)
DHCPDISCOVER on eth0 to 255.255.255.255 port 67 interval 3 (xid=0xe7c07d44)
DHCPOFFER of 10.20.10.100 from 10.20.10.1
DHCPREQUEST for 10.20.10.100 on eth0 to 255.255.255.255 port 67 (xid=0x447dc0e7)
DHCPACK of 10.20.10.100 from 10.20.10.1 (xid=0xe7c07d44)

srv# (registro de dhcpd)
DHCPDISCOVER from 1a:20:60:13:29:f4 via 10.20.10.1
DHCPOFFER on 10.20.10.100 to 1a:20:60:13:29:f4 via 10.20.10.1
DHCPREQUEST for 10.20.10.100 (10.20.1.10) from 1a:20:60:13:29:f4 via 10.20.10.1
DHCPACK on 10.20.10.100 to 1a:20:60:13:29:f4 via 10.20.10.1
DHCPDISCOVER from 1a:20:60:13:29:f4 via 10.20.10.1
DHCPOFFER on 10.20.10.100 to 1a:20:60:13:29:f4 (vm) via 10.20.10.1

# Si el xid del REQUEST aparece con los bytes al revés, es una rareza del registro de dhclient: la transacción es la misma.

$ getent services bootps bootpc domain     (puertos de DHCP y de DNS)
bootps                67/udp
bootpc                68/udp
domain                53/tcp
```

## Pregunta 5. Respuesta correcta: a)

*Bloque IV · Internet: arquitectura de red (DNS)*

Un técnico ejecuta `dig -x 10.20.1.10 @10.20.1.10` y no obtiene ningún nombre. ¿Qué hay que añadir en BIND para que esa consulta devuelva srv-exp.iad.test?

**Por qué es la a).** La resolución inversa consulta el nombre 10.1.20.10.in-addr.arpa, que pertenece a la zona 1.20.10.in-addr.arpa. Ahí, un registro PTR asocia el «10» al nombre del equipo.

- **b)** Un registro «10.20.1.10 IN CNAME srv-exp» en la zona iad.test: Un CNAME crea un alias de un nombre a otro nombre. No resuelve direcciones a nombres.
- **c)** Un segundo registro «srv-exp IN A 10.20.1.10» en la zona iad.test: Los registros A resuelven nombre → dirección. La consulta inversa busca en otra rama del árbol DNS.
- **d)** Una zona 10.1.20.10.in-addr.arpa con un registro A: Las zonas inversas se definen por octetos completos: para 10.20.1.x lo habitual es 1.20.10.in-addr.arpa. Y la resolución inversa usa registros PTR, no A.

**Norma:** RFC 1035, apartado 3.5.

**Comprobación en máquina** (2026-12-10 19:48 UTC, kernel 6.18.44-fc-v1478):

```
dns# dig -x 10.20.1.10 @127.0.0.1     (solo con la zona iad.test)
;; ->>HEADER<<- opcode: QUERY, status: REFUSED, id: 7607

$ cat db.10.20.1
$TTL 3600
@    IN SOA ns1.iad.test. hostmaster.iad.test. ( 2026121001 3600 900 604800 300 )
     IN NS  ns1.iad.test.
10   IN PTR srv-exp.iad.test.
25   IN PTR correo.iad.test.

$ named-checkzone 1.20.10.in-addr.arpa db.10.20.1
zone 1.20.10.in-addr.arpa/IN: loaded serial 2026121001
OK

dns# dig -x 10.20.1.10 @127.0.0.1 +noall +answer     (con la zona inversa)
10.1.20.10.in-addr.arpa. 3600	IN	PTR	srv-exp.iad.test.
```

## Pregunta 6. Respuesta correcta: b)

*Bloque IV · Administración de servidores de correo electrónico*

En el extracto de la zona aparece «IN MX 10 correo.iad.test.». ¿Qué significa el número 10?

**Por qué es la b).** El campo numérico del MX es la preferencia. Un servidor que envía correo a @iad.test ordena los MX de menor a mayor y prueba primero el de valor más bajo.

- **a)** Es el TTL del registro en minutos: El TTL, si se escribe, va antes del tipo (delante o detrás de IN). Si no se escribe, se aplica $TTL, aquí 3.600 segundos.
- **c)** Es el peso para repartir la carga en proporción, como en los registros SRV: El peso proporcional existe en SRV (RFC 2782), no en MX.
- **d)** Es el puerto TCP del servidor de correo: El MX no lleva puerto: SMTP entre servidores usa siempre el 25.

**Norma:** RFC 5321, apartado 5.1.

**Comprobación en máquina** (2026-12-10 20:07 UTC, kernel 6.18.44-fc-v1478):

```
dns# dig MX iad.test @127.0.0.1 +noall +answer
iad.test.		3600	IN	MX	10 correo.iad.test.

# El DNS devuelve el número tal cual. Su significado lo fija el RFC 5321, apartado 5.1: los MX se ordenan
# por preferencia y los de número más bajo son los preferidos.
```

## Pregunta 7. Respuesta correcta: d)

*Bloque IV · Administración de servidores de correo electrónico*

Los empleados envían correo desde su cliente al servidor con autenticación y STARTTLS. ¿Qué puerto estándar usa ese servicio de envío (submission)?

**Por qué es la d).** El envío de mensajes desde el cliente (message submission) usa el puerto 587 con STARTTLS. El 465 es la variante con TLS implícito.

- **a)** 25/TCP: Es el puerto de SMTP entre servidores (relay). Muchos operadores lo bloquean para clientes.
- **b)** 993/TCP: Es IMAP sobre TLS: sirve para leer el buzón, no para enviar.
- **c)** 110/TCP: Es POP3, también para leer el correo.

**Norma:** RFC 6409 (puerto 587) y RFC 8314 (465 con TLS implícito).

**Comprobación en máquina** (2026-12-10 19:48 UTC, kernel 6.18.44-fc-v1478):

```
$ grep -E '^(smtp|submission|submissions|pop3|imaps)\s' /etc/services
smtp		25/tcp		mail
pop3		110/tcp		pop-3		# POP version 3
submissions	465/tcp		ssmtp smtps urd # Submission over TLS [RFC8314]
submission	587/tcp				# Submission [RFC4409]
imaps		993/tcp				# IMAP over SSL

# Norma: RFC 6409 (message submission, puerto 587) y RFC 8314 (465 con TLS implícito).
```

## Pregunta 8. Respuesta correcta: c)

*Bloque IV · Administración del sistema operativo*

Tras arrancar BIND en srv-exp, ¿qué orden muestra los puertos TCP en escucha junto al proceso que los ha abierto?

**Por qué es la c).** En `ss`, -t significa TCP, -l solo los sockets en escucha, -n sin resolver nombres y -p el proceso propietario (requiere root).

- **a)** `ss -ulnp`: Muestra los puertos UDP, no los TCP. BIND escucha en el 53 por los dos protocolos.
- **b)** `ip -s link`: Muestra estadísticas de las interfaces (bytes y errores), no puertos.
- **d)** `netstat -rn`: Muestra la tabla de rutas.

**Comprobación en máquina** (2026-12-10 19:48 UTC, kernel 6.18.44-fc-v1478):

```
dns# ss -tlnp
State  Recv-Q Send-Q Local Address:Port Peer Address:PortProcess                          
LISTEN 0      5          127.0.0.1:953       0.0.0.0:*    users:(("named",pid=9212,fd=69))
LISTEN 0      5          127.0.0.1:953       0.0.0.0:*    users:(("named",pid=9212,fd=67))
LISTEN 0      5          127.0.0.1:953       0.0.0.0:*    users:(("named",pid=9212,fd=68))
LISTEN 0      5          127.0.0.1:953       0.0.0.0:*    users:(("named",pid=9212,fd=70))
LISTEN 0      10         127.0.0.1:53        0.0.0.0:*    users:(("named",pid=9212,fd=60))
LISTEN 0      10         127.0.0.1:53        0.0.0.0:*    users:(("named",pid=9212,fd=61))
LISTEN 0      10         127.0.0.1:53        0.0.0.0:*    users:(("named",pid=9212,fd=63))
LISTEN 0      10         127.0.0.1:53        0.0.0.0:*    users:(("named",pid=9212,fd=59))

dns# ss -ulnp
State  Recv-Q Send-Q Local Address:Port Peer Address:PortProcess                          
UNCONN 0      0          127.0.0.1:53        0.0.0.0:*    users:(("named",pid=9212,fd=58))
UNCONN 0      0          127.0.0.1:53        0.0.0.0:*    users:(("named",pid=9212,fd=57))
UNCONN 0      0          127.0.0.1:53        0.0.0.0:*    users:(("named",pid=9212,fd=56))
UNCONN 0      0          127.0.0.1:53        0.0.0.0:*    users:(("named",pid=9212,fd=55))
```

## Pregunta 9. Respuesta correcta: b)

*Bloque IV · Administración del sistema operativo (usuarios y permisos)*

El directorio compartido /srv/expedientes pertenece al grupo «expedientes». El propietario y el grupo deben poder leer, escribir y entrar; el resto no debe tener ningún permiso, y los ficheros nuevos deben pertenecer al grupo del directorio. ¿Qué orden lo consigue?

**Por qué es la b).** El primer dígito 2 activa el bit setgid. En un directorio hace que los ficheros creados dentro hereden su grupo. 770 da rwx al propietario y al grupo y nada al resto.

- **a)** `chmod 0770 /srv/expedientes`: Da los permisos correctos, pero los ficheros nuevos tendrían el grupo principal de quien los crea.
- **c)** `chmod 1770 /srv/expedientes`: El 1 es el bit sticky: impide borrar ficheros ajenos, pero no hace que los ficheros nuevos hereden el grupo.
- **d)** `chmod 4770 /srv/expedientes`: El 4 es setuid, que Linux ignora en los directorios.

**Comprobación en máquina** (2026-12-10 19:48 UTC, kernel 6.18.44-fc-v1478):

```
$ chgrp expedientes exp-2770; chmod 2770 exp-2770; touch exp-2770/informe.txt; stat -c '%a %A %G  %n' ...
2770 drwxrws--- expedientes  exp-2770
644 -rw-r--r-- expedientes  exp-2770/informe.txt

$ chgrp expedientes exp-0770; chmod 0770 exp-0770; touch exp-0770/informe.txt; stat -c '%a %A %G  %n' ...
770 drwxrwx--- expedientes  exp-0770
644 -rw-r--r-- root  exp-0770/informe.txt

$ chgrp expedientes exp-1770; chmod 1770 exp-1770; touch exp-1770/informe.txt; stat -c '%a %A %G  %n' ...
1770 drwxrwx--T expedientes  exp-1770
644 -rw-r--r-- root  exp-1770/informe.txt

$ chgrp expedientes exp-4770; chmod 4770 exp-4770; touch exp-4770/informe.txt; stat -c '%a %A %G  %n' ...
4770 drwsrwx--- expedientes  exp-4770
644 -rw-r--r-- root  exp-4770/informe.txt

# Ejecutado como root (grupo principal root). Solo con 2770 el fichero nuevo hereda el grupo expedientes.
```

## Pregunta 10. Respuesta correcta: a)

*Bloque IV · Administración del sistema operativo (usuarios y permisos)*

Un script de la aplicación se ejecuta con `umask 027`. ¿Qué permisos tendrá un fichero que cree con `touch`?

**Por qué es la a).** Los ficheros nuevos parten de 666 y la umask quita bits: 666 sin 027 da 640. Los directorios parten de 777 y quedarían en 750.

- **b)** 750 (rwxr-x---): Son los permisos que tendría un directorio nuevo: los directorios parten de 777.
- **c)** 027 (----w-rwx): La umask indica los permisos que se quitan, no los que se dan.
- **d)** 644 (rw-r--r--): Es el resultado con la umask habitual 022.

**Comprobación en máquina** (2026-12-10 19:48 UTC, kernel 6.18.44-fc-v1478):

```
$ umask 027; touch fichero; mkdir carpeta; stat -c '%a %A  %n' fichero carpeta
640 -rw-r-----  fichero
750 drwxr-x---  carpeta
```

## Pregunta 11. Respuesta correcta: c)

*Bloque IV · Administración del sistema operativo*

Hay que programar la copia de seguridad de la base de datos de lunes a viernes a las 23:30. ¿Qué línea hay que añadir con `crontab -e`?

**Por qué es la c).** El orden de los campos es minuto, hora, día del mes, mes y día de la semana. En el quinto, 1-5 son de lunes a viernes.

- **a)** `23 30 * * 1-5 /usr/local/bin/copia.sh`: Invierte minuto y hora: la hora 30 no existe y cron rechaza la línea.
- **b)** `30 23 1-5 * * /usr/local/bin/copia.sh`: 1-5 en el tercer campo son los días 1 a 5 de cada mes.
- **d)** `30 23 * 1-5 * /usr/local/bin/copia.sh`: 1-5 en el cuarto campo son los meses de enero a mayo.

**Comprobación en máquina** (2026-12-10 20:07 UTC, kernel 6.18.44-fc-v1478):

```
$ python3 <<'EOF'
from datetime import datetime
from croniter import croniter
dias = ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"]
inicio = datetime(2026, 12, 11, 0, 0)   # viernes
for expr in ["30 23 * * 1-5", "23 30 * * 1-5", "30 23 1-5 * *", "30 23 * 1-5 *"]:
    try:
        it = croniter(expr, inicio)
        sig = [it.get_next(datetime) for _ in range(6)]
        print(f"{expr:<15} ->", ", ".join(f"{dias[x.weekday()]} {x:%d-%m %H:%M}" for x in sig))
    except Exception as e:
        print(f"{expr:<15} -> ERROR: {e}")
EOF
30 23 * * 1-5   -> vie 11-12 23:30, lun 14-12 23:30, mar 15-12 23:30, mié 16-12 23:30, jue 17-12 23:30, vie 18-12 23:30
23 30 * * 1-5   -> ERROR: [23 30 * * 1-5] is not acceptable, out of range
30 23 1-5 * *   -> vie 01-01 23:30, sáb 02-01 23:30, dom 03-01 23:30, lun 04-01 23:30, mar 05-01 23:30, lun 01-02 23:30
30 23 * 1-5 *   -> vie 01-01 23:30, sáb 02-01 23:30, dom 03-01 23:30, lun 04-01 23:30, mar 05-01 23:30, mié 06-01 23:30

# croniter interpreta la sintaxis de cron. Las 6 próximas ejecuciones desde el viernes 11-12-2026.

$ crontab -u copias  (instalar «23 30 * * 1-5 /usr/local/bin/copia.sh»)
"/tmp/tai/crontab0":0: bad hour
errors in crontab file, can't install.

$ crontab -u copias  (instalar «30 23 * * 1-5 /usr/local/bin/copia.sh»)
30 23 * * 1-5 /usr/local/bin/copia.sh
```

## Pregunta 12. Respuesta correcta: d)

*Bloque IV · Sistemas de almacenamiento y su virtualización*

¿Qué capacidad útil tendrá el RAID 5 de cuatro discos de 2 TB y cuántos discos pueden fallar a la vez sin perder datos?

**Por qué es la d).** RAID 5 reparte una paridad equivalente a un disco: capacidad = (n − 1) × tamaño = 3 × 2 TB = 6 TB. Con un disco caído el volumen sigue funcionando en modo degradado. Con dos, falla.

- **a)** 8 TB; no tolera ningún fallo: Es un RAID 0: suma todos los discos y no tiene redundancia.
- **b)** 4 TB; pueden fallar 2 discos: Son las cifras de un RAID 6 de cuatro discos (dos de paridad), no de un RAID 5.
- **c)** 6 TB; pueden fallar 2 discos: La capacidad es la correcta, pero con una sola paridad el segundo fallo destruye el volumen.

**Comprobación en máquina** (2026-12-10 20:10 UTC, kernel 6.8.0-155-generic):

```
# Cuatro discos simulados de 128 MiB (en lugar de 2 TB): la proporción es la misma

$ mdadm --create /dev/md0 --level=5 --raid-devices=4 --assume-clean --run (4 discos)
mdadm: array /dev/md0 started.

$ mdadm --detail /dev/md0 | grep -E 'Raid Level|Array Size|Used Dev Size|Raid Devices|State :'
        Raid Level : raid5
        Array Size : 387072 (378.00 MiB 396.36 MB)
     Used Dev Size : 129024 (126.00 MiB 132.12 MB)
      Raid Devices : 4
             State : clean

$ # huella de 16 MiB de datos: el original y lo que se lee del RAID
3cec70f6ea6d3567
3cec70f6ea6d3567

$ mdadm /dev/md0 --fail (disco 2); mdadm --detail; leer de nuevo los 16 MiB
mdadm: set /dev/loop1 faulty in /dev/md0
             State : clean, degraded 
    Failed Devices : 1
3cec70f6ea6d3567

$ mdadm --stop /dev/md0; mdadm --assemble con 3 de los 4 discos; leer los 16 MiB
mdadm: /dev/md0 has been started with 3 drives (out of 4).
3cec70f6ea6d3567

$ mdadm --stop /dev/md0; mdadm --assemble con 2 de los 4 discos
mdadm: failed to RUN_ARRAY /dev/md0: Input/output error
mdadm: Not enough devices to start the array.

# Array Size = 387072 KiB = 3 × Used Dev Size (129024 KiB): (n − 1) discos útiles
```

## Pregunta 13. Respuesta correcta: a)

*Bloque IV · Seguridad perimetral*

Un técnico de la delegación de Sevilla, con la IP 10.20.70.15, intenta conectarse por SSH a srv-exp. Con el cortafuegos del enunciado, ¿qué ocurre?

**Por qué es la a).** Las reglas se evalúan en orden y gana la primera que coincide. La 3 no coincide (otra /18) y la 4 coincide con todo el SSH restante: REJECT devuelve un error ICMP y el cliente ve «Connection refused» al momento.

- **b)** Se acepta por la regla 3, porque su IP es de la red del organismo: La regla 3 solo admite 10.20.0.0/18 (de 10.20.0.0 a 10.20.63.255). Sevilla es 10.20.64.0/18.
- **c)** Se descarta en silencio por la política DROP y el cliente espera hasta agotar el tiempo: Antes de llegar a la política se aplica la regla 4, que es REJECT y responde con un error.
- **d)** Se acepta por la regla 2, que permite las conexiones ya establecidas: Una conexión nueva está en estado NEW, no ESTABLISHED.

**Comprobación en máquina** (2026-12-10 19:50 UTC, kernel 6.18.44-fc-v1478):

```
srv# iptables -P INPUT DROP
srv# iptables -A INPUT -i lo -j ACCEPT
srv# iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
srv# iptables -A INPUT -p tcp --dport 22 -s 10.20.0.0/18 -j ACCEPT
srv# iptables -A INPUT -p tcp --dport 22 -j REJECT
srv# iptables -A INPUT -p tcp --dport 443 -j ACCEPT

madrid# conectar a 10.20.1.10:22 desde 10.20.5.5 (Madrid)
Conexión establecida
tiempo: 0.00 s

sevilla# conectar a 10.20.1.10:22 desde 10.20.70.15 (Sevilla)
ConnectionRefusedError [Errno 111] Connection refused
tiempo: 0.00 s

srv# iptables -L INPUT -v -n --line-numbers
Chain INPUT (policy DROP 0 packets, 0 bytes)
num   pkts bytes target     prot opt in     out     source               destination         
1        0     0 ACCEPT     0    --  lo     *       0.0.0.0/0            0.0.0.0/0           
2        3   156 ACCEPT     0    --  *      *       0.0.0.0/0            0.0.0.0/0            ctstate RELATED,ESTABLISHED
3        1    60 ACCEPT     6    --  *      *       10.20.0.0/18         0.0.0.0/0            tcp dpt:22
4        1    60 REJECT     6    --  *      *       0.0.0.0/0            0.0.0.0/0            tcp dpt:22 reject-with icmp-port-unreachable
5        0     0 ACCEPT     6    --  *      *       0.0.0.0/0            0.0.0.0/0            tcp dpt:443
```

## Pregunta 14. Respuesta correcta: d)

*Bloque IV · Seguridad perimetral (NAT)*

Para que los equipos de Sevilla salgan a Internet con la IP pública del router de la delegación, que es dinámica, ¿qué regla se añade en ese router?

**Por qué es la d).** MASQUERADE es un SNAT que usa la dirección que tenga la interfaz de salida en cada momento, ideal con IP dinámica. Va en la cadena POSTROUTING de la tabla nat, justo antes de que el paquete salga por eth1.

- **a)** `iptables -t nat -A PREROUTING -i eth1 -j MASQUERADE`: MASQUERADE cambia el origen y solo se admite en POSTROUTING. iptables rechaza la regla.
- **b)** `iptables -A FORWARD -o eth1 -j MASQUERADE`: MASQUERADE solo existe en la tabla nat. En filter, iptables rechaza la regla.
- **c)** `iptables -t nat -A POSTROUTING -o eth1 -j DNAT --to-destination 10.20.64.1`: DNAT cambia el destino y solo se admite en PREROUTING y OUTPUT.

**Comprobación en máquina** (2026-12-10 19:50 UTC, kernel 6.18.44-fc-v1478):

```
pc# pedir http://203.0.113.10/ (sin NAT)
Fallo: <urlopen error timed out>

rt# iptables -t nat -A PREROUTING -i eth1 -j MASQUERADE
iptables v1.8.10 (nf_tables):  RULE_APPEND failed (Invalid argument): rule in chain PREROUTING

rt# iptables -A FORWARD -o eth1 -j MASQUERADE
iptables v1.8.10 (nf_tables):  RULE_APPEND failed (Invalid argument): rule in chain FORWARD

rt# iptables -t nat -A POSTROUTING -o eth1 -j DNAT --to-destination 10.20.64.1
iptables v1.8.10 (nf_tables):  RULE_APPEND failed (Invalid argument): rule in chain POSTROUTING

rt# iptables -t nat -A POSTROUTING -o eth1 -j MASQUERADE
regla aceptada

pc# pedir http://203.0.113.10/ (con MASQUERADE)
200 OK

inet# (registro del servidor web: IP de origen que ve Internet)
203.0.113.2 "GET / HTTP/1.1" 200 -
```

## Pregunta 15. Respuesta correcta: b)

*Bloque II · Sistemas de gestión de bases de datos relacionales*

¿Qué consulta devuelve las unidades con más de 2 expedientes ABIERTOS y cuántos tiene cada una?

**Por qué es la b).** WHERE filtra filas antes de agrupar (solo las abiertas), GROUP BY agrupa por unidad y HAVING filtra los grupos por el resultado del agregado.

- **a)** `SELECT id_unidad, COUNT(*) FROM expedientes WHERE estado = 'ABIERTO' AND COUNT(*) > 2 GROUP BY id_unidad;`: Las funciones de agregado no se pueden usar en WHERE, que filtra filas antes de agrupar. Da error.
- **c)** `SELECT id_unidad, COUNT(*) FROM expedientes GROUP BY id_unidad HAVING COUNT(*) > 2;`: Funciona, pero cuenta también los expedientes cerrados, así que puede devolver unidades que no cumplen (con los datos de prueba, la unidad 2: 3 expedientes, solo 2 abiertos).
- **d)** `SELECT id_unidad, COUNT(*) FROM expedientes GROUP BY id_unidad HAVING estado = 'ABIERTO' AND COUNT(*) > 2;`: En HAVING solo se pueden usar columnas agrupadas o agregados. estado no lo es: da error.

**Comprobación en máquina** (2026-12-10 20:07 UTC, kernel 6.18.44-fc-v1478):

```
$ psql   (datos de prueba)
DROP TABLE IF EXISTS expedientes; DROP TABLE IF EXISTS unidades;
CREATE TABLE unidades (id_unidad INTEGER PRIMARY KEY, nombre VARCHAR(50));
CREATE TABLE expedientes (id INTEGER PRIMARY KEY, id_unidad INTEGER REFERENCES unidades(id_unidad),
                          estado VARCHAR(10), fecha_alta DATE);
INSERT INTO unidades VALUES (1,'Registro'),(2,'Archivo'),(3,'Digitalización'),(4,'Préstamos');
INSERT INTO expedientes VALUES
 (1,1,'ABIERTO','2026-10-01'),(2,1,'ABIERTO','2026-10-02'),(3,1,'ABIERTO','2026-10-03'),(4,1,'CERRADO','2026-09-01'),
 (5,2,'ABIERTO','2026-10-04'),(6,2,'ABIERTO','2026-10-05'),(7,2,'CERRADO','2026-09-02'),
 (8,3,'ABIERTO','2026-10-06'),(9,3,'ABIERTO','2026-10-07'),(10,3,'ABIERTO','2026-10-08'),(11,3,'ABIERTO','2026-10-09'),
 (12,3,'CERRADO','2026-09-03'),(13,3,'CERRADO','2026-09-04');

tai=# SELECT id_unidad, COUNT(*) FROM expedientes WHERE estado = 'ABIERTO' GROUP BY id_unidad HAVING COUNT(*) > 2 ORDER BY 1;
 id_unidad | count 
-----------+-------
         1 |     3
         3 |     4
(2 rows)

tai=# SELECT id_unidad, COUNT(*) FROM expedientes WHERE estado = 'ABIERTO' AND COUNT(*) > 2 GROUP BY id_unidad ORDER BY 1;
ERROR:  aggregate functions are not allowed in WHERE
LINE 1: ...(*) FROM expedientes WHERE estado = 'ABIERTO' AND COUNT(*) >...
                                                             ^

tai=# SELECT id_unidad, COUNT(*) FROM expedientes GROUP BY id_unidad HAVING COUNT(*) > 2 ORDER BY 1;
 id_unidad | count 
-----------+-------
         1 |     4
         2 |     3
         3 |     6
(3 rows)

tai=# SELECT id_unidad, COUNT(*) FROM expedientes GROUP BY id_unidad HAVING estado = 'ABIERTO' AND COUNT(*) > 2 ORDER BY 1;
ERROR:  column "expedientes.estado" must appear in the GROUP BY clause or be used in an aggregate function
LINE 1: ...UNT(*) FROM expedientes GROUP BY id_unidad HAVING estado = '...
                                                             ^

# Se añade ORDER BY 1 a cada consulta solo para que la salida salga ordenada.
```

## Pregunta 16. Respuesta correcta: c)

*Bloque II · Sistemas de gestión de bases de datos relacionales*

Se necesita un listado de todas las unidades con su número de expedientes, en el que Préstamos aparezca con 0. ¿Qué consulta lo obtiene?

**Por qué es la c).** LEFT JOIN conserva todas las filas de la tabla de la izquierda (unidades) aunque no tengan pareja. COUNT(e.id) no cuenta los nulos, así que Préstamos sale con 0.

- **a)** `SELECT u.nombre, COUNT(e.id) FROM unidades u INNER JOIN expedientes e ON e.id_unidad = u.id_unidad GROUP BY u.nombre;`: INNER JOIN solo devuelve las unidades que tienen expedientes: Préstamos desaparece.
- **b)** `SELECT u.nombre, COUNT(*) FROM unidades u LEFT JOIN expedientes e ON e.id_unidad = u.id_unidad GROUP BY u.nombre;`: Préstamos aparece, pero con 1: COUNT(*) cuenta la fila que genera el LEFT JOIN con nulos.
- **d)** `SELECT u.nombre, COUNT(e.id) FROM unidades u RIGHT JOIN expedientes e ON e.id_unidad = u.id_unidad GROUP BY u.nombre;`: RIGHT JOIN conserva todos los expedientes, no todas las unidades: Préstamos desaparece.

**Comprobación en máquina** (2026-12-10 20:07 UTC, kernel 6.18.44-fc-v1478):

```
$ psql   (datos de prueba)
DROP TABLE IF EXISTS expedientes; DROP TABLE IF EXISTS unidades;
CREATE TABLE unidades (id_unidad INTEGER PRIMARY KEY, nombre VARCHAR(50));
CREATE TABLE expedientes (id INTEGER PRIMARY KEY, id_unidad INTEGER REFERENCES unidades(id_unidad),
                          estado VARCHAR(10), fecha_alta DATE);
INSERT INTO unidades VALUES (1,'Registro'),(2,'Archivo'),(3,'Digitalización'),(4,'Préstamos');
INSERT INTO expedientes VALUES
 (1,1,'ABIERTO','2026-10-01'),(2,1,'ABIERTO','2026-10-02'),(3,1,'ABIERTO','2026-10-03'),(4,1,'CERRADO','2026-09-01'),
 (5,2,'ABIERTO','2026-10-04'),(6,2,'ABIERTO','2026-10-05'),(7,2,'CERRADO','2026-09-02'),
 (8,3,'ABIERTO','2026-10-06'),(9,3,'ABIERTO','2026-10-07'),(10,3,'ABIERTO','2026-10-08'),(11,3,'ABIERTO','2026-10-09'),
 (12,3,'CERRADO','2026-09-03'),(13,3,'CERRADO','2026-09-04');

tai=# SELECT u.nombre, COUNT(e.id) FROM unidades u LEFT JOIN expedientes e ON e.id_unidad = u.id_unidad GROUP BY u.nombre ORDER BY 1;
     nombre     | count 
----------------+-------
 Archivo        |     3
 Digitalización |     6
 Préstamos      |     0
 Registro       |     4
(4 rows)

tai=# SELECT u.nombre, COUNT(e.id) FROM unidades u INNER JOIN expedientes e ON e.id_unidad = u.id_unidad GROUP BY u.nombre ORDER BY 1;
     nombre     | count 
----------------+-------
 Archivo        |     3
 Digitalización |     6
 Registro       |     4
(3 rows)

tai=# SELECT u.nombre, COUNT(*) FROM unidades u LEFT JOIN expedientes e ON e.id_unidad = u.id_unidad GROUP BY u.nombre ORDER BY 1;
     nombre     | count 
----------------+-------
 Archivo        |     3
 Digitalización |     6
 Préstamos      |     1
 Registro       |     4
(4 rows)

tai=# SELECT u.nombre, COUNT(e.id) FROM unidades u RIGHT JOIN expedientes e ON e.id_unidad = u.id_unidad GROUP BY u.nombre ORDER BY 1;
     nombre     | count 
----------------+-------
 Archivo        |     3
 Digitalización |     6
 Registro       |     4
(3 rows)

# Se añade ORDER BY 1 a cada consulta solo para que la salida salga ordenada.
```

## Pregunta 17. Respuesta correcta: c)

*Bloque II · Informática básica (representación de la información)*

La aplicación guarda los permisos de cada usuario como un valor hexadecimal. ¿Cuánto vale 0x1F4 en decimal?

**Por qué es la c).** 0x1F4 = 1·16² + 15·16¹ + 4·16⁰ = 256 + 240 + 4 = 500.

- **a)** 484: Error típico de tomar F como 14: 1·256 + 14·16 + 4 = 484.
- **b)** 420: Es 0x1A4.
- **d)** 244: Es 0xF4: olvida el dígito de mayor peso, que vale 1·16² = 256.

**Comprobación en máquina** (2026-12-10 19:49 UTC, kernel 6.18.44-fc-v1478):

```
$ printf '%d\n' 0x1F4
500

$ python3 <<'EOF'
print(int("1F4", 16), "=", 1*16**2, "+", 15*16, "+", 4)
EOF
500 = 256 + 240 + 4
```

## Pregunta 18. Respuesta correcta: a)

*Bloque II · Tipos abstractos y estructuras de datos*

La aplicación procesa los expedientes devueltos con una pila (LIFO). Se apilan E1, E2 y E3; se desapila un elemento; se apila E4, y se desapilan dos elementos. ¿Qué elemento queda en la cima?

**Por qué es la a).** Tras apilar: [E1, E2, E3]. Desapilar quita E3: [E1, E2]. Apilar E4: [E1, E2, E4]. Desapilar dos quita E4 y E2: queda [E1].

- **b)** E2: E2 sale en el último desapilado: tras sacar E4, la cima es E2 y también se saca.
- **c)** E4: E4 es el primero de los dos que se desapilan al final.
- **d)** La pila queda vacía: Se apilan 4 elementos y se desapilan 3: queda uno.

**Comprobación en máquina** (2026-12-10 19:49 UTC, kernel 6.18.44-fc-v1478):

```
$ python3 <<'EOF'
pila = []
for x in ["E1", "E2", "E3"]:
    pila.append(x)
print("apilar E1, E2, E3 ->", pila)
print("desapilar        ->", pila.pop(), "sale; queda", pila)
pila.append("E4")
print("apilar E4        ->", pila)
print("desapilar dos    ->", pila.pop(), "y", pila.pop(), "salen; queda", pila)
print("cima:", pila[-1])
EOF
apilar E1, E2, E3 -> ['E1', 'E2', 'E3']
desapilar        -> E3 sale; queda ['E1', 'E2']
apilar E4        -> ['E1', 'E2', 'E4']
desapilar dos    -> E4 y E2 salen; queda ['E1']
cima: E1
```

## Pregunta 19. Respuesta correcta: d)

*Bloque II · Sistemas operativos (gestión de procesos)*

Un proceso de la aplicación espera a leer de una tubería (pipe) en la que todavía no ha escrito nadie. ¿Cómo lo verá el administrador en la columna STAT de `ps`?

**Por qué es la d).** Mientras espera una E/S, el sistema operativo saca el proceso de la CPU y lo pasa a bloqueado. Linux lo muestra como S (sueño interrumpible) y la columna WCHAN indica en qué función del kernel espera.

- **a)** R: en ejecución o listo para ejecutarse: Un proceso que espera datos no compite por la CPU: no está listo.
- **b)** Z: zombi: Un zombi es un proceso que ya terminó y cuyo padre no ha recogido su estado.
- **c)** T: detenido: T aparece cuando se para con una señal (SIGSTOP o Ctrl+Z), no al esperar datos.

**Comprobación en máquina** (2026-12-10 19:49 UTC, kernel 6.18.44-fc-v1478):

```
$ mkfifo tuberia; sleep 30 > tuberia &   # alguien la abre para escribir, pero no escribe
$ cat tuberia &                          # el lector espera datos
$ ps -o pid,stat,wchan:16,cmd -p <pid de cat>
  PID STAT WCHAN            CMD
 9527 S    anon_pipe_read   cat /tmp/tai/estado/tuberia

# S = sueño interrumpible (bloqueado). WCHAN: la función del kernel en la que espera.
```

## Pregunta 20. Respuesta correcta: b)

*Bloque II · Fundamentos de inteligencia artificial*

Un modelo marca expedientes como urgentes. En una prueba marcó 60 como urgentes, de los que 45 lo eran (VP = 45, FP = 15), y se le escaparon 5 urgentes (FN = 5). ¿Cuál es su precisión?

**Por qué es la b).** Precisión = VP / (VP + FP) = 45 / 60 = 0,75: de lo que el modelo marca como urgente, cuánto lo es de verdad.

- **a)** 0,90: Es la sensibilidad (recall): VP / (VP + FN) = 45 / 50.
- **c)** 0,82: Es la F1, la media armónica de precisión y sensibilidad.
- **d)** 0,25: Es la proporción de falsos positivos entre los marcados: 15 / 60.

**Comprobación en máquina** (2026-12-10 19:49 UTC, kernel 6.18.44-fc-v1478):

```
$ python3 <<'EOF'
from sklearn.metrics import precision_score, recall_score, f1_score
# 1 = urgente. VP = 45, FP = 15, FN = 5 y, por ejemplo, 935 verdaderos negativos
real = [1]*45 + [0]*15 + [1]*5 + [0]*935
pred = [1]*45 + [1]*15 + [0]*5 + [0]*935
print("precisión     =", round(precision_score(real, pred), 4))
print("sensibilidad  =", round(recall_score(real, pred), 4))
print("F1            =", round(f1_score(real, pred), 4))
EOF
precisión     = 0.75
sensibilidad  = 0.9
F1            = 0.8182
```

## Pregunta R1. Respuesta correcta: b)

*Bloque IV · Administración del sistema operativo*

Para parar de forma ordenada el proceso de la aplicación, el administrador ejecuta `kill` seguido del PID, sin indicar señal. ¿Qué señal recibe el proceso?

**Por qué es la b).** Sin opciones, `kill` envía SIGTERM (15). El proceso puede capturarla para cerrar ficheros y conexiones antes de salir, a diferencia de SIGKILL.

- **a)** SIGKILL (9), que el proceso no puede capturar ni ignorar: SIGKILL hay que pedirla expresamente con `kill -9` o `kill -KILL`.
- **c)** SIGHUP (1), que suele usarse para recargar la configuración: SIGHUP se envía con `kill -HUP`. No es la señal por defecto.
- **d)** SIGSTOP (19), que detiene el proceso hasta recibir SIGCONT: SIGSTOP pausa el proceso, no lo termina, y hay que pedirla expresamente.

**Comprobación en máquina** (2026-12-10 20:07 UTC, kernel 6.18.44-fc-v1478):

```
$ (proceso de prueba que informa de la señal que recibe) & ; kill <PID> ; kill -l 15
recibida la señal 15 SIGTERM
TERM
```

## Pregunta R2. Respuesta correcta: d)

*Bloque IV · Seguridad de los sistemas de información (integridad)*

Para comprobar la integridad de la ISO de Ubuntu Server descargada para srv-exp se compara su resumen SHA-256 con el publicado. ¿Cuántos caracteres hexadecimales tiene ese resumen?

**Por qué es la d).** SHA-256 produce 256 bits. Cada carácter hexadecimal representa 4 bits: 256 / 4 = 64 caracteres.

- **a)** 32: Es la longitud de un resumen MD5 (128 bits).
- **b)** 40: Es la longitud de un resumen SHA-1 (160 bits).
- **c)** Depende del tamaño del fichero: Una función resumen da siempre la misma longitud, sea cual sea la entrada.

**Comprobación en máquina** (2026-12-10 20:07 UTC, kernel 6.18.44-fc-v1478):

```
$ contar los caracteres del resumen de un fichero de 1 byte y de otro de 100 MB
sha256sum  pequeno  64 caracteres
sha1sum    pequeno  40 caracteres
md5sum     pequeno  32 caracteres
sha256sum  grande   64 caracteres
sha1sum    grande   40 caracteres
md5sum     grande   32 caracteres
```

## Pregunta R3. Respuesta correcta: a)

*Bloque IV · Redes locales (dispositivos de interconexión)*

El switch de la sede decide por qué puerto reenviar cada trama consultando una tabla que aprende de las tramas que recibe. ¿Qué guarda esa tabla y en qué capa del modelo OSI trabaja el switch?

**Por qué es la a).** Un switch aprende la MAC de origen de cada trama y el puerto por el que ha llegado, y reenvía por la MAC de destino. Es un dispositivo de capa 2. Linux muestra esa tabla con `bridge fdb show`.

- **b)** Direcciones IP asociadas a puertos; capa 3 (red): Eso describiría un router o un switch de capa 3 enrutando. Un switch conmuta por MAC.
- **c)** Direcciones MAC asociadas a direcciones IP; capa 2: Esa asociación es la caché ARP de los equipos, no la tabla del switch.
- **d)** Números de puerto TCP asociados a procesos; capa 4 (transporte): Eso es lo que muestra `ss` en un equipo, no una tabla de conmutación.

**Comprobación en máquina** (2026-12-10 20:07 UTC, kernel 6.18.44-fc-v1478):

```
pc1# ip -br link show eth0
eth0@if276       UP             ba:c3:53:29:a4:52 <BROADCAST,MULTICAST,UP,LOWER_UP>

pc2# ip -br link show eth0
eth0@if278       UP             0e:00:eb:f3:4e:69 <BROADCAST,MULTICAST,UP,LOWER_UP>

sw# bridge fdb show br br0 | grep -v permanent     (MAC aprendidas por el switch)
ba:c3:53:29:a4:52 dev p1 master br0 
0e:00:eb:f3:4e:69 dev p2 master br0
```

---
*Supuesto original de elaboración propia. El organismo y los datos son ficticios. No es un examen oficial ni reproduce preguntas de exámenes del INAP. Licencia CC BY-NC-SA 4.0: puedes usarlo y compartirlo citando la fuente, sin fines comerciales.*
