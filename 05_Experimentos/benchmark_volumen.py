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
modulo_imperativo = importlib.import_module("01_Imperativo.procesador_imperativo")
modulo_funcional = importlib.import_module("02_Funcional.procesador_funcional")

generar_ventas = modulo_datos.generar_ventas
procesar_ventas_imperativo = modulo_imperativo.procesar_ventas_imperativo
procesar_ventas_funcional_perezoso = modulo_funcional.procesar_ventas_funcional_perezoso

VOLUMENES: tuple[int, ...] = (100, 1_000, 10_000, 100_000, 1_000_000)
CORRIDAS: int = 3
SEMILLA: int = 42
RUTA_CSV: Path = RAIZ_PROYECTO / "06_Resultados" / "Mediciones.csv"

Procesador = Callable[[Iterable[Mapping[str, Any]]], dict[str, Any]]


def imprimir_entorno() -> None:
    """Muestra información del hardware, sistema operativo y versión de Python."""
    print("=== Entorno de Ejecución ===")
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


def ejecutar_benchmark() -> list[dict[str, Any]]:
    """Ejecuta las mediciones por volumen y exporta 06_Resultados/Mediciones.csv."""
    imprimir_entorno()
    filas: list[dict[str, Any]] = []

    for volumen in VOLUMENES:
        ventas = generar_ventas(volumen, seed=SEMILLA)

        tiempo_imp_ms, res_imp = medir_tiempo_promedio_ms(procesar_ventas_imperativo, ventas)
        tiempo_fun_ms, res_fun = medir_tiempo_promedio_ms(
            procesar_ventas_funcional_perezoso,
            ventas,
        )

        if res_imp != res_fun:
            raise AssertionError(f"Discrepancia detectada en volumen {volumen}")

        memoria_imp_mb = medir_memoria_pico_mb(procesar_ventas_imperativo, ventas)
        memoria_fun_mb = medir_memoria_pico_mb(procesar_ventas_funcional_perezoso, ventas)

        fila = {
            "registros": volumen,
            "registros_validos": res_imp["total_registros_validos"],
            "tiempo_imperativo_ms": f"{tiempo_imp_ms:.4f}",
            "tiempo_funcional_ms": f"{tiempo_fun_ms:.4f}",
            "memoria_imperativo_mb": f"{memoria_imp_mb:.4f}",
            "memoria_funcional_mb": f"{memoria_fun_mb:.4f}",
            "equivalencia": "OK",
        }
        filas.append(fila)

        print(
            f"n={volumen:>9,} | válidos={res_imp['total_registros_validos']:>7,} | "
            f"Imp={tiempo_imp_ms:>9.3f} ms ({memoria_imp_mb:.4f} MB) | "
            f"Fun={tiempo_fun_ms:>9.3f} ms ({memoria_fun_mb:.4f} MB) | OK"
        )

        del ventas
        gc.collect()

    RUTA_CSV.parent.mkdir(parents=True, exist_ok=True)
    columnas = [
        "registros",
        "registros_validos",
        "tiempo_imperativo_ms",
        "tiempo_funcional_ms",
        "memoria_imperativo_mb",
        "memoria_funcional_mb",
        "equivalencia",
    ]
    with RUTA_CSV.open("w", newline="", encoding="utf-8") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=columnas)
        escritor.writeheader()
        escritor.writerows(filas)

    print(f"\nResultados exportados en: {RUTA_CSV}")
    return filas


if __name__ == "__main__":
    ejecutar_benchmark()
