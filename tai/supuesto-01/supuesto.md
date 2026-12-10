# Supuesto práctico n.º 1 · TAI · Opción bloques II y IV

**Instrucciones.** 20 preguntas con cuatro respuestas, de las que solo una es correcta. Como en el examen, cada respuesta errónea resta un tercio de una correcta y las preguntas en blanco no puntúan. Tiempo orientativo: 40 minutos. Al final hay 3 preguntas de reserva, que en el examen solo cuentan si se anula alguna de las 20.

Las soluciones, con la explicación de cada opción y **la orden ejecutada y su salida real** que demuestran la respuesta, están en `soluciones.md`.

## Enunciado

El **Instituto de Archivos Digitales (IAD)** es un organismo ficticio con sede central en Madrid y una delegación en Sevilla. Usted se incorpora como Técnico Auxiliar de Informática a su unidad de Sistemas y Comunicaciones.

**Red.** El IAD usa el rango privado 10.20.0.0/16. La sede central usa 10.20.0.0/18 y la delegación de Sevilla, 10.20.64.0/18. Los switches de cada sede se unen con enlaces troncales IEEE 802.1Q y cada departamento tiene su propia VLAN. Las dos sedes están unidas por una línea dedicada, sin NAT entre ellas: los equipos de Sevilla llegan a los de Madrid con su dirección privada. El router de Sevilla sale a Internet por su interfaz `eth1`, que recibe una dirección IP pública dinámica del operador.

**Servidor srv-exp.** En el CPD de Madrid hay un servidor Ubuntu Server 24.04 llamado `srv-exp` (10.20.1.10) que aloja:

- la aplicación de expedientes y su base de datos PostgreSQL;
- el DNS interno (BIND 9), autoritativo para la zona `iad.test`;
- el servidor DHCP (isc-dhcp-server) de las VLAN de usuarios.

El correo lo gestiona `correo.iad.test` (10.20.1.25). Los empleados envían correo desde su cliente con autenticación y STARTTLS.

**Extracto del fichero de zona `db.iad.test`:**

```
$TTL 3600
@            IN SOA   ns1.iad.test. hostmaster.iad.test. (
                      2026121001 3600 900 604800 300 )
             IN NS    ns1.iad.test.
             IN MX    10 correo.iad.test.
ns1          IN A     10.20.1.10
srv-exp      IN A     10.20.1.10
correo       IN A     10.20.1.25
expedientes  IN CNAME srv-exp.iad.test.
```

**Cortafuegos de srv-exp** (iptables, cadena INPUT, política por defecto DROP). Reglas en este orden:

```
1  -A INPUT -i lo -j ACCEPT
2  -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
3  -A INPUT -p tcp --dport 22 -s 10.20.0.0/18 -j ACCEPT
4  -A INPUT -p tcp --dport 22 -j REJECT
5  -A INPUT -p tcp --dport 443 -j ACCEPT
```

**Base de datos.** La aplicación usa estas dos tablas:

```
unidades    (id_unidad INTEGER PRIMARY KEY, nombre VARCHAR(50))
expedientes (id INTEGER PRIMARY KEY,
             id_unidad INTEGER REFERENCES unidades(id_unidad),
             estado VARCHAR(10),          -- 'ABIERTO' o 'CERRADO'
             fecha_alta DATE)
```

Hay cuatro unidades: Registro (1), Archivo (2), Digitalización (3) y Préstamos (4). Préstamos todavía no tiene ningún expediente.

**Almacenamiento.** Para los documentos digitalizados se va a añadir a srv-exp un RAID 5 por software con cuatro discos de 2 TB.

## Preguntas

**1.** La delegación de Sevilla quiere dividir su red 10.20.64.0/18 en subredes del mismo tamaño, cada una con capacidad para al menos 400 equipos. ¿Qué máscara permite obtener el mayor número de subredes cumpliendo ese requisito?

- a) 255.255.252.0
- b) 255.255.254.0
- c) 255.255.255.0
- d) 255.255.248.0

**2.** Con la máscara de la pregunta anterior, y numerando las subredes desde 10.20.64.0, ¿cuál es la dirección de difusión (broadcast) de la tercera subred?

- a) 10.20.68.255
- b) 10.20.70.255
- c) 10.20.67.255
- d) 10.20.69.255

**3.** Por los enlaces troncales entre switches viajan tramas de varias VLAN con la etiqueta IEEE 802.1Q. ¿Cuántos bytes añade esa etiqueta a cada trama y qué identificadores de VLAN se pueden asignar?

- a) 4 bytes; los VLAN ID válidos van del 1 al 4094
- b) 2 bytes; los VLAN ID válidos van del 0 al 4095
- c) 4 bytes; los VLAN ID válidos van del 0 al 4095
- d) 8 bytes; los VLAN ID válidos van del 1 al 1024

**4.** Los PC de la VLAN de Registro (10.20.10.0/24) no reciben dirección del servidor DHCP de srv-exp, que está en la VLAN del CPD. En srv-exp ya existe un ámbito para 10.20.10.0/24. ¿Qué falta?

- a) Abrir el puerto 53/UDP en el cortafuegos de srv-exp
- b) Cambiar la máscara de los PC a /16 para que su DHCPDISCOVER llegue al CPD
- c) Configurar un agente de retransmisión DHCP (DHCP relay o «ip helper-address») en el router de la VLAN de Registro, apuntando a 10.20.1.10
- d) Dar a los PC la puerta de enlace por DHCP en la opción 6

**5.** Un técnico ejecuta `dig -x 10.20.1.10 @10.20.1.10` y no obtiene ningún nombre. ¿Qué hay que añadir en BIND para que esa consulta devuelva srv-exp.iad.test?

- a) Una zona 1.20.10.in-addr.arpa con el registro «10 IN PTR srv-exp.iad.test.»
- b) Un registro «10.20.1.10 IN CNAME srv-exp» en la zona iad.test
- c) Un segundo registro «srv-exp IN A 10.20.1.10» en la zona iad.test
- d) Una zona 10.1.20.10.in-addr.arpa con un registro A

**6.** En el extracto de la zona aparece «IN MX 10 correo.iad.test.». ¿Qué significa el número 10?

- a) Es el TTL del registro en minutos
- b) Es la preferencia: si hay varios MX, se intenta primero el de valor más bajo
- c) Es el peso para repartir la carga en proporción, como en los registros SRV
- d) Es el puerto TCP del servidor de correo

**7.** Los empleados envían correo desde su cliente al servidor con autenticación y STARTTLS. ¿Qué puerto estándar usa ese servicio de envío (submission)?

- a) 25/TCP
- b) 993/TCP
- c) 110/TCP
- d) 587/TCP

**8.** Tras arrancar BIND en srv-exp, ¿qué orden muestra los puertos TCP en escucha junto al proceso que los ha abierto?

- a) `ss -ulnp`
- b) `ip -s link`
- c) `ss -tlnp`
- d) `netstat -rn`

**9.** El directorio compartido /srv/expedientes pertenece al grupo «expedientes». El propietario y el grupo deben poder leer, escribir y entrar; el resto no debe tener ningún permiso, y los ficheros nuevos deben pertenecer al grupo del directorio. ¿Qué orden lo consigue?

- a) `chmod 0770 /srv/expedientes`
- b) `chmod 2770 /srv/expedientes`
- c) `chmod 1770 /srv/expedientes`
- d) `chmod 4770 /srv/expedientes`

**10.** Un script de la aplicación se ejecuta con `umask 027`. ¿Qué permisos tendrá un fichero que cree con `touch`?

- a) 640 (rw-r-----)
- b) 750 (rwxr-x---)
- c) 027 (----w-rwx)
- d) 644 (rw-r--r--)

**11.** Hay que programar la copia de seguridad de la base de datos de lunes a viernes a las 23:30. ¿Qué línea hay que añadir con `crontab -e`?

- a) `23 30 * * 1-5 /usr/local/bin/copia.sh`
- b) `30 23 1-5 * * /usr/local/bin/copia.sh`
- c) `30 23 * * 1-5 /usr/local/bin/copia.sh`
- d) `30 23 * 1-5 * /usr/local/bin/copia.sh`

**12.** ¿Qué capacidad útil tendrá el RAID 5 de cuatro discos de 2 TB y cuántos discos pueden fallar a la vez sin perder datos?

- a) 8 TB; no tolera ningún fallo
- b) 4 TB; pueden fallar 2 discos
- c) 6 TB; pueden fallar 2 discos
- d) 6 TB; puede fallar 1 disco

**13.** Un técnico de la delegación de Sevilla, con la IP 10.20.70.15, intenta conectarse por SSH a srv-exp. Con el cortafuegos del enunciado, ¿qué ocurre?

- a) La conexión se rechaza de inmediato por la regla 4
- b) Se acepta por la regla 3, porque su IP es de la red del organismo
- c) Se descarta en silencio por la política DROP y el cliente espera hasta agotar el tiempo
- d) Se acepta por la regla 2, que permite las conexiones ya establecidas

**14.** Para que los equipos de Sevilla salgan a Internet con la IP pública del router de la delegación, que es dinámica, ¿qué regla se añade en ese router?

- a) `iptables -t nat -A PREROUTING -i eth1 -j MASQUERADE`
- b) `iptables -A FORWARD -o eth1 -j MASQUERADE`
- c) `iptables -t nat -A POSTROUTING -o eth1 -j DNAT --to-destination 10.20.64.1`
- d) `iptables -t nat -A POSTROUTING -o eth1 -j MASQUERADE`

**15.** ¿Qué consulta devuelve las unidades con más de 2 expedientes ABIERTOS y cuántos tiene cada una?

- a) `SELECT id_unidad, COUNT(*) FROM expedientes WHERE estado = 'ABIERTO' AND COUNT(*) > 2 GROUP BY id_unidad;`
- b) `SELECT id_unidad, COUNT(*) FROM expedientes WHERE estado = 'ABIERTO' GROUP BY id_unidad HAVING COUNT(*) > 2;`
- c) `SELECT id_unidad, COUNT(*) FROM expedientes GROUP BY id_unidad HAVING COUNT(*) > 2;`
- d) `SELECT id_unidad, COUNT(*) FROM expedientes GROUP BY id_unidad HAVING estado = 'ABIERTO' AND COUNT(*) > 2;`

**16.** Se necesita un listado de todas las unidades con su número de expedientes, en el que Préstamos aparezca con 0. ¿Qué consulta lo obtiene?

- a) `SELECT u.nombre, COUNT(e.id) FROM unidades u INNER JOIN expedientes e ON e.id_unidad = u.id_unidad GROUP BY u.nombre;`
- b) `SELECT u.nombre, COUNT(*) FROM unidades u LEFT JOIN expedientes e ON e.id_unidad = u.id_unidad GROUP BY u.nombre;`
- c) `SELECT u.nombre, COUNT(e.id) FROM unidades u LEFT JOIN expedientes e ON e.id_unidad = u.id_unidad GROUP BY u.nombre;`
- d) `SELECT u.nombre, COUNT(e.id) FROM unidades u RIGHT JOIN expedientes e ON e.id_unidad = u.id_unidad GROUP BY u.nombre;`

**17.** La aplicación guarda los permisos de cada usuario como un valor hexadecimal. ¿Cuánto vale 0x1F4 en decimal?

- a) 484
- b) 420
- c) 500
- d) 244

**18.** La aplicación procesa los expedientes devueltos con una pila (LIFO). Se apilan E1, E2 y E3; se desapila un elemento; se apila E4, y se desapilan dos elementos. ¿Qué elemento queda en la cima?

- a) E1
- b) E2
- c) E4
- d) La pila queda vacía

**19.** Un proceso de la aplicación espera a leer de una tubería (pipe) en la que todavía no ha escrito nadie. ¿Cómo lo verá el administrador en la columna STAT de `ps`?

- a) R: en ejecución o listo para ejecutarse
- b) Z: zombi
- c) T: detenido
- d) S: dormido (bloqueado) a la espera de un evento

**20.** Un modelo marca expedientes como urgentes. En una prueba marcó 60 como urgentes, de los que 45 lo eran (VP = 45, FP = 15), y se le escaparon 5 urgentes (FN = 5). ¿Cuál es su precisión?

- a) 0,90
- b) 0,75
- c) 0,82
- d) 0,25

## Preguntas de reserva

**R1.** Para parar de forma ordenada el proceso de la aplicación, el administrador ejecuta `kill` seguido del PID, sin indicar señal. ¿Qué señal recibe el proceso?

- a) SIGKILL (9), que el proceso no puede capturar ni ignorar
- b) SIGTERM (15), que el proceso puede capturar para terminar limpiamente
- c) SIGHUP (1), que suele usarse para recargar la configuración
- d) SIGSTOP (19), que detiene el proceso hasta recibir SIGCONT

**R2.** Para comprobar la integridad de la ISO de Ubuntu Server descargada para srv-exp se compara su resumen SHA-256 con el publicado. ¿Cuántos caracteres hexadecimales tiene ese resumen?

- a) 32
- b) 40
- c) Depende del tamaño del fichero
- d) 64

**R3.** El switch de la sede decide por qué puerto reenviar cada trama consultando una tabla que aprende de las tramas que recibe. ¿Qué guarda esa tabla y en qué capa del modelo OSI trabaja el switch?

- a) Direcciones MAC asociadas a puertos; capa 2 (enlace de datos)
- b) Direcciones IP asociadas a puertos; capa 3 (red)
- c) Direcciones MAC asociadas a direcciones IP; capa 2
- d) Números de puerto TCP asociados a procesos; capa 4 (transporte)

## Hoja de respuestas

| 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|
|   |   |   |   |   |   |   |   |   |   |

| 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 |
|---|---|---|---|---|---|---|---|---|---|
|   |   |   |   |   |   |   |   |   |   |

---
*Supuesto original de elaboración propia. El organismo y los datos son ficticios. No es un examen oficial ni reproduce preguntas de exámenes del INAP. Licencia CC BY-NC-SA 4.0: puedes usarlo y compartirlo citando la fuente, sin fines comerciales.*
