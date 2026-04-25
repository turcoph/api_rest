# CREDISOLD API

API REST construida con FastAPI que expone las funciones de CREDISOLD.
Puede ser consumida por cualquier frontend o IA (Claude, GPT, DeepSeek, etc).

## Estructura del proyecto

```
credisold_api/
├── main.py          ← API REST (endpoints FastAPI)
├── scraper.py       ← Lógica de scraping contra CREDISOLD
├── frontend.py      ← Interfaz web para empleados (Streamlit)
├── requirements.txt ← Dependencias Python
├── Procfile         ← Configuración de deploy en Railway
├── .env             ← Variables de entorno (no subir a git)
├── .env.example     ← Plantilla del .env
├── .streamlit/
│   └── secrets.toml ← API Key para el frontend (no subir a git)
└── .gitignore       ← Protege credenciales y archivos temporales
```

## Instalación local

```bash
# 1. Crear entorno virtual
python -m venv venv
venv\Scripts\activate        # Windows

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Crear archivo .env
copy .env.example .env
# Completá APP_URL, APP_USER, APP_PASSWORD y API_KEY

# 4. Crear archivo de secrets para Streamlit
mkdir .streamlit
# Crear .streamlit/secrets.toml con:
# API_KEY = "la_misma_api_key_del_.env"
```

## Correr localmente

Necesitás **dos terminales** abiertas al mismo tiempo:

**Terminal 1 — API REST:**
```bash
venv\Scripts\activate
uvicorn main:app --reload
```

**Terminal 2 — Frontend:**
```bash
venv\Scripts\activate
streamlit run frontend.py
```

- API disponible en: `http://localhost:8000`
- Documentación interactiva: `http://localhost:8000/docs`
- Frontend disponible en: `http://localhost:8501`

## Credenciales y seguridad

Las credenciales viven únicamente en `.env` y `.streamlit/secrets.toml`, protegidos por `.gitignore`.

```env
APP_URL=http://credisold.com.ar
APP_USER=Jorge Perez Herrera
APP_PASSWORD=tu_contraseña
API_KEY=clave_larga_y_aleatoria
```

Para generar una API Key segura:
```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

## Notas técnicas importantes

**Encoding ISO-8859-1:** CREDISOLD es una app legacy (Harbour 3.2) que usa Latin-1. El scraper fuerza esta codificación en todos los requests y responses.

**Tokens de sesión A y B:** CREDISOLD autentica cada request con dos tokens que genera al hacer login y los inyecta en las URLs como parámetros `A` y `B`. El scraper los captura automáticamente de la página principal después del login.

**La Ñ como separador:** CREDISOLD usa el carácter `Ñ` (`%D1` en ISO-8859-1) como terminador de sus tokens de sesión. Se reemplaza explícitamente a `%D1` antes de armar las URLs para evitar corrupción de caracteres.

**Async + requests:** FastAPI es asíncrono pero `requests` es síncrono. Todas las llamadas al scraper corren en un thread separado via `loop.run_in_executor()` para no bloquear la API.

## Deploy en Railway

1. Subí el proyecto a GitHub (sin `.env` ni `.streamlit/secrets.toml`).
2. Entrá a [railway.app](https://railway.app) y creá un nuevo proyecto desde tu repo.
3. En **Variables**, agregá:
   - `APP_URL`
   - `APP_USER`
   - `APP_PASSWORD`
   - `API_KEY`
4. Railway detecta el `Procfile` y despliega automáticamente.
5. URL pública del tipo: `https://credisold-api.up.railway.app`

## Endpoints disponibles

Todos requieren el header `X-API-Key`.

### Sesión
| Método | Endpoint | Descripción |
|--------|----------|-------------|
| POST | `/sesion/login` | Inicia sesión en CREDISOLD |
| GET | `/sesion/estado` | Verifica si hay sesión activa |

### Consultas por DNI
| Método | Endpoint | Descripción |
|--------|----------|-------------|
| GET | `/dni/{dni}/historico` | Historial completo de créditos |
| GET | `/dni/{dni}/historico-fc` | Historial Financiación Comercial |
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

## Sucursales disponibles

`16` · `17` · `18`

## Frontend — Secciones disponibles

- **Consulta por DNI** — histórico, FC y extrajudicial
- **Búsqueda de clientes** — por apellido, solicitud o crédito
- **Estadísticas** — ventas/cobranzas por mes, día y planilla diaria
- **Morosidad** — listado de morosos con links de WhatsApp pre-armados por cliente
