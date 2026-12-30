"""Send-only server credentials for PagaVoz integrations."""
import os
import secrets

from fastapi import HTTPException, Security
from fastapi.security import HTTPAuthorizationCredentials

from core.pagavoz import (
    PAGAVOZ_WHATSAPP_INSTANCE_NAME,
    obtener_admin_pagavoz,
    security,
)

# core.pagavoz loads the backend environment before reading these settings.
PAGAVOZ_WHATSAPP_SEND_TOKEN = os.getenv("PAGAVOZ_WHATSAPP_SEND_TOKEN", "").strip()
TOKEN_PREFIX = "pv_send_"


async def obtener_emisor_pagavoz(
    credentials: HTTPAuthorizationCredentials | None = Security(security),
):
    if not credentials or credentials.scheme.lower() != "bearer":
        raise HTTPException(401, "Se requiere autorización de PagaVoz.")

    candidate = credentials.credentials
    if candidate.startswith(TOKEN_PREFIX):
        configured = PAGAVOZ_WHATSAPP_SEND_TOKEN
        if not configured.startswith(TOKEN_PREFIX) or len(configured) < len(TOKEN_PREFIX) + 43:
            raise HTTPException(503, "El envío automático de PagaVoz no está configurado.")
        if not secrets.compare_digest(candidate.encode("utf-8"), configured.encode("utf-8")):
            raise HTTPException(401, "Token de envío de PagaVoz inválido.")
        if not PAGAVOZ_WHATSAPP_INSTANCE_NAME:
            raise HTTPException(503, "Falta configurar la instancia de PagaVoz.")
        return {"instance_name": PAGAVOZ_WHATSAPP_INSTANCE_NAME, "auth_type": "service"}

    # Existing admin clients continue to send with their Supabase session.
    return await obtener_admin_pagavoz(credentials)
