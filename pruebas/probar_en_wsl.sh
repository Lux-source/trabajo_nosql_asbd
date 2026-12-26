#!/usr/bin/env bash
# Levanta MongoDB con Docker dentro de WSL y ejecuta las pruebas.
#   bash pruebas/probar_en_wsl.sh
# No instala nada con sudo: si falta algo, dice qué comando hay que ejecutar.
set -u
cd "$(dirname "$0")/.."
LOG="pruebas/entorno_wsl.txt"
VENV="${VENV_SENDEROS:-$HOME/.venvs/senderos}"
: > "$LOG"
di()   { echo "$@" | tee -a "$LOG"; }
para() { di "PARADO: $1"; shift; for l in "$@"; do di "   $l"; done; exit 1; }

di "== 1. Sistema"
di "$(. /etc/os-release && echo "$PRETTY_NAME") · núcleo $(uname -r)"
command -v python3 >/dev/null || para "falta python3" "sudo apt update && sudo apt install -y python3 python3-venv python3-pip"
di "Python $(python3 -c 'import platform; print(platform.python_version())')"
python3 -c 'import sys; sys.exit(sys.version_info < (3, 10))' || para "hace falta Python 3.10 o superior (Ubuntu 20.04 trae 3.8)" \
  "Abre la otra distribución, Ubuntu, en lugar de Ubuntu 20.04.6 LTS." "Las que tienes se ven en PowerShell con: wsl -l -v"

di "== 2. Docker"
INSTALAR=("sudo apt update && sudo apt install -y docker.io docker-compose-v2" "sudo usermod -aG docker \$USER"
  "sudo service docker start" "Cierra la terminal, ábrela de nuevo y repite este script.")
CERRAR=("Cierra Docker Desktop: clic derecho en su icono de la barra de tareas, Quit Docker Desktop."
  "En PowerShell: wsl --shutdown" "Abre Ubuntu de nuevo y repite este script.")
responde() { timeout -k 3 20 "$@" info >/dev/null 2>&1; }   # nunca espera más de 20 segundos

command -v docker >/dev/null || para "no hay Docker en esta distribución" "${INSTALAR[@]}"
RUTA="$(readlink -f "$(command -v docker)")"
SOCKET="$(readlink -f /var/run/docker.sock 2>/dev/null)"
PROPIO="no"; command -v dockerd >/dev/null && PROPIO="sí"
[ "$PROPIO" = "sí" ] && export DOCKER_CONTEXT=default   # usa el motor de WSL, no el contexto de Docker Desktop
di "Comando: $RUTA"
di "Socket: ${SOCKET:-no existe} · motor propio en WSL: $PROPIO"

DOCKER="docker"
di "Compruebo si Docker responde (20 segundos como mucho)..."
if ! responde docker; then
  if [ "$PROPIO" = "no" ]; then
    para "WSL no tiene Docker propio y el de Docker Desktop no responde" "${CERRAR[@]:0:1}" "${INSTALAR[@]}"
  fi
  case "$SOCKET" in
    */docker-desktop/*) para "WSL tiene Docker propio, pero Docker Desktop ocupa su conexión y no responde" "${CERRAR[@]}" ;;
  esac
  di "No responde. Arranco el servicio (puede pedir tu contraseña de Ubuntu)."
  sudo -v || para "hace falta sudo para arrancar Docker" "sudo service docker start"
  sudo timeout -k 3 40 service docker start >>"$LOG" 2>&1
  sleep 3
  if ! responde docker; then
    if responde sudo docker; then
      DOCKER="sudo docker"
      di "Funciona solo con sudo. Para evitarlo: sudo usermod -aG docker \$USER y reabrir la terminal."
    else
      sudo timeout 10 journalctl -u docker -n 15 --no-pager >>"$LOG" 2>&1
      para "el Docker de WSL no arranca. El motivo suele estar al final de $LOG" "${CERRAR[@]}"
    fi
  fi
fi
di "Motor: $(timeout 20 $DOCKER info --format '{{.OperatingSystem}} · {{.ServerVersion}}' 2>/dev/null)"
$DOCKER compose version >/dev/null 2>&1 || para "falta Docker Compose v2" "sudo apt update && sudo apt install -y docker-compose-v2"
di "$($DOCKER compose version)"

di "== 3. MongoDB"
if ! $DOCKER image inspect mongo:7.0 >/dev/null 2>&1; then
  di "Descargo la imagen mongo:7.0. Verás el avance, puede tardar varios minutos."
  $DOCKER pull mongo:7.0 || para "no se puede descargar mongo:7.0" "Mira el mensaje de arriba y la conexión a internet." \
    "Si habla de docker-credential-desktop: quita la línea credsStore de ~/.docker/config.json"
fi
$DOCKER compose up -d --wait --wait-timeout 120 2>&1 | tee -a "$LOG"
[ "${PIPESTATUS[0]}" -eq 0 ] || para "el contenedor no llega a estar healthy" "$DOCKER compose logs --tail 30 mongodb" \
  "Si dice que el puerto 27017 está ocupado, hay otro MongoDB arrancado en Windows o en WSL."

di "== 4. Dependencias de Python en $VENV"
if ! "$VENV/bin/python" -m pip --version >/dev/null 2>&1; then   # no existe o se quedó a medias
  python3 -m venv --clear "$VENV" >>"$LOG" 2>&1 || para "no se puede crear el entorno virtual" \
    "sudo apt update && sudo apt install -y python3-venv" "Y repite este script."
fi
di "Instalo pymongo, Faker y Jupyter. La primera vez tarda uno o dos minutos sin mostrar nada."
"$VENV/bin/python" -m pip install -q -r requirements.txt 2>&1 | tee -a "$LOG"
[ "${PIPESTATUS[0]}" -eq 0 ] || para "falla la instalación de dependencias" "Mira el mensaje de pip de arriba."

di "== 5. Pruebas"
"$VENV/bin/python" pruebas/pruebas.py | sed '/^========== Salida/,$d' | tee -a "$LOG"
CODIGO=${PIPESTATUS[0]}
di "Detalle en pruebas/resultado_pruebas.txt"
di ""
di "Para abrir el notebook:  $VENV/bin/jupyter notebook --no-browser senderos_mongodb.ipynb"
di "Para parar MongoDB:      $DOCKER compose down      (con -v borra también los datos)"
exit "$CODIGO"
