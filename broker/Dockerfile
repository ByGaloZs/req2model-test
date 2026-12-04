FROM eclipse-mosquitto:2.0.23

COPY mosquitto.conf acl.plantilla /mosquitto/config/
COPY --chmod=0755 entrypoint.sh /entrypoint.sh

EXPOSE 1883

# Sano cuando acepta una publicación autenticada en un tema permitido por la ACL.
HEALTHCHECK --interval=5s --timeout=3s --start-period=5s --retries=10 \
    CMD ["sh", "-c", "mosquitto_pub -h 127.0.0.1 -p 1883 -u \"$MQTT_USUARIO\" -P \"$MQTT_CONTRASENA\" -t req2model/salud -m ok -q 1"]

ENTRYPOINT ["/entrypoint.sh"]
