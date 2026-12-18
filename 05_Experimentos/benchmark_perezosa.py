from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
import csv
import gc
import importlib
import os
from pathlib import Path
import platform
import sys
import time
import tracemalloc
from typing import Any

RAIZ_PROYECTO = Path(__file__).resolve().parents[1]
if str(RAIZ_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RAIZ_PROYECTO))

modulo_datos = importlib.import_module("03_Generador_Datos.generador_ventas")
modulo_funcional = importlib.import_module("02_Funcional.procesador_funcional")

generar_ventas = modulo_datos.generar_ventas
procesar_ventas_funcional_inmediato = modulo_funcional.procesar_ventas_funcional_inmediato
procesar_ventas_funcional_perezoso = modulo_funcional.procesar_ventas_funcional_perezoso

VOLUMENES: tuple[int, ...] = (100_000, 500_000)
CORRIDAS: int = 3
SEMILLA: int = 42
RUTA_CSV: Path = RAIZ_PROYECTO / "06_Resultados" / "Mediciones_Perezosa.csv"

Procesador = Callable[[Iterable[Mapping[str, Any]]], dict[str, Any]]


def imprimir_entorno() -> None:
    """Muestra información del hardware, sistema operativo y versión de Python."""
    print("=== Entorno de Ejecución (Evaluación Perezosa vs. Inmediata) ===")
    print(f"Python: {platform.python_version()}")
    print(f"Sistema: {platform.system()} {platform.release()} ({platform.machine()})")
    print(f"Procesador: {platform.processor() or 'No reportado'}")
    print(f"Núcleos lógicos: {os.cpu_count()}")
    print()


def medir_tiempo_promedio_ms(
    procesador: Procesador,
    ventas: list[dict[str, Any]],
    corridas: int = CORRIDAS,
) -> tuple[float, dict[str, Any]]:
    """Mide el tiempo promedio de ejecución en milisegundos sin tracemalloc."""
    tiempos_ms: list[float] = []
    resultado: dict[str, Any] = {}

    for _ in range(corridas):
        gc.collect()
        inicio = time.perf_counter()
        resultado = procesador(ventas)
        fin = time.perf_counter()
        tiempos_ms.append((fin - inicio) * 1000.0)

    return sum(tiempos_ms) / len(tiempos_ms), resultado


def medir_memoria_pico_mb(
    procesador: Procesador,
    ventas: list[dict[str, Any]],
) -> float:
    """Mide la memoria pico asignada en megabytes mediante tracemalloc."""
    gc.collect()
    tracemalloc.start()
    try:
        procesador(ventas)
        _, pico_bytes = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    return pico_bytes / (1024.0 * 1024.0)


def ejecutar_benchmark_perezosa() -> list[dict[str, Any]]:
    """Compara funcional inmediato vs. perezoso y exporta Mediciones_Perezosa.csv."""
    imprimir_entorno()
    filas: list[dict[str, Any]] = []

    for volumen in VOLUMENES:
        ventas = generar_ventas(volumen, seed=SEMILLA)

        tiempo_inm_ms, res_inm = medir_tiempo_promedio_ms(
            procesar_ventas_funcional_inmediato,
            ventas,
        )
        tiempo_per_ms, res_per = medir_tiempo_promedio_ms(
            procesar_ventas_funcional_perezoso,
            ventas,
        )

        if res_inm != res_per:
            raise AssertionError(f"Discrepancia detectada en volumen {volumen}")

        memoria_inm_mb = medir_memoria_pico_mb(procesar_ventas_funcional_inmediato, ventas)
        memoria_per_mb = medir_memoria_pico_mb(procesar_ventas_funcional_perezoso, ventas)

        ahorro_pct = (
            ((memoria_inm_mb - memoria_per_mb) / memoria_inm_mb) * 100.0
            if memoria_inm_mb > 0.0
            else 0.0
        )

        fila = {
            "registros": volumen,
            "registros_validos": res_inm["total_registros_validos"],
            "tiempo_inmediato_ms": f"{tiempo_inm_ms:.4f}",
            "tiempo_perezoso_ms": f"{tiempo_per_ms:.4f}",
            "memoria_inmediato_mb": f"{memoria_inm_mb:.4f}",
            "memoria_perezoso_mb": f"{memoria_per_mb:.4f}",
            "ahorro_memoria_pct": f"{ahorro_pct:.2f}",
            "equivalencia": "OK",
        }
        filas.append(fila)

        print(
            f"n={volumen:>7,} | Inmediato={tiempo_inm_ms:>8.3f} ms ({memoria_inm_mb:>7.4f} MB) | "
            f"Perezoso={tiempo_per_ms:>8.3f} ms ({memoria_per_mb:>7.4f} MB) | "
            f"Ahorro mem={ahorro_pct:>6.2f}% | OK"
        )

        del ventas
        gc.collect()

    RUTA_CSV.parent.mkdir(parents=True, exist_ok=True)
    columnas = [
        "registros",
        "registros_validos",
        "tiempo_inmediato_ms",
        "tiempo_perezoso_ms",
        "memoria_inmediato_mb",
        "memoria_perezoso_mb",
        "ahorro_memoria_pct",
        "equivalencia",
    ]
    with RUTA_CSV.open("w", newline="", encoding="utf-8") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=columnas)
        escritor.writeheader()
        escritor.writerows(filas)

    print(f"\nResultados exportados en: {RUTA_CSV}")
    return filas


if __name__ == "__main__":
    ejecutar_benchmark_perezosa()
