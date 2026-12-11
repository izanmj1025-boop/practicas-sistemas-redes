# Práctica 5: errores típicos

Cada error de esta lista se ha provocado a propósito sobre la solución correcta para comprobar que `sudo ./lab.sh comprobar` lo detecta (ver `verificacion.md`). Tras cambiar un fichero de zona se recarga con `rndc reload`; tras cambiar `named.conf`, con `rndc reconfig`.

## 1. Olvidar el punto final de un nombre
**Síntoma:** el correo del dominio no funciona, aunque `named-checkzone` dice «OK». **Por qué:** en un fichero de zona, un nombre sin punto final es relativo y BIND le añade el dominio detrás. `correo.clinica.internal` se convierte en `correo.clinica.internal.clinica.internal`, que no existe. **Cómo se ve:** `named-checkzone` lo avisa, pero como advertencia: `MX 'correo.clinica.internal.clinica.internal' has no address records (A or AAAA)`. Y `dig clinica.internal MX +short` devuelve ese nombre doble. **Arreglo:** escribe el punto final, o el nombre corto (`correo`), que BIND completa bien.

#### Provocar en ns1
```bash
sed -i 's/MX 10  correo.clinica.internal./MX 10  correo.clinica.internal/' /etc/bind/db.clinica.internal
rndc reload clinica.internal
sleep 1
```
<!-- espera solo: El correo del dominio va a correo.clinica.internal -->

## 2. Cambiar la zona sin subir el serial
**Síntoma:** unos equipos ven el dato nuevo y otros el viejo, según a qué servidor pregunten. **Por qué:** ns2 compara su serial con el de ns1 y solo se copia la zona si el de ns1 es mayor. Con el mismo serial, cree que ya la tiene al día. **Cómo se ve:** `dig +short @192.168.70.10 www.clinica.internal` y `dig +short @192.168.70.11 www.clinica.internal` dan IP distintas, y el SOA de los dos tiene el mismo serial. **Arreglo:** sube el serial y vuelve a ejecutar `rndc reload`.

#### Provocar en ns1
```bash
sed -i 's/^www       IN  A      192.168.70.20/www       IN  A      192.168.70.30/' /etc/bind/db.clinica.internal
rndc reload clinica.internal
sleep 3
```
<!-- espera solo: www.clinica.internal = 192.168.70.20 | ns1 y ns2 dan la misma respuesta | pc1 resuelve el nombre corto -->

## 3. No limitar la transferencia de zona
**Síntoma:** ninguno a simple vista: todo funciona. **Por qué:** en BIND 9.18, si no escribes `allow-transfer`, cualquiera puede pedir una copia completa de la zona (AXFR), con todos los nombres e IP de la red. **Cómo se ve:** desde pc1, `dig @192.168.70.10 clinica.internal AXFR` lista todos los registros. **Arreglo:** `allow-transfer { 192.168.70.11; };` en cada zona del primario.

#### Provocar en ns1
```bash
sed -i '/allow-transfer/d' /etc/bind/named.conf.local
rndc reconfig
sleep 1
```
<!-- espera solo: ns1 no entrega la zona completa -->

## 4. Dejar la recursión activada
**Síntoma:** ninguno a simple vista. **Por qué:** un servidor autoritativo con recursión resuelve nombres de cualquier dominio para los equipos de su red. Si además es accesible desde Internet y no se limita `allow-recursion`, se convierte en un resolvedor abierto, útil para ataques de amplificación. **Cómo se ve:** las respuestas de ns1 llevan el flag `ra` (*recursion available*) en la línea `flags:` de `dig`. **Arreglo:** `recursion no;` en `options`.

#### Provocar en ns1
```bash
sed -i 's/recursion no;/recursion yes;/' /etc/bind/named.conf.options
rndc reconfig
sleep 1
```
<!-- espera solo: ns1 no hace consultas recursivas -->

## 5. Escribir la zona inversa en el orden normal
**Síntoma:** `dig -x 192.168.70.25` no devuelve nada en ns1, aunque `named-checkconf -z` dice que todo carga bien. Engaña aún más porque ns2 sigue respondiendo con la copia que tenía. **Por qué:** para buscar el nombre de 192.168.70.25, el cliente pregunta por `25.70.168.192.in-addr.arpa`: los octetos al revés. Una zona llamada `192.168.70.in-addr.arpa` es válida, pero nadie pregunta por ella. **Cómo se ve:** `dig -x 192.168.70.25 @192.168.70.10` responde con estado `REFUSED`, porque ns1 no tiene esa zona y no hace recursión. **Arreglo:** `zone "70.168.192.in-addr.arpa"`.

#### Provocar en ns1
```bash
sed -i 's/zone "70.168.192.in-addr.arpa"/zone "192.168.70.in-addr.arpa"/' /etc/bind/named.conf.local
rndc reconfig
sleep 1
```
<!-- espera solo: declara la zona inversa | 192.168.70.25 → correo | 192.168.70.50 → pc1 -->
