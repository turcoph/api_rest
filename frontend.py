"""
Frontend CREDISOLD — Streamlit
--------------------------------
Interfaz web para empleados que consume la API REST de CREDISOLD.
Secciones: Consulta por DNI, Búsqueda de Clientes, Estadísticas, Morosidad
"""

import streamlit as st
import requests
import pandas as pd
from datetime import datetime
import urllib.parse
import re

# ---------------------------------------------------------------------------
# CONFIGURACIÓN
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="CREDISOLD",
    page_icon="💳",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Estilos personalizados
st.markdown("""
<style>
    /* Fondo y tipografía general */
    @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600&family=IBM+Plex+Sans:wght@300;400;600&display=swap');

    html, body, [class*="css"] {
        font-family: 'IBM Plex Sans', sans-serif;
    }

    /* Sidebar */
    [data-testid="stSidebar"] {
        background-color: #0f1117;
        border-right: 2px solid #00e5a0;
    }
    [data-testid="stSidebar"] * {
        color: #ffffff !important;
    }

    /* Títulos */
    h1, h2, h3 {
        font-family: 'IBM Plex Mono', monospace !important;
        color: #00e5a0 !important;
    }

    /* Botones */
    .stButton > button {
        background-color: #00e5a0;
        color: #0f1117;
        font-family: 'IBM Plex Mono', monospace;
        font-weight: 600;
        border: none;
        border-radius: 4px;
        padding: 0.5rem 1.5rem;
        transition: all 0.2s;
    }
    .stButton > button:hover {
        background-color: #00c484;
        transform: translateY(-1px);
    }

    /* Inputs */
    .stTextInput > div > div > input,
    .stSelectbox > div > div {
        border: 1px solid #00e5a0;
        border-radius: 4px;
        font-family: 'IBM Plex Mono', monospace;
    }

    /* Métricas */
    [data-testid="stMetric"] {
        background-color: #1a1d2e;
        border: 1px solid #00e5a0;
        border-radius: 8px;
        padding: 1rem;
    }

    /* Tablas */
    .dataframe {
        font-family: 'IBM Plex Mono', monospace !important;
        font-size: 0.85rem !important;
    }

    /* Alertas */
    .stAlert {
        border-radius: 4px;
        font-family: 'IBM Plex Mono', monospace;
    }

    /* Divider */
    hr {
        border-color: #00e5a0;
        opacity: 0.3;
    }
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# CONFIGURACIÓN DE LA API
# ---------------------------------------------------------------------------
API_URL = "http://localhost:8000"  # Cambiar por URL de Railway en producción
API_KEY = st.secrets.get("API_KEY", "") if hasattr(st, "secrets") else ""

HEADERS = {"X-API-Key": API_KEY}
SUCURSALES = ["16", "17", "18"]
MESES = {
    "Enero": "1", "Febrero": "2", "Marzo": "3", "Abril": "4",
    "Mayo": "5", "Junio": "6", "Julio": "7", "Agosto": "8",
    "Septiembre": "9", "Octubre": "10", "Noviembre": "11", "Diciembre": "12"
}

# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------
def api_get(endpoint: str, params: dict = None):
    try:
        r = requests.get(f"{API_URL}{endpoint}", headers=HEADERS, params=params, timeout=30)
        if r.status_code == 200:
            return r.json(), None
        return None, f"Error {r.status_code}: {r.json().get('detail', 'Error desconocido')}"
    except requests.ConnectionError:
        return None, "❌ No se puede conectar a la API. ¿Está corriendo en localhost:8000?"
    except Exception as e:
        return None, f"Error inesperado: {str(e)}"

def api_post(endpoint: str, body: dict):
    try:
        r = requests.post(f"{API_URL}{endpoint}", headers=HEADERS, json=body, timeout=30)
        if r.status_code == 200:
            return r.json(), None
        return None, f"Error {r.status_code}: {r.json().get('detail', 'Error desconocido')}"
    except requests.ConnectionError:
        return None, "❌ No se puede conectar a la API. ¿Está corriendo en localhost:8000?"
    except Exception as e:
        return None, f"Error inesperado: {str(e)}"

def mostrar_tablas(data: dict):
    """Muestra las tablas del resultado de la API."""
    tablas = data.get("tablas", [])
    if not tablas:
        st.info("La consulta no devolvió tablas. Respuesta del sistema:")
        st.text(data.get("texto", "Sin datos"))
        return

    for i, tabla in enumerate(tablas):
        filas = tabla.get("filas", [])
        if not filas:
            continue
        # Si las filas son dicts, las convertimos directo a DataFrame
        if isinstance(filas[0], dict):
            df = pd.DataFrame(filas)
        else:
            # Si son listas, usamos los encabezados
            enc = tabla.get("encabezados", [])
            df = pd.DataFrame(filas, columns=enc if enc else None)

        st.dataframe(df, use_container_width=True)

def verificar_sesion():
    data, err = api_get("/sesion/estado")
    if err:
        return False, err
    return data.get("activa", False), None

def iniciar_sesion_automatica():
    """Intenta iniciar sesión con las credenciales guardadas en session_state."""
    if st.session_state.get("usuario") and st.session_state.get("password"):
        data, err = api_post("/sesion/login", {
            "usuario": st.session_state.usuario,
            "password": st.session_state.password
        })
        return data is not None, err
    return False, "Sin credenciales guardadas"

# ---------------------------------------------------------------------------
# SIDEBAR — Login y navegación
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("## 💳 CREDISOLD")
    st.markdown("*Sistema de Consultas Web*")
    st.divider()

    # Login
    st.markdown("### 🔐 Sesión")
    sesion_activa, _ = verificar_sesion()

    if not sesion_activa:
        with st.form("form_login"):
            usuario = st.text_input("Usuario", placeholder="Tu usuario CREDISOLD")
            password = st.text_input("Contraseña", type="password")
            login_btn = st.form_submit_button("Ingresar", use_container_width=True)

        if login_btn:
            if usuario and password:
                data, err = api_post("/sesion/login", {"usuario": usuario, "password": password})
                if data:
                    st.session_state.usuario = usuario
                    st.session_state.password = password
                    st.success("✅ Sesión iniciada")
                    st.rerun()
                else:
                    st.error(err)
            else:
                st.warning("Completá usuario y contraseña")
    else:
        st.success("✅ Sesión activa")
        if st.button("Cerrar sesión", use_container_width=True):
            st.session_state.clear()
            st.rerun()

    st.divider()

    # Navegación
    st.markdown("### 📋 Menú")
    seccion = st.radio(
        "",
        ["🔍 Consulta por DNI", "👥 Búsqueda de Clientes", "📊 Estadísticas", "⚠️ Morosidad"],
        label_visibility="collapsed"
    )

    st.divider()
    st.markdown(f"<small>API: `{API_URL}`</small>", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# CONTENIDO PRINCIPAL
# ---------------------------------------------------------------------------
if not sesion_activa:
    st.markdown("# 💳 CREDISOLD")
    st.markdown("### Sistema de Consultas Web")
    st.info("👈 Ingresá con tu usuario y contraseña para comenzar.")
    st.stop()

# ============================================================
# SECCIÓN: CONSULTA POR DNI
# ============================================================
if seccion == "🔍 Consulta por DNI":
    st.markdown("# Consulta por DNI")
    st.markdown("Ingresá el DNI del cliente para ver su información completa.")
    st.divider()

    col1, col2 = st.columns([2, 1])
    with col1:
        dni = st.text_input("DNI", placeholder="Ej: 20123456", max_chars=8)
    with col2:
        tipo = st.selectbox("Tipo de informe", [
            "Histórico completo",
            "Histórico FC",
            "Deuda extrajudicial"
        ])

    if st.button("🔍 Consultar", disabled=not dni):
        with st.spinner("Consultando CREDISOLD..."):
            if tipo == "Histórico completo":
                data, err = api_get(f"/dni/{dni}/historico")
            elif tipo == "Histórico FC":
                data, err = api_get(f"/dni/{dni}/historico-fc")
            else:
                data, err = api_get(f"/dni/{dni}/extrajudicial")

        if err:
            st.error(err)
        else:
            st.success(f"Resultado para DNI: **{dni}**")
            mostrar_tablas(data)

# ============================================================
# SECCIÓN: BÚSQUEDA DE CLIENTES
# ============================================================
elif seccion == "👥 Búsqueda de Clientes":
    st.markdown("# Búsqueda de Clientes")
    st.divider()

    col1, col2 = st.columns([1, 2])
    with col1:
        sucursal = st.selectbox("Sucursal", SUCURSALES)
    with col2:
        criterio = st.selectbox("Buscar por", ["Apellido", "Número de solicitud", "Número de crédito"])

    if criterio == "Apellido":
        valor = st.text_input("Apellido (y nombre opcional)", placeholder="Ej: García Juan")
    elif criterio == "Número de solicitud":
        valor = st.text_input("Número de solicitud", placeholder="Ej: 12345")
    else:
        valor = st.text_input("Número de crédito", placeholder="Ej: 98765")

    if st.button("🔍 Buscar", disabled=not valor):
        with st.spinner("Buscando..."):
            if criterio == "Apellido":
                data, err = api_get("/clientes/buscar/apellido", {"sucursal": sucursal, "apellido": valor})
            elif criterio == "Número de solicitud":
                data, err = api_get("/clientes/buscar/solicitud", {"sucursal": sucursal, "solicitud": valor})
            else:
                data, err = api_get("/clientes/buscar/credito", {"sucursal": sucursal, "credito": valor})

        if err:
            st.error(err)
        else:
            st.success(f"Resultados para **{valor}** — Sucursal {sucursal}")
            mostrar_tablas(data)

# ============================================================
# SECCIÓN: ESTADÍSTICAS
# ============================================================
elif seccion == "📊 Estadísticas":
    st.markdown("# Estadísticas")
    st.divider()

    tab1, tab2, tab3 = st.tabs(["📅 Por Mes", "📆 Por Día", "📋 Planilla Diaria"])

    with tab1:
        st.markdown("#### Ventas y Cobranzas por Mes")
        col1, col2 = st.columns(2)
        with col1:
            mes_nombre = st.selectbox("Mes", list(MESES.keys()),
                                       index=datetime.now().month - 1)
        with col2:
            anio = st.selectbox("Año", list(range(2024, datetime.now().year + 1))[::-1])

        if st.button("📊 Ver estadísticas del mes"):
            with st.spinner("Cargando..."):
                data, err = api_get("/estadisticas/ventas-cobranzas/mes", {
                    "mes": MESES[mes_nombre],
                    "anio": str(anio)
                })
            if err:
                st.error(err)
            else:
                st.success(f"**{mes_nombre} {anio}**")
                mostrar_tablas(data)

    with tab2:
        st.markdown("#### Ventas y Cobros por Día o Rango")
        col1, col2 = st.columns(2)
        with col1:
            fecha_desde = st.date_input("Fecha desde", datetime.now())
        with col2:
            fecha_hasta = st.date_input("Fecha hasta (opcional)", value=None)

        if st.button("📆 Ver estadísticas del día"):
            fecha_str = fecha_desde.strftime("%d/%m/%Y")
            hasta_str = fecha_hasta.strftime("%d/%m/%Y") if fecha_hasta else ""
            with st.spinner("Cargando..."):
                data, err = api_get("/estadisticas/ventas-cobranzas/dia", {
                    "fecha": fecha_str,
                    "fecha_hasta": hasta_str
                })
            if err:
                st.error(err)
            else:
                st.success(f"**{fecha_str}**" + (f" → **{hasta_str}**" if hasta_str else ""))
                mostrar_tablas(data)

    with tab3:
        st.markdown("#### Planilla Diaria de Ventas y Cobranzas")
        st.caption("Muestra el resumen del día actual.")
        if st.button("📋 Ver planilla de hoy"):
            with st.spinner("Cargando..."):
                data, err = api_get("/estadisticas/planilla-diaria")
            if err:
                st.error(err)
            else:
                mostrar_tablas(data)

# ============================================================
# HELPERS WHATSAPP
# ============================================================
def limpiar_telefono(tel: str) -> str:
    """
    Convierte un teléfono argentino al formato internacional para wa.me.
    Ejemplos:
      "0260-4571177"  → "5492604571177"
      "02604571177"   → "5492604571177"
      "4571177"       → "" (incompleto, no se puede armar)
    """
    if not tel:
        return ""
    # Quitar todo lo que no sea dígito
    digits = re.sub(r"\D", "", tel)
    # Quitar el 0 inicial del código de área
    if digits.startswith("0"):
        digits = digits[1:]
    # Argentina: código país 54 + 9 (para celulares)
    if len(digits) >= 9:
        return f"549{digits}"
    return ""

def generar_link_whatsapp(telefono: str, nombre: str, dias_atraso: str, mensaje_extra: str = "") -> str:
    """
    Genera un link wa.me con mensaje personalizado listo para enviar.
    """
    numero = limpiar_telefono(telefono)
    if not numero:
        return ""

    nombre_limpio = nombre.strip().title()
    mensaje = (
        f"Hola {nombre_limpio}, le contactamos de CREDISOLD. "
        f"Registra un atraso de {dias_atraso} días en el pago de su crédito. "
        f"Por favor comuníquese con nosotros para regularizar su situación."
    )
    if mensaje_extra:
        mensaje += f" {mensaje_extra}"

    texto_codificado = urllib.parse.quote(mensaje)
    return f"https://wa.me/{numero}?text={texto_codificado}"

def mostrar_morosos_con_whatsapp(data: dict, mensaje_extra: str = ""):
    """
    Muestra el listado de morosos con botones de WhatsApp por cliente.
    """
    tablas = data.get("tablas", [])
    if not tablas:
        st.info("La consulta no devolvió datos.")
        st.text(data.get("texto", ""))
        return

    for tabla in tablas:
        filas = tabla.get("filas", [])
        encabezados = tabla.get("encabezados", [])
        if not filas:
            continue

        # Convertir a DataFrame
        if isinstance(filas[0], dict):
            df = pd.DataFrame(filas)
        else:
            df = pd.DataFrame(filas, columns=encabezados if encabezados else None)

        # Métricas resumen
        st.markdown(f"**{len(df)} clientes encontrados**")
        col_m1, col_m2 = st.columns(2)
        with col_m1:
            # Buscar columna de días de atraso
            col_dias = next((c for c in df.columns if "dia" in c.lower() or "atr" in c.lower()), None)
            if col_dias:
                st.metric("Máx. días de atraso", df[col_dias].max())
        with col_m2:
            st.metric("Total clientes", len(df))

        st.divider()

        # Detectar columnas clave automáticamente
        col_nombre = next((c for c in df.columns if "apellido" in c.lower() or "nombre" in c.lower()), None)
        col_movil = next((c for c in df.columns if "móvil" in c.lower() or "movil" in c.lower() or "celu" in c.lower()), None)
        col_part = next((c for c in df.columns if "part" in c.lower()), None)
        col_dias_atr = next((c for c in df.columns if "atr" in c.lower() or "dias" in c.lower()), None)

        # Tabla con links de WhatsApp
        for _, fila in df.iterrows():
            nombre = str(fila.get(col_nombre, "Cliente")) if col_nombre else "Cliente"
            movil = str(fila.get(col_movil, "")) if col_movil else ""
            particular = str(fila.get(col_part, "")) if col_part else ""
            dias = str(fila.get(col_dias_atr, "")) if col_dias_atr else ""

            # Usar móvil primero, si no particular
            telefono = movil if movil and movil not in ["0", "", "nan"] else particular

            with st.container():
                c1, c2, c3, c4 = st.columns([3, 2, 1, 2])
                with c1:
                    st.markdown(f"**{nombre}**")
                with c2:
                    st.markdown(f"📱 `{telefono}`")
                with c3:
                    if dias:
                        st.markdown(f"⏰ **{dias}d**")
                with c4:
                    link = generar_link_whatsapp(telefono, nombre, dias, mensaje_extra)
                    if link:
                        st.markdown(f"[💬 Enviar WhatsApp]({link})", unsafe_allow_html=True)
                    else:
                        st.caption("Sin teléfono")
            st.divider()


# ============================================================
# SECCIÓN: MOROSIDAD
# ============================================================
elif seccion == "⚠️ Morosidad":
    st.markdown("# Morosidad")
    st.divider()

    tab1, tab2 = st.tabs(["📋 Listado de Morosos", "🤝 Promesas de Pago"])

    with tab1:
        st.markdown("#### Morosos por Rango de Días")
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            suc_moro = st.selectbox("Sucursal", SUCURSALES, key="suc_moro")
        with col2:
            dias_desde = st.text_input("Días desde", value="11", max_chars=5)
        with col3:
            dias_hasta = st.text_input("Días hasta", value="30", max_chars=5)
        with col4:
            monto_min = st.text_input("Monto mínimo $", value="1000", max_chars=7)

        # Mensaje personalizable
        st.markdown("#### ✏️ Mensaje de WhatsApp")
        st.caption("El mensaje ya incluye el nombre del cliente y días de atraso. Podés agregar texto adicional:")
        mensaje_extra = st.text_area(
            "Texto adicional (opcional)",
            placeholder="Ej: Nuestro horario de atención es de lunes a viernes de 9 a 18hs.",
            max_chars=200,
            height=80
        )

        if st.button("⚠️ Generar listado de morosos"):
            with st.spinner("Generando listado..."):
                data, err = api_get("/morosidad/morosos", {
                    "sucursal": suc_moro,
                    "dias_desde": dias_desde,
                    "dias_hasta": dias_hasta,
                    "monto_minimo": monto_min
                })
            if err:
                st.error(err)
            else:
                st.warning(f"Morosos — Sucursal {suc_moro} | {dias_desde} a {dias_hasta} días | Mínimo ${monto_min}")
                mostrar_morosos_con_whatsapp(data, mensaje_extra)

    with tab2:
        st.markdown("#### Promesas de Pago")
        col1, col2 = st.columns(2)
        with col1:
            suc_prom = st.selectbox("Sucursal", SUCURSALES, key="suc_prom")
        with col2:
            fecha_prom = st.date_input("Fecha prometida", datetime.now())

        if st.button("🤝 Ver promesas de pago"):
            fecha_str = fecha_prom.strftime("%d/%m/%Y")
            with st.spinner("Cargando..."):
                data, err = api_get("/morosidad/promesas-pago", {
                    "sucursal": suc_prom,
                    "fecha": fecha_str
                })
            if err:
                st.error(err)
            else:
                st.success(f"Promesas para el **{fecha_str}** — Sucursal {suc_prom}")
                mostrar_tablas(data)
