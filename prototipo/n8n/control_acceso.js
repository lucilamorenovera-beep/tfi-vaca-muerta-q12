// Etapa 11 — Control de acceso del bot (nodo Code). Código generado con IA (Claude).
// Usuarios y claves: se leen de la Google Sheets «TFI Vaca Muerta - Usuarios del bot» (hoja «Usuarios»,
// columnas usuario, clave, nombre, activo) en el nodo «Leer usuarios». Agregar una fila da acceso;
// borrarla o poner activo = no lo quita (también corta las sesiones abiertas de ese usuario).
const USUARIOS = {};
for (const f of $('Leer usuarios').all().map(i => i.json)) {
  const u = String(f.usuario ?? '').trim().toLowerCase();
  const clave = String(f.clave ?? '').trim();
  const activo = !/^(no|false|0)$/i.test(String(f.activo ?? 'si').trim());
  if (u && clave && activo) USUARIOS[u] = clave;
}
const HORAS_SESION = 12, MAX_INTENTOS = 5, MINUTOS_BLOQUEO = 15;

const PRESENTACION =
  'Hola. Soy un agente de inteligencia artificial: el asistente del Trabajo Final Integrador de ' +
  'Lucila Moreno (Diplomatura en IA, FI–UNCuyo).\n\n' +
  'Mi función es estimar cuánto petróleo producirá un pozo horizontal nuevo de Vaca Muerta en sus ' +
  'primeros 12 meses (Q12, en m³), con los modelos del trabajo, y responder preguntas sobre el TFI. ' +
  'Para estimar necesito al menos el área y la longitud de la rama horizontal.\n\n' +
  'Es un prototipo académico: las estimaciones son para planificación y requieren supervisión humana.\n\n' +
  'Comandos: /ayuda, /ejemplo, /areas, /mail y /historial.';
const COMO_ENTRAR = 'Para usarme necesitás usuario y clave. Escribí:\n/ingresar usuario clave\n' +
  '(borro ese mensaje para que la clave no quede en el chat).';

const sd = $getWorkflowStaticData('global');
sd.sesiones = sd.sesiones || {};
sd.intentos = sd.intentos || {};
const item = $('Telegram Trigger').first().json;
const m = item.message || {};
const chat = String(m.chat?.id ?? '');
let texto = String(m.text ?? '').trim();
const ahora = Date.now();
const salida = (permitido, respuesta, borrar = false, evento = 'presentacion', usuario = '') =>
  [{ json: { ...item, permitido, respuesta, borrar, evento, usuario, chat_id: chat, message_id: m.message_id }, pairedItem: { item: 0 } }];

// Cerrar sesión
if (/^\/salir\b/i.test(texto)) {
  const quien = sd.sesiones[chat]?.usuario || '';
  delete sd.sesiones[chat];
  return salida(false, 'Cerraste la sesión. ' + COMO_ENTRAR, false, 'salir', quien);
}

// Comandos de ayuda: responden al instante, sin pasar por el agente (no requieren sesión)
const AYUDA = "Cómo usarme:\n- Escribime el pozo en lenguaje natural. Necesito al menos el área y la longitud de la rama horizontal (m). Si los tenés, sumá operadora, etapas de fractura, arena (t), agua (m³), presión máxima (psi) y tipo de terminación.\n- Te respondo con la referencia por área (modelo elegido por la regla del TFI) y, si está disponible, TabPFN, con el error esperado, los avisos, pozos reales parecidos y un gráfico.\n- También podés preguntarme sobre el trabajo: datos, modelos, resultados y limitaciones.\n- Pedime los datos de un pozo de la base con su número, por ejemplo: «dame la información del pozo 165360».\n\nComandos:\n/ayuda - esta ayuda\n/ejemplo - preguntas de ejemplo\n/areas - áreas válidas\n/mail tu@correo.com - recibir también las respuestas por mail (/mail no para dejar de recibirlas)\n/historial - te mando por mail tus últimas 10 consultas (/historial 20 o /historial hoy)\n/ingresar usuario clave - iniciar sesión\n/salir - cerrar sesión";
const EJEMPLO = "Ejemplos de preguntas:\n- ¿Cuánto produciría en el primer año un pozo de YPF en Loma Campana con una rama de 3000 m, 48 etapas y 9000 t de arena?\n- Estimá un pozo en Bandurria Sur de 3500 m de rama, 55 etapas, 12000 t de arena y 70000 m³ de agua, terminación tapón disparo.\n- ¿Qué pasa si la rama es de 5000 m?\n- ¿Por qué se usó una partición por año y no una aleatoria?\n- ¿En qué pozos el modelo no sirve?";
const AREAS = "Áreas con pozos en los datos 2016–2025 (cantidad de pozos):\n- LOMA CAMPANA (373)\n- LA AMARGA CHICA (284)\n- BANDURRIA SUR (186)\n- BAJADA DEL PALO OESTE (139)\n- LINDERO ATRAVESADO (61)\n- CRUZ DE LORENA (58)\n- AGUADA DEL CHAÑAR (56)\n- LA ANGOSTURA SUR I (44)\n- SIERRAS BLANCAS (42)\n- COIRON AMARGO SUR OESTE (39)\n- MATA MORA NORTE (36)\n- EL TRAPIAL ESTE (35)\n- COIRON AMARGO SUR ESTE (28)\n- BAJADA DEL PALO ESTE (25)\n- RINCON DE ARANDA (24)\n- BANDURRIA CENTRO (23)\n- AGUADA FEDERAL (23)\n- BAJO DEL TORO NORTE (18)\n- BAJO DEL CHOIQUE - LA INVERNADA (15)\n- PUESTO PARADA (14)\n- AGUADA CÁNEPA (12)\n- LA ANGOSTURA SUR II (11)\n- LOS TOLDOS II ESTE (8)\n- BAJADA DE AÑELO (7)\n- LOMA JARILLOSA ESTE (6)\n- BANDURRIA NORTE (4) *\n- LOMA AMARILLA SUR (4) *\n- LOMA LA LATA - SIERRA BARROSA (4) *\n- NARAMBUENA (4) *\n- CONFLUENCIA NORTE (4) *\n- LAS MANADAS (3) *\n- LA ESCALONADA (3) *\n- AGUILA MORA (2) *\n- SAN ROQUE (2) *\n- RIO NEUQUEN (2) *\n- CHIHUIDO DE LA SIERRA NEGRA (2) *\n- AGUA DEL CAJON (1) *\n- AL NORTE DE LA DORSAL (1) *\n- CN VII A (1) *\n- CONFLUENCIA SUR (1) *\n- PASO DE LAS BARDAS NORTE (1) *\n\n* Menos de 5 pozos: la referencia usa la mediana general y las estimaciones son menos confiables.";
const quienEs = sd.sesiones[chat]?.usuario || '';
if (/^\/ayuda\b/i.test(texto)) return salida(false, AYUDA, false, 'ayuda', quienEs);
if (/^\/ejemplo\b/i.test(texto)) return salida(false, EJEMPLO, false, 'ejemplo', quienEs);
if (/^\/areas\b/i.test(texto)) return salida(false, AREAS, false, 'areas', quienEs);

// Comando /mail: guarda el correo del usuario para enviarle las respuestas (requiere sesión)
if (/^\/mail\b/i.test(texto)) {
  const ses = sd.sesiones[chat];
  if (!(ses && ses.hasta > ahora && USUARIOS[ses.usuario])) return salida(false, 'Para configurar el mail primero iniciá sesión. ' + COMO_ENTRAR, false, 'mail_sin_sesion');
  sd.correos = sd.correos || {};
  const arg = texto.replace(/^\/mail(@\S+)?/i, '').trim();
  if (!arg) return salida(false, sd.correos[ses.usuario] ? `Tus respuestas se envían también a ${sd.correos[ses.usuario]}. Para dejar de recibirlas escribí /mail no.` : 'Para recibir las respuestas también por mail escribí /mail tu@correo.com', false, 'mail_consulta', ses.usuario);
  if (/^(no|baja|stop)$/i.test(arg)) { delete sd.correos[ses.usuario]; return salida(false, 'Listo: ya no te envío las respuestas por mail.', false, 'mail_baja', ses.usuario); }
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(arg)) return salida(false, 'Ese correo no parece válido. Ejemplo: /mail tu@correo.com', false, 'mail_invalido', ses.usuario);
  sd.correos[ses.usuario] = arg.toLowerCase();
  const yaConsulto = !!(sd.ultimas || {})[ses.usuario];
  return salida(false, `Listo: desde ahora te envío cada respuesta también a ${arg.toLowerCase()}.` +
    (yaConsulto ? ' Ahora mismo te mando tu última consulta, con el gráfico y la tabla de pozos parecidos.' : '') +
    ' La primera vez revisá las pestañas Notificaciones o Spam. Para dejar de recibirlas escribí /mail no.', false, 'mail_registrado', ses.usuario);
}

// Pedido de historial en lenguaje natural (agregado el 02/12/2026, prueba 22): se trata igual que /historial,
// sin pasar por el modelo de lenguaje, para que las consultas se manden tal como quedaron en el registro.
if (!texto.startsWith('/')) {
  const pideConsultas = /((últimas?|ultimas?|anteriores|previas|mis)\b.*\bconsultas\b)|(\bconsultas\b.*\b(anteriores|previas|de hoy|que (te )?hice|hechas|antes))/i.test(texto);
  const pideHistorial = /^(dame |mandame |enviame |envíame |quiero |pasame )?(mi |el )?historial( de consultas)?[.!?]*$/i.test(texto);
  if (pideConsultas || pideHistorial) {
    const cuantas = (texto.match(/(\d+)\s+consultas/i) || [])[1];
    texto = ('/historial ' + (/\bhoy\b/i.test(texto) ? 'hoy' : (cuantas || ''))).trim();
  }
}

// Comando /historial: manda por mail las últimas consultas del usuario, leídas de la planilla Registro
// (nodos «¿Pidió historial?», «Leer registro» y «Preparar historial»; no pasa por el modelo de lenguaje)
if (/^\/historial\b/i.test(texto)) {
  const ses = sd.sesiones[chat];
  if (!(ses && ses.hasta > ahora && USUARIOS[ses.usuario])) return salida(false, 'Para pedir el historial primero iniciá sesión. ' + COMO_ENTRAR, false, 'historial_sin_sesion');
  const correo = (sd.correos || {})[ses.usuario];
  if (!correo) return salida(false, 'El historial se envía por mail. Primero registrá tu correo con /mail tu@correo.com y después escribí /historial.', false, 'historial_sin_mail', ses.usuario);
  const arg = texto.replace(/^\/historial(@\S+)?/i, '').trim().toLowerCase();
  let pedido;
  if (arg === 'hoy') pedido = { hoy: true };
  else if (!arg) pedido = { n: 10 };
  else if (/^\d+$/.test(arg) && Number(arg) >= 1) pedido = { n: Math.min(Number(arg), 50) };
  else return salida(false, 'Formato: /historial (últimas 10), /historial 20 (hasta 50) o /historial hoy.', false, 'historial_formato', ses.usuario);
  const desc = pedido.hoy ? 'tus consultas de hoy' : `tus últimas ${pedido.n} consultas`;
  const out = salida(false, `Te mando a ${correo} ${desc}, tal como quedaron en el registro (pregunta y respuesta, sin gráficos).`, false, 'historial', ses.usuario);
  out[0].json.historial = pedido;
  return out;
}

// Intento de ingreso
const ingreso = texto.match(/^\/(ingresar|login)(?:@\S+)?\s+(\S+)\s+(\S+)\s*$/i);
if (ingreso || /^\/(ingresar|login)\b/i.test(texto)) {
  const it = sd.intentos[chat] || { n: 0, hasta: 0 };
  if (it.hasta > ahora) {
    const min = Math.ceil((it.hasta - ahora) / 60000);
    return salida(false, `Demasiados intentos fallidos. Probá de nuevo en ${min} minuto(s).`, true, 'ingreso_bloqueado');
  }
  if (!ingreso) return salida(false, 'Formato: /ingresar usuario clave', true, 'ingreso_formato');
  const usuario = ingreso[2].toLowerCase(), clave = ingreso[3];
  if (USUARIOS[usuario] && USUARIOS[usuario] === clave) {
    sd.sesiones[chat] = { usuario, hasta: ahora + HORAS_SESION * 3600000 };
    delete sd.intentos[chat];
    return salida(false, `Acceso concedido, ${usuario}. La sesión dura ${HORAS_SESION} horas; para cerrarla escribí /salir.\n\n` +
      'Contame el pozo que querés estimar (área y longitud de la rama, y si los tenés: operadora, etapas, arena, agua, presión y tipo de terminación) o preguntame sobre el trabajo.', true, 'ingreso_ok', usuario);
  }
  it.n += 1;
  if (it.n >= MAX_INTENTOS) { it.hasta = ahora + MINUTOS_BLOQUEO * 60000; it.n = 0; }
  sd.intentos[chat] = it;
  return salida(false, 'Usuario o clave incorrectos.', true, 'ingreso_fallido', usuario);
}

// Sesión vigente: pasa al agente
const s = sd.sesiones[chat];
if (s && s.hasta > ahora && USUARIOS[s.usuario]) return salida(true, '', false, 'consulta', s.usuario);
if (s && s.hasta > ahora) {
  delete sd.sesiones[chat];
  return salida(false, 'Tu acceso fue desactivado. ' + COMO_ENTRAR, false, 'acceso_desactivado', s.usuario);
}
if (s) delete sd.sesiones[chat];

// Sin sesión: presentación y cómo entrar (incluye «hola» y /start)
const vencida = s ? 'Tu sesión venció. ' : '';
return salida(false, vencida + PRESENTACION + '\n\n' + COMO_ENTRAR, false, s ? 'sesion_vencida' : 'presentacion');
