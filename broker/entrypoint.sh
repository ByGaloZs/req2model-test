#!/bin/sh
# Genera el archivo de contraseñas y la ACL a partir de las variables de entorno
# y arranca Mosquitto. Nada de esto se guarda en el repositorio.
set -eu

: "${MQTT_USUARIO:?Falta MQTT_USUARIO}"
: "${MQTT_CONTRASENA:?Falta MQTT_CONTRASENA}"
: "${MQTT_ENCHUFE_CONTRASENA:?Falta MQTT_ENCHUFE_CONTRASENA}"
: "${MQTT_PRUEBAS_CONTRASENA:?Falta MQTT_PRUEBAS_CONTRASENA}"
: "${MQTT_CERRADURA_CONTRASENA:?Falta MQTT_CERRADURA_CONTRASENA}"

dir=/mosquitto/generado
mkdir -p "$dir"

rm -f "$dir/passwd"
touch "$dir/passwd"
chmod 0600 "$dir/passwd"
mosquitto_passwd -b "$dir/passwd" "$MQTT_USUARIO" "$MQTT_CONTRASENA"
# Usuarios del contrato del enchufe: el dispositivo simulado y las pruebas generadas.
mosquitto_passwd -b "$dir/passwd" enchufe "$MQTT_ENCHUFE_CONTRASENA"
mosquitto_passwd -b "$dir/passwd" pruebas "$MQTT_PRUEBAS_CONTRASENA"
# Cerradura simulada (cambio cerradura-evaluacion), solo para la evaluación de generalización.
mosquitto_passwd -b "$dir/passwd" cerradura "$MQTT_CERRADURA_CONTRASENA"

sed "s/\${MQTT_USUARIO}/$MQTT_USUARIO/g" /mosquitto/config/acl.plantilla > "$dir/acl"
chmod 0600 "$dir/acl"

chown -R mosquitto:mosquitto "$dir"
exec /usr/sbin/mosquitto -c /mosquitto/config/mosquitto.conf
