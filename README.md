# Prácticas comprobadas: redes y sistemas en español

Material para **opositores al TAI** (supuestos prácticos de los bloques II y IV) y para **alumnos de SMR y ASIR** (prácticas Linux de redes con autocorrección).

La regla de la casa: **nada se publica sin comprobarlo en una máquina**. Cada respuesta del supuesto lleva la orden que se ejecutó y su salida real, y cada práctica trae un script que la corrige.

## Qué hay

| Carpeta | Contenido |
|---|---|
| `tai/supuesto-01/` | Supuesto n.º 1 (20 preguntas + 3 de reserva). `datos.py` tiene las preguntas, `verificar.py` las comprueba en máquina y guarda `evidencias/`, `generar.py` escribe `supuesto.md`, `soluciones.md` y `verificacion.md`. |
| `practicas/` | Prácticas Linux en *network namespaces*: 01 rutas estáticas, 02 VLAN 802.1Q, 03 OSPF, 04 DHCP con relay, 05 DNS con BIND y 06 NAT y cortafuegos. Cada una tiene `lab.sh`, `enunciado.md`, `solucion.md`, `errores-tipicos.md` y `verificacion.md`. |
| `herramientas/` | `probar_solucion.py` (prueba una práctica de punta a punta) y `construir_web.py` (genera la web en `docs/`). |
| `docs/` | Web estática generada. No se edita a mano. |

## Hacer una práctica

Necesitas un Linux con permisos de administrador (probado en Ubuntu 24.04; sirve una VM de VirtualBox o WSL2).

```bash
cd practicas/01-rutas-estaticas
sudo ./lab.sh preparar     # monta la red virtual
sudo ./lab.sh entrar r1    # abre una terminal dentro de r1
sudo ./lab.sh comprobar    # corrige y da pistas
sudo ./lab.sh limpiar      # lo borra todo
```

## Cómo se comprueba el material

- **Prácticas:** `sudo python3 herramientas/probar_solucion.py practicas/02-vlan` hace cuatro pruebas: sin hacer nada debe suspender; aplicando `solucion.md` tal cual debe sacar un 10; cada error de `errores-tipicos.md` debe fallar exactamente donde el texto dice; y limpiar y volver a preparar no debe dejar restos.
- **Supuesto:** `sudo python3 verificar.py` ejecuta cada pregunta en máquina (DHCP con relay, DNS con BIND, iptables, PostgreSQL, cron, etc.). Las preguntas de VLAN y RAID necesitan un kernel con `8021q` y `raid456`: `sudo python3 verificar.py dot1q raid5`. `generar.py` se niega a generar las soluciones si alguna comprobación no da OK.
- **GitHub Actions** repite todo en una máquina limpia en cada cambio (`.github/workflows/comprobar.yml`).

## Erratas y dudas

Si encuentras un error, abre una *issue*. La lista está en la web, en /erratas/. Las correcciones se publican en la fe de erratas.

## Licencia

- Textos, enunciados, preguntas y soluciones: [CC BY-NC-SA 4.0](LICENSE-CONTENIDO.md).
- Scripts y código: [MIT](LICENSE).

Los supuestos usan organismos y datos ficticios y no reproducen exámenes oficiales. Este material no usa Cisco Packet Tracer ni contenido de Cisco Networking Academy.

## PDF del supuesto

`docs/descargas/supuesto-tai-01.pdf` se genera imprimiendo la página con Chrome sin cabecera:
`google-chrome --headless=new --no-pdf-header-footer --print-to-pdf=docs/descargas/supuesto-tai-01.pdf http://127.0.0.1:8000/tai/supuesto-01/` (sirviendo `docs/` con `python3 -m http.server`). Regenéralo si cambia el supuesto.
