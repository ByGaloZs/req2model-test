package Cerradura {
    part def Cerradura {
        doc /* Cerradura inteligente */
        part cerrojo : Cerrojo;
        part cliente_mqtt : ClienteMqtt;
        part broker : Broker;
    }
    part def Cerrojo {
        doc /* Bloquea o desbloquea la puerta; su movimiento tarda alrededor de un segundo. */
    }
    part def ClienteMqtt {
        doc /* Recibe órdenes y publica el estado y la disponibilidad de la cerradura. */
    }
    part def Broker {
        doc /* Autentica a los clientes y aplica una ACL por usuario. */
    }

    requirement def REQ_001 {
        doc /* Al recibir en cerradura/set la acción LOCK con el código correcto, la cerradura debe publicar LOCKED en cerradura/state en menos de 3 segundos. */
    }
    requirement def REQ_002 {
        doc /* Al recibir en cerradura/set la acción UNLOCK con el código correcto, la cerradura debe publicar UNLOCKED en cerradura/state en menos de 3 segundos. */
    }
    requirement def REQ_003 {
        doc /* Mientras el cerrojo se mueve, la cerradura debe publicar en cerradura/state el estado intermedio LOCKING o UNLOCKING antes del estado final. */
    }
    requirement def REQ_004 {
        doc /* La cerradura debe publicar su estado en cerradura/state como mensaje retenido, para que un cliente que se suscribe después reciba el último estado. */
    }
    requirement def REQ_005 {
        doc /* Al conectarse al bróker, la cerradura debe publicar online, retenido, en cerradura/availability. */
    }
    requirement def REQ_006 {
        doc /* Si la cerradura pierde la conexión con el bróker sin desconectarse de forma ordenada, en cerradura/availability debe publicarse offline. */
    }
    requirement def REQ_007 {
        doc /* La cerradura debe ignorar las órdenes de cerradura/set con una acción distinta de LOCK y UNLOCK, sin cambiar de estado ni publicar nada. */
    }
    requirement def REQ_008 {
        doc /* La cerradura debe ignorar las órdenes de cerradura/set sin código o con un código incorrecto, sin cambiar de estado ni publicar nada. */
    }
    requirement def REQ_009 {
        doc /* El bróker de la cerradura debe rechazar las conexiones de clientes que no se autentiquen. */
    }
    requirement def REQ_010 {
        doc /* Ningún cliente distinto de la propia cerradura debe poder publicar en cerradura/state ni en cerradura/availability. */
    }
    requirement def REQ_011 {
        doc /* La cerradura debe hacer impracticables los ataques de fuerza bruta contra su código. */
    }

    verification def VER_001 {
        subject cerradura : Cerradura;
        objective { verify requirement REQ_001; }
    }
    verification def VER_002 {
        subject cerradura : Cerradura;
        objective { verify requirement REQ_002; }
    }
    verification def VER_003 {
        subject cerradura : Cerradura;
        objective { verify requirement REQ_003; }
    }
    verification def VER_003a {
        subject cerradura : Cerradura;
        objective { verify requirement REQ_003; }
    }
    verification def VER_005 {
        subject cerradura : Cerradura;
        objective { verify requirement REQ_005; }
    }
    verification def VER_006 {
        subject cerradura : Cerradura;
        objective { verify requirement REQ_006; }
    }
    verification def VER_007 {
        subject cerradura : Cerradura;
        objective { verify requirement REQ_007; }
    }
    verification def VER_008a {
        subject cerradura : Cerradura;
        objective { verify requirement REQ_008; }
    }
    verification def VER_008b {
        subject cerradura : Cerradura;
        objective { verify requirement REQ_008; }
    }
    verification def VER_009 {
        subject cerradura : Cerradura;
        objective { verify requirement REQ_009; }
    }
    verification def VER_010a {
        subject cerradura : Cerradura;
        objective { verify requirement REQ_010; }
    }
    verification def VER_010b {
        subject cerradura : Cerradura;
        objective { verify requirement REQ_010; }
    }
}
