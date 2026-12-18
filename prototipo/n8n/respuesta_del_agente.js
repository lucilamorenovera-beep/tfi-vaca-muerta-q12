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

return [{ json: { output, intermediateSteps: pasos, modelo, control_envio: controlEnvio }, pairedItem: { item: 0 } }];
