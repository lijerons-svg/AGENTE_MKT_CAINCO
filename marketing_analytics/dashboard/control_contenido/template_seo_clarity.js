/* ---------- WEB · SEO Y CLARITY ----------
   Sub-pestaña de Web: usa los MISMOS filtros (sitio, año, mes y página) que
   Tráfico. SEO sale de DATA.seo (Search Console) y Clarity de DATA.clarity. */

function seoFilas(cual) {
  return (DATA.seo && DATA.seo[cual]) || [];
}

function clarityFilas() {
  return (DATA.clarity && DATA.clarity.capturas) || [];
}

/* GA4, Google y Clarity escriben la misma página con o sin barra final. */
function webRuta(pagina) {
  return (pagina || '').toLowerCase().replace(/\/+$/, '') || '/';
}

function webFiltrarComun(filas) {
  return filtrarPorAnioMes(webFiltrarUnidad(filas), 'fecha', estado.aniosWeb, estado.mesesWeb);
}

function webSoloPagina(filas) {
  return estado.paginaWeb ? filas.filter((f) => webRuta(f.pagina) === webRuta(estado.paginaWeb)) : filas;
}

function webEscapar(texto) {
  const s = document.createElement('span');
  s.textContent = texto;
  return s.innerHTML;
}

function webCeldaTexto(texto) {
  return `<span style="display:block;white-space:normal;overflow-wrap:anywhere;min-width:200px">${webEscapar(texto)}</span>`;
}

/* CTR y posición nunca se promedian fila a fila: la posición se pondera por
   impresiones, igual que la calcula Google. */
function seoResumen(filas) {
  const clics = sum(filas, 'clics');
  const impresiones = sum(filas, 'impresiones');
  const peso = filas.reduce((t, f) => t + (Number(f.posicion) || 0) * (Number(f.impresiones) || 0), 0);
  return {
    clics, impresiones,
    ctr: impresiones ? (clics / impresiones) * 100 : 0,
    posicion: impresiones ? peso / impresiones : 0,
  };
}

function seoAgrupar(filas, clave) {
  const grupos = {};
  filas.forEach((f) => { (grupos[clave(f)] = grupos[clave(f)] || []).push(f); });
  return grupos;
}

const SEO_METRICAS = { Clics: 'clics', Impresiones: 'impresiones', CTR: 'ctr', 'Posición media': 'posicion' };

function renderSeo() {
  const cont = document.getElementById('kpis-seo');
  if (!cont) return;
  cont.textContent = '';
  const mensuales = webSoloPagina(webFiltrarComun(seoFilas('mensuales')));
  const porPagina = mensuales.filter((f) => !f.consulta);
  // El total del sitio sale de los datos diarios; con una página elegida, de
  // sus totales mensuales (Google no se guarda por página y día).
  const base = estado.paginaWeb ? porPagina : webFiltrarComun(seoFilas('diarias'));

  if (!base.length) {
    cont.innerHTML = `<p class="vacio">${seoFilas('diarias').length
      ? 'Sin datos de Google para el sitio, la página o el período elegidos.'
      : 'Search Console todavía no está conectado.'}</p>`;
  } else {
    const r = seoResumen(base);
    kpi(cont, 'Clics desde Google', fmtNum.format(r.clics));
    kpi(cont, 'Impresiones', fmtNum.format(r.impresiones), { info: 'Veces que el sitio apareció en los resultados de Google.' });
    kpi(cont, 'CTR', `${fmtDec.format(r.ctr)}%`, { info: 'Clics ÷ Impresiones.' });
    kpi(cont, 'Posición media', fmtDec.format(r.posicion), {
      info: 'Lugar promedio en los resultados de Google. Más bajo es mejor: del 1 al 10 es la primera página.',
    });
  }
  renderChartSeo(base);

  // Por sitio: "/" es la portada de cada uno, no una misma página.
  const tabla = (id, filas, clave, etiqueta) => tablaInteractiva(
    id,
    Object.values(seoAgrupar(filas, (f) => `${f.unidad}|${f[clave]}`))
      .map((g) => ({ nombre: g[0][clave], unidad: g[0].unidad, ...seoResumen(g) })),
    [
      { clave: 'nombre', etiqueta, render: (f) => webCeldaTexto(f.nombre) },
      { clave: 'unidad', etiqueta: 'Sitio' },
      { clave: 'clics', etiqueta: 'Clics', tipo: 'num' },
      { clave: 'impresiones', etiqueta: 'Impresiones', tipo: 'num' },
      { clave: 'ctr', etiqueta: 'CTR', tipo: 'pct' },
      { clave: 'posicion', etiqueta: 'Posición', tipo: 'moneda' },
    ],
    { ordenInicial: 'clics', dirInicial: 'desc', porPagina: 15 },
  );
  tabla('tabla-seo-consultas', mensuales.filter((f) => f.consulta), 'consulta', 'Búsqueda');
  tabla('tabla-seo-paginas', porPagina, 'pagina', 'Página');
}

function renderChartSeo(base) {
  renderChipsMultiples('chips-metrica-seo', Object.keys(SEO_METRICAS), estado.metricasSeo, () => renderChartSeo(base));
  document.getElementById('subtitulo-seo-evolucion').textContent = estado.paginaWeb
    ? `Por mes, solo para "${estado.paginaWeb}".` : 'Por día, dentro del período filtrado.';
  const grupos = seoAgrupar(base, (f) => f.fecha);
  const fechas = Object.keys(grupos).sort();
  const resumenes = fechas.map((f) => seoResumen(grupos[f]));
  graficarPaneles(
    'chart-seo-evolucion',
    fechas,
    Object.keys(SEO_METRICAS).filter((m) => estado.metricasSeo.has(m)).map((m) => ({
      titulo: m === 'CTR' ? 'CTR (%)' : m === 'Posición media' ? 'Posición media (más arriba es mejor)' : m,
      invertir: m === 'Posición media',
      series: [{ nombre: m, color: getComputedStyleVar('--accent'), y: resumenes.map((r) => r[SEO_METRICAS[m]]) }],
    })),
    'Sin datos de Google en el período filtrado.',
  );
}

/* Suma capturas; los promedios van ponderados por sesiones. */
function clarityResumen(filas) {
  const sesiones = sum(filas, 'sesiones');
  const ponderado = (c) => (sesiones ? filas.reduce((t, f) => t + (Number(f[c]) || 0) * f.sesiones, 0) / sesiones : 0);
  const pct = (c) => (sesiones ? (sum(filas, c) / sesiones) * 100 : 0);
  return {
    sesiones, scroll: ponderado('scroll'), tiempo_activo: ponderado('tiempo_activo'),
    paginas_por_sesion: ponderado('paginas_por_sesion'),
    fallidos: pct('clics_fallidos'), rabia: pct('clics_rabia'), retrocesos: pct('retrocesos'), errores: pct('errores_script'),
  };
}

function renderClarity() {
  const cont = document.getElementById('kpis-clarity');
  if (!cont) return;
  cont.textContent = '';
  const todas = clarityFilas();
  const filas = webFiltrarComun(todas);
  const base = estado.paginaWeb ? webSoloPagina(filas) : filas.filter((f) => !f.pagina);

  const enlaces = document.getElementById('enlaces-clarity');
  enlaces.textContent = '';
  webFiltrarUnidad((DATA.clarity && DATA.clarity.proyectos) || []).forEach((p) => {
    const a = document.createElement('a');
    a.className = 'chip-filtro';
    a.href = `https://clarity.microsoft.com/projects/view/${encodeURIComponent(p.id)}/heatmaps`;
    a.target = '_blank';
    a.rel = 'noopener';
    a.style.textDecoration = 'none';
    a.textContent = `Mapas de calor: ${p.unidad} ↗`;
    enlaces.appendChild(a);
  });

  const primera = todas.length ? todas[0].fecha.split('-').reverse().join('/') : '';
  document.getElementById('intro-clarity').textContent = 'Comportamiento de las visitas según Microsoft Clarity. '
    + (primera ? `El historial empieza el ${primera}, porque Clarity solo entrega los últimos 3 días.` : '');

  if (!base.length) {
    cont.innerHTML = `<p class="vacio">${todas.length
      ? 'Sin datos de Clarity para el sitio, la página o el período elegidos.'
      : 'Clarity todavía no está conectado.'}</p>`;
  } else {
    const r = clarityResumen(base);
    kpi(cont, 'Sesiones', fmtNum.format(r.sesiones), { info: 'Sin bots. Puede diferir de GA4: cada herramienta cuenta a su manera.' });
    if (!estado.paginaWeb) kpi(cont, 'Páginas por sesión', fmtDec.format(r.paginas_por_sesion));
    kpi(cont, 'Desplazamiento', `${fmtDec.format(r.scroll)}%`, { info: 'Cuánto de la página se llega a ver, en promedio.' });
    kpi(cont, 'Tiempo activo', webFmtDuracion(r.tiempo_activo), { info: 'Tiempo promedio usando la página de verdad, no solo con la pestaña abierta.' });
    kpi(cont, 'Clics fallidos', `${fmtDec.format(r.fallidos)}%`, { info: 'Sesiones con clics en algo que no responde: suele ser un texto o una imagen que parece botón.' });
    kpi(cont, 'Clics de rabia', `${fmtDec.format(r.rabia)}%`, { info: 'Sesiones con muchos clics seguidos en el mismo lugar.' });
    kpi(cont, 'Retrocesos rápidos', `${fmtDec.format(r.retrocesos)}%`, { info: 'Sesiones que entraron a una página y volvieron enseguida.' });
  }

  const paginas = seoAgrupar(webSoloPagina(filas).filter((f) => f.pagina), (f) => `${f.unidad}|${webRuta(f.pagina)}`);
  const pct = (clave, etiqueta) => ({ clave, etiqueta, tipo: 'pct' });
  tablaInteractiva(
    'tabla-clarity-paginas',
    Object.values(paginas).map((g) => ({ pagina: g[0].pagina, unidad: g[0].unidad, ...clarityResumen(g) })),
    [
      { clave: 'pagina', etiqueta: 'Página', render: (f) => webCeldaTexto(f.pagina) },
      { clave: 'unidad', etiqueta: 'Sitio' },
      { clave: 'sesiones', etiqueta: 'Sesiones', tipo: 'num' },
      pct('scroll', 'Desplaz.'), pct('fallidos', 'Fallidos'), pct('rabia', 'Rabia'),
      pct('retrocesos', 'Retrocesos'), pct('errores', 'Errores'),
    ],
    { ordenInicial: 'sesiones', dirInicial: 'desc', porPagina: 15 },
  );
}
