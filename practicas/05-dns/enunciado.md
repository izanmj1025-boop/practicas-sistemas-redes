# Práctica 5: DNS con BIND: zona directa, zona inversa y servidor secundario

| | |
|---|---|
| **Nivel** | Intermedio |
| **Tiempo** | 60-75 minutos |
| **Encaja en** | SMR: Servicios en red. ASIR: Servicios de red e Internet. TAI: bloque IV (redes) |
| **Aprenderás** | Escribir ficheros de zona (SOA, NS, A, CNAME, MX y PTR), montar un primario y un secundario con transferencia de zona, usar el serial, consultar con `dig` y aplicar dos medidas básicas de seguridad: sin recursión y sin AXFR abierto |

## Antes de empezar

Necesitas un Linux con permisos de administrador: Ubuntu 22.04 o 24.04, o Debian 12, en VirtualBox, en un PC o en WSL2. Instala las herramientas:

```bash
sudo apt install iproute2 iputils-ping bind9 bind9-utils bind9-dnsutils
```

Al instalar `bind9`, Ubuntu arranca un servidor DNS en tu propio Linux. No molesta a la práctica, pero si no lo quieres: `sudo systemctl disable --now named`.

**Cómo funciona el laboratorio.** `lab.sh` crea cada equipo (ns1, ns2, pc1 y el switch sw) como un *network namespace*: una pila de red aislada, como si fuera otra máquina. Además, ns1 y ns2 ven cada uno su propio `/etc/bind` (una copia del de tu Linux) y pc1 su propio `/etc/resolv.conf`: `ip netns exec` monta `/etc/netns/lab-<equipo>/` encima de `/etc`. Tu configuración no se toca.

```bash
sudo ./lab.sh preparar      # crea la red
sudo ./lab.sh entrar ns1    # abre una consola dentro de ns1 (exit para salir)
sudo ./lab.sh comprobar     # corrige la práctica y te da una nota orientativa
sudo ./lab.sh limpiar       # borra todo al terminar
```

> **Dónde se ha probado.** En Ubuntu 24.04 (kernel 6.8, con AppArmor activado) y BIND 9.18. Debería funcionar en Ubuntu 22.04, Debian 12 y WSL2, pero aún no lo hemos comprobado ahí.
>
> **Si falla:** si `./lab.sh` dice «Permiso denegado», usa `sudo bash lab.sh preparar`. Si sale `$'\r': command not found`, el fichero tiene finales de línea de Windows: descárgalo o clónalo dentro de Linux.

## Escenario

La clínica veterinaria quiere dejar de usar IP para todo. Te piden el DNS interno del dominio `clinica.internal`, con dos servidores para que el servicio no dependa de una sola máquina: ns1 (primario, donde se edita la zona) y ns2 (secundario, que se copia la zona de ns1).

```
                     LAN 192.168.70.0/24   (dominio clinica.internal)

   ns1  192.168.70.10  (DNS primario)   --p1--+
   ns2  192.168.70.11  (DNS secundario) --p2--+-- sw
   pc1  192.168.70.50  (cliente)        --p3--+
```

Los tres equipos ya tienen su IP. En `/etc/bind/named.conf.options` de ns1 y ns2 hay tres líneas marcadas «solo para el laboratorio»: no las quites, evitan que los servidores de la práctica se pisen ficheros con el de tu Linux.

## Registros de la zona

| Nombre | Tipo | Valor |
|---|---|---|
| clinica.internal | NS | ns1.clinica.internal y ns2.clinica.internal |
| clinica.internal | MX | prioridad 10, correo.clinica.internal |
| ns1 | A | 192.168.70.10 |
| ns2 | A | 192.168.70.11 |
| www | A | 192.168.70.20 |
| correo | A | 192.168.70.25 |
| pc1 | A | 192.168.70.50 |
| intranet | CNAME | www |

Usa como serial `2026121101`, y como responsable `admin.clinica.internal.`

## Tareas

**Tarea 1. Zona directa.** En ns1, escribe `/etc/bind/db.clinica.internal` con el SOA y los registros de la tabla. Compruébala con `named-checkzone clinica.internal /etc/bind/db.clinica.internal`.

**Tarea 2. Zona inversa.** En ns1, escribe `/etc/bind/db.192.168.70` con un PTR para cada equipo con registro A (ns1, ns2, www, correo y pc1). ¿Cómo se llama la zona inversa de 192.168.70.0/24? Compruébala con `named-checkzone`.

**Tarea 3. Arranca el primario.** Declara las dos zonas como `type primary` en `/etc/bind/named.conf.local`. Solo ns2 debe poder copiarlas (`allow-transfer`). En `named.conf.options`, desactiva la recursión. Comprueba con `named-checkconf -z` y arranca el servidor con `named -u bind`. Si no arranca, `named -u bind -g` lo ejecuta en primer plano y muestra el error.

**Tarea 4. Arranca el secundario.** En ns2, declara las dos zonas como `type secondary`, con `primaries { 192.168.70.10; };` y el fichero en `/var/cache/bind/`. Desactiva también la recursión y arranca named. ¿Qué ficheros aparecen en `/var/cache/bind/`?

**Tarea 5. Configura el cliente.** En pc1, escribe `/etc/resolv.conf` con los dos servidores y el dominio de búsqueda. Prueba con `dig`:

```bash
dig www.clinica.internal              # mira la línea flags: ¿aparece aa?
dig +search +short www                # nombre corto: completa el dominio con 'search'
dig -x 192.168.70.25 +short           # consulta inversa
dig @192.168.70.11 intranet.clinica.internal
```

**Tarea 6. Un cambio en la zona.** Añade en ns1 el registro `ftp` → 192.168.70.21, recarga la zona con `rndc reload clinica.internal` y comprueba que ns2 también lo conoce. Si ns2 no lo ve, piensa qué te has olvidado.

## Corrige tu práctica

```bash
sudo ./lab.sh comprobar
```

El script revisa 21 puntos: que las zonas estén declaradas y sean correctas, las respuestas de ns1 a cada tipo de registro (preguntando desde pc1), la seguridad (sin recursión y sin transferencia para pc1), el secundario y que esté al día, y la configuración del cliente.

## Preguntas para pensar

1. Si los dos servidores responden con autoridad, ¿qué diferencia hay entre el primario y el secundario?
2. ¿Qué pasa si cambias un registro y no subes el serial? Pruébalo.
3. ¿Por qué un servidor autoritativo no debería hacer consultas recursivas?
4. Desde pc1, ejecuta `dig @192.168.70.10 clinica.internal AXFR`. ¿Qué responde y por qué? ¿Qué pasaría si funcionara?
5. ¿Por qué usamos el dominio `.internal` y no uno inventado como `.lan` o `.local`?

## Reto extra (sin corrección automática)

Para ns1 con `rndc stop` y pregunta desde pc1 con `dig www.clinica.internal` (sin `@`). ¿Responde? ¿Quién? Mira la línea `SERVER:` de la salida. Después, en ns2, consulta el SOA de la zona y busca el valor *expire*: ¿cuánto tiempo seguiría respondiendo ns2 sin hablar con ns1? Vuelve a arrancar ns1 con `named -u bind`.

---
*Pack gratuito de prácticas de redes y sistemas. Licencia CC BY-NC-SA 4.0: puedes usarlo y compartirlo citando la fuente, sin fines comerciales.*
