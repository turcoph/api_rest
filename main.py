"""
API REST — CREDISOLD
---------------------
Expone las funciones de CREDISOLD como endpoints HTTP.
Puede ser consumida por cualquier frontend o IA (Claude, GPT, etc).

Seguridad: API Key por header (X-API-Key)
"""

import os
import asyncio
from functools import partial
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Depends, Security
from fastapi.security.api_key import APIKeyHeader
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from scraper import CreditosScraper

load_dotenv()

app = FastAPI(
    title="CREDISOLD API",
    description="API REST para consultar el sistema CREDISOLD",
    version="1.0.0"
)

# ---------------------------------------------------------------------------
# CORS — permite que el frontend pueda consumir la API
# ---------------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # En producción, reemplazar por la URL del frontend
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# AUTENTICACIÓN por API Key
# ---------------------------------------------------------------------------
API_KEY = os.getenv("API_KEY")
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=True)

async def verificar_api_key(key: str = Security(api_key_header)):
    if key != API_KEY:
        raise HTTPException(status_code=403, detail="API Key inválida")
    return key

# ---------------------------------------------------------------------------
# SCRAPER — instancia global (mantiene la sesión HTTP)
# ---------------------------------------------------------------------------
scraper = CreditosScraper(base_url=os.getenv("APP_URL", "http://credisold.com.ar"))
SUCURSALES = ["16", "17", "18"]

def check_sesion():
    if not scraper.sesion_activa:
        raise HTTPException(status_code=401, detail="Sin sesión activa en CREDISOLD. Llamá primero a /sesion/login")

def check_sucursal(sucursal: str):
    if sucursal not in SUCURSALES:
        raise HTTPException(status_code=400, detail=f"Sucursal inválida. Usá una de: {', '.join(SUCURSALES)}")

# ---------------------------------------------------------------------------
# MODELOS
# ---------------------------------------------------------------------------
class LoginRequest(BaseModel):
    usuario: str
    password: str

# ---------------------------------------------------------------------------
# SESIÓN
# ---------------------------------------------------------------------------

@app.post("/sesion/login", tags=["Sesión"])
async def login(body: LoginRequest, _: str = Depends(verificar_api_key)):
    """Inicia sesión en CREDISOLD con usuario y contraseña."""
    loop = asyncio.get_event_loop()
    ok = await loop.run_in_executor(None, partial(scraper.login, body.usuario, body.password))
    if ok:
        return {"ok": True, "mensaje": "Login exitoso en CREDISOLD"}
    raise HTTPException(status_code=401, detail="Login fallido. Verificá usuario y contraseña.")

@app.get("/sesion/estado", tags=["Sesión"])
async def estado_sesion(_: str = Depends(verificar_api_key)):
    """Verifica si hay una sesión activa con CREDISOLD."""
    return {"activa": scraper.sesion_activa}

# ---------------------------------------------------------------------------
# CONSULTAS POR DNI
# ---------------------------------------------------------------------------

@app.get("/dni/{dni}/historico", tags=["Consultas por DNI"])
async def informe_historico(dni: str, _: str = Depends(verificar_api_key)):
    """Historial completo de créditos de un cliente por DNI."""
    check_sesion()
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, partial(scraper.informe_historico_dni, dni))

@app.get("/dni/{dni}/historico-fc", tags=["Consultas por DNI"])
async def informe_historico_fc(dni: str, _: str = Depends(verificar_api_key)):
    """Historial de Financiación Comercial (FC) por DNI."""
    check_sesion()
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, partial(scraper.informe_historico_fc_dni, dni))

@app.get("/dni/{dni}/extrajudicial", tags=["Consultas por DNI"])
async def deuda_extrajudicial(dni: str, _: str = Depends(verificar_api_key)):
    """Consulta deuda extrajudicial por DNI."""
    check_sesion()
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, partial(scraper.deuda_extrajudicial_dni, dni))

# ---------------------------------------------------------------------------
# CRÉDITOS
# ---------------------------------------------------------------------------

@app.get("/creditos/saldo", tags=["Créditos"])
async def saldo_cuotas(sucursal: str, credito: str, _: str = Depends(verificar_api_key)):
    """Saldo por cuotas de un crédito. Parámetros: sucursal, credito"""
    check_sesion()
    check_sucursal(sucursal)
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, partial(scraper.saldo_por_cuotas, sucursal, credito))

@app.get("/clientes/buscar/apellido", tags=["Clientes"])
async def buscar_apellido(sucursal: str, apellido: str, _: str = Depends(verificar_api_key)):
    """Busca clientes por apellido. Parámetros: sucursal, apellido"""
    check_sesion()
    check_sucursal(sucursal)
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, partial(scraper.buscar_por_apellido, sucursal, apellido))

@app.get("/clientes/buscar/solicitud", tags=["Clientes"])
async def buscar_solicitud(sucursal: str, solicitud: str, _: str = Depends(verificar_api_key)):
    """Busca cliente por número de solicitud. Parámetros: sucursal, solicitud"""
    check_sesion()
    check_sucursal(sucursal)
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, partial(scraper.buscar_por_solicitud, sucursal, solicitud))

@app.get("/clientes/buscar/credito", tags=["Clientes"])
async def buscar_credito(sucursal: str, credito: str, _: str = Depends(verificar_api_key)):
    """Busca cliente por número de crédito. Parámetros: sucursal, credito"""
    check_sesion()
    check_sucursal(sucursal)
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, partial(scraper.buscar_por_credito, sucursal, credito))

# ---------------------------------------------------------------------------
# ESTADÍSTICAS
# ---------------------------------------------------------------------------

@app.get("/estadisticas/ventas-cobranzas/mes", tags=["Estadísticas"])
async def ventas_cobranzas_mes(mes: str, anio: str, _: str = Depends(verificar_api_key)):
    """Ventas y cobranzas de un mes. Parámetros: mes (1-12), anio (ej: 2026)"""
    check_sesion()
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, partial(scraper.ventas_cobranzas_mes, mes, anio))

@app.get("/estadisticas/ventas-cobranzas/dia", tags=["Estadísticas"])
async def ventas_cobranzas_dia(fecha: str, fecha_hasta: str = "", _: str = Depends(verificar_api_key)):
    """Ventas y cobros por día o rango. Parámetros: fecha (DD/MM/YYYY), fecha_hasta (opcional)"""
    check_sesion()
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, partial(scraper.ventas_cobranzas_dia, fecha, fecha_hasta))

@app.get("/estadisticas/planilla-diaria", tags=["Estadísticas"])
async def planilla_diaria(_: str = Depends(verificar_api_key)):
    """Planilla diaria de ventas y cobranzas."""
    check_sesion()
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, scraper.planilla_diaria)

# ---------------------------------------------------------------------------
# MOROSIDAD
# ---------------------------------------------------------------------------

@app.get("/morosidad/morosos", tags=["Morosidad"])
async def morosos(
    sucursal: str,
    dias_desde: str = "",
    dias_hasta: str = "",
    monto_minimo: str = "1000",
    _: str = Depends(verificar_api_key)
):
    """Listado de morosos por rango de días y monto mínimo."""
    check_sesion()
    check_sucursal(sucursal)
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, partial(scraper.listado_morosos, sucursal, dias_desde, dias_hasta, monto_minimo))

@app.get("/morosidad/promesas-pago", tags=["Morosidad"])
async def promesas_pago(sucursal: str, fecha: str, _: str = Depends(verificar_api_key)):
    """Promesas de pago por fecha (DD/MM/YYYY)."""
    check_sesion()
    check_sucursal(sucursal)
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, partial(scraper.promesas_de_pago, sucursal, fecha))

# ---------------------------------------------------------------------------
# TELEMARKETING
# ---------------------------------------------------------------------------

@app.get("/telemarketing/sin-credito", tags=["Telemarketing"])
async def buenos_sin_credito(
    sucursal: str,
    max_atraso: str = "60",
    dias_desde_mov: str = "365",
    dias_hasta_mov: str = "730",
    _: str = Depends(verificar_api_key)
):
    """Buenos clientes sin crédito activo."""
    check_sesion()
    check_sucursal(sucursal)
    return scraper.buenos_clientes_sin_credito(sucursal, max_atraso, dias_desde_mov, dias_hasta_mov)

@app.get("/telemarketing/con-credito", tags=["Telemarketing"])
async def buenos_con_credito(
    sucursal: str,
    max_atraso: str = "60",
    max_paralelos: str = "2",
    _: str = Depends(verificar_api_key)
):
    """Buenos clientes con crédito activo (candidatos a paralelos)."""
    check_sesion()
    check_sucursal(sucursal)
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, partial(scraper.buenos_clientes_con_credito, sucursal, max_atraso, max_paralelos))

# ---------------------------------------------------------------------------
# HEALTH CHECK — Railway lo usa para verificar que la app está viva
# ---------------------------------------------------------------------------

@app.get("/", tags=["Sistema"])
async def health():
    return {"estado": "ok", "sistema": "CREDISOLD API"}
