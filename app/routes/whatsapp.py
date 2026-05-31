from fastapi import APIRouter, Depends

from core.dependencies import obtener_vendedor_autenticado
from schemas import InstanciaSchema, MensajeSchema
from services.evolution import EvolutionService


router = APIRouter(prefix="/api/whatsapp", tags=["whatsapp"])
evolution_service = EvolutionService()


@router.post("/create")
async def crear_instancia_whatsapp(payload: InstanciaSchema):
    return await evolution_service.create_instance(payload.instanceName)


@router.post("/send")
async def enviar_mensaje_whatsapp(
    payload: MensajeSchema,
    vendedor: dict = Depends(obtener_vendedor_autenticado),
):
    nombre_instancia = vendedor["instance_name"]
    vendedor_id = vendedor["vendedor_id"]

    response = await evolution_service.send_text(
        instance_name=nombre_instancia,
        number=payload.number,
        text=payload.text,
    )

    print(f"\n[ENVÍO SEGURO] Vendedor Validado: {vendedor_id}")
    print(f"[ENVÍO SEGURO] Utilizando Instancia Remota: {nombre_instancia}")

    return {
        "success": True,
        "vendedor_id": vendedor_id,
        "response": response,
    }


@router.post("/status")
async def obtener_estado_whatsapp(
    vendedor: dict = Depends(obtener_vendedor_autenticado),
):
    nombre_instancia = vendedor["instance_name"]
    vendedor_id = vendedor["vendedor_id"]

    estado_real = await evolution_service.get_connection_state(nombre_instancia)

    print(f"\n[ESTADO] Verificando conexión para el vendedor: {vendedor_id}")
    print(f"[ESTADO] Consultando instancia remota: {nombre_instancia}")

    return {
        "success": True,
        "vendedor_id": vendedor_id,
        "instance_name": nombre_instancia,
        "status": estado_real,
    }


@router.post("/logout")
async def desconectar_y_eliminar_instancia_whatsapp(
    vendedor: dict = Depends(obtener_vendedor_autenticado),
):
    nombre_instancia = vendedor["instance_name"]
    vendedor_id = vendedor["vendedor_id"]

    print(f"\n[ELIMINACIÓN] Solicitando borrado total de instancia para vendedor: {vendedor_id}")
    print(f"[ELIMINACIÓN] Destruyendo contenedor/recurso remoto: {nombre_instancia}")

    await evolution_service.delete_instance(nombre_instancia)

    return {
        "success": True,
        "vendedor_id": vendedor_id,
        "message": f"Instancia {nombre_instancia} eliminada y desconectada completamente del servidor.",
    }