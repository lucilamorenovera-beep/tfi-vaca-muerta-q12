// Etapa 11 — Preparar historial (nodo Code). Código generado con IA (Claude).
// Responde a /historial: toma de la planilla «Registro» (nodo «Leer registro») las consultas del usuario
// y se las manda por mail tal como quedaron guardadas (pregunta y respuesta), sin pasar por el modelo de
// lenguaje. /historial = últimas 10; /historial N = últimas N (hasta 50); /historial hoy = las del día.
const ctl = $('Control de acceso').first().json;
const ped = ctl.historial || { n: 10 };
const sd = $getWorkflowStaticData('global');
const correo = (sd.correos || {})[ctl.usuario];
if (!correo) return [];
const esc = s => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const parrafos = s => esc(s).replace(/\n/g, '<br>');
const hoy = $now.setZone('America/Argentina/Buenos_Aires').toFormat('yyyy-MM-dd');
let filas = $('Leer registro').all().map(i => i.json)
  .filter(f => String(f.usuario ?? '').trim().toLowerCase() === ctl.usuario && f.evento === 'consulta' && String(f.pregunta ?? '').trim());
filas = ped.hoy ? filas.filter(f => String(f.fecha ?? '').startsWith(hoy)) : filas.slice(-ped.n);
filas.reverse(); // la más reciente primero
const titulo = ped.hoy ? `Tus consultas de hoy (${filas.length})` : filas.length === 1 ? 'Tu última consulta' : `Tus últimas ${filas.length} consultas`;
const cuerpo = filas.length
  ? filas.map(f => `<div style="border-top:1px solid #ddd;padding:10px 0"><p style="color:#555;margin:0">${esc(f.fecha)}</p>` +
      `<p><b>Pregunta:</b> ${parrafos(f.pregunta)}</p><p><b>Respuesta:</b><br>${parrafos(f.respuesta)}</p></div>`).join('\n')
  : '<p>No encontré consultas tuyas en el registro para ese pedido.</p>';
const html = `<div style="font-family:Arial,sans-serif;max-width:900px;color:#222">
<h2 style="color:#1f3b5b">Asistente TFI Vaca Muerta</h2>
<h3>${titulo}</h3>
<p style="color:#555">Copiadas tal cual del registro del bot (las más recientes primero). Los gráficos y las tablas de pozos parecidos no se guardan en el registro.</p>
${cuerpo}
<hr><p style="color:#777;font-size:12px">Prototipo académico del Trabajo Final Integrador de Lucila Moreno (Diplomatura en IA, FI–UNCuyo). Estimación para planificación con supervisión humana; no sirve para optimizar ni justificar diseños de fractura. Datos: Secretaría de Energía (CC BY 4.0).</p></div>`;
return [{ json: { brevo: { sender: { name: 'Asistente TFI Vaca Muerta', email: 'TU_CORREO@ejemplo.com' },
  to: [{ email: correo }], subject: 'Asistente TFI Vaca Muerta: ' + titulo.toLowerCase(), htmlContent: html } }, pairedItem: { item: 0 } }];
