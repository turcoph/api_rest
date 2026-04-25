"""
Frontend CREDISOLD — Streamlit
"""

import streamlit as st
import requests
import pandas as pd
import urllib.parse
import re
from datetime import datetime

# ---------------------------------------------------------------------------
# CONFIGURACIÓN
# ---------------------------------------------------------------------------
st.set_page_config(page_title="CREDISOLD", page_icon="💳", layout="wide")

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600&family=IBM+Plex+Sans:wght@300;400;600&display=swap');
    html, body, [class*="css"] { font-family: 'IBM Plex Sans', sans-serif; }
    [data-testid="stSidebar"] { background-color: #0f1117; border-right: 2px solid #00e5a0; }
    [data-testid="stSidebar"] * { color: #ffffff !important; }
    h1, h2, h3 { font-family: 'IBM Plex Mono', monospace !important; color: #00e5a0 !important; }
    .stButton > button { background-color: #00e5a0; color: #0f1117; font-weight: 600; border: none; border-radius: 4px; }
    .stButton > button:hover { background-color: #00c484; }
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# CONFIGURACIÓN API
# ---------------------------------------------------------------------------
API_URL = "http://localhost:8000"
API_KEY = st.secrets.get("API_KEY", "") if hasattr(st, "secrets") else ""
HEADERS = {"X-API-Key": API_KEY}
SUCURSALES = ["16", "17", "18"]
MESES = {
    "Enero": "1", "Febrero": "2", "Marzo": "3", "Abril": "4",
    "Mayo": "5", "Junio": "6", "Julio": "7", "Agosto": "8",
    "Septiembre": "9", "Octubre": "10", "Noviembre": "11", "Diciembre": "12"
}

# ---------------------------------------------------------------------------
# HELPERS — API
# ---------------------------------------------------------------------------
def api_get(endpoint, params=None):
    try:
        r = requests.get(f"{API_URL}{endpoint}", headers=HEADERS, params=params, timeout=30)
        if r.status_code == 200:
            return r.json(), None
        return None, f"Error {r.status_code}: {r.json().get('detail', 'Error desconocido')}"
    except requests.ConnectionError:
        return None, "❌ No se puede conectar a la API. ¿Está corriendo en localhost:8000?"
    except Exception as e:
        return None, f"Error: {str(e)}"

def api_post(endpoint, body):
    try:
        r = requests.post(f"{API_URL}{endpoint}", headers=HEADERS, json=body, timeout=30)
        if r.status_code == 200:
            return r.json(), None
        return None, f"Error {r.status_code}: {r.json().get('detail', 'Error desconocido')}"
    except requests.ConnectionError:
        return None, "❌ No se puede conectar a la API. ¿Está corriendo en localhost:8000?"
    except Exception as e:
        return None, f"Error: {str(e)}"

def mostrar_tablas(data):
    tablas = data.get("tablas", [])
    if not tablas:
        st.info("Sin datos.")
        st.text(data.get("texto", ""))
        return
    for tabla in tablas:
        filas = tabla.get("filas", [])
        if not filas:
            continue
        enc = tabla.get("encabezados", [])
        if isinstance(filas[0], dict):
            df = pd.DataFrame(filas)
        else:
            df = pd.DataFrame(filas, columns=enc if enc else None)
        st.dataframe(df, use_container_width=True)

def verificar_sesion():
    data, err = api_get("/sesion/estado")
    if err:
        return False
    return data.get("activa", False)

# ---------------------------------------------------------------------------
# HELPERS — WHATSAPP
# ---------------------------------------------------------------------------
def limpiar_telefono(tel: str) -> str:
    """
    Convierte teléfono argentino a formato internacional wa.me.
    "0260-4571177" → "5492604571177"
    """
    if not tel or str(tel).strip() in ["", "0", "nan"]:
        return ""
    digits = re.sub(r"\D", "", str(tel))
    if digits.startswith("0"):
        digits = digits[1:]
    if len(digits) >= 9:
        return f"549{digits}"
    return ""

def generar_link_whatsapp(telefono: str, nombre: str, dias: str, extra: str = "") -> str:
    numero = limpiar_telefono(telefono)
    if not numero:
        return ""
    nombre_limpio = nombre.strip().title()
    mensaje = (
        f"Hola {nombre_limpio}, le contactamos de CREDISOLD. "
        f"Registra un atraso de {dias} días en el pago de su crédito. "
        f"Por favor comuníquese con nosotros para regularizar su situación."
    )
    if extra:
        mensaje += f" {extra}"
    return f"https://wa.me/{numero}?text={urllib.parse.quote(mensaje)}"

def mostrar_morosos_con_whatsapp(data: dict, mensaje_extra: str = ""):
    tablas = data.get("tablas", [])
    if not tablas:
        st.info("Sin datos.")
        st.text(data.get("texto", ""))
        return

    for tabla in tablas:
        filas = tabla.get("filas", [])
        enc = tabla.get("encabezados", [])
        if not filas:
            continue

        if isinstance(filas[0], dict):
            df = pd.DataFrame(filas)
        else:
            df = pd.DataFrame(filas, columns=enc if enc else None)

        # Filtrar solo filas con 18 columnas (filas de datos reales)
        df_datos = df[df.apply(lambda r: len(r) == 18, axis=1)].copy()
        df_datos = df_datos[df_datos[0].apply(lambda x: str(x).strip().isdigit())]

        st.markdown(f"**{len(df_datos)} clientes encontrados**")
        st.divider()

        if df_datos.empty:
            st.info("Sin datos de clientes.")
            continue

        # Índices fijos según estructura de CREDISOLD:
        # 0=Suc, 1=Sol, 2=Cto, 3=Nombre, 4=DNI, 5=TE.Part,
        # 6=TE.Móvil, 7=TE.Labo, 8=Otorgado, 9=C.Pag, 10=C.Res,
        # 11=Ult.Pago, 12=Días Atr, 13=Ult.Nov, 14=Ult.Pro, 15=P, 16=A, 17=N
        for idx, (_, fila) in enumerate(df_datos.iterrows()):
            nombre = str(fila[3]).strip()
            part   = str(fila[5]).strip()
            movil  = str(fila[6]).strip()
            dias   = str(fila[12]).strip()
            tel    = movil if limpiar_telefono(movil) else part

            mensaje = (
                f"Hola {nombre.title()}, le contactamos de CREDISOLD. "
                f"Registra un atraso de {dias} días en el pago de su crédito. "
                f"Por favor comuníquese con nosotros para regularizar su situación."
            )
            if mensaje_extra:
                mensaje += f" {mensaje_extra}"

            dni_cliente = str(fila[4]).strip()
            c0, c1, c2, c3, c4, c5, c6 = st.columns([0.5, 3, 2, 2, 1, 2, 2])
            with c0:
                st.markdown(f"**{idx+1}**")
            with c1:
                st.markdown(f"**{nombre}**")
            with c2:
                st.markdown(f"🪪 `{dni_cliente}`")
            with c3:
                st.markdown(f"📱 `{tel}`")
            with c4:
                if dias:
                    st.markdown(f"⏰ **{dias}d**")
            with c5:
                link = generar_link_whatsapp(tel, nombre, dias, mensaje_extra)
                if link:
                    st.markdown(f"[💬 WhatsApp]({link})", unsafe_allow_html=True)
                else:
                    st.caption("Sin teléfono")
            with c6:
                if st.button("📋 Ver mensaje", key=f"copy_{idx}"):
                    st.session_state[f"show_{idx}"] = not st.session_state.get(f"show_{idx}", False)

            if st.session_state.get(f"show_{idx}"):
                st.code(mensaje, language=None)

            st.divider()

# ---------------------------------------------------------------------------
# SIDEBAR — Login y navegación
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("## 💳 CREDISOLD")
    st.markdown("*Sistema de Consultas*")
    st.divider()

    st.markdown("### 🔐 Sesión")
    sesion_activa = verificar_sesion()

    if not sesion_activa:
        with st.form("form_login"):
            usuario = st.text_input("Usuario")
            password = st.text_input("Contraseña", type="password")
            login_btn = st.form_submit_button("Ingresar", use_container_width=True)

        if login_btn:
            if usuario and password:
                data, err = api_post("/sesion/login", {"usuario": usuario, "password": password})
                if data:
                    st.session_state.usuario = usuario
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
    st.markdown("### 📋 Menú")
    seccion = st.radio("Navegación", [
        "🔍 Consulta por DNI",
        "👥 Búsqueda de Clientes",
        "📊 Estadísticas",
        "⚠️ Morosidad"
    ], label_visibility="collapsed")

# ---------------------------------------------------------------------------
# GUARD — sin sesión
# ---------------------------------------------------------------------------
if not sesion_activa:
    st.markdown("# 💳 CREDISOLD")
    st.info("👈 Ingresá con tu usuario y contraseña para comenzar.")
    st.stop()

# ---------------------------------------------------------------------------
# SECCIÓN: CONSULTA POR DNI
# ---------------------------------------------------------------------------
if seccion == "🔍 Consulta por DNI":
    st.markdown("# Consulta por DNI")
    st.divider()

    col1, col2 = st.columns([2, 1])
    with col1:
        dni = st.text_input("DNI", placeholder="Ej: 20123456", max_chars=8)
    with col2:
        tipo = st.selectbox("Tipo", ["Histórico completo", "Histórico FC", "Deuda extrajudicial"])

    if st.button("🔍 Consultar", disabled=not dni):
        with st.spinner("Consultando..."):
            if tipo == "Histórico completo":
                data, err = api_get(f"/dni/{dni}/historico")
            elif tipo == "Histórico FC":
                data, err = api_get(f"/dni/{dni}/historico-fc")
            else:
                data, err = api_get(f"/dni/{dni}/extrajudicial")
        if err:
            st.error(err)
        else:
            st.success(f"DNI: **{dni}**")
            mostrar_tablas(data)

# ---------------------------------------------------------------------------
# SECCIÓN: BÚSQUEDA DE CLIENTES
# ---------------------------------------------------------------------------
elif seccion == "👥 Búsqueda de Clientes":
    st.markdown("# Búsqueda de Clientes")
    st.divider()

    col1, col2 = st.columns([1, 2])
    with col1:
        sucursal = st.selectbox("Sucursal", SUCURSALES)
    with col2:
        criterio = st.selectbox("Buscar por", ["Apellido", "Número de solicitud", "Número de crédito"])

    if criterio == "Apellido":
        valor = st.text_input("Apellido", placeholder="Ej: García Juan")
    elif criterio == "Número de solicitud":
        valor = st.text_input("Solicitud", placeholder="Ej: 12345")
    else:
        valor = st.text_input("Crédito", placeholder="Ej: 98765")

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
            st.success(f"**{valor}** — Sucursal {sucursal}")
            mostrar_tablas(data)

# ---------------------------------------------------------------------------
# SECCIÓN: ESTADÍSTICAS
# ---------------------------------------------------------------------------
elif seccion == "📊 Estadísticas":
    st.markdown("# Estadísticas")
    st.divider()

    tab1, tab2, tab3 = st.tabs(["📅 Por Mes", "📆 Por Día", "📋 Planilla Diaria"])

    with tab1:
        st.markdown("#### Ventas y Cobranzas por Mes")
        col1, col2 = st.columns(2)
        with col1:
            mes_nombre = st.selectbox("Mes", list(MESES.keys()), index=datetime.now().month - 1)
        with col2:
            anio = st.selectbox("Año", list(range(2024, datetime.now().year + 1))[::-1])
        if st.button("📊 Ver"):
            with st.spinner("Cargando..."):
                data, err = api_get("/estadisticas/ventas-cobranzas/mes", {"mes": MESES[mes_nombre], "anio": str(anio)})
            if err:
                st.error(err)
            else:
                st.success(f"**{mes_nombre} {anio}**")
                mostrar_tablas(data)

    with tab2:
        st.markdown("#### Ventas y Cobros por Día")
        col1, col2 = st.columns(2)
        with col1:
            fecha_desde = st.date_input("Desde", datetime.now())
        with col2:
            fecha_hasta = st.date_input("Hasta (opcional)", value=None)
        if st.button("📆 Ver"):
            fecha_str = fecha_desde.strftime("%d/%m/%Y")
            hasta_str = fecha_hasta.strftime("%d/%m/%Y") if fecha_hasta else ""
            with st.spinner("Cargando..."):
                data, err = api_get("/estadisticas/ventas-cobranzas/dia", {"fecha": fecha_str, "fecha_hasta": hasta_str})
            if err:
                st.error(err)
            else:
                st.success(f"**{fecha_str}**" + (f" → **{hasta_str}**" if hasta_str else ""))
                mostrar_tablas(data)

    with tab3:
        st.markdown("#### Planilla Diaria")
        if st.button("📋 Ver planilla de hoy"):
            with st.spinner("Cargando..."):
                data, err = api_get("/estadisticas/planilla-diaria")
            if err:
                st.error(err)
            else:
                mostrar_tablas(data)

# ---------------------------------------------------------------------------
# SECCIÓN: MOROSIDAD
# ---------------------------------------------------------------------------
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

        st.markdown("#### ✏️ Texto adicional para el mensaje")
        mensaje_extra = st.text_area(
            "Texto adicional",
            placeholder="Ej: Nuestro horario es lunes a viernes de 9 a 18hs.",
            max_chars=200,
            height=80,
            label_visibility="collapsed"
        )

        if st.button("⚠️ Generar listado"):
            with st.spinner("Generando..."):
                data, err = api_get("/morosidad/morosos", {
                    "sucursal": suc_moro,
                    "dias_desde": dias_desde,
                    "dias_hasta": dias_hasta,
                    "monto_minimo": monto_min
                })
            if err:
                st.error(err)
            else:
                st.session_state["morosos_data"] = data
                st.session_state["morosos_label"] = f"Sucursal {suc_moro} | {dias_desde} a {dias_hasta} días | Mínimo ${monto_min}"
                st.session_state["morosos_mensaje_extra"] = mensaje_extra

        # Mostrar resultados guardados (persisten al clickear botones)
        if st.session_state.get("morosos_data"):
            st.warning(st.session_state["morosos_label"])
            mostrar_morosos_con_whatsapp(
                st.session_state["morosos_data"],
                st.session_state.get("morosos_mensaje_extra", "")
            )

    with tab2:
        st.markdown("#### Promesas de Pago")
        col1, col2 = st.columns(2)
        with col1:
            suc_prom = st.selectbox("Sucursal", SUCURSALES, key="suc_prom")
        with col2:
            fecha_prom = st.date_input("Fecha prometida", datetime.now())
        if st.button("🤝 Ver promesas"):
            fecha_str = fecha_prom.strftime("%d/%m/%Y")
            with st.spinner("Cargando..."):
                data, err = api_get("/morosidad/promesas-pago", {"sucursal": suc_prom, "fecha": fecha_str})
            if err:
                st.error(err)
            else:
                st.success(f"**{fecha_str}** — Sucursal {suc_prom}")
                mostrar_tablas(data)
