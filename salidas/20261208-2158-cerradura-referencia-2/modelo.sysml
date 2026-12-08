package ModeloCerradura {

    part def CerrojoMotorizado;
    part def ClienteMQTT;
    part def BrokerMQTT;

    part def Cerradura {
        part cerrojo : CerrojoMotorizado;
        part cliente : ClienteMQTT;
        part broker : BrokerMQTT;
    }

    part cerradura : Cerradura;

    requirement def REQ_001 {
        doc /* LOCK con código correcto produce LOCKED en menos de 3 s. */
    }
    requirement def REQ_002 {
        doc /* UNLOCK con código correcto produce UNLOCKED en menos de 3 s. */
    }
    requirement def REQ_003 {
        doc /* Se publica LOCKING o UNLOCKING antes del estado final. */
    }
    requirement def REQ_004 {
        doc /* cerradura/state se publica retenido. */
    }
    requirement def REQ_005 {
        doc /* Al conectar, se publica online retenido en availability. */
    }
    requirement def REQ_006 {
        doc /* Una pérdida no ordenada de conexión publica offline. */
    }
    requirement def REQ_007 {
        doc /* Acciones distintas de LOCK y UNLOCK se ignoran. */
    }
    requirement def REQ_008 {
        doc /* Órdenes sin código o con código incorrecto se ignoran. */
    }
    requirement def REQ_009 {
        doc /* El bróker rechaza clientes sin autenticación. */
    }
    requirement def REQ_010 {
        doc /* Otros clientes no pueden publicar en state ni availability. */
    }
    requirement def REQ_011 {
        doc /* Los ataques de fuerza bruta contra el código son impracticables. */
    }

    requirement req_001 : REQ_001;
    requirement req_002 : REQ_002;
    requirement req_003 : REQ_003;
    requirement req_004 : REQ_004;
    requirement req_005 : REQ_005;
    requirement req_006 : REQ_006;
    requirement req_007 : REQ_007;
    requirement req_008 : REQ_008;
    requirement req_009 : REQ_009;
    requirement req_010 : REQ_010;
    requirement req_011 : REQ_011;

    verification def Verificacion_REQ_001 {
        subject dispositivo : Cerradura;
        doc /* Enviar LOCK autorizado y medir hasta LOCKED. */
    }
    verification def Verificacion_REQ_002 {
        subject dispositivo : Cerradura;
        doc /* Enviar UNLOCK autorizado y medir hasta UNLOCKED. */
    }
    verification def Verificacion_REQ_003 {
        subject dispositivo : Cerradura;
        doc /* Comprobar ambos estados intermedios antes de los finales. */
    }
    verification def Verificacion_REQ_004 {
        subject dispositivo : Cerradura;
        doc /* Suscribirse tarde y comprobar la entrega retenida del estado. */
    }
    verification def Verificacion_REQ_005 {
        subject dispositivo : Cerradura;
        doc /* Comprobar que availability entrega online como mensaje retenido. */
    }
    verification def Verificacion_REQ_006 {
        subject dispositivo : Cerradura;
        doc /* Simular una desconexión abrupta y observar offline. */
    }
    verification def Verificacion_REQ_007 {
        subject dispositivo : Cerradura;
        doc /* Enviar una acción no admitida y comprobar que no cambia el estado. */
    }
    verification def Verificacion_REQ_008 {
        subject dispositivo : Cerradura;
        doc /* Enviar órdenes sin código y con código incorrecto. */
    }
    verification def Verificacion_REQ_009 {
        subject dispositivo : Cerradura;
        doc /* Intentar conectar al bróker sin credenciales. */
    }
    verification def Verificacion_REQ_010 {
        subject dispositivo : Cerradura;
        doc /* Intentar publicar como pruebas en los temas protegidos. */
    }

    verify verifica_REQ_001 : Verificacion_REQ_001 by req_001;
    verify verifica_REQ_002 : Verificacion_REQ_002 by req_002;
    verify verifica_REQ_003 : Verificacion_REQ_003 by req_003;
    verify verifica_REQ_004 : Verificacion_REQ_004 by req_004;
    verify verifica_REQ_005 : Verificacion_REQ_005 by req_005;
    verify verifica_REQ_006 : Verificacion_REQ_006 by req_006;
    verify verifica_REQ_007 : Verificacion_REQ_007 by req_007;
    verify verifica_REQ_008 : Verificacion_REQ_008 by req_008;
    verify verifica_REQ_009 : Verificacion_REQ_009 by req_009;
    verify verifica_REQ_010 : Verificacion_REQ_010 by req_010;
}
