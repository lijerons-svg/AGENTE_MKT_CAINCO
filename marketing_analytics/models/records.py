"""Registros tipados de cada fuente, antes de persistir en SQLite.

Cada modelo sabe construir su propio `uid` de deduplicación mediante
`build_uid`. Los conectores (fase 2/3) devuelven listas de estos modelos;
el repositorio (database/repository.py) es el único que sabe insertarlos.
"""
from __future__ import annotations

import datetime

from pydantic import BaseModel, Field, field_validator

from marketing_analytics.models.uid import build_uid


class MetaOrganicoPost(BaseModel):
    fuente: str = Field(default="meta_organico", frozen=True)
    perfil: str
    pagina: str
    red: str
    fecha_publicacion: datetime.date
    tipo: str
    descripcion: str = ""
    alcance: int = 0
    visualizaciones: int = 0
    total_clics: int = 0
    clics_enlace: int = 0
    reacciones: int = 0
    comentarios: int = 0
    compartidos: int = 0
    total_interacciones: int = 0
    id_publicacion_origen: str
    # URL pública de la imagen/miniatura del post — usada por el reporte
    # PPT para mostrar el contenido real, no un placeholder. Vacía si Meta
    # no la expone para ese post (ej. posts de solo texto).
    imagen_url: str = ""
    # Link a la publicación original — de respaldo cuando no hay imagen_url
    # o la descarga falla (URL firmada vencida), para que se pueda ir a
    # verla a mano mientras tanto.
    link: str = ""

    @field_validator("descripcion")
    @classmethod
    def _truncar_descripcion(cls, v: str) -> str:
        return v[:120]

    @property
    def uid(self) -> str:
        return build_uid(
            fuente=self.fuente,
            fecha=self.fecha_publicacion,
            perfil=self.perfil,
            id_publicacion=self.id_publicacion_origen,
        )


class MetaAdsRegistro(BaseModel):
    fuente: str = Field(default="meta_ads", frozen=True)
    cuenta_publicitaria: str
    perfil_unidad: str
    red: str
    campana: str
    fecha_publicacion: datetime.date
    objetivo: str
    moneda: str
    importe_gastado: float = 0.0
    alcance: int = 0
    impresiones: int = 0
    clics: int = 0
    ctr: float = 0.0
    cpc: float = 0.0
    resultados: int = 0
    id_campana_origen: str
    # Página/cuenta de Instagram del post original, solo cuando la campaña
    # es un "boost" de una publicación ya existente (creada con el botón
    # "Promocionar", no armada a mano en Ads Manager). Meta le pone a esas
    # campañas un nombre automático que nunca menciona una unidad, así que
    # el emparejamiento por nombre de campaña no alcanza — esto permite
    # ubicarlas por la página de origen en vez de adivinar por texto. Vacío
    # cuando la campaña no es un boost de un solo post (o no se pudo
    # resolver).
    pagina_origen_id: str = ""
    # Clics en "Enviar mensaje" (WhatsApp/Messenger/Instagram Direct). Vive
    # aparte de `resultados` porque ese campo depende del objetivo de la
    # campaña (ver resultados.py) y se necesita visible siempre, no solo
    # cuando el objetivo de la campaña es justo "MESSAGES".
    conversaciones_iniciadas: int = 0
    # Fechas reales de programación de la campaña en Ads Manager — no el día
    # de este insight puntual (eso ya es `fecha_publicacion`). Meta no las
    # expone en el endpoint de insights, solo en el de campañas, y una
    # campaña sin fecha de fin configurada (corre hasta que se la pause a
    # mano) llega sin `stop_time`.
    fecha_inicio_campana: datetime.date | None = None
    fecha_fin_campana: datetime.date | None = None

    @property
    def uid(self) -> str:
        # Los insights se piden con breakdown por red (publisher_platform):
        # una misma campaña con ubicación automática (Facebook + Instagram)
        # llega como dos filas separadas el mismo día, cada una con su
        # propio gasto. Si `red` no formara parte del uid, ambas filas
        # colisionarían en el mismo identificador y la segunda pisaría a la
        # primera en vez de guardarse aparte — se perdía la plata de una de
        # las dos redes en silencio.
        return build_uid(
            fuente=self.fuente,
            fecha=self.fecha_publicacion,
            perfil=self.perfil_unidad,
            id_campana=f"{self.id_campana_origen}:{self.red}",
        )


class MailchimpCampana(BaseModel):
    fuente: str = Field(default="mailchimp", frozen=True)
    id_campana_origen: str
    nombre_campana: str = ""
    fecha_envio: datetime.date
    destinatarios: int = 0
    entregas: int = 0
    tasa_apertura: float = 0.0
    aperturas_unicas: int = 0
    aperturas_totales: int = 0
    tasa_clics: float = 0.0
    clics_unicos: int = 0
    clics_totales: int = 0
    tasa_rebote: float = 0.0
    rebotes: int = 0
    bajas: int = 0

    @property
    def uid(self) -> str:
        return build_uid(
            fuente=self.fuente,
            fecha=self.fecha_envio,
            id_campana=self.id_campana_origen,
        )


class MailchimpEnlaceWhatsapp(BaseModel):
    id_campana_origen: str
    url: str
    clics: int = 0


class LinkedInOrganicoPost(BaseModel):
    """Posts orgánicos de la página de LinkedIn de la organización — ver
    connectors/linkedin/."""

    fuente: str = Field(default="linkedin_organico", frozen=True)
    pagina: str
    fecha_publicacion: datetime.date
    tipo: str
    descripcion: str = ""
    impresiones: int = 0
    alcance: int = 0
    clics: int = 0
    reacciones: int = 0
    comentarios: int = 0
    compartidos: int = 0
    interacciones: int = 0
    id_publicacion_origen: str

    @property
    def uid(self) -> str:
        return build_uid(
            fuente=self.fuente,
            fecha=self.fecha_publicacion,
            perfil=self.pagina,
            id_publicacion=self.id_publicacion_origen,
        )


class CalendarioPublicacion(BaseModel):
    """Planificación de publicaciones (SharePoint), no un feed histórico de
    métricas: `fecha_publicacion` es planeada y puede reprogramarse, por eso
    el `uid` se arma solo con el ID propio de la fila (estable), nunca con la
    fecha — si el uid incluyera la fecha, reprogramar un post crearía una fila
    duplicada en vez de actualizar la existente."""

    fuente: str = Field(default="calendario", frozen=True)
    id_origen: str
    fecha_publicacion: datetime.date | None = None
    perfil: str = ""
    bu: str = ""
    campana_evento: str = ""
    tipo: str = ""
    canal: str = ""
    formato: str = ""
    objetivo: str = ""
    descripcion_copy: str = ""
    estado: str = ""
    responsable: str = ""
    inversion_usd: float = 0.0
    link_publicacion: str = ""
    vobo_gcri: str = ""
    notas: str = ""

    @property
    def uid(self) -> str:
        return f"{self.fuente}|{self.id_origen}"


class ControlPerfilMensual(BaseModel):
    """Snapshot mensual de un perfil: seguidores actuales + agregados de sus
    publicaciones del mes. `seguidores_ganados` es el delta contra el mes
    calendario anterior ya cerrado (resuelto en el conector, que sí tiene
    acceso a la base histórica) — el `uid` es por perfil+mes, así que
    reprocesar el mismo mes actualiza la fila en vez de duplicarla."""

    fuente: str = Field(default="control_perfiles", frozen=True)
    perfil: str
    red: str
    anio_mes: str
    seguidores: int = 0
    seguidores_ganados: int = 0
    publicaciones_mes: int = 0
    likes_mes: int = 0
    visualizaciones_mes: int = 0
    comentarios_mes: int = 0
    compartidos_mes: int = 0
    interacciones_mes: int = 0
    tasa_engagement: float = 0.0

    @property
    def uid(self) -> str:
        return f"{self.fuente}|{self.perfil}|{self.anio_mes}"


class GA4MetricaDiaria(BaseModel):
    """Un día de tráfico de una propiedad de Google Analytics 4. `unidad` es
    la unidad de negocio (ej. "Academy Cainco") a la que corresponde esa
    propiedad — la misma unidad que usan los perfiles de Meta Orgánico, para
    poder cruzar tráfico del sitio con redes sociales de la misma marca."""

    fuente: str = Field(default="ga4", frozen=True)
    unidad: str
    property_id: str
    fecha: datetime.date
    sesiones: int = 0
    usuarios_totales: int = 0
    usuarios_nuevos: int = 0
    # Crudos y sumables (no el porcentaje/promedio ya calculado) para poder
    # derivar tasa de participación y duración de sesión promedio en
    # cualquier agregación (ej. varios días, o filtrado por página) sin que
    # el resultado quede mal — promediar promedios ya hechos da un número
    # incorrecto si los días tienen distinta cantidad de sesiones.
    sesiones_interactivas: int = 0
    duracion_interaccion_segundos: float = 0.0

    @property
    def uid(self) -> str:
        return f"{self.fuente}|{self.property_id}|{self.fecha.isoformat()}"


class GA4MetricaPagina(BaseModel):
    """Un día de tráfico de UNA página puntual dentro de una propiedad de
    GA4 — las landings que arma CAINCO (ej. "Curso de Emprendimiento") son
    páginas del sitio principal, no propiedades separadas, así que esto es
    lo que permite aislar su tráfico sin pedir acceso nuevo cada vez que se
    crea una landing."""

    fuente: str = Field(default="ga4_pagina", frozen=True)
    unidad: str
    property_id: str
    fecha: datetime.date
    pagina: str
    sesiones: int = 0
    vistas_pagina: int = 0
    usuarios_totales: int = 0
    usuarios_nuevos: int = 0
    sesiones_interactivas: int = 0
    duracion_interaccion_segundos: float = 0.0

    @property
    def uid(self) -> str:
        return f"{self.fuente}|{self.property_id}|{self.fecha.isoformat()}|{self.pagina}"


class GA4MetricaCanal(BaseModel):
    """Un día de tráfico de UN canal de adquisición puntual (Organic
    Social, Organic Search, Direct, Paid Social, Referral, etc. —
    agrupación estándar de GA4) dentro de una propiedad."""

    fuente: str = Field(default="ga4_canal", frozen=True)
    unidad: str
    property_id: str
    fecha: datetime.date
    canal: str
    # Página de la que vino ese tráfico — permite ver de dónde viene el
    # tráfico de UNA landing puntual, no solo del sitio entero.
    pagina: str
    sesiones: int = 0

    @property
    def uid(self) -> str:
        return f"{self.fuente}|{self.property_id}|{self.fecha.isoformat()}|{self.canal}|{self.pagina}"


class GA4MetricaEvento(BaseModel):
    """Un día de conteo de UN evento puntual (clics, envíos de formulario,
    descargas, o cualquier "llamado a la acción" instrumentado a mano en
    el sitio, ej. "contact_link_click") dentro de una propiedad."""

    fuente: str = Field(default="ga4_evento", frozen=True)
    unidad: str
    property_id: str
    fecha: datetime.date
    evento: str
    # Página en la que ocurrió ese evento — permite ver las interacciones
    # de UNA landing puntual, no solo del sitio entero.
    pagina: str
    conteo: int = 0

    @property
    def uid(self) -> str:
        return f"{self.fuente}|{self.property_id}|{self.fecha.isoformat()}|{self.evento}|{self.pagina}"


class GA4MetricaPais(BaseModel):
    """Un día de tráfico de UN país puntual (de dónde vienen las visitas)
    dentro de una propiedad. Incluye la página para poder ver de dónde
    viene el tráfico de UNA landing puntual, no solo del sitio entero."""

    fuente: str = Field(default="ga4_pais", frozen=True)
    unidad: str
    property_id: str
    fecha: datetime.date
    pais: str
    pagina: str
    sesiones: int = 0
    usuarios_totales: int = 0

    @property
    def uid(self) -> str:
        return f"{self.fuente}|{self.property_id}|{self.fecha.isoformat()}|{self.pais}|{self.pagina}"


class GA4MetricaDispositivo(BaseModel):
    """Un día de tráfico de UN tipo de dispositivo puntual (mobile/desktop/
    tablet, tal como lo agrupa GA4) dentro de una propiedad. Incluye la
    página para poder ver el desglose de dispositivo de UNA landing
    puntual, no solo del sitio entero."""

    fuente: str = Field(default="ga4_dispositivo", frozen=True)
    unidad: str
    property_id: str
    fecha: datetime.date
    dispositivo: str
    pagina: str
    sesiones: int = 0
    usuarios_totales: int = 0

    @property
    def uid(self) -> str:
        return f"{self.fuente}|{self.property_id}|{self.fecha.isoformat()}|{self.dispositivo}|{self.pagina}"


class GoogleAdsMetricaCampana(BaseModel):
    """Un día de tráfico pago de UNA campaña de Google Ads. `unidad` es la
    unidad de negocio (ej. "Academy Cainco") a la que corresponde esa
    cuenta — la misma unidad que usan los perfiles de Meta Orgánico/GA4,
    para poder cruzar pauta de Google con el resto de cada marca."""

    fuente: str = Field(default="google_ads", frozen=True)
    unidad: str
    customer_id: str
    fecha: datetime.date
    campana_id: str
    campana: str
    impresiones: int = 0
    clics: int = 0
    costo: float = 0.0
    conversiones: float = 0.0

    @property
    def uid(self) -> str:
        return f"{self.fuente}|{self.customer_id}|{self.fecha.isoformat()}|{self.campana_id}"


class SeoMetricaDiaria(BaseModel):
    """Un día de UN sitio en los resultados de búsqueda de Google."""

    unidad: str
    fecha: datetime.date
    clics: int = 0
    impresiones: int = 0
    posicion: float = 0.0

    @property
    def uid(self) -> str:
        return f"seo|{self.unidad}|{self.fecha.isoformat()}"


class SeoMetricaMensual(BaseModel):
    """Una página en un mes, o una búsqueda que llevó a esa página
    (consulta='' es el total de la página)."""

    unidad: str
    mes: datetime.date
    consulta: str = ""
    pagina: str
    clics: int = 0
    impresiones: int = 0
    posicion: float = 0.0


class ClarityCaptura(BaseModel):
    """Comportamiento en las últimas `dias`*24 horas al momento de la corrida.
    pagina='' es el sitio entero. Las señales (clics fallidos, rabia…) son
    cantidad de sesiones en las que aparecieron."""

    unidad: str
    fecha: datetime.date
    dias: int = 1
    pagina: str = ""
    sesiones: int = 0
    usuarios: int = 0
    paginas_por_sesion: float = 0.0
    scroll: float = 0.0
    tiempo_activo: float = 0.0
    tiempo_total: float = 0.0
    clics_fallidos: float = 0.0
    clics_rabia: float = 0.0
    retrocesos: float = 0.0
    scroll_excesivo: float = 0.0
    errores_script: float = 0.0
    clics_error: float = 0.0

    @property
    def uid(self) -> str:
        return f"clarity|{self.unidad}|{self.fecha.isoformat()}|{self.pagina}"


class EjecucionLog(BaseModel):
    hora_inicio: datetime.datetime
    hora_fin: datetime.datetime | None = None
    estado: str = "en_progreso"
    registros_descargados: int = 0
    registros_nuevos: int = 0
    registros_actualizados: int = 0
    registros_descartados: int = 0
    errores: str = ""
