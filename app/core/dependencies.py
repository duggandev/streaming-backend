import httpx
from fastapi import HTTPException, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from core.config import SUPABASE_ANON_KEY, SUPABASE_URL


security = HTTPBearer()


async def obtener_vendedor_autenticado(
    credentials: HTTPAuthorizationCredentials = Security(security),
):
    if not SUPABASE_URL or not SUPABASE_ANON_KEY:
        raise HTTPException(
            status_code=500,
            detail="Faltan variables de entorno de Supabase.",
        )

    token = credentials.credentials
    supabase_auth_url = f"{SUPABASE_URL}/auth/v1/user"
    headers_sb = {
        "apikey": SUPABASE_ANON_KEY,
        "Authorization": f"Bearer {token}",
    }

    async with httpx.AsyncClient() as client:
        try:
            res_auth = await client.get(supabase_auth_url, headers=headers_sb)

            if res_auth.status_code != 200:
                raise HTTPException(
                    status_code=401,
                    detail="Sesión inválida, alterada o expirada en Supabase.",
                )

            user_data = res_auth.json()
            vendedor_id = user_data.get("id")

            if not vendedor_id:
                raise HTTPException(
                    status_code=401,
                    detail="No se pudo identificar al usuario autenticado.",
                )

            res_vendedor = await client.get(
                f"{SUPABASE_URL}/rest/v1/vendedores?id=eq.{vendedor_id}&select=whatsapp_instance_name",
                headers=headers_sb,
            )

            data_vendedor = res_vendedor.json()

            if not data_vendedor or not data_vendedor[0].get("whatsapp_instance_name"):
                raise HTTPException(
                    status_code=404,
                    detail="El vendedor autenticado no tiene una instancia de WhatsApp registrada.",
                )

            return {
                "vendedor_id": vendedor_id,
                "instance_name": data_vendedor[0]["whatsapp_instance_name"],
            }

        except httpx.RequestError as e:
            raise HTTPException(
                status_code=500,
                detail=f"Error crítico al conectar con el servidor de Supabase: {str(e)}",
            )