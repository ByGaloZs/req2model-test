// Corrida de ejemplo escrita a mano: imita una respuesta de la IA directa, con nombres libres.
package EnchufeInteligente {
    part def Enchufe {
        part rele : Rele;
    }
    part def Rele;

    requirement def REQ_001 {
        doc /* El enchufe se enciende con la orden ON y lo confirma en menos de 1 segundo. */
    }
    requirement def TelemetriaPeriodica {
        doc /* El enchufe publica su telemetría con el periodo configurado. */
    }
    requirement def AutenticacionDelBroker {
        doc /* El bróker rechaza a los clientes que no se autentican. */
    }

    verification def VerificarEncendido {
        subject enchufe : Enchufe;
        objective { verify requirement REQ_001; }
    }
}
