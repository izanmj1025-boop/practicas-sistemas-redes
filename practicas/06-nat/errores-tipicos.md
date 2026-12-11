# Práctica 6: errores típicos

Cada error de esta lista se ha provocado a propósito sobre la solución correcta para comprobar que `sudo ./lab.sh comprobar` lo detecta (ver `verificacion.md`). Para borrar una regla, `iptables -D` con la regla exacta, o `iptables -L --line-numbers` y `iptables -D CADENA número`.

## 1. MASQUERADE sin indicar la interfaz de salida
**Síntoma:** todo parece funcionar, pero la web de srv cree que todas las visitas vienen de 192.168.1.1. Los registros del servidor no sirven para saber quién se conecta y no se puede bloquear a un atacante por su IP. **Por qué:** sin `-o eth1`, el NAT de origen también se aplica a lo que r1 envía hacia la LAN, incluidas las conexiones que llegan por el DNAT. **Cómo se ve:** `curl http://203.0.113.2:8080` desde ext responde «Te veo con la IP 192.168.1.1». **Arreglo:** `-o eth1` (y mejor también `-s 192.168.1.0/24`).

#### Provocar en r1
```bash
iptables -t nat -D POSTROUTING -s 192.168.1.0/24 -o eth1 -j MASQUERADE
iptables -t nat -A POSTROUTING -j MASQUERADE
```
<!-- espera solo: srv ve la IP real del cliente -->

## 2. Olvidar la regla ESTABLISHED,RELATED
**Síntoma:** desde la LAN no se llega a Internet: ni ping ni web. En cambio, la web publicada de srv sí funciona. **Por qué:** con la política DROP, las respuestas que vuelven de Internet (entran por eth1 hacia la LAN) no coinciden con ninguna regla y se descartan. La web de srv funciona por casualidad: `--ctstate DNAT` vale para todos los paquetes de esa conexión y sus respuestas salen por la regla «la LAN puede salir». **Cómo se ve:** en `iptables -L FORWARD -v -n`, el contador de la política (`policy DROP N packets`) sube con cada intento. **Arreglo:** `iptables -I FORWARD 1 -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT`.

#### Provocar en r1
```bash
iptables -D FORWARD -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
```
<!-- espera: pc1 hace ping a ext | pc1 abre la web de ext | ext ve a pc1 con la IP pública | srv también sale a Internet -->

## 3. Hacer el DNAT pero no permitirlo en FORWARD
**Síntoma:** desde Internet, `http://203.0.113.2:8080` no responde, aunque la regla DNAT cuenta paquetes. **Por qué:** el DNAT solo cambia el destino; después el paquete atraviesa r1 y pasa por FORWARD, que con política DROP lo descarta. **Cómo se ve:** el contador de la regla DNAT sube, pero el de la política DROP de FORWARD también. **Arreglo:** la regla de FORWARD hacia 192.168.1.20:80 con `--ctstate DNAT`.

#### Provocar en r1
```bash
iptables -D FORWARD -i eth1 -o eth0 -d 192.168.1.20 -p tcp --dport 80 -m conntrack --ctstate DNAT -j ACCEPT
```
<!-- espera: lleva a la web de srv | srv ve la IP real del cliente -->

## 4. DNAT sin el puerto de destino
**Síntoma:** igual que el anterior. **Por qué:** `--to-destination 192.168.1.20` sin `:80` conserva el puerto original, así que la conexión va a 192.168.1.20:8080, donde no escucha nadie (y la regla de FORWARD, que espera el puerto 80, ni siquiera la deja pasar). **Cómo se ve:** `iptables -t nat -L PREROUTING -n` muestra `to:192.168.1.20` sin puerto. **Arreglo:** `--to-destination 192.168.1.20:80`.

#### Provocar en r1
```bash
iptables -t nat -D PREROUTING -i eth1 -p tcp --dport 8080 -j DNAT --to-destination 192.168.1.20:80
iptables -t nat -A PREROUTING -i eth1 -p tcp --dport 8080 -j DNAT --to-destination 192.168.1.20
```
<!-- espera: lleva a la web de srv | srv ve la IP real del cliente -->

## 5. Abrir el servidor en FORWARD sin exigir que venga del DNAT
**Síntoma:** ninguno a simple vista: la web publicada funciona. **Por qué:** la regla deja pasar cualquier paquete hacia 192.168.1.20:80, también los que un equipo cercano envíe directamente a esa IP saltándose el puerto publicado. **Cómo se ve:** solo con la prueba del atacante que conoce la ruta (la hace `comprobar`). **Arreglo:** añade `-m conntrack --ctstate DNAT`.

#### Provocar en r1
```bash
iptables -D FORWARD -i eth1 -o eth0 -d 192.168.1.20 -p tcp --dport 80 -m conntrack --ctstate DNAT -j ACCEPT
iptables -A FORWARD -i eth1 -o eth0 -d 192.168.1.20 -p tcp --dport 80 -j ACCEPT
```
<!-- espera solo: no se llega directamente a srv -->

## 6. El servidor publicado no tiene como puerta de enlace el router del NAT
**Síntoma:** la web publicada no responde desde Internet y srv no sale a Internet; el resto funciona. **Por qué:** srv recibe la petición con origen 203.0.113.1 (el DNAT no cambia el origen) y no sabe por dónde devolver la respuesta. **Cómo se ve:** en srv, `ip route` no tiene `default`; en r1, el contador de la regla DNAT sube pero la conexión no se completa. **Arreglo:** en srv, `ip route add default via 192.168.1.1`.

#### Provocar en srv
```bash
ip route del default
```
<!-- espera: srv también sale a Internet | lleva a la web de srv | srv ve la IP real del cliente -->
