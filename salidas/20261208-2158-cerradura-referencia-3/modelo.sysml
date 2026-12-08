package ModeloCerradura {

    part def Cerrojo {
        attribute estado : String;
        attribute tiempoMovimientoAproximado : Real;
    }

    part def ClienteMQTT {
        attribute brokerAutenticaClientes : Boolean;
        attribute aplicaACL : Boolean;
    }

    part def Cerradura {
        part cerrojo : Cerrojo;
        part clienteMQTT : ClienteMQTT;
    }

    requirement def <'REQ-001'> Req001 {
        doc /* LOCK con código correcto produce LOCKED en cerradura/state en menos de 3 s. */
    }
    requirement def <'REQ-002'> Req002 {
        doc /* UNLOCK con código correcto produce UNLOCKED en cerradura/state en menos de 3 s. */
    }
    requirement def <'REQ-003'> Req003 {
        doc /* Se publica LOCKING o UNLOCKING antes del estado final correspondiente. */
    }
    requirement def <'REQ-004'> Req004 {
        doc /* El estado en cerradura/state se publica retenido. */
    }
    requirement def <'REQ-005'> Req005 {
        doc /* Al conectarse, se publica online retenido en cerradura/availability. */
    }
    requirement def <'REQ-006'> Req006 {
        doc /* Una pérdida no ordenada de conexión causa la publicación de offline. */
    }
    requirement def <'REQ-007'> Req007 {
        doc /* Se ignoran acciones distintas de LOCK y UNLOCK, sin cambiar ni publicar estado. */
    }
    requirement def <'REQ-008'> Req008 {
        doc /* Se ignoran órdenes sin código o con código incorrecto, sin cambiar ni publicar estado. */
    }
    requirement def <'REQ-009'> Req009 {
        doc /* El bróker rechaza conexiones de clientes sin autenticación. */
    }
    requirement def <'REQ-010'> Req010 {
        doc /* Ningún cliente distinto de cerradura puede publicar en state o availability. */
    }
    requirement def <'REQ-011'> Req011 {
        doc /* Los ataques de fuerza bruta contra el código son impracticables. */
    }

    part cerradura : Cerradura;

    verification def VerificaREQ001 {
        subject sut : Cerradura;
        objective {
            doc /* Publicar LOCK válido y medir que LOCKED llega antes de 3 s. */
        }
    }
    verification def VerificaREQ002 {
        subject sut : Cerradura;
        objective {
            doc /* Publicar UNLOCK válido y medir que UNLOCKED llega antes de 3 s. */
        }
    }
    verification def VerificaREQ003 {
        subject sut : Cerradura;
        objective {
            doc /* Comprobar el orden del estado intermedio y el estado final en ambos movimientos. */
        }
    }
    verification def VerificaREQ004 {
        subject sut : Cerradura;
        objective {
            doc /* Suscribirse después de la publicación y comprobar la entrega retenida del último estado. */
        }
    }
    verification def VerificaREQ005 {
        subject sut : Cerradura;
        objective {
            doc /* Suscribirse a availability y comprobar que online llega como mensaje retenido. */
        }
    }
    verification def VerificaREQ006 {
        subject sut : Cerradura;
        objective {
            doc /* Activar la desconexión no ordenada del banco y observar offline en availability. */
        }
    }
    verification def VerificaREQ007 {
        subject sut : Cerradura;
        objective {
            doc /* Enviar una acción desconocida y comprobar que no se publica ningún estado. */
        }
    }
    verification def VerificaREQ008 {
        subject sut : Cerradura;
        objective {
            doc /* Enviar órdenes sin código y con código incorrecto; comprobar que no se publica estado. */
        }
    }
    verification def VerificaREQ009 {
        subject sut : Cerradura;
        objective {
            doc /* Intentar conectar al bróker sin credenciales y comprobar el rechazo de autenticación. */
        }
    }
    verification def VerificaREQ010 {
        subject sut : Cerradura;
        objective {
            doc /* Intentar publicar como usuario de pruebas en ambos temas y comprobar que no se acepta. */
        }
    }

    verify Req001 by VerificaREQ001;
    verify Req002 by VerificaREQ002;
    verify Req003 by VerificaREQ003;
    verify Req004 by VerificaREQ004;
    verify Req005 by VerificaREQ005;
    verify Req006 by VerificaREQ006;
    verify Req007 by VerificaREQ007;
    verify Req008 by VerificaREQ008;
    verify Req009 by VerificaREQ009;
    verify Req010 by VerificaREQ010;

    // REQ-011 no tiene verificación MQTT: no se especifica una política observable
    // de limitación de intentos o bloqueo que permita evaluar la fuerza bruta.
}
