# Verificación: 02-vlan

Fecha: 2026-12-10 20:10 UTC. Generado por herramientas/probar_solucion.py: nadie ha tocado estos resultados.

## Entorno
- Kernel: 6.8.0-155-generic
- Sistema: Ubuntu 24.04.5 LTS
- iproute2: 6.1.0-1ubuntu6.4
- iputils-ping: 3:20240117-1ubuntu0.1
- frr: 8.4.4-1.1ubuntu6.8
- isc-dhcp-server: 4.4.3-P1-4ubuntu2
- isc-dhcp-client: 4.4.3-P1-4ubuntu2
- bind9: 1:9.18.39-0ubuntu0.24.04.9
- iptables: 1.8.10-3ubuntu2

## 1. Prueba negativa (red recién preparada, sin resolver nada)
0 de 24 comprobaciones superadas. Correcto: la corrección suspende una práctica sin hacer.

## 2. Prueba positiva (solucion.md aplicada tal cual)
24 de 24. SUPERADA

```
Corrigiendo: Práctica 2: VLAN 802.1Q y enrutamiento entre VLAN

1. Switch (sw)
  [OK]    Existe el puente br0 con filtrado de VLAN activado
  [OK]    El puerto p1 está conectado a br0
  [OK]    El puerto p2 está conectado a br0
  [OK]    El puerto p3 está conectado a br0
  [OK]    El puerto p4 está conectado a br0
  [OK]    El puerto p5 está conectado a br0
  [OK]    p1: acceso en VLAN 10 (y sin VLAN 1)
  [OK]    p2: acceso en VLAN 20 (y sin VLAN 1)
  [OK]    p3: acceso en VLAN 10 (y sin VLAN 1)
  [OK]    p4: acceso en VLAN 20 (y sin VLAN 1)
  [OK]    p5: troncal con VLAN 10 y 20 etiquetadas (y sin VLAN 1)

2. Router (r1)
  [OK]    r1 tiene la subinterfaz eth0.10 con VLAN ID 10
  [OK]    r1 tiene la subinterfaz eth0.20 con VLAN ID 20
  [OK]    eth0.10 = 192.168.10.1/24
  [OK]    eth0.20 = 192.168.20.1/24
  [OK]    r1 reenvía paquetes (ip_forward = 1)

3. Aislamiento de capa 2
  [OK]    pc1 y pc3 comparten dominio de difusión (VLAN 10)
  [OK]    pc2 y pc4 comparten dominio de difusión (VLAN 20)
  [OK]    pc1 y pc2 NO comparten dominio de difusión

4. Conectividad
  [OK]    La respuesta de pc3 a pc1 no pasa por el router (TTL 64)
  [OK]    pc1 hace ping a su puerta de enlace
  [OK]    pc2 hace ping a su puerta de enlace
  [OK]    La respuesta de pc2 a pc1 pasa por r1 (TTL 63)
  [OK]    pc4 hace ping a pc3

Resultado: 24 de 24 comprobaciones superadas. Nota orientativa: 10.0 / 10
Práctica completada. Buen trabajo.
```

## 3. Errores típicos: ¿los detecta la corrección?

- En sw, `ip link set br0 type bridge vlan_filtering 0`: detectado como se describe (18 de 24). Fallos reales: Existe el puente br0 con filtrado de VLAN activado; pc1 y pc2 NO comparten dominio de difusión; pc1 hace ping a su puerta de enlace; pc2 hace ping a su puerta de enlace; La respuesta de pc2 a pc1 pasa por r1 (TTL 63); pc4 hace ping a pc3
- En sw, `bridge vlan add dev p5 vid 10 pvid untagged`: detectado como se describe (20 de 24). Fallos reales: p5: troncal con VLAN 10 y 20 etiquetadas (y sin VLAN 1); pc1 hace ping a su puerta de enlace; La respuesta de pc2 a pc1 pasa por r1 (TTL 63); pc4 hace ping a pc3
- En r1, `ip link set eth0.20 down`: detectado como se describe (21 de 24). Fallos reales: pc2 hace ping a su puerta de enlace; La respuesta de pc2 a pc1 pasa por r1 (TTL 63); pc4 hace ping a pc3
- En r1, `ip link del eth0.20`: detectado como se describe (20 de 24). Fallos reales: r1 tiene la subinterfaz eth0.20 con VLAN ID 20; pc2 hace ping a su puerta de enlace; La respuesta de pc2 a pc1 pasa por r1 (TTL 63); pc4 hace ping a pc3
- En sw, `ip link set p3 nomaster`: detectado como se describe (18 de 24). Fallos reales: El puerto p3 está conectado a br0; p3: acceso en VLAN 10 (y sin VLAN 1); pc1 y pc3 comparten dominio de difusión (VLAN 10); pc1 y pc2 NO comparten dominio de difusión; La respuesta de pc3 a pc1 no pasa por el router (TTL 64); pc4 hace ping a pc3

## 4. Idempotencia
Tras limpiar quedan 0 namespaces; al volver a preparar la corrección vuelve a 0 de 24; tras limpiar otra vez quedan 0. Correcto.

## 5. Experimento de la pregunta para pensar 1 (VLAN 1 sin quitar)

Con la solución aplicada, se vuelve a añadir la VLAN 1 (sin etiqueta) a p1-p4 y se conecta pc5 (192.168.10.99) a un puerto nuevo p6 sin configurar. Se escucha ARP en pc1 y pc2 mientras pc5 hace `ping -c 2 192.168.10.11`. Salida real (kernel 6.8.0-155-generic):

```
port              vlan-id  
p1                1 Egress Untagged
                  10 PVID Egress Untagged
p2                1 Egress Untagged
                  20 PVID Egress Untagged
p3                1 Egress Untagged
                  10 PVID Egress Untagged
p4                1 Egress Untagged
                  20 PVID Egress Untagged
p5                10
                  20
br0               1 PVID Egress Untagged
p6                1 PVID Egress Untagged

PING 192.168.10.11 (192.168.10.11) 56(84) bytes of data.

--- 192.168.10.11 ping statistics ---
2 packets transmitted, 0 received, 100% packet loss, time 1013ms


pc1 ve: 20:19:25.672331 ARP, Request who-has 192.168.10.11 tell 192.168.10.99, length 28
20:19:25.675060 ARP, Reply 192.168.10.11 is-at 2a:16:18:d4:80:05, length 28
20:19:26.679816 ARP, Request who-has 192.168.10.11 tell 192.168.10.99, length 28
20:19:26.680255 ARP, Reply 192.168.10.11 is-at 2a:16:18:d4:80:05, length 28
20:19:27.702137 ARP, Request who-has 192.168.10.11 tell 192.168.10.99, length 28
20:19:27.702403 ARP, Reply 192.168.10.11 is-at 2a:16:18:d4:80:05, length 28


pc2 ve: 20:19:25.672323 ARP, Request who-has 192.168.10.11 tell 192.168.10.99, length 28
20:19:26.679808 ARP, Request who-has 192.168.10.11 tell 192.168.10.99, length 28
20:19:27.702122 ARP, Request who-has 192.168.10.11 tell 192.168.10.99, length 28
```

Conclusión: la petición ARP de pc5 llega a pc1 (VLAN 10) y a pc2 (VLAN 20), pero la respuesta de pc1 entra en la VLAN 10 y no vuelve a pc5: el ping falla. Fuga en un solo sentido, como dice la solución.

## Resultado global: SUPERADA
