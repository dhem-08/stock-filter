from fastapi import FastAPI
import os

app = FastAPI()

@app.get("/")
def home():
    return {"message": "Stock Filter API is running"}

@app.get("/health")
def health():
    return {"status": "ok"}
