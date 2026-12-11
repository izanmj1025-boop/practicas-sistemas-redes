# Verificación: 05-dns

Fecha: 2026-12-11 11:17 UTC. Generado por herramientas/probar_solucion.py: nadie ha tocado estos resultados.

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
0 de 21 comprobaciones superadas. Correcto: la corrección suspende una práctica sin hacer.

## 2. Prueba positiva (solucion.md aplicada tal cual)
21 de 21. SUPERADA

```
Corrigiendo: Práctica 5: DNS con BIND (zona directa, inversa y secundario)

1. Servidor primario (ns1): configuración
  [OK]    named.conf de ns1 declara la zona clinica.internal y carga sin errores
  [OK]    named.conf de ns1 declara la zona inversa 70.168.192.in-addr.arpa
  [OK]    /etc/bind/db.clinica.internal es correcta
  [OK]    /etc/bind/db.192.168.70 es correcta
  [OK]    named está en marcha en ns1

2. Respuestas del primario (preguntando desde pc1)
  [OK]    www.clinica.internal = 192.168.70.20
  [OK]    La respuesta es autoritativa (flag aa)
  [OK]    intranet.clinica.internal es un alias (CNAME) de www
  [OK]    El correo del dominio va a correo.clinica.internal (MX 10)
  [OK]    La zona tiene dos servidores de nombres: ns1 y ns2
  [OK]    192.168.70.25 → correo.clinica.internal (PTR)
  [OK]    192.168.70.50 → pc1.clinica.internal (PTR)
  [OK]    ftp.clinica.internal = 192.168.70.21 (el cambio de la tarea 6)

3. Seguridad del primario
  [OK]    ns1 no hace consultas recursivas para nadie (sin flag ra)
  [OK]    ns1 no entrega la zona completa (AXFR) a pc1

4. Servidor secundario (ns2)
  [OK]    named está en marcha en ns2
  [OK]    ns2 responde www.clinica.internal con autoridad
  [OK]    ns2 tiene también la zona inversa
  [OK]    ns2 tiene la misma versión de la zona (serial) que ns1
  [OK]    ns1 y ns2 dan la misma respuesta para www y ftp

5. Cliente (pc1)
  [OK]    pc1 resuelve el nombre corto 'www' con su /etc/resolv.conf

Resultado: 21 de 21 comprobaciones superadas. Nota orientativa: 10.0 / 10
Práctica completada. Buen trabajo.
```

## 3. Errores típicos: ¿los detecta la corrección?

- En ns1, `sed -i 's/MX 10  correo.clinica.internal./MX 10  correo.clinica.internal/' /etc/bind/db.clinica.internal`: detectado como se describe (20 de 21). Fallos reales: El correo del dominio va a correo.clinica.internal (MX 10)
- En ns1, `sed -i 's/^www       IN  A      192.168.70.20/www       IN  A      192.168.70.30/' /etc/bind/db.clinica.internal`: detectado como se describe (18 de 21). Fallos reales: www.clinica.internal = 192.168.70.20; ns1 y ns2 dan la misma respuesta para www y ftp; pc1 resuelve el nombre corto 'www' con su /etc/resolv.conf
- En ns1, `sed -i '/allow-transfer/d' /etc/bind/named.conf.local`: detectado como se describe (20 de 21). Fallos reales: ns1 no entrega la zona completa (AXFR) a pc1
- En ns1, `sed -i 's/recursion no;/recursion yes;/' /etc/bind/named.conf.options`: detectado como se describe (20 de 21). Fallos reales: ns1 no hace consultas recursivas para nadie (sin flag ra)
- En ns1, `sed -i 's/zone "70.168.192.in-addr.arpa"/zone "192.168.70.in-addr.arpa"/' /etc/bind/named.conf.local`: detectado como se describe (18 de 21). Fallos reales: named.conf de ns1 declara la zona inversa 70.168.192.in-addr.arpa; 192.168.70.25 → correo.clinica.internal (PTR); 192.168.70.50 → pc1.clinica.internal (PTR)

## 4. Idempotencia
Tras limpiar quedan 0 namespaces; al volver a preparar la corrección vuelve a 0 de 21; tras limpiar otra vez quedan 0. Correcto.

## Resultado global: SUPERADA
