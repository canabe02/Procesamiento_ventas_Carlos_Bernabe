from __future__ import annotations

import random
from typing import TypedDict

CATEGORIAS: tuple[str, ...] = (
    "Electronica",
    "Hogar",
    "Ropa",
    "Alimentos",
    "Deportes",
)

RANGOS_PRECIO: dict[str, tuple[float, float]] = {
    "Electronica": (45.0, 420.0),
    "Hogar": (20.0, 220.0),
    "Ropa": (12.0, 130.0),
    "Alimentos": (5.0, 65.0),
    "Deportes": (18.0, 190.0),
}

SEMILLA_DEFECTO: int = 42
PROBABILIDAD_VALIDA: float = 0.85


class VentaRegistro(TypedDict):
    id_venta: int
    categoria: str
    cantidad: int
    precio_unitario: float
    estado: str


def generar_ventas(
    cantidad_registros: int,
    seed: int = SEMILLA_DEFECTO,
) -> list[VentaRegistro]:
    """Genera un listado reproducible de ventas sintéticas válidas e inválidas."""
    if cantidad_registros < 0:
        raise ValueError("cantidad_registros no puede ser negativo")

    generador = random.Random(seed)
    ventas: list[VentaRegistro] = []

    for id_venta in range(1, cantidad_registros + 1):
        categoria = generador.choice(CATEGORIAS)
        precio_min, precio_max = RANGOS_PRECIO[categoria]
        es_valida = generador.random() < PROBABILIDAD_VALIDA

        if es_valida:
            cantidad = generador.randint(1, 10)
            precio_unitario = round(generador.uniform(precio_min, precio_max), 2)
            estado = "completada"
        else:
            tipo_invalido = generador.random()
            if tipo_invalido < 0.40:
                cantidad = generador.randint(1, 10)
                precio_unitario = round(generador.uniform(precio_min, precio_max), 2)
                estado = "anulada"
            elif tipo_invalido < 0.75:
                cantidad = generador.randint(1, 10)
                precio_unitario = round(generador.uniform(precio_min, precio_max), 2)
                estado = "pendiente"
            elif tipo_invalido < 0.88:
                cantidad = generador.randint(-3, 0)
                precio_unitario = round(generador.uniform(precio_min, precio_max), 2)
                estado = "completada"
            else:
                cantidad = generador.randint(1, 10)
                precio_unitario = round(generador.uniform(-50.0, 0.0), 2)
                estado = "completada"

        ventas.append(
            {
                "id_venta": id_venta,
                "categoria": categoria,
                "cantidad": cantidad,
                "precio_unitario": precio_unitario,
                "estado": estado,
            }
        )

    return ventas
