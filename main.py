from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
import sqlite3, json, os, requests

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

DB_PATH = "database.db"

def query_db(query, params=()):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]

@app.get("/")
def root():
    return FileResponse("templates/index.html")

@app.get("/districts")
def get_districts():
    return query_db("SELECT id, name FROM districts")

@app.get("/district/{district_id}/stats")
def get_stats(district_id: int):
    rows = query_db("SELECT * FROM monthly_stats WHERE district_id=? ORDER BY year, month", (district_id,))
    if not rows:
        return {"message": "No data"}
    return rows

@app.get("/fetch/{district_code}")
def fetch_api(district_code: str):
    API_URL = f"https://data.gov.in/api/...&district={district_code}&api-key=YOUR_KEY"  # Replace YOUR_KEY
    try:
        r = requests.get(API_URL)
        data = r.json()
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        for m in data['data']:
            cur.execute("""
            INSERT OR REPLACE INTO monthly_stats(district_id, year, month, beneficiaries, wages_paid, avg_days)
            VALUES ((SELECT id FROM districts WHERE code=?), ?, ?, ?, ?, ?)
            """, (district_code, int(m['year']), int(m['month']), int(m['beneficiaries']),
                  int(m['wages_paid']), float(m['avg_days'])))
        conn.commit(); conn.close()
        return {"status": "success", "records": len(data['data'])}
    except Exception as e:
        return {"status": "error", "msg": str(e)}
