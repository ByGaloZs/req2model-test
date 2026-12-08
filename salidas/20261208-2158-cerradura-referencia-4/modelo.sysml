package CerraduraIoT {
    part def CerrojoMotorizado {
        attribute tiempoMovimiento : Real;
    }

    part def ClienteMQTT {
        attribute temaOrdenes : String;
        attribute temaEstado : String;
        attribute temaDisponibilidad : String;
    }

    part def BrokerMQTT {
        attribute requiereAutenticacion : Boolean;
        attribute aplicaACL : Boolean;
    }

    part def Cerradura {
        part cerrojo : CerrojoMotorizado;
        part clienteMQTT : ClienteMQTT;
    }

    part def SistemaCerradura {
        part cerradura : Cerradura;
        part broker : BrokerMQTT;
    }

    requirement def 'REQ-001' {
        doc /* LOCK con código correcto produce LOCKED en cerradura/state en menos de 3 s. */
    }
    requirement def 'REQ-002' {
        doc /* UNLOCK con código correcto produce UNLOCKED en cerradura/state en menos de 3 s. */
    }
    requirement def 'REQ-003' {
        doc /* Durante el movimiento se publica LOCKING o UNLOCKING antes del estado final. */
    }
    requirement def 'REQ-004' {
        doc /* El estado en cerradura/state se publica retenido. */
    }
    requirement def 'REQ-005' {
        doc /* Al conectarse, la cerradura publica online retenido en cerradura/availability. */
    }
    requirement def 'REQ-006' {
        doc /* Una desconexión inesperada provoca la publicación de offline en availability. */
    }
    requirement def 'REQ-007' {
        doc /* Las acciones distintas de LOCK y UNLOCK se ignoran sin publicar ni cambiar estado. */
    }
    requirement def 'REQ-008' {
        doc /* Las órdenes sin código o con código incorrecto se ignoran sin publicar ni cambiar estado. */
    }
    requirement def 'REQ-009' {
        doc /* El bróker rechaza conexiones MQTT sin autenticación. */
    }
    requirement def 'REQ-010' {
        doc /* Solo la cerradura puede publicar en cerradura/state y cerradura/availability. */
    }
    requirement def 'REQ-011' {
        doc /* Los ataques de fuerza bruta contra el código deben ser impracticables. */
    }

    verification def 'Verificar REQ-001' {
        subject sut : SistemaCerradura;
        verify 'REQ-001';
        doc /* Prueba MQTT: medir desde la publicación de LOCK hasta LOCKED. */
    }
    verification def 'Verificar REQ-002' {
        subject sut : SistemaCerradura;
        verify 'REQ-002';
        doc /* Prueba MQTT: medir desde la publicación de UNLOCK hasta UNLOCKED. */
    }
    verification def 'Verificar REQ-003' {
        subject sut : SistemaCerradura;
        verify 'REQ-003';
        doc /* Prueba MQTT: comprobar el orden de los estados intermedio y final. */
    }
    verification def 'Verificar REQ-004' {
        subject sut : SistemaCerradura;
        verify 'REQ-004';
        doc /* Suscribirse después y comprobar que el estado recibido es retenido. */
    }
    verification def 'Verificar REQ-005' {
        subject sut : SistemaCerradura;
        verify 'REQ-005';
        doc /* Suscribirse después y comprobar que online se recibe retenido. */
    }
    verification def 'Verificar REQ-006' {
        subject sut : SistemaCerradura;
        verify 'REQ-006';
        doc /* Activar el control del banco de pruebas y observar el mensaje LWT offline. */
    }
    verification def 'Verificar REQ-007' {
        subject sut : SistemaCerradura;
        verify 'REQ-007';
        doc /* Publicar una acción desconocida y comprobar que no hay publicaciones de salida. */
    }
    verification def 'Verificar REQ-008' {
        subject sut : SistemaCerradura;
        verify 'REQ-008';
        doc /* Publicar órdenes sin código y con código incorrecto; comprobar que no hay salidas. */
    }
    verification def 'Verificar REQ-009' {
        subject sut : BrokerMQTT;
        verify 'REQ-009';
        doc /* Intentar establecer una sesión MQTT sin credenciales y comprobar el rechazo. */
    }
    verification def 'Verificar REQ-010' {
        subject sut : BrokerMQTT;
        verify 'REQ-010';
        doc /* Intentar publicar como pruebas en ambos temas protegidos y comprobar que no se reciben. */
    }
}
