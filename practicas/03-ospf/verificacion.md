# Verificación: 03-ospf

Fecha: 2026-12-11 01:21 UTC. Generado por herramientas/probar_solucion.py: nadie ha tocado estos resultados.

## Entorno
- Kernel: 6.18.44-fc-v1523
- Sistema: Ubuntu 24.04.5 LTS
- iproute2: 6.1.0-1ubuntu6.4
- iputils-ping: 3:20240117-1ubuntu0.1
- frr: 8.4.4-1.1ubuntu6.8
- isc-dhcp-server: 4.4.3-P1-4ubuntu2
- isc-dhcp-client: 4.4.3-P1-4ubuntu2
- bind9: 1:9.18.39-0ubuntu0.24.04.9
- iptables: 1.8.10-3ubuntu2

## 1. Prueba negativa (red recién preparada, sin resolver nada)
0 de 27 comprobaciones superadas. Correcto: la corrección suspende una práctica sin hacer.

## 2. Prueba positiva (solucion.md aplicada tal cual)
27 de 27. SUPERADA

```
Corrigiendo: Práctica 3: OSPF de área única entre tres sedes

1. OSPF en marcha
  [OK]    r1: OSPF activo con router-id 1.1.1.1
  [OK]    r2: OSPF activo con router-id 2.2.2.2
  [OK]    r3: OSPF activo con router-id 3.3.3.3

2. Interfaces
  [OK]    r1 eth0 (LAN) es pasiva: no manda hellos a los PC
  [OK]    r2 eth0 (LAN) es pasiva: no manda hellos a los PC
  [OK]    r3 eth0 (LAN) es pasiva: no manda hellos a los PC
  [OK]    r1 eth1 es un enlace punto a punto
  [OK]    r1 eth2 es un enlace punto a punto
  [OK]    r2 eth1 es un enlace punto a punto
  [OK]    r2 eth2 es un enlace punto a punto
  [OK]    r3 eth1 es un enlace punto a punto
  [OK]    r3 eth2 es un enlace punto a punto

3. Vecinos (adyacencias Full)
  [OK]    r1 tiene 2 vecinos en estado Full
  [OK]    r2 tiene 2 vecinos en estado Full
  [OK]    r3 tiene 2 vecinos en estado Full

4. Rutas aprendidas por OSPF
  [OK]    r1 aprende 192.168.2.0/24 por OSPF
  [OK]    r1 aprende 192.168.3.0/24 por OSPF
  [OK]    r2 aprende 192.168.1.0/24 por OSPF
  [OK]    r2 aprende 192.168.3.0/24 por OSPF
  [OK]    r3 aprende 192.168.1.0/24 por OSPF
  [OK]    r3 aprende 192.168.2.0/24 por OSPF

5. Conectividad
  [OK]    pc1 hace ping a pc2
  [OK]    pc1 hace ping a pc3
  [OK]    pc2 hace ping a pc3
  [OK]    La respuesta de pc2 a pc1 va por el enlace directo r2-r1 (TTL 62)
  [OK]    La respuesta de pc3 a pc1 va por el enlace directo r3-r1 (TTL 62)
  [OK]    La respuesta de pc3 a pc2 va por el enlace directo r3-r2 (TTL 62)

Resultado: 27 de 27 comprobaciones superadas. Nota orientativa: 10.0 / 10
Práctica completada. Buen trabajo.
```

## 3. Errores típicos: ¿los detecta la corrección?

- En r2, `vtysh -N lab-r2 -c "configure terminal" -c "router ospf" -c "no network 192.168.2.0/24 area 0"`: detectado como se describe (20 de 27). Fallos reales: r2 eth0 (LAN) es pasiva: no manda hellos a los PC; r1 aprende 192.168.2.0/24 por OSPF; r3 aprende 192.168.2.0/24 por OSPF; pc1 hace ping a pc2; pc2 hace ping a pc3; La respuesta de pc2 a pc1 va por el enlace directo r2-r1 (TTL 62); La respuesta de pc3 a pc2 va por el enlace directo r3-r2 (TTL 62)
- En r3, `vtysh -N lab-r3 -c "configure terminal" -c "interface eth1" -c "no ip ospf network point-to-point"`: detectado como se describe (25 de 27). Fallos reales: r3 eth1 es un enlace punto a punto; La respuesta de pc3 a pc2 va por el enlace directo r3-r2 (TTL 62)
- En r2, `vtysh -N lab-r2 -c "configure terminal" -c "router ospf" -c "no network 10.0.23.0/30 area 0" -c "network 10.0.23.0/30 area 1"`: detectado como se describe (24 de 27). Fallos reales: r2 tiene 2 vecinos en estado Full; r3 tiene 2 vecinos en estado Full; La respuesta de pc3 a pc2 va por el enlace directo r3-r2 (TTL 62)
- En r1, `vtysh -N lab-r1 -c "configure terminal" -c "interface eth1" -c "ip ospf passive"`: detectado como se describe (24 de 27). Fallos reales: r1 tiene 2 vecinos en estado Full; r2 tiene 2 vecinos en estado Full; La respuesta de pc2 a pc1 va por el enlace directo r2-r1 (TTL 62)
- En r3, `vtysh -N lab-r3 -c "configure terminal" -c "router ospf" -c "ospf router-id 1.1.1.1" -c "end" -c "clear ip ospf process"`: detectado como se describe (17 de 27). Fallos reales: r3: OSPF activo con router-id 3.3.3.3; r2 tiene 2 vecinos en estado Full; r3 tiene 2 vecinos en estado Full; r1 aprende 192.168.3.0/24 por OSPF; r2 aprende 192.168.1.0/24 por OSPF; r3 aprende 192.168.1.0/24 por OSPF; pc1 hace ping a pc2; pc1 hace ping a pc3; La respuesta de pc2 a pc1 va por el enlace directo r2-r1 (TTL 62); La respuesta de pc3 a pc1 va por el enlace directo r3-r1 (TTL 62)

## 4. Idempotencia
Tras limpiar quedan 0 namespaces; al volver a preparar la corrección vuelve a 0 de 27; tras limpiar otra vez quedan 0. Correcto.

## Resultado global: SUPERADA
