package EnchufeIoT {
    part def Rele {
        attribute estado : String;
        doc /* El relé conmuta la carga entre ON y OFF. */
    }

    part def ClienteMQTT {
        attribute temaOrdenPotencia : String = "cmnd/enchufe/POWER";
        attribute temaOrdenTelePeriod : String = "cmnd/enchufe/TelePeriod";
        attribute temaEstadoPotencia : String = "stat/enchufe/POWER";
        attribute temaResultado : String = "stat/enchufe/RESULT";
        attribute temaTelemetria : String = "tele/enchufe/STATE";
        attribute temaLWT : String = "tele/enchufe/LWT";
    }

    part def BrokerMQTT {
        doc /* Rechaza conexiones anónimas y aplica ACL por usuario. */
    }

    part def Enchufe {
        part rele : Rele;
        part clienteMQTT : ClienteMQTT;
    }

    part enchufe : Enchufe;
    part broker : BrokerMQTT;

    requirement def Requisito {
        doc /* Requisito del dispositivo enchufe. */
    }

    requirement <'REQ-001'> req001 : Requisito {
        doc /* ON en cmnd/enchufe/POWER enciende y confirma en stat/enchufe/POWER en menos de 1 s. */
    }
    requirement <'REQ-002'> req002 : Requisito {
        doc /* STATE se publica con el periodo TelePeriod e incluye POWER con valor ON u OFF. */
    }
    requirement <'REQ-003'> req003 : Requisito {
        doc /* El bróker rechaza conexiones de clientes sin autenticación. */
    }
    requirement <'REQ-004'> req004 : Requisito {
        doc /* El enchufe permite actualizar su software de forma segura. */
    }
    requirement <'REQ-005'> req005 : Requisito {
        doc /* OFF en cmnd/enchufe/POWER apaga y confirma OFF en stat/enchufe/POWER. */
    }
    requirement <'REQ-006'> req006 : Requisito {
        doc /* TOGGLE cambia el estado del relé y confirma el estado resultante. */
    }
    requirement <'REQ-007'> req007 : Requisito {
        doc /* Las cargas 1 y 0 equivalen a ON y OFF. */
    }
    requirement <'REQ-008'> req008 : Requisito {
        doc /* Cada orden de potencia publica en RESULT un JSON con POWER igual al estado resultante. */
    }
    requirement <'REQ-009'> req009 : Requisito {
        doc /* Una carga vacía consulta y publica el estado actual sin cambiarlo. */
    }
    requirement <'REQ-010'> req010 : Requisito {
        doc /* Un TelePeriod entero entre 10 y 3600 se adopta y confirma en RESULT. */
    }
    requirement <'REQ-011'> req011 : Requisito {
        doc /* Cada STATE incluye Time ISO 8601, Uptime y UptimeSec. */
    }
    requirement <'REQ-012'> req012 : Requisito {
        doc /* Al conectar, publica Online retenido en tele/enchufe/LWT. */
    }
    requirement <'REQ-013'> req013 : Requisito {
        doc /* Si la conexión se pierde abruptamente, el bróker publica Offline en LWT. */
    }
    requirement <'REQ-014'> req014 : Requisito {
        doc /* stat/enchufe/POWER no se publica como mensaje retenido. */
    }
    requirement <'REQ-015'> req015 : Requisito {
        doc /* Tras un corte de alimentación, recupera el último estado guardado del relé. */
    }
    requirement <'REQ-016'> req016 : Requisito {
        doc /* Cada enchufe tiene una contraseña única o definida por el usuario; no una universal por defecto. */
    }
    requirement <'REQ-017'> req017 : Requisito {
        doc /* Los ataques de fuerza bruta contra la autenticación de red son impracticables. */
    }
    requirement <'REQ-018'> req018 : Requisito {
        doc /* Otros clientes no pueden publicar en stat/enchufe/# ni tele/enchufe/#. */
    }
    requirement <'REQ-019'> req019 : Requisito {
        doc /* Las comunicaciones se cifran con criptografía de buenas prácticas. */
    }
    requirement <'REQ-020'> req020 : Requisito {
        doc /* Solo clientes autenticados pueden cambiar la configuración. */
    }
    requirement <'REQ-021'> req021 : Requisito {
        doc /* Las interfaces de red y lógicas no utilizadas están deshabilitadas. */
    }

    verification def VerificarREQ001 {
        subject dispositivo : Enchufe;
        verify req001;
        objective { doc /* Publicar ON y medir el tiempo hasta la confirmación de estado. */ }
    }
    verification def VerificarREQ002 {
        subject dispositivo : Enchufe;
        verify req002;
        objective { doc /* Configurar TelePeriod y comprobar intervalo y campo POWER de STATE. */ }
    }
    verification def VerificarREQ003 {
        subject dispositivo : Enchufe;
        verify req003;
        objective { doc /* Intentar conectar al bróker sin credenciales y comprobar rechazo. */ }
    }
    verification def VerificarREQ005 {
        subject dispositivo : Enchufe;
        verify req005;
        objective { doc /* Publicar OFF y comprobar la confirmación de estado. */ }
    }
    verification def VerificarREQ006 {
        subject dispositivo : Enchufe;
        verify req006;
        objective { doc /* Consultar el estado, publicar TOGGLE y comprobar el estado contrario. */ }
    }
    verification def VerificarREQ007 {
        subject dispositivo : Enchufe;
        verify req007;
        objective { doc /* Comprobar que 1 enciende y 0 apaga. */ }
    }
    verification def VerificarREQ008 {
        subject dispositivo : Enchufe;
        verify req008;
        objective { doc /* Comprobar el JSON RESULT después de órdenes de potencia. */ }
    }
    verification def VerificarREQ009 {
        subject dispositivo : Enchufe;
        verify req009;
        objective { doc /* Establecer un estado conocido y consultar con carga vacía. */ }
    }
    verification def VerificarREQ010 {
        subject dispositivo : Enchufe;
        verify req010;
        objective { doc /* Establecer un periodo válido y comprobar la confirmación RESULT. */ }
    }
    verification def VerificarREQ011 {
        subject dispositivo : Enchufe;
        verify req011;
        objective { doc /* Validar los campos y formatos de un mensaje STATE. */ }
    }
    verification def VerificarREQ012 {
        subject dispositivo : Enchufe;
        verify req012;
        objective { doc /* Suscribirse a LWT y comprobar el mensaje retenido Online. */ }
    }
    verification def VerificarREQ013 {
        subject dispositivo : Enchufe;
        verify req013;
        objective { doc /* Provocar una desconexión abrupta con el control del banco y observar Offline. */ }
    }
    verification def VerificarREQ014 {
        subject dispositivo : Enchufe;
        verify req014;
        objective { doc /* Suscribirse a POWER y comprobar que no se entrega un estado retenido. */ }
    }
    verification def VerificarREQ018 {
        subject dispositivo : Enchufe;
        verify req018;
        objective { doc /* Intentar publicar en temas de estado y telemetría con el usuario de pruebas. */ }
    }
    verification def VerificarREQ020 {
        subject dispositivo : Enchufe;
        verify req020;
        objective { doc /* Comprobar rechazo sin credenciales y cambio de configuración autenticado. */ }
    }
}
