package EnchufeInteligente {

    part def Rele {
        attribute estado : String;
    }

    part def ClienteMQTT {
        attribute conectado : Boolean;
        attribute telePeriod : Integer;
        attribute uptimeSec : Integer;
    }

    part def BrokerMQTT {
        attribute requiereAutenticacion : Boolean;
        attribute aplicaACL : Boolean;
    }

    part def Enchufe {
        part rele : Rele;
        part clienteMQTT : ClienteMQTT;
        part broker : BrokerMQTT;
    }

    requirement def REQ_001 {
        doc /* ON en cmnd/enchufe/POWER enciende el relé y confirma ON en stat/enchufe/POWER en menos de 1 segundo. */
    }
    requirement def REQ_002 {
        doc /* Publica tele/enchufe/STATE con el periodo TelePeriod e incluye POWER con valor ON u OFF. */
    }
    requirement def REQ_003 {
        doc /* El bróker rechaza conexiones de clientes sin autenticación. */
    }
    requirement def REQ_004 {
        doc /* El software se puede actualizar de forma segura. No verificable por la interfaz MQTT descrita. */
    }
    requirement def REQ_005 {
        doc /* OFF en cmnd/enchufe/POWER apaga el relé y confirma OFF en stat/enchufe/POWER. */
    }
    requirement def REQ_006 {
        doc /* TOGGLE cambia el relé al estado contrario y confirma el nuevo estado. */
    }
    requirement def REQ_007 {
        doc /* Las cargas 1 y 0 se aceptan como equivalentes a ON y OFF. */
    }
    requirement def REQ_008 {
        doc /* Tras cada orden de potencia, publica en stat/enchufe/RESULT un JSON con el estado resultante en POWER. */
    }
    requirement def REQ_009 {
        doc /* Una carga vacía en cmnd/enchufe/POWER consulta y publica el estado actual sin cambiarlo. */
    }
    requirement def REQ_010 {
        doc /* Un entero entre 10 y 3600 en cmnd/enchufe/TelePeriod fija el periodo y se confirma en RESULT. */
    }
    requirement def REQ_011 {
        doc /* Cada STATE incluye Time ISO 8601, Uptime y UptimeSec. */
    }
    requirement def REQ_012 {
        doc /* Al conectarse, publica Online retenido en tele/enchufe/LWT. */
    }
    requirement def REQ_013 {
        doc /* Una desconexión inesperada hace que el bróker publique Offline en tele/enchufe/LWT. */
    }
    requirement def REQ_014 {
        doc /* stat/enchufe/POWER no se publica como mensaje retenido. */
    }
    requirement def REQ_015 {
        doc /* Tras un corte de alimentación, recupera el último estado guardado del relé. No verificable por MQTT sin poder cortar alimentación. */
    }
    requirement def REQ_016 {
        doc /* Cada enchufe tiene una contraseña única o definida por el usuario. No verificable solo mediante MQTT. */
    }
    requirement def REQ_017 {
        doc /* Los ataques de fuerza bruta contra la autenticación son impracticables. No verificable mediante una prueba MQTT acotada. */
    }
    requirement def REQ_018 {
        doc /* Clientes distintos del enchufe no pueden publicar en stat/enchufe/# ni tele/enchufe/#. */
    }
    requirement def REQ_019 {
        doc /* Las comunicaciones usan criptografía de buenas prácticas. No verificable con la configuración de transporte no especificada. */
    }
    requirement def REQ_020 {
        doc /* Solo clientes autenticados pueden cambiar la configuración del enchufe. */
    }
    requirement def REQ_021 {
        doc /* Las interfaces de red y lógicas no utilizadas están deshabilitadas. No verificable mediante MQTT. */
    }

    verification def Verificar_REQ_001 {
        subject bajoPrueba : Enchufe;
        objective {
            doc /* Publicar ON y medir que stat/enchufe/POWER responde ON en menos de 1 segundo. */
        }
    }
    verification def Verificar_REQ_002 {
        subject bajoPrueba : Enchufe;
        objective {
            doc /* Recibir dos STATE consecutivos, comprobar POWER y comparar su intervalo con TelePeriod. */
        }
    }
    verification def Verificar_REQ_003 {
        subject bajoPrueba : Enchufe;
        objective {
            doc /* Intentar conectarse sin credenciales y comprobar que el bróker rechaza la conexión. */
        }
    }
    verification def Verificar_REQ_005 {
        subject bajoPrueba : Enchufe;
        objective {
            doc /* Publicar OFF y comprobar la confirmación OFF en stat/enchufe/POWER. */
        }
    }
    verification def Verificar_REQ_006 {
        subject bajoPrueba : Enchufe;
        objective {
            doc /* Establecer OFF, publicar TOGGLE y comprobar que el estado resultante es ON. */
        }
    }
    verification def Verificar_REQ_007 {
        subject bajoPrueba : Enchufe;
        objective {
            doc /* Comprobar que 1 enciende y 0 apaga el relé. */
        }
    }
    verification def Verificar_REQ_008 {
        subject bajoPrueba : Enchufe;
        objective {
            doc /* Comprobar que una orden de potencia produce un RESULT JSON con el POWER esperado. */
        }
    }
    verification def Verificar_REQ_009 {
        subject bajoPrueba : Enchufe;
        objective {
            doc /* Consultar con carga vacía y comprobar que publica el estado sin alterarlo. */
        }
    }
    verification def Verificar_REQ_010 {
        subject bajoPrueba : Enchufe;
        objective {
            doc /* Fijar TelePeriod a un valor válido y comprobar el campo TelePeriod de RESULT. */
        }
    }
    verification def Verificar_REQ_011 {
        subject bajoPrueba : Enchufe;
        objective {
            doc /* Comprobar formato ISO 8601 de Time y coherencia de Uptime con UptimeSec. */
        }
    }
    verification def Verificar_REQ_012 {
        subject bajoPrueba : Enchufe;
        objective {
            doc /* Suscribirse a LWT y comprobar que el valor retenido recibido es Online. */
        }
    }
    verification def Verificar_REQ_013 {
        subject bajoPrueba : Enchufe;
        objective {
            doc /* Activar la desconexión inesperada del banco y observar Offline en LWT. */
        }
    }
    verification def Verificar_REQ_014 {
        subject bajoPrueba : Enchufe;
        objective {
            doc /* Cambiar el estado y comprobar que un nuevo suscriptor no recibe POWER retenido. */
        }
    }
    verification def Verificar_REQ_018 {
        subject bajoPrueba : Enchufe;
        objective {
            doc /* Con el usuario de pruebas, intentar publicar en un tema de estado y comprobar que no se distribuye. */
        }
    }
    verification def Verificar_REQ_020 {
        subject bajoPrueba : Enchufe;
        objective {
            doc /* Comprobar que una sesión sin credenciales no logra conectarse y, por tanto, no puede cambiar la configuración. */
        }
    }

    verify REQ_001 by Verificar_REQ_001;
    verify REQ_002 by Verificar_REQ_002;
    verify REQ_003 by Verificar_REQ_003;
    verify REQ_005 by Verificar_REQ_005;
    verify REQ_006 by Verificar_REQ_006;
    verify REQ_007 by Verificar_REQ_007;
    verify REQ_008 by Verificar_REQ_008;
    verify REQ_009 by Verificar_REQ_009;
    verify REQ_010 by Verificar_REQ_010;
    verify REQ_011 by Verificar_REQ_011;
    verify REQ_012 by Verificar_REQ_012;
    verify REQ_013 by Verificar_REQ_013;
    verify REQ_014 by Verificar_REQ_014;
    verify REQ_018 by Verificar_REQ_018;
    verify REQ_020 by Verificar_REQ_020;
}
