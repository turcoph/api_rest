# CREDISOLD API

API REST construida con FastAPI que expone las funciones de CREDISOLD.
Puede ser consumida por cualquier frontend o IA (Claude, GPT, Gemini, etc).

## Estructura del proyecto

```
credisold_api/
├── main.py          ← API REST (endpoints)
├── scraper.py       ← Lógica de scraping contra CREDISOLD
├── requirements.txt ← Dependencias Python
├── Procfile         ← Configuración de deploy en Railway
├── .env             ← Variables de entorno (no subir a git)
├── .env.example     ← Plantilla del .env
└── .gitignore       ← Protege el .env y archivos temporales
```

## Instalación local

```bash
# 1. Crear entorno virtual
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Mac/Linux

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Crear archivo .env
copy .env.example .env
# Completá APP_URL, APP_USER, APP_PASSWORD y API_KEY

# 4. Correr la API localmente
uvicorn main:app --reload
```

La API queda disponible en `http://localhost:8000`.
La documentación automática en `http://localhost:8000/docs`.

## Generar una API Key segura

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Copiá el resultado en el `.env` como valor de `API_KEY`.

## Deploy en Railway

1. Subí el proyecto a GitHub (sin el `.env`).
2. Entrá a [railway.app](https://railway.app) y creá un nuevo proyecto desde tu repo.
3. En **Variables**, agregá las mismas variables del `.env`:
   - `APP_URL`
   - `APP_USER`
   - `APP_PASSWORD`
   - `API_KEY`
4. Railway detecta el `Procfile` y despliega automáticamente.
5. Te da una URL pública del tipo `https://credisold-api.up.railway.app`.

## Seguridad

Todos los endpoints requieren el header `X-API-Key` con la clave configurada en `.env`.

Ejemplo de llamada:
```bash
curl -H "X-API-Key: tu_api_key" https://tu-url.railway.app/sesion/estado
```

## Endpoints disponibles

### Sesión
| Método | Endpoint | Descripción |
|--------|----------|-------------|
| POST | `/sesion/login` | Inicia sesión en CREDISOLD |
| GET | `/sesion/estado` | Verifica si hay sesión activa |

### Consultas por DNI
| Método | Endpoint | Descripción |
|--------|----------|-------------|
| GET | `/dni/{dni}/historico` | Historial completo de créditos |
| GET | `/dni/{dni}/historico-fc` | Historial de Financiación Comercial |
| GET | `/dni/{dni}/extrajudicial` | Deuda extrajudicial |

### Clientes
| Método | Endpoint | Descripción |
|--------|----------|-------------|
| GET | `/clientes/buscar/apellido` | Búsqueda por apellido |
| GET | `/clientes/buscar/solicitud` | Búsqueda por solicitud |
| GET | `/clientes/buscar/credito` | Búsqueda por crédito |

### Créditos
| Método | Endpoint | Descripción |
|--------|----------|-------------|
| GET | `/creditos/saldo` | Saldo por cuotas |

### Estadísticas
| Método | Endpoint | Descripción |
|--------|----------|-------------|
| GET | `/estadisticas/ventas-cobranzas/mes` | Ventas y cobranzas por mes |
| GET | `/estadisticas/ventas-cobranzas/dia` | Ventas y cobros por día o rango |
| GET | `/estadisticas/planilla-diaria` | Planilla diaria |

### Morosidad
| Método | Endpoint | Descripción |
|--------|----------|-------------|
| GET | `/morosidad/morosos` | Listado de morosos |
| GET | `/morosidad/promesas-pago` | Promesas de pago |

### Telemarketing
| Método | Endpoint | Descripción |
|--------|----------|-------------|
| GET | `/telemarketing/sin-credito` | Buenos clientes sin crédito activo |
| GET | `/telemarketing/con-credito` | Buenos clientes con crédito activo |

## Documentación interactiva

Una vez desplegada, FastAPI genera documentación automática en:
- `https://tu-url.railway.app/docs` → Swagger UI (podés probar los endpoints desde el navegador)
- `https://tu-url.railway.app/redoc` → ReDoc
