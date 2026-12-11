# Verificación: 04-dhcp

Fecha: 2026-12-11 01:35 UTC. Generado por herramientas/probar_solucion.py: nadie ha tocado estos resultados.

## Entorno
- Kernel: 6.18.44-fc-v1523
- Sistema: Ubuntu 24.04.5 LTS
- iproute2: 6.1.0-1ubuntu6.4
- iputils-ping: 3:20240117-1ubuntu0.1
- isc-dhcp-server: 4.4.3-P1-4ubuntu2
- isc-dhcp-client: 4.4.3-P1-4ubuntu2
- bind9: 1:9.18.39-0ubuntu0.24.04.9
- iptables: 1.8.10-3ubuntu2

## 1. Prueba negativa (red recién preparada, sin resolver nada)
0 de 17 comprobaciones superadas. Correcto: la corrección suspende una práctica sin hacer.

## 2. Prueba positiva (solucion.md aplicada tal cual)
17 de 17. SUPERADA

```
Corrigiendo: Práctica 4: Servidor DHCP con reserva y agente relay

1. Servidor (srv)
  [OK]    srv eth0 = 192.168.50.2/24 (IP fija)
  [OK]    srv: puerta de enlace 192.168.50.1
  [OK]    /etc/dhcp/dhcpd.conf de srv declara subredes y no tiene errores
  [OK]    dhcpd está en marcha en srv

2. Clientes de la oficina
  [OK]    pc1 recibe por DHCP una IP entre 192.168.50.100 y .150
  [OK]    pc1 recibe la puerta de enlace 192.168.50.1
  [OK]    pc1 recibe el DNS 192.168.50.2
  [OK]    pc1 recibe el dominio clinica.internal
  [OK]    La concesión de pc1 dura 1 hora (3600 s)
  [OK]    srv anota la concesión de pc1 en /var/lib/dhcp/dhcpd.leases-lab
  [OK]    pc2 recibe siempre 192.168.50.20 (reserva por MAC)

3. Agente relay (r1) y LAN del almacén
  [OK]    dhcrelay está en marcha en r1
  [OK]    pc3 recibe por DHCP una IP entre 192.168.60.100 y .150
  [OK]    pc3 recibe la puerta de enlace 192.168.60.1
  [OK]    srv anota la concesión de pc3 (le llegó por el relay)

4. Conectividad
  [OK]    pc1 hace ping a srv
  [OK]    pc3 hace ping a pc1 (atraviesa r1)

Resultado: 17 de 17 comprobaciones superadas. Nota orientativa: 10.0 / 10
Práctica completada. Buen trabajo.
```

## 3. Errores típicos: ¿los detecta la corrección?

- En srv, `ip route del default`: detectado como se describe (13 de 17). Fallos reales: srv: puerta de enlace 192.168.50.1; pc3 recibe por DHCP una IP entre 192.168.60.100 y .150; pc3 recibe la puerta de enlace 192.168.60.1; pc3 hace ping a pc1 (atraviesa r1)
- En srv, `sed -i '/^subnet 192.168.60.0/,/^}/d' /etc/dhcp/dhcpd.conf`: detectado como se describe (13 de 17). Fallos reales: pc3 recibe por DHCP una IP entre 192.168.60.100 y .150; pc3 recibe la puerta de enlace 192.168.60.1; srv anota la concesión de pc3 (le llegó por el relay); pc3 hace ping a pc1 (atraviesa r1)
- En srv, `sed -i 's/02:00:00:00:50:20/02:00:00:00:50:02/' /etc/dhcp/dhcpd.conf`: detectado como se describe (16 de 17). Fallos reales: pc2 recibe siempre 192.168.50.20 (reserva por MAC)
- En srv, `sed -i '/^subnet 192.168.50.0/,/^}/d' /etc/dhcp/dhcpd.conf`: detectado como se describe (9 de 17). Fallos reales: dhcpd está en marcha en srv; pc1 recibe por DHCP una IP entre 192.168.50.100 y .150; pc1 recibe la puerta de enlace 192.168.50.1; srv anota la concesión de pc1 en /var/lib/dhcp/dhcpd.leases-lab; pc3 recibe por DHCP una IP entre 192.168.60.100 y .150; pc3 recibe la puerta de enlace 192.168.60.1; pc1 hace ping a srv; pc3 hace ping a pc1 (atraviesa r1)
- En srv, `sed -i '/domain-name-servers/d' /etc/dhcp/dhcpd.conf`: detectado como se describe (16 de 17). Fallos reales: pc1 recibe el DNS 192.168.50.2

## 4. Idempotencia
Tras limpiar quedan 0 namespaces; al volver a preparar la corrección vuelve a 0 de 17; tras limpiar otra vez quedan 0. Correcto.

## Resultado global: SUPERADA
