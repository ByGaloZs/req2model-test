package ModeloCerradura {
    part def CerrojoMotorizado {
        attribute tiempoMovimientoAprox : Real = 1.0;
    }

    part def ClienteMQTT {
        attribute temaOrden : String = "cerradura/set";
        attribute temaEstado : String = "cerradura/state";
        attribute temaDisponibilidad : String = "cerradura/availability";
    }

    part def CerraduraInteligente {
        part cerrojo : CerrojoMotorizado;
        part clienteMQTT : ClienteMQTT;
        attribute codigoLongitud : Integer = 4;
    }

    part cerradura : CerraduraInteligente;

    requirement def REQ001 {
        doc /* LOCK con código correcto produce LOCKED en menos de 3 segundos. */
    }
    requirement def REQ002 {
        doc /* UNLOCK con código correcto produce UNLOCKED en menos de 3 segundos. */
    }
    requirement def REQ003 {
        doc /* Publica LOCKING o UNLOCKING antes del estado final correspondiente. */
    }
    requirement def REQ004 {
        doc /* Los estados de cerradura se publican retenidos en cerradura/state. */
    }
    requirement def REQ005 {
        doc /* Al conectarse, publica online retenido en cerradura/availability. */
    }
    requirement def REQ006 {
        doc /* Una desconexión inesperada provoca la publicación de offline. */
    }
    requirement def REQ007 {
        doc /* Ignora acciones distintas de LOCK y UNLOCK, sin publicar cambios. */
    }
    requirement def REQ008 {
        doc /* Ignora órdenes sin código o con código incorrecto, sin publicar cambios. */
    }
    requirement def REQ009 {
        doc /* El bróker rechaza conexiones sin autenticación. */
    }
    requirement def REQ010 {
        doc /* Otros clientes no pueden publicar en state ni availability. */
    }
    requirement def REQ011 {
        doc /* Los ataques de fuerza bruta contra el código son impracticables. */
    }

    requirement req001 : REQ001;
    requirement req002 : REQ002;
    requirement req003 : REQ003;
    requirement req004 : REQ004;
    requirement req005 : REQ005;
    requirement req006 : REQ006;
    requirement req007 : REQ007;
    requirement req008 : REQ008;
    requirement req009 : REQ009;
    requirement req010 : REQ010;
    requirement req011 : REQ011;

    verification def VerificarREQ001 { verify req001; }
    verification def VerificarREQ002 { verify req002; }
    verification def VerificarREQ003 { verify req003; }
    verification def VerificarREQ004 { verify req004; }
    verification def VerificarREQ005 { verify req005; }
    verification def VerificarREQ006 { verify req006; }
    verification def VerificarREQ007 { verify req007; }
    verification def VerificarREQ008 { verify req008; }
    verification def VerificarREQ009 { verify req009; }
    verification def VerificarREQ010 { verify req010; }
}
