from fastapi import FastAPI

app = FastAPI(title="bancada-de-modelos")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
