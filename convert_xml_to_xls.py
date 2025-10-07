#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import argparse
from pathlib import Path
import pandas as pd
import xmltodict
from typing import Any, Dict, List, Tuple, Optional

TARGET_SECTIONS = ["grupos", "docentes", "no_docentes", "alumnos"]

def ensure_list(x):
    if x is None:
        return []
    if isinstance(x, list):
        return x
    return [x]

def first_list_in_dict(d: Dict[str, Any]) -> Optional[Tuple[str, List[Any]]]:
    if not isinstance(d, dict):
        return None
    for k, v in d.items():
        if isinstance(v, list):
            return k, v
        if isinstance(v, dict):
            sub = first_list_in_dict(v)
            if sub:
                return sub
    return None

def extract_records(section_obj: Any, section_name: str) -> List[Dict[str, Any]]:
    records: List[Dict[str, Any]] = []
    if section_obj is None:
        return records
    if isinstance(section_obj, list):
        for item in section_obj:
            rec = item if isinstance(item, dict) else {"#text": item}
            rec["_section"] = section_name
            if isinstance(item, dict) and len(item) == 1:
                rec["_tag"] = list(item.keys())[0]
            records.append(rec)
        return records
    if isinstance(section_obj, dict):
        found = first_list_in_dict(section_obj)
        if found:
            tag, lst = found
            for item in ensure_list(lst):
                rec = item.copy() if isinstance(item, dict) else {"#text": item}
                rec["_section"] = section_name
                rec["_tag"] = tag
                records.append(rec)
            return records
        rec = section_obj.copy()
        rec["_section"] = section_name
        records.append(rec)
        return records
    return [{"#text": section_obj, "_section": section_name}]

def normalize_df(records: List[Dict[str, Any]]) -> pd.DataFrame:
    if not records:
        return pd.DataFrame()
    df = pd.json_normalize(records, sep="__")
    meta = [c for c in ["_section", "_tag"] if c in df.columns]
    other = [c for c in df.columns if c not in meta]
    return df[meta + other] if meta else df

def get_section(root: Dict[str, Any], name: str):
    if not isinstance(root, dict):
        return None
    if name in root:
        return root[name]
    if name == "docentes" and "docente" in root:
        return root["docente"]
    if name == "no_docentes":
        for alt in ("noDocentes", "no-docentes", "noDocente", "no_docente"):
            if alt in root:
                return root[alt]
    return None

# -------- Helpers selección/formatos --------

def pick_column(df: pd.DataFrame, candidates: List[str]) -> Optional[str]:
    cols = list(df.columns)
    lowers = [c.lower() for c in cols]
    for cand in candidates:
        c = cand.lower()
        for i, lc in enumerate(lowers):
            if c in lc:
                return cols[i]
    return None

def coerce_text(series: pd.Series) -> pd.Series:
    return series.astype(str).where(~series.isna(), None)

def normalize_fecha(series: pd.Series) -> pd.Series:
    try:
        dt = pd.to_datetime(series, dayfirst=True, errors="coerce")
        return dt.dt.strftime("%d/%m/%Y")
    except Exception:
        return series

# ----- PERSONAL (docentes + no_docentes) -----

def build_personal_df(df_doc: pd.DataFrame, df_nodoc: pd.DataFrame) -> pd.DataFrame:
    if not df_doc.empty:
        df_doc = df_doc.copy()
        df_doc["Tipo"] = "Docente"
    if not df_nodoc.empty:
        df_nodoc = df_nodoc.copy()
        df_nodoc["Tipo"] = "No Docente"
    base = pd.concat([df_doc, df_nodoc], ignore_index=True, sort=False) if (not df_doc.empty or not df_nodoc.empty) else pd.DataFrame()
    cols_final = ["Tipo","Documento","Nombre","Apellido1","Apellido2","Fecha Nacimiento"]
    if base.empty:
        return pd.DataFrame(columns=cols_final)
    col_documento = pick_column(base, ["documento","dni","nif","num_documento","nro_documento","id"])
    col_nombre    = pick_column(base, ["nombre","name"])
    col_ape1      = pick_column(base, ["apellido1","apellido_1","primerapellido","primer_apellido"])
    col_ape2      = pick_column(base, ["apellido2","apellido_2","segundoapellido","segundo_apellido"])
    col_fecha     = pick_column(base, ["@fecha_nac","fecha_nac","fecha nacimiento","fechanacimiento","fecha_nacimiento","f_nacimiento","birth","nacimiento"])
    out = pd.DataFrame()
    out["Tipo"] = base.get("Tipo")
    out["Documento"] = coerce_text(base[col_documento]) if col_documento else pd.Series(dtype="string")
    out["Nombre"] = base[col_nombre] if col_nombre else pd.Series(dtype="string")
    out["Apellido1"] = base[col_ape1] if col_ape1 else pd.Series(dtype="string")
    out["Apellido2"] = base[col_ape2] if col_ape2 else pd.Series(dtype="string")
    out["Fecha Nacimiento"] = normalize_fecha(base[col_fecha]) if col_fecha else pd.Series(dtype="string")
    return out[cols_final]

# ----- ALUMNOS → MATRÍCULA -----

ALUMNOS_ORDER = [
    "NIA","Nombre","Apellido1","Apellido2","Fecha Nacimiento","Sexo",
    "Documento","Estado","F. Matricula","Enseñanza","Ciclo FP/Prog. PFCB",
    "Curso","Grupo"
]

def build_alumnos_df(df_al: pd.DataFrame) -> pd.DataFrame:
    if df_al.empty:
        return pd.DataFrame(columns=ALUMNOS_ORDER)

    def pick(cands): return pick_column(df_al, cands)

    col_nia      = pick(["nia","id_alumno","num_interno"])
    col_nombre   = pick(["nombre","name"])
    col_ape1     = pick(["apellido1","apellido_1","primerapellido","primer_apellido"])
    col_ape2     = pick(["apellido2","apellido_2","segundoapellido","segundo_apellido"])
    col_fnac     = pick(["@fecha_nac","fecha_nac","fecha nacimiento","fechanacimiento","fecha_nacimiento","f_nacimiento","birth","nacimiento"])
    col_sexo     = pick(["sexo","genero","género"])
    col_doc      = pick(["documento","dni","nif","num_documento","nro_documento","id"])
    col_estado   = pick(["estado","situacion","situación","status"])
    col_fmat     = pick(["f_matricula","fecha_matricula","fecha de matricula","fecha_matrícula","matricula","alta"])
    col_ensen    = pick(["ensenanza","enseñanza","tipo_ensenanza","tipo_enseñanza","etapa"])
    col_ciclo    = pick(["ciclo","fp","prog","pfcb","ciclo_fp","ciclofp","programa"])
    col_curso    = pick(["curso","nivel"])
    col_grupo    = pick(["grupo","clase","aula"])

    out = pd.DataFrame()
    out["NIA"] = coerce_text(df_al[col_nia]) if col_nia else pd.Series(dtype="string")
    out["Nombre"] = df_al[col_nombre] if col_nombre else pd.Series(dtype="string")
    out["Apellido1"] = df_al[col_ape1] if col_ape1 else pd.Series(dtype="string")
    out["Apellido2"] = df_al[col_ape2] if col_ape2 else pd.Series(dtype="string")
    out["Fecha Nacimiento"] = normalize_fecha(df_al[col_fnac]) if col_fnac else pd.Series(dtype="string")
    out["Sexo"] = df_al[col_sexo] if col_sexo else pd.Series(dtype="string")
    out["Documento"] = coerce_text(df_al[col_doc]) if col_doc else pd.Series(dtype="string")
    out["Estado"] = df_al[col_estado] if col_estado else pd.Series(dtype="string")
    out["F. Matricula"] = normalize_fecha(df_al[col_fmat]) if col_fmat else pd.Series(dtype="string")
    out["Enseñanza"] = df_al[col_ensen] if col_ensen else pd.Series(dtype="string")
    out["Ciclo FP/Prog. PFCB"] = df_al[col_ciclo] if col_ciclo else pd.Series(dtype="string")
    out["Curso"] = df_al[col_curso] if col_curso else pd.Series(dtype="string")
    out["Grupo"] = df_al[col_grupo] if col_grupo else pd.Series(dtype="string")

    return out[ALUMNOS_ORDER]

# ---------------- Guardado (XLSX + CSV) ----------------

def save_table(out_dir: Path, base_name: str, df: pd.DataFrame):
    """
    base_name: nombre sin extensión (p.ej. 'Personal', 'Grupos', 'Matrícula')
    Guarda .xlsx y .csv (UTF-8 BOM, ';' como separador).
    """
    xlsx_path = out_dir / f"{base_name}.xlsx"
    csv_path  = out_dir / f"{base_name}.csv"

    if df.empty:
        with pd.ExcelWriter(xlsx_path, engine="openpyxl") as xw:
            pd.DataFrame({"info": [f"Sin datos para '{base_name}'"]}).to_excel(
                xw, index=False, sheet_name=base_name[:31]  # límite de Excel
            )
        pd.DataFrame(columns=df.columns).to_csv(csv_path, index=False, sep=';', encoding='utf-8-sig')
        return

    # Ajustes de tipos de texto que no deben perder formato
    for col in ["Documento", "NIA"]:
        if col in df.columns:
            df[col] = df[col].astype(str)

    # Excel
    df.to_excel(xlsx_path, index=False)
    # CSV (Excel-friendly en ES)
    df.to_csv(csv_path, index=False, sep=';', encoding='utf-8-sig')

# ------------------------------ PIPELINE ------------------------------

def split_xml(xml_path: Path, out_dir: Path):
    text = xml_path.read_text(encoding="utf-8")
    parsed = xmltodict.parse(text)
    if not isinstance(parsed, dict) or not parsed:
        raise ValueError("XML no reconocido.")
    root_name = next(iter(parsed.keys()))
    root = parsed[root_name]
    out_dir.mkdir(parents=True, exist_ok=True)

    # Parse genérico
    section_data: Dict[str, Any] = {name: get_section(root, name) for name in TARGET_SECTIONS}
    dfs: Dict[str, pd.DataFrame] = {}
    for name, obj in section_data.items():
        recs = extract_records(obj, name)
        df = normalize_df(recs)
        if name == "grupos":
            codigo_col = next((c for c in df.columns if "codigo" in c.lower()), None)
            nombre_col = next((c for c in df.columns if "nombre" in c.lower()), None)
            df = pd.DataFrame({
                "Código": df[codigo_col] if codigo_col else [],
                "Nombre": df[nombre_col] if nombre_col else []
            })
        dfs[name] = df

    # Personal (docentes + no_docentes)
    df_personal = build_personal_df(dfs.get("docentes", pd.DataFrame()),
                                    dfs.get("no_docentes", pd.DataFrame()))
    # Matrícula (alumnos)
    df_matricula = build_alumnos_df(dfs.get("alumnos", pd.DataFrame()))
    # Grupos ya preparado en dfs["grupos"]

    # Guardar en XLSX + CSV con los nombres pedidos
    save_table(out_dir, "Personal", df_personal)
    save_table(out_dir, "Grupos", dfs.get("grupos", pd.DataFrame()))
    save_table(out_dir, "Matrícula", df_matricula)

def main():
    ap = argparse.ArgumentParser(description="XML → Excel/CSV (Personal, Grupos y Matrícula).")
    ap.add_argument("xml", help="Ruta al archivo XML de entrada")
    ap.add_argument("-o", "--out", default="salida_excel", help="Directorio de salida")
    args = ap.parse_args()
    xml_path = Path(args.xml).expanduser().resolve()
    out_dir = Path(args.out).expanduser().resolve()
    split_xml(xml_path, out_dir)
    print("Listo.\nArchivos creados en:", out_dir)
    for n in ["Personal.xlsx","Personal.csv","Grupos.xlsx","Grupos.csv","Matrícula.xlsx","Matrícula.csv"]:
        print(f"- {n}")

if __name__ == "__main__":
    main()
