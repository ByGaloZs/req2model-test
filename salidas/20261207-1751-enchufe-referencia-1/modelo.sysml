package EnchufeInteligente {
    part def Rele;
    part def ClienteMQTT;
    part def BrokerMQTT;

    part def EnchufeInteligente {
        part rele : Rele;
        part clienteMQTT : ClienteMQTT;
    }

    requirement def <'REQ-001'> EncenderPorMQTT {
        doc /* ON en cmnd/enchufe/POWER enciende el relé y confirma ON en stat/enchufe/POWER en menos de 1 s. */
    }

    requirement def <'REQ-002'> TelemetriaPeriodica {
        doc /* Publica tele/enchufe/STATE con el periodo TelePeriod e incluye POWER con valor ON u OFF. */
    }

    requirement def <'REQ-003'> RechazarClientesAnonimos {
        doc /* El bróker rechaza conexiones de clientes sin autenticación. */
    }

    requirement def <'REQ-004'> ActualizacionSegura {
        doc /* El software del enchufe se puede actualizar de forma segura. */
    }

    requirement def <'REQ-005'> ApagarPorMQTT {
        doc /* OFF en cmnd/enchufe/POWER apaga el relé y confirma OFF en stat/enchufe/POWER. */
    }

    requirement def <'REQ-006'> AlternarPorMQTT {
        doc /* TOGGLE cambia el relé al estado contrario y confirma el estado resultante. */
    }

    requirement def <'REQ-007'> AceptarValoresNumericos {
        doc /* Acepta 1 y 0 como equivalentes a ON y OFF. */
    }

    requirement def <'REQ-008'> PublicarResultadoDePotencia {
        doc /* Tras una orden de potencia, publica en stat/enchufe/RESULT un JSON con POWER igual al estado resultante. */
    }

    requirement def <'REQ-009'> ConsultarEstado {
        doc /* Una carga vacía en cmnd/enchufe/POWER publica el estado actual sin cambiarlo. */
    }

    requirement def <'REQ-010'> ConfigurarTelePeriod {
        doc /* Acepta un entero entre 10 y 3600 y confirma el valor en stat/enchufe/RESULT. */
    }

    requirement def <'REQ-011'> CamposDeTiempoEnTelemetria {
        doc /* Cada mensaje STATE incluye Time en ISO 8601, Uptime y UptimeSec. */
    }

    requirement def <'REQ-012'> LWTOnlineRetenido {
        doc /* Al conectarse, publica Online retenido en tele/enchufe/LWT. */
    }

    requirement def <'REQ-013'> LWTOffline {
        doc /* Si pierde la conexión sin DISCONNECT, el bróker publica Offline en tele/enchufe/LWT. */
    }

    requirement def <'REQ-014'> PotenciaNoRetenida {
        doc /* stat/enchufe/POWER no se publica como mensaje retenido. */
    }

    requirement def <'REQ-015'> RecuperarEstadoTrasCorte {
        doc /* Tras un corte de alimentación, recupera el último estado guardado del relé. */
    }

    requirement def <'REQ-016'> SinContrasenaUniversal {
        doc /* Cada enchufe tiene una contraseña única o definida por el usuario, no una contraseña común por defecto. */
    }

    requirement def <'REQ-017'> MitigarFuerzaBruta {
        doc /* Hace impracticables los ataques de fuerza bruta contra la autenticación de red. */
    }

    requirement def <'REQ-018'> ACLDeTemasDeSalida {
        doc /* Ningún cliente distinto del enchufe puede publicar en stat/enchufe/# ni tele/enchufe/#. */
    }

    requirement def <'REQ-019'> ComunicacionesCifradas {
        doc /* Cifra las comunicaciones con criptografía de buenas prácticas. */
    }

    requirement def <'REQ-020'> ConfiguracionAutenticada {
        doc /* Solo clientes autenticados pueden cambiar la configuración del enchufe. */
    }

    requirement def <'REQ-021'> MinimizarInterfaces {
        doc /* Mantiene deshabilitadas las interfaces de red y lógicas que no utiliza. */
    }

    verification def <'VER-001'> VerificarEncendido {
        subject sut : EnchufeInteligente;
        objective { verify requirement EncenderPorMQTT; }
    }

    verification def <'VER-002'> VerificarTelemetriaPeriodica {
        subject sut : EnchufeInteligente;
        objective { verify requirement TelemetriaPeriodica; }
    }

    verification def <'VER-003'> VerificarRechazoAnonimo {
        subject sut : EnchufeInteligente;
        objective { verify requirement RechazarClientesAnonimos; }
    }

    verification def <'VER-005'> VerificarApagado {
        subject sut : EnchufeInteligente;
        objective { verify requirement ApagarPorMQTT; }
    }

    verification def <'VER-006'> VerificarToggle {
        subject sut : EnchufeInteligente;
        objective { verify requirement AlternarPorMQTT; }
    }

    verification def <'VER-007'> VerificarValoresNumericos {
        subject sut : EnchufeInteligente;
        objective { verify requirement AceptarValoresNumericos; }
    }

    verification def <'VER-008'> VerificarResultadoPotencia {
        subject sut : EnchufeInteligente;
        objective { verify requirement PublicarResultadoDePotencia; }
    }

    verification def <'VER-009'> VerificarConsulta {
        subject sut : EnchufeInteligente;
        objective { verify requirement ConsultarEstado; }
    }

    verification def <'VER-010'> VerificarTelePeriod {
        subject sut : EnchufeInteligente;
        objective { verify requirement ConfigurarTelePeriod; }
    }

    verification def <'VER-011'> VerificarCamposDeTiempo {
        subject sut : EnchufeInteligente;
        objective { verify requirement CamposDeTiempoEnTelemetria; }
    }

    verification def <'VER-012'> VerificarLWTOnline {
        subject sut : EnchufeInteligente;
        objective { verify requirement LWTOnlineRetenido; }
    }

    verification def <'VER-013'> VerificarLWTOffline {
        subject sut : EnchufeInteligente;
        objective { verify requirement LWTOffline; }
    }

    verification def <'VER-014'> VerificarPotenciaNoRetenida {
        subject sut : EnchufeInteligente;
        objective { verify requirement PotenciaNoRetenida; }
    }

    verification def <'VER-018'> VerificarACL {
        subject sut : EnchufeInteligente;
        objective { verify requirement ACLDeTemasDeSalida; }
    }

    verification def <'VER-020'> VerificarAccesoAutenticado {
        subject sut : EnchufeInteligente;
        objective { verify requirement ConfiguracionAutenticada; }
    }
}
