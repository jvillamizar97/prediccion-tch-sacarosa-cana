# Guía de pruebas: EDA y modelamiento de TCH y %Sac.Caña

Guía de estudio de todas las pruebas usadas en el proyecto. Para cada una: **qué pregunta responde**, **cómo funciona**, **cómo se lee** y **qué encontramos**. La columna *Dónde* indica la sección del notebook.

- EDA: `notebook/EDA_TCH_SAC_refactor_v10.ipynb`
- Modelamiento: `notebook/modelacion.ipynb`

---

## Índice

- [Parte A. EDA](#parte-a-eda)
  - [A1. Calidad de los datos](#a1-calidad-de-los-datos)
  - [A2. Valores faltantes](#a2-valores-faltantes)
  - [A3. Partición y fuga de información](#a3-partición-y-fuga-de-información)
  - [A4. Univariado](#a4-univariado)
  - [A5. Bivariado](#a5-bivariado)
  - [A6. Multivariado](#a6-multivariado)
  - [A7. Ingeniería de características](#a7-ingeniería-de-características)
- [Parte B. Modelamiento](#parte-b-modelamiento)
  - [B1. Validación y métricas](#b1-validación-y-métricas)
  - [B2. Qué variables ayudan](#b2-qué-variables-ayudan)
  - [B3. Optimización](#b3-optimización)
  - [B4. Interpretación](#b4-interpretación)
  - [B5. Sensibilidad a la imputación](#b5-sensibilidad-a-la-imputación)
  - [B6. Diagnóstico de los errores](#b6-diagnóstico-de-los-errores)
  - [B7. Cuánto margen queda](#b7-cuánto-margen-queda)
- [Parte C. El hilo completo](#parte-c-el-hilo-completo)
- [Parte D. Para la sustentación](#parte-d-para-la-sustentación)

---

# Parte A. EDA

## A1. Calidad de los datos

### Escalas de medición
*Dónde: EDA 1.1*

- **Pregunta:** ¿qué operaciones tienen sentido con cada variable?
- **Cómo funciona:** cada variable se clasifica como:
  - **Nominal:** categorías sin orden (Variedad, Zona).
  - **Ordinal:** con orden, pero sin distancias iguales (número de corte).
  - **Intervalo / razón:** números con distancias reales (TCH). En razón, además, el 0 es real.
- **Cómo se lee:** nominal → solo frecuencias, moda y chi²; ordinal → además mediana, percentiles y Spearman; razón → todo (media, desviación, Pearson).
- **Hallazgo:** `Tenencia` y `Destino 1=Semilla` son códigos nominales guardados como números: promediarlos no tiene sentido, se tratan como categóricas.

### Duplicados, centinelas y valores imposibles
*Dónde: EDA 1.1*

- **Pregunta:** ¿hay datos repetidos, falsos o absurdos?
- **Cómo funciona:** se buscan filas repetidas, **códigos centinela** (valores que significan "vacío": −999, `'999'`, `"NA"`), categorías mal escritas y valores fuera del rango físico.
- **Hallazgo:** sin duplicados; `Codigo Estacion = '999'` → vacío; `z5` → `Z5`; `Oscilacion Temp Ciclo` era una copia de `Temp. Media Ciclo`; extremos plausibles (edades de 1 a 78 meses, áreas de 0,004 ha) que se conservan.

### Faltantes disfrazados
*Dónde: EDA 1.1*

- **Pregunta:** ¿hay ceros que en realidad significan "no registrado"?
- **Cómo funciona:** se contrasta el dato con **otra fuente** o con la lógica del negocio.
- **Hallazgo (el más importante de calidad):** el 36,8% de los registros tiene lluvia = 0 en **las 6 ventanas a la vez** (12 meses sin una gota en el Valle del Cauca). En esos mismos registros la API de clima marca ~1.143 mm; el 97% tiene además riego = 0; se concentran en ciertas tenencias, y 500 haciendas tienen lluvia 0 en **todos** sus registros. Son haciendas sin pluviómetro registrado → las lluvias pasan a vacío y se crea la bandera `lluvia_sin_registro`.

---

## A2. Valores faltantes

### % de nulos e impacto de `dropna`
*Dónde: EDA 3.1*

- **Cómo funciona:** % de vacíos por columna y cuántas filas quedarían si se borrara toda fila con algún vacío.
- **Hallazgo:** con todas las columnas no queda ninguna fila; con los predictores candidatos queda el 37%. Borrar no es opción.

### Mapa del patrón de ausencia
*Dónde: EDA 3.7*

- **Pregunta:** ¿cómo están distribuidos los huecos?
- **Cómo funciona:** matriz filas × columnas pintada donde falta el dato. Formas típicas:

| Patrón | Qué es |
|---|---|
| Univariado | Falta en una sola columna |
| Por unidad | Registros casi vacíos |
| Monótono | Escalonado: si falta A, faltan B y C |
| General | Disperso |
| Emparejamiento de archivos | Falta porque el dato viene de otra fuente que no cubre a todos |

- **Hallazgo:** general (1.602 combinaciones) y por bloques; el clima falta por **emparejamiento de archivos** (la API solo cubre desde 2022). Ningún registro está casi vacío.

### MCAR, MAR y MNAR
*Dónde: EDA 3.7*

- **Pregunta:** ¿**por qué** falta el dato? Eso decide si imputar o borrar sesga los resultados.

| Mecanismo | Qué significa | Ejemplo | ¿Se puede probar? |
|---|---|---|---|
| **MCAR** | Falta por azar puro | Un formulario que se perdió | Sí |
| **MAR** | Depende de otras variables **observadas** | Falta más en ciertas zonas o años | Sí |
| **MNAR** | Depende **del propio valor** que falta | No se registra el fertilizante porque no se aplicó | No: se argumenta con el negocio |

- **Hallazgo:** ninguna variable es MCAR; casi todas son MAR (dependen del riego, la tenencia, la distancia).

### Prueba t de Welch y d de Cohen
*Dónde: EDA 3.7*

- **Pregunta:** ¿el grupo con datos faltantes es distinto del grupo completo?
- **Cómo funciona:** se crea un indicador (1 = falta, 0 = no falta) y se compara el **promedio** de otra variable numérica entre los dos grupos.
  - **t de Welch:** ¿la diferencia es estadísticamente significativa? (no asume varianzas iguales).
  - **d de Cohen:** ¿la diferencia es **grande**? Es la diferencia de medias dividida por la desviación estándar. ≥ 0,2 = efecto real; ≥ 0,8 = grande.
- **Por qué los dos:** con 21.000 filas **todo** sale significativo (p < 0,05), incluso diferencias insignificantes. **El p-valor dice si hay diferencia; el tamaño de efecto dice si importa.**

### Chi² y V de Cramér
*Dónde: EDA 3.7 y 5.6*

- **Cómo funciona:** el **chi²** compara la tabla cruzada real con la que habría si las variables fueran independientes. La **V de Cramér** lo convierte en una escala de 0 (independientes) a 1 (una determina a la otra).
- **Usos:** (1) mecanismo de faltantes en categóricas; (2) redundancia entre categóricas.
- **Hallazgo:** `Destino 1=Semilla` × `Tipo Quema` = 1,00 (son la misma información) → se excluye `Destino`. `Zona` × `Cerca de` = 0,58 (geografía redundante).

### Tratamientos de los faltantes
*Dónde: EDA 4.1, 4.2 y 4.3*

| Tratamiento | Cómo funciona | Dónde se usó |
|---|---|---|
| Descartar la variable | Si falta 57–97%, imputar sería inventar | Fertilizantes (dosis), clima API, `%Infest.Diatrea`, `D.S.`, `Edad.Precosecha` |
| Dummy de "no aplicó" | El vacío es información: **cero estructural** | `aplico_riego`, `aplico_madurante`, `aplico_fertilizante` |
| Categoría `DESCONOCIDO` | El vacío se vuelve una categoría | `Suelo`, `Cerca de` |
| Mediana | Rellenar con el valor del medio | Solo donde falta < 0,2% |
| **Bandera** (método del indicador) | Columna 0/1 "faltaba"; el modelo aprende que el grupo es distinto | `lluvia_sin_registro` |

**¿Por qué no MICE como solución principal?** MICE (imputación múltiple) supone MAR y que las otras variables predicen bien el valor faltante. En los bloques grandes falta la mayor parte del dato; en las lluvias falta la hacienda completa. Se usó MICE como **análisis de sensibilidad** (ver B5).

### Validación antes y después de imputar
*Dónde: EDA 5.14*

- **Cómo funciona:** se comparan media, desviación, asimetría y correlaciones antes y después de rellenar.
- **Hallazgo:** donde falta < 0,2% no cambia nada; en las lluvias (33% imputado) la mediana **reduce la variabilidad 18%** y crea un pico artificial → por eso llevan bandera y se hizo la sensibilidad con MICE.

---

## A3. Partición y fuga de información

*Dónde: EDA 2.4, 4.4 y 4.5*

- **Fuga de información (data leakage):** usar información que no se conoce al momento de predecir. Se excluyeron 17 variables medidas durante o después de la cosecha (`Brix`, `Pureza`, `Rdto`, `Ton.Azucar`, `Vejez`…).
- **Holdout cronológico 80/20:** se entrena con el pasado (2017-01 a 2023-01) y se prueba con el futuro (2023-02 a 2024-07), con meses completos. Simula el uso real.
- **Pipeline:** todo lo que **aprende** de los datos (medianas, escalado, categorías) se ajusta **solo con train** y dentro de cada fold.

---

## A4. Univariado

*Dónde: EDA 5.2 y 5.4*

### Descriptivos, asimetría y curtosis
- **Asimetría:** si la distribución tiene "cola" hacia un lado (0 = simétrica). El riego por hectárea tenía 70: una cola enorme.
- **Curtosis:** qué tan pesadas son las colas (qué tantos valores extremos hay).

### Pruebas de normalidad (Shapiro-Wilk, D'Agostino-Pearson y Jarque-Bera)
- **Cómo funcionan:** comparan la forma de los datos con una campana normal (Jarque-Bera, por ejemplo, mira la asimetría y la curtosis).
- **Cómo se lee:** p < 0,05 → **no** es normal.
- **Por qué importa:** ANOVA y los p-valores clásicos del OLS asumen normalidad → se usaron Kruskal-Wallis y errores robustos HC3.

### Regla IQR y boxplot
- **Cómo funciona:** IQR = distancia entre el percentil 25 y el 75. Es atípico lo que está a más de 1,5 × IQR de la caja.

### Transformación `log1p`
- **Cómo funciona:** log(1 + x). Comprime los valores grandes (1.000 → 6,9; 1.000.000 → 13,8) y deja el 0 en 0.
- **Para qué:** que unos pocos lotes con riego enorme no dominen al modelo lineal ni a KNN. Los árboles no la necesitan.

---

## A5. Bivariado

*Dónde: EDA 5.5 y 5.6*

### Pearson y Spearman
- **Pearson:** relación en **línea recta**.
- **Spearman:** "cuando una sube, la otra también", aunque sea en curva (usa el orden, no los valores).
- **Cómo se lee:** Spearman mucho mayor que Pearson → la relación existe pero **no es lineal**.

### LOWESS
- **Cómo funciona:** curva suave que sigue los datos localmente, sin imponer una forma.
- **Hallazgo:** la edad sube el TCH y luego **se aplana**.

### Kruskal-Wallis y ε² (épsilon cuadrado)
- **Pregunta:** ¿el objetivo cambia según la categoría?
- **Cómo funciona:** el "ANOVA sin normalidad": ordena todos los valores y compara el rango promedio de cada grupo. **ε²** = fracción de la variación que explican las categorías.
- **Hallazgo:** `Variedad` ε² = 0,13 en TCH: la categórica más influyente. Hay *trade-off*: `CC05-430` tiene más TCH y menos sacarosa.

### Tabla de contingencia (crosstab)
- Cruce de dos categóricas en conteos y %. Ejemplo: el corte manual se concentra en Z1 (42%) y casi no existe en Z2 (4%).

---

## A6. Multivariado

*Dónde: EDA 5.7 a 5.11*

### Información mutua
- **Cómo funciona:** cuánto **reduce la incertidumbre** del objetivo conocer una variable, con **cualquier** forma de relación.
- **Para qué:** encontrar señal que la correlación no ve.

### Importancia en Random Forest
- **Cómo funciona:** cuánto usa un bosque de árboles cada variable para dividir los datos.
- **Limitación:** favorece variables continuas y con muchas categorías, y se mide sobre los datos de entrenamiento.

### Matriz de correlación y pair plot
- Todas las relaciones entre pares a la vez, para detectar variables "gemelas".

### Tablas dinámicas y facetas (interacciones)
- **Pregunta:** ¿el efecto de una variable **cambia según otra**?
- **Cómo funciona:** se cruzan 3 variables; si las diferencias no son paralelas, hay interacción.
- **Hallazgo:** la caída del TCH de plantilla a soca 5+ es de 26 t/ha en Z1 y de 42 t/ha en Z2. Justifica usar modelos de árboles.

### Mahalanobis robusta (MCD)
- **Pregunta:** ¿hay registros raros **en la combinación** de variables?
- **Cómo funciona:** distancia al centro de los datos **teniendo en cuenta cómo se relacionan las variables** (alejarse "a favor del patrón" cuenta poco; "en contra", mucho). Robusta = el centro se calcula con el 90% más típico.
- **Hallazgo:** 1,8% de atípicos; se conservan.

### VIF (factor de inflación de la varianza)
- **Pregunta:** ¿una variable se puede explicar con las demás?
- **Cómo funciona:** se predice cada variable con todas las otras; si se predice casi perfecto, es redundante. VIF > 10 = problema.
- **Hallazgo:** `Lluvias Ciclo` VIF > 100.000 (es la suma de las ventanas) → excluida.

---

## A7. Ingeniería de características

*Dónde: EDA 6*

| Bloque | Variables | Idea |
|---|---|---|
| Historial | Objetivo del corte anterior, media histórica del lote y de la hacienda | El lote tiene un "potencial" propio |
| Reciente | Objetivo de la hacienda en los 3 meses previos, de la zona en el mes y los 3 meses previos | Captura el clima y la operación del momento |
| Calendario | Mes de cosecha (seno y coseno), época seca, años desde la siembra | Estacionalidad de la sacarosa |
| Madurante | Semanas a la cosecha, dosis, producto | Ventana óptima de 8–12 semanas |
| Agua | Agua total en mm, lluvia por mes, % de lluvia final, agostamiento | Balance hídrico |
| Variedad y edad | Año y programa de la variedad, tramo de edad, `Suelo` con target encoding | Simplificar categorías |

- **Codificación cíclica:** el mes se representa como seno y coseno para que diciembre quede junto a enero.
- **Regla contra la fuga:** el historial usa solo periodos **estrictamente anteriores**.

---

# Parte B. Modelamiento

## B1. Validación y métricas

### Validación cruzada temporal
*Dónde: modelación 2.3*

- **Cómo funciona:** se entrena con los años anteriores y se valida en el siguiente, 4 veces (2019, 2020, 2021 y 2022).
- **Por qué no k-fold aleatorio:** mezclaría el futuro con el pasado y daría métricas optimistas.

### Métricas
| Métrica | Qué mide | Mejor |
|---|---|---|
| **RMSE** | Error típico en las unidades del objetivo; castiga más los errores grandes | Menor |
| **MAE** | Error promedio absoluto | Menor |
| **R²** | Fracción de la variación entre lotes que explica el modelo | Mayor |
| **Gap CV–test** | Diferencia entre el error de práctica y el del examen final | Cerca de 0 |

- **Relación R² ↔ RMSE:** sobre el mismo conjunto, R² = 1 − RMSE² / Varianza. Por eso un 7% menos de RMSE puede subir el R² 10 puntos.
- **Cuidado:** el R² depende de la variación de cada conjunto; para comparar CV con test se usa RMSE o MAE.

### Errores robustos HC3
*Dónde: modelación 4.1 y 5.1*

- **Problema:** los residuos del OLS no son normales y su varianza no es constante (heterocedasticidad) → los p-valores clásicos no son confiables.
- **Solución:** HC3 recalcula los errores estándar sin suponer varianza constante.

---

## B2. Qué variables ayudan

### Ablación por bloques
*Dónde: modelación 3*

- **Cómo funciona:** se agrega **un bloque de variables a la vez** a la base y se mide si el error baja, con los mismos folds. Se exige mejorar en al menos 3 de 4 años.
- **Hallazgo:** TCH → historial y reciente; sacarosa → historial, reciente, calendario y madurante.

### Importancia por permutación agrupada
*Dónde: modelación 3.2*

- **Cómo funciona:** se **desordena** una variable (se rompe su relación con el objetivo) y se mide cuánto empeora el modelo **en datos de validación**. Si no empeora, no aportaba.
- **Agrupada:** las ~25 columnas de `Variedad` se desordenan juntas.
- **Por qué no la importancia nativa de XGBoost:** se mide sobre entrenamiento y favorece a variables continuas o de muchas categorías.

### Trayectoria de Lasso
*Dónde: modelación 3.2*

- **Cómo funciona:** Lasso penaliza los coeficientes; al subir la penalización va llevando a 0 las variables menos útiles. **El orden en que "se apagan" es un ranking.**

### Tipos de selección de variables
| Tipo | Ejemplo | Ventaja / limitación |
|---|---|---|
| Filtro | VIF, V de Cramér, correlación | Rápido; mira una variable a la vez |
| Wrapper | Permutación, ablación | Considera el modelo; costoso |
| Embebido | Lasso | Barato; depende del modelo |
| **Híbrido** | Filtro + wrapper (lo que hicimos) | Lo mejor de ambos |

---

## B3. Optimización

### Optuna
*Dónde: modelación 6*

- **Cómo funciona:** búsqueda **inteligente** de hiperparámetros (muestreador TPE): aprende de los intentos anteriores qué zonas del espacio prometen más.
- **Pruning:** corta un intento si tras 2 folds va peor que la mediana de los anteriores.
- **Validación anidada práctica:** lazo interno = CV temporal (Optuna); lazo externo = test (una sola vez).
- **Hallazgo:** ±1,6%. La optimización aporta mucho menos que la ingeniería de características.

---

## B4. Interpretación

### SHAP
*Dónde: modelación 4.3, 5.3 y 6.1*

- **Cómo funciona:** para cada predicción, reparte la diferencia entre lo predicho y el promedio entre las variables (cuánto empujó cada una hacia arriba o hacia abajo). Viene de la teoría de juegos (valores de Shapley).
- **Cuidado:** describe lo que aprendió el modelo, **no demuestra causalidad**.

---

## B5. Sensibilidad a la imputación

### MICE y reglas de Rubin
*Dónde: modelación 7*

- **MICE:** imputa cada variable faltante con un modelo que usa las demás, varias veces y con aleatoriedad → 5 versiones de los datos.
- **Reglas de Rubin:** se ajusta el OLS en cada versión y se combinan los resultados; el error estándar suma la incertidumbre **entre** versiones (lo que la imputación única ignoraba).
- **Fracción de información faltante:** qué parte de la incertidumbre de un coeficiente viene de no conocer el dato.
- **Desplazamientos MNAR (±20%):** se supone que en los lotes sin registro llovió más o menos de lo imputado.
- **Hallazgo:** signos y significancias robustos; los efectos de lluvia son 20–30% menores con MICE → reportarlos como rango.

---

## B6. Diagnóstico de los errores

### Residual contra predicho → ¿hay sesgo?
*Dónde: modelación 8.3*

- Plano en 0 = **calibrado**: si dice 150, en promedio son 150. ✅

### Residual contra real → ¿cuánto se encoge el modelo?
*Dónde: modelación 8.3*

- **Siempre** tiene pendiente si R² < 1, porque **real = predicho + residual** (agrupar por el real es agrupar en parte por el error).
- Es la **regresión a la media**; la pendiente ≈ 1 − R².
- **Hallazgo:** los peores lotes (74 t/ha) se predicen en 104; los mejores (187), en 158. Sirve para ordenar lotes, no para el valor exacto de los extremos.

### Residuales por grupo
*Dónde: modelación 8.3*

- Solo se agrupa por variables **conocidas antes** del resultado (predicho, mes, zona). Si el modelo está bien, el promedio por grupo ≈ 0.
- **Cuidado:** el boxplot por mes del calendario mezcla años; un octubre bueno y uno malo se cancelan.

### ICC (correlación intraclase) ⭐
*Dónde: modelación 8.4*

- **Pregunta:** ¿los errores de lotes que **comparten algo** (finca, mes, lote) se parecen entre sí?
- **Cómo funciona:** divide la variación del error en "entre grupos" y "dentro de los grupos". ICC = fracción **común al grupo** (0 = independientes).
- **Por qué importa:** "residuales sin patrón frente a las X" solo dice que el modelo aprovechó **sus** variables; una variable omitida se ve como ruido. Si los errores de lotes que comparten algo se parecen, hay un **factor común no medido**.
- **Hallazgo:** misma finca y mismo mes → ICC 0,31 (TCH) y 0,40 (sacarosa). Llevó a crear las variables **recientes**.

### Autocorrelación entre cortes
- ¿El error de este corte se parece al del corte anterior del mismo lote? r = 0,12 (TCH): hay algo persistente en el lote (suelo, drenaje).

### Durbin-Watson y Ljung-Box
- **Pregunta:** ¿el error de un mes se parece al del mes siguiente?
- **Durbin-Watson:** 2 = sin relación; cuanto más bajo, más se parecen los meses seguidos.
- **Ljung-Box:** prueba formal sobre varios rezagos (1, 3 y 6 meses); p < 0,05 = dependencia.
- **Hallazgo:** al agregar las variables recientes, la dependencia mensual de sacarosa **desapareció** (Ljung-Box p de 0,002 a 0,14).

---

## B7. Cuánto margen queda

### Curva de aprendizaje
*Dónde: modelación 8.1*

- Se entrena con el 10%, 25%… 100% de los datos. Si el error de validación se aplana, **más datos no ayudan**.
- **Hallazgo:** duplicar los datos mejora 0,6–1,8%.
- **Lasso:** entrenamiento ≈ validación → límite de **sesgo** (la recta no da para más). **XGBoost:** brecha grande → le falta **información**, no capacidad.

### Curva por número de árboles
*Dónde: modelación 8.2*

- Si la validación se estanca mientras el entrenamiento sigue bajando, **al modelo le sobra capacidad**.
- Es el equivalente de la "curva por época" de las redes neuronales.

### Piso de ruido: gemelos
*Dónde: modelación 9.1*

- **Cómo funciona:** pares de lotes casi idénticos (misma finca, mes, variedad, corte y edad ±0,5 meses). Su diferencia de TCH es azar puro. Error ≈ √(½ · promedio de las diferencias²).
- **Hallazgo:** ~16 t/ha.
- **Por qué el modelo no llega:** los gemelos comparten el clima y la operación del mes, así que esas condiciones se cancelan. El modelo predice **antes** de conocerlas.

### Piso de ruido: prueba Gamma
*Dónde: modelación 9.1*

- **Cómo funciona:** para cada lote se buscan sus 1…10 vecinos más parecidos en todas las variables y se mide cuánto difiere su valor real. A más lejanía, más diferencia; se extrapola la recta a "distancia cero".

### Descomposición del error (TCH, varianzas)
| Componente | % | ¿Se puede reducir? |
|---|---|---|
| Azar propio del lote | ~47% | No |
| Factor común de finca y mes | ~31% | Midiendo clima diario y operación |
| Factor persistente del lote | ~13% | Con análisis de suelo y más historia |
| Resto | ~9% | Único margen para el algoritmo |

---

# Parte C. El hilo completo

```
EDA ──► ideas de variables (historial, calendario) ──► modelo ──► análisis de errores
 ▲                                                                        │
 └───────────── nueva variable (desempeño reciente) ◄── "falta un factor común de finca y mes"
```

| Paso | R² de test (TCH) | Salto |
|---|---|---|
| Inicio | 0,27 | — |
| + Historial | 0,38 | +0,11 |
| + Reciente (pista del análisis de errores) | 0,44 | +0,06 |
| Optuna | 0,44 | ±0,01 |
| Selección de variables | 0,44 | ±0,00 |

**Ingeniería de características guiada por el error (error-driven feature engineering):** los errores del modelo indican qué información falta.

### Benchmark (test)
| | Promedio histórico de la hacienda (sin modelo) | XGBoost afinado | Mejora |
|---|---|---|---|
| TCH | RMSE 30,3 t/ha | RMSE 24,0 t/ha | −21% |
| %Sac.Caña | RMSE 1,12 | RMSE 0,91 | −19% |

### Por qué estamos en el techo práctico
| Si el límite fuera… | Prueba | ¿Agotado? |
|---|---|---|
| El modelo | 6 familias convergen | Sí |
| Los hiperparámetros | Optuna ±1,6% | Sí |
| Variables sobrantes | Selección ±1% | Sí |
| La cantidad de datos | Curva de aprendizaje plana | Sí |
| La capacidad | Curva por árboles | Sí |
| Patrones en las X | Residuales sin sesgo | Sí |
| **Información no medida** | ICC 0,31–0,40 | **No: ahí está el margen** |

---

# Parte D. Para la sustentación

Las cinco pruebas más probables de preguntar:

1. **MCAR, MAR y MNAR** — y por qué no `dropna` ni MICE como solución principal.
2. **Tamaño de efecto vs. p-valor** — con 21.000 filas todo es significativo; la d, la V y el ε² dicen si importa.
3. **Residual contra predicho vs. residual contra real** — calibración vs. regresión a la media.
4. **ICC** — cómo reveló el factor común y llevó a las variables recientes.
5. **Piso de ruido** — por qué el modelo no puede llegar a 16 t/ha.

Frases clave:

- *"El EDA no solo describió los datos: corrigió un error que afectaba al 37% de los registros y descubrió la información que más mejoró el modelo."*
- *"La ingeniería de características produjo las mejoras; el EDA y el análisis de errores indicaron qué características construir."*
- *"El modelo está en el techo práctico de la información disponible: el siguiente salto requiere clima diario, operación de cosecha, suelo y sensores remotos."*
