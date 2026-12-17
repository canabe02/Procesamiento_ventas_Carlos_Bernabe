from __future__ import annotations

import copy
from dataclasses import FrozenInstanceError
import importlib
from pathlib import Path
import sys
from typing import Any

import pytest

RAIZ_PROYECTO = Path(__file__).resolve().parents[1]
if str(RAIZ_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RAIZ_PROYECTO))

modulo_datos = importlib.import_module("03_Generador_Datos.generador_ventas")
modulo_imperativo = importlib.import_module("01_Imperativo.procesador_imperativo")
modulo_funcional = importlib.import_module("02_Funcional.procesador_funcional")

generar_ventas = modulo_datos.generar_ventas
procesar_ventas_imperativo = modulo_imperativo.procesar_ventas_imperativo
procesar_ventas_funcional_perezoso = modulo_funcional.procesar_ventas_funcional_perezoso
procesar_ventas_funcional_inmediato = modulo_funcional.procesar_ventas_funcional_inmediato
VentaProcesada = modulo_funcional.VentaProcesada
ESTADO_INICIAL = modulo_funcional.ESTADO_INICIAL
acumular_resumen = modulo_funcional.acumular_resumen
calcular_tasa_descuento = modulo_funcional.calcular_tasa_descuento
clasificar_ticket = modulo_funcional.clasificar_ticket


def _ejecutar_todos(
    ventas: list[dict[str, Any]],
    tasa_iva: float = 0.15,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    return (
        procesar_ventas_imperativo(ventas, tasa_iva=tasa_iva),
        procesar_ventas_funcional_perezoso(ventas, tasa_iva=tasa_iva),
        procesar_ventas_funcional_inmediato(ventas, tasa_iva=tasa_iva),
    )


def test_equivalencia_dataset_sintetico_500() -> None:
    """Valida equivalencia total sobre 500 registros sintéticos con seed=42."""
    ventas = generar_ventas(500, seed=42)
    res_imp, res_fp, res_fi = _ejecutar_todos(ventas)

    assert res_imp == res_fp == res_fi
    assert res_imp["total_registros_validos"] > 0
    assert (
        sum(datos["cantidad"] for datos in res_imp["por_categoria"].values())
        == res_imp["total_registros_validos"]
    )
    assert sum(res_imp["por_nivel_ticket"].values()) == res_imp["total_registros_validos"]


def test_equivalencia_lista_vacia() -> None:
    """Valida el comportamiento consistente ante una entrada vacía."""
    res_imp, res_fp, res_fi = _ejecutar_todos([])
    esperado = {
        "total_registros_validos": 0,
        "ingreso_bruto_total": 0.0,
        "descuento_total": 0.0,
        "impuesto_total": 0.0,
        "ingreso_neto_total": 0.0,
        "por_categoria": {},
        "por_nivel_ticket": {"Alto": 0, "Medio": 0, "Bajo": 0},
    }

    assert res_imp == res_fp == res_fi == esperado


def test_equivalencia_un_registro() -> None:
    """Compara contra cálculo manual exacto para un único registro válido."""
    ventas = [
        {
            "id_venta": 1,
            "categoria": "Electronica",
            "cantidad": 2,
            "precio_unitario": 150.0,
            "estado": "completada",
        }
    ]
    res_imp, res_fp, res_fi = _ejecutar_todos(ventas)

    esperado = {
        "total_registros_validos": 1,
        "ingreso_bruto_total": 300.0,
        "descuento_total": 30.0,
        "impuesto_total": 40.5,
        "ingreso_neto_total": 310.5,
        "por_categoria": {
            "Electronica": {"cantidad": 1, "ingreso_neto": 310.5},
        },
        "por_nivel_ticket": {"Alto": 0, "Medio": 1, "Bajo": 0},
    }

    assert res_imp == res_fp == res_fi == esperado


def test_valores_limite_exactos_y_exencion_iva() -> None:
    """Verifica umbrales exactos de descuento, clasificación de ticket y exención de Alimentos."""
    assert calcular_tasa_descuento(99.99) == 0.0
    assert calcular_tasa_descuento(100.0) == 0.05
    assert calcular_tasa_descuento(199.99) == 0.05
    assert calcular_tasa_descuento(200.0) == 0.10
    assert calcular_tasa_descuento(499.99) == 0.10
    assert calcular_tasa_descuento(500.0) == 0.15

    assert clasificar_ticket(149.99) == "Bajo"
    assert clasificar_ticket(150.0) == "Medio"
    assert clasificar_ticket(499.99) == "Medio"
    assert clasificar_ticket(500.0) == "Alto"

    ventas_limite = [
        {
            "id_venta": 1,
            "categoria": "Ropa",
            "cantidad": 1,
            "precio_unitario": 99.99,
            "estado": "completada",
        },
        {
            "id_venta": 2,
            "categoria": "Hogar",
            "cantidad": 1,
            "precio_unitario": 100.0,
            "estado": "completada",
        },
        {
            "id_venta": 3,
            "categoria": "Deportes",
            "cantidad": 1,
            "precio_unitario": 200.0,
            "estado": "completada",
        },
        {
            "id_venta": 4,
            "categoria": "Electronica",
            "cantidad": 1,
            "precio_unitario": 500.0,
            "estado": "completada",
        },
        {
            "id_venta": 5,
            "categoria": "Alimentos",
            "cantidad": 1,
            "precio_unitario": 600.0,
            "estado": "completada",
        },
    ]

    res_imp, res_fp, res_fi = _ejecutar_todos(ventas_limite)
    assert res_imp == res_fp == res_fi
    assert res_imp["total_registros_validos"] == 5
    assert res_imp["por_categoria"]["Alimentos"] == {"cantidad": 1, "ingreso_neto": 510.0}
    assert res_imp["por_nivel_ticket"] == {"Alto": 1, "Medio": 2, "Bajo": 2}


def test_solo_registros_invalidos() -> None:
    """Descarta ventas anuladas, pendientes o con cantidades/precios no positivos."""
    ventas_invalidas = [
        {
            "id_venta": 1,
            "categoria": "Electronica",
            "cantidad": 2,
            "precio_unitario": 120.0,
            "estado": "anulada",
        },
        {
            "id_venta": 2,
            "categoria": "Hogar",
            "cantidad": 3,
            "precio_unitario": 80.0,
            "estado": "pendiente",
        },
        {
            "id_venta": 3,
            "categoria": "Ropa",
            "cantidad": 0,
            "precio_unitario": 50.0,
            "estado": "completada",
        },
        {
            "id_venta": 4,
            "categoria": "Deportes",
            "cantidad": -2,
            "precio_unitario": 90.0,
            "estado": "completada",
        },
        {
            "id_venta": 5,
            "categoria": "Alimentos",
            "cantidad": 4,
            "precio_unitario": 0.0,
            "estado": "completada",
        },
        {
            "id_venta": 6,
            "categoria": "Alimentos",
            "cantidad": 2,
            "precio_unitario": -15.5,
            "estado": "completada",
        },
    ]

    res_imp, res_fp, res_fi = _ejecutar_todos(ventas_invalidas)
    assert res_imp == res_fp == res_fi
    assert res_imp["total_registros_validos"] == 0
    assert res_imp["ingreso_neto_total"] == 0.0
    assert res_imp["por_categoria"] == {}
    assert res_imp["por_nivel_ticket"] == {"Alto": 0, "Medio": 0, "Bajo": 0}


def test_inmutabilidad_estricta() -> None:
    """Garantiza que ningún procesador muta la entrada ni las entidades inmutables."""
    ventas = generar_ventas(100, seed=42)
    copia_original = copy.deepcopy(ventas)

    procesar_ventas_imperativo(ventas)
    assert ventas == copia_original

    procesar_ventas_funcional_perezoso(ventas)
    assert ventas == copia_original

    procesar_ventas_funcional_inmediato(ventas)
    assert ventas == copia_original

    venta_procesada = VentaProcesada(
        id_venta=1,
        categoria="Electronica",
        subtotal=200.0,
        descuento=20.0,
        impuesto=27.0,
        total_neto=207.0,
        nivel_ticket="Medio",
    )
    with pytest.raises(FrozenInstanceError):
        venta_procesada.total_neto = 999.0  # type: ignore[misc]

    nuevo_estado = acumular_resumen(ESTADO_INICIAL, venta_procesada)
    assert ESTADO_INICIAL.total_registros_validos == 0
    assert ESTADO_INICIAL.por_categoria == {}
    assert nuevo_estado.total_registros_validos == 1


def test_tasa_iva_personalizada_consistente() -> None:
    """Confirma consistencia en las tres variantes al parametrizar tasa_iva."""
    ventas = generar_ventas(120, seed=42)
    res_imp, res_fp, res_fi = _ejecutar_todos(ventas, tasa_iva=0.12)

    assert res_imp == res_fp == res_fi
    assert res_imp["impuesto_total"] > 0.0
