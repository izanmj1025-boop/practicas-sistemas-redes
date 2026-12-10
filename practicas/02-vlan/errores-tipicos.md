# Práctica 2: errores típicos

Cada error de esta lista se ha provocado a propósito sobre la solución correcta para comprobar que `sudo ./lab.sh comprobar` lo detecta (ver `verificacion.md`).

## 1. Crear el puente sin filtrado de VLAN
**Síntoma:** pc1 ve a pc2 por capa 2 (están en el mismo dominio de difusión) y, en cambio, ningún PC llega a su puerta de enlace. **Por qué:** sin `vlan_filtering 1`, el puente ignora las VLAN y reenvía todas las tramas sin etiqueta, como un switch no gestionable. r1 las recibe en `eth0`, no en `eth0.10` ni en `eth0.20`, que esperan tramas etiquetadas, así que no las atiende. **Cómo se ve:** `ip -d link show br0` muestra `vlan_filtering 0`. **Arreglo:** `ip link set br0 type bridge vlan_filtering 1`.

#### Provocar en sw
```bash
ip link set br0 type bridge vlan_filtering 0
```
<!-- espera: filtrado de VLAN activado | pc1 y pc2 NO comparten | pc1 hace ping a su puerta de enlace -->

## 2. Dejar una VLAN sin etiqueta en el troncal
**Síntoma:** la VLAN 10 no llega a su puerta de enlace y la 20 sí. **Por qué:** si p5 saca la VLAN 10 sin etiqueta, r1 recibe esas tramas en `eth0` y no en `eth0.10`. **Cómo se ve:** `bridge vlan show dev p5` muestra `10 PVID Egress Untagged`. **Arreglo:** `bridge vlan add dev p5 vid 10` (sin `pvid` ni `untagged`).

#### Provocar en sw
```bash
bridge vlan add dev p5 vid 10 pvid untagged
```
<!-- espera: p5: troncal | pc1 hace ping a su puerta de enlace -->

## 3. No levantar una subinterfaz
**Síntoma:** la VLAN 20 no llega a su puerta de enlace. **Por qué:** las interfaces nuevas se crean apagadas. **Cómo se ve:** `ip -br link` muestra `eth0.20@eth0 DOWN`. **Arreglo:** `ip link set eth0.20 up`.

#### Provocar en r1
```bash
ip link set eth0.20 down
```
<!-- espera: pc2 hace ping a su puerta de enlace -->

## 4. Equivocarse de VLAN ID en la subinterfaz
**Síntoma:** igual que el anterior, aunque la interfaz esté levantada y con su IP. **Por qué:** el nombre `eth0.20` es solo un nombre. Lo que cuenta es el `id` con el que se creó. **Cómo se ve:** `ip -d link show eth0.20` muestra `vlan protocol 802.1Q id 30`. **Arreglo:** bórrala y créala con `id 20`.

#### Provocar en r1
```bash
ip link del eth0.20
ip link add link eth0 name eth0.20 type vlan id 30
ip addr add 192.168.20.1/24 dev eth0.20
ip link set eth0.20 up
```
<!-- espera: subinterfaz eth0.20 con VLAN ID 20 | pc2 hace ping a su puerta de enlace -->

## 5. Olvidar conectar un puerto al puente
**Síntoma:** pc3 está aislado de todo. **Por qué:** una interfaz que no es esclava del puente no conmuta nada. **Cómo se ve:** `bridge link` no muestra p3. **Arreglo:** `ip link set p3 master br0` y vuelve a configurar su VLAN, porque al desconectarlo se pierde.

#### Provocar en sw
```bash
ip link set p3 nomaster
```
<!-- espera: El puerto p3 está conectado a br0 | pc1 y pc3 comparten dominio -->
