# Práctica 1: Enrutamiento estático entre dos sedes

| | |
|---|---|
| **Nivel** | Inicial |
| **Tiempo** | 30-45 minutos |
| **Encaja en** | SMR: Redes locales. ASIX: Planificación y administración de redes. TAI: bloque IV (redes) |
| **Aprenderás** | Direccionar interfaces en Linux, activar el reenvío de paquetes, escribir rutas estáticas y rutas por defecto, y seguir un paquete salto a salto |

## Antes de empezar

Necesitas un Linux con permisos de administrador: Ubuntu 22.04 o 24.04, o Debian 12, en VirtualBox, en un PC o en WSL2. Instala las herramientas:

```bash
sudo apt install iproute2 iputils-ping tcpdump
```

**Cómo funciona el laboratorio.** El script `lab.sh` crea cada equipo de la red (pc1, r1, r2, r3, pc3) como un *network namespace*: una pila de red aislada con sus propias interfaces, direcciones y rutas. Para la red, cada namespace es otra máquina, pero todo corre dentro de tu Linux, sin máquinas virtuales extra. Los «cables» son pares de interfaces virtuales (veth).

```bash
sudo ./lab.sh preparar      # crea la red vacía
sudo ./lab.sh entrar r1     # abre una consola dentro de r1 (exit para salir)
sudo ./lab.sh comprobar     # corrige la práctica y te da una nota orientativa
sudo ./lab.sh limpiar       # borra todo al terminar
```

Lo que configures dura hasta que ejecutes `limpiar` o reinicies. Si te lías, `sudo ./lab.sh preparar` deja la red como al principio. `limpiar` borra todos los namespaces cuyo nombre empieza por `lab-`.

> **Dónde se ha probado.** En Ubuntu 24.04 (kernel 6.8). Debería funcionar en Ubuntu 22.04, Debian 12 y WSL2, pero aún no lo hemos comprobado ahí.
>
> **Si falla:** si `./lab.sh` dice «Permiso denegado», usa `sudo bash lab.sh preparar`. Si sale `$'\r': command not found`, el fichero tiene finales de línea de Windows: descárgalo o clónalo dentro de Linux (en WSL, en tu carpeta `~/`, no en `/mnt/c`).

## Escenario

Una clínica veterinaria tiene dos sedes, Norte y Sur, unidas a través de un router central. Te piden que los ordenadores de las dos sedes se vean entre sí. No hay protocolos de enrutamiento: todas las rutas se escriben a mano.

```
  Sede Norte                    Central                     Sede Sur
  192.168.10.0/24     10.0.12.0/30        10.0.23.0/30     192.168.30.0/24

  pc1 ------------ r1 ------------ r2 ------------ r3 ------------ pc3
     eth0      eth0  eth1     eth0   eth1     eth0  eth1     eth0
```

## Tabla de direccionamiento

| Equipo | Interfaz | Dirección | Puerta de enlace |
|---|---|---|---|
| pc1 | eth0 | 192.168.10.10/24 | 192.168.10.1 |
| r1 | eth0 | 192.168.10.1/24 | |
| r1 | eth1 | 10.0.12.1/30 | |
| r2 | eth0 | 10.0.12.2/30 | |
| r2 | eth1 | 10.0.23.1/30 | |
| r3 | eth0 | 10.0.23.2/30 | |
| r3 | eth1 | 192.168.30.1/24 | |
| pc3 | eth0 | 192.168.30.10/24 | 192.168.30.1 |

## Tareas

**Tarea 1. Direcciona todos los equipos.** Entra en cada equipo y asigna sus direcciones con `ip addr add`. Comprueba con `ip -br addr` que aparecen.

**Tarea 2. Convierte r1, r2 y r3 en routers.** Por defecto, Linux descarta los paquetes que no van dirigidos a él. Activa el reenvío IPv4 en los tres con `sysctl`.

**Tarea 3. Escribe las rutas.** Piensa qué redes conoce ya cada equipo (las que tiene conectadas) y cuáles le faltan.

- pc1 y pc3 necesitan una puerta de enlace.
- r1 y r3 solo tienen una salida hacia el resto del mundo. Usa una ruta por defecto.
- r2 está en medio y tiene que saber llegar a las dos sedes. Usa dos rutas estáticas concretas, no una ruta por defecto.

**Tarea 4. Verifica.** Desde pc1, haz ping a pc3. Si falla, sigue el paquete salto a salto. En cada equipo, `ip route get 192.168.30.10` te dice por dónde saldría.

## Corrige tu práctica

```bash
sudo ./lab.sh comprobar
```

El script revisa 22 puntos: direcciones, reenvío, rutas, pings en los dos sentidos y el TTL de la respuesta, que demuestra por cuántos routers pasa. Cada fallo trae una pista.

## Preguntas para pensar

1. ¿Por qué r1 no necesita una ruta hacia 10.0.12.0/30?
2. ¿Por qué se usa una máscara /30 en los enlaces entre routers? ¿Cuántas direcciones útiles tiene?
3. Si borras la ruta por defecto de r3, ¿llega el ping de pc1 a pc3? ¿Y la respuesta? Pruébalo y explica lo que ves.
4. ¿Podría r2 usar una ruta por defecto en lugar de las dos rutas concretas? ¿Qué pasaría con un paquete hacia una red que no existe?

## Reto extra (sin corrección automática)

Añade una tercera sede detrás de r2 (por ejemplo 192.168.20.0/24) creando a mano un nuevo equipo:

```bash
sudo ip netns add lab-pc2
sudo ip link add tmpA type veth peer name tmpB
sudo ip link set tmpA netns lab-r2 && sudo ip -n lab-r2 link set tmpA name eth2 up
sudo ip link set tmpB netns lab-pc2 && sudo ip -n lab-pc2 link set tmpB name eth0 up
```

Direcciona la nueva red. ¿Qué rutas tienes que añadir y en qué routers? ¿Por qué r1 y r3 no necesitan ningún cambio?

---
*Pack gratuito de prácticas de redes y sistemas. Licencia CC BY-NC-SA 4.0: puedes usarlo y compartirlo citando la fuente, sin fines comerciales.*
