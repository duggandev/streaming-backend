"""PagaVoz authentication is independent of streaming configuration."""
import os
from uuid import UUID

import httpx
from fastapi import HTTPException, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from core import config  # Loads .env before reading the separate settings.

PAGAVOZ_SUPABASE_URL = os.getenv('PAGAVOZ_SUPABASE_URL', '').rstrip('/')
PAGAVOZ_SUPABASE_ANON_KEY = os.getenv('PAGAVOZ_SUPABASE_ANON_KEY', '')
PAGAVOZ_WHATSAPP_INSTANCE_NAME = os.getenv('PAGAVOZ_WHATSAPP_INSTANCE_NAME', 'pagavoz').strip()
security = HTTPBearer(auto_error=False)


async def obtener_admin_pagavoz(credentials: HTTPAuthorizationCredentials | None = Security(security)):
    if not credentials or credentials.scheme.lower() != 'bearer':
        raise HTTPException(401, 'Se requiere una sesión de PagaVoz.')
    if not PAGAVOZ_SUPABASE_URL or not PAGAVOZ_SUPABASE_ANON_KEY or not PAGAVOZ_WHATSAPP_INSTANCE_NAME:
        raise HTTPException(503, 'Falta configurar las variables PAGAVOZ del backend.')
    headers = {'apikey': PAGAVOZ_SUPABASE_ANON_KEY, 'Authorization': f'Bearer {credentials.credentials}'}
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            auth = await client.get(f'{PAGAVOZ_SUPABASE_URL}/auth/v1/user', headers=headers)
            if auth.status_code in (401, 403):
                raise HTTPException(401, 'La sesión no es válida en Supabase de PagaVoz.')
            if auth.status_code != 200:
                raise HTTPException(502, 'No se pudo validar la sesión con Supabase de PagaVoz.')
            user_id = str(UUID(auth.json()['id']))
            admins = await client.get(f'{PAGAVOZ_SUPABASE_URL}/rest/v1/billing_admins', headers=headers,
                                      params={'select': 'user_id', 'user_id': f'eq.{user_id}', 'limit': '1'})
            if admins.status_code != 200:
                raise HTTPException(502, 'No se pudieron verificar los permisos de PagaVoz.')
            rows = admins.json()
            if not isinstance(rows, list) or not any(row.get('user_id') == user_id for row in rows):
                raise HTTPException(403, 'Solo los administradores de PagaVoz pueden gestionar WhatsApp.')
    except httpx.RequestError:
        raise HTTPException(502, 'No se pudo contactar con Supabase de PagaVoz.')
    except (ValueError, KeyError, TypeError):
        raise HTTPException(502, 'Supabase devolvió una respuesta no válida.')
    return {'user_id': user_id, 'instance_name': PAGAVOZ_WHATSAPP_INSTANCE_NAME}
