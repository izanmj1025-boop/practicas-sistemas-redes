# Práctica 3: OSPF de área única entre tres sedes

| | |
|---|---|
| **Nivel** | Intermedio |
| **Tiempo** | 45-60 minutos |
| **Encaja en** | SMR: Redes locales. ASIX: Planificación y administración de redes. TAI: bloque IV (encaminamiento) |
| **Aprenderás** | Qué hace un protocolo de enrutamiento dinámico, cómo forman vecindad dos routers OSPF, qué es el router-id, para qué sirven las interfaces pasivas y los enlaces punto a punto, y cómo OSPF busca otro camino cuando se cae un enlace |

## Antes de empezar

Necesitas Ubuntu 22.04/24.04 o Debian 12 con permisos de administrador (VirtualBox, PC o WSL2) y estas herramientas:

```bash
sudo apt install iproute2 iputils-ping frr
```

**FRRouting (FRR)** es el software de enrutamiento libre que usan muchos routers y switches basados en Linux. Su consola, `vtysh`, se parece mucho a la de Cisco IOS: `configure terminal`, `router ospf`, `show ip route`... Al instalarlo puede arrancar un servicio `frr` en tu sistema; no molesta, porque el laboratorio lanza una copia separada de FRR dentro de cada router.

> **Dónde se ha probado.** En Ubuntu 24.04 con FRR 8.4. Debería funcionar en Debian 12 (misma versión de FRR) y en Ubuntu 22.04 (FRR 8.1), pero aún no lo hemos comprobado en esos sistemas.

Si no has hecho la práctica 1, lee su apartado «Cómo funciona el laboratorio». Resumen: `sudo ./lab.sh preparar` crea la red, `sudo ./lab.sh entrar <equipo>` te mete en un equipo, `sudo ./lab.sh comprobar` corrige. Dentro de un router, escribe `vtysh` para abrir su consola de FRR.

## Escenario

La empresa tiene tres sedes unidas en triángulo. En la práctica 1 escribiste las rutas a mano; aquí, con tres routers y enlaces de respaldo, eso ya no compensa: si se cae un enlace, alguien tendría que cambiar rutas a mano. Con OSPF, los routers se descubren solos, se cuentan qué redes tienen y calculan el camino más corto. Si un enlace cae, recalculan.

```
        Sede 1: 192.168.1.0/24                     Sede 2: 192.168.2.0/24
        pc1 .10 ---eth0--- r1 .1  eth1 ---- eth1  r2 .1 ---eth0--- pc2 .10
                           eth2   10.0.12.0/30    eth2
                             \                    /
                 10.0.13.0/30 \                  / 10.0.23.0/30
                               \                /
                               eth2          eth1
                                     r3 .1
                                      | eth0
                                    pc3 .10
                               Sede 3: 192.168.3.0/24
```

## Direccionamiento

Todo viene ya configurado: direcciones, puertas de enlace de los PC y reenvío de paquetes en los routers. FRR está arrancado en cada router, pero sin configurar. Esta práctica va solo de OSPF.

| Equipo | Interfaz | Dirección | Conecta con |
|---|---|---|---|
| r1 | eth0 | 192.168.1.1/24 | pc1 (192.168.1.10) |
| r1 | eth1 | 10.0.12.1/30 | r2 eth1 |
| r1 | eth2 | 10.0.13.1/30 | r3 eth2 |
| r2 | eth0 | 192.168.2.1/24 | pc2 (192.168.2.10) |
| r2 | eth1 | 10.0.12.2/30 | r1 eth1 |
| r2 | eth2 | 10.0.23.1/30 | r3 eth1 |
| r3 | eth0 | 192.168.3.1/24 | pc3 (192.168.3.10) |
| r3 | eth1 | 10.0.23.2/30 | r2 eth2 |
| r3 | eth2 | 10.0.13.2/30 | r1 eth2 |

## Tareas

**Tarea 1. Activa OSPF con un router-id fijo.** En cada router, entra en `vtysh`, luego en `configure terminal` y en `router ospf`. Pon como router-id 1.1.1.1 en r1, 2.2.2.2 en r2 y 3.3.3.3 en r3 (`ospf router-id ...`).

**Tarea 2. Anuncia las redes en el área 0.** Con `network <red>/<prefijo> area 0`, incluye en cada router su LAN y sus dos enlaces. En FRR se escribe la máscara normal (`/30`), no la wildcard de Cisco. Marca la interfaz de la LAN como pasiva (`ip ospf passive` dentro de `interface eth0`): la red se anuncia, pero no se mandan mensajes OSPF a los PC.

**Tarea 3. Enlaces punto a punto.** En cada interfaz que une dos routers, pon `ip ospf network point-to-point`. Pista: hazlo en los dos extremos de cada enlace.

**Tarea 4. Comprueba la vecindad.** `show ip ospf neighbor` debe mostrar dos vecinos en estado `Full` en cada router. En nuestras pruebas tardó unos 15 segundos. `show ip route ospf` debe mostrar las LAN de las otras dos sedes.

**Tarea 5. Verifica el camino.** Haz ping entre los tres PC. Los PC responden con TTL 64 y cada router resta 1: si la respuesta llega con TTL 62, ha cruzado 2 routers (el camino directo); si llega con 61, ha dado la vuelta por el tercer router.

Para guardar la configuración usa `write memory`. Si te lías, `sudo ./lab.sh limpiar` y `sudo ./lab.sh preparar` lo dejan todo como al principio.

## Corrige tu práctica

```bash
sudo ./lab.sh comprobar
```

Son 27 comprobaciones: router-id, interfaces pasivas, tipo de enlace, vecinos, rutas aprendidas, ping entre los PC y, con el TTL, que cada respuesta vaya por el camino más corto.

## Preguntas para pensar

1. ¿Por qué es mejor fijar el router-id a mano? ¿Qué router-id elegiría FRR si no lo pones?
2. Con la red funcionando, haz `ping 192.168.3.10` desde pc1 y, en otra consola, `sudo ./lab.sh averia cortar`. ¿Cuántos ping se pierden? ¿Con qué TTL vuelven las respuestas después? Repara con `sudo ./lab.sh averia reparar`.
3. Quita `ip ospf network point-to-point` solo de un extremo de un enlace y espera un minuto. ¿Siguen siendo vecinos? Mira el TTL entre las dos sedes de ese enlace. ¿Qué ha pasado? (Respuesta en `errores-tipicos.md`, error 2.)
4. ¿Qué ventaja tiene marcar la LAN como pasiva? ¿Qué podría hacer alguien de la LAN con un router OSPF si no lo estuviera?
5. En la tabla de r1, `10.0.23.0/30` aparece con dos caminos (`via 10.0.12.2` y `via 10.0.13.2`). ¿Por qué? Busca qué es ECMP.

---
*Pack gratuito de prácticas de redes y sistemas. Licencia CC BY-NC-SA 4.0: puedes usarlo y compartirlo citando la fuente, sin fines comerciales.*
