# Práctica 4: solución

Intenta la práctica antes de leer esto. Esta solución se ha probado tal cual: aplicada sobre una red recién preparada, `sudo ./lab.sh comprobar` da 17 de 17.

Entra en cada equipo con `sudo ./lab.sh entrar <equipo>` y escribe sus órdenes. El orden importa: primero el servidor, después el relay y por último los clientes.

## Tarea 1: el servidor (srv)

Un servidor DHCP lleva siempre IP fija: no puede pedirse una dirección a sí mismo. Y necesita puerta de enlace, porque a las peticiones que llegan por el relay les contesta a través de r1.

#### En srv
```bash
ip addr add 192.168.50.2/24 dev eth0
ip route add default via 192.168.50.1
```

## Tarea 2: el fichero dhcpd.conf

Dentro de srv, escribe el fichero con `nano /etc/dhcp/dhcpd.conf`. Para que la solución se pueda copiar y pegar, aquí va con `cat`:

#### En srv
```bash
cat > /etc/dhcp/dhcpd.conf <<'FIN'
# Este es el servidor DHCP oficial de la red: responde con NAK a peticiones de IP que no son suyas
authoritative;

# Opciones comunes a todas las subredes
default-lease-time 3600;          # 1 hora, si el cliente no pide otra cosa
max-lease-time 7200;              # tope de 2 horas aunque el cliente pida más
option domain-name "clinica.internal";
option domain-name-servers 192.168.50.2;

# LAN de la oficina: la red de la propia interfaz de srv
subnet 192.168.50.0 netmask 255.255.255.0 {
  range 192.168.50.100 192.168.50.150;
  option routers 192.168.50.1;
}

# LAN del almacén: sus peticiones llegan por el relay de r1 (giaddr 192.168.60.1)
subnet 192.168.60.0 netmask 255.255.255.0 {
  range 192.168.60.100 192.168.60.150;
  option routers 192.168.60.1;
}

# Reserva: pc2 recibe siempre la misma IP, fuera del rango dinámico
host pc2 {
  hardware ethernet 02:00:00:00:50:20;
  fixed-address 192.168.50.20;
}
FIN
dhcpd -t
```

`dhcpd -t` solo comprueba la sintaxis y no arranca nada. Si todo va bien, no dice ningún error.

## Tarea 3: arrancar el servidor

#### En srv
```bash
dhcpd -4 -lf /var/lib/dhcp/dhcpd.leases-lab eth0
```

`-lf` es el fichero de concesiones (*leases*). En un servidor real sería el de por defecto, `/var/lib/dhcp/dhcpd.leases`, y arrancarías el servicio con `systemctl start isc-dhcp-server`. Aquí usamos un nombre propio para no pisar el de tu Linux.

## Tarea 4: clientes de la oficina

Cada cliente usa su propio fichero de concesiones (`-lf`) y de PID (`-pf`), porque los tres «equipos» comparten disco. En un PC real bastaría con `dhclient eth0`.

#### En pc1
```bash
dhclient -v -lf /var/lib/dhcp/dhclient-pc1.leases -pf /run/dhclient-pc1.pid eth0
ip -br addr show eth0
ip route
cat /etc/resolv.conf
```

#### En pc2
```bash
dhclient -v -lf /var/lib/dhcp/dhclient-pc2.leases -pf /run/dhclient-pc2.pid eth0
ip -br addr show eth0
```

Con `-v` verás el intercambio DORA: DHCPDISCOVER, DHCPOFFER, DHCPREQUEST y DHCPACK.

## Tarea 5: el agente relay (r1)

Los DHCPDISCOVER son difusiones (destino 255.255.255.255) y un router no las reenvía. El relay las recoge en la LAN del almacén, escribe en el campo *giaddr* su IP de esa LAN (192.168.60.1) y se las envía al servidor en unidifusión. Por el giaddr, srv sabe de qué subred tiene que dar la IP.

#### En r1
```bash
# -id: interfaz de bajada (donde están los clientes); -iu: de subida (hacia el servidor)
dhcrelay -4 -iu eth0 -id eth1 192.168.50.2
```

#### En pc3
```bash
dhclient -v -lf /var/lib/dhcp/dhclient-pc3.leases -pf /run/dhclient-pc3.pid eth0
ip -br addr show eth0
ping -c 2 192.168.50.2
```

Si cambias `dhcpd.conf` con el servidor en marcha, no lo vuelve a leer solo: páralo con `kill $(cat /run/dhcpd.pid)` y arráncalo otra vez.

## Tarea 6: verificación

En srv, el fichero de concesiones guarda cada préstamo con su MAC, su IP y sus fechas:

```bash
cat /var/lib/dhcp/dhcpd.leases-lab
```

La reserva de pc2 no aparece ahí: dhcpd no guarda las direcciones fijas, solo las del rango.

## Respuestas a las preguntas

1. **¿Por qué la reserva va fuera del rango?** Porque dhcpd no lo impide ni avisa al arrancar. Lo hemos probado: con la reserva de pc2 en 192.168.50.100, una IP del rango que ya tenía prestada pc1, dhcpd arranca sin ningún aviso y le da a pc2 la 192.168.50.100. Resultado: dos equipos con la misma IP. Las IP fijas y reservadas van siempre fuera del rango dinámico.
2. **¿Qué pasa si srv no tiene puerta de enlace?** srv recibe la petición del relay, pero la respuesta va dirigida a 192.168.60.1, una red que srv no conoce. La descarta y pc3 se queda sin IP. En el registro verás DHCPDISCOVER y DHCPOFFER repetidos, pero el cliente nunca recibe la oferta.
3. **¿Qué es `authoritative`?** Indica que este servidor es el responsable de la red. Si un cliente pide renovar una IP que no corresponde (por ejemplo, porque viene de otra red), le contesta con DHCPNAK para que pida una nueva. Sin `authoritative`, lo ignora y el cliente tarda más en corregirse.
4. **Renovación.** Según el RFC 2131, el cliente intenta renovar con su servidor al llegar a la mitad de la concesión (T1, 30 minutos aquí) y, si no puede, pregunta a cualquier servidor al 87,5 % (T2, 52,5 minutos). Lo ves en el fichero de concesiones del cliente, con las líneas `renew`, `rebind` y `expire`. dhclient adelanta un poco la renovación al azar (en nuestra prueba, a los 24 minutos) para que no renueven todos los equipos a la vez; `rebind` sí cae justo a los 52,5 minutos.
5. **ISC DHCP y Kea.** ISC dejó de mantener `isc-dhcp-server` en 2022 y recomienda Kea, que se configura en JSON. Los conceptos (subredes, rangos, opciones, reservas y relay) son los mismos, y los temarios aún usan dhcpd.conf.
