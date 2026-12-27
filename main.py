from fastapi import FastAPI
import os
import requests
import csv
from datetime import datetime, timedelta
from io import StringIO

app = FastAPI()

API_KEY = os.getenv("CHARTEXCHANGE_API_KEY")

@app.get("/")
def home():
    return {"message": "Stock Filter API is running"}

@app.get("/health")
def health():
    return {"status": "ok", "api_key_set": bool(API_KEY)}

@app.get("/reverse-splits")
def get_reverse_splits():
    try:
        url = "https://signal8.ai/datasets/reverse-splits.csv"
        r = requests.get(url, timeout=30)
        r.raise_for_status()
        
        reader = csv.DictReader(StringIO(r.text))
        cutoff = datetime.utcnow() - timedelta(days=7)
        
        results = []
        for row in reader:
            filing_date_str = row.get("filing_date", "")
            if not filing_date_str:
                continue
            try:
                filing_date = datetime.strptime(filing_date_str[:10], "%Y-%m-%d")
            except:
                continue
            
            if filing_date >= cutoff:
                ratio = row.get("ratio_1_for")
                results.append({
                    "symbol": row.get("ticker"),
                    "company": row.get("company_name"),
                    "ratio": f"1-for-{ratio}" if ratio else None,
                    "filing_date": filing_date_str[:10],
                    "form": row.get("form_type")
                })
        
        # ترتيب حسب التاريخ (الأحدث أولاً)
        results.sort(key=lambda x: x["filing_date"], reverse=True)
        
        return {
            "count": len(results),
            "source": "Signal8 (SEC filings)",
            "period": "last 7 days",
            "stocks": results[:30]
        }
    
    except Exception as e:
        return {"error": str(e)}
