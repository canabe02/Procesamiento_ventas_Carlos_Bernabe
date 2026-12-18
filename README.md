# Procesamiento de Ventas: Del Código Imperativo al Código Funcional

Proyecto comparativo de ingeniería de software en Python 3.10+ para la actividad **"Del código imperativo al código funcional"** (Opción A: Procesamiento de ventas). Contrasta una implementación imperativa secuencial frente a un pipeline funcional puro con evaluación perezosa e inmediata, validando equivalencia estricta y midiendo tiempo de ejecución y memoria pico desde `100` hasta `1,000,000` de registros.

---

## Estructura del Proyecto

```text
Procesamiento_Ventas_Carlos/
├── README.md
├── 01_Imperativo/
│   ├── __init__.py
│   └── procesador_imperativo.py
├── 02_Funcional/
│   ├── __init__.py
│   └── procesador_funcional.py
├── 03_Generador_Datos/
│   ├── __init__.py
│   └── generador_ventas.py
├── 04_Pruebas/
│   └── test_equivalencia.py
├── 05_Experimentos/
│   ├── benchmark_volumen.py
│   ├── benchmark_perezosa.py
│   └── generar_graficos.py
├── 06_Resultados/
│   ├── Mediciones.csv
│   ├── Mediciones_Perezosa.csv
│   └── Graficos/
│       ├── tiempo_vs_registros.png
│       ├── memoria_vs_registros.png
│       └── perezosa_vs_inmediata.png
└── Dependencias/
    └── requirements.txt
```

---

## Reglas de Negocio

Cada venta contiene `id_venta: int`, `categoria: str` (`"Electronica"`, `"Hogar"`, `"Ropa"`, `"Alimentos"`, `"Deportes"`), `cantidad: int`, `precio_unitario: float` y `estado: str` (`"completada"`, `"anulada"`, `"pendiente"`). Ambas implementaciones comparten la firma `(ventas, tasa_iva: float = 0.15)` y aplican reglas idénticas:

1. **Filtrado:** solo ventas con `estado == "completada"`, `cantidad > 0` y `precio_unitario > 0`.
2. **Subtotal:** `cantidad * precio_unitario`.
3. **Descuento escalonado sobre subtotal:**
   - `>= 500` → `15%`
   - `>= 200` → `10%`
   - `>= 100` → `5%`
   - `< 100` → `0%`
4. **Impuesto (IVA = 15% por defecto):** aplicado sobre `subtotal - descuento`. La categoría `"Alimentos"` está exenta (`0%`).
5. **Total neto:** `(subtotal - descuento) + impuesto`.
6. **Clasificación de ticket:** `"Alto"` (`>= 500`), `"Medio"` (`150 <= total_neto < 500`), `"Bajo"` (`< 150`).
7. **Consolidación:** diccionario con `total_registros_validos`, `ingreso_bruto_total`, `descuento_total`, `impuesto_total`, `ingreso_neto_total` (redondeados a 2 decimales al final), `por_categoria` (`cantidad` de transacciones válidas e `ingreso_neto` redondeado a 2 decimales) y `por_nivel_ticket` (`Alto`, `Medio`, `Bajo`).

---

## Conceptos Funcionales Integrados (`02_Funcional/procesador_funcional.py`)

| # | Concepto | Implementación |
|---|---|---|
| 1 | Funciones puras | `es_venta_valida`, `calcular_tasa_descuento`, `clasificar_ticket`, `transformar_venta`, `acumular_resumen`, `formatear_resumen` |
| 2 | Inmutabilidad | `@dataclass(frozen=True, slots=True)` en `VentaProcesada`, `ResumenCategoria` y `EstadoConsolidado`; copias superficiales ligeras en `acumular_resumen` sin mutar la entrada |
| 3 | Función de orden superior | `aplicar_pipeline(datos, *etapas)` y `componer(*etapas)` |
| 4 | `map` | Transformación perezosa (`partial(map, transformar)`) e inmediata (`list(map(...))`) |
| 5 | `filter` | Filtrado perezoso (`partial(filter, es_venta_valida)`) e inmediato (`list(filter(...))`) |
| 6 | `functools.reduce` | Consolidación inmutable en `consolidar_ventas` y encadenamiento en `aplicar_pipeline` |
| 7 | Closure | `crear_calculador_impuesto(tasa_iva, categorias_exentas)` |
| 8 | Generadores (`yield`) | `generar_flujo_ventas(ventas)` emitiendo registros bajo demanda |
| 9 | Composición de funciones | Ensamblaje declarativo del pipeline con `componer(...)` en `procesar_ventas_funcional_perezoso` y `procesar_ventas_funcional_inmediato` |

---

## Resultados Experimentales

**Entorno de ejecución:** Python `3.13.17` | Windows 11 (`AMD64`) | `Intel64 Family 6 Model 140 Stepping 1, GenuineIntel` (8 núcleos lógicos) | `seed=42` | 3 corridas promedio con `time.perf_counter()` y medición separada de memoria pico con `tracemalloc` + `gc.collect()`.

### 1. Benchmark de Volumen: Imperativo vs. Funcional Perezoso (`06_Resultados/Mediciones.csv`)

| Registros | Válidos | Tiempo Imperativo (ms) | Tiempo Funcional (ms) | Memoria Imperativo (MB) | Memoria Funcional (MB) | Equivalencia |
|---:|---:|---:|---:|---:|---:|:---:|
| 100 | 80 | 0.0679 | 0.3518 | 0.0031 | 0.0141 | OK |
| 1,000 | 848 | 0.4566 | 3.7184 | 0.0032 | 0.0142 | OK |
| 10,000 | 8,534 | 4.5263 | 35.0433 | 0.0034 | 0.0145 | OK |
| 100,000 | 85,149 | 44.5496 | 354.5907 | 0.0034 | 0.0145 | OK |
| 1,000,000 | 850,204 | 472.0674 | 4048.7045 | 0.0034 | 0.0145 | OK |

### 2. Evaluación Funcional: Inmediata vs. Perezosa (`06_Resultados/Mediciones_Perezosa.csv`)

| Registros | Válidos | Tiempo Inmediato (ms) | Tiempo Perezoso (ms) | Memoria Inmediato (MB) | Memoria Perezoso (MB) | Ahorro Memoria (%) | Equivalencia |
|---:|---:|---:|---:|---:|---:|---:|:---:|
| 100,000 | 85,149 | 368.4462 | 365.0573 | 15.9160 | 0.0145 | 99.91% | OK |
| 500,000 | 425,302 | 1994.8576 | 1929.1275 | 79.7521 | 0.0145 | 99.98% | OK |

### 3. Hallazgos Clave

- **Equivalencia determinista:** todas las ejecuciones (pruebas unitarias y volúmenes hasta `1,000,000`) producen resultados bit a bit idénticos entre las variantes imperativa, funcional perezosa y funcional inmediata.
- **Escalabilidad temporal:** ambos paradigmas escalan linealmente (`O(n)`). La versión imperativa resulta ~8x más rápida en CPython al evitar la sobrecarga de llamadas a funciones por registro e instanciación de entidades inmutables (`VentaProcesada`, `EstadoConsolidado`).
- **Memoria constante (`O(1)`) con evaluación perezosa:** el pipeline funcional perezoso mantiene una huella pico constante de `0.0145 MB` independientemente de procesar `10,000`, `100,000` o `1,000,000` de registros.
- **Impacto de listas intermedias:** materializar `list(filter(...))` y `list(map(...))` eleva la memoria pico linealmente hasta `15.9160 MB` (100k) y `79.7521 MB` (500k), mientras que la evaluación perezosa ahorra **99.91%–99.98%** de memoria pico y además reduce ligeramente el tiempo total.

### Gráficos Generados (300 dpi)

- `06_Resultados/Graficos/tiempo_vs_registros.png`
- `06_Resultados/Graficos/memoria_vs_registros.png`
- `06_Resultados/Graficos/perezosa_vs_inmediata.png`

---

## Guía de Ejecución (Windows PowerShell)

```powershell
# 1. Activar entorno virtual (si aún no está activo)
.\.venv\Scripts\Activate.ps1

# 2. Instalar dependencias (opcional si ya están instaladas)
pip install -r Dependencias/requirements.txt

# 3. Ejecutar suite de pruebas unitarias
pytest -v 04_Pruebas/test_equivalencia.py

# 4. Ejecutar benchmarks y regenerar gráficos
python 05_Experimentos/benchmark_volumen.py
python 05_Experimentos/benchmark_perezosa.py
python 05_Experimentos/generar_graficos.py
```
