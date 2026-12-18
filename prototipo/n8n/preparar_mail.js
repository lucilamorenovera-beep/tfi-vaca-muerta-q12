// Etapa 11 — Preparar mail (nodo Code). Código generado con IA (Claude).
// Arma el mail de cada respuesta: pregunta, respuesta del agente y, si hubo estimación, el gráfico de
// contexto y una TABLA con los datos completos de los pozos parecidos comparados con el pozo consultado
// (más detalle que en Telegram). Guarda la última consulta de cada usuario en los datos estáticos del
// workflow para poder enviarla cuando active /mail después de consultar. Si el usuario tiene /mail
// activado, devuelve el pedido para Brevo; si no, no envía nada.
const REMITENTE = { name: 'Asistente TFI Vaca Muerta', email: 'TU_CORREO@ejemplo.com' };
const sd = $getWorkflowStaticData('global');
const ctl = $('Control de acceso').first().json;
const ejecutado = n => { try { return $(n).isExecuted; } catch (e) { return false; } };
const esc = s => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const parrafos = s => esc(s).replace(/\n/g, '<br>');
const miles = v => (v === null || v === undefined || v === '' || isNaN(Number(v))) ? '—' : String(Math.round(Number(v))).replace(/\B(?=(\d{3})+(?!\d))/g, '.');
const dec = (v, d) => (v === null || v === undefined || isNaN(Number(v))) ? '—' : Number(v).toFixed(d).replace('.', ',');
const pregunta = ctl.message?.text || '';
const respuesta = $('Asistente TFI').first().json.output || '';
const huboEstimacion = JSON.stringify($('Asistente TFI').first().json.intermediateSteps || []).includes('estimar_');

// Gráfico
let grafico = '';
if (ejecutado('Crear gráfico')) {
  const u = $('Crear gráfico').first().json.url;
  const g = ejecutado('Preparar gráfico') ? $('Preparar gráfico').first().json : {};
  if (u) grafico = `<h3>Contexto del área</h3><img src="${esc(u)}" alt="Gráfico de contexto" style="max-width:100%;border:1px solid #ddd">` +
    `<p style="color:#555;font-size:13px">${parrafos(g.caption_mail || g.caption || '')}</p>`;
}

// Tabla de pozos parecidos
let pozos = '';
if (ejecutado('Pozos parecidos')) {
  const P = $('Pozos parecidos').first().json;
  const par = P.parecidos || [];
  if (par.length) {
    const td = 'style="padding:4px 8px;border:1px solid #ddd;text-align:right"';
    const tdl = 'style="padding:4px 8px;border:1px solid #ddd;text-align:left"';
    const th = 'style="padding:4px 8px;border:1px solid #ccc;background:#f2f4f6;text-align:center"';
    const fila = (f, cab, q12) => `<tr><td ${tdl}>${cab}</td><td ${td}>${f.anio ?? '—'}</td><td ${tdl}>${esc(f.operadora || '—')}</td>` +
      `<td ${td}>${miles(f.rama_m)}</td><td ${td}>${miles(f.etapas)}</td><td ${td}>${f.etapas && f.rama_m ? dec(f.etapas / f.rama_m * 1000, 1) : '—'}</td>` +
      `<td ${td}>${miles(f.arena_t)}</td><td ${td}>${f.arena_t && f.rama_m ? dec(f.arena_t / f.rama_m, 2) : '—'}</td>` +
      `<td ${td}>${miles(f.agua_m3)}</td><td ${td}>${f.agua_m3 && f.rama_m ? dec(f.agua_m3 / f.rama_m, 1) : '—'}</td><td ${td}><b>${q12}</b></td></tr>`;
    const c = P.consultado || {};
    const qs = par.map(p => p.q12_m3).filter(v => v != null).sort((a, b) => a - b);
    const mediana = qs.length % 2 ? qs[(qs.length - 1) / 2] : (qs[qs.length / 2 - 1] + qs[qs.length / 2]) / 2;
    pozos = `<h3>Pozos reales de diseño parecido</h3>
<p>Los 5 pozos ${esc(P.ambito_texto || '')} más parecidos al consultado, comparados por ${esc((P.comparado_por || []).join(', '))}. Son pozos reales con su producción observada: sirven para comparar, no son una predicción.</p>
<table style="border-collapse:collapse;font-size:13px">
<tr><th ${th}>Pozo</th><th ${th}>Año</th><th ${th}>Operadora</th><th ${th}>Rama (m)</th><th ${th}>Etapas</th><th ${th}>Etapas cada 1000 m</th><th ${th}>Arena (t)</th><th ${th}>Arena (t/m)</th><th ${th}>Agua (m³)</th><th ${th}>Agua (m³/m)</th><th ${th}>Q12 observado (m³)</th></tr>
${fila(c, '<i>Pozo consultado</i>', 'estimado arriba')}
${par.map(p => fila(p, esc(p.idpozo), miles(p.q12_m3))).join('\n')}
</table>
<p>Q12 observado de estos 5 pozos: mediana ${miles(mediana)} m³, rango de ${miles(qs[0])} a ${miles(qs[qs.length - 1])} m³. «—» indica un dato que no se informó. Fuente: Secretaría de Energía (CC BY 4.0).</p>`;
  }
}

const fecha = $now.setZone('America/Argentina/Buenos_Aires').toFormat('dd/MM/yyyy HH:mm');
const html = `<div style="font-family:Arial,sans-serif;max-width:900px;color:#222">
<h2 style="color:#1f3b5b">Asistente TFI Vaca Muerta</h2>
<p style="color:#555">Consulta del ${fecha}</p>
<h3>Tu pregunta</h3><p>${parrafos(pregunta)}</p>
<h3>Respuesta</h3><p>${parrafos(respuesta)}</p>
${grafico}${pozos}
<hr><p style="color:#777;font-size:12px">Prototipo académico del Trabajo Final Integrador de Lucila Moreno (Diplomatura en IA, FI–UNCuyo). Estimación para planificación con supervisión humana; no sirve para optimizar ni justificar diseños de fractura. Datos: Secretaría de Energía (CC BY 4.0). Para dejar de recibir estos mails escribí /mail no en el bot.</p></div>`;
const subject = 'Asistente TFI Vaca Muerta: ' + pregunta.slice(0, 60);

// Última consulta del usuario (se prioriza la última con estimación)
sd.ultimas = sd.ultimas || {};
if (ctl.usuario && (huboEstimacion || !sd.ultimas[ctl.usuario])) sd.ultimas[ctl.usuario] = { subject, html, fecha };

const correo = (sd.correos || {})[ctl.usuario];
if (!correo) return [];
return [{ json: { brevo: { sender: REMITENTE, to: [{ email: correo }], subject, htmlContent: html } }, pairedItem: { item: 0 } }];
