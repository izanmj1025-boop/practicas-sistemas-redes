#!/usr/bin/env bash
# comun.sh: funciones compartidas por todas las prácticas Linux del pack.
#
# Cada "equipo" de una práctica (pc1, r1, sw...) es un network namespace
# de Linux llamado lab-<nombre>. Un namespace tiene sus propias interfaces,
# direcciones, rutas y cortafuegos, así que se comporta como otra máquina,
# pero todo corre dentro de tu Ubuntu sin máquinas virtuales extra.
#
# Licencia: CC BY-NC-SA 4.0. Pack gratuito de prácticas de redes y sistemas.

PREFIJO="lab"
ESTADO="/tmp/lab-estado"   # ficheros temporales (logs, concesiones, pids)

ns() { printf '%s-%s' "$PREFIJO" "$1"; }

error() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }

requiere_root() {
  [ "$(id -u)" -eq 0 ] || error "Ejecuta la práctica con sudo, por ejemplo: sudo ./lab.sh ${ACCION:-preparar}"
}

# requiere_cmd orden paquete [orden paquete ...]
requiere_cmd() {
  local faltan=""
  while [ $# -ge 2 ]; do
    command -v "$1" >/dev/null 2>&1 || faltan="$faltan $2"
    shift 2
  done
  [ -z "$faltan" ] || error "Faltan programas. Instálalos con: sudo apt install$faltan"
}

existe_nodo() { ip netns list 2>/dev/null | awk '{print $1}' | grep -qx "$(ns "$1")"; }

crear_nodo() {  # crear_nodo nombre
  ip netns add "$(ns "$1")" || error "No se pudo crear el equipo $1"
  ip -n "$(ns "$1")" link set lo up
}

_VETH=0
enlazar() {  # enlazar equipoA interfazA equipoB interfazB  (un cable)
  _VETH=$((_VETH + 1))
  local a="labtmp${_VETH}a" b="labtmp${_VETH}b"
  ip link add "$a" type veth peer name "$b" || error "No se pudo crear el cable $1-$3"
  ip link set "$a" netns "$(ns "$1")"
  ip link set "$b" netns "$(ns "$3")"
  ip -n "$(ns "$1")" link set "$a" name "$2"
  ip -n "$(ns "$3")" link set "$b" name "$4"
  ip -n "$(ns "$1")" link set "$2" up
  ip -n "$(ns "$3")" link set "$4" up
}

arrancar_frr() {  # arrancar_frr equipo demonio...  (FRRouting propio de ese equipo, sin configuración de enrutamiento)
  local n="$1" d dir; shift
  dir="/etc/frr/$(ns "$n")"
  mkdir -p "$dir" "/var/run/frr/$(ns "$n")" "$ESTADO"
  printf 'hostname %s\nlog file %s/frr-%s.log\nservice integrated-vtysh-config\n!\n' "$n" "$ESTADO" "$n" > "$dir/frr.conf"
  : > "$dir/vtysh.conf"
  touch "$ESTADO/frr-$n.log"
  chown -R frr:frr "$dir" "/var/run/frr/$(ns "$n")" "$ESTADO/frr-$n.log" 2>/dev/null
  for d in zebra "$@"; do
    en "$n" "/usr/lib/frr/$d" -N "$(ns "$n")" -d -F traditional -f "$dir/frr.conf" \
      -i "/var/run/frr/$(ns "$n")/$d.pid" >/dev/null 2>&1 || error "No se pudo arrancar $d en $n"
    [ "$d" = zebra ] && sleep 0.5
  done
}
vtysh_en() { local n="$1"; shift; vtysh -N "$(ns "$n")" "$@" 2>/dev/null; }  # vtysh_en equipo -c "orden"

fijar_mac() { ip -n "$(ns "$1")" link set dev "$2" address "$3"; }  # fijar_mac equipo interfaz mac

en() {  # en equipo orden...  (ejecuta una orden dentro de un equipo)
  local n="$1"; shift
  ip netns exec "$(ns "$n")" "$@"
}

entrar() {  # abre una consola dentro de un equipo
  [ -n "${1:-}" ] || error "Indica el equipo, por ejemplo: sudo ./lab.sh entrar ${NODOS%% *}"
  existe_nodo "$1" || error "No existe el equipo '$1'. ¿Has ejecutado 'sudo ./lab.sh preparar'? Equipos: $NODOS"
  mkdir -p "$ESTADO"
  local rc="$ESTADO/bashrc-$1"
  cat > "$rc" <<EOF
PS1='[$1] \\w # '
# En las prácticas con FRRouting, 'vtysh' abre directamente la consola de este router
vtysh() { command vtysh -N "$(ns "$1")" "\$@"; }
EOF
  echo "Estás dentro del equipo '$1'. Escribe 'exit' para volver."
  ip netns exec "$(ns "$1")" bash --rcfile "$rc" -i
}

limpiar() {
  local n
  for n in $(ip netns list 2>/dev/null | awk '{print $1}' | grep "^${PREFIJO}-"); do
    ip netns pids "$n" 2>/dev/null | xargs -r kill 2>/dev/null
  done
  sleep 0.3
  for n in $(ip netns list 2>/dev/null | awk '{print $1}' | grep "^${PREFIJO}-"); do
    ip netns pids "$n" 2>/dev/null | xargs -r kill -9 2>/dev/null
    ip netns del "$n"
  done
  # Restos de cables a medio crear si un 'preparar' se cortó
  ip -o link show 2>/dev/null | awk -F': ' '{print $2}' | grep -o '^labtmp[0-9]*[ab]' | xargs -r -n1 ip link del 2>/dev/null
  rm -rf "$ESTADO" /etc/netns/"${PREFIJO}"-* /etc/frr/"${PREFIJO}"-* /var/run/frr/"${PREFIJO}"-* 2>/dev/null
  # Ficheros que una práctica deja fuera de /etc/netns (concesiones DHCP, zonas secundarias...)
  if declare -F limpiar_extra >/dev/null; then limpiar_extra; fi
  echo "Práctica limpiada: equipos borrados."
}

# ---------- Autocorrección ----------
_OK=0
_TOTAL=0

seccion() { printf '\n%s\n' "$*"; }

prueba() {  # prueba "qué se comprueba" "pista si falla" orden...
  local desc="$1" pista="$2"; shift 2
  _TOTAL=$((_TOTAL + 1))
  if "$@" >/dev/null 2>&1; then
    _OK=$((_OK + 1))
    printf '  [OK]    %s\n' "$desc"
  else
    printf '  [FALLO] %s\n          Pista: %s\n' "$desc" "$pista"
  fi
}

resumen() {
  local nota
  nota=$(awk -v o="$_OK" -v t="$_TOTAL" 'BEGIN { if (t == 0) print "0"; else printf "%.1f", o * 10 / t }')
  printf '\nResultado: %d de %d comprobaciones superadas. Nota orientativa: %s / 10\n' "$_OK" "$_TOTAL" "$nota"
  if [ "$_OK" -eq "$_TOTAL" ]; then echo "Práctica completada. Buen trabajo."; fi
  return 0
}

# Comprobaciones habituales
tiene_ip()  { ip -n "$(ns "$1")" -4 addr show dev "$2" 2>/dev/null | grep -qw "inet $3"; }  # equipo interfaz 10.0.0.1/24
reenvia()   { [ "$(en "$1" sysctl -n net.ipv4.ip_forward 2>/dev/null)" = "1" ]; }
alcanza()   { en "$1" ping -c 2 -i 0.2 -W 1 "$2" >/dev/null 2>&1; }                      # equipo ip
no_alcanza() { ! alcanza "$1" "$2"; }
ruta_via()  { ip -n "$(ns "$1")" -4 route show "$2" 2>/dev/null | grep -qw "via $3"; }     # equipo destino siguiente_salto
ttl_respuesta() {  # equipo ip  -> imprime el TTL de la respuesta al ping
  en "$1" ping -c 1 -W 1 "$2" 2>/dev/null | sed -n 's/.*ttl=\([0-9]*\).*/\1/p' | head -n 1
}

# ---------- Programa principal (lo llama cada lab.sh) ----------
# Cada práctica define: TITULO, NODOS, requisitos(), preparar_red(), comprobar_red(), esquema()
# y, si quiere, acciones extra con funciones accion_<nombre> y el texto AYUDA_EXTRA.
ayuda() {
  cat <<FIN
$TITULO

Uso: sudo ./lab.sh <acción>
  preparar         crea la red de la práctica (borra la anterior si existe)
  entrar <equipo>  abre una consola dentro de un equipo: $NODOS
  comprobar        corrige la práctica y da una nota orientativa
  esquema          muestra el esquema de la red
  limpiar          borra todos los equipos de la práctica
${AYUDA_EXTRA:-}
FIN
}

principal() {
  ACCION="${1:-ayuda}"
  [ $# -gt 0 ] && shift
  case "$ACCION" in
    preparar)
      requiere_root; requisitos; limpiar >/dev/null; mkdir -p "$ESTADO"
      preparar_red
      echo; esquema; echo
      echo "Red creada. Entra en un equipo con: sudo ./lab.sh entrar <equipo>" ;;
    entrar)    requiere_root; entrar "$@" ;;
    comprobar)
      requiere_root
      existe_nodo "${NODOS%% *}" || error "La red no existe. Ejecuta primero: sudo ./lab.sh preparar"
      echo "Corrigiendo: $TITULO"
      comprobar_red; resumen ;;
    esquema)   esquema ;;
    limpiar)   requiere_root; limpiar ;;
    *)
      if declare -F "accion_$ACCION" >/dev/null; then requiere_root; "accion_$ACCION" "$@"; else ayuda; fi ;;
  esac
}
