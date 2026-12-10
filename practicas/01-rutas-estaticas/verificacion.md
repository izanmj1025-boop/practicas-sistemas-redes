# Verificación: 01-rutas-estaticas

Fecha: 2026-12-10 20:09 UTC. Generado por herramientas/probar_solucion.py: nadie ha tocado estos resultados.

## Entorno
- Kernel: 6.18.44-fc-v1478
- Sistema: Ubuntu 24.04.5 LTS
- iproute2: 6.1.0-1ubuntu6.4
- iputils-ping: 3:20240117-1ubuntu0.1
- frr: 8.4.4-1.1ubuntu6.8
- isc-dhcp-server: 4.4.3-P1-4ubuntu2
- isc-dhcp-client: 4.4.3-P1-4ubuntu2
- bind9: 1:9.18.39-0ubuntu0.24.04.9
- iptables: 1.8.10-3ubuntu2

## 1. Prueba negativa (red recién preparada, sin resolver nada)
0 de 22 comprobaciones superadas. Correcto: la corrección suspende una práctica sin hacer.

## 2. Prueba positiva (solucion.md aplicada tal cual)
22 de 22. SUPERADA

```
Corrigiendo: Práctica 1: Enrutamiento estático entre dos sedes

1. Direccionamiento
  [OK]    pc1 eth0 = 192.168.10.10/24
  [OK]    r1 eth0 = 192.168.10.1/24
  [OK]    r1 eth1 = 10.0.12.1/30
  [OK]    r2 eth0 = 10.0.12.2/30
  [OK]    r2 eth1 = 10.0.23.1/30
  [OK]    r3 eth0 = 10.0.23.2/30
  [OK]    r3 eth1 = 192.168.30.1/24
  [OK]    pc3 eth0 = 192.168.30.10/24

2. Reenvío de paquetes en los routers
  [OK]    r1 reenvía paquetes (ip_forward = 1)
  [OK]    r2 reenvía paquetes (ip_forward = 1)
  [OK]    r3 reenvía paquetes (ip_forward = 1)

3. Tablas de enrutamiento
  [OK]    pc1: puerta de enlace 192.168.10.1
  [OK]    pc3: puerta de enlace 192.168.30.1
  [OK]    r1: ruta por defecto hacia r2
  [OK]    r3: ruta por defecto hacia r2
  [OK]    r2: ruta a 192.168.10.0/24 por r1
  [OK]    r2: ruta a 192.168.30.0/24 por r3

4. Conectividad
  [OK]    pc1 hace ping a su puerta de enlace
  [OK]    pc1 hace ping a r3 (10.0.23.2)
  [OK]    pc1 hace ping a pc3
  [OK]    pc3 hace ping a pc1
  [OK]    La respuesta de pc3 a pc1 cruza 3 routers (TTL 61)

Resultado: 22 de 22 comprobaciones superadas. Nota orientativa: 10.0 / 10
Práctica completada. Buen trabajo.
```

## 3. Errores típicos: ¿los detecta la corrección?

- En r2, `sysctl -w net.ipv4.ip_forward=0`: detectado como se describe (17 de 22). Fallos reales: r2 reenvía paquetes (ip_forward = 1); pc1 hace ping a r3 (10.0.23.2); pc1 hace ping a pc3; pc3 hace ping a pc1; La respuesta de pc3 a pc1 cruza 3 routers (TTL 61)
- En r3, `ip route del default`: detectado como se describe (17 de 22). Fallos reales: r3: ruta por defecto hacia r2; pc1 hace ping a r3 (10.0.23.2); pc1 hace ping a pc3; pc3 hace ping a pc1; La respuesta de pc3 a pc1 cruza 3 routers (TTL 61)
- En r1, `ip addr del 10.0.12.1/30 dev eth1`: detectado como se describe (21 de 22). Fallos reales: r1 eth1 = 10.0.12.1/30
- En r2, `ip route del 192.168.10.0/24`: detectado como se describe (17 de 22). Fallos reales: r2: ruta a 192.168.10.0/24 por r1; pc1 hace ping a r3 (10.0.23.2); pc1 hace ping a pc3; pc3 hace ping a pc1; La respuesta de pc3 a pc1 cruza 3 routers (TTL 61)
- En pc3, `ip route replace default via 192.168.30.254`: detectado como se describe (18 de 22). Fallos reales: pc3: puerta de enlace 192.168.30.1; pc1 hace ping a pc3; pc3 hace ping a pc1; La respuesta de pc3 a pc1 cruza 3 routers (TTL 61)

## 4. Idempotencia
Tras limpiar quedan 0 namespaces; al volver a preparar la corrección vuelve a 0 de 22; tras limpiar otra vez quedan 0. Correcto.

## Resultado global: SUPERADA
