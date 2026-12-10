# Supuesto práctico n.º 1 (TAI, opción bloques II y IV): enunciado y preguntas.
# Cada pregunta: correcta + 3 distractores con su porqué. La letra de la correcta se fija en "letra".
# "check" es el nombre de la comprobación en máquina (verificar.py).

TITULO = "Supuesto práctico n.º 1 · TAI · Opción bloques II y IV"

ESCENARIO = r"""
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
""".strip()

PREGUNTAS = [
    # ---------------- Bloque IV: redes ----------------
    dict(id="mascara", bloque="IV", tema="TCP/IP y OSI (direccionamiento)", letra="b",
         texto="La delegación de Sevilla quiere dividir su red 10.20.64.0/18 en subredes del mismo tamaño, cada una con capacidad para al menos 400 equipos. ¿Qué máscara permite obtener el mayor número de subredes cumpliendo ese requisito?",
         correcta="255.255.254.0",
         distractores=[("255.255.252.0", "Es un /22: admite 1.022 equipos por subred, así que cumple, pero solo da 16 subredes. Desperdicia direcciones."),
                       ("255.255.255.0", "Es un /24: solo admite 254 equipos por subred. No cumple el requisito de 400."),
                       ("255.255.248.0", "Es un /21: cumple de sobra (2.046 equipos), pero solo da 8 subredes.")],
         porque="Hacen falta 9 bits de host, porque 2⁹ − 2 = 510 ≥ 400 y con 8 bits solo hay 254. El prefijo queda en 32 − 9 = /23, es decir, 255.255.254.0. Dentro de un /18 eso da 2⁽²³⁻¹⁸⁾ = 32 subredes.",
         check="mascara"),
    dict(id="difusion", bloque="IV", tema="TCP/IP y OSI (direccionamiento)", letra="d",
         texto="Con la máscara de la pregunta anterior, y numerando las subredes desde 10.20.64.0, ¿cuál es la dirección de difusión (broadcast) de la tercera subred?",
         correcta="10.20.69.255",
         distractores=[("10.20.68.255", "Sería la difusión de un /24. En un /23 la subred 10.20.68.0 abarca también 10.20.69.x."),
                       ("10.20.70.255", "Es la difusión de 10.20.70.0/24. Con /23, 10.20.70.255 ni siquiera es una difusión: es una dirección de equipo de la cuarta subred (10.20.70.0/23, que termina en 10.20.71.255)."),
                       ("10.20.67.255", "Es la difusión de la segunda subred (10.20.66.0/23).")],
         porque="Cada /23 ocupa 2 valores del tercer octeto: 10.20.64.0, 10.20.66.0 y 10.20.68.0. La tercera es 10.20.68.0/23, que va de 10.20.68.0 a 10.20.69.255. La última dirección es la de difusión.",
         check="difusion"),
    dict(id="dot1q", bloque="IV", tema="Redes locales (dispositivos de interconexión, VLAN)", letra="a",
         texto="Por los enlaces troncales entre switches viajan tramas de varias VLAN con la etiqueta IEEE 802.1Q. ¿Cuántos bytes añade esa etiqueta a cada trama y qué identificadores de VLAN se pueden asignar?",
         correcta="4 bytes; los VLAN ID válidos van del 1 al 4094",
         distractores=[("2 bytes; los VLAN ID válidos van del 0 al 4095", "La etiqueta tiene 4 bytes (2 de TPID y 2 de TCI). Además, los valores 0 y 4095 están reservados por la norma."),
                       ("4 bytes; los VLAN ID válidos van del 0 al 4095", "Los 4 bytes son correctos, pero el 0 (solo prioridad) y el 4095 están reservados."),
                       ("8 bytes; los VLAN ID válidos van del 1 al 1024", "Confunde la etiqueta con el doble etiquetado (802.1ad, Q-in-Q). El VLAN ID tiene 12 bits, no 10.")],
         porque="La etiqueta 802.1Q añade 4 bytes: 2 de TPID (0x8100) y 2 de TCI. Dentro del TCI, el VLAN ID ocupa 12 bits (4.096 valores), de los que el 0 y el 4095 están reservados. Quedan 4.094 VLAN asignables.",
         fuente="IEEE 802.1Q-2022, apartado 9.6 (VID 0 y FFF reservados).",
         check="dot1q"),
    dict(id="relay", bloque="IV", tema="Administración de redes de área local", letra="c",
         texto="Los PC de la VLAN de Registro (10.20.10.0/24) no reciben dirección del servidor DHCP de srv-exp, que está en la VLAN del CPD. En srv-exp ya existe un ámbito para 10.20.10.0/24. ¿Qué falta?",
         correcta="Configurar un agente de retransmisión DHCP (DHCP relay o «ip helper-address») en el router de la VLAN de Registro, apuntando a 10.20.1.10",
         distractores=[("Abrir el puerto 53/UDP en el cortafuegos de srv-exp", "El 53 es DNS. DHCP usa los puertos 67 (servidor) y 68 (cliente) de UDP."),
                       ("Cambiar la máscara de los PC a /16 para que su DHCPDISCOVER llegue al CPD", "El DHCPDISCOVER se envía a 255.255.255.255, una difusión limitada que ningún router reenvía, sea cual sea la máscara."),
                       ("Dar a los PC la puerta de enlace por DHCP en la opción 6", "La opción 6 es la de servidores DNS (la puerta de enlace es la opción 3). Y el problema es que el DISCOVER ni siquiera llega al servidor.")],
         porque="El cliente aún no tiene IP y pide por difusión, que no cruza el router. El agente de retransmisión escucha esa difusión en la VLAN de Registro, la reenvía por unidifusión a srv-exp e incluye su propia dirección (giaddr, 10.20.10.1). Por ella, el servidor sabe de qué ámbito dar la dirección.",
         fuente="RFC 2131 (apartados 3.1 y 4.1, giaddr) y RFC 1542 (agentes de retransmisión BOOTP/DHCP).",
         check="relay"),
    dict(id="ptr", bloque="IV", tema="Internet: arquitectura de red (DNS)", letra="a",
         texto="Un técnico ejecuta `dig -x 10.20.1.10 @10.20.1.10` y no obtiene ningún nombre. ¿Qué hay que añadir en BIND para que esa consulta devuelva srv-exp.iad.test?",
         correcta="Una zona 1.20.10.in-addr.arpa con el registro «10 IN PTR srv-exp.iad.test.»",
         distractores=[("Un registro «10.20.1.10 IN CNAME srv-exp» en la zona iad.test", "Un CNAME crea un alias de un nombre a otro nombre. No resuelve direcciones a nombres."),
                       ("Un segundo registro «srv-exp IN A 10.20.1.10» en la zona iad.test", "Los registros A resuelven nombre → dirección. La consulta inversa busca en otra rama del árbol DNS."),
                       ("Una zona 10.1.20.10.in-addr.arpa con un registro A", "Las zonas inversas se definen por octetos completos: para 10.20.1.x lo habitual es 1.20.10.in-addr.arpa. Y la resolución inversa usa registros PTR, no A.")],
         porque="La resolución inversa consulta el nombre 10.1.20.10.in-addr.arpa, que pertenece a la zona 1.20.10.in-addr.arpa. Ahí, un registro PTR asocia el «10» al nombre del equipo.",
         fuente="RFC 1035, apartado 3.5.",
         check="ptr"),
    dict(id="mx", bloque="IV", tema="Administración de servidores de correo electrónico", letra="b",
         texto="En el extracto de la zona aparece «IN MX 10 correo.iad.test.». ¿Qué significa el número 10?",
         correcta="Es la preferencia: si hay varios MX, se intenta primero el de valor más bajo",
         distractores=[("Es el TTL del registro en minutos", "El TTL, si se escribe, va antes del tipo (delante o detrás de IN). Si no se escribe, se aplica $TTL, aquí 3.600 segundos."),
                       ("Es el peso para repartir la carga en proporción, como en los registros SRV", "El peso proporcional existe en SRV (RFC 2782), no en MX."),
                       ("Es el puerto TCP del servidor de correo", "El MX no lleva puerto: SMTP entre servidores usa siempre el 25.")],
         porque="El campo numérico del MX es la preferencia. Un servidor que envía correo a @iad.test ordena los MX de menor a mayor y prueba primero el de valor más bajo.",
         fuente="RFC 5321, apartado 5.1.",
         check="mx"),
    dict(id="submission", bloque="IV", tema="Administración de servidores de correo electrónico", letra="d",
         texto="Los empleados envían correo desde su cliente al servidor con autenticación y STARTTLS. ¿Qué puerto estándar usa ese servicio de envío (submission)?",
         correcta="587/TCP",
         distractores=[("25/TCP", "Es el puerto de SMTP entre servidores (relay). Muchos operadores lo bloquean para clientes."),
                       ("993/TCP", "Es IMAP sobre TLS: sirve para leer el buzón, no para enviar."),
                       ("110/TCP", "Es POP3, también para leer el correo.")],
         porque="El envío de mensajes desde el cliente (message submission) usa el puerto 587 con STARTTLS. El 465 es la variante con TLS implícito.",
         fuente="RFC 6409 (puerto 587) y RFC 8314 (465 con TLS implícito).",
         check="submission"),
    # ---------------- Bloque IV: sistemas ----------------
    dict(id="ss", bloque="IV", tema="Administración del sistema operativo", letra="c",
         texto="Tras arrancar BIND en srv-exp, ¿qué orden muestra los puertos TCP en escucha junto al proceso que los ha abierto?",
         correcta="ss -tlnp",
         distractores=[("ss -ulnp", "Muestra los puertos UDP, no los TCP. BIND escucha en el 53 por los dos protocolos."),
                       ("ip -s link", "Muestra estadísticas de las interfaces (bytes y errores), no puertos."),
                       ("netstat -rn", "Muestra la tabla de rutas.")],
         porque="En `ss`, -t significa TCP, -l solo los sockets en escucha, -n sin resolver nombres y -p el proceso propietario (requiere root).",
         check="ss"),
    dict(id="chmod", bloque="IV", tema="Administración del sistema operativo (usuarios y permisos)", letra="b",
         texto="El directorio compartido /srv/expedientes pertenece al grupo «expedientes». El propietario y el grupo deben poder leer, escribir y entrar; el resto no debe tener ningún permiso, y los ficheros nuevos deben pertenecer al grupo del directorio. ¿Qué orden lo consigue?",
         correcta="chmod 2770 /srv/expedientes",
         distractores=[("chmod 0770 /srv/expedientes", "Da los permisos correctos, pero los ficheros nuevos tendrían el grupo principal de quien los crea."),
                       ("chmod 1770 /srv/expedientes", "El 1 es el bit sticky: impide borrar ficheros ajenos, pero no hace que los ficheros nuevos hereden el grupo."),
                       ("chmod 4770 /srv/expedientes", "El 4 es setuid, que Linux ignora en los directorios.")],
         porque="El primer dígito 2 activa el bit setgid. En un directorio hace que los ficheros creados dentro hereden su grupo. 770 da rwx al propietario y al grupo y nada al resto.",
         check="chmod"),
    dict(id="umask", bloque="IV", tema="Administración del sistema operativo (usuarios y permisos)", letra="a",
         texto="Un script de la aplicación se ejecuta con `umask 027`. ¿Qué permisos tendrá un fichero que cree con `touch`?",
         correcta="640 (rw-r-----)",
         distractores=[("750 (rwxr-x---)", "Son los permisos que tendría un directorio nuevo: los directorios parten de 777."),
                       ("027 (----w-rwx)", "La umask indica los permisos que se quitan, no los que se dan."),
                       ("644 (rw-r--r--)", "Es el resultado con la umask habitual 022.")],
         porque="Los ficheros nuevos parten de 666 y la umask quita bits: 666 sin 027 da 640. Los directorios parten de 777 y quedarían en 750.",
         check="umask"),
    dict(id="cron", bloque="IV", tema="Administración del sistema operativo", letra="c",
         texto="Hay que programar la copia de seguridad de la base de datos de lunes a viernes a las 23:30. ¿Qué línea hay que añadir con `crontab -e`?",
         correcta="30 23 * * 1-5 /usr/local/bin/copia.sh",
         distractores=[("23 30 * * 1-5 /usr/local/bin/copia.sh", "Invierte minuto y hora: la hora 30 no existe y cron rechaza la línea."),
                       ("30 23 1-5 * * /usr/local/bin/copia.sh", "1-5 en el tercer campo son los días 1 a 5 de cada mes."),
                       ("30 23 * 1-5 * /usr/local/bin/copia.sh", "1-5 en el cuarto campo son los meses de enero a mayo.")],
         porque="El orden de los campos es minuto, hora, día del mes, mes y día de la semana. En el quinto, 1-5 son de lunes a viernes.",
         check="cron"),
    dict(id="raid5", bloque="IV", tema="Sistemas de almacenamiento y su virtualización", letra="d",
         texto="¿Qué capacidad útil tendrá el RAID 5 de cuatro discos de 2 TB y cuántos discos pueden fallar a la vez sin perder datos?",
         correcta="6 TB; puede fallar 1 disco",
         distractores=[("8 TB; no tolera ningún fallo", "Es un RAID 0: suma todos los discos y no tiene redundancia."),
                       ("4 TB; pueden fallar 2 discos", "Son las cifras de un RAID 6 de cuatro discos (dos de paridad), no de un RAID 5."),
                       ("6 TB; pueden fallar 2 discos", "La capacidad es la correcta, pero con una sola paridad el segundo fallo destruye el volumen.")],
         porque="RAID 5 reparte una paridad equivalente a un disco: capacidad = (n − 1) × tamaño = 3 × 2 TB = 6 TB. Con un disco caído el volumen sigue funcionando en modo degradado. Con dos, falla.",
         check="raid5"),
    # ---------------- Bloque IV: seguridad ----------------
    dict(id="iptables", bloque="IV", tema="Seguridad perimetral", letra="a",
         texto="Un técnico de la delegación de Sevilla, con la IP 10.20.70.15, intenta conectarse por SSH a srv-exp. Con el cortafuegos del enunciado, ¿qué ocurre?",
         correcta="La conexión se rechaza de inmediato por la regla 4",
         distractores=[("Se acepta por la regla 3, porque su IP es de la red del organismo", "La regla 3 solo admite 10.20.0.0/18 (de 10.20.0.0 a 10.20.63.255). Sevilla es 10.20.64.0/18."),
                       ("Se descarta en silencio por la política DROP y el cliente espera hasta agotar el tiempo", "Antes de llegar a la política se aplica la regla 4, que es REJECT y responde con un error."),
                       ("Se acepta por la regla 2, que permite las conexiones ya establecidas", "Una conexión nueva está en estado NEW, no ESTABLISHED.")],
         porque="Las reglas se evalúan en orden y gana la primera que coincide. La 3 no coincide (otra /18) y la 4 coincide con todo el SSH restante: REJECT devuelve un error ICMP y el cliente ve «Connection refused» al momento.",
         check="iptables"),
    dict(id="nat", bloque="IV", tema="Seguridad perimetral (NAT)", letra="d",
         texto="Para que los equipos de Sevilla salgan a Internet con la IP pública del router de la delegación, que es dinámica, ¿qué regla se añade en ese router?",
         correcta="iptables -t nat -A POSTROUTING -o eth1 -j MASQUERADE",
         distractores=[("iptables -t nat -A PREROUTING -i eth1 -j MASQUERADE", "MASQUERADE cambia el origen y solo se admite en POSTROUTING. iptables rechaza la regla."),
                       ("iptables -A FORWARD -o eth1 -j MASQUERADE", "MASQUERADE solo existe en la tabla nat. En filter, iptables rechaza la regla."),
                       ("iptables -t nat -A POSTROUTING -o eth1 -j DNAT --to-destination 10.20.64.1", "DNAT cambia el destino y solo se admite en PREROUTING y OUTPUT.")],
         porque="MASQUERADE es un SNAT que usa la dirección que tenga la interfaz de salida en cada momento, ideal con IP dinámica. Va en la cadena POSTROUTING de la tabla nat, justo antes de que el paquete salga por eth1.",
         check="nat"),
    # ---------------- Bloque II: bases de datos ----------------
    dict(id="having", bloque="II", tema="Sistemas de gestión de bases de datos relacionales", letra="b",
         texto="¿Qué consulta devuelve las unidades con más de 2 expedientes ABIERTOS y cuántos tiene cada una?",
         correcta="SELECT id_unidad, COUNT(*) FROM expedientes WHERE estado = 'ABIERTO' GROUP BY id_unidad HAVING COUNT(*) > 2;",
         distractores=[("SELECT id_unidad, COUNT(*) FROM expedientes WHERE estado = 'ABIERTO' AND COUNT(*) > 2 GROUP BY id_unidad;", "Las funciones de agregado no se pueden usar en WHERE, que filtra filas antes de agrupar. Da error."),
                       ("SELECT id_unidad, COUNT(*) FROM expedientes GROUP BY id_unidad HAVING COUNT(*) > 2;", "Funciona, pero cuenta también los expedientes cerrados, así que puede devolver unidades que no cumplen (con los datos de prueba, la unidad 2: 3 expedientes, solo 2 abiertos)."),
                       ("SELECT id_unidad, COUNT(*) FROM expedientes GROUP BY id_unidad HAVING estado = 'ABIERTO' AND COUNT(*) > 2;", "En HAVING solo se pueden usar columnas agrupadas o agregados. estado no lo es: da error.")],
         porque="WHERE filtra filas antes de agrupar (solo las abiertas), GROUP BY agrupa por unidad y HAVING filtra los grupos por el resultado del agregado.",
         check="having"),
    dict(id="leftjoin", bloque="II", tema="Sistemas de gestión de bases de datos relacionales", letra="c",
         texto="Se necesita un listado de todas las unidades con su número de expedientes, en el que Préstamos aparezca con 0. ¿Qué consulta lo obtiene?",
         correcta="SELECT u.nombre, COUNT(e.id) FROM unidades u LEFT JOIN expedientes e ON e.id_unidad = u.id_unidad GROUP BY u.nombre;",
         distractores=[("SELECT u.nombre, COUNT(e.id) FROM unidades u INNER JOIN expedientes e ON e.id_unidad = u.id_unidad GROUP BY u.nombre;", "INNER JOIN solo devuelve las unidades que tienen expedientes: Préstamos desaparece."),
                       ("SELECT u.nombre, COUNT(*) FROM unidades u LEFT JOIN expedientes e ON e.id_unidad = u.id_unidad GROUP BY u.nombre;", "Préstamos aparece, pero con 1: COUNT(*) cuenta la fila que genera el LEFT JOIN con nulos."),
                       ("SELECT u.nombre, COUNT(e.id) FROM unidades u RIGHT JOIN expedientes e ON e.id_unidad = u.id_unidad GROUP BY u.nombre;", "RIGHT JOIN conserva todos los expedientes, no todas las unidades: Préstamos desaparece.")],
         porque="LEFT JOIN conserva todas las filas de la tabla de la izquierda (unidades) aunque no tengan pareja. COUNT(e.id) no cuenta los nulos, así que Préstamos sale con 0.",
         check="leftjoin"),
    # ---------------- Bloque II: tecnología básica ----------------
    dict(id="hex", bloque="II", tema="Informática básica (representación de la información)", letra="c",
         texto="La aplicación guarda los permisos de cada usuario como un valor hexadecimal. ¿Cuánto vale 0x1F4 en decimal?",
         correcta="500",
         distractores=[("484", "Error típico de tomar F como 14: 1·256 + 14·16 + 4 = 484."),
                       ("420", "Es 0x1A4."),
                       ("244", "Es 0xF4: olvida el dígito de mayor peso, que vale 1·16² = 256.")],
         porque="0x1F4 = 1·16² + 15·16¹ + 4·16⁰ = 256 + 240 + 4 = 500.",
         check="hex"),
    dict(id="pila", bloque="II", tema="Tipos abstractos y estructuras de datos", letra="a",
         texto="La aplicación procesa los expedientes devueltos con una pila (LIFO). Se apilan E1, E2 y E3; se desapila un elemento; se apila E4, y se desapilan dos elementos. ¿Qué elemento queda en la cima?",
         correcta="E1",
         distractores=[("E2", "E2 sale en el último desapilado: tras sacar E4, la cima es E2 y también se saca."),
                       ("E4", "E4 es el primero de los dos que se desapilan al final."),
                       ("La pila queda vacía", "Se apilan 4 elementos y se desapilan 3: queda uno.")],
         porque="Tras apilar: [E1, E2, E3]. Desapilar quita E3: [E1, E2]. Apilar E4: [E1, E2, E4]. Desapilar dos quita E4 y E2: queda [E1].",
         check="pila"),
    dict(id="estado", bloque="II", tema="Sistemas operativos (gestión de procesos)", letra="d",
         texto="Un proceso de la aplicación espera a leer de una tubería (pipe) en la que todavía no ha escrito nadie. ¿Cómo lo verá el administrador en la columna STAT de `ps`?",
         correcta="S: dormido (bloqueado) a la espera de un evento",
         distractores=[("R: en ejecución o listo para ejecutarse", "Un proceso que espera datos no compite por la CPU: no está listo."),
                       ("Z: zombi", "Un zombi es un proceso que ya terminó y cuyo padre no ha recogido su estado."),
                       ("T: detenido", "T aparece cuando se para con una señal (SIGSTOP o Ctrl+Z), no al esperar datos.")],
         porque="Mientras espera una E/S, el sistema operativo saca el proceso de la CPU y lo pasa a bloqueado. Linux lo muestra como S (sueño interrumpible) y la columna WCHAN indica en qué función del kernel espera.",
         check="estado"),
    dict(id="precision", bloque="II", tema="Fundamentos de inteligencia artificial", letra="b",
         texto="Un modelo marca expedientes como urgentes. En una prueba marcó 60 como urgentes, de los que 45 lo eran (VP = 45, FP = 15), y se le escaparon 5 urgentes (FN = 5). ¿Cuál es su precisión?",
         correcta="0,75",
         distractores=[("0,90", "Es la sensibilidad (recall): VP / (VP + FN) = 45 / 50."),
                       ("0,82", "Es la F1, la media armónica de precisión y sensibilidad."),
                       ("0,25", "Es la proporción de falsos positivos entre los marcados: 15 / 60.")],
         porque="Precisión = VP / (VP + FP) = 45 / 60 = 0,75: de lo que el modelo marca como urgente, cuánto lo es de verdad.",
         check="precision"),

]

RESERVA = [
    dict(id="sigterm", bloque="IV", tema="Administración del sistema operativo", letra="b",
         texto="Para parar de forma ordenada el proceso de la aplicación, el administrador ejecuta `kill` seguido del PID, sin indicar señal. ¿Qué señal recibe el proceso?",
         correcta="SIGTERM (15), que el proceso puede capturar para terminar limpiamente",
         distractores=[("SIGKILL (9), que el proceso no puede capturar ni ignorar", "SIGKILL hay que pedirla expresamente con `kill -9` o `kill -KILL`."),
                       ("SIGHUP (1), que suele usarse para recargar la configuración", "SIGHUP se envía con `kill -HUP`. No es la señal por defecto."),
                       ("SIGSTOP (19), que detiene el proceso hasta recibir SIGCONT", "SIGSTOP pausa el proceso, no lo termina, y hay que pedirla expresamente.")],
         porque="Sin opciones, `kill` envía SIGTERM (15). El proceso puede capturarla para cerrar ficheros y conexiones antes de salir, a diferencia de SIGKILL.",
         check="sigterm"),
    dict(id="sha256", bloque="IV", tema="Seguridad de los sistemas de información (integridad)", letra="d",
         texto="Para comprobar la integridad de la ISO de Ubuntu Server descargada para srv-exp se compara su resumen SHA-256 con el publicado. ¿Cuántos caracteres hexadecimales tiene ese resumen?",
         correcta="64",
         distractores=[("32", "Es la longitud de un resumen MD5 (128 bits)."),
                       ("40", "Es la longitud de un resumen SHA-1 (160 bits)."),
                       ("Depende del tamaño del fichero", "Una función resumen da siempre la misma longitud, sea cual sea la entrada.")],
         porque="SHA-256 produce 256 bits. Cada carácter hexadecimal representa 4 bits: 256 / 4 = 64 caracteres.",
         check="sha256"),
    dict(id="fdb", bloque="IV", tema="Redes locales (dispositivos de interconexión)", letra="a",
         texto="El switch de la sede decide por qué puerto reenviar cada trama consultando una tabla que aprende de las tramas que recibe. ¿Qué guarda esa tabla y en qué capa del modelo OSI trabaja el switch?",
         correcta="Direcciones MAC asociadas a puertos; capa 2 (enlace de datos)",
         distractores=[("Direcciones IP asociadas a puertos; capa 3 (red)", "Eso describiría un router o un switch de capa 3 enrutando. Un switch conmuta por MAC."),
                       ("Direcciones MAC asociadas a direcciones IP; capa 2", "Esa asociación es la caché ARP de los equipos, no la tabla del switch."),
                       ("Números de puerto TCP asociados a procesos; capa 4 (transporte)", "Eso es lo que muestra `ss` en un equipo, no una tabla de conmutación.")],
         porque="Un switch aprende la MAC de origen de cada trama y el puerto por el que ha llegado, y reenvía por la MAC de destino. Es un dispositivo de capa 2. Linux muestra esa tabla con `bridge fdb show`.",
         check="fdb"),
]
