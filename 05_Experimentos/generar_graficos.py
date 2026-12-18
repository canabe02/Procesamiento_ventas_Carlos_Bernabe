from __future__ import annotations

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

RAIZ_PROYECTO = Path(__file__).resolve().parents[1]
DIR_RESULTADOS = RAIZ_PROYECTO / "06_Resultados"
DIR_GRAFICOS = DIR_RESULTADOS / "Graficos"
CSV_VOLUMEN = DIR_RESULTADOS / "Mediciones.csv"
CSV_PEREZOSA = DIR_RESULTADOS / "Mediciones_Perezosa.csv"

DPI = 300
COLOR_IMPERATIVO = "#1F6FEB"
COLOR_FUNCIONAL = "#E05A2B"
COLOR_INMEDIATO = "#D9383A"
COLOR_PEREZOSO = "#238636"


def leer_csv(ruta: Path) -> list[dict[str, str]]:
    """Lee un archivo CSV en UTF-8 y retorna sus filas como diccionarios."""
    with ruta.open("r", newline="", encoding="utf-8") as archivo:
        return list(csv.DictReader(archivo))


def formatear_volumen(valor: int) -> str:
    """Formatea conteos de registros para etiquetas compactas en ejes."""
    if valor >= 1_000_000:
        return f"{valor // 1_000_000}M"
    if valor >= 1_000:
        return f"{valor // 1_000}k"
    return str(valor)


def graficar_tiempo_vs_registros(filas: list[dict[str, str]]) -> Path:
    """Genera el gráfico de tiempo promedio de ejecución vs. volumen de registros."""
    registros = [int(f["registros"]) for f in filas]
    t_imp = [float(f["tiempo_imperativo_ms"]) for f in filas]
    t_fun = [float(f["tiempo_funcional_ms"]) for f in filas]
    etiquetas_x = [formatear_volumen(r) for r in registros]
    posiciones = list(range(len(registros)))

    fig, ax = plt.subplots(figsize=(9, 5.4))
    ax.plot(
        posiciones,
        t_imp,
        marker="o",
        linewidth=2.2,
        markersize=7,
        color=COLOR_IMPERATIVO,
        label="Imperativo",
    )
    ax.plot(
        posiciones,
        t_fun,
        marker="s",
        linewidth=2.2,
        markersize=7,
        color=COLOR_FUNCIONAL,
        label="Funcional (perezoso)",
    )

    ax.set_yscale("log")
    ax.set_xticks(posiciones, etiquetas_x)
    ax.set_xlabel("Cantidad de registros procesados", fontsize=11, fontweight="bold")
    ax.set_ylabel("Tiempo promedio (ms, escala log)", fontsize=11, fontweight="bold")
    ax.set_title(
        "Tiempo de Ejecución vs. Volumen de Registros (Imperativo vs. Funcional)",
        fontsize=12,
        fontweight="bold",
        pad=14,
    )
    ax.grid(True, which="both", linestyle="--", alpha=0.35)
    ax.legend(frameon=True, fontsize=10)

    for idx, (vi, vf) in enumerate(zip(t_imp, t_fun)):
        ax.annotate(
            f"{vi:.2f} ms",
            (idx, vi),
            textcoords="offset points",
            xytext=(0, -15),
            ha="center",
            fontsize=8.5,
            color=COLOR_IMPERATIVO,
        )
        ax.annotate(
            f"{vf:.2f} ms",
            (idx, vf),
            textcoords="offset points",
            xytext=(0, 9),
            ha="center",
            fontsize=8.5,
            color=COLOR_FUNCIONAL,
        )

    ax.margins(x=0.1, y=0.25)
    ruta_salida = DIR_GRAFICOS / "tiempo_vs_registros.png"
    fig.tight_layout()
    fig.savefig(ruta_salida, dpi=DPI, bbox_inches="tight")
    plt.close(fig)
    return ruta_salida


def graficar_memoria_vs_registros(filas: list[dict[str, str]]) -> Path:
    """Genera el gráfico de memoria pico asignada vs. volumen de registros."""
    registros = [int(f["registros"]) for f in filas]
    m_imp = [float(f["memoria_imperativo_mb"]) for f in filas]
    m_fun = [float(f["memoria_funcional_mb"]) for f in filas]
    etiquetas_x = [formatear_volumen(r) for r in registros]
    posiciones = list(range(len(registros)))

    fig, ax = plt.subplots(figsize=(9, 5.4))
    ax.plot(
        posiciones,
        m_imp,
        marker="o",
        linewidth=2.2,
        markersize=7,
        color=COLOR_IMPERATIVO,
        label="Imperativo",
    )
    ax.plot(
        posiciones,
        m_fun,
        marker="s",
        linewidth=2.2,
        markersize=7,
        color=COLOR_FUNCIONAL,
        label="Funcional (perezoso)",
    )

    ax.set_xticks(posiciones, etiquetas_x)
    ax.set_xlabel("Cantidad de registros procesados", fontsize=11, fontweight="bold")
    ax.set_ylabel("Memoria pico tracemalloc (MB)", fontsize=11, fontweight="bold")
    ax.set_title(
        "Memoria Pico vs. Volumen de Registros (Imperativo vs. Funcional Perezoso)",
        fontsize=12,
        fontweight="bold",
        pad=14,
    )
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.legend(frameon=True, fontsize=10)

    max_mem = max(max(m_imp), max(m_fun), 0.01)
    ax.set_ylim(0, max_mem * 1.35)

    for idx, (mi, mf) in enumerate(zip(m_imp, m_fun)):
        offset_i = -14 if mi <= mf else 9
        offset_f = 9 if mf >= mi else -14
        ax.annotate(
            f"{mi:.4f} MB",
            (idx, mi),
            textcoords="offset points",
            xytext=(0, offset_i),
            ha="center",
            fontsize=8.5,
            color=COLOR_IMPERATIVO,
        )
        ax.annotate(
            f"{mf:.4f} MB",
            (idx, mf),
            textcoords="offset points",
            xytext=(0, offset_f),
            ha="center",
            fontsize=8.5,
            color=COLOR_FUNCIONAL,
        )

    ax.margins(x=0.1)
    ruta_salida = DIR_GRAFICOS / "memoria_vs_registros.png"
    fig.tight_layout()
    fig.savefig(ruta_salida, dpi=DPI, bbox_inches="tight")
    plt.close(fig)
    return ruta_salida


def graficar_perezosa_vs_inmediata(filas: list[dict[str, str]]) -> Path:
    """Genera el gráfico comparativo de tiempo y memoria: inmediato vs. perezoso."""
    registros = [int(f["registros"]) for f in filas]
    etiquetas_x = [f"{r:,} reg." for r in registros]
    t_inm = [float(f["tiempo_inmediato_ms"]) for f in filas]
    t_per = [float(f["tiempo_perezoso_ms"]) for f in filas]
    m_inm = [float(f["memoria_inmediato_mb"]) for f in filas]
    m_per = [float(f["memoria_perezoso_mb"]) for f in filas]

    posiciones = list(range(len(registros)))
    ancho = 0.34
    pos_izq = [p - ancho / 2 for p in posiciones]
    pos_der = [p + ancho / 2 for p in posiciones]

    fig, (ax_tiempo, ax_memoria) = plt.subplots(1, 2, figsize=(11.5, 5.2))

    barras_ti = ax_tiempo.bar(
        pos_izq,
        t_inm,
        width=ancho,
        color=COLOR_INMEDIATO,
        label="Funcional inmediato",
    )
    barras_tp = ax_tiempo.bar(
        pos_der,
        t_per,
        width=ancho,
        color=COLOR_PEREZOSO,
        label="Funcional perezoso",
    )
    ax_tiempo.set_xticks(posiciones, etiquetas_x)
    ax_tiempo.set_ylabel("Tiempo promedio (ms)", fontsize=10.5, fontweight="bold")
    ax_tiempo.set_title("Tiempo de Ejecución", fontsize=11.5, fontweight="bold")
    ax_tiempo.grid(True, axis="y", linestyle="--", alpha=0.35)
    ax_tiempo.legend(frameon=True, fontsize=9.5)
    ax_tiempo.set_ylim(0, max(max(t_inm), max(t_per)) * 1.22)

    for barra in barras_ti:
        altura = barra.get_height()
        ax_tiempo.annotate(
            f"{altura:.1f} ms",
            (barra.get_x() + barra.get_width() / 2, altura),
            textcoords="offset points",
            xytext=(0, 5),
            ha="center",
            fontsize=8.5,
        )
    for barra in barras_tp:
        altura = barra.get_height()
        ax_tiempo.annotate(
            f"{altura:.1f} ms",
            (barra.get_x() + barra.get_width() / 2, altura),
            textcoords="offset points",
            xytext=(0, 5),
            ha="center",
            fontsize=8.5,
        )

    barras_mi = ax_memoria.bar(
        pos_izq,
        m_inm,
        width=ancho,
        color=COLOR_INMEDIATO,
        label="Funcional inmediato",
    )
    barras_mp = ax_memoria.bar(
        pos_der,
        m_per,
        width=ancho,
        color=COLOR_PEREZOSO,
        label="Funcional perezoso",
    )
    ax_memoria.set_xticks(posiciones, etiquetas_x)
    ax_memoria.set_ylabel("Memoria pico tracemalloc (MB)", fontsize=10.5, fontweight="bold")
    ax_memoria.set_title("Memoria Pico Asignada", fontsize=11.5, fontweight="bold")
    ax_memoria.grid(True, axis="y", linestyle="--", alpha=0.35)
    ax_memoria.legend(frameon=True, fontsize=9.5)
    ax_memoria.set_ylim(0, max(max(m_inm), max(m_per)) * 1.22)

    for barra in barras_mi:
        altura = barra.get_height()
        ax_memoria.annotate(
            f"{altura:.2f} MB",
            (barra.get_x() + barra.get_width() / 2, altura),
            textcoords="offset points",
            xytext=(0, 5),
            ha="center",
            fontsize=8.5,
        )
    for barra in barras_mp:
        altura = barra.get_height()
        ax_memoria.annotate(
            f"{altura:.4f} MB",
            (barra.get_x() + barra.get_width() / 2, altura),
            textcoords="offset points",
            xytext=(0, 5),
            ha="center",
            fontsize=8.5,
        )

    fig.suptitle(
        "Evaluación Funcional: Inmediata (Listas Intermedias) vs. Perezosa (Generadores)",
        fontsize=12.5,
        fontweight="bold",
        y=1.02,
    )
    ruta_salida = DIR_GRAFICOS / "perezosa_vs_inmediata.png"
    fig.tight_layout()
    fig.savefig(ruta_salida, dpi=DPI, bbox_inches="tight")
    plt.close(fig)
    return ruta_salida


def generar_todos_los_graficos() -> None:
    """Genera los tres gráficos PNG a 300 dpi a partir de los CSV de mediciones."""
    DIR_GRAFICOS.mkdir(parents=True, exist_ok=True)
    filas_volumen = leer_csv(CSV_VOLUMEN)
    filas_perezosa = leer_csv(CSV_PEREZOSA)

    rutas = [
        graficar_tiempo_vs_registros(filas_volumen),
        graficar_memoria_vs_registros(filas_volumen),
        graficar_perezosa_vs_inmediata(filas_perezosa),
    ]
    for ruta in rutas:
        print(f"Gráfico generado: {ruta}")


if __name__ == "__main__":
    generar_todos_los_graficos()
