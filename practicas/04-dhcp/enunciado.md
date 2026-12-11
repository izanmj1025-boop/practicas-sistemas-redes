# Práctica 4: Servidor DHCP con reserva y agente relay

| | |
|---|---|
| **Nivel** | Intermedio |
| **Tiempo** | 45-60 minutos |
| **Encaja en** | SMR: Servicios en red. ASIR: Servicios de red e Internet. TAI: bloque IV (redes) |
| **Aprenderás** | Configurar isc-dhcp-server (subredes, rangos, opciones y reservas por MAC), leer el intercambio DORA, usar un agente relay para dar IP a otra red y diagnosticar un servicio que «no da error» pero no funciona |

## Antes de empezar

Necesitas un Linux con permisos de administrador: Ubuntu 22.04 o 24.04, o Debian 12, en VirtualBox, en un PC o en WSL2. Instala las herramientas:

```bash
sudo apt install iproute2 iputils-ping isc-dhcp-server isc-dhcp-client isc-dhcp-relay tcpdump
```

Al instalar `isc-dhcp-server`, Ubuntu intenta arrancar el servicio en tu propio Linux y falla porque no está configurado. Es normal y no afecta a la práctica. Si el instalador de `isc-dhcp-relay` te pregunta a qué servidores reenviar, deja la respuesta en blanco.

**Cómo funciona el laboratorio.** `lab.sh` crea cada equipo (srv, pc1, pc2, pc3, r1 y el switch sw) como un *network namespace*: una pila de red aislada, como si fuera otra máquina. Además, cada equipo ve su propio `/etc/dhcp` y su propio `/etc/resolv.conf` (los de tu Linux no se tocan): `ip netns exec` monta `/etc/netns/lab-<equipo>/` encima de `/etc`.

```bash
sudo ./lab.sh preparar      # crea la red
sudo ./lab.sh entrar srv    # abre una consola dentro de srv (exit para salir)
sudo ./lab.sh renovar pc1   # pc1 suelta su IP y pide otra (tras cambiar dhcpd.conf)
sudo ./lab.sh comprobar     # corrige la práctica y te da una nota orientativa
sudo ./lab.sh limpiar       # borra todo al terminar
```

> **Dónde se ha probado.** En Ubuntu 24.04 (kernel 6.8, con AppArmor activado) e isc-dhcp-server 4.4.3. Debería funcionar en Ubuntu 22.04, Debian 12 y WSL2, pero aún no lo hemos comprobado ahí.
>
> **Si falla:** si `./lab.sh` dice «Permiso denegado», usa `sudo bash lab.sh preparar`. Si sale `$'\r': command not found`, el fichero tiene finales de línea de Windows: descárgalo o clónalo dentro de Linux.

## Escenario

La clínica veterinaria de la práctica 1 ha crecido: además de la oficina, tiene un almacén en otra red. Hasta ahora cada equipo tenía la IP escrita a mano y ya ha habido conflictos. Te piden un único servidor DHCP (srv) que dé IP a las dos redes. La impresora (pc2 en el laboratorio) debe tener siempre la misma dirección.

```
            LAN Oficina 192.168.50.0/24                    LAN Almacén 192.168.60.0/24

   srv  (IP fija .2, servidor DHCP) --p1--+
   pc1  (DHCP, rango .100-.150)     --p2--+-- sw --p4-- eth0 r1 eth1 ------------ eth0 pc3
   pc2  (DHCP, reserva .20)         --p3--+          (.1)     (.1, agente relay)       (DHCP)

   MAC fijas: pc1 02:00:00:00:50:11   pc2 02:00:00:00:50:20   pc3 02:00:00:00:60:13
```

El switch y el router ya están configurados: r1 tiene sus dos IP y reenvía paquetes.

## Requisitos del servicio

| Parámetro | Oficina | Almacén |
|---|---|---|
| Red | 192.168.50.0/24 | 192.168.60.0/24 |
| Rango dinámico | 192.168.50.100 - 192.168.50.150 | 192.168.60.100 - 192.168.60.150 |
| Puerta de enlace | 192.168.50.1 | 192.168.60.1 |
| Servidor DNS | 192.168.50.2 | 192.168.50.2 |
| Dominio | clinica.internal | clinica.internal |
| Duración de la concesión | 1 hora (máximo 2 horas) | 1 hora (máximo 2 horas) |
| Reserva | pc2 (02:00:00:00:50:20) → 192.168.50.20 | |

## Tareas

**Tarea 1. Prepara el servidor.** Da a srv la IP fija 192.168.50.2/24 y la puerta de enlace 192.168.50.1. Piensa por qué el servidor no puede pedir su IP por DHCP y por qué necesita puerta de enlace si solo habla con su propia red.

**Tarea 2. Escribe `/etc/dhcp/dhcpd.conf` en srv** con `nano` o el editor que prefieras. Necesitas las opciones globales, una declaración `subnet` por red y un bloque `host` para la reserva. Comprueba la sintaxis con `dhcpd -t`.

**Tarea 3. Arranca el servidor** dentro de srv:

```bash
dhcpd -4 -lf /var/lib/dhcp/dhcpd.leases-lab eth0
```

En un servidor real usarías `systemctl start isc-dhcp-server`. Aquí lo arrancas a mano, con un fichero de concesiones propio para no pisar el de tu Linux. Si cambias la configuración, páralo con `kill $(cat /run/dhcpd.pid)` y vuelve a arrancarlo.

**Tarea 4. Configura los clientes de la oficina.** En pc1 y pc2 pide IP con:

```bash
dhclient -v -lf /var/lib/dhcp/dhclient-pc1.leases -pf /run/dhclient-pc1.pid eth0
```

(cambia `pc1` por `pc2` en el otro equipo: cada cliente necesita sus propios ficheros porque los «equipos» del laboratorio comparten disco). Identifica en la salida los cuatro mensajes DORA. Revisa `ip -br addr`, `ip route` y `/etc/resolv.conf`.

**Tarea 5. Da servicio al almacén.** pc3 está en otra red y las difusiones DHCP no atraviesan routers. Arranca en r1 un agente relay que reenvíe las peticiones de la LAN del almacén (eth1) al servidor 192.168.50.2 (por eth0). Busca en `man dhcrelay` las opciones `-iu` y `-id`. Después, pide IP en pc3.

**Tarea 6. Verifica.** Mira en srv el fichero de concesiones (`/var/lib/dhcp/dhcpd.leases-lab`): ¿qué MAC e IP aparecen? ¿Por qué no aparece pc2? Haz ping de pc3 a pc1.

## Corrige tu práctica

```bash
sudo ./lab.sh comprobar
```

El script revisa 17 puntos: la IP del servidor, que dhcpd.conf sea válido y que el servicio esté en marcha, lo que recibe cada cliente (IP, puerta de enlace, DNS, dominio y duración), la reserva, el relay y la conectividad. Lo que recibe el cliente se lee de su fichero de concesiones, no de `resolv.conf` (en `errores-tipicos.md`, el error 5 explica por qué).

## Preguntas para pensar

1. ¿Por qué la IP reservada de pc2 está fuera del rango dinámico? ¿Qué pasaría si la pusieras dentro?
2. Quita la puerta de enlace de srv y pide IP en pc3. ¿Qué pasa? ¿Y en pc1?
3. ¿Qué hace la línea `authoritative;`?
4. ¿Cuándo intentará pc1 renovar su concesión? Búscalo en su fichero de concesiones.
5. ISC ya no mantiene `isc-dhcp-server`. ¿Qué programa lo sustituye y qué cambia?

## Reto extra (sin corrección automática)

Captura el intercambio en los dos lados del relay. En una terminal, `sudo ip netns exec lab-r1 tcpdump -n -i eth1 port 67 or port 68`; en otra, lo mismo con `-i eth0`; en una tercera, `sudo ./lab.sh renovar pc3`. ¿Qué direcciones de origen y destino tienen los paquetes en cada lado? ¿Cuáles son difusión y cuáles unidifusión? Con `tcpdump -v` busca el campo `Gateway-IP`.

---
*Pack gratuito de prácticas de redes y sistemas. Licencia CC BY-NC-SA 4.0: puedes usarlo y compartirlo citando la fuente, sin fines comerciales.*
