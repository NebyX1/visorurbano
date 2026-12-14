"""Contratos internos. El proveedor deberá autenticar y validar su respuesta institucional."""

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum
from re import fullmatch
from typing import Protocol


class Servicio(str, Enum):
    PAGO = "pago"
    FIRMA = "firma"
    DOCUMENTAL = "documental"
    GEOEXPEDIENTES = "geoexpedientes"


@dataclass(frozen=True)
class Solicitud:
    servicio: Servicio
    expediente: int
    clave: str
    sha256: str
    importe_uyu: Decimal | None = None

    def __post_init__(self):
        if (
            not self.clave
            or self.expediente <= 0
            or not fullmatch("[a-f0-9]{64}", self.sha256)
        ):
            raise ValueError("Falta identificación o huella.")
        if self.servicio == Servicio.PAGO:
            importe = self.importe_uyu
            if (
                importe is None
                or not importe.is_finite()
                or importe <= 0
                or importe.quantize(Decimal("0.01")) != importe
            ):
                raise ValueError("Importe de pago inválido.")
        elif self.importe_uyu is not None:
            raise ValueError("Un importe solo corresponde a pagos.")


@dataclass(frozen=True)
class Evidencia:
    solicitud: Solicitud
    referencia_institucional: str
    estado: str


class Proveedor(Protocol):
    def consultar_verificado(self, solicitud: Solicitud) -> Evidencia:
        """Consultar por servidor y validar autenticidad según el contrato del proveedor."""
        ...


def consultar(solicitud: Solicitud, proveedor: Proveedor | None = None) -> Evidencia:
    """Solo lectura. No altera solicitudes ni determina efectos jurídicos."""
    if proveedor is None:
        raise NotImplementedError(f"Integración pendiente: {solicitud.servicio.value}")
    respuesta = proveedor.consultar_verificado(solicitud)
    if (
        respuesta.solicitud != solicitud
        or not respuesta.referencia_institucional.strip()
    ):
        raise ValueError("La evidencia no identifica la solicitud.")
    if respuesta.estado not in {"pendiente", "rechazado", "confirmado"}:
        raise ValueError("Estado no reconocido.")
    return respuesta
