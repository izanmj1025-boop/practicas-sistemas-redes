# Verificación: 06-nat

Fecha: 2026-12-11 11:24 UTC. Generado por herramientas/probar_solucion.py: nadie ha tocado estos resultados.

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
1 de 14 comprobaciones superadas. Correcto: la corrección suspende una práctica sin hacer.

## 2. Prueba positiva (solucion.md aplicada tal cual)
14 de 14. SUPERADA

```
Corrigiendo: Práctica 6: NAT (salida y publicación de un servidor) y cortafuegos con iptables

1. Router (r1)
  [OK]    r1 reenvía paquetes (ip_forward = 1)
  [OK]    Cadena FORWARD con política DROP
  [OK]    Cadena INPUT con política DROP

2. Salida a Internet (NAT de origen)
  [OK]    pc1 hace ping a ext (203.0.113.1)
  [OK]    pc1 abre la web de ext
  [OK]    ext ve a pc1 con la IP pública de r1 (203.0.113.2)
  [OK]    srv también sale a Internet

3. Publicación de la web de srv (NAT de destino)
  [OK]    Desde Internet, http://203.0.113.2:8080 lleva a la web de srv
  [OK]    srv ve la IP real del cliente (203.0.113.1), no la de r1
  [OK]    La regla DNAT ha contado paquetes (iptables -t nat -L -v -n)

4. Cortafuegos
  [OK]    Desde Internet no se llega directamente a srv:80, aunque se conozca la ruta
  [OK]    Desde Internet no se llega a pc1, aunque se conozca la ruta
  [OK]    pc1 llega al panel de administración de r1 (puerto 2222)
  [OK]    Desde Internet no se llega al panel de r1

Resultado: 14 de 14 comprobaciones superadas. Nota orientativa: 10.0 / 10
Práctica completada. Buen trabajo.
```

## 3. Errores típicos: ¿los detecta la corrección?

- En r1, `iptables -t nat -D POSTROUTING -s 192.168.1.0/24 -o eth1 -j MASQUERADE`: detectado como se describe (13 de 14). Fallos reales: srv ve la IP real del cliente (203.0.113.1), no la de r1
- En r1, `iptables -D FORWARD -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT`: detectado como se describe (9 de 14). Fallos reales: pc1 hace ping a ext (203.0.113.1); pc1 abre la web de ext; ext ve a pc1 con la IP pública de r1 (203.0.113.2); srv también sale a Internet; Desde Internet no se llega a pc1, aunque se conozca la ruta
- En r1, `iptables -D FORWARD -i eth1 -o eth0 -d 192.168.1.20 -p tcp --dport 80 -m conntrack --ctstate DNAT -j ACCEPT`: detectado como se describe (11 de 14). Fallos reales: Desde Internet, http://203.0.113.2:8080 lleva a la web de srv; srv ve la IP real del cliente (203.0.113.1), no la de r1; Desde Internet no se llega directamente a srv:80, aunque se conozca la ruta
- En r1, `iptables -t nat -D PREROUTING -i eth1 -p tcp --dport 8080 -j DNAT --to-destination 192.168.1.20:80`: detectado como se describe (11 de 14). Fallos reales: Desde Internet, http://203.0.113.2:8080 lleva a la web de srv; srv ve la IP real del cliente (203.0.113.1), no la de r1; Desde Internet no se llega directamente a srv:80, aunque se conozca la ruta
- En r1, `iptables -D FORWARD -i eth1 -o eth0 -d 192.168.1.20 -p tcp --dport 80 -m conntrack --ctstate DNAT -j ACCEPT`: detectado como se describe (13 de 14). Fallos reales: Desde Internet no se llega directamente a srv:80, aunque se conozca la ruta
- En srv, `ip route del default`: detectado como se describe (10 de 14). Fallos reales: srv también sale a Internet; Desde Internet, http://203.0.113.2:8080 lleva a la web de srv; srv ve la IP real del cliente (203.0.113.1), no la de r1; Desde Internet no se llega directamente a srv:80, aunque se conozca la ruta

## 4. Idempotencia
Tras limpiar quedan 0 namespaces; al volver a preparar la corrección vuelve a 1 de 14; tras limpiar otra vez quedan 0. Correcto.

## Resultado global: SUPERADA
