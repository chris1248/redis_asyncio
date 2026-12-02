from fastapi import FastAPI

app = FastAPI()


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/add/{a}/{b}")
def add(a: int, b: int) -> dict:
    return {"sum": a + b}