from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.api.routers import auth, clubs, me, formations, seasons, fixtures

app = FastAPI(title="Fudbal menadzer API", version="0.1.0")

app.include_router(auth.router)
app.include_router(auth.router)
app.include_router(clubs.router)
app.include_router(me.router)
app.include_router(formations.router)
app.include_router(seasons.router)
app.include_router(fixtures.router)

@app.get("/health")
def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "ok"}