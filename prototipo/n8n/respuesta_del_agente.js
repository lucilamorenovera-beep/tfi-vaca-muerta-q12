// Etapa 11 — Respuesta del agente (nodo Code). Código generado con IA (Claude).
// Junta la respuesta del agente principal (Gemini 3.5 Flash Lite) o, si falló, la del agente de respaldo (Groq, gpt-oss-20b; Mistral hasta el 09/12/2026),
// para que el registro, el gráfico, los pozos parecidos y el mail lean siempre del mismo lugar.
// Control agregado el 02/12/2026: si la respuesta afirma que se envió un correo pero en esta
// ejecución no se usó la herramienta enviar_por_mail, se reemplaza por un aviso (prueba 22).
const j = $input.first().json;
let modelo = 'gemini';
try { if ($('Asistente TFI (respaldo)').isExecuted) modelo = 'groq'; } catch (e) {}

const pasos = j.intermediateSteps || [];
let output = j.output || '';

const usoMail = pasos.some((p) => {
  const herramienta = (p && p.action && p.action.tool) || '';
  const resultado = String((p && p.observation) || '').toLowerCase();
  return herramienta === 'enviar_por_mail' && !resultado.includes('error');
});
const afirmaEnvio = /(he enviado|te (lo |la |los |las )?(envi[eé]|mand[eé])|ya (te )?(lo |la |los |las )?(envi[eé]|mand[eé])|se (envi[oó]|mand[oó])|fue enviad|qued[oó] enviad|envi[eé] (el|la|los|las|tu|tus))/i.test(output);

let controlEnvio = false;
if (afirmaEnvio && !usoMail) {
  controlEnvio = true;
  output = 'No se envió ningún correo: en esta consulta no se usó la herramienta de envío. '
    + 'Si querés recibir tus consultas anteriores, usá /historial (por ejemplo, /historial 10 o /historial hoy), '
    + 'que las manda por mail tal como quedaron en el registro.';
}

// Control agregado el 30/12/2026: después de cada estimación se agrega, por código, la lista de datos
// que realmente usó TabPFN (entrada_usada). Si el usuario dio un dato y TabPFN no lo usó, se avisa.
// No depende del modelo de lenguaje.
const leer = (o) => {
  if (o == null) return null;
  if (typeof o === 'object') return o;
  try { return JSON.parse(o); } catch (e) {
    const m = String(o).match(/\{[\s\S]*\}/);
    try { return m ? JSON.parse(m[0]) : null; } catch (e2) { return null; }
  }
};
let usada = null, llamoTabpfn = false;
for (const p of pasos) {
  if (!p || !p.action || p.action.tool !== 'estimar_tabpfn') continue;
  llamoTabpfn = true;
  let obs = leer(p.observation);
  if (Array.isArray(obs)) obs = obs[0];
  usada = (obs && obs.entrada_usada) || null;   // vale la última llamada
}
let datosOmitidos = [];
if (usada && !controlEnvio) {
  const vacio = (v) => v === null || v === undefined || v === '';
  const miles = (v) => String(Math.round(Number(v))).replace(/\B(?=(\d{3})+(?!\d))/g, '.');
  const dato = (nombre, v, unidad) => vacio(v) ? null : `${nombre} ${miles(v)}${unidad ? ' ' + unidad : ''}`;
  const presentes = [
    vacio(usada.area) ? null : `área ${usada.area}`,
    vacio(usada.operadora) ? null : `operadora ${usada.operadora}`,
    dato('rama', usada.rama_m, 'm'), dato('etapas', usada.etapas, ''), dato('arena', usada.arena_t, 't'),
    dato('agua', usada.agua_m3, 'm³'), dato('presión', usada.presion_psi, 'psi'),
    vacio(usada.tipo_terminacion) ? null : `terminación ${usada.tipo_terminacion}`,
    vacio(usada.anio_primera_produccion) ? null : `año ${usada.anio_primera_produccion}`,
  ].filter(Boolean);
  const campos = [
    ['operadora', 'operadora', null],
    ['etapas', 'etapas', /\d\s*etapas|etapas\D{0,12}\d/i],
    ['arena', 'arena_t', /\d\s*(t|tn|ton|toneladas|kg)?\.?\s*(de\s+)?arena|arena\D{0,15}\d/i],
    ['agua', 'agua_m3', /\d\s*(m3|m³|metros c[uú]bicos|litros|bbl|barriles)?\s*(de\s+)?agua|agua\D{0,15}\d/i],
    ['presión', 'presion_psi', /presi[oó]n\D{0,25}\d|\d\s*psi/i],
    ['tipo de terminación', 'tipo_terminacion', /plug|pnp|tap[oó]n|camisas|punzad|sleeve/i],
  ];
  const faltan = campos.filter(([, clave]) => vacio(usada[clave])).map(([nombre]) => nombre);
  let mensaje = '';
  try { mensaje = String($('Telegram Trigger').first().json.message.text || ''); } catch (e) {}
  datosOmitidos = campos.filter(([, clave, re]) => re && vacio(usada[clave]) && re.test(mensaje)).map(([nombre]) => nombre);

  output += `\n\nDatos que usó TabPFN: ${presentes.join(', ')}.`;
  if (faltan.length) output += ` Sin dato: ${faltan.join(', ')}.`;
  if (datosOmitidos.length) {
    output += `\nATENCIÓN: en tu mensaje figura ${datosOmitidos.join(', ')}, pero TabPFN no lo usó. `
      + 'Puede que no le haya llegado o que esté fuera del rango aceptado. No uses esta estimación: repetí la consulta.';
  } else {
    output += ' Si algo no coincide con lo que quisiste decir, corregilo y volvé a preguntar.';
  }
}

return [{ json: { output, intermediateSteps: pasos, modelo, control_envio: controlEnvio, datos_omitidos: datosOmitidos }, pairedItem: { item: 0 } }];
