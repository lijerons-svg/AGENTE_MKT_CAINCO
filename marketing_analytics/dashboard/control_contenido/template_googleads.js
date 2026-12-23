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

/* Cuenta + período, sin el filtro de campaña: define qué campañas se ofrecen. */
function gadsDelPeriodo() {
  const porUnidad = gadsFiltrarUnidad(DATA.google_ads.campanas || []);
  return filtrarPorAnioMes(porUnidad, 'fecha', estado.aniosGAds, estado.mesesGAds);
}

function gadsFiltradas() {
  const filas = gadsDelPeriodo();
  return estado.campanasGAds.size ? filas.filter((f) => estado.campanasGAds.has(f.campana)) : filas;
}

/* Filtro por nombre de campaña, con buscador. A diferencia de
   dropdownMultiple no se vuelve a armar al marcar una opción: con muchas
   campañas hay que poder elegir varias sin que el panel se cierre. */
function renderFiltroCampanas() {
  const cont = document.getElementById('drop-campana-gads');
  if (!cont) return;
  const elegidas = estado.campanasGAds;
  // Las ya elegidas siguen en la lista aunque el período nuevo no las tenga,
  // para que siempre se puedan destildar.
  const nombres = [...new Set([...gadsDelPeriodo().map((f) => f.campana), ...elegidas])].filter(Boolean).sort();

  cont.textContent = '';
  cont.className = 'dropdown-multi dropdown-campanas';
  if (!nombres.length) {
    cont.innerHTML = '<span class="vacio" style="padding:0">Sin datos</span>';
    return;
  }

  const boton = document.createElement('button');
  boton.type = 'button';
  const resumen = document.createElement('span');
  const flecha = document.createElement('span');
  flecha.className = 'dropdown-flecha';
  flecha.textContent = '▾';
  boton.append(resumen, flecha);

  const panel = document.createElement('div');
  panel.className = 'dropdown-panel';
  const buscador = document.createElement('input');
  buscador.type = 'search';
  buscador.className = 'buscador';
  buscador.placeholder = 'Buscar por nombre…';
  buscador.setAttribute('aria-label', 'Buscar campaña por nombre');
  const lista = document.createElement('div');
  panel.append(buscador, lista);

  const normalizar = (t) => t.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();

  function opcion(texto, activa, alCambiar) {
    const label = document.createElement('label');
    label.className = 'dropdown-opcion' + (activa ? ' activa' : '');
    const check = document.createElement('input');
    check.type = 'checkbox';
    check.checked = activa;
    check.addEventListener('change', () => { alCambiar(check.checked); actualizar(); renderResultadosGoogleAds(); });
    const span = document.createElement('span');
    span.textContent = texto;
    label.append(check, span);
    lista.appendChild(label);
  }

  function actualizar() {
    boton.className = 'dropdown-boton' + (elegidas.size ? ' con-seleccion' : '');
    resumen.textContent = !elegidas.size ? 'Todas' : elegidas.size === 1 ? [...elegidas][0] : `${elegidas.size} campañas`;
    boton.title = [...elegidas].join('\n');

    // Cada palabra se busca por separado: "innova diario" encuentra
    // "… INNOVA UP - Diario".
    const palabras = normalizar(buscador.value).split(/\s+/).filter(Boolean);
    const visibles = nombres.filter((n) => palabras.every((p) => normalizar(n).includes(p)));
    lista.textContent = '';
    if (!palabras.length) {
      opcion('Todas', !elegidas.size, () => elegidas.clear());
    } else if (visibles.length > 1) {
      opcion(`Las ${visibles.length} que coinciden`, visibles.every((n) => elegidas.has(n)), (marcar) => {
        visibles.forEach((n) => (marcar ? elegidas.add(n) : elegidas.delete(n)));
      });
    }
    visibles.forEach((n) => opcion(n, elegidas.has(n), (marcar) => (marcar ? elegidas.add(n) : elegidas.delete(n))));
    if (!visibles.length) {
      const vacio = document.createElement('p');
      vacio.className = 'vacio';
      vacio.textContent = 'Ninguna campaña coincide.';
      lista.appendChild(vacio);
    }
  }

  buscador.addEventListener('input', actualizar);
  boton.addEventListener('click', (ev) => {
    ev.stopPropagation();
    const abierto = panel.classList.contains('visible');
    document.querySelectorAll('.dropdown-panel.visible').forEach((p) => p.classList.remove('visible'));
    if (!abierto) { panel.classList.add('visible'); buscador.focus(); }
  });
  panel.addEventListener('click', (ev) => ev.stopPropagation());

  actualizar();
  cont.append(boton, panel);
}

function renderFiltrosGoogleAds() {
  renderChips('chips-unidad-gads', gadsValoresUnidad(), estado.unidadesGAds, () => renderGoogleAds());
  const todasLasFilas = DATA.google_ads.campanas || [];
  const anios = [...new Set(todasLasFilas.map((f) => anioDe(f.fecha)))].filter(Boolean).sort();
  const meses = [...new Set(todasLasFilas.map((f) => mesDe(f.fecha)))].filter(Boolean).sort();
  dropdownMultiple('drop-anio-gads', anios, estado.aniosGAds, () => renderGoogleAds(), null, 'Todos');
  dropdownMultiple('drop-mes-gads', meses, estado.mesesGAds, () => renderGoogleAds(), (m) => MES_CORTO[Number(m) - 1] || m, 'Todos');
  renderFiltroCampanas();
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

const GADS_METRICAS = {
  'Inversión': 'costo', Impresiones: 'impresiones', Clics: 'clics', Conversiones: 'conversiones',
};
const GADS_COLORES = ['#2f7fc1', '#d9730d', '#0f9b8e', '#8a4fbf', '#c2417c', '#7a8b1f'];

/* Un panel por métrica elegida. Al elegir entre 2 y 6 campañas, cada panel
   trae una línea por campaña; con más de 6 no se distinguen: va el total. */
function renderChartGoogleAdsEvolucion(filas) {
  renderChipsMultiples('chips-metrica-gads', Object.keys(GADS_METRICAS), estado.metricasGAds, () => {
    renderChartGoogleAdsEvolucion(gadsFiltradas());
  });
  // En el orden de los botones, no en el que se fueron eligiendo.
  const metricas = Object.keys(GADS_METRICAS).filter((m) => estado.metricasGAds.has(m));

  const nombres = [...new Set(filas.map((f) => f.campana))].sort();
  const comparar = estado.campanasGAds.size > 1 && nombres.length > 1 && nombres.length <= GADS_COLORES.length;
  document.getElementById('titulo-gads-evolucion').textContent =
    metricas.length === 1 ? `${metricas[0]} por día` : 'Evolución por día';
  document.getElementById('subtitulo-gads-evolucion').textContent = comparar
    ? 'Una línea por cada campaña elegida.'
    : nombres.length === 1 ? nombres[0] : `Total de ${nombres.length} campañas en el período filtrado.`;

  const fechas = [...new Set(filas.map((f) => f.fecha))].sort();
  const serie = (subconjunto, campo) => {
    const porDia = {};
    subconjunto.forEach((f) => { porDia[f.fecha] = (porDia[f.fecha] || 0) + (Number(f[campo]) || 0); });
    return fechas.map((f) => porDia[f] || 0);
  };
  const escapar = (t) => t.replace(/&/g, '&amp;').replace(/</g, '&lt;');
  const monedas = [...new Set(filas.map((f) => f.moneda).filter(Boolean))];

  graficarPaneles(
    'chart-gads-evolucion',
    fechas,
    metricas.map((m) => ({
      titulo: m === 'Inversión' && monedas.length === 1 ? `${m} (${SIMBOLO_MONEDA[monedas[0]] || monedas[0]})` : m,
      series: comparar
        ? nombres.map((n, i) => ({
          nombre: escapar(n), color: GADS_COLORES[i], y: serie(filas.filter((f) => f.campana === n), GADS_METRICAS[m]),
        }))
        : [{ nombre: m, color: getComputedStyleVar('--accent'), y: serie(filas, GADS_METRICAS[m]) }],
    })),
    'Sin datos para las campañas y el período elegidos.',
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

/* Todo lo que depende de los filtros, sin volver a armar los filtros. */
function renderResultadosGoogleAds() {
  const filas = gadsFiltradas();
  renderKpisGoogleAds(filas);
  renderChartGoogleAdsEvolucion(filas);
  renderTablaGoogleAdsCampanas(filas);
}

function renderGoogleAds() {
  if (!DATA.google_ads) return; // corridas viejas, antes de este tab, no traen la clave
  renderFiltrosGoogleAds();
  renderResultadosGoogleAds();
}
