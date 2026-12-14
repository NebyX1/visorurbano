"""Este doble de prueba no forma parte de la aplicación ni invoca proveedores."""

from dataclasses import replace
from decimal import Decimal

import pytest

from app.gestion.integrations import Evidencia, Servicio, Solicitud, consultar


class Simulador:
    def __init__(self):
        self.resultados = {}

    def consultar_verificado(self, solicitud):
        return self.resultados.setdefault(
            solicitud.clave, Evidencia(solicitud, "ejemplo-local", "confirmado")
        )


@pytest.mark.parametrize("servicio", list(Servicio))
def test_contrato_sin_proveedor(servicio):
    solicitud = Solicitud(
        servicio,
        1,
        "ejercicio",
        "a" * 64,
        Decimal("1.00") if servicio == Servicio.PAGO else None,
    )
    with pytest.raises(NotImplementedError):
        consultar(solicitud)
    sim = Simulador()
    primero = consultar(solicitud, sim)
    assert consultar(solicitud, sim) == primero
    assert len(sim.resultados) == 1
    with pytest.raises(ValueError):
        consultar(replace(solicitud, expediente=2), sim)
    with pytest.raises(ValueError):
        consultar(replace(solicitud, sha256="b" * 64), sim)
    if servicio == Servicio.PAGO:
        with pytest.raises(ValueError):
            consultar(replace(solicitud, importe_uyu=Decimal("2.00")), sim)
    sim.resultados[solicitud.clave] = replace(primero, estado="declarado_por_navegador")
    with pytest.raises(ValueError):
        consultar(solicitud, sim)
