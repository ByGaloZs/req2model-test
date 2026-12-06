// Corrida de ejemplo escrita a mano: doble del modelo que generará la transformación.
package Enchufe {
    part def Enchufe {
        doc /* Enchufe inteligente tipo Tasmota */
        part rele : Rele;
        part cliente_mqtt : ClienteMqtt;
    }
    part def Rele {
        doc /* Conmuta la carga conectada al enchufe. */
    }
    part def ClienteMqtt {
        doc /* Recibe órdenes y publica el estado y la telemetría. */
    }

    requirement def REQ_001 {
        doc /* El enchufe debe encenderse al recibir la orden ON en cmnd/enchufe/POWER y confirmar su estado en stat/enchufe/POWER en menos de 1 segundo. */
    }
    requirement def REQ_002 {
        doc /* El enchufe debe publicar su telemetría en tele/enchufe/STATE con el periodo configurado por TelePeriod, incluyendo el campo POWER con valor ON u OFF. */
    }
    requirement def REQ_003 {
        doc /* El bróker del enchufe debe rechazar las conexiones de clientes que no se autentiquen. */
    }
    requirement def REQ_004 {
        doc /* El enchufe debe permitir actualizar su software de forma segura. */
    }

    verification def VER_001 {
        subject enchufe : Enchufe;
        objective { verify requirement REQ_001; }
    }
    verification def VER_002 {
        subject enchufe : Enchufe;
        objective { verify requirement REQ_002; }
    }
    verification def VER_003 {
        subject enchufe : Enchufe;
        objective { verify requirement REQ_003; }
    }
}
