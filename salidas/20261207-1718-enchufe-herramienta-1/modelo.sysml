package Enchufe {
    part def Enchufe {
        doc /* Enchufe inteligente */
        part rele : Rele;
        part cliente_mqtt : ClienteMqtt;
        part broker : Broker;
        part firmware : Firmware;
        part interfaces_red : InterfacesRed;
    }
    part def Rele {
        doc /* Conmuta la carga entre encendido y apagado. */
    }
    part def ClienteMqtt {
        doc /* Recibe órdenes y publica estado, telemetría y LWT. */
    }
    part def Broker {
        doc /* Autentica clientes y aplica ACL. */
    }
    part def Firmware {
        doc /* Software ejecutado por el enchufe. */
    }
    part def InterfacesRed {
        doc /* Interfaces de comunicación del dispositivo. */
    }

    requirement def REQ_001 {
        doc /* El enchufe debe encenderse al recibir la orden ON en cmnd/enchufe/POWER y confirmar su estado en stat/enchufe/POWER en menos de 1 segundo. */
    }
    requirement def REQ_002 {
        doc /* El enchufe debe publicar su telemetría en tele/enchufe/STATE con el periodo configurado por TelePeriod, incluyendo el campo POWER con valor ON u OFF. */
    }
    requirement def REQ_003 {
        doc /* El bróker del enchufe debe rechazar las conexiones de clientes que no se autentiquen. */
    }
    requirement def REQ_004 {
        doc /* El enchufe debe permitir actualizar su software de forma segura. */
    }
    requirement def REQ_005 {
        doc /* El enchufe debe apagarse al recibir la orden OFF en cmnd/enchufe/POWER y confirmar el estado OFF en stat/enchufe/POWER. */
    }
    requirement def REQ_006 {
        doc /* Al recibir la orden TOGGLE en cmnd/enchufe/POWER, el enchufe debe pasar al estado contrario al que tenía y confirmar el nuevo estado en stat/enchufe/POWER. */
    }
    requirement def REQ_007 {
        doc /* El enchufe debe aceptar las cargas 1 y 0 en cmnd/enchufe/POWER como equivalentes a ON y OFF. */
    }
    requirement def REQ_008 {
        doc /* Tras cada orden de potencia, el enchufe debe publicar en stat/enchufe/RESULT un JSON cuyo campo POWER contiene el estado resultante. */
    }
    requirement def REQ_009 {
        doc /* Cuando recibe una carga vacía en cmnd/enchufe/POWER, el enchufe debe publicar su estado actual en stat/enchufe/POWER sin cambiarlo. */
    }
    requirement def REQ_010 {
        doc /* Al recibir en cmnd/enchufe/TelePeriod un entero entre 10 y 3600, el enchufe debe adoptarlo como periodo de telemetría en segundos y confirmarlo en stat/enchufe/RESULT con el campo TelePeriod. */
    }
    requirement def REQ_011 {
        doc /* Cada mensaje de telemetría en tele/enchufe/STATE debe incluir la hora (Time, en ISO 8601) y el tiempo que lleva en marcha (Uptime y UptimeSec). */
    }
    requirement def REQ_012 {
        doc /* Al conectarse al bróker, el enchufe debe publicar Online, retenido, en tele/enchufe/LWT. */
    }
    requirement def REQ_013 {
        doc /* Si el enchufe pierde la conexión con el bróker sin desconectarse de forma ordenada, en tele/enchufe/LWT debe publicarse Offline. */
    }
    requirement def REQ_014 {
        doc /* El enchufe no debe publicar su estado de potencia en stat/enchufe/POWER como mensaje retenido. */
    }
    requirement def REQ_015 {
        doc /* Tras un corte de alimentación, el enchufe debe recuperar el último estado guardado del relé. */
    }
    requirement def REQ_016 {
        doc /* Cada enchufe debe tener una contraseña única o definida por el usuario, y no una contraseña por defecto común a todos los dispositivos. */
    }
    requirement def REQ_017 {
        doc /* El enchufe debe hacer impracticables los ataques de fuerza bruta contra su autenticación a través de la red. */
    }
    requirement def REQ_018 {
        doc /* Ningún cliente distinto del propio enchufe debe poder publicar en sus temas de estado (stat/enchufe/...) ni de telemetría (tele/enchufe/...). */
    }
    requirement def REQ_019 {
        doc /* El enchufe debe cifrar sus comunicaciones con criptografía de buenas prácticas. */
    }
    requirement def REQ_020 {
        doc /* Los cambios de configuración del enchufe, como el periodo de telemetría, solo deben poder hacerlos clientes autenticados. */
    }
    requirement def REQ_021 {
        doc /* El enchufe debe tener deshabilitadas las interfaces de red y lógicas que no usa. */
    }

    verification def VER_001 {
        subject enchufe : Enchufe;
        objective { verify requirement REQ_001; }
    }
    verification def VER_002 {
        subject enchufe : Enchufe;
        objective { verify requirement REQ_002; }
    }
    verification def VER_003 {
        subject enchufe : Enchufe;
        objective { verify requirement REQ_003; }
    }
    verification def VER_005 {
        subject enchufe : Enchufe;
        objective { verify requirement REQ_005; }
    }
    verification def VER_006a {
        subject enchufe : Enchufe;
        objective { verify requirement REQ_006; }
    }
    verification def VER_006b {
        subject enchufe : Enchufe;
        objective { verify requirement REQ_006; }
    }
    verification def VER_007a {
        subject enchufe : Enchufe;
        objective { verify requirement REQ_007; }
    }
    verification def VER_007b {
        subject enchufe : Enchufe;
        objective { verify requirement REQ_007; }
    }
    verification def VER_008 {
        subject enchufe : Enchufe;
        objective { verify requirement REQ_008; }
    }
    verification def VER_009 {
        subject enchufe : Enchufe;
        objective { verify requirement REQ_009; }
    }
    verification def VER_010 {
        subject enchufe : Enchufe;
        objective { verify requirement REQ_010; }
    }
    verification def VER_011 {
        subject enchufe : Enchufe;
        objective { verify requirement REQ_011; }
    }
    verification def VER_013 {
        subject enchufe : Enchufe;
        objective { verify requirement REQ_013; }
    }
    verification def VER_018 {
        subject enchufe : Enchufe;
        objective { verify requirement REQ_018; }
    }
    verification def VER_020 {
        subject enchufe : Enchufe;
        objective { verify requirement REQ_020; }
    }
}
