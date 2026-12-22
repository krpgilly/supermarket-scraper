import json
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Supermarket Price Comparison")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
)

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "exports" / "comparison.json"


def load_data():
    if not DATA.exists():
        raise HTTPException(status_code=503, detail="comparison.json not generated yet")
    return json.loads(DATA.read_text(encoding="utf-8"))


@app.get("/summary")
def summary():
    d = load_data()
    return {
        "generated_at": d["generated_at"],
        "count": d["count"],
        "summary": d["summary"],
        "note": d["note"],
    }


@app.get("/comparisons")
def comparisons(cheaper: str | None = None, unit_type: str | None = None):
    items = load_data()["comparisons"]
    if cheaper:
        items = [c for c in items if c["cheaper"].lower() == cheaper.lower()]
    if unit_type:
        items = [c for c in items if c["unit_type"] == unit_type]
    return items
