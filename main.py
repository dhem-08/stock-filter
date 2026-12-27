from fastapi import FastAPI
import os
import requests
from datetime import datetime, timedelta

app = FastAPI()

API_KEY = os.getenv("CHARTEXCHANGE_API_KEY")
BASE_URL = "https://chartexchange.com/api/v1"

@app.get("/")
def home():
    return {"message": "Stock Filter API is running"}

@app.get("/health")
def health():
    return {"status": "ok", "api_key_set": bool(API_KEY)}

@app.get("/reverse-splits")
def get_reverse_splits():
    if not API_KEY:
        return {"error": "API key not set"}
    
    # آخر 7 أيام
    end_date = datetime.utcnow().date()
    start_date = end_date - timedelta(days=7)
    
    # ملاحظة: هذا مثال، قد نحتاج نعدل الـ endpoint حسب استجابة ChartExchange
    params = {
        "api_key": API_KEY,
        "page_size": 50,
        "ordering": "-date"
    }
    
    try:
        r = requests.get(f"{BASE_URL}/data/stocks/splits/", params=params, timeout=30)
        if r.status_code != 200:
            return {"error": f"API error {r.status_code}", "details": r.text[:500]}
        
        data = r.json()
        results = data.get("results", data) if isinstance(data, dict) else data
        
        # فلترة التقسيم العكسي خلال آخر 7 أيام
        reverse_splits = []
        for item in results:
            split_date_str = item.get("date")
            if not split_date_str:
                continue
            try:
                split_date = datetime.strptime(split_date_str[:10], "%Y-%m-%d").date()
            except:
                continue
            
            if start_date <= split_date <= end_date:
                # تحديد إذا كان reverse (from > to عادة)
                from_shares = float(item.get("from", 1))
                to_shares = float(item.get("to", 1))
                if from_shares > to_shares:
                    reverse_splits.append({
                        "symbol": item.get("symbol"),
                        "date": split_date_str,
                        "from": from_shares,
                        "to": to_shares,
                        "ratio": f"{int(from_shares)}-for-{int(to_shares)}"
                    })
        
        return {
            "count": len(reverse_splits),
            "period": f"{start_date} to {end_date}",
            "stocks": reverse_splits[:20]  # أول 20 فقط
        }
    
    except Exception as e:
        return {"error": str(e)}
