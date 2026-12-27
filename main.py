from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
import os
import json
import requests
from datetime import datetime, timedelta

app = FastAPI()

API_KEY = os.getenv("CHARTEXCHANGE_API_KEY")
NINJAS_API_KEY = "I71MikN7igo6drJ9EoKKrxJZt25TPXHQ6u50OKXd"  # مفتاح FMP

app.mount("/static", StaticFiles(directory="static"), name="static")

class SymbolRequest(BaseModel):
    symbol: str

@app.get("/")
def serve_home():
    return FileResponse("static/index.html")

@app.get("/favorites")
def serve_favorites():
    return FileResponse("static/favorites.html")

@app.get("/health")
def health():
    return {"status": "ok", "api_key_set": bool(API_KEY), "fmp_key_set": bool(FMP_API_KEY)}

def load_local_splits():
    try:
        with open("data/reverse_splits.json", "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return []

@app.get("/reverse-splits")
def get_reverse_splits():
    # نجرب نجلب من FMP
    try:
        today = datetime.utcnow().date()
        from_date = (today - timedelta(days=3)).strftime("%Y-%m-%d")
        to_date = (today + timedelta(days=7)).strftime("%Y-%m-%d")
        
        url = "https://financialmodelingprep.com/api/v3/stock_split_calendar"
        params = {
            "from": from_date,
            "to": to_date,
            "apikey": FMP_API_KEY
        }
        
        r = requests.get(url, params=params, timeout=20)
        if r.status_code == 200:
            data = r.json()
            reverse_splits = []
            
            for item in data:
                # فلترة الـ reverse splits فقط (numerator أصغر من denominator)
                num = item.get("numerator", 0)
                den = item.get("denominator", 1)
                if num and den and num < den:
                    reverse_splits.append({
                        "symbol": item.get("symbol"),
                        "company": item.get("symbol"),  # FMP ما يعطي اسم الشركة في هذا الـ endpoint
                        "date": item.get("date"),
                        "ratio": f"{num}-for-{den}",
                        "description": "تقسيم عكسي"
                    })
            
            if reverse_splits:
                reverse_splits.sort(key=lambda x: x.get("date", ""), reverse=True)
                return {
                    "count": len(reverse_splits),
                    "source": "Financial Modeling Prep (FMP)",
                    "period": f"{from_date} to {to_date}",
                    "stocks": reverse_splits[:30]
                }
    except Exception as e:
        print("FMP Error:", e)

    # الرجوع للملف المحلي لو فشل FMP
    try:
        data = load_local_splits()
        cutoff = (datetime.utcnow() - timedelta(days=7)).date()
        recent = [item for item in data if datetime.strptime(item["date"], "%Y-%m-%d").date() >= cutoff]
        recent.sort(key=lambda x: x.get("date", ""), reverse=True)
        
        return {
            "count": len(recent),
            "source": "Local data file (FMP failed)",
            "period": "last 7 days",
            "stocks": recent
        }
    except Exception as e:
        return {"error": str(e), "stocks": []}

# === المفضلة ===
FAVORITES_FILE = "data/favorites.json"

def load_favorites():
    try:
        with open(FAVORITES_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return []

def save_favorites(favorites):
    with open(FAVORITES_FILE, "w", encoding="utf-8") as f:
        json.dump(favorites, f, ensure_ascii=False, indent=2)

@app.get("/favorites/list")
def get_favorites():
    return {"favorites": load_favorites()}

@app.post("/favorites/add")
def add_favorite(req: SymbolRequest):
    favorites = load_favorites()
    if req.symbol not in favorites:
        favorites.append(req.symbol)
        save_favorites(favorites)
        return {"message": f"تمت إضافة {req.symbol} للمفضلة"}
    return {"message": f"{req.symbol} موجود بالفعل في المفضلة"}

@app.post("/favorites/remove")
def remove_favorite(req: SymbolRequest):
    favorites = load_favorites()
    if req.symbol in favorites:
        favorites.remove(req.symbol)
        save_favorites(favorites)
        return {"message": f"تمت إزالة {req.symbol} من المفضلة"}
    return {"message": "السهم غير موجود في المفضلة"}
