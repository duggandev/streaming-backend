# PagaVoz: token para envío desde Supabase

`POST /api/pagavoz/whatsapp/send` acepta dos tipos de Bearer:

- Una sesión de administrador de PagaVoz, como antes.
- El secreto `PAGAVOZ_WHATSAPP_SEND_TOKEN` para integración entre servidores.

El secreto se generó localmente con `secrets.token_urlsafe(32)` y prefijo `pv_send_`.
Está guardado en `.env`, que Git ignora. No copiarlo a Flutter, al navegador ni a logs.

La credencial de servicio solo autoriza enviar mensajes mediante la instancia fija
`PAGAVOZ_WHATSAPP_INSTANCE_NAME`. No permite crear, consultar ni desconectar la
instancia; esas operaciones requieren una sesión de administrador. El cliente no
puede elegir otra instancia. Se conserva el contrato:

```json
{"number":"51987654321","text":"Texto del mensaje"}
```

## Activación

1. Configurar `PAGAVOZ_WHATSAPP_SEND_TOKEN` en el entorno del servidor de producción
   con el valor del `.env` local. La configuración local no publica el cambio.
2. Desplegar los archivos y reiniciar el backend para cargar la variable.
3. En secretos de Supabase configurar `WHATSAPP_API_TOKEN` con ese mismo valor.
4. Configurar `WHATSAPP_API_URL` con la URL pública HTTPS completa de
   `/api/pagavoz/whatsapp/send`.

El token no depende de la sesión de un administrador. Revocarlo o rotarlo requiere
cambiarlo en el backend y Supabase, y reiniciar el backend. Si no está configurado,
las solicitudes de servicio fallan; los envíos con sesión de administrador siguen
funcionando. La instancia de WhatsApp debe estar conectada previamente.

Los límites y vencimientos de los códigos los controla la Edge Function y la base
de datos de PagaVoz. Este backend autentica al emisor y realiza el envío.

## Pruebas sin llamadas externas

```bash
python -B -m unittest discover -s tests -p test_pagavoz_send_token.py -v
```

Las pruebas simulan Supabase y Evolution; no envían WhatsApp ni utilizan el token real.
