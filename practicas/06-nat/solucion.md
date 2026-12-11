# Práctica 6: solución

Intenta la práctica antes de leer esto. Esta solución se ha probado tal cual: aplicada sobre una red recién preparada, `sudo ./lab.sh comprobar` da 14 de 14.

Todo se hace en r1: entra con `sudo ./lab.sh entrar r1`.

## Tarea 1: reenvío y NAT de origen (salida a Internet)

Las direcciones 192.168.x.x son privadas (RFC 1918) y no se enrutan en Internet: ext no sabe volver a ellas. Con MASQUERADE, r1 cambia la IP de origen de los paquetes que salen por eth1 por la suya (203.0.113.2) y apunta el cambio en su tabla de conexiones (*conntrack*) para deshacerlo en las respuestas.

#### En r1
```bash
sysctl -w net.ipv4.ip_forward=1
iptables -t nat -A POSTROUTING -s 192.168.1.0/24 -o eth1 -j MASQUERADE
```

`-o eth1` es importante: el NAT de origen solo debe aplicarse a lo que sale hacia Internet (error típico 1). Con una IP pública fija también vale `-j SNAT --to-source 203.0.113.2`; MASQUERADE coge la IP que tenga la interfaz en cada momento, por eso es la habitual con IP dinámica.

## Tarea 2: NAT de destino (publicar la web de srv)

Las conexiones que llegan a 203.0.113.2:8080 se redirigen a 192.168.1.20:80. El DNAT se hace en PREROUTING, antes de decidir la ruta, para que r1 envíe el paquete ya cambiado hacia la LAN.

#### En r1
```bash
iptables -t nat -A PREROUTING -i eth1 -p tcp --dport 8080 -j DNAT --to-destination 192.168.1.20:80
```

## Tarea 3: filtrado del tráfico que atraviesa r1 (FORWARD)

Primero se permite y después se cierra: si cambias la política a DROP antes de escribir las reglas y lo haces por SSH, te quedas fuera.

#### En r1
```bash
# Respuestas de conexiones ya permitidas (en los dos sentidos)
iptables -A FORWARD -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
# La LAN puede salir a Internet
iptables -A FORWARD -i eth0 -o eth1 -s 192.168.1.0/24 -j ACCEPT
# Desde Internet, solo lo que ha pasado por el DNAT hacia la web de srv
iptables -A FORWARD -i eth1 -o eth0 -d 192.168.1.20 -p tcp --dport 80 -m conntrack --ctstate DNAT -j ACCEPT
# Todo lo demás, fuera
iptables -P FORWARD DROP
```

En la regla del DNAT, el destino ya es 192.168.1.20:80 y no 203.0.113.2:8080: cuando el paquete llega a FORWARD, PREROUTING ya lo ha cambiado.

## Tarea 4: proteger el propio router (INPUT)

#### En r1
```bash
iptables -A INPUT -i lo -j ACCEPT
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
iptables -A INPUT -i eth0 -s 192.168.1.0/24 -j ACCEPT
iptables -P INPUT DROP
```

## Tarea 5: verificación

#### En r1
```bash
iptables -L -v -n --line-numbers
iptables -t nat -L -v -n
```

Las columnas `pkts` y `bytes` cuentan los paquetes que han coincidido con cada regla. Si una prueba falla y la regla que debería actuar sigue a 0, el paquete no llega a ella: revisa la interfaz, el protocolo o el puerto. Para ver la tabla de NAT en vivo, usa `conntrack -L` (paquete `conntrack`).

Desde pc1: `curl http://203.0.113.1` responde «Te veo con la IP 203.0.113.2». Desde ext: `curl http://203.0.113.2:8080` responde la web de srv, que ve la IP real de ext.

## Las mismas reglas en nftables

Ubuntu 24.04 ya traduce `iptables` a nftables por debajo (`iptables -V` dice `v1.8.10 (nf_tables)`), y `nft list ruleset` muestra tus reglas de iptables traducidas. Escrito directamente en nftables, en un fichero que cargas con `nft -f fichero` (en r1, con el reenvío ya activado), sería así. También lo hemos probado: `comprobar` da 14 de 14. La palabra `counter` hace falta para que nftables cuente paquetes; iptables cuenta siempre.

```
table ip nat {
  chain prerouting  { type nat hook prerouting priority dstnat; iifname "eth1" tcp dport 8080 counter dnat to 192.168.1.20:80; }
  chain postrouting { type nat hook postrouting priority srcnat; ip saddr 192.168.1.0/24 oifname "eth1" masquerade; }
}
table ip filtro {
  chain forward {
    type filter hook forward priority filter; policy drop;
    ct state established,related accept
    iifname "eth0" oifname "eth1" ip saddr 192.168.1.0/24 accept
    iifname "eth1" ip daddr 192.168.1.20 tcp dport 80 ct status dnat accept
  }
  chain input {
    type filter hook input priority filter; policy drop;
    iifname "lo" accept
    ct state established,related accept
    iifname "eth0" ip saddr 192.168.1.0/24 accept
  }
}
```

## Respuestas a las preguntas

1. **Sin MASQUERADE**, el ping de pc1 llega a ext con origen 192.168.1.10. ext contesta a esa dirección, pero no tiene ruta hacia ella y la respuesta no sale. En Internet real ocurriría lo mismo: los routers descartan las direcciones privadas.
2. **¿Por qué `--ctstate DNAT`?** Sin esa condición, la regla dejaría pasar cualquier paquete dirigido a 192.168.1.20:80, también los que alguien envíe directamente a esa IP sin pasar por el puerto 8080. Lo normal es que nadie en Internet sepa llegar a una IP privada, pero un equipo del mismo segmento que r1 (otro cliente del operador, por ejemplo) sí puede enviar paquetes con ese destino. La comprobación «aunque se conozca la ruta» simula ese caso.
3. **Orden de las reglas.** iptables recorre la cadena de arriba abajo y se queda con la primera que coincide. La de ESTABLISHED,RELATED va la primera porque es la que más paquetes cuenta: casi todo el tráfico son respuestas.
4. **srv sin puerta de enlace.** El DNAT funcionaría a la ida, pero srv no sabría por dónde devolver la respuesta a 203.0.113.1, y la conexión no se completaría. En el DNAT, el servidor interno debe tener como puerta de enlace el router que hace el NAT.
5. **Las reglas se pierden al reiniciar.** iptables guarda las reglas en memoria. Para conservarlas en un servidor real: `iptables-save > /etc/iptables/rules.v4` con el paquete `iptables-persistent`, o un fichero de nftables cargado por `nftables.service`.
