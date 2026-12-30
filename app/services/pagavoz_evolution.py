"""Non-destructive connection flow used only by PagaVoz."""
from urllib.parse import quote
import httpx
from fastapi import HTTPException
from services.evolution import EvolutionService


class PagaVozEvolutionService(EvolutionService):
    async def connect_instance(self, instance_name: str):
        self._ensure_configured()
        name = quote(instance_name, safe='')
        base = self.base_url.rstrip('/')
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                state = await client.get(f'{base}/instance/connectionState/{name}', headers=self.headers)
                if state.status_code == 200:
                    current = state.json().get('instance', {}).get('state', 'close').lower()
                    if current == 'open':
                        return {'status': 'open', 'instance_name': instance_name}
                    response = await client.get(f'{base}/instance/connect/{name}', headers=self.headers)
                elif state.status_code == 404:
                    response = await client.post(f'{base}/instance/create', headers=self.headers,
                        json={'instanceName': instance_name, 'integration': 'WHATSAPP-BAILEYS', 'qrcode': True})
                else:
                    raise HTTPException(502, 'Evolution no pudo consultar la instancia de PagaVoz.')
                if response.status_code not in (200, 201):
                    raise HTTPException(502, 'Evolution no pudo vincular la instancia. Vuelve a consultar su estado.')
                data = response.json()
        except httpx.RequestError:
            raise HTTPException(502, 'No se pudo contactar con Evolution para vincular PagaVoz.')
        # Do not expose Evolution's internal hash or credentials to the browser.
        qr = data.get('qrcode') or data
        return {'status': 'connecting', 'instance_name': instance_name,
                'qrcode': {'base64': qr.get('base64'), 'code': qr.get('code')}}
