package EnchufeMQTT {
    part def Rele {
        attribute estado : String;
    }

    part def ClienteMQTT {
        attribute temaDispositivo : String;
    }

    part def Enchufe {
        part rele : Rele;
        part clienteMQTT : ClienteMQTT;
    }

    part enchufe : Enchufe;

    requirement def REQ_001 {
        doc /* Al recibir ON en cmnd/enchufe/POWER, encender y confirmar en stat/enchufe/POWER en menos de 1 s. */
    }
    requirement def REQ_002 {
        doc /* Publicar telemetría periódica en tele/enchufe/STATE según TelePeriod, con POWER ON u OFF. */
    }
    requirement def REQ_003 {
        doc /* El bróker debe rechazar conexiones de clientes sin autenticación. */
    }
    requirement def REQ_004 {
        doc /* El software del enchufe debe poder actualizarse de forma segura. */
    }
    requirement def REQ_005 {
        doc /* Al recibir OFF en cmnd/enchufe/POWER, apagar y confirmar OFF en stat/enchufe/POWER. */
    }
    requirement def REQ_006 {
        doc /* TOGGLE debe invertir el estado y confirmar el nuevo estado en stat/enchufe/POWER. */
    }
    requirement def REQ_007 {
        doc /* Aceptar 1 y 0 en cmnd/enchufe/POWER como equivalentes a ON y OFF. */
    }
    requirement def REQ_008 {
        doc /* Tras cada orden de potencia, publicar en stat/enchufe/RESULT un JSON con POWER igual al estado resultante. */
    }
    requirement def REQ_009 {
        doc /* Una carga vacía en cmnd/enchufe/POWER debe informar el estado actual sin cambiarlo. */
    }
    requirement def REQ_010 {
        doc /* Aceptar TelePeriod entero entre 10 y 3600 y confirmarlo en stat/enchufe/RESULT. */
    }
    requirement def REQ_011 {
        doc /* Cada telemetría STATE debe incluir Time ISO 8601, Uptime y UptimeSec. */
    }
    requirement def REQ_012 {
        doc /* Al conectarse, publicar Online retenido en tele/enchufe/LWT. */
    }
    requirement def REQ_013 {
        doc /* Si se pierde la conexión sin DISCONNECT, publicar Offline en tele/enchufe/LWT. */
    }
    requirement def REQ_014 {
        doc /* No publicar stat/enchufe/POWER como mensaje retenido. */
    }
    requirement def REQ_015 {
        doc /* Tras un corte de alimentación, recuperar el último estado guardado del relé. */
    }
    requirement def REQ_016 {
        doc /* Cada enchufe debe tener contraseña única o definida por el usuario, no una contraseña por defecto común. */
    }
    requirement def REQ_017 {
        doc /* Hacer impracticables los ataques de fuerza bruta de autenticación a través de la red. */
    }
    requirement def REQ_018 {
        doc /* Ningún cliente distinto del enchufe debe poder publicar en stat/enchufe/... ni tele/enchufe/.... */
    }
    requirement def REQ_019 {
        doc /* Cifrar las comunicaciones con criptografía de buenas prácticas. */
    }
    requirement def REQ_020 {
        doc /* Solo clientes autenticados pueden cambiar la configuración del enchufe. */
    }
    requirement def REQ_021 {
        doc /* Deshabilitar las interfaces de red y lógicas que no se usan. */
    }

    verification def V_REQ_001 {
        subject sut : Enchufe;
        verify req : REQ_001;
    }
    verification def V_REQ_002 {
        subject sut : Enchufe;
        verify req : REQ_002;
    }
    verification def V_REQ_003 {
        subject sut : Enchufe;
        verify req : REQ_003;
    }
    verification def V_REQ_005 {
        subject sut : Enchufe;
        verify req : REQ_005;
    }
    verification def V_REQ_006 {
        subject sut : Enchufe;
        verify req : REQ_006;
    }
    verification def V_REQ_007 {
        subject sut : Enchufe;
        verify req : REQ_007;
    }
    verification def V_REQ_008 {
        subject sut : Enchufe;
        verify req : REQ_008;
    }
    verification def V_REQ_009 {
        subject sut : Enchufe;
        verify req : REQ_009;
    }
    verification def V_REQ_010 {
        subject sut : Enchufe;
        verify req : REQ_010;
    }
    verification def V_REQ_011 {
        subject sut : Enchufe;
        verify req : REQ_011;
    }
    verification def V_REQ_012 {
        subject sut : Enchufe;
        verify req : REQ_012;
    }
    verification def V_REQ_013 {
        subject sut : Enchufe;
        verify req : REQ_013;
    }
    verification def V_REQ_014 {
        subject sut : Enchufe;
        verify req : REQ_014;
    }
    verification def V_REQ_018 {
        subject sut : Enchufe;
        verify req : REQ_018;
    }
}
