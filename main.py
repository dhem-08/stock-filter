from fastapi import FastAPI
import os
import requests
import pandas as pd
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
        # جلب ملف CSV من Signal8
        url = "https://signal8.ai/datasets/reverse-splits.csv"
        r = requests.get(url, timeout=30)
        r.raise_for_status()
        
        df = pd.read_csv(StringIO(r.text))
        
        # تحويل التاريخ
        df["filing_date"] = pd.to_datetime(df["filing_date"], errors="coerce")
        
        # آخر 7 أيام
        cutoff = datetime.utcnow() - timedelta(days=7)
        recent = df[df["filing_date"] >= cutoff].copy()
        
        # ترتيب حسب التاريخ
        recent = recent.sort_values("filing_date", ascending=False)
        
        # تجهيز النتيجة
        results = []
        for _, row in recent.head(30).iterrows():
            results.append({
                "symbol": row.get("ticker"),
                "company": row.get("company_name"),
                "ratio": f"1-for-{int(row.get('ratio_1_for', 0))}" if pd.notna(row.get("ratio_1_for")) else None,
                "filing_date": str(row.get("filing_date").date()) if pd.notna(row.get("filing_date")) else None,
                "form": row.get("form_type")
            })
        
        return {
            "count": len(results),
            "source": "Signal8 (SEC filings)",
            "period": "last 7 days",
            "stocks": results
        }
    
    except Exception as e:
        return {"error": str(e)}
