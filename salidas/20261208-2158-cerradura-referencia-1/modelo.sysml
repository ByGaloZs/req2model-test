package CerraduraIoT {
    part def CerrojoMotorizado {
        attribute tiempoMovimiento : Real;
    }

    part def ClienteMQTT {
        attribute temaOrden : String;
        attribute temaEstado : String;
        attribute temaDisponibilidad : String;
    }

    part def BrokerMQTT {
        attribute rechazaAnonimos : Boolean;
        attribute aplicaACL : Boolean;
    }

    part def Cerradura {
        part cerrojo : CerrojoMotorizado;
        part cliente : ClienteMQTT;
        part broker : BrokerMQTT;
    }

    part cerradura : Cerradura;

    requirement req001 {
        doc /* Al recibir LOCK con el código correcto, publicar LOCKED en cerradura/state en menos de 3 segundos. */
    }
    requirement req002 {
        doc /* Al recibir UNLOCK con el código correcto, publicar UNLOCKED en cerradura/state en menos de 3 segundos. */
    }
    requirement req003 {
        doc /* Publicar LOCKING o UNLOCKING mientras se mueve el cerrojo, antes del estado final. */
    }
    requirement req004 {
        doc /* Publicar el estado en cerradura/state como mensaje retenido. */
    }
    requirement req005 {
        doc /* Al conectarse al bróker, publicar online retenido en cerradura/availability. */
    }
    requirement req006 {
        doc /* Si se pierde la conexión sin desconexión ordenada, publicar offline en cerradura/availability mediante LWT. */
    }
    requirement req007 {
        doc /* Ignorar acciones distintas de LOCK y UNLOCK sin cambiar estado ni publicar. */
    }
    requirement req008 {
        doc /* Ignorar órdenes sin código o con código incorrecto sin cambiar estado ni publicar. */
    }
    requirement req009 {
        doc /* El bróker debe rechazar conexiones de clientes sin autenticar. */
    }
    requirement req010 {
        doc /* Ningún cliente distinto de la cerradura puede publicar en cerradura/state o cerradura/availability. */
    }
    requirement req011 {
        doc /* Hacer impracticables los ataques de fuerza bruta contra el código. */
    }

    verification def V_REQ001 {
        subject : Cerradura;
        objective { /* Enviar LOCK autorizado y medir que LOCKED llega antes de 3 s. */ }
    }
    verification def V_REQ002 {
        subject : Cerradura;
        objective { /* Enviar UNLOCK autorizado y medir que UNLOCKED llega antes de 3 s. */ }
    }
    verification def V_REQ003 {
        subject : Cerradura;
        objective { /* Comprobar que LOCKING/UNLOCKING precede al estado final. */ }
    }
    verification def V_REQ004 {
        subject : Cerradura;
        objective { /* Suscribirse después y comprobar que el estado recibido es retenido. */ }
    }
    verification def V_REQ005 {
        subject : Cerradura;
        objective { /* Suscribirse después y comprobar que online está retenido. */ }
    }
    verification def V_REQ006 {
        subject : Cerradura;
        objective { /* Provocar una pérdida de conexión no ordenada y observar offline. */ }
    }
    verification def V_REQ007 {
        subject : Cerradura;
        objective { /* Enviar una acción no admitida y comprobar que no se publica ningún mensaje de salida. */ }
    }
    verification def V_REQ008 {
        subject : Cerradura;
        objective { /* Enviar órdenes sin código y con código incorrecto; comprobar que no hay publicaciones de salida. */ }
    }
    verification def V_REQ009 {
        subject : Cerradura;
        objective { /* Intentar conectar al bróker sin credenciales y comprobar que no se acepta la conexión. */ }
    }
    verification def V_REQ010 {
        subject : Cerradura;
        objective { /* Intentar publicar como usuario de pruebas en ambos temas protegidos y comprobar que no se reciben los mensajes. */ }
    }

    verify req001 by V_REQ001;
    verify req002 by V_REQ002;
    verify req003 by V_REQ003;
    verify req004 by V_REQ004;
    verify req005 by V_REQ005;
    verify req006 by V_REQ006;
    verify req007 by V_REQ007;
    verify req008 by V_REQ008;
    verify req009 by V_REQ009;
    verify req010 by V_REQ010;
}
