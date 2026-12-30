import os
import sys

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
APP_DIR = os.path.join(BASE_DIR, "app")

if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)

from routes.whatsapp import router as whatsapp_router
from routes.pagavoz_whatsapp import router as pagavoz_whatsapp_router

app = FastAPI(title="Pasarela Evolution API - Multi-Tenant Seguro")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(whatsapp_router)
app.include_router(pagavoz_whatsapp_router)


@app.get("/health", response_class=PlainTextResponse)
async def health():
    return "OK"
