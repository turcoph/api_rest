"""
CreditosScraper — CREDISOLD
----------------------------
Scraper adaptado a la aplicación web CREDISOLD (credisold.com.ar).
Usa requests.Session para mantener la cookie de sesión entre llamadas.

ENDPOINTS REALES detectados del HTML:
  Login:           POST /scripts/ingreso.dll        campos: User, UserPassWord
  Historia DNI:    POST /scripts/historia.dll        campo: nDni
  Historia FC DNI: POST /scripts/historfc.dll        campo: nDni
  Extrajudicial:   POST /scripts/extrajud.dll        campo: nDni
  Saldo Cuotas:    POST /scripts/saldos.dll          campos: nSuc, nCto
  Buscar Apellido: POST /scripts/buscar.dll?APENOM   campos: nSuc, cApe
  Buscar Sol:      POST /scripts/buscar.dll?SUCSOL   campos: nSuc, nSol
  Buscar Crédito:  POST /scripts/buscar.dll?SUCCTO   campos: nSuc, nCto
  Ventas/Cob Mes:  POST /scripts/venycob.dll         campos: nMes, nAno
  Ventas/Cob Día:  POST /scripts/vencobd.dll         campos: nDia, nDia2 (opcional)
  Planilla Diaria: POST /scripts/brdiario.dll        (sin parámetros)
  Morosos:         POST /scripts/genmoro.dll         campos: nSuc2, nDiaD, nDiaH, nMonto
  Promesas Pago:   POST /scripts/genprom.dll         campos: nSuc, nDia
  Buenos Clientes: POST /scripts/genvent1.dll        campos: nSuc2, nDias, nDiasx, nDiasxx
  Buenos c/Cred:   POST /scripts/genvent2.dll        campos: nSuc2, nDias, nMaxParax
"""

import requests
import urllib.parse
from bs4 import BeautifulSoup
from typing import Optional


class CreditosScraper:
    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.sesion_activa = False
        self._param_a = ""   # Token A de sesión (usuario en Base64)
        self._param_b = ""   # Token B de sesión (password en Base64)

        # Headers que simulan un navegador real
        self.session.headers.update({
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            ),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "es-AR,es;q=0.9",
            "Accept-Charset": "ISO-8859-1,utf-8;q=0.7,*;q=0.3",
        })

    # -----------------------------------------------------------------------
    # HELPERS INTERNOS
    # -----------------------------------------------------------------------
    def _url(self, path: str) -> str:
        return f"{self.base_url}{path}"

    def _post(self, path: str, data: dict, params: str = "") -> Optional[BeautifulSoup]:
        """POST genérico. Retorna BeautifulSoup o None si falla."""
        if params:
            # Codificar la URL completa en ISO-8859-1 para preservar la Ñ como %D1
            url = self._url(path) + "?" + params
            url = url.encode("ISO-8859-1", errors="replace").decode("latin-1")
        else:
            url = self._url(path)
        try:
            # Codificar la URL en bytes ISO-8859-1 para que la Ñ llegue como %D1
            url_encoded = url.encode("ISO-8859-1").decode("ascii", errors="replace")
            print(f"[POST URL ENCODED] {url_encoded}")
            resp = self.session.post(url, data=data, timeout=30)
            resp.raise_for_status()
            resp.encoding = "ISO-8859-1"  # CREDISOLD usa Latin-1
            return BeautifulSoup(resp.text, "html.parser")
        except requests.RequestException as e:
            print(f"[ERROR] POST {path}: {e}")
            return None

    def _extraer_tablas(self, soup: BeautifulSoup) -> list:
        """
        Extrae todas las tablas HTML de la página y las convierte en
        listas de dicts {columna: valor}.
        """
        resultado = []
        for tabla in soup.find_all("table"):
            encabezados = [th.get_text(" ", strip=True) for th in tabla.find_all("th")]
            filas = []
            for tr in tabla.find_all("tr"):
                celdas = [td.get_text(" ", strip=True) for td in tr.find_all("td")]
                if not celdas:
                    continue
                if encabezados and len(celdas) == len(encabezados):
                    filas.append(dict(zip(encabezados, celdas)))
                else:
                    filas.append(celdas)
            if filas:
                resultado.append({"encabezados": encabezados, "filas": filas})
        return resultado

    def _texto_pagina(self, soup: BeautifulSoup) -> str:
        """Texto plano de la página. Útil cuando la respuesta no tiene tablas."""
        return soup.get_text(" ", strip=True)

    def _respuesta(self, soup: BeautifulSoup, extra: dict = None) -> dict:
        """Estructura de respuesta estándar con tablas + texto."""
        base = {
            "tablas": self._extraer_tablas(soup),
            "texto": self._texto_pagina(soup),
        }
        if extra:
            base.update(extra)
        return base

    # -----------------------------------------------------------------------
    # LOGIN
    # -----------------------------------------------------------------------
    def login(self, usuario: str, password: str) -> bool:
        """
        Login en CREDISOLD.
        POST /scripts/ingreso.dll  →  campos: User, UserPassWord
        """
        try:
            # GET inicial para establecer cookies de sesión
            self.session.get(self._url("/ingreso.htm"), timeout=15)

            # Codificar en ISO-8859-1 — CREDISOLD es Latin-1
            # Sin esto, usuarios con espacios o acentos se corrompen
            payload = urllib.parse.urlencode({
                "User": usuario,
                "UserPassWord": password,
            }).encode("ISO-8859-1")
            resp = self.session.post(
                self._url("/scripts/ingreso.dll"),
                data=payload,
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                timeout=15
            )
            resp.encoding = "ISO-8859-1"

            # Login exitoso si NO volvemos al formulario de ingreso
            texto = resp.text.lower()
            ok = (
                "userpassword" not in texto
                and "ingreso al sistema" not in texto
                and resp.status_code == 200
            )
            if ok:
                # Capturar los parámetros A y B que CREDISOLD inyecta en los links
                # Ejemplo: /scripts/historia.dll?A=Sk9SR0VQRUgÑ&B=MjAyMQÑÑ
                self._capturar_params_sesion(resp.text)

            self.sesion_activa = ok
            return ok

        except requests.RequestException as e:
            print(f"[ERROR] login: {e}")
            self.sesion_activa = False
            return False

    def _capturar_params_sesion(self, html: str):
        """
        Extrae el query string completo de sesión directamente del HTML.
        Busca la action del form: /scripts/historia.dll?A=Sk9SR0VQRUgÑ&B=MjAyMQÑÑ
        Y guarda todo lo que viene después del '?'
        """
        import re
        # Buscar la action del form de historia que contiene los params de sesión
        match = re.search(r'historia[.]dll[?]([^"\'>\s]+)', html)
        if match:
            self._params = match.group(1)
            print(f"[INFO] Params sesión capturados: {self._params[:30]}...")
        else:
            self._params = ""
            print("[WARN] No se pudieron capturar los params de sesión")

    def _params_sesion(self) -> str:
        """
        Retorna el query string de sesión con la Ñ correctamente codificada como %D1.
        CREDISOLD usa Ñ (%D1) como terminador de los tokens A y B.
        """
        params = getattr(self, "_params", "")
        if not params:
            return ""
        # Reemplazar la Ñ (en cualquier codificación que haya llegado) por %D1
        params = params.replace("Ñ", "%D1")
        params = params.replace("Ñ", "%D1")
        params = params.replace("%C3%91", "%D1")  # Ñ en UTF-8 percent-encoded
        return params

    # -----------------------------------------------------------------------
    # CONSULTAS POR DNI
    # -----------------------------------------------------------------------
    def informe_historico_dni(self, dni: str) -> dict:
        """
        Informe Histórico por DNI.
        POST /scripts/historia.dll  →  campo: nDni
        Devuelve el historial completo de créditos del cliente.
        """
        soup = self._post(
            "/scripts/historia.dll",
            data={"nDni": dni},
            params=self._params_sesion()
        )
        if not soup:
            return {"error": "No se pudo obtener el informe histórico"}
        return self._respuesta(soup, {"dni": dni, "tipo": "informe_historico"})

    def informe_historico_fc_dni(self, dni: str) -> dict:
        """
        Informe Histórico FC (Financiación Comercial) por DNI.
        POST /scripts/historfc.dll  →  campo: nDni
        """
        soup = self._post(
            "/scripts/historfc.dll",
            data={"nDni": dni},
            params=self._params_sesion()
        )
        if not soup:
            return {"error": "No se pudo obtener el informe histórico FC"}
        return self._respuesta(soup, {"dni": dni, "tipo": "informe_historico_fc"})

    def deuda_extrajudicial_dni(self, dni: str) -> dict:
        """
        Consulta Deuda ExtraJudicial por DNI.
        POST /scripts/extrajud.dll  →  campo: nDni
        """
        soup = self._post(
            "/scripts/extrajud.dll",
            data={"nDni": dni},
            params=self._params_sesion()
        )
        if not soup:
            return {"error": "No se pudo obtener la deuda extrajudicial"}
        return self._respuesta(soup, {"dni": dni, "tipo": "deuda_extrajudicial"})

    # -----------------------------------------------------------------------
    # SALDO POR CUOTAS
    # -----------------------------------------------------------------------
    def saldo_por_cuotas(self, sucursal: str, credito: str) -> dict:
        """
        Saldo por Cuotas.
        POST /scripts/saldos.dll  →  campos: nSuc (16/17/18), nCto
        """
        soup = self._post(
            "/scripts/saldos.dll",
            data={"nSuc": sucursal, "nCto": credito}
        )
        if not soup:
            return {"error": "No se pudo obtener el saldo"}
        return self._respuesta(soup, {"sucursal": sucursal, "credito": credito, "tipo": "saldo_cuotas"})

    # -----------------------------------------------------------------------
    # BÚSQUEDAS DE CLIENTES
    # -----------------------------------------------------------------------
    def buscar_por_apellido(self, sucursal: str, apellido: str) -> dict:
        """
        Búsqueda de clientes por Apellido y Nombre.
        POST /scripts/buscar.dll?APENOM  →  campos: nSuc, cApe
        """
        soup = self._post(
            "/scripts/buscar.dll",
            data={"nSuc": sucursal, "cApe": apellido},
            params=self._params_sesion()
        )
        if not soup:
            return {"error": "No se pudo realizar la búsqueda"}
        return self._respuesta(soup, {"sucursal": sucursal, "apellido": apellido, "tipo": "busqueda_apellido"})

    def buscar_por_solicitud(self, sucursal: str, solicitud: str) -> dict:
        """
        Búsqueda por Sucursal/Solicitud.
        POST /scripts/buscar.dll?SUCSOL  →  campos: nSuc, nSol
        """
        soup = self._post(
            "/scripts/buscar.dll",
            data={"nSuc": sucursal, "nSol": solicitud},
            params=self._params_sesion()
        )
        if not soup:
            return {"error": "No se pudo realizar la búsqueda"}
        return self._respuesta(soup, {"sucursal": sucursal, "solicitud": solicitud, "tipo": "busqueda_solicitud"})

    def buscar_por_credito(self, sucursal: str, credito: str) -> dict:
        """
        Búsqueda por Sucursal/Crédito.
        POST /scripts/buscar.dll?SUCCTO  →  campos: nSuc, nCto
        """
        soup = self._post(
            "/scripts/buscar.dll",
            data={"nSuc": sucursal, "nCto": credito},
            params=self._params_sesion()
        )
        if not soup:
            return {"error": "No se pudo realizar la búsqueda"}
        return self._respuesta(soup, {"sucursal": sucursal, "credito": credito, "tipo": "busqueda_credito"})

    # -----------------------------------------------------------------------
    # ESTADÍSTICAS
    # -----------------------------------------------------------------------
    def ventas_cobranzas_mes(self, mes: str, anio: str) -> dict:
        """
        Ventas y Cobranzas x Mes.
        POST /scripts/venycob.dll  →  campos: nMes (1-12), nAno (ej: 2026)
        """
        soup = self._post("/scripts/venycob.dll", data={"nMes": mes, "nAno": anio})
        if not soup:
            return {"error": "No se pudo obtener el reporte"}
        return self._respuesta(soup, {"mes": mes, "anio": anio, "tipo": "ventas_cobranzas_mes"})

    def ventas_cobranzas_dia(self, fecha: str, fecha_hasta: str = "") -> dict:
        """
        Ventas y Cobros x Día o rango de días.
        POST /scripts/vencobd.dll  →  campos: nDia (DD/MM/YYYY), nDia2 (opcional)
        """
        data = {"nDia": fecha}
        if fecha_hasta:
            data["nDia2"] = fecha_hasta
        soup = self._post("/scripts/vencobd.dll", data=data)
        if not soup:
            return {"error": "No se pudo obtener el reporte diario"}
        return self._respuesta(soup, {"fecha": fecha, "fecha_hasta": fecha_hasta, "tipo": "ventas_cobranzas_dia"})

    def planilla_diaria(self) -> dict:
        """
        Planilla Diaria de Ventas y Cobranzas.
        POST /scripts/brdiario.dll  →  sin parámetros
        """
        soup = self._post("/scripts/brdiario.dll", data={})
        if not soup:
            return {"error": "No se pudo obtener la planilla diaria"}
        return self._respuesta(soup, {"tipo": "planilla_diaria"})

    # -----------------------------------------------------------------------
    # MOROSIDAD
    # -----------------------------------------------------------------------
    def listado_morosos(
        self,
        sucursal: str,
        dias_desde: str = "",
        dias_hasta: str = "",
        monto_minimo: str = "1000"
    ) -> dict:
        """
        Morosos por rango de días.
        POST /scripts/genmoro.dll  →  campos: nSuc2, nDiaD, nDiaH, nMonto
        """
        params_sesion = self._params_sesion()
        params = f"DESDE={dias_desde.zfill(2)}&HASTA={dias_hasta.zfill(2)}&{params_sesion}"
        soup = self._post(
            "/scripts/genmoro.dll",
            data={"nSuc2": sucursal},
            params=params
        )
        if not soup:
            return {"error": "No se pudo obtener el listado de morosos"}
        return self._respuesta(soup, {"sucursal": sucursal, "tipo": "morosos"})

    def promesas_de_pago(self, sucursal: str, fecha: str) -> dict:
        """
        Listado de Promesas de Pago.
        POST /scripts/genprom.dll  →  campos: nSuc, nDia (DD/MM/YYYY)
        """
        soup = self._post(
            "/scripts/genprom.dll",
            data={"nSuc": sucursal, "nDia": fecha},
            params=self._params_sesion()
        )
        if not soup:
            return {"error": "No se pudo obtener las promesas de pago"}
        return self._respuesta(soup, {"sucursal": sucursal, "fecha": fecha, "tipo": "promesas_pago"})

    # -----------------------------------------------------------------------
    # TELEMARKETING / BUENOS CLIENTES
    # -----------------------------------------------------------------------
    def buenos_clientes_sin_credito(
        self,
        sucursal: str,
        max_atraso: str = "60",
        dias_desde_ult_mov: str = "365",
        dias_hasta_ult_mov: str = "730"
    ) -> dict:
        """
        Buenos Clientes Sin Crédito Activo (para telemarketing).
        POST /scripts/genvent1.dll  →  campos: nSuc2, nDias, nDiasx, nDiasxx
        """
        soup = self._post(
            "/scripts/genvent1.dll",
            data={"nSuc2": sucursal, "nDias": max_atraso, "nDiasx": dias_desde_ult_mov, "nDiasxx": dias_hasta_ult_mov},
            params=self._params_sesion()
        )
        if not soup:
            return {"error": "No se pudo obtener el listado"}
        return self._respuesta(soup, {"sucursal": sucursal, "tipo": "buenos_clientes_sin_credito"})

    def buenos_clientes_con_credito(
        self,
        sucursal: str,
        max_atraso: str = "60",
        max_paralelos: str = "2"
    ) -> dict:
        """
        Buenos Clientes Con Crédito Activo (paralelos).
        POST /scripts/genvent2.dll  →  campos: nSuc2, nDias, nMaxParax
        """
        soup = self._post(
            "/scripts/genvent2.dll",
            data={"nSuc2": sucursal, "nDias": max_atraso, "nMaxParax": max_paralelos},
            params=self._params_sesion()
        )
        if not soup:
            return {"error": "No se pudo obtener el listado"}
        return self._respuesta(soup, {"sucursal": sucursal, "tipo": "buenos_clientes_con_credito"})
