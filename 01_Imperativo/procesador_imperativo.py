from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

CATEGORIAS_EXENTAS: tuple[str, ...] = ("Alimentos",)


def procesar_ventas_imperativo(
    ventas: Iterable[Mapping[str, Any]],
    tasa_iva: float = 0.15,
) -> dict[str, Any]:
    """Procesa ventas de forma imperativa y consolida métricas financieras."""
    total_registros_validos = 0
    ingreso_bruto_total = 0.0
    descuento_total = 0.0
    impuesto_total = 0.0
    ingreso_neto_total = 0.0

    acumulado_categoria: dict[str, dict[str, Any]] = {}
    por_nivel_ticket: dict[str, int] = {
        "Alto": 0,
        "Medio": 0,
        "Bajo": 0,
    }

    for venta in ventas:
        estado = venta["estado"]
        cantidad = venta["cantidad"]
        precio_unitario = venta["precio_unitario"]

        if estado != "completada" or cantidad <= 0 or precio_unitario <= 0:
            continue

        subtotal = cantidad * precio_unitario

        if subtotal >= 500.0:
            tasa_descuento = 0.15
        elif subtotal >= 200.0:
            tasa_descuento = 0.10
        elif subtotal >= 100.0:
            tasa_descuento = 0.05
        else:
            tasa_descuento = 0.0

        descuento = subtotal * tasa_descuento
        base_imponible = subtotal - descuento

        categoria = venta["categoria"]
        if categoria in CATEGORIAS_EXENTAS:
            impuesto = 0.0
        else:
            impuesto = base_imponible * tasa_iva

        total_neto = base_imponible + impuesto

        if total_neto >= 500.0:
            por_nivel_ticket["Alto"] += 1
        elif total_neto >= 150.0:
            por_nivel_ticket["Medio"] += 1
        else:
            por_nivel_ticket["Bajo"] += 1

        total_registros_validos += 1
        ingreso_bruto_total += subtotal
        descuento_total += descuento
        impuesto_total += impuesto
        ingreso_neto_total += total_neto

        if categoria not in acumulado_categoria:
            acumulado_categoria[categoria] = {
                "cantidad": 0,
                "ingreso_neto": 0.0,
            }
        acumulado_categoria[categoria]["cantidad"] += 1
        acumulado_categoria[categoria]["ingreso_neto"] += total_neto

    por_categoria: dict[str, dict[str, int | float]] = {}
    for categoria in sorted(acumulado_categoria.keys()):
        datos_cat = acumulado_categoria[categoria]
        por_categoria[categoria] = {
            "cantidad": datos_cat["cantidad"],
            "ingreso_neto": round(datos_cat["ingreso_neto"], 2),
        }

    return {
        "total_registros_validos": total_registros_validos,
        "ingreso_bruto_total": round(ingreso_bruto_total, 2),
        "descuento_total": round(descuento_total, 2),
        "impuesto_total": round(impuesto_total, 2),
        "ingreso_neto_total": round(ingreso_neto_total, 2),
        "por_categoria": por_categoria,
        "por_nivel_ticket": por_nivel_ticket,
    }
