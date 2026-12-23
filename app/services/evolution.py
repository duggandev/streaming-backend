from fastapi import HTTPException
import httpx

from core.config import EVOLUTION_API_URL, EVOLUTION_HEADERS


def _response_detail(response: httpx.Response):
    try:
        return response.json()
    except ValueError:
        return response.text


class EvolutionService:
    def __init__(self, base_url: str | None = EVOLUTION_API_URL, headers: dict | None = None):
        self.base_url = base_url
        self.headers = headers if headers is not None else EVOLUTION_HEADERS

    def _ensure_configured(self):
        if not self.base_url:
            raise HTTPException(
                status_code=500,
                detail="EVOLUTION_API_URL no está configurada.",
            )

        if not self.headers.get("apikey"):
            raise HTTPException(
                status_code=500,
                detail="EVOLUTION_API_TOKEN no está configurado.",
            )

    async def create_instance(self, instance_name: str):
        self._ensure_configured()

        url_check = f"{self.base_url}/instance/connectionState/{instance_name}"
        url_delete = f"{self.base_url}/instance/delete/{instance_name}"
        url_create = f"{self.base_url}/instance/create"

        body_create = {
            "instanceName": instance_name,
            "integration": "WHATSAPP-BAILEYS",
            "qrcode": True,
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                check_res = await client.get(url_check, headers=self.headers)

                if check_res.status_code == 200:
                    print(
                        f"\n[DOCKER] Conflicto detectado: '{instance_name}' ya existe en memoria. Forzando eliminación..."
                    )
                    await client.delete(url_delete, headers=self.headers)
                    print("[DOCKER] Instancia antigua eliminada con éxito.")

                print(f"[DOCKER] Creando instancia limpia y fresca en Evolution: {instance_name}")
                response = await client.post(url_create, json=body_create, headers=self.headers)

            except httpx.RequestError as e:
                raise HTTPException(
                    status_code=500,
                    detail=f"Error de comunicación con el servidor de Evolution API: {str(e)}",
                )

        if response.status_code in [200, 201]:
            return response.json()

        raise HTTPException(status_code=response.status_code, detail=_response_detail(response))

    async def send_text(self, instance_name: str, number: str, text: str):
        self._ensure_configured()

        url = f"{self.base_url}/message/sendText/{instance_name}"
        body = {
            "number": number,
            "text": text,
            "delay": 1200,
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                response = await client.post(url, json=body, headers=self.headers)
            except httpx.RequestError as e:
                raise HTTPException(
                    status_code=500,
                    detail=f"Error en la red interna del VPS al procesar el mensaje: {str(e)}",
                )

        if response.status_code in [200, 201]:
            return response.json()

        raise HTTPException(status_code=response.status_code, detail=_response_detail(response))

    async def send_image(
        self,
        instance_name: str,
        number: str,
        media: str,
        caption: str | None = None,
        mimetype: str | None = None,
        file_name: str | None = None,
    ):
        self._ensure_configured()

        url = f"{self.base_url}/message/sendMedia/{instance_name}"
        body = {
            "number": number,
            "mediatype": "image",
            "media": media,
            "caption": caption or "",
            "delay": 1200,
        }
        if mimetype:
            body["mimetype"] = mimetype
        if file_name:
            body["fileName"] = file_name

        async with httpx.AsyncClient(timeout=60.0) as client:
            try:
                response = await client.post(url, json=body, headers=self.headers)
            except httpx.RequestError as e:
                raise HTTPException(
                    status_code=500,
                    detail=f"Error en la red interna del VPS al procesar la imagen: {str(e)}",
                )

        if response.status_code in [200, 201]:
            return response.json()

        raise HTTPException(status_code=response.status_code, detail=_response_detail(response))

    async def get_connection_state(self, instance_name: str):
        self._ensure_configured()

        url = f"{self.base_url}/instance/connectionState/{instance_name}"

        async with httpx.AsyncClient(timeout=10.0) as client:
            try:
                response = await client.get(url, headers=self.headers)
            except httpx.RequestError as e:
                raise HTTPException(
                    status_code=500,
                    detail=f"Error al conectar con Evolution API para verificar estado: {str(e)}",
                )

        if response.status_code == 200:
            data = response.json()
            return data.get("instance", {}).get("state", "DISCONNECTED")

        if response.status_code == 404:
            return "NOT_FOUND"

        raise HTTPException(status_code=response.status_code, detail=_response_detail(response))

    async def delete_instance(self, instance_name: str):
        self._ensure_configured()

        url = f"{self.base_url}/instance/delete/{instance_name}"

        async with httpx.AsyncClient(timeout=15.0) as client:
            try:
                response = await client.delete(url, headers=self.headers)
            except httpx.RequestError as e:
                raise HTTPException(
                    status_code=500,
                    detail=f"Error al conectar con Evolution API durante el borrado: {str(e)}",
                )

        if response.status_code == 200:
            return True

        if response.status_code == 404:
            raise HTTPException(
                status_code=404,
                detail="La instancia de WhatsApp no existía o ya había sido removida del servidor.",
            )

        raise HTTPException(status_code=response.status_code, detail=_response_detail(response))
