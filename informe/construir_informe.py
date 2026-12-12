"""Genera el informe en Word sobre la plantilla institucional (una columna, estilo IEEE en español).

Uso (desde la carpeta informe/):  python construir_informe.py
Lee las figuras de ./figuras y las tablas de ./tablas (las exporta modelacion.ipynb, sección 11).
"""
import os
import re

import pandas as pd
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

AQUI = os.path.dirname(os.path.abspath(__file__))
PLANTILLA = os.path.join(AQUI, "..", "data", "Formato presentacion documentos.docx")
SALIDA = os.path.join(AQUI, "Informe_regresion_TCH_sacarosa.docx")
FIG, TAB = os.path.join(AQUI, "figuras"), os.path.join(AQUI, "tablas")

TITULO = "Predicción de la productividad y la sacarosa de la caña de azúcar mediante aprendizaje automático"
AUTORES = "Juan Camilo Villamizar"

# --------------------------------------------------------------------------------------------------------------------
# Documento base: la plantilla sin su texto de ejemplo
# --------------------------------------------------------------------------------------------------------------------
doc = Document(PLANTILLA)
cuerpo = doc.element.body
elementos = list(cuerpo)
ref_nota = elementos[0]                                   # párrafo con la marca de la nota al pie
sect = cuerpo.find(qn("w:sectPr"))
for el in elementos:
    if el is not ref_nota and el is not sect:
        cuerpo.remove(el)
for estilo in ("Title", "Authors"):                       # los marcos de la plantilla son para dos columnas
    pPr = doc.styles[estilo].element.find(qn("w:pPr"))
    marco = pPr.find(qn("w:framePr"))
    if marco is not None:
        pPr.remove(marco)

# Nota al pie de la primera página (fecha y afiliación)
NOTA = [
    "Componente de regresión de un proyecto en equipo del curso Aprendizaje Automático II, Maestría en Inteligencia Artificial "
    "Aplicada, Universidad Icesi, 2026. Los datos son confidenciales: no se publican ni se identifica al ingenio.",
]
for parte in doc.part.package.iter_parts():
    if str(parte.partname) == "/word/footnotes.xml":
        W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
        raiz = parse_xml(parte.blob)
        for nota in raiz.findall(qn("w:footnote")):
            if nota.get(qn("w:id")) == "1":
                for p in nota.findall(qn("w:p")):
                    nota.remove(p)
                for texto in NOTA:
                    nota.append(parse_xml(
                        f'<w:p xmlns:w="{W}"><w:pPr><w:jc w:val="both"/></w:pPr><w:r><w:rPr><w:sz w:val="16"/><w:szCs w:val="16"/>'
                        f'<w:lang w:val="es-ES"/></w:rPr><w:t xml:space="preserve">{texto}</w:t></w:r></w:p>'))
        from lxml import etree
        parte._blob = etree.tostring(raiz, xml_declaration=True, encoding="UTF-8", standalone=True)


# --------------------------------------------------------------------------------------------------------------------
# Utilidades de redacción: **negrita**, *cursiva* y [[marcador pendiente]]
# --------------------------------------------------------------------------------------------------------------------
REFS = {
    "CRIT": 'C. Posada Contreras, C. A. Moreno Gil, and H. A. Chica Ramírez, "Criterios de análisis económico y estadístico para la toma de '
            'decisiones administrativas en la producción de caña de azúcar y sus derivados," in *Agroindustria de la caña de azúcar en '
            'Colombia*, Cenicaña, Ed. Cali, Colombia: Cenicaña, 2023.',
    "ST24": 'L. A. Sánchez Correa and C. A. Luna González, "Comportamiento comercial de la caña de azúcar cosechada en 1996," Cenicaña, '
            'Cali, Colombia, Serie Técnica No. 24, Dec. 1997.',
    "CARTA": 'F. Villegas, "Maduración y crecimiento de la caña de azúcar," *Carta Trimestral*, Cenicaña, Cali, Colombia, 2010, pp. 47-54.',
    "MADUR": 'J. E. Larrahondo and F. Villegas, "Control y características de maduración," in *El cultivo de la caña en la zona azucarera de '
             'Colombia*, C. Cassalett, J. Torres, and C. Isaacs, Eds. Cali, Colombia: Cenicaña, 1995, pp. 297-313.',
    "MADURANTES": 'F. Villegas and J. Arcila, "Uso de madurantes," in *El cultivo de la caña en la zona azucarera de Colombia*, C. Cassalett, '
                  'J. Torres, and C. Isaacs, Eds. Cali, Colombia: Cenicaña, 1995, pp. 315-335.',
    "CHL": 'A. Chlingaryan, S. Sukkarieh, and B. Whelan, "Machine learning approaches for crop yield prediction and nitrogen status '
           'estimation in precision agriculture: A review," *Comput. Electron. Agric.*, vol. 151, pp. 61-69, 2018.',
    "HC3": 'J. G. MacKinnon and H. White, "Some heteroskedasticity-consistent covariance matrix estimators with improved finite sample '
           'properties," *J. Econometrics*, vol. 29, no. 3, pp. 305-325, 1985.',
    "SKL": 'F. Pedregosa *et al.*, "Scikit-learn: Machine learning in Python," *J. Mach. Learn. Res.*, vol. 12, pp. 2825-2830, 2011.',
    "LASSO": 'R. Tibshirani, "Regression shrinkage and selection via the lasso," *J. Roy. Statist. Soc. Ser. B*, vol. 58, no. 1, '
             'pp. 267-288, 1996.',
    "RF": 'L. Breiman, "Random forests," *Mach. Learn.*, vol. 45, no. 1, pp. 5-32, 2001.',
    "XGB": 'T. Chen and C. Guestrin, "XGBoost: A scalable tree boosting system," in *Proc. 22nd ACM SIGKDD Int. Conf. Knowl. Discovery '
           'Data Mining*, San Francisco, CA, USA, 2016, pp. 785-794.',
    "OPTUNA": 'T. Akiba, S. Sano, T. Yanase, T. Ohta, and M. Koyama, "Optuna: A next-generation hyperparameter optimization framework," '
              'in *Proc. 25th ACM SIGKDD Int. Conf. Knowl. Discovery Data Mining*, Anchorage, AK, USA, 2019, pp. 2623-2631.',
    "SHAP": 'S. M. Lundberg and S.-I. Lee, "A unified approach to interpreting model predictions," in *Adv. Neural Inf. Process. Syst. 30*, '
            'Long Beach, CA, USA, 2017, pp. 4765-4774.',
    "RUBIN": 'D. B. Rubin, *Multiple Imputation for Nonresponse in Surveys*. New York, NY, USA: Wiley, 1987.',
}
PENDIENTE = {}
ORDEN = []                                                # claves en orden de primera aparición (numeración IEEE)
PATRON = re.compile(r"(\*\*.+?\*\*|\*.+?\*|\[\[.+?\]\]|<<\w+>>)")


def escribir(par, texto, tam=None, negrita=False):
    for trozo in PATRON.split(texto):
        if not trozo:
            continue
        if trozo.startswith("**"):
            run, trozo = par.add_run(trozo[2:-2]), None
            run.bold = True
        elif trozo.startswith("<<"):
            clave = trozo[2:-2]
            if clave not in ORDEN:
                ORDEN.append(clave)
            run = par.add_run(f"[{ORDEN.index(clave) + 1}]")
            if REFS[clave] is None:
                run.font.highlight_color = WD_COLOR_INDEX.YELLOW
                run.bold = True
        elif trozo.startswith("[["):
            run = par.add_run("[" + trozo[2:-2] + "]")
            run.font.highlight_color = WD_COLOR_INDEX.YELLOW
            run.bold = True
        elif trozo.startswith("*"):
            run = par.add_run(trozo[1:-1])
            run.italic = True
        else:
            run = par.add_run(trozo)
        if tam:
            run.font.size = Pt(tam)
        if negrita:
            run.bold = True
    return par


def parrafo(texto, estilo="Text Car Car", **kw):
    return escribir(doc.add_paragraph(style=estilo), texto, **kw)


def encabezado(texto, nivel=1):
    return doc.add_paragraph(texto, style=f"Heading {nivel}")


def encabezado_libre(texto):
    """Encabezado de primer nivel sin numeración romana (Referencias, Apéndice), como en la plantilla."""
    p = doc.add_paragraph(texto, style="Heading 1")
    p._p.get_or_add_pPr().append(parse_xml(
        '<w:numPr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:ilvl w:val="0"/><w:numId w:val="0"/></w:numPr>'))
    return p


def subtitulo(texto):
    p = doc.add_paragraph()
    r = p.add_run(texto)
    r.bold = True
    r.font.size = Pt(9)
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    return p


def figura(archivo, pie, ancho_cm=15.5):
    ruta = os.path.join(FIG, archivo)
    if not os.path.exists(ruta):
        return parrafo(f"[[falta la figura {archivo}]]")
    doc.add_picture(ruta, width=Cm(ancho_cm))
    p = doc.paragraphs[-1]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(2)
    c = escribir(doc.add_paragraph(), pie, tam=8)
    c.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    c.paragraph_format.space_after = Pt(6)
    return c


def _borde(celda, **lados):
    pr = celda._tc.get_or_add_tcPr()
    bordes = pr.find(qn("w:tcBorders"))
    if bordes is None:
        bordes = OxmlElement("w:tcBorders")
        pr.append(bordes)
    for lado, grosor in lados.items():
        b = OxmlElement(f"w:{lado}")
        b.set(qn("w:val"), "single")
        b.set(qn("w:sz"), str(grosor))
        b.set(qn("w:color"), "000000")
        bordes.append(b)


def tabla(numero, titulo, cabecera, filas, anchos, grupos=None, nota=None, negritas=()):
    """Tabla estilo IEEE: título arriba, sin líneas verticales. `grupos` = [(texto, n_columnas), ...] fila de encabezado agrupado."""
    p = doc.add_paragraph()                                   # rótulo y título en un solo párrafo: no se separan
    r = p.add_run(f"TABLA {numero}")
    r.font.size = Pt(8)
    r.font.small_caps = True
    r.add_break()
    r2 = p.add_run(titulo)
    r2.font.size = Pt(8)
    r2.font.small_caps = True
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.keep_with_next = True
    n_filas = len(filas) + 1 + (1 if grupos else 0)
    t = doc.add_table(rows=n_filas, cols=len(cabecera))
    t.autofit = False
    t.alignment = 1
    fila0 = 0
    if grupos:
        c = 0
        for texto, n in grupos:
            celda = t.cell(0, c).merge(t.cell(0, c + n - 1)) if n > 1 else t.cell(0, c)
            celda.text = texto
            c += n
        fila0 = 1
    for j, h in enumerate(cabecera):
        t.cell(fila0, j).text = h
    for i, fila in enumerate(filas):
        for j, v in enumerate(fila):
            t.cell(fila0 + 1 + i, j).text = str(v)
    for i, row in enumerate(t.rows):
        for j, celda in enumerate(row.cells):
            celda.width = Cm(anchos[j])
            for p in celda.paragraphs:
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.space_before = Pt(0)
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT if j == 0 else WD_ALIGN_PARAGRAPH.CENTER
                for r in p.runs:
                    r.font.size = Pt(8)
                    if i < fila0 + 1 or (i - fila0 - 1) in negritas:
                        r.bold = True
    if grupos:
        c = 0
        for texto, n in grupos:
            t.cell(0, c).width = Cm(sum(anchos[c:c + n]))
            c += n
    for j, w in enumerate(anchos):
        t.columns[j].width = Cm(w)
    for fila in (t.rows if nota else t.rows[:-1]):            # mantener la tabla (y su nota) completas en una sola página
        for celda in fila.cells:
            for p in celda.paragraphs:
                p.paragraph_format.keep_with_next = True
    for fila in t.rows:
        trPr = fila._tr.get_or_add_trPr()
        trPr.append(parse_xml('<w:cantSplit xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"/>'))
    _borde_tabla = len(t.rows) - 1
    for celda in t.rows[0].cells:
        _borde(celda, top=8)
    for celda in t.rows[fila0].cells:
        _borde(celda, bottom=4)
    for celda in t.rows[_borde_tabla].cells:
        _borde(celda, bottom=8)
    if nota:
        p = escribir(doc.add_paragraph(), nota, tam=7)
        p.paragraph_format.space_before = Pt(2)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


NOMBRES = {
    "Lluvias (2 Meses Ant.)": "Lluvia 2 meses previos", "Lluvias 0 -3": "Lluvia 0-3 meses", "Lluvias tres a seis": "Lluvia 3-6 meses",
    "Lluvias seis a nueve": "Lluvia 6-9 meses", "Luvias 9 -FC": "Lluvia 9 meses a la cosecha", "lluvia_sin_registro": "Lluvia sin registro",
    "Edad Ult Cos": "Edad de cosecha", "aplico_madurante": "Aplicó madurante", "Num.Riegos": "Número de riegos", "aplico_riego": "Aplicó riego",
    "Cultivo": "Tipo de cultivo", "tch_corte_anterior": "TCH del corte anterior", "sac_zona_3m": "Sacarosa de la zona (3 meses)",
    "sac_hacienda_3m": "Sacarosa de la hacienda (3 meses)", "tch_zona_1m": "TCH de la zona (mes previo)",
    "tch_zona_3m": "TCH de la zona (3 meses)",
}
HIPER = {"n_estimators": "árboles", "learning_rate": "tasa de aprendizaje", "max_depth": "profundidad máx.", "min_child_weight": "peso mín. por hoja",
         "subsample": "submuestreo", "colsample_bytree": "variables por árbol", "reg_lambda": "regularización L2",
         "min_samples_leaf": "mín. muestras por hoja", "max_features": "máx. variables", "alpha": "alfa", "n_neighbors": "vecinos (k)",
         "weights": "pesos", "p": "distancia p"}


def nombre(v):
    return NOMBRES.get(v, v)


def lista_nombres(texto):
    return ", ".join(nombre(x.strip()) for x in str(texto).split(","))


def hiper(texto):
    if texto == "-" or pd.isna(texto):
        return "-"
    out = []
    for par in str(texto).split(", "):
        k, _, v = par.partition("=")
        out.append(f"{HIPER.get(k, k)} = {v}")
    return ", ".join(out)


def leer(nombre, **kw):
    ruta = os.path.join(TAB, nombre)
    return pd.read_csv(ruta, **kw) if os.path.exists(ruta) else None


def f2(x, d=2):
    return f"{float(x):.{d}f}"


# --------------------------------------------------------------------------------------------------------------------
# Portada (la de la plantilla): título, autores, correos
# --------------------------------------------------------------------------------------------------------------------
t = doc.add_paragraph(TITULO, style="Title")
t.paragraph_format.space_after = Pt(8)
for r in t.runs:
    r.font.size = Pt(20)
for linea in (AUTORES,):
    p = doc.add_paragraph(style="Authors")
    p.paragraph_format.space_after = Pt(2)
    escribir(p, linea, tam=10)
    for r in p.runs:
        r.font.name = "Courier New"
doc.paragraphs[-1].paragraph_format.space_after = Pt(10)

# --------------------------------------------------------------------------------------------------------------------
# Resumen e Índice de términos
# --------------------------------------------------------------------------------------------------------------------
RESUMEN = (
    "Resumen - Este trabajo desarrolla modelos de aprendizaje automático para predecir, antes de la cosecha, la productividad (TCH) "
    "y la sacarosa de los lotes de un ingenio azucarero colombiano. Con 21,027 registros históricos (2017-2024), validación cronológica y una "
    "auditoría que reveló que el 36.8 % de las lluvias eran faltantes disfrazados de cero, se compararon seis modelos de regresión con "
    "hiperparámetros optimizados (Optuna). XGBoost fue el mejor: en prueba alcanzó un RMSE de 24.0 t/ha (R² = 0.44) para TCH y de 0.91 puntos "
    "(R² = 0.47) para sacarosa, cerca de 20 % menos error que el promedio histórico de la hacienda. La ingeniería de características "
    "aportó más que el ajuste de hiperparámetros; el límite es la información disponible: el error es sobre todo ruido "
    "y factores no medidos."
)
p = escribir(doc.add_paragraph(), RESUMEN, tam=9, negrita=True)
p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
p.paragraph_format.first_line_indent = Cm(0.36)
p = escribir(doc.add_paragraph(),
             "Índice de Términos - aprendizaje automático, caña de azúcar, interpretabilidad, regresión", tam=9, negrita=True)
p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
p.paragraph_format.first_line_indent = Cm(0.36)

# --------------------------------------------------------------------------------------------------------------------
# I. Introducción
# --------------------------------------------------------------------------------------------------------------------
encabezado("Introducción")
parrafo(
    "La caña de azúcar es la materia prima de la industria azucarera del Valle del Cauca (Colombia), y su rentabilidad depende de las "
    "toneladas de caña por hectárea (TCH), que miden la biomasa, y del porcentaje de sacarosa, que mide su calidad comercial <<CRIT>>. Ambas "
    "dependen de la edad de cosecha, el número de corte, la variedad, la lluvia, el riego, el suelo y el madurante <<ST24>>, <<MADUR>>. "
    "Predecirlas antes de la cosecha permite a un ingenio planear la molienda, priorizar lotes, decidir la aplicación de "
    "madurante y detectar lotes para renovación. El aprendizaje automático se usa ampliamente para predecir el rendimiento de los cultivos porque captura relaciones no "
    "lineales entre el clima, el suelo y el manejo <<CHL>>, pero su ventaja depende de la información disponible y de "
    "una validación que respete el orden temporal.")
parrafo(
    "Los objetivos son: (i) predecir TCH y sacarosa con regresión, del modelo lineal a Random Forest y XGBoost; (ii) interpretar los modelos para el ingenio; y (iii) establecer "
    "cuánto margen de mejora queda y qué información lo explica.")

# --------------------------------------------------------------------------------------------------------------------
# II. Materiales y métodos
# --------------------------------------------------------------------------------------------------------------------
encabezado("Materiales y métodos")
encabezado("Datos y calidad", 2)
parrafo(
    'Para la regresión se usó el histórico de suertes del ingenio: 21,027 registros lote-corte (enero de 2017 a julio de 2024). Se excluyeron 17 variables medidas durante o después de la cosecha (Brix, pureza, rendimiento, vejez, entre otras) para evitar fuga de información, y cada objetivo se modela por separado (se eliminan las filas sin su valor, 2.1 %). Los predictores base reúnen los factores agronómicos que Cenicaña asocia al TCH y a la sacarosa <<ST24>>, <<MADUR>>: edad de cosecha, número de corte, variedad, zona y suelo, lluvia por ventana de crecimiento, riego y aplicación de madurante. La auditoría reveló que el 36.8 % de los registros tenía lluvia igual a cero en las seis ventanas a la vez, mientras el clima externo reportaba una mediana de 1,143 mm: son lluvias no registradas y no sequías, y se convirtieron en faltantes con un indicador. Ningún faltante resultó completamente al azar, por lo que no se borraron filas: se descartaron las variables con 57 a 97 % de vacíos y el resto se imputó dentro del pipeline (Apéndice A).')
encabezado("Preparación e ingeniería de características", 2)
parrafo(
    "En la regresión, a partir del análisis exploratorio y del análisis de errores, se construyeron seis bloques de variables conocidas antes de la "
    "cosecha: historial del lote y de la hacienda, desempeño reciente de la hacienda y de la zona (1 a 3 meses previos), calendario, "
    "detalle del madurante, agua total, y variedad y edad. Los historiales usan solo periodos anteriores. Cada bloque se agregó por "
    "separado (ablación) y se conservó si reducía el RMSE de validación en al menos 3 de 4 folds.")
encabezado("Validación, modelos y métricas", 2)
parrafo(
    'Para la regresión, el 20 % final se reservó como prueba (hold-out cronológico): entrenamiento de enero de 2017 a enero de 2023 (16,785 registros de TCH y 16,476 de sacarosa) y prueba de febrero de 2023 a julio de 2024 (4,242 y 4,102). Sobre el entrenamiento se usó validación cruzada temporal de ventanas anuales expansivas: 2017 y 2018 solo entrenan y se valida en 2019 a 2022 (unos 2,800 registros por fold). El calendario fija así 4 folds y no 5 o 10, y evita que un k-fold aleatorio mezcle futuro y pasado e infle las métricas; todo se ajusta solo con el entrenamiento de cada fold. La regresión lineal múltiple (errores robustos HC3 <<HC3>>) es el benchmark; se añadieron Ridge, Lasso <<LASSO>>, KNN y, como avanzados, Random Forest <<RF>> y XGBoost <<XGB>>. Optuna <<OPTUNA>> ajustó los hiperparámetros en lugar de una grilla, porque Random Forest y XGBoost tienen de 4 a 7. El mejor modelo se elige por el RMSE de validación cruzada y la prueba se evalúa una sola vez (RMSE, MAE y R²). Se interpreta con coeficientes, SHAP <<SHAP>> y permutación (que también selecciona variables); la imputación de lluvias se verificó con imputación múltiple <<RUBIN>>.')

# --------------------------------------------------------------------------------------------------------------------
# III. Resultados
# --------------------------------------------------------------------------------------------------------------------
encabezado("Resultados")
encabezado("Regresión", 2)
mt, ms = leer("modelos_tch.csv"), leer("modelos_sac.csv")
bt, bs = leer("benchmark_tch.csv", index_col=0), leer("benchmark_sac.csv", index_col=0)
parrafo(
    "La Tabla I compara los modelos en la prueba. XGBoost fue el mejor en ambos objetivos (RMSE de 24.04 t/ha y R² de 0.44 en TCH; "
    "0.91 puntos y 0.47 en sacarosa) y su error de prueba es muy cercano al de validación cruzada (24.04 contra 23.69; 0.906 contra "
    "0.897), por lo que generaliza al periodo no visto. Reduce el error 21 % (TCH) y 19 % (sacarosa) frente al promedio histórico de "
    "la hacienda y 9 % frente al benchmark de regresión lineal múltiple.")
if mt is not None and bt is not None:
    nombres = {"Lineal": "Regresión lineal múltiple (benchmark)", "Ridge": "Ridge", "Lasso": "Lasso", "KNN": "KNN",
               "Random Forest": "Random Forest (avanzado)", "XGBoost": "XGBoost (avanzado)"}
    filas = []
    for etiqueta, clave in (("Promedio de entrenamiento", "Sin modelo: promedio de train"),
                            ("Promedio histórico de la hacienda", "Regla: promedio histórico de la hacienda")):
        a, b = bt.loc[clave], bs.loc[clave]
        filas.append([etiqueta, "-", f2(a.RMSE_Test), f2(a.MAE_Test), f2(a.R2_Test), "-", f2(b.RMSE_Test, 3), f2(b.MAE_Test, 3), f2(b.R2_Test)])
    for m in ("Lineal", "Ridge", "Lasso", "KNN", "Random Forest", "XGBoost"):
        a, b = mt.set_index("Modelo").loc[m], ms.set_index("Modelo").loc[m]
        filas.append([nombres[m], f2(a.RMSE_CV), f2(a.RMSE_Test), f2(a.MAE_Test), f2(a.R2_Test),
                      f2(b.RMSE_CV, 3), f2(b.RMSE_Test, 3), f2(b.MAE_Test, 3), f2(b.R2_Test)])
    tabla("I", "Desempeño de los modelos en el conjunto de prueba (2023-2024)",
          ["Modelo", "RMSE CV", "RMSE", "MAE", "R²", "RMSE CV", "RMSE", "MAE", "R²"], filas,
          [5.4, 1.2, 1.2, 1.2, 1.0, 1.2, 1.2, 1.2, 1.0], grupos=[("", 1), ("TCH (t/ha)", 4), ("Sacarosa (puntos)", 4)],
          nota="CV: validación cruzada temporal (solo entrenamiento). RMSE, MAE y R² se calculan en la prueba. Los modelos con hiperparámetros se afinaron con Optuna.", negritas=(7,))
parrafo(
    'La ingeniería de características aportó mucho más que la optimización: el R² de prueba de TCH pasó de 0.26 a 0.44 y el de sacarosa de 0.40 a 0.47 (Tabla A2), mientras que Optuna cambió el RMSE de validación entre 0 y 1.6 %.')
figura("fig1_real_vs_predicho.png",
       "Fig. 1. Valor real frente a valor predicho en la prueba (2023-2024) con XGBoost: (a) TCH y (b) sacarosa. La línea discontinua es "
       "la predicción perfecta; la nube se aplana en los extremos porque el modelo explica 44 % y 47 % de la variación.", ancho_cm=11.0)
parrafo(
    'Según SHAP (Fig. A1), el TCH depende sobre todo del número de corte, la edad de cosecha, la variedad y el historial de la hacienda y del lote; la sacarosa, de la sacarosa reciente de la zona, las semanas desde el madurante y el mes de cosecha. El modelo lineal (benchmark; R² de entrenamiento de 0.43 en TCH y 0.38 en sacarosa) permite leer signo, magnitud y significancia (Tabla II): 20 de 27 variables numéricas y 0/1 son significativas al 5 % en TCH y 19 de 29 en sacarosa. Por su efecto de +1 desviación estándar (en las variables 0/1, el propio coeficiente), en TCH pesan la edad (+6.7 t/ha), el historial del lote (+4.0) y el número de corte (−3.0); los lotes sin registro de lluvia producen unas 3 t/ha menos y el madurante reduce el TCH unas 3.5 t/ha mientras sube la sacarosa cerca de un punto; en sacarosa, la lluvia de los dos meses previos resta 0.18 puntos por desviación estándar.')
ot, os_ = leer("ols_tch.csv", index_col=0), leer("ols_sac.csv", index_col=0)
if ot is not None:
    ETQ = {"Edad Ult Cos": "Edad de cosecha (por mes)", "Cod.Estado #": "Número de corte (por corte)",
           "lluvia_sin_registro": "Lluvia sin registro (1 = sí)", "aplico_madurante": "Aplicó madurante (1 = sí)",
           "Lluvias (2 Meses Ant.)": "Lluvia 2 meses previos (por mm)", "Lluvias 0 -3": "Lluvia 0-3 meses (por mm)",
           "tch_media_hacienda": "TCH medio de la hacienda (por t/ha)", "tch_media_lote": "TCH medio del lote (por t/ha)",
           "sac_media_hacienda": "Sacarosa media de la hacienda (por punto)", "sac_zona_1m": "Sacarosa de la zona, mes previo (por punto)",
           "semanas_madurante": "Semanas desde el madurante (por semana)"}
    ESC = {"Lluvias (2 Meses Ant.)": 100}
    ETQ["Lluvias (2 Meses Ant.)"] = "Lluvia 2 meses previos (por 100 mm)"
    ETQ["tch_media_lote"] = "TCH medio del lote (por t/ha)"
    filas = []
    for objetivo, tab, vars_ in (("TCH", ot, ["Edad Ult Cos", "tch_media_lote", "Cod.Estado #", "aplico_madurante", "lluvia_sin_registro"]),
                                 ("Sacarosa", os_, ["aplico_madurante", "Lluvias (2 Meses Ant.)", "sac_zona_1m", "sac_media_hacienda"])):
        for v in vars_:
            fila = tab[tab["Variable"] == v]
            if len(fila):
                r = fila.iloc[0]
                k = ESC.get(v, 1)
                c, e = r.Coef * k, r.Error_HC3 * k
                ef = r["Efecto_+1DE"] if pd.notna(r["Efecto_+1DE"]) else r.Coef      # variables 0/1: el efecto es el coeficiente
                filas.append([objetivo, ETQ.get(v, v), f"{c:+.4f}" if abs(c) < 0.1 else f"{c:+.2f}",
                              f"{e:.4f}" if abs(c) < 0.1 else f"{e:.2f}", f"{ef:+.2f}", "< 0.001" if r.p_HC3 < 0.001 else f"{r.p_HC3:.3f}"])
    tabla("II", "Coeficientes principales del modelo lineal (errores robustos HC3)",
          ["Objetivo", "Variable", "Coeficiente", "Error HC3", "Efecto +1 DE", "p"], filas, [1.7, 6.1, 1.9, 1.7, 2.0, 1.7])

# --------------------------------------------------------------------------------------------------------------------
# IV. Discusión
# --------------------------------------------------------------------------------------------------------------------
encabezado("Discusión")
parrafo(
    'Los resultados son coherentes con la agronomía de la caña. El TCH crece con la edad de cosecha (unas 3.4 t/ha por mes) y cae con cada corte, más en unas zonas que en otras (26 a 42 t/ha entre plantilla y soca 5 o más). La sacarosa sube con el madurante (cerca de un punto, con unas 3.5 t/ha menos de TCH), con una ventana óptima de 8 a 12 semanas que concuerda con la respuesta reportada por Cenicaña <<MADURANTES>>; es máxima en septiembre y octubre (13.0 %) <<ST24>> y baja con la lluvia previa, que reactiva el crecimiento vegetativo <<MADUR>>.')
parrafo(
    'XGBoost y Random Forest superaron a los modelos lineales y a KNN porque capturan no linealidades (la edad aumenta el TCH hasta cerca de 16 meses y luego se aplana) e interacciones entre zona, corte y variedad, pero la ventaja es moderada (9 %) porque el límite es la información: seis modelos se ubican entre 24.0 y 27.5 t/ha, y la optimización, la selección de variables y duplicar los datos aportan menos de 2 % cada una (Fig. A3). Los errores de lotes de la misma hacienda y mes se parecen (correlación intraclase de 0.31 en TCH y 0.40 en sacarosa; Tabla A6 y Fig. A2), señal de un factor común no medido, compatible con el clima previo y la operación de cosecha; según una descomposición aproximada (Tabla A7), cerca del 47 % del error es ruido del lote y solo cerca del 10 % podría reducirse con un mejor algoritmo.')
parrafo(
    'El modelo subestima los lotes extremos por regresión a la media (los 10 % más bajos se predicen unas 30 t/ha por encima y los más altos 30 t/ha por debajo), por lo que sirve para ordenar lotes y planear totales, no para prometer el valor de un lote. Los efectos de la lluvia deben leerse como rangos (son 20 a 30 % menores con imputación múltiple), la prueba cubre un solo periodo de 18 meses con un TCH medio menor (119 contra 132 t/ha) y las asociaciones no implican causalidad.')

# --------------------------------------------------------------------------------------------------------------------
# V. Conclusiones
# --------------------------------------------------------------------------------------------------------------------
encabezado("Conclusiones")
parrafo(
    "XGBoost afinado predice el TCH con un RMSE de 24.0 t/ha (R² = 0.44) y la sacarosa con 0.91 puntos (R² = 0.47), con 21 % y 19 % "
    "menos error que el promedio histórico de la hacienda. Las mejoras vinieron de la ingeniería de características guiada por el "
    "análisis exploratorio y por el análisis de errores, no de la optimización; el desempeño está en el techo práctico de la "
    "información disponible. Para el ingenio, el modelo sirve para ordenar lotes y planear la molienda, "
    "y, si se aplica madurante, sugiere hacerlo 8 a 12 semanas antes del corte, considerando su costo de unas 3.5 t/ha de TCH.")
parrafo(
    'La mejora de mayor potencial es medir lo que hoy falta: clima diario de los 30 a 60 días previos, índices satelitales de vegetación, análisis de suelo por lote, biometría a los 4 meses y la operación de cosecha (fecha exacta y demoras entre corte y molienda). Un sistema de monitoreo podría actualizar cada mes el desempeño reciente de cada finca, recalcular los pronósticos, alertar cuando el error reciente supere el esperado y reentrenar el modelo cada año. Por el error típico por lote (18 a 24 t/ha) y la calidad desigual del registro (37 % de los lotes sin lluvia registrada), el modelo no debe ser el único criterio para evaluar o sancionar a proveedores.')

# --------------------------------------------------------------------------------------------------------------------
# Referencias (las técnicas se completan al final; las de caña las aporta el equipo)
# --------------------------------------------------------------------------------------------------------------------
encabezado_libre("Referencias")
for clave in ORDEN:
    p = doc.add_paragraph(style="References")
    escribir(p, REFS[clave] if REFS[clave] else PENDIENTE[clave])

# --------------------------------------------------------------------------------------------------------------------
# Apéndice (fuera del límite de 5 páginas)
# --------------------------------------------------------------------------------------------------------------------
doc.add_page_break()
encabezado_libre("Apéndice")
subtitulo("A. Hallazgos de la auditoría de calidad de los datos")
tabla("A1", "Problemas detectados y tratamiento",
      ["Hallazgo", "Magnitud", "Tratamiento"],
      [["Lluvia igual a cero en las seis ventanas", "7,739 registros (36.8 %)", "Faltante + indicador de lluvia sin registro"],
       ["Estación de clima con código centinela", "'999'", "Valor faltante"],
       ["Zona escrita en minúscula", "14 registros", "Unificada en mayúsculas"],
       ["Oscilación térmica copiada de la temperatura media", "100 % de los registros con clima", "Se descarta el clima externo"],
       ["Faltantes con 57 a 97 % de vacíos", "Fertilizantes, clima externo, calidad", "Variable descartada"],
       ["Valores extremos plausibles (edad de 1 a 78 meses, área de 0.004 ha)", "Menos de 1.2 % de los registros", "Se conservan"],
       ["Duplicados", "0", "No aplica"]],
      [6.4, 4.6, 4.6], nota="Los extremos se conservan porque no hay evidencia de error de captura; la distancia de Mahalanobis robusta marcó 1.8 % de los registros.")

subtitulo("B. Efecto de cada bloque de variables (ablación)")
at, as_ = leer("ablacion_tch.csv"), leer("ablacion_sac.csv")
if at is not None:
    bloques = ["Historial", "Reciente", "Calendario", "Madurante", "Agua", "Variedad y edad"]
    keep_t, keep_s = {"Historial", "Reciente"}, {"Historial", "Reciente", "Calendario", "Madurante"}
    filas = []
    for b in bloques:
        a = at[(at.Variante == f"+ {b}") & (at.Modelo == "XGBoost")].iloc[0]
        s = as_[(as_.Variante == f"+ {b}") & (as_.Modelo == "XGBoost")].iloc[0]
        filas.append([b, f"{a['Δ %']:+.1f}", a["Folds que mejoran"], f"{s['Δ %']:+.1f}", s["Folds que mejoran"],
                      ", ".join(x for x, k in (("TCH", keep_t), ("Sacarosa", keep_s)) if b in k) or "ninguno"])
    tabla("A2", "Efecto de cada bloque sobre el RMSE de validación (XGBoost)",
          ["Bloque agregado", "TCH (%)", "Folds", "Sacarosa (%)", "Folds", "Se conserva en"], filas, [3.8, 1.9, 1.5, 2.2, 1.5, 3.2],
          nota="Cambio porcentual del RMSE frente a la base (negativo = mejora) y folds que mejoran, de 4.")

subtitulo("C. Hiperparámetros elegidos por Optuna")
ot_, os2 = leer("optuna_tch.csv"), leer("optuna_sac.csv")
if ot_ is not None:
    filas = []
    for m in ("Ridge", "Lasso", "KNN", "Random Forest", "XGBoost"):
        filas.append([m, hiper(ot_.set_index("Modelo").loc[m, "Hiperparámetro"]), hiper(os2.set_index("Modelo").loc[m, "Hiperparámetro"])])
    tabla("A3", "Mejores hiperparámetros por modelo", ["Modelo", "TCH", "Sacarosa"], filas, [2.4, 6.6, 6.6])

subtitulo("D. Selección de variables")
sv = leer("seleccion_variables.csv", index_col=0)
if sv is not None:
    filas = [[o, int(sv.loc[o, "Variables antes"]), int(sv.loc[o, "Descartadas"]), f2(sv.loc[o, "Δ %"], 2), lista_nombres(sv.loc[o, "Variables descartadas"])]
             for o in sv.index]
    tabla("A4", "Resultado de la selección por permutación agrupada", ["Objetivo", "Antes", "Quitadas", "Δ RMSE (%)", "Variables quitadas"],
          filas, [1.8, 1.3, 1.8, 1.9, 8.8])

subtitulo("E. Sensibilidad de los coeficientes a la imputación de las lluvias")
st, ss = leer("sensibilidad_tch.csv", header=[0, 1], index_col=0), leer("sensibilidad_sac.csv", header=[0, 1], index_col=0)
if st is not None:
    filas = []
    for objetivo, tab in (("TCH", st), ("Sacarosa", ss)):
        for v in tab.index:
            if v in ("Luvias 9 -FC",):
                continue
            def c(esc):
                try:
                    x = float(tab.loc[v, (esc, "Coef")])
                    return "-" if pd.isna(x) else (f"{x:+.4f}" if abs(x) < 0.1 else f"{x:+.2f}")
                except KeyError:
                    return "-"
            filas.append([objetivo, nombre(v), c("Actual (mediana + bandera)"), c("MICE"), c("MNAR −20%"), c("MNAR +20%"),
                          "Sí" if str(tab.loc[v, [k for k in tab.columns if k[0] == "Robusta"][0]]).lower() == "true" else "No"])
    tabla("A5", "Coeficientes del modelo lineal según el tratamiento de las lluvias faltantes",
          ["Objetivo", "Variable", "Mediana + indicador", "MICE", "MNAR −20%", "MNAR +20%", "Robusta"], filas,
          [1.8, 3.6, 2.4, 1.8, 2.1, 2.1, 1.8],
          nota="Robusta: mismo signo y misma significancia (5 %) en los cuatro escenarios.")

subtitulo("F. Independencia de los errores y piso de ruido")
it, is_ = leer("independencia_tch.csv", index_col=0), leer("independencia_sac.csv", index_col=0)
if it is not None:
    filas = [[g, f2(it.loc[g, "ICC"]), f2(is_.loc[g, "ICC"])] for g in it.index]
    tabla("A6", "Fracción de la varianza del error compartida dentro de cada grupo (correlación intraclase)",
          ["Grupo", "TCH", "Sacarosa"], filas, [8.0, 3.0, 3.0],
          nota="0 indica errores independientes; todas las pruebas F son significativas (p < 0.001); el ICC por lote en sacarosa (0.04) es débil.")
pr = leer("piso_ruido.csv", index_col=0)
if pr is not None:
    filas = []
    for o in pr.index:
        r = pr.loc[o]
        filas.append([o, f2(r["RMSE ingenuo (promedio)"], 3), f2(r["RMSE del modelo (CV)"], 3), f2(r["Piso B: Gamma (con estas variables)"], 3),
                      f2(r["Piso A: gemelos (ruido propio del lote)"], 3)])
    tabla("A7", "Error mínimo estimado frente al error del modelo", ["Objetivo", "Ingenuo", "Modelo (CV)", "Piso Gamma", "Piso gemelos"],
          filas, [3.0, 2.6, 2.8, 2.6, 2.8])

subtitulo("G. Importancia de las variables y diagnóstico del modelo")
figura("fig2_importancia_shap.png",
       "Fig. A1. Importancia media de las siete variables principales según SHAP (XGBoost): (a) TCH y (b) sacarosa. Las variables de "
       "historial y de desempeño reciente se ubican entre las más influyentes.", ancho_cm=12.5)
figura("fig3_residual_mes_anio.png",
       "Fig. A2. Residual medio por mes de cosecha (predicciones fuera de muestra, banda de ±2 errores estándar): (a) TCH y (b) sacarosa. "
       "Los residuales se mueven juntos en el tiempo, señal de un factor común no medido.", ancho_cm=14.0)
figura("figA1_curva_aprendizaje.png",
       "Fig. A3. Curva de aprendizaje (RMSE de validación y de entrenamiento según el tamaño del entrenamiento): (a) TCH y (b) sacarosa. "
       "La validación se aplana: duplicar los datos mejoraría 1 a 2 %.", ancho_cm=14.0)

for campo in ("author", "last_modified_by", "title", "comments", "keywords", "subject"):      # metadatos de la plantilla
    setattr(doc.core_properties, campo, "")
doc.core_properties.author = AUTORES
doc.core_properties.title = TITULO
doc.save(SALIDA)
print("Guardado:", SALIDA)
