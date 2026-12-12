"""Dibuja las figuras del informe a partir de datos_figuras.pkl (lo exporta modelacion.ipynb, sección 11).

Formato de la plantilla: una columna, sin título dentro de la imagen (el pie va en el documento), etiquetas (a) y (b) como parte del
dibujo, decimales con punto, 300 dpi. Uso (desde informe/):  python hacer_figuras.py
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

AQUI = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(AQUI, "figuras")
os.makedirs(FIG, exist_ok=True)
datos = pd.read_pickle(os.path.join(AQUI, "datos_figuras.pkl"))

plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "Liberation Serif", "DejaVu Serif"],
                     "font.size": 8, "axes.labelsize": 8, "xtick.labelsize": 7.5, "ytick.labelsize": 7.5, "legend.fontsize": 7.5,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": False, "savefig.dpi": 300})
ANCHO = 14.0 / 2.54                                        # ancho de las figuras del apéndice (pulgadas)
ANCHO_C = 12.5 / 2.54                                      # ancho de las figuras del cuerpo
ANCHO_1 = 11.0 / 2.54                                      # ancho de la Fig. 1
OBJ = ["TCH", "%Sac.Caña"]
UNIDAD = {"TCH": "t/ha", "%Sac.Caña": "%"}
NOMBRE = {"TCH": "TCH", "%Sac.Caña": "Sacarosa"}
ETIQ = {
    "Edad Ult Cos": "Edad de cosecha", "Cod.Estado #": "Número de corte", "Variedad": "Variedad", "Dist Km": "Distancia al ingenio",
    "Area Neta": "Área neta", "Suelo": "Suelo", "Cerca de": "Municipio cercano", "Tenencia": "Tenencia", "Zona": "Zona",
    "T.Corte": "Tipo de corte", "Tipo Quema": "Tipo de quema", "aplico_madurante": "Aplicó madurante",
    "Lluvias (2 Meses Ant.)": "Lluvia 2 meses previos", "Lluvias 0 -3": "Lluvia 0-3 meses", "Lluvias tres a seis": "Lluvia 3-6 meses",
    "Lluvias seis a nueve": "Lluvia 6-9 meses", "tch_media_hacienda": "TCH medio histórico de la hacienda",
    "tch_media_lote": "TCH medio histórico del lote", "tch_corte_anterior": "TCH del corte anterior",
    "tch_zona_3m": "TCH de la zona (3 meses previos)", "tch_zona_1m": "TCH de la zona (mes previo)",
    "tch_hacienda_3m": "TCH de la hacienda (3 meses previos)", "sac_media_hacienda": "Sacarosa media histórica de la hacienda",
    "sac_media_lote": "Sacarosa media histórica del lote", "sac_zona_1m": "Sacarosa de la zona (mes previo)",
    "semanas_madurante": "Semanas desde el madurante", "mes_sin": "Mes de cosecha (seno)", "mes_cos": "Mes de cosecha (coseno)",
    "anios_desde_siembra": "Años desde la siembra", "dosis_madurante": "Dosis de madurante", "producto_madurante": "Producto madurante",
    "DDUlt.Riego": "Días desde el último riego", "lluvia_sin_registro": "Lluvia sin registro",
}


def rotulo(ax, letra):
    """(a), (b) sobre la esquina superior izquierda del eje, fuera del área de datos."""
    ax.text(0.0, 1.03, f"({letra})", transform=ax.transAxes, fontweight="bold", va="bottom", ha="left")


def guardar(fig, nombre):
    fig.savefig(os.path.join(FIG, f"{nombre}.png"), bbox_inches="tight")
    plt.close(fig)
    print("figura:", nombre)


# Fig. 1: valor real frente a predicho en la prueba (XGBoost afinado)
fig, axes = plt.subplots(1, 2, figsize=(ANCHO_1, 0.5 * ANCHO_1))
for ax, letra, o in zip(axes, "ab", OBJ):
    d = datos["real_pred"][o]
    y, pred = d["real"], d["pred"]
    ax.scatter(pred, y, s=4, alpha=0.25, linewidths=0, color="#1f77b4")
    lim = [min(y.min(), pred.min()), max(y.max(), pred.max())]
    ax.plot(lim, lim, "--", color="red", linewidth=1)
    ax.set(xlim=lim, ylim=lim, xlabel=f"{NOMBRE[o]} predicho ({UNIDAD[o]})", ylabel=f"{NOMBRE[o]} real ({UNIDAD[o]})")
    ax.set_aspect("equal", "box")
    ax.grid(alpha=0.25)
    ax.text(0.97, 0.04, f"RMSE = {d['rmse']:.2f}\nR² = {d['r2']:.2f}", transform=ax.transAxes, ha="right", va="bottom")
    rotulo(ax, letra)
plt.tight_layout()
guardar(fig, "fig1_real_vs_predicho")

# Fig. 2: importancia de las variables (SHAP medio absoluto por variable original). Paneles apilados: las etiquetas son largas.
CORTA = {"tch_media_hacienda": "TCH histórico de la hacienda", "tch_media_lote": "TCH histórico del lote",
         "sac_media_hacienda": "Sacarosa histórica de la hacienda", "tch_zona_3m": "TCH de la zona (3 meses previos)"}
fig, axes = plt.subplots(2, 1, figsize=(ANCHO_C, 0.54 * ANCHO_C))
for ax, letra, o in zip(axes, "ab", OBJ):
    top = datos["shap"][o].head(7)[::-1]
    ax.barh([CORTA.get(v, ETIQ.get(v, v)) for v in top.index], top.values, color="#1f77b4", height=0.7)
    ax.set_xlabel(f"Importancia media |SHAP| ({UNIDAD[o]})")
    ax.tick_params(axis="y", labelsize=7.5)
    ax.grid(axis="x", alpha=0.25)
    rotulo(ax, letra)
plt.tight_layout(h_pad=1.0)
guardar(fig, "fig2_importancia_shap")

# Fig. A2: residual medio por mes de cosecha, con banda de ±2 errores estándar (predicciones fuera de muestra)
fig, axes = plt.subplots(1, 2, figsize=(ANCHO, 0.42 * ANCHO))
for ax, letra, o in zip(axes, "ab", OBJ):
    s = datos["residual_mes"][o]
    ee = s["std"] / np.sqrt(s["size"])
    ax.plot(s.index, s["mean"], "-", linewidth=0.9)
    ax.fill_between(s.index, s["mean"] - 2 * ee, s["mean"] + 2 * ee, alpha=0.25)
    ax.axhline(0, color="red", linewidth=0.8)
    ax.xaxis.set_major_locator(mdates.YearLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.set(xlabel="Mes de cosecha", ylabel=f"Residual medio ({UNIDAD[o]})")
    ax.grid(alpha=0.25)
    rotulo(ax, letra)
plt.tight_layout()
guardar(fig, "fig3_residual_mes_anio")

# Fig. A1: curva de aprendizaje (leyenda común debajo de los dos paneles)
fig, axes = plt.subplots(1, 2, figsize=(ANCHO, 0.44 * ANCHO))
for ax, letra, o in zip(axes, "ab", OBJ):
    for modelo, color in (("XGBoost", "tab:blue"), ("Lasso", "tab:orange")):
        t = datos["curvas"][(o, modelo)]
        x = t["Filas de entrenamiento (media)"]
        ax.plot(x, t["RMSE validación"], "o-", color=color, markersize=3, label=f"{modelo}: validación")
        ax.plot(x, t["RMSE entrenamiento"], "o--", color=color, alpha=0.55, markersize=3, label=f"{modelo}: entrenamiento")
    ax.set(xlabel="Filas de entrenamiento", ylabel=f"RMSE ({UNIDAD[o]})")
    ax.grid(alpha=0.25)
    rotulo(ax, letra)
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, loc="lower center", ncol=4, frameon=False, bbox_to_anchor=(0.5, -0.06))
plt.tight_layout()
guardar(fig, "figA1_curva_aprendizaje")
