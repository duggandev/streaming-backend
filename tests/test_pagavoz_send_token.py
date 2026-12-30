import sys
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from core import pagavoz, pagavoz_sender
from routes import pagavoz_whatsapp

TOKEN = "pv_send_" + "a" * 43


class SenderAuthenticationTests(unittest.IsolatedAsyncioTestCase):
    async def test_missing_credentials_denied(self):
        with self.assertRaises(HTTPException) as error:
            await pagavoz_sender.obtener_emisor_pagavoz(None)
        self.assertEqual(error.exception.status_code, 401)

    async def test_service_token_uses_fixed_instance_without_admin_lookup(self):
        with patch.object(pagavoz_sender, "PAGAVOZ_WHATSAPP_SEND_TOKEN", TOKEN), \
             patch.object(pagavoz_sender, "PAGAVOZ_WHATSAPP_INSTANCE_NAME", "pagavoz-test"), \
             patch.object(pagavoz_sender, "obtener_admin_pagavoz", new_callable=AsyncMock) as admin:
            value = await pagavoz_sender.obtener_emisor_pagavoz(HTTPAuthorizationCredentials(scheme="Bearer", credentials=TOKEN))
        self.assertEqual(value, {"instance_name": "pagavoz-test", "auth_type": "service"})
        admin.assert_not_awaited()

    async def test_wrong_token_rejected_without_admin_fallback(self):
        with patch.object(pagavoz_sender, "PAGAVOZ_WHATSAPP_SEND_TOKEN", TOKEN), \
             patch.object(pagavoz_sender, "obtener_admin_pagavoz", new_callable=AsyncMock) as admin:
            with self.assertRaises(HTTPException) as error:
                await pagavoz_sender.obtener_emisor_pagavoz(HTTPAuthorizationCredentials(scheme="Bearer", credentials="pv_send_wrong"))
        self.assertEqual(error.exception.status_code, 401)
        admin.assert_not_awaited()

    async def test_unconfigured_and_short_tokens_fail_closed(self):
        for token in ("", "pv_send_short"):
            with patch.object(pagavoz_sender, "PAGAVOZ_WHATSAPP_SEND_TOKEN", token):
                with self.assertRaises(HTTPException) as error:
                    await pagavoz_sender.obtener_emisor_pagavoz(HTTPAuthorizationCredentials(scheme="Bearer", credentials=TOKEN))
                self.assertEqual(error.exception.status_code, 503)

    async def test_existing_admin_send_remains_supported(self):
        credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials="existing.admin.jwt")
        with patch.object(pagavoz_sender, "obtener_admin_pagavoz", new_callable=AsyncMock, return_value={"instance_name": "pagavoz"}) as admin:
            self.assertEqual(await pagavoz_sender.obtener_emisor_pagavoz(credentials), {"instance_name": "pagavoz"})
        admin.assert_awaited_once_with(credentials)


class SenderRouteTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.app = FastAPI()
        self.app.include_router(pagavoz_whatsapp.router)
        self.client = httpx.AsyncClient(transport=httpx.ASGITransport(app=self.app), base_url="http://test")
        self.token_patch = patch.object(pagavoz_sender, "PAGAVOZ_WHATSAPP_SEND_TOKEN", TOKEN)
        self.instance_patch = patch.object(pagavoz_sender, "PAGAVOZ_WHATSAPP_INSTANCE_NAME", "pagavoz-test")
        self.token_patch.start()
        self.instance_patch.start()

    async def asyncTearDown(self):
        await self.client.aclose()
        self.instance_patch.stop()
        self.token_patch.stop()

    async def test_send_uses_token_and_server_instance(self):
        with patch.object(pagavoz_whatsapp.evolution_service, "send_text", new_callable=AsyncMock, return_value={"accepted": True}) as send:
            response = await self.client.post("/api/pagavoz/whatsapp/send", headers={"Authorization": f"Bearer {TOKEN}"},
                json={"number": "51987654321", "text": " Código de prueba ", "instanceName": "attacker"})
        self.assertEqual(response.status_code, 200)
        send.assert_awaited_once_with("pagavoz-test", "51987654321", "Código de prueba")

    async def test_invalid_token_does_not_send(self):
        with patch.object(pagavoz_whatsapp.evolution_service, "send_text", new_callable=AsyncMock) as send:
            response = await self.client.post("/api/pagavoz/whatsapp/send", headers={"Authorization": "Bearer pv_send_invalid"},
                json={"number": "51987654321", "text": "test"})
        self.assertEqual(response.status_code, 401)
        send.assert_not_awaited()

    async def test_empty_message_does_not_send(self):
        with patch.object(pagavoz_whatsapp.evolution_service, "send_text", new_callable=AsyncMock) as send:
            response = await self.client.post("/api/pagavoz/whatsapp/send", headers={"Authorization": f"Bearer {TOKEN}"},
                json={"number": "51987654321", "text": "  "})
        self.assertEqual(response.status_code, 422)
        send.assert_not_awaited()

    async def test_service_token_cannot_manage_instance(self):
        # Exercise the real admin dependency with a mocked Supabase rejection.
        with patch.object(pagavoz, "PAGAVOZ_SUPABASE_URL", "https://supabase.test"), \
             patch.object(pagavoz, "PAGAVOZ_SUPABASE_ANON_KEY", "test-key"), \
             patch.object(pagavoz, "PAGAVOZ_WHATSAPP_INSTANCE_NAME", "pagavoz-test"), \
             patch("core.pagavoz.httpx.AsyncClient") as factory:
            factory.return_value.__aenter__.return_value.get = AsyncMock(return_value=httpx.Response(401))
            for endpoint in ("create", "status", "logout"):
                response = await self.client.post(f"/api/pagavoz/whatsapp/{endpoint}", headers={"Authorization": f"Bearer {TOKEN}"})
                self.assertEqual(response.status_code, 401)


if __name__ == "__main__":
    unittest.main()
