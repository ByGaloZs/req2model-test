"""req2model: requisitos de dispositivos IoT sobre MQTT a modelo SysML v2 y pruebas trazadas.

El flujo tiene cuatro etapas, una por subpaquete. Solo ``generacion`` usa IA;
``validacion``, ``transformacion`` y ``ejecucion`` son deterministas y no deben
importar nada de ``generacion``. Ver docs/adr/0001-estructura-del-repositorio.md.
"""
