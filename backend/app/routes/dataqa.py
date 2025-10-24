
from fastapi import APIRouter, HTTPException
from ..models.schemas import DataAskRequest, DataAskResponse
from ..services.duckdb_engine import load_dataframe, table_schema, DuckDBRunner
from ..services.ollama_client import generate
from ..services.kg_store import KGStore
from io import BytesIO
import base64, re
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

router = APIRouter()
_df = load_dataframe()
_runner = DuckDBRunner(_df)
kg_store = KGStore()

KNOWN_LOCATIONS_HINT = "Locations are in column 'location' (e.g., kitchen, hallway, office). Use WHERE lower(location) LIKE '%kitchen%' when filtering. \n"
SYSTEM_SQL = (
    "You are a data assistant that writes a single valid DuckDB SQL query to answer a question. "
    "Only output the SQL. Do not include explanations or code fences."
)

@router.post("/data/ask", response_model=DataAskResponse)
def ask_data(req: DataAskRequest):
    schema = table_schema(_df)
    sample = _df.head(5).to_dict(orient="records")
    prompt = (
        f"{SYSTEM_SQL}\n"
        f"{KNOWN_LOCATIONS_HINT}"
        f"Table name: iaq\n"
        f"Schema (name (dtype)):\n{schema}\n\n"
        f"Sample rows (JSON):\n{sample}\n\n"
        f"Question: {req.question}\n\n"
        f"Return ONLY one DuckDB SQL statement that starts with SELECT and uses table iaq."
    )
    gen = generate(prompt)
    sql = (gen.get("content") or "").strip().strip("`")
    if sql.lower().startswith("```"):
        sql = sql.split("```")[-2].strip() if "```" in sql else sql.replace("```", "").strip()
    cols, rows = _runner.safe_execute(sql)
    return DataAskResponse(sql=sql, columns=cols, rows=rows, note="Executed with DuckDB over in-memory table 'iaq'.")

# --- Plotting helpers ---
def _parse_question(q: str):
    ql = q.lower()
    metric_map = {
        "temperature": "temperature_c",
        "temp": "temperature_c",
        "humidity": "humidity_rh",
        "pressure": "pressure_hpa",
        "iaq": "IAQ_proxy",
        "iaq score": "IAQ_proxy"
    }
    metric = None
    for k, v in metric_map.items():
        if re.search(rf"\b{k}\b", ql):
            metric = v; break
    dates = re.findall(r"(20\d{2}-\d{2}-\d{2})", q)
    date_from = dates[0] if dates else None
    date_to = dates[1] if len(dates) > 1 else None
    loc = None
    for cand in ["kitchen","office","hallway","faculty area","office hallway"]:
        if cand in ql:
            loc = "office hallway" if cand=="hallway" else cand
            break
    return {"metric": metric, "date_from": date_from, "date_to": date_to, "location": loc}

@router.post("/data/plot")
def plot_question(req: DataAskRequest):
    parsed = _parse_question(req.question)
    metric = parsed["metric"]
    if not metric:
        raise HTTPException(400, "Could not detect metric (try: temperature, humidity, pressure, IAQ).")
    df = _df.copy()
    df["Date"] = pd.to_datetime(df["Date"])
    if parsed["date_from"]:
        d0 = pd.to_datetime(parsed["date_from"])
        d1 = pd.to_datetime(parsed["date_to"]) if parsed["date_to"] else d0 + pd.Timedelta(days=1)
        df = df[(df["Date"] >= d0) & (df["Date"] < d1)]
    if parsed["location"]:
        df = df[df["location"].str.lower().str.contains(parsed["location"])]
    if df.empty:
        raise HTTPException(404, "No data for your filters.")
    fig, ax = plt.subplots(figsize=(7,3))
    ax.plot(df["Date"], df[metric])
    ax.set_xlabel("time"); ax.set_ylabel(metric)
    if parsed["date_from"] and not parsed["date_to"]:
        ax.set_title(f"{metric} on {parsed['date_from']}")
    elif parsed["date_from"] and parsed["date_to"]:
        ax.set_title(f"{metric} from {parsed['date_from']} to {parsed['date_to']}")
    else:
        ax.set_title(metric)
    lookup = {"temperature_c":"temperature","humidity_rh":"humidity"}
    label = lookup.get(metric)
    if label:
        r = kg_store.recommended_range(label)
        if r and "min" in r and "max" in r:
            ax.axhspan(r["min"], r["max"], alpha=0.1)
    buf = BytesIO(); fig.tight_layout(); fig.savefig(buf, format="png", dpi=160); plt.close(fig)
    b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
    sql = f"SELECT Date, {metric} FROM iaq"
    return {"image_b64": b64, "metric": metric, "sql": sql, "parsed": parsed}

@router.post("/data/value")
def value_question(req: DataAskRequest):
    parsed = _parse_question(req.question)
    metric = parsed["metric"]
    if not metric:
        raise HTTPException(400, "Could not detect metric (try: temperature, humidity, pressure, IAQ).")
    if not parsed["date_from"]:
        raise HTTPException(400, "Please provide a date like 2025-08-19.")
    df = _df.copy()
    df["Date"] = pd.to_datetime(df["Date"])
    d0 = pd.to_datetime(parsed["date_from"]); d1 = pd.to_datetime(parsed["date_to"]) if parsed["date_to"] else d0 + pd.Timedelta(days=1)
    dsel = df[(df["Date"] >= d0) & (df["Date"] < d1)]
    if parsed["location"]:
        dsel = dsel[dsel["location"].str.lower().str.contains(parsed["location"])]
    if dsel.empty:
        raise HTTPException(404, "No data for your filters.")
    val = float(dsel[metric].mean())
    return {"metric": metric, "date": parsed["date_from"], "value_mean": val}
