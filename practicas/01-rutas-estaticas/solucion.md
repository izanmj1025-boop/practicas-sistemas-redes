# Práctica 1: solución

Intenta la práctica antes de leer esto. Esta solución se ha probado tal cual: aplicada sobre una red recién preparada, `sudo ./lab.sh comprobar` da 22 de 22.

Entra en cada equipo con `sudo ./lab.sh entrar <equipo>` y escribe sus órdenes.

## Tareas 1, 2 y 3

#### En pc1
```bash
ip addr add 192.168.10.10/24 dev eth0
ip route add default via 192.168.10.1
```

#### En r1
```bash
ip addr add 192.168.10.1/24 dev eth0
ip addr add 10.0.12.1/30 dev eth1
sysctl -w net.ipv4.ip_forward=1
# Todo lo que no sea la Sede Norte ni el enlace con r2 sale hacia r2
ip route add default via 10.0.12.2
```

#### En r2
```bash
ip addr add 10.0.12.2/30 dev eth0
ip addr add 10.0.23.1/30 dev eth1
sysctl -w net.ipv4.ip_forward=1
# r2 está en medio: necesita una ruta concreta para cada sede
ip route add 192.168.10.0/24 via 10.0.12.1
ip route add 192.168.30.0/24 via 10.0.23.2
```

#### En r3
```bash
ip addr add 10.0.23.2/30 dev eth0
ip addr add 192.168.30.1/24 dev eth1
sysctl -w net.ipv4.ip_forward=1
ip route add default via 10.0.23.1
```

#### En pc3
```bash
ip addr add 192.168.30.10/24 dev eth0
ip route add default via 192.168.30.1
```

## Tarea 4: verificación

Desde pc1:

```bash
ping -c 3 192.168.30.10
ip route get 192.168.30.10      # sale por eth0 hacia 192.168.10.1
```

La tabla de r2 debe quedar así (`ip route`):

```
10.0.12.0/30 dev eth0 proto kernel scope link src 10.0.12.2
10.0.23.0/30 dev eth1 proto kernel scope link src 10.0.23.1
192.168.10.0/24 via 10.0.12.1 dev eth0
192.168.30.0/24 via 10.0.23.2 dev eth1
```

Las dos primeras líneas las añade el sistema solo («proto kernel»): son las redes conectadas directamente. Las dos últimas son tus rutas estáticas.

## Respuestas a las preguntas

1. **r1 no necesita ruta a 10.0.12.0/30** porque es una red conectada directamente: en cuanto asignas 10.0.12.1/30 a eth1, Linux añade la ruta solo.
2. **/30 en los enlaces.** Un /30 tiene 4 direcciones: la de red, dos útiles y la de difusión. Un enlace punto a punto solo necesita dos, así que no se malgastan direcciones. Hoy también se usa /31 (RFC 3021), que no reserva red ni difusión.
3. **Sin la ruta por defecto de r3**, el eco de pc1 sí llega a pc3, y pc3 envía la respuesta a su puerta de enlace, r3. Pero r3 no sabe llegar a 192.168.10.0/24: la descarta y avisa a pc3 con un ICMP «net unreachable» (lo verás con `tcpdump -n -i eth0` en pc3). El ping falla aunque la ida funcione. Es el error más habitual: **las rutas tienen que existir en los dos sentidos.**
4. **r2 con ruta por defecto.** Si r2 tuviera una ruta por defecto hacia r1 y otra concreta hacia la Sede Sur, funcionaría. Pero un paquete hacia una red inexistente iría a r1, y r1, con su ruta por defecto hacia r2, lo devolvería: un bucle hasta que el TTL llegue a 0. Por eso el router central usa rutas concretas.

## Reto extra

Tras crear pc2 y su cable, por ejemplo con 192.168.20.0/24:

- En r2: `ip addr add 192.168.20.1/24 dev eth2`. No hace falta ninguna ruta, porque es una red conectada.
- En pc2: `ip addr add 192.168.20.10/24 dev eth0` y `ip route add default via 192.168.20.1`.
- r1 y r3 no cambian: su ruta por defecto ya manda a r2 todo lo que no conocen, y r2 sabe llegar a la nueva red.

## Para hacerlo en una máquina real

En una VM con Ubuntu Server, las órdenes `ip` se pierden al reiniciar. Para que sean permanentes se usa netplan. Ejemplo para r1, en `/etc/netplan/01-r1.yaml`:

```yaml
network:
  version: 2
  ethernets:
    enp0s3:
      addresses: [192.168.10.1/24]
    enp0s8:
      addresses: [10.0.12.1/30]
      routes:
        - to: default
          via: 10.0.12.2
```

Se aplica con `sudo netplan apply`. El reenvío se hace permanente con la línea `net.ipv4.ip_forward=1` en `/etc/sysctl.d/99-router.conf`. Los nombres de interfaz (enp0s3, enp0s8) dependen de tu VM: míralos con `ip -br link`.
