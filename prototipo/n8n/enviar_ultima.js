// Etapa 11 — Enviar la última consulta al activar /mail (nodo Code). Código generado con IA (Claude).
// Si el usuario acaba de registrar su correo con /mail y ya había hecho una consulta, le envía por mail
// esa última consulta completa (la guardó el nodo «Preparar mail»), sin tener que repetirla.
const ctl = $('Control de acceso').first().json;
if (ctl.evento !== 'mail_registrado') return [];
const sd = $getWorkflowStaticData('global');
const ult = (sd.ultimas || {})[ctl.usuario];
const correo = (sd.correos || {})[ctl.usuario];
if (!ult || !correo) return [];
return [{ json: { brevo: { sender: { name: 'Asistente TFI Vaca Muerta', email: 'TU_CORREO@ejemplo.com' },
  to: [{ email: correo }], subject: ult.subject, htmlContent: ult.html } }, pairedItem: { item: 0 } }];
