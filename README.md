# Predicción de TCH y %Sacarosa en caña de azúcar

Modelos de regresión para pronosticar el **rendimiento (TCH, toneladas de caña por hectárea)** y la
**sacarosa (%Sac.Caña)** de las suertes de un ingenio azucarero colombiano, a partir de su historial agronómico.

Proyecto final de **Aprendizaje Automático II** (Maestría en IA). Fue un trabajo en equipo; este
repositorio contiene **mi parte: la regresión de TCH y %Sac.Caña** (EDA, modelación, guía e informe).

## Resultados

| Variable | Modelo final | RMSE (prueba) | R² (prueba) |
|---|---|---|---|
| TCH | XGBoost afinado con Optuna | 24.04 | 0.44 |
| %Sac.Caña | XGBoost afinado con Optuna | 0.906 | 0.47 |

**Validación:** hold-out temporal 80/20 (entrenamiento 2017-01 → 2023-01; prueba 2023-02 → 2024-07) y
validación cruzada temporal de ventana creciente por año (4 pliegues). Sin particiones aleatorias,
para evitar fuga de información del futuro.

## Contenido

| Ruta | Qué hay |
|---|---|
| `notebooks/EDA_TCH_SAC_refactor_v10.ipynb` | EDA: auditoría, faltantes (MCAR/MAR/MNAR), imputación, partición temporal, análisis uni/bi/multivariado e ingeniería de características |
| `notebooks/modelacion.ipynb` | Ablación, selección de variables, OLS/Ridge/Lasso/KNN/Random Forest/XGBoost, Optuna, MICE, diagnóstico de errores, piso de ruido y benchmark |
| `docs/guia_pruebas_eda_modelado.md` | Guía de cada prueba estadística y técnica usada |
| `informe/` | [Informe de regresión](informe/Informe_regresion_TCH_sacarosa.docx) en formato IEEE, su generador (`construir_informe.py`, `hacer_figuras.py`), figuras y tablas de resultados |

## Datos

Los datos son **reales y confidenciales** (historial de suertes del ingenio), por eso **no se incluyen**.
Los notebooks esperan `data/HISTORICO_SUERTES.xlsx` en la raíz del repositorio; se publican solo
resultados agregados (tablas de métricas, SHAP, benchmarks) y figuras. No se identifica al ingenio: las zonas llevan
códigos anónimos y se retiraron las salidas con registros individuales, fincas, suelos o municipios.

## Stack

Python · pandas · scikit-learn · XGBoost · Optuna · statsmodels · SHAP · python-docx
