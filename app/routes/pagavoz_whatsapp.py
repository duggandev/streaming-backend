from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from core.pagavoz import obtener_admin_pagavoz
from core.pagavoz_sender import obtener_emisor_pagavoz
from services.pagavoz_evolution import PagaVozEvolutionService

router = APIRouter(prefix='/api/pagavoz/whatsapp', tags=['pagavoz-whatsapp'])
evolution_service = PagaVozEvolutionService()


class MensajePagaVoz(BaseModel):
    number: str = Field(pattern=r'^[1-9]\d{7,14}$')
    text: str = Field(min_length=1, max_length=4096)


@router.post('/create')
async def conectar(admin: dict = Depends(obtener_admin_pagavoz)):
    return await evolution_service.connect_instance(admin['instance_name'])


@router.post('/status')
async def estado(admin: dict = Depends(obtener_admin_pagavoz)):
    state = await evolution_service.get_connection_state(admin['instance_name'])
    return {'success': True, 'status': state.lower(), 'instance_name': admin['instance_name']}


@router.post('/send')
async def enviar(payload: MensajePagaVoz, admin: dict = Depends(obtener_emisor_pagavoz)):
    if not payload.text.strip():
        raise HTTPException(422, 'Escribe un mensaje.')
    result = await evolution_service.send_text(admin['instance_name'], payload.number, payload.text.strip())
    return {'success': True, 'response': result}


@router.post('/logout')
async def desconectar(admin: dict = Depends(obtener_admin_pagavoz)):
    await evolution_service.delete_instance(admin['instance_name'])
    return {'success': True, 'status': 'close'}
