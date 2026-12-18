// Etapa 11 — Pozos parecidos (nodo Code, paso determinístico después de la respuesta).
// Sus resultados se resaltan en el gráfico de contexto y la lista completa va en el mail.
// Código generado con IA (Claude). Lee los 1606 pozos 2016–2025 de la planilla «TFI Vaca Muerta -
// Pozos 2016-2025» (nodo «Leer pozos»), toma el diseño del pozo de las entradas y salidas de las
// herramientas del agente y devuelve los 5 pozos más parecidos del mismo área (si tiene al menos
// 5 pozos; si no, de todos) con su Q12 OBSERVADO. Distancia euclídea sobre variables estandarizadas
// (desvíos de 2016–2025): rama, etapas por 1000 m, arena por metro, agua por metro y año; solo se
// usan las variables conocidas del pozo consultado. No pasa por el modelo de lenguaje.
const ESCALA = { rama_m: 696.1, etapas_1000: 2.92, arena_m: 0.642, agua_m: 5.457, anio: 2.6 };
const norm = s => String(s ?? '').normalize('NFKD').replace(/[̀-ͯ]/g, '')
  .toUpperCase().replace(/[.,]/g, ' ').replace(/\s+/g, ' ').trim();
const num = v => (v === null || v === undefined || v === '' || isNaN(Number(v))) ? null : Number(v);
const leer = o => { if (o == null) return null; if (typeof o === 'object') return o;
  try { return JSON.parse(o); } catch (e) { const m = String(o).match(/\{[\s\S]*\}/); try { return m ? JSON.parse(m[0]) : null; } catch (e2) { return null; } } };

// 1. Diseño del pozo consultado (prioridad: lo que usó TabPFN; si no, lo que se le pidió; si no, la referencia)
const pasos = $('Asistente TFI').first().json.intermediateSteps || [];
let pozo = null, areaRef = null;
for (const p of pasos) {
  const tool = p.action?.tool;
  let obs = leer(p.observation); if (Array.isArray(obs)) obs = obs[0];
  let inp = leer(p.action?.toolInput); if (inp && inp.pozo) inp = leer(inp.pozo); if (inp && inp.input && !inp.rama_m) inp = leer(inp.input);
  if (tool === 'estimar_tabpfn') {
    if (obs && obs.entrada_usada) pozo = { ...obs.entrada_usada, anio: obs.entrada_usada.anio_primera_produccion };
    else if (inp && !pozo) pozo = inp;
  }
  if (tool === 'estimar_referencia') {
    if (obs && obs.area_usada) areaRef = obs.area_usada;
    if (inp && !pozo) pozo = inp;
  }
}
// Sin rama no se pueden buscar parecidos, pero el gráfico igual se arma si hubo estimación.
const chat_id = $('Control de acceso').first().json.chat_id;
if (!pozo || !num(pozo.rama_m)) return [{ json: { chat_id, texto: '', parecidos: [] }, pairedItem: { item: 0 } }];
const rama = num(pozo.rama_m);

// 2. Pozos de la planilla
const filas = $('Leer pozos').all().map(i => i.json).filter(f => num(f.rama_m) && num(f.q12_m3));
if (!filas.length) return [{ json: { chat_id, texto: '', parecidos: [] }, pairedItem: { item: 0 } }];
const areaQ = norm(areaRef || pozo.area);
const delArea = filas.filter(f => norm(f.area) === areaQ);
const base = delArea.length >= 5 ? delArea : filas;

// 3. Distancia
const etapas = num(pozo.etapas), arena = num(pozo.arena_t), agua = num(pozo.agua_m3), anio = num(pozo.anio) ?? 2026;
const obj = { rama_m: rama, etapas_1000: etapas ? etapas / rama * 1000 : null,
  arena_m: arena ? arena / rama : null, agua_m: agua ? agua / rama : null, anio };
const feat = f => { const r = num(f.rama_m); return { rama_m: r, etapas_1000: num(f.etapas) ? num(f.etapas) / r * 1000 : null,
  arena_m: num(f.arena_t) ? num(f.arena_t) / r : null, agua_m: num(f.agua_m3) ? num(f.agua_m3) / r : null, anio: num(f.anio) }; };
const usadas = Object.keys(obj).filter(k => obj[k] !== null);
const dist = f => { const x = feat(f); let s = 0, n = 0;
  for (const k of usadas) { if (x[k] === null) continue; s += ((x[k] - obj[k]) / ESCALA[k]) ** 2; n++; }
  return n ? Math.sqrt(s / n) : Infinity; };
const top = base.map(f => ({ f, d: dist(f) })).filter(x => isFinite(x.d)).sort((a, b) => a.d - b.d).slice(0, 5).map(x => x.f);
if (!top.length) return [{ json: { chat_id, texto: '', parecidos: [] }, pairedItem: { item: 0 } }];

// 4. Mensaje
const miles = v => String(Math.round(num(v))).replace(/\B(?=(\d{3})+(?!\d))/g, '.');
const nombres = { rama_m: 'rama', etapas_1000: 'etapas por metro', arena_m: 'arena por metro', agua_m: 'agua por metro', anio: 'año' };
const qs = top.map(f => num(f.q12_m3)).sort((a, b) => a - b);
const ambito = delArea.length >= 5 ? `del área ${delArea[0].area}` : 'de toda la formación (el área tiene menos de 5 pozos)';
const lineas = top.map(f => `- ${f.anio} · ${f.operadora} · rama ${miles(f.rama_m)} m` +
  (num(f.etapas) ? ` · ${f.etapas} etapas` : '') + (num(f.arena_t) ? ` · ${miles(f.arena_t)} t de arena` : '') +
  ` → Q12 observado: ${miles(f.q12_m3)} m³ (pozo ${f.idpozo})`);
const texto = `Pozos reales parecidos ${ambito}, comparados por ${usadas.map(k => nombres[k]).join(', ')}:\n` +
  lineas.join('\n') +
  `\n\nRango de Q12 observado de estos 5 pozos: ${miles(qs[0])} a ${miles(qs[qs.length - 1])} m³. ` +
  'Son pozos reales con diseño parecido y su producción observada: sirven para comparar, no son una predicción. ' +
  'Fuente: Secretaría de Energía (CC BY 4.0).';
return [{ json: { chat_id, texto, ambito_area: delArea.length >= 5,
  parecidos: top.map(f => ({ idpozo: f.idpozo, anio: num(f.anio), area: f.area, operadora: f.operadora, rama_m: num(f.rama_m),
    etapas: num(f.etapas), arena_t: num(f.arena_t), agua_m3: num(f.agua_m3), q12_m3: num(f.q12_m3) })),
  consultado: { area: areaRef || pozo.area || '', anio: num(pozo.anio), operadora: pozo.operadora || '', rama_m: rama,
    etapas, arena_t: arena, agua_m3: agua },
  comparado_por: usadas.map(k => nombres[k]), ambito_texto: ambito,
  q12_min: qs[0], q12_max: qs[qs.length - 1] }, pairedItem: { item: 0 } }];
