# Práctica 2: VLAN 802.1Q y enrutamiento entre VLAN

| | |
|---|---|
| **Nivel** | Intermedio |
| **Tiempo** | 45-60 minutos |
| **Encaja en** | SMR: Redes locales. ASIX: Planificación y administración de redes. TAI: bloque IV (redes de área local) |
| **Aprenderás** | Qué es una VLAN, la diferencia entre puerto de acceso y troncal, qué hace la etiqueta 802.1Q y cómo un solo router enruta entre VLAN con subinterfaces («router-on-a-stick») |

## Antes de empezar

Necesitas Ubuntu 22.04/24.04 o Debian 12 con permisos de administrador (VirtualBox, PC o WSL2) y estas herramientas:

```bash
sudo apt install iproute2 iputils-ping python3 tcpdump
```

> **Dónde se ha probado.** En Ubuntu 24.04 (kernel 6.8). Debería funcionar en Ubuntu 22.04 y Debian 12. En WSL2 necesita los módulos `8021q` y `bridge`: si sale «Unknown device type», prueba `wsl --update` y `sudo modprobe 8021q bridge`. Aún no lo hemos comprobado en esos sistemas.

Si no has hecho la práctica 1, lee su apartado «Cómo funciona el laboratorio». Resumen: `sudo ./lab.sh preparar` crea la red, `sudo ./lab.sh entrar <equipo>` te mete en un equipo, `sudo ./lab.sh comprobar` corrige.

En esta práctica el switch también es un Linux: un **puente** (*bridge*) con el filtrado de VLAN activado. Hace lo mismo que un switch gestionable: cada puerto pertenece a una o varias VLAN, y el puente solo reenvía una trama entre puertos de la misma VLAN.

## Escenario

En la clínica, recepción (VLAN 10) y el equipo veterinario (VLAN 20) comparten el mismo switch, pero no deben estar en el mismo dominio de difusión. Aun así, tienen que poder comunicarse a través del router, que más adelante filtrará ese tráfico.

```
                          r1
                          | eth0  (troncal: VLAN 10 y 20 etiquetadas)
                          |
                          | p5
        +-----------------sw-----------------+
        | p1          | p2         | p3          | p4
       pc1           pc2          pc3           pc4
     VLAN 10       VLAN 20      VLAN 10       VLAN 20
```

## Direccionamiento

Los cuatro PC ya vienen configurados. Tú configuras el switch y el router.

| Equipo | Interfaz | Dirección | Puerta de enlace | VLAN |
|---|---|---|---|---|
| pc1 | eth0 | 192.168.10.11/24 | 192.168.10.1 | 10 |
| pc2 | eth0 | 192.168.20.12/24 | 192.168.20.1 | 20 |
| pc3 | eth0 | 192.168.10.13/24 | 192.168.10.1 | 10 |
| pc4 | eth0 | 192.168.20.14/24 | 192.168.20.1 | 20 |
| r1 | eth0.10 | 192.168.10.1/24 | | 10 |
| r1 | eth0.20 | 192.168.20.1/24 | | 20 |

## Tareas

**Tarea 1. Crea el switch.** En `sw`, crea un puente llamado `br0` con `vlan_filtering 1`, conecta a él los puertos p1 a p5 y levanta el puente.

**Tarea 2. Puertos de acceso.** p1 y p3 van a la VLAN 10, y p2 y p4 a la VLAN 20. En un puerto de acceso, las tramas que entran sin etiqueta se asignan a la VLAN del puerto (PVID, *port VLAN ID*) y las de esa VLAN salen sin etiqueta (`untagged`). Al conectar un puerto, Linux lo mete en la VLAN 1: quítasela.

**Tarea 3. Puerto troncal.** p5 lleva al router el tráfico de las dos VLAN, así que las tramas deben ir **etiquetadas**. Añade las VLAN 10 y 20 a p5 sin `pvid` ni `untagged`, y quítale la VLAN 1.

Usa `bridge vlan show` para ver cómo queda cada puerto.

**Tarea 4. Router-on-a-stick.** r1 tiene un solo cable (eth0). Crea encima dos subinterfaces 802.1Q, `eth0.10` y `eth0.20`, asígnales la puerta de enlace de cada VLAN y activa el reenvío.

**Tarea 5. Verifica.** pc1 debe llegar a pc3 directamente y a pc2 a través del router. Fíjate en el TTL de las respuestas de `ping`. Los PC del laboratorio son Linux y responden con TTL 64: verás 64 si la respuesta no ha pasado por ningún router y 63 si ha pasado por uno.

## Corrige tu práctica

```bash
sudo ./lab.sh comprobar
```

Son 24 comprobaciones. Además de la configuración, el script prueba el aislamiento de verdad: pone durante un segundo una dirección de la misma red en dos PC y mira si se ven por capa 2.

## Preguntas para pensar

1. Si no quitas la VLAN 1 de los puertos de acceso, ¿siguen aislados pc1 y pc2? Pruébalo. Si lo siguen, ¿por qué se recomienda quitarla igualmente?
2. ¿Por qué el troncal tiene que llevar las tramas etiquetadas? ¿Qué pasaría si p5 enviara la VLAN 10 sin etiqueta?
3. Captura el tráfico en el troncal mientras pc1 hace ping a pc2: `sudo ip netns exec lab-r1 tcpdump -e -n -i eth0` (instala `tcpdump` si no lo tienes). ¿Ves el campo `vlan 10` y luego `vlan 20`? ¿Por qué cada paquete aparece dos veces?
4. ¿Qué inconveniente tiene router-on-a-stick cuando hay mucho tráfico entre VLAN? ¿Qué se usa en las redes grandes?

---
*Pack gratuito de prácticas de redes y sistemas. Licencia CC BY-NC-SA 4.0: puedes usarlo y compartirlo citando la fuente, sin fines comerciales.*
