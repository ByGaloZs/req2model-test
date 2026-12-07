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
        doc /* Recibe órdenes, publica estado y telemetría. */
    }

    requirement def REQ_001 {
        doc /* El enchufe debe encenderse al recibir la orden ON en cmnd/enchufe/POWER y confirmar su estado en stat/enchufe/POWER en menos de 1 segundo. */
    }

    verification def VER_001 {
        subject enchufe : Enchufe;
        objective { verify requirement REQ_001; }
    }
}
