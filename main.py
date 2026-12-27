from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import os
import json
from datetime import datetime, timedelta

app = FastAPI()

API_KEY = os.getenv("CHARTEXCHANGE_API_KEY")

# خدمة الملفات الثابتة (الصفحة الرئيسية)
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
def serve_home():
    return FileResponse("static/index.html")

@app.get("/health")
def health():
    return {"status": "ok", "api_key_set": bool(API_KEY)}

@app.get("/reverse-splits")
def get_reverse_splits():
    try:
        # قراءة الملف المحلي
        with open("data/reverse_splits.json", "r", encoding="utf-8") as f:
            data = json.load(f)
        
        # فلترة آخر 7 أيام
        cutoff = (datetime.utcnow() - timedelta(days=7)).date()
        recent = []
        
        for item in data:
            try:
                split_date = datetime.strptime(item["date"], "%Y-%m-%d").date()
                if split_date >= cutoff:
                    recent.append(item)
            except:
                continue
        
        # ترتيب الأحدث أولاً
        recent.sort(key=lambda x: x["date"], reverse=True)
        
        return {
            "count": len(recent),
            "source": "Local data file",
            "period": "last 7 days",
            "stocks": recent
        }
    
    except FileNotFoundError:
        return {"error": "Data file not found"}
    except Exception as e:
        return {"error": str(e)}
