from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
import os
import json
import requests
from datetime import datetime, timedelta

app = FastAPI()

API_KEY = os.getenv("CHARTEXCHANGE_API_KEY") or "02n2qbv67ntajwedxzk8tdx28emaszoc"
NINJAS_API_KEY = "I71MikN7igo6drJ9EoKKrxJZt25TPXHQ6u50OKXd"
BASE_URL = "https://chartexchange.com/api/v1"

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

@app.get("/reverse-splits")
def get_reverse_splits():
    try:
        url = "https://api.api-ninjas.com/v1/stocksplit"
        headers = {"X-Api-Key": NINJAS_API_KEY}
        params = {"split_type": "reverse", "limit": 30}
        
        r = requests.get(url, headers=headers, params=params, timeout=20)
        if r.status_code == 200:
            data = r.json()
            reverse_splits = []
            
            for item in data:
                reverse_splits.append({
                    "symbol": item.get("ticker"),
                    "company": item.get("name") or item.get("ticker"),
                    "date": item.get("date"),
                    "ratio": item.get("ratio"),
                    "description": item.get("short_name") or "تقسيم عكسي"
                })
            
            if reverse_splits:
                return {
                    "count": len(reverse_splits),
                    "source": "API Ninjas",
                    "stocks": reverse_splits
                }
    except Exception as e:
        print("Ninjas Error:", e)

    return {"count": 0, "source": "Error", "stocks": []}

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

def get_borrow_rate(symbol: str):
    """جلب نسبة الاقتراض من ChartExchange (Interactive Brokers)"""
    if not API_KEY:
        return None
    try:
        # تنظيف الرمز
        clean_symbol = symbol.split(".")[0].split(":")[-1].upper()
        
        url = f"{BASE_URL}/data/stocks/borrow-fee/ib/"
        params = {
            "symbol": f"US:{clean_symbol}",
            "page_size": 1,
            "ordering": "-timestamp",
            "api_key": API_KEY
        }
        r = requests.get(url, params=params, timeout=15)
        if r.status_code == 200:
            data = r.json()
            results = data.get("results", [])
            if results:
                fee = results[0].get("fee")
                return fee
        return None
    except Exception as e:
        print("Borrow rate error:", e)
        return None

@app.get("/favorites/list")
def get_favorites():
    favorites = load_favorites()
    detailed = []
    
    for symbol in favorites:
        borrow = get_borrow_rate(symbol)
        detailed.append({
            "symbol": symbol,
            "borrow_rate": borrow if borrow is not None else "--"
        })
    
    return {"favorites": detailed}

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
