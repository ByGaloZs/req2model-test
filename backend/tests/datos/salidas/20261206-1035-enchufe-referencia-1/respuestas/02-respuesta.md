Corrida de ejemplo escrita a mano: imita la respuesta de la IA directa, con un bloque SysML y un bloque Python.

```sysml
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
```

```python
"""Pruebas de ejemplo escritas a mano que imitan una respuesta de la IA directa.

No usan el bróker. Los nombres son libres, una prueba no dice qué requisito
verifica y otra falla a propósito.
"""

import pytest

ESTADO = {"POWER": "OFF", "UptimeSec": 12}


def enviar_orden(orden):
    if orden in ("ON", "OFF"):
        ESTADO["POWER"] = orden
    return ESTADO["POWER"]


@pytest.mark.verifica("REQ-001")
def test_el_enchufe_se_enciende():
    assert enviar_orden("ON") == "ON"


def test_la_telemetria_incluye_power():
    assert ESTADO["POWER"] in ("ON", "OFF")


@pytest.mark.verifica("REQ-003")
def test_rechaza_conexiones_anonimas():
    conexion_anonima_aceptada = True
    assert not conexion_anonima_aceptada, "el bróker aceptó una conexión sin credenciales"
```

REQ-004 no se puede probar por MQTT, así que no tiene prueba.
