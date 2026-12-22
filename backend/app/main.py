from fastapi import FastAPI

app = FastAPI(title="Gameus API", version="1.0.0")

@app.get("/")
def root():
    return {"message": "Bienvenido a Gameus"}