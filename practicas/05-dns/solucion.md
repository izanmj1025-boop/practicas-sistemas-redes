# Práctica 5: solución

Intenta la práctica antes de leer esto. Esta solución se ha probado tal cual: aplicada sobre una red recién preparada, `sudo ./lab.sh comprobar` da 21 de 21.

Entra en cada equipo con `sudo ./lab.sh entrar <equipo>`. Los ficheros se escriben aquí con `cat` para poder copiarlos; tú puedes usar `nano`.

## Tarea 1: la zona directa en ns1

El fichero de zona lleva primero el SOA (quién manda en la zona y sus temporizadores), después los NS y después el resto de registros. Fíjate en los **puntos finales**: `ns1.clinica.internal.` es un nombre completo; sin el punto, BIND le añadiría el dominio detrás.

#### En ns1
```bash
cat > /etc/bind/db.clinica.internal <<'FIN'
$TTL 3600
@   IN  SOA ns1.clinica.internal. admin.clinica.internal. (
            2026121101  ; serial: fecha + número de cambio del día
            3600        ; refresh: cada cuánto pregunta el secundario si hay cambios
            900         ; retry: si falla, cuándo lo reintenta
            604800      ; expire: si no contacta en 1 semana, deja de responder
            300 )       ; TTL negativo: cuánto se recuerda un «no existe»

@         IN  NS     ns1.clinica.internal.
@         IN  NS     ns2.clinica.internal.
@         IN  MX 10  correo.clinica.internal.

ns1       IN  A      192.168.70.10
ns2       IN  A      192.168.70.11
www       IN  A      192.168.70.20
correo    IN  A      192.168.70.25
pc1       IN  A      192.168.70.50
intranet  IN  CNAME  www
FIN
named-checkzone clinica.internal /etc/bind/db.clinica.internal
```

`@` significa «el propio dominio» (clinica.internal). En el SOA, `admin.clinica.internal.` es el correo del responsable, admin@clinica.internal, con un punto en lugar de la arroba.

## Tarea 2: la zona inversa en ns1

La zona inversa traduce IP a nombres. Su nombre se escribe con los octetos de la red **al revés** y termina en `in-addr.arpa`. Para 192.168.70.0/24 es `70.168.192.in-addr.arpa`, y dentro solo se escribe el último octeto.

#### En ns1
```bash
cat > /etc/bind/db.192.168.70 <<'FIN'
$TTL 3600
@   IN  SOA ns1.clinica.internal. admin.clinica.internal. (
            2026121101 3600 900 604800 300 )

@    IN  NS   ns1.clinica.internal.
@    IN  NS   ns2.clinica.internal.

10   IN  PTR  ns1.clinica.internal.
11   IN  PTR  ns2.clinica.internal.
20   IN  PTR  www.clinica.internal.
25   IN  PTR  correo.clinica.internal.
50   IN  PTR  pc1.clinica.internal.
FIN
named-checkzone 70.168.192.in-addr.arpa /etc/bind/db.192.168.70
```

El alias `intranet` no lleva PTR: una IP debe apuntar a un único nombre, el principal.

## Tarea 3: declarar las zonas y arrancar ns1

#### En ns1
```bash
cat > /etc/bind/named.conf.local <<'FIN'
zone "clinica.internal" {
	type primary;
	file "/etc/bind/db.clinica.internal";
	allow-transfer { 192.168.70.11; };   // solo ns2 puede copiar la zona
};

zone "70.168.192.in-addr.arpa" {
	type primary;
	file "/etc/bind/db.192.168.70";
	allow-transfer { 192.168.70.11; };
};
FIN
# Servidor solo autoritativo: no resuelve nombres de otros dominios para nadie
sed -i 's|// Escribe debajo tus opciones (tarea 3)|&\n\trecursion no;|' /etc/bind/named.conf.options
named-checkconf -z
named -u bind
```

`named-checkconf -z` comprueba la configuración y además carga cada zona, así que detecta también los errores de los ficheros de zona. `named -u bind` arranca el servidor con el usuario `bind`, sin privilegios. En un servidor real usarías `systemctl restart named`.

## Tarea 4: el secundario (ns2)

ns2 no tiene ficheros de zona propios: los copia de ns1 por transferencia de zona (AXFR) y los guarda en `/var/cache/bind`, donde el usuario `bind` puede escribir.

#### En ns2
```bash
cat > /etc/bind/named.conf.local <<'FIN'
zone "clinica.internal" {
	type secondary;
	primaries { 192.168.70.10; };
	file "/var/cache/bind/db.clinica.internal";
};

zone "70.168.192.in-addr.arpa" {
	type secondary;
	primaries { 192.168.70.10; };
	file "/var/cache/bind/db.192.168.70";
};
FIN
sed -i 's|// Escribe debajo tus opciones (tarea 3)|&\n\trecursion no;|' /etc/bind/named.conf.options
named-checkconf
named -u bind
sleep 3
ls -l /var/cache/bind/
```

## Tarea 5: el cliente (pc1)

#### En pc1
```bash
cat > /etc/resolv.conf <<'FIN'
nameserver 192.168.70.10
nameserver 192.168.70.11
search clinica.internal
FIN
dig www.clinica.internal
dig +search +short www
dig -x 192.168.70.25 +short
dig clinica.internal MX +short
```

## Tarea 6: un cambio en la zona

Añade el servidor FTP **y sube el serial** (de 2026121101 a 2026121102). Después, recarga la zona. ns1 avisa a ns2 con un mensaje NOTIFY y ns2 se copia la nueva versión.

#### En ns1
```bash
sed -i 's/2026121101  ; serial/2026121102  ; serial/' /etc/bind/db.clinica.internal
echo 'ftp       IN  A      192.168.70.21' >> /etc/bind/db.clinica.internal
named-checkzone clinica.internal /etc/bind/db.clinica.internal
rndc reload clinica.internal
sleep 3
dig +short @192.168.70.11 ftp.clinica.internal
```

`rndc` habla con el named de ese equipo por el puerto 953 usando la clave de `/etc/bind/rndc.key`.

## Respuestas a las preguntas

1. **Primario y secundario.** Los dos responden con autoridad (flag `aa`). La diferencia está en dónde se edita: la zona solo se cambia en el primario; el secundario se la copia. Tener dos servidores en máquinas distintas evita que el dominio desaparezca si uno se cae.
2. **El serial.** El secundario solo pide la zona si el serial del primario es **mayor** que el suyo. Si cambias un registro y no subes el serial, el primario responde con el dato nuevo y el secundario con el viejo, y cada cliente recibe una respuesta distinta según a quién pregunte. El formato fecha + contador (2026121101) es una convención para no equivocarse.
3. **Recursión.** Un servidor autoritativo solo debe contestar sobre sus zonas. Si además resuelve cualquier nombre para cualquiera (resolvedor abierto), se puede usar en ataques de amplificación DNS contra terceros. Con `recursion no;`, la respuesta no lleva el flag `ra` (*recursion available*).
4. **AXFR.** `dig @192.168.70.10 clinica.internal AXFR` desde pc1 responde «Transfer failed». Si la transferencia estuviera abierta, cualquiera podría descargarse la lista completa de equipos de la red, un regalo para un atacante.
5. **¿Por qué `.internal`?** En 2024, la ICANN reservó `.internal` para redes privadas: nunca existirá como dominio público, así que no chocará con un dominio real. Inventarse dominios como `.lan` o `.local` puede dar problemas: `.local` es el de mDNS (RFC 6762).
