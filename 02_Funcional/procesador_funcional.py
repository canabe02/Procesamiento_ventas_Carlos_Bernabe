from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import dataclass
from functools import partial, reduce
from typing import Any

CATEGORIAS_EXENTAS: frozenset[str] = frozenset({"Alimentos"})


@dataclass(frozen=True, slots=True)
class VentaProcesada:
    id_venta: int
    categoria: str
    subtotal: float
    descuento: float
    impuesto: float
    total_neto: float
    nivel_ticket: str


@dataclass(frozen=True, slots=True)
class ResumenCategoria:
    cantidad: int
    ingreso_neto: float


@dataclass(frozen=True, slots=True)
class EstadoConsolidado:
    total_registros_validos: int
    ingreso_bruto_total: float
    descuento_total: float
    impuesto_total: float
    ingreso_neto_total: float
    por_categoria: dict[str, ResumenCategoria]
    por_nivel_ticket: dict[str, int]


ESTADO_INICIAL = EstadoConsolidado(
    total_registros_validos=0,
    ingreso_bruto_total=0.0,
    descuento_total=0.0,
    impuesto_total=0.0,
    ingreso_neto_total=0.0,
    por_categoria={},
    por_nivel_ticket={"Alto": 0, "Medio": 0, "Bajo": 0},
)


def es_venta_valida(venta: Mapping[str, Any]) -> bool:
    """Evalúa si un registro de venta cumple las reglas de validez."""
    return (
        venta["estado"] == "completada"
        and venta["cantidad"] > 0
        and venta["precio_unitario"] > 0
    )


def calcular_tasa_descuento(subtotal: float) -> float:
    """Determina la tasa de descuento escalonada según el subtotal."""
    if subtotal >= 500.0:
        return 0.15
    if subtotal >= 200.0:
        return 0.10
    if subtotal >= 100.0:
        return 0.05
    return 0.0


def clasificar_ticket(total_neto: float) -> str:
    """Clasifica el nivel de ticket a partir del total neto."""
    if total_neto >= 500.0:
        return "Alto"
    if total_neto >= 150.0:
        return "Medio"
    return "Bajo"


# Closure que captura la tasa de IVA y las categorías exentas
def crear_calculador_impuesto(
    tasa_iva: float,
    categorias_exentas: Iterable[str],
) -> Callable[[float, str], float]:
    """Crea una función pura para calcular el IVA aplicando exenciones."""
    exentas = frozenset(categorias_exentas)

    def calcular_impuesto(base_imponible: float, categoria: str) -> float:
        if categoria in exentas:
            return 0.0
        return base_imponible * tasa_iva

    return calcular_impuesto


def transformar_venta(
    venta: Mapping[str, Any],
    calcular_impuesto: Callable[[float, str], float],
) -> VentaProcesada:
    """Transforma un registro válido en una entidad inmutable VentaProcesada."""
    subtotal = venta["cantidad"] * venta["precio_unitario"]
    descuento = subtotal * calcular_tasa_descuento(subtotal)
    base_imponible = subtotal - descuento
    categoria = venta["categoria"]
    impuesto = calcular_impuesto(base_imponible, categoria)
    total_neto = base_imponible + impuesto

    return VentaProcesada(
        id_venta=venta["id_venta"],
        categoria=categoria,
        subtotal=subtotal,
        descuento=descuento,
        impuesto=impuesto,
        total_neto=total_neto,
        nivel_ticket=clasificar_ticket(total_neto),
    )


def acumular_resumen(
    estado: EstadoConsolidado,
    venta: VentaProcesada,
) -> EstadoConsolidado:
    """Genera un nuevo estado consolidado inmutable incorporando una venta."""
    previo = estado.por_categoria.get(venta.categoria)
    if previo is None:
        actualizado = ResumenCategoria(cantidad=1, ingreso_neto=venta.total_neto)
    else:
        actualizado = ResumenCategoria(
            cantidad=previo.cantidad + 1,
            ingreso_neto=previo.ingreso_neto + venta.total_neto,
        )

    por_categoria = {**estado.por_categoria, venta.categoria: actualizado}
    por_nivel_ticket = {
        **estado.por_nivel_ticket,
        venta.nivel_ticket: estado.por_nivel_ticket[venta.nivel_ticket] + 1,
    }

    return EstadoConsolidado(
        total_registros_validos=estado.total_registros_validos + 1,
        ingreso_bruto_total=estado.ingreso_bruto_total + venta.subtotal,
        descuento_total=estado.descuento_total + venta.descuento,
        impuesto_total=estado.impuesto_total + venta.impuesto,
        ingreso_neto_total=estado.ingreso_neto_total + venta.total_neto,
        por_categoria=por_categoria,
        por_nivel_ticket=por_nivel_ticket,
    )


def formatear_resumen(estado: EstadoConsolidado) -> dict[str, Any]:
    """Convierte el estado consolidado al diccionario final redondeado a 2 decimales."""
    por_categoria = {
        categoria: {
            "cantidad": estado.por_categoria[categoria].cantidad,
            "ingreso_neto": round(estado.por_categoria[categoria].ingreso_neto, 2),
        }
        for categoria in sorted(estado.por_categoria)
    }

    return {
        "total_registros_validos": estado.total_registros_validos,
        "ingreso_bruto_total": round(estado.ingreso_bruto_total, 2),
        "descuento_total": round(estado.descuento_total, 2),
        "impuesto_total": round(estado.impuesto_total, 2),
        "ingreso_neto_total": round(estado.ingreso_neto_total, 2),
        "por_categoria": por_categoria,
        "por_nivel_ticket": dict(estado.por_nivel_ticket),
    }


# Generador perezoso que emite registros bajo demanda
def generar_flujo_ventas(
    ventas: Iterable[Mapping[str, Any]],
) -> Iterator[Mapping[str, Any]]:
    """Produce un iterador perezoso sobre la secuencia de ventas."""
    for venta in ventas:
        yield venta


# Función de orden superior para composición secuencial de etapas
def aplicar_pipeline(datos: Any, *etapas: Callable[[Any], Any]) -> Any:
    """Aplica secuencialmente una serie de funciones sobre los datos."""
    return reduce(lambda acumulado, etapa: etapa(acumulado), etapas, datos)


def componer(*etapas: Callable[[Any], Any]) -> Callable[[Any], Any]:
    """Compone múltiples etapas en una única función de transformación."""

    def pipeline(datos: Any) -> Any:
        return aplicar_pipeline(datos, *etapas)

    return pipeline


def consolidar_ventas(ventas: Iterable[VentaProcesada]) -> EstadoConsolidado:
    """Consolida un flujo de ventas procesadas mediante reduce."""
    return reduce(acumular_resumen, ventas, ESTADO_INICIAL)


def procesar_ventas_funcional_perezoso(
    ventas: Iterable[Mapping[str, Any]],
    tasa_iva: float = 0.15,
) -> dict[str, Any]:
    """Ejecuta el pipeline funcional completo con evaluación perezosa."""
    calcular_impuesto = crear_calculador_impuesto(tasa_iva, CATEGORIAS_EXENTAS)
    transformar = partial(transformar_venta, calcular_impuesto=calcular_impuesto)

    pipeline = componer(
        generar_flujo_ventas,
        partial(filter, es_venta_valida),
        partial(map, transformar),
        consolidar_ventas,
        formatear_resumen,
    )
    return pipeline(ventas)


def procesar_ventas_funcional_inmediato(
    ventas: Iterable[Mapping[str, Any]],
    tasa_iva: float = 0.15,
) -> dict[str, Any]:
    """Ejecuta el pipeline funcional materializando listas intermedias."""
    calcular_impuesto = crear_calculador_impuesto(tasa_iva, CATEGORIAS_EXENTAS)
    transformar = partial(transformar_venta, calcular_impuesto=calcular_impuesto)

    pipeline = componer(
        lambda datos: list(filter(es_venta_valida, datos)),
        lambda datos: list(map(transformar, datos)),
        consolidar_ventas,
        formatear_resumen,
    )
    return pipeline(ventas)
