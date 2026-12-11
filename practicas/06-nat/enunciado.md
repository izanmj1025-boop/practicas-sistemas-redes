# Práctica 6: NAT y cortafuegos con iptables

| | |
|---|---|
| **Nivel** | Intermedio |
| **Tiempo** | 45-60 minutos |
| **Encaja en** | SMR: Seguridad informática y Servicios en red. ASIR: Seguridad y alta disponibilidad. TAI: bloque IV (redes y seguridad) |
| **Aprenderás** | Dar salida a Internet a una red privada con NAT de origen (MASQUERADE), publicar un servidor interno con NAT de destino (DNAT), escribir un cortafuegos con estado (conntrack) y política DROP, y leer los contadores de iptables para diagnosticar |

## Antes de empezar

Necesitas un Linux con permisos de administrador: Ubuntu 22.04 o 24.04, o Debian 12, en VirtualBox, en un PC o en WSL2. Instala las herramientas:

```bash
sudo apt install iproute2 iputils-ping iptables python3 curl tcpdump
```

**Cómo funciona el laboratorio.** `lab.sh` crea cada equipo (r1, pc1, srv, ext y el switch sw) como un *network namespace*: una pila de red aislada, con sus propias reglas de iptables. Las reglas que escribas en r1 no afectan al cortafuegos de tu Linux. Además, `preparar` arranca tres servidores web pequeños que te dicen **con qué IP te ven**, que es la mejor forma de ver el NAT en acción.

```bash
sudo ./lab.sh preparar      # crea la red
sudo ./lab.sh entrar r1     # abre una consola dentro de r1 (exit para salir)
sudo ./lab.sh comprobar     # corrige la práctica y te da una nota orientativa
sudo ./lab.sh limpiar       # borra todo al terminar
```

> **Dónde se ha probado.** En Ubuntu 24.04 (kernel 6.8) con iptables 1.8.10 (nf_tables). Debería funcionar en Ubuntu 22.04, Debian 12 y WSL2, pero aún no lo hemos comprobado ahí.
>
> **Si falla:** si `./lab.sh` dice «Permiso denegado», usa `sudo bash lab.sh preparar`. Si sale `$'\r': command not found`, el fichero tiene finales de línea de Windows: descárgalo o clónalo dentro de Linux.

## Escenario

La clínica contrata una conexión a Internet con una única IP pública, 203.0.113.2. Te piden que r1, el router de salida, haga tres cosas: que los equipos de la LAN salgan a Internet, que la web interna de srv se vea desde fuera en el puerto 8080, y que desde fuera no se pueda entrar a nada más.

```
        LAN de la clínica 192.168.1.0/24                          «Internet» 203.0.113.0/24

   pc1  192.168.1.10              --p1--+
   srv  192.168.1.20 (web :80)    --p2--+-- sw --p3-- eth0 r1 eth1 ------------------ eth0 ext
                                                  192.168.1.1  203.0.113.2            203.0.113.1
                                                  (panel de administración :2222)    (web «¿cuál es mi IP?» :80)
```

ext hace de Internet: como un router real del operador, no sabe llegar a la red privada 192.168.1.0/24. Todas las IP y rutas ya están puestas. r1 tiene el reenvío desactivado y ninguna regla. Las direcciones 203.0.113.0/24 están reservadas para documentación (RFC 5737) y nunca saldrán a Internet de verdad.

Prueba antes de empezar, desde pc1: `curl -m 3 http://203.0.113.1` (falla) y `curl http://192.168.1.1:2222` (funciona: el panel de r1 está abierto a todo el mundo).

## Tareas

**Tarea 1. Salida a Internet.** Activa el reenvío en r1 y añade una regla de NAT de origen para que lo que sale de la LAN por eth1 lleve la IP 203.0.113.2. Comprueba desde pc1 con `curl http://203.0.113.1`: ¿con qué IP te ve ext?

**Tarea 2. Publica la web de srv.** Con una regla de NAT de destino, las conexiones que lleguen a 203.0.113.2, puerto 8080, deben ir a 192.168.1.20, puerto 80. Comprueba desde ext con `curl http://203.0.113.2:8080`: ¿con qué IP ve srv a ext?

**Tarea 3. Cortafuegos para el tráfico que atraviesa r1 (FORWARD).** Política DROP. Solo pasan:
- las respuestas de conexiones ya establecidas;
- todo lo que sale de la LAN hacia Internet;
- desde Internet, lo que llega por el puerto publicado hacia la web de srv (y nada que vaya a srv por otro camino).

**Tarea 4. Protege el propio router (INPUT).** Política DROP. Pasan el tráfico local (`lo`), las respuestas y todo lo que viene de la LAN. El panel de administración (puerto 2222) debe seguir funcionando desde pc1 y no desde ext.

**Tarea 5. Verifica con los contadores.** `iptables -L -v -n` y `iptables -t nat -L -v -n`. Haz una prueba y mira qué contadores suben.

Consejo: escribe primero las reglas ACCEPT y cambia la política a DROP al final de cada cadena. Si te lías, `iptables -F` borra las reglas de filtrado, `iptables -t nat -F` las de NAT y `iptables -P FORWARD ACCEPT` restablece la política (o empieza de cero con `sudo ./lab.sh preparar`).

## Corrige tu práctica

```bash
sudo ./lab.sh comprobar
```

El script revisa 14 puntos: reenvío y políticas, la salida a Internet y con qué IP llega, la web publicada y con qué IP ve srv al cliente, el contador del DNAT y cuatro pruebas de cortafuegos. Dos de ellas simulan a un atacante que sí conoce la ruta hacia tu LAN: así se comprueba que la protección es el cortafuegos y no solo el NAT. Si prefieres nftables, también vale: `comprobar` lee las reglas de los dos.

## Preguntas para pensar

1. Sin la regla de MASQUERADE, ¿llega el ping de pc1 a ext? ¿Y la respuesta? Captura en ext con `tcpdump -n -i eth0 icmp`.
2. ¿Para qué sirve `--ctstate DNAT` en la regla de FORWARD de la web?
3. ¿Por qué la regla de ESTABLISHED,RELATED suele ir la primera?
4. ¿Qué pasaría con la web publicada si srv no tuviera puerta de enlace?
5. Reinicia el ordenador (o ejecuta `preparar` otra vez): ¿dónde están tus reglas? ¿Cómo se conservan en un servidor real?

## Reto extra (sin corrección automática)

Con `conntrack -L` (paquete `conntrack`) dentro de r1, mira la tabla de conexiones mientras pc1 hace `curl http://203.0.113.1`. Cada línea tiene dos mitades: el paquete original y la respuesta esperada. Busca dónde aparecen 192.168.1.10 y 203.0.113.2. Después, escribe las mismas reglas con nftables (`nft`) y comprueba que `comprobar` sigue dando 14 de 14.

---
*Pack gratuito de prácticas de redes y sistemas. Licencia CC BY-NC-SA 4.0: puedes usarlo y compartirlo citando la fuente, sin fines comerciales.*
