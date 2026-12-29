"""Tiny FastAPI app used to demonstrate CodeAtlas route + symbol extraction."""

from fastapi import FastAPI

from services import list_users, create_user

app = FastAPI()


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/users")
def get_users():
    return list_users()


@app.post("/users")
def post_user(name: str):
    return create_user(name)
