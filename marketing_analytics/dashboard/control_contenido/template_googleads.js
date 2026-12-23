/* ---------- GOOGLE ADS ----------
   Lee DATA.google_ads (campanas — ver data_builder.py:
   _construir_datos_google_ads). "Unidad" acá es una cuenta de pauta paga
   de Google (una por marca), día a día real como Web (GA4), así que
   reusa filtrarPorAnioMes con año/mes propios — no comparte estado con
   ninguna otra pestaña (ni siquiera con ROI, que agrupa por evento, no
   por día). */

function gadsValoresUnidad() {
  return [...new Set((DATA.google_ads.campanas || []).map((f) => f.unidad).filter(Boolean))].sort();
}

function gadsFiltrarUnidad(filas) {
  return estado.unidadesGAds.size ? filas.filter((f) => estado.unidadesGAds.has(f.unidad)) : filas;
}

function gadsFiltradas() {
  const porUnidad = gadsFiltrarUnidad(DATA.google_ads.campanas || []);
  return filtrarPorAnioMes(porUnidad, 'fecha', estado.aniosGAds, estado.mesesGAds);
}

function renderFiltrosGoogleAds() {
  renderChips('chips-unidad-gads', gadsValoresUnidad(), estado.unidadesGAds, () => renderGoogleAds());
  const todasLasFilas = DATA.google_ads.campanas || [];
  const anios = [...new Set(todasLasFilas.map((f) => anioDe(f.fecha)))].filter(Boolean).sort();
  const meses = [...new Set(todasLasFilas.map((f) => mesDe(f.fecha)))].filter(Boolean).sort();
  dropdownMultiple('drop-anio-gads', anios, estado.aniosGAds, () => renderGoogleAds(), null, 'Todos');
  dropdownMultiple('drop-mes-gads', meses, estado.mesesGAds, () => renderGoogleAds(), (m) => MES_CORTO[Number(m) - 1] || m, 'Todos');
}

/* Símbolo de la moneda de facturación. Con cuentas en monedas distintas no
   se suma a ciegas: los KPIs de plata piden filtrar una sola cuenta. */
function gadsDinero(valor, moneda) {
  const simbolo = SIMBOLO_MONEDA[(moneda || '').toUpperCase()] || moneda || '';
  return `${simbolo} ${fmtDec.format(valor)}`.trim();
}

function renderKpisGoogleAds(filas) {
  const cont = document.getElementById('kpis-gads');
  if (!cont) return;
  cont.textContent = '';

  const inversion = sum(filas, 'costo');
  const clics = sum(filas, 'clics');
  const impresiones = sum(filas, 'impresiones');
  const conversiones = sum(filas, 'conversiones');
  const ctr = impresiones ? (clics / impresiones) * 100 : 0;
  const cpc = clics ? inversion / clics : 0;
  const costoPorConversion = conversiones ? inversion / conversiones : 0;

  const monedas = [...new Set(filas.map((f) => f.moneda).filter(Boolean))];
  const dinero = (v) => (monedas.length > 1 ? 'Filtrá una cuenta' : gadsDinero(v, monedas[0] || 'BOB'));

  kpi(cont, 'Inversión', dinero(inversion));
  kpi(cont, 'Impresiones', fmtNum.format(impresiones));
  kpi(cont, 'Clics', fmtNum.format(clics));
  kpi(cont, 'CTR', `${fmtDec.format(ctr)}%`, {
    info: 'Clics ÷ Impresiones — qué porcentaje de las veces que se mostró un anuncio terminó en un clic.',
  });
  kpi(cont, 'CPC', dinero(cpc), { info: 'Costo ÷ Clics — cuánto costó, en promedio, cada clic.' });
  kpi(cont, 'Conversiones', fmtDec.format(conversiones), {
    info: 'Acciones que Google Ads cuenta como conversión (ej. clic en "Inscribirme" o en WhatsApp). No son inscritos ni ventas confirmadas.',
  });
  kpi(cont, 'Costo por conversión', conversiones ? dinero(costoPorConversion) : '—', {
    info: 'Costo ÷ Conversiones.',
  });
}

function renderChartGoogleAdsEvolucion(filas) {
  const porDia = {};
  filas.forEach((f) => {
    porDia[f.fecha] = (porDia[f.fecha] || 0) + (Number(f.costo) || 0);
  });
  const fechas = Object.keys(porDia).sort();

  graficar(
    'chart-gads-evolucion',
    [{
      type: 'scatter',
      mode: 'lines',
      line: { shape: 'spline', smoothing: 0.4, width: 3, color: getComputedStyleVar('--accent') },
      fill: 'tozeroy',
      x: fechas,
      y: fechas.map((f) => porDia[f]),
    }],
    {},
    'Sin inversión en el período filtrado.',
  );
}

function renderTablaGoogleAdsCampanas(filas) {
  const porCampana = {};
  filas.forEach((f) => {
    const clave = `${f.unidad}|${f.campana_id}`;
    const acc = porCampana[clave] || {
      unidad: f.unidad, campana: f.campana, moneda: f.moneda,
      impresiones: 0, clics: 0, costo: 0, conversiones: 0,
    };
    acc.impresiones += Number(f.impresiones) || 0;
    acc.clics += Number(f.clics) || 0;
    acc.costo += Number(f.costo) || 0;
    acc.conversiones += Number(f.conversiones) || 0;
    porCampana[clave] = acc;
  });
  const datos = Object.values(porCampana).map((f) => ({
    ...f,
    ctr: f.impresiones ? (f.clics / f.impresiones) * 100 : 0,
    cpc: f.clics ? f.costo / f.clics : 0,
    costo_por_conversion: f.conversiones ? f.costo / f.conversiones : 0,
  }));

  tablaInteractiva(
    'tabla-gads-campanas',
    datos,
    [
      {
        // Los nombres empiezan igual y se distinguen al final: sin recortar.
        clave: 'campana', etiqueta: 'Campaña',
        render: (f) => { const s = document.createElement('span'); s.textContent = f.campana; s.style.cssText = 'display:block;white-space:normal;min-width:230px;text-align:left'; return s.outerHTML; },
      },
      { clave: 'unidad', etiqueta: 'Cuenta' },
      { clave: 'impresiones', etiqueta: 'Impresiones', tipo: 'num' },
      { clave: 'clics', etiqueta: 'Clics', tipo: 'num' },
      { clave: 'ctr', etiqueta: 'CTR', tipo: 'pct' },
      { clave: 'costo', etiqueta: 'Costo', tipo: 'moneda', render: (f) => gadsDinero(f.costo, f.moneda) },
      { clave: 'cpc', etiqueta: 'CPC', tipo: 'moneda', render: (f) => (f.clics ? gadsDinero(f.cpc, f.moneda) : '—') },
      { clave: 'conversiones', etiqueta: 'Conversiones', tipo: 'num' },
      {
        clave: 'costo_por_conversion', etiqueta: 'Costo/conversión', tipo: 'moneda',
        render: (f) => (f.conversiones ? gadsDinero(f.costo_por_conversion, f.moneda) : '—'),
      },
    ],
    { ordenInicial: 'costo', dirInicial: 'desc', porPagina: 15 },
  );
}

function renderGoogleAds() {
  if (!DATA.google_ads) return; // corridas viejas, antes de este tab, no traen la clave
  renderFiltrosGoogleAds();
  const filas = gadsFiltradas();

  renderKpisGoogleAds(filas);
  renderChartGoogleAdsEvolucion(filas);
  renderTablaGoogleAdsCampanas(filas);
}
