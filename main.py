from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
import os
import json
import requests
from datetime import datetime, timedelta

app = FastAPI()

API_KEY = os.getenv("CHARTEXCHANGE_API_KEY")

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
    return {"status": "ok", "api_key_set": bool(API_KEY)}

def load_local_splits():
    try:
        with open("data/reverse_splits.json", "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return []

@app.get("/reverse-splits")
def get_reverse_splits():
    # أولاً نجرب نجلب من Yahoo Finance
    try:
        url = "https://query1.finance.yahoo.com/v1/finance/calendar/splits"
        params = {
            "count": 50,
            "formatted": "true"
        }
        headers = {
            "User-Agent": "Mozilla/5.0"
        }
        r = requests.get(url, params=params, headers=headers, timeout=15)
        if r.status_code == 200:
            data = r.json()
            # معالجة البيانات لو طلعت
            # (الهيكل ممكن يتغير، لذلك نرجع للملف المحلي لو فشل)
            return {
                "count": 0,
                "source": "Yahoo Finance (attempted)",
                "note": "Yahoo endpoint may need adjustment",
                "raw_status": r.status_code,
                "stocks": []
            }
    except Exception as e:
        pass  # نكمل للملف المحلي

    # الرجوع للملف المحلي
    try:
        data = load_local_splits()
        cutoff = (datetime.utcnow() - timedelta(days=7)).date()
        recent = []
        
        for item in data:
            try:
                split_date = datetime.strptime(item["date"], "%Y-%m-%d").date()
                if split_date >= cutoff:
                    recent.append(item)
            except:
                continue
        
        recent.sort(key=lambda x: x.get("date", ""), reverse=True)
        
        return {
            "count": len(recent),
            "source": "Local data file (Yahoo failed)",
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
