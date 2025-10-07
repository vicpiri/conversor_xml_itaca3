# 🧾 README — Conversor XML a Excel y CSV

## 📌 Descripción

Este script convierte un archivo **XML** con información de **grupos**, **docentes**, **no docentes** y **alumnos** en tres archivos tabulares listos para su uso:

- **Personal.xlsx / Personal.csv** → combina los datos de docentes y no docentes.  
- **Grupos.xlsx / Grupos.csv** → contiene solo las columnas **Código** y **Nombre**.  
- **Matrícula.xlsx / Matrícula.csv** → contiene los datos de los alumnos con las columnas más habituales.

El script genera **automáticamente** versiones en **Excel (.xlsx)** y **CSV (.csv)**, listas para abrirse directamente en Microsoft Excel o LibreOffice.

---

## 🧰 Requisitos

1. **Python 3.8 o superior**  
   (Verifícalo con: `python --version` o `python3 --version`)

2. Instalar las librerías necesarias:  
   ```bash
   pip install pandas openpyxl xmltodict
   ```

---

## ⚙️ Uso

Guarda el script (por ejemplo como `convertir_xml.py`) y ejecútalo desde una terminal o consola:

```bash
python convertir_xml.py ruta/al/archivo.xml -o carpeta_salida
```

### Ejemplo

```bash
python convertir_xml.py datos_centro.xml -o export/
```

El script creará dentro de `export/` los siguientes archivos:

```
export/
├── Personal.xlsx
├── Personal.csv
├── Grupos.xlsx
├── Grupos.csv
├── Matrícula.xlsx
└── Matrícula.csv
```

---

## 🗂️ Estructura de los archivos generados

### 📘 Personal
Fusión de `<docentes>` y `<no_docentes>` con los siguientes campos:

| Campo | Descripción |
|--------|--------------|
| Tipo | “Docente” o “No Docente” según el origen |
| Documento | DNI/NIF del personal |
| Nombre | Nombre de la persona |
| Apellido1 | Primer apellido |
| Apellido2 | Segundo apellido |
| Fecha Nacimiento | Fecha de nacimiento (formato dd/mm/yyyy) |

---

### 📗 Grupos
Solo incluye los datos principales de los grupos:

| Campo | Descripción |
|--------|--------------|
| Código | Código identificativo del grupo |
| Nombre | Nombre del grupo |

---

### 📙 Matrícula
Información de los alumnos matriculados:

| Campo | Descripción |
|--------|--------------|
| NIA | Número de Identificación del Alumno |
| Nombre | Nombre del alumno |
| Apellido1 | Primer apellido |
| Apellido2 | Segundo apellido |
| Fecha Nacimiento | Fecha de nacimiento (dd/mm/yyyy) |
| Sexo | H/M |
| Documento | DNI/NIE del alumno |
| Estado | Estado de matrícula |
| F. Matricula | Fecha de matrícula |
| Enseñanza | Tipo de enseñanza (ESO, FP, etc.) |
| Ciclo FP/Prog. PFCB | Código o denominación del ciclo |
| Curso | Curso dentro del ciclo |
| Grupo | Grupo asignado |

---

## 🧩 Detalles técnicos

- Los archivos **CSV** se guardan con codificación **UTF-8 con BOM** y separador **“;”**, para abrir correctamente en Excel configurado en español.  
- Si una sección del XML no contiene datos, el script genera igualmente el archivo con un aviso interno.  
- Los atributos XML (como `@fecha_nac`) se reconocen automáticamente.  
- Las fechas se convierten a formato **dd/mm/yyyy** de manera automática.  
- Las columnas **Documento** y **NIA** se exportan como texto, evitando pérdida de ceros a la izquierda.

---

## ⚠️ Errores comunes

| Mensaje o problema | Posible causa |
|---------------------|----------------|
| `XML no reconocido` | El archivo XML está vacío o mal formado. |
| Faltan columnas en el Excel | El XML usa nombres diferentes; puede ajustarse en la función `pick_column()` del script. |
| Archivo CSV se abre con caracteres extraños | Abrirlo con codificación UTF-8 o usar Excel en español (que detecta correctamente el BOM). |

---

## 🧑‍💻 Mantenimiento y personalización

Si en tu XML los nombres de las etiquetas difieren (por ejemplo, `<f_nac>` en lugar de `<fecha_nac>`), puedes editar las listas de candidatos dentro de las funciones:

- `build_personal_df()`  
- `build_alumnos_df()`  

Allí verás líneas como:
```python
pick(["@fecha_nac","fecha_nac","fecha nacimiento","fechanacimiento","fecha_nacimiento",...])
```
Puedes añadir tus variantes sin alterar el resto del código.

---

## 🏁 Autor y licencia

**Autor:** [Tu nombre o institución]  
**Licencia:** Uso libre para fines educativos y administrativos.  
**Compatibilidad:** Probado en Windows, macOS y Linux.
