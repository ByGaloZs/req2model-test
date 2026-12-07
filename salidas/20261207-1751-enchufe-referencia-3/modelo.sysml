package ModeloEnchufe {

    part def Rele {
        attribute estado : String;
    }

    part def ClienteMQTT {
        attribute temaDispositivo : String = "enchufe";
    }

    part def Enchufe {
        part rele : Rele;
        part clienteMQTT : ClienteMQTT;
    }

    part def BrokerMQTT {
        attribute permiteConexionesAnonimas : Boolean;
        attribute aplicaACL : Boolean;
    }

    requirement def REQ_001 {
        doc /* El enchufe debe encenderse al recibir ON en cmnd/enchufe/POWER y confirmar ON en stat/enchufe/POWER en menos de 1 segundo. */
        subject sut : Enchufe;
    }

    requirement def REQ_002 {
        doc /* El enchufe publica telemetría periódica en tele/enchufe/STATE, según TelePeriod, con POWER igual a ON u OFF. */
        subject sut : Enchufe;
    }

    requirement def REQ_003 {
        doc /* El bróker rechaza conexiones de clientes no autenticados. */
        subject broker : BrokerMQTT;
    }

    requirement def REQ_004 {
        doc /* El enchufe permite actualizar su software de forma segura. */
        subject sut : Enchufe;
    }

    requirement def REQ_005 {
        doc /* El enchufe se apaga con OFF y confirma OFF en stat/enchufe/POWER. */
        subject sut : Enchufe;
    }

    requirement def REQ_006 {
        doc /* TOGGLE cambia el relé al estado contrario y confirma el nuevo estado. */
        subject sut : Enchufe;
    }

    requirement def REQ_007 {
        doc /* Las cargas 1 y 0 se aceptan como equivalentes a ON y OFF. */
        subject sut : Enchufe;
    }

    requirement def REQ_008 {
        doc /* Cada orden de potencia produce en stat/enchufe/RESULT un JSON con POWER igual al estado resultante. */
        subject sut : Enchufe;
    }

    requirement def REQ_009 {
        doc /* Una carga vacía en cmnd/enchufe/POWER publica el estado actual sin cambiarlo. */
        subject sut : Enchufe;
    }

    requirement def REQ_010 {
        doc /* Un TelePeriod entero entre 10 y 3600 se adopta en segundos y se confirma en stat/enchufe/RESULT. */
        subject sut : Enchufe;
    }

    requirement def REQ_011 {
        doc /* Cada telemetría STATE incluye Time ISO 8601, Uptime y UptimeSec. */
        subject sut : Enchufe;
    }

    requirement def REQ_012 {
        doc /* Al conectarse, el enchufe publica Online retenido en tele/enchufe/LWT. */
        subject sut : Enchufe;
    }

    requirement def REQ_013 {
        doc /* Ante una desconexión no ordenada, el bróker publica Offline en tele/enchufe/LWT. */
        subject sut : Enchufe;
    }

    requirement def REQ_014 {
        doc /* El estado de potencia en stat/enchufe/POWER no se publica como retenido. */
        subject sut : Enchufe;
    }

    requirement def REQ_015 {
        doc /* Tras un corte de alimentación, el enchufe recupera el último estado guardado del relé. */
        subject sut : Enchufe;
    }

    requirement def REQ_016 {
        doc /* Cada enchufe tiene una contraseña única o definida por el usuario, no una contraseña común por defecto. */
        subject sut : Enchufe;
    }

    requirement def REQ_017 {
        doc /* Los ataques de fuerza bruta contra la autenticación de red son impracticables. */
        subject sut : Enchufe;
    }

    requirement def REQ_018 {
        doc /* Ningún cliente distinto del enchufe puede publicar en stat/enchufe/# ni tele/enchufe/#. */
        subject broker : BrokerMQTT;
    }

    requirement def REQ_019 {
        doc /* El enchufe cifra sus comunicaciones con criptografía de buenas prácticas. */
        subject sut : Enchufe;
    }

    requirement def REQ_020 {
        doc /* Solo clientes autenticados pueden cambiar la configuración del enchufe. */
        subject broker : BrokerMQTT;
    }

    requirement def REQ_021 {
        doc /* Las interfaces de red y lógicas que el enchufe no usa están deshabilitadas. */
        subject sut : Enchufe;
    }

    verification def Verifica_REQ_001 {
        subject sut : Enchufe;
        verify req : REQ_001;
    }

    verification def Verifica_REQ_002 {
        subject sut : Enchufe;
        verify req : REQ_002;
    }

    verification def Verifica_REQ_003 {
        subject broker : BrokerMQTT;
        verify req : REQ_003;
    }

    verification def Verifica_REQ_005 {
        subject sut : Enchufe;
        verify req : REQ_005;
    }

    verification def Verifica_REQ_006 {
        subject sut : Enchufe;
        verify req : REQ_006;
    }

    verification def Verifica_REQ_007 {
        subject sut : Enchufe;
        verify req : REQ_007;
    }

    verification def Verifica_REQ_008 {
        subject sut : Enchufe;
        verify req : REQ_008;
    }

    verification def Verifica_REQ_009 {
        subject sut : Enchufe;
        verify req : REQ_009;
    }

    verification def Verifica_REQ_010 {
        subject sut : Enchufe;
        verify req : REQ_010;
    }

    verification def Verifica_REQ_011 {
        subject sut : Enchufe;
        verify req : REQ_011;
    }

    verification def Verifica_REQ_012 {
        subject sut : Enchufe;
        verify req : REQ_012;
    }

    verification def Verifica_REQ_013 {
        subject sut : Enchufe;
        verify req : REQ_013;
    }

    verification def Verifica_REQ_014 {
        subject sut : Enchufe;
        verify req : REQ_014;
    }

    verification def Verifica_REQ_018 {
        subject broker : BrokerMQTT;
        verify req : REQ_018;
    }

    verification def Verifica_REQ_020 {
        subject broker : BrokerMQTT;
        verify req : REQ_020;
    }
}
