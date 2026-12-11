#!/usr/bin/env bash
# Práctica 5: DNS con BIND: zona directa, zona inversa y servidor secundario
cd "$(dirname "$0")" || exit 1
. ../comun.sh

TITULO="Práctica 5: DNS con BIND (zona directa, inversa y secundario)"
NODOS="ns1 ns2 pc1 sw"
DOMINIO="clinica.internal"
INVERSA="70.168.192.in-addr.arpa"

requisitos() {
  requiere_cmd ip iproute2 bridge iproute2 ping iputils-ping named bind9 dig bind9-dnsutils named-checkzone bind9-utils
  [ -d /etc/bind ] || error "Falta /etc/bind: sudo apt install bind9"
}

esquema() {
  cat <<'FIN'
                     LAN 192.168.70.0/24   (dominio clinica.internal)

   ns1  192.168.70.10  (DNS primario)   --p1--+
   ns2  192.168.70.11  (DNS secundario) --p2--+-- sw
   pc1  192.168.70.50  (cliente)        --p3--+
FIN
}

limpiar_extra() {
  rm -f /var/cache/bind/db."$DOMINIO"* /var/cache/bind/db.192.168.70*
}

preparar_red() {
  local n
  for n in $NODOS; do crear_nodo "$n"; done
  en sw ip link add br0 type bridge
  en sw ip link set br0 up
  enlazar ns1 eth0 sw p1
  enlazar ns2 eth0 sw p2
  enlazar pc1 eth0 sw p3
  for n in p1 p2 p3; do en sw ip link set "$n" master br0; done
  ip -n "$(ns ns1)" addr add 192.168.70.10/24 dev eth0
  ip -n "$(ns ns2)" addr add 192.168.70.11/24 dev eth0
  ip -n "$(ns pc1)" addr add 192.168.70.50/24 dev eth0

  # Cada servidor ve su propio /etc/bind (una copia del de tu Linux) y pc1 su propio
  # /etc/resolv.conf: 'ip netns exec' monta /etc/netns/lab-<equipo>/X encima de /etc/X.
  for n in ns1 ns2; do
    mkdir -p /etc/netns/"$(ns $n)"
    cp -a /etc/bind /etc/netns/"$(ns $n)"/bind
    cat > /etc/netns/"$(ns $n)"/bind/named.conf.options <<'FIN'
options {
	directory "/var/cache/bind";

	// Solo para el laboratorio (no los quites): hay varios named en la misma
	// máquina y no deben pisarse el fichero PID ni la clave de sesión.
	pid-file none;
	session-keyfile none;

	listen-on { any; };
	listen-on-v6 { none; };
	dnssec-validation no;

	// Escribe debajo tus opciones (tarea 3)
};
FIN
    : > /etc/netns/"$(ns $n)"/bind/named.conf.local
    chown root:bind /etc/netns/"$(ns $n)"/bind/named.conf.options /etc/netns/"$(ns $n)"/bind/named.conf.local 2>/dev/null
  done
  mkdir -p /etc/netns/"$(ns pc1)"
  printf '# /etc/resolv.conf de pc1\n' > /etc/netns/"$(ns pc1)"/resolv.conf
}

# ---------- Comprobaciones ----------
consulta() {  # servidor nombre tipo [opciones dig...] -> respuesta corta, desde pc1
  local s="$1" nom="$2" t="$3"; shift 3
  en pc1 dig +time=1 +tries=2 +short "$@" @"$s" "$nom" "$t" 2>/dev/null | grep -v '^;'
}
ptr() { en pc1 dig +time=1 +tries=2 +short @"$1" -x "$2" 2>/dev/null | grep -v '^;'; }  # servidor ip
flags() { en pc1 dig +time=1 +tries=2 +noall +comments @"$1" "$2" "$3" 2>/dev/null | sed -n 's/.*flags: \([a-z ]*\);.*/\1/p'; }
autoritativa() { flags "$1" "$2" "$3" | grep -qw aa; }
no_recursivo() { local f; f=$(flags "$1" "www.$DOMINIO" A); [ -n "$f" ] && ! echo "$f" | grep -qw ra; }
proceso_en() {  # equipo programa
  local p
  for p in $(ip netns pids "$(ns "$1")" 2>/dev/null); do
    [ "$(cat /proc/"$p"/comm 2>/dev/null)" = "$2" ] && return 0
  done
  return 1
}
zona_declarada() { grep -Eq "zone +\"$2\"" /etc/netns/"$(ns "$1")"/bind/named.conf.local 2>/dev/null && en "$1" named-checkconf -z >/dev/null 2>&1; }
zona_ok() { en ns1 named-checkzone "$1" "$2" >/dev/null 2>&1; }
serial() { consulta "$1" "$DOMINIO" SOA | awk '{print $3}'; }
mismo_serial() { local a b; a=$(serial 192.168.70.10); b=$(serial 192.168.70.11); [ -n "$a" ] && [ "$a" = "$b" ]; }
misma_respuesta() { local a; a=$(consulta 192.168.70.10 "$1" A); [ -n "$a" ] && [ "$a" = "$(consulta 192.168.70.11 "$1" A)" ]; }
axfr_denegada() {  # solo cuenta si el servidor responde (no vale con tenerlo apagado)
  autoritativa 192.168.70.10 "$DOMINIO" SOA || return 1
  ! en pc1 dig +time=2 +tries=1 @192.168.70.10 "$DOMINIO" AXFR 2>/dev/null | grep -q "IN[[:space:]]*SOA"
}
dos_ns() { [ "$(consulta 192.168.70.10 "$DOMINIO" NS | sort | tr '\n' ' ')" = "ns1.$DOMINIO. ns2.$DOMINIO. " ]; }

comprobar_red() {
  local p="192.168.70.10" s="192.168.70.11"
  seccion "1. Servidor primario (ns1): configuración"
  prueba "named.conf de ns1 declara la zona $DOMINIO y carga sin errores" "En ns1: named-checkconf -z" zona_declarada ns1 "$DOMINIO"
  prueba "named.conf de ns1 declara la zona inversa $INVERSA" "La zona inversa se escribe al revés: 70.168.192.in-addr.arpa" zona_declarada ns1 "$INVERSA"
  prueba "/etc/bind/db.$DOMINIO es correcta" "En ns1: named-checkzone $DOMINIO /etc/bind/db.$DOMINIO" zona_ok "$DOMINIO" /etc/bind/db."$DOMINIO"
  prueba "/etc/bind/db.192.168.70 es correcta" "En ns1: named-checkzone $INVERSA /etc/bind/db.192.168.70" zona_ok "$INVERSA" /etc/bind/db.192.168.70
  prueba "named está en marcha en ns1" "En ns1: named -u bind (si no arranca: named -u bind -g muestra el error)" proceso_en ns1 named

  seccion "2. Respuestas del primario (preguntando desde pc1)"
  prueba "www.$DOMINIO = 192.168.70.20" "Registro A de www" test "$(consulta $p www.$DOMINIO A)" = "192.168.70.20"
  prueba "La respuesta es autoritativa (flag aa)" "ns1 debe ser el primario (type primary) de la zona" autoritativa $p "www.$DOMINIO" A
  prueba "intranet.$DOMINIO es un alias (CNAME) de www" "intranet IN CNAME www" test "$(consulta $p intranet.$DOMINIO CNAME)" = "www.$DOMINIO."
  prueba "El correo del dominio va a correo.$DOMINIO (MX 10)" "¿Has puesto el punto final? Sin él, el nombre se completa con el dominio" test "$(consulta $p $DOMINIO MX)" = "10 correo.$DOMINIO."
  prueba "La zona tiene dos servidores de nombres: ns1 y ns2" "Dos registros NS, y un A para cada uno" dos_ns
  prueba "192.168.70.25 → correo.$DOMINIO (PTR)" "Zona inversa: 25 IN PTR correo.$DOMINIO." test "$(ptr $p 192.168.70.25)" = "correo.$DOMINIO."
  prueba "192.168.70.50 → pc1.$DOMINIO (PTR)" "Zona inversa: 50 IN PTR pc1.$DOMINIO." test "$(ptr $p 192.168.70.50)" = "pc1.$DOMINIO."
  prueba "ftp.$DOMINIO = 192.168.70.21 (el cambio de la tarea 6)" "Añade el registro, sube el serial y recarga: rndc reload" test "$(consulta $p ftp.$DOMINIO A)" = "192.168.70.21"

  seccion "3. Seguridad del primario"
  prueba "ns1 no hace consultas recursivas para nadie (sin flag ra)" "options { recursion no; }; un servidor autoritativo no debe ser un resolvedor abierto" no_recursivo $p
  prueba "ns1 no entrega la zona completa (AXFR) a pc1" "allow-transfer { 192.168.70.11; }; en la zona: solo el secundario puede copiarla" axfr_denegada

  seccion "4. Servidor secundario (ns2)"
  prueba "named está en marcha en ns2" "En ns2: named -u bind" proceso_en ns2 named
  prueba "ns2 responde www.$DOMINIO con autoridad" "ns2 declara la zona como type secondary con primaries { 192.168.70.10; }" autoritativa $s "www.$DOMINIO" A
  prueba "ns2 tiene también la zona inversa" "Declara en ns2 la zona $INVERSA como secundaria" test "$(ptr $s 192.168.70.25)" = "correo.$DOMINIO."
  prueba "ns2 tiene la misma versión de la zona (serial) que ns1" "Si ns2 se ha quedado atrás, ¿subiste el serial en ns1?" mismo_serial
  prueba "ns1 y ns2 dan la misma respuesta para www y ftp" "Un cambio sin subir el serial no llega al secundario" eval 'misma_respuesta www.$DOMINIO && misma_respuesta ftp.$DOMINIO'

  seccion "5. Cliente (pc1)"
  prueba "pc1 resuelve el nombre corto 'www' con su /etc/resolv.conf" "En pc1: nameserver 192.168.70.10, nameserver 192.168.70.11 y search $DOMINIO" \
         test "$(en pc1 dig +time=1 +tries=2 +short +search www 2>/dev/null | grep -v '^;')" = "192.168.70.20"
}

principal "$@"
