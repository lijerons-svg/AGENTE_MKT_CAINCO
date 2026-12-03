from __future__ import annotations

from marketing_analytics.config.schema import CuentaGoogleAds
from marketing_analytics.models.records import GoogleAdsMetricaCampana


def mapear_fila_campana(cuenta: CuentaGoogleAds, fila: dict) -> GoogleAdsMetricaCampana:
    return GoogleAdsMetricaCampana(
        unidad=cuenta.unidad,
        customer_id=cuenta.customer_id,
        fecha=fila["fecha"],
        campana_id=fila["campana_id"],
        campana=fila["campana"],
        impresiones=fila["impresiones"],
        clics=fila["clics"],
        costo=fila["costo"],
        conversiones=fila["conversiones"],
    )
