// Etapa 11 — Gráfico de contexto (nodo Code). Código generado con IA (Claude).
// Arma, con las SALIDAS de las herramientas (no con el texto del agente), un histograma del Q12
// observado de los pozos del área (2016–2025) con la estimación de cada modelo y la banda de
// error esperado (± MAE de la prueba 2024–2025). Si no hubo estimación, no envía nada.
const H = {"areas":["AGUA DEL CAJON","AGUADA CÁNEPA","AGUADA DEL CHAÑAR","AGUADA FEDERAL","AGUILA MORA","AL NORTE DE LA DORSAL","BAJADA DE AÑELO","BAJADA DEL PALO ESTE","BAJADA DEL PALO OESTE","BAJO DEL CHOIQUE - LA INVERNADA","BAJO DEL TORO NORTE","BANDURRIA CENTRO","BANDURRIA NORTE","BANDURRIA SUR","CHIHUIDO DE LA SIERRA NEGRA","CN VII A","COIRON AMARGO SUR ESTE","COIRON AMARGO SUR OESTE","CONFLUENCIA NORTE","CONFLUENCIA SUR","CRUZ DE LORENA","EL TRAPIAL ESTE","LA AMARGA CHICA","LA ANGOSTURA SUR I","LA ANGOSTURA SUR II","LA ESCALONADA","LAS MANADAS","LINDERO ATRAVESADO","LOMA AMARILLA SUR","LOMA CAMPANA","LOMA JARILLOSA ESTE","LOMA LA LATA - SIERRA BARROSA","LOS TOLDOS II ESTE","MATA MORA NORTE","NARAMBUENA","PASO DE LAS BARDAS NORTE","PUESTO PARADA","RINCON DE ARANDA","RIO NEUQUEN","SAN ROQUE","SIERRAS BLANCAS"],"h":[[0,0,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],[0,0,0,0,2,1,1,2,4,1,0,1,0,0,0,0,0,0,0,0,0],[0,0,1,4,12,10,13,2,8,2,4,0,0,0,0,0,0,0,0,0,0],[2,1,2,4,1,2,5,1,3,0,1,0,0,0,1,0,0,0,0,0,0],[0,0,0,0,0,0,1,0,1,0,0,0,0,0,0,0,0,0,0,0,0],[0,0,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],[4,2,0,0,0,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],[0,1,0,0,0,1,3,5,4,4,2,1,2,1,0,0,0,0,0,0,1],[0,0,0,2,4,8,12,24,19,13,16,13,14,5,5,1,0,2,0,0,1],[0,1,0,0,1,0,1,0,0,1,1,0,3,2,2,0,0,0,2,0,1],[0,0,1,6,1,0,5,3,2,0,0,0,0,0,0,0,0,0,0,0,0],[2,7,6,3,2,0,1,2,0,0,0,0,0,0,0,0,0,0,0,0,0],[0,2,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],[1,1,7,7,8,21,25,37,27,27,15,4,5,1,0,0,0,0,0,0,0],[0,1,0,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],[0,0,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],[0,1,0,0,3,5,2,5,8,0,1,0,1,1,1,0,0,0,0,0,0],[1,0,0,0,7,6,11,8,3,3,0,0,0,0,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,0,0,0,1,1,0,0,0,1,0,0,0,0,1],[0,0,0,0,0,0,0,0,1,0,0,0,0,0,0,0,0,0,0,0,0],[0,0,3,0,6,13,11,9,8,2,1,1,1,1,0,2,0,0,0,0,0],[0,0,2,3,8,4,4,4,3,2,4,0,1,0,0,0,0,0,0,0,0],[0,2,6,25,41,34,40,45,29,23,18,8,5,5,3,0,0,0,0,0,0],[0,0,1,1,1,3,5,10,10,4,2,5,2,0,0,0,0,0,0,0,0],[0,0,0,0,0,1,1,3,1,2,0,1,0,1,0,1,0,0,0,0,0],[0,0,0,1,0,0,0,0,0,0,0,0,0,0,2,0,0,0,0,0,0],[0,2,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],[0,0,3,2,7,18,11,7,5,3,2,1,0,0,1,1,0,0,0,0,0],[0,0,2,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],[1,0,26,44,38,34,40,37,39,35,27,15,15,9,6,4,1,0,2,0,0],[0,0,0,1,0,0,2,2,0,0,1,0,0,0,0,0,0,0,0,0,0],[3,0,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],[2,0,1,2,1,0,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0],[0,0,1,1,5,6,4,6,3,5,2,1,1,0,1,0,0,0,0,0,0],[0,0,1,1,1,0,0,0,1,0,0,0,0,0,0,0,0,0,0,0,0],[0,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],[1,1,1,2,1,1,3,3,0,0,0,0,1,0,0,0,0,0,0,0,0],[1,0,1,2,3,1,3,3,3,3,2,2,0,0,0,0,0,0,0,0,0],[0,0,0,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],[0,0,0,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],[0,1,1,5,0,4,12,6,5,2,1,1,3,1,0,0,0,0,0,0,0]],"n":[1,12,56,23,2,1,7,25,139,15,18,23,4,186,2,1,28,39,4,1,58,35,284,44,11,3,3,61,4,373,6,4,8,36,4,1,14,24,2,2,42],"todos":[18,24,72,121,156,174,217,225,187,132,101,55,54,27,22,10,1,2,4,0,4]}; // conteos por área en intervalos de 5000 m³ (el último: ≥ 100.000)
const MAE = { ref: 13087, tabpfn: 10488 };
const pasos = $('Asistente TFI').first().json.intermediateSteps || [];
const leer = o => { if (o == null) return null; if (typeof o === 'object') return o;
  try { return JSON.parse(o); } catch (e) { const m = String(o).match(/\{[\s\S]*\}/); try { return m ? JSON.parse(m[0]) : null; } catch (e2) { return null; } } };
let ref = null, tab = null;
for (const p of pasos) {
  const tool = p.action?.tool, obs = leer(p.observation);
  if (!obs) continue;
  const o = Array.isArray(obs) ? obs[0] : obs;
  if (tool === 'estimar_referencia' && o.referencia_por_area_a) ref = o;
  if (tool === 'estimar_tabpfn' && o.tabpfn_a) tab = o;
}
if (!ref && !tab) return [];
const area = (ref?.area_usada || tab?.entrada_usada?.area || '').toUpperCase();
const ia = H.areas.indexOf(area);
const propia = ia >= 0 && H.n[ia] >= 5;
const cuentas = propia ? H.h[ia] : H.todos;
const total = cuentas.reduce((x, y) => x + y, 0);
const ambito = propia ? `los ${total} pozos de ${area}` : `los ${total} pozos de Vaca Muerta (el área tiene menos de 5)`;
const ANCHO = 5000, TOPE = 100000;
const nb = TOPE / ANCHO + 1;
const etiqueta = i => i === nb - 1 ? '≥100' : `${i * 5}–${i * 5 + 5}`;
const bin = v => Math.min(nb - 1, Math.max(0, Math.floor(v / ANCHO)));
const labels = [...Array(nb).keys()].map(etiqueta);
// Pozos parecidos (nodo «Pozos parecidos»): se resaltan dentro de las barras del área
let par = [], parInfo = null;
try { parInfo = $('Pozos parecidos').first().json; par = parInfo.parecidos || []; } catch (e) { par = []; }
// Escala lineal oculta, alineada con los intervalos, para ubicar líneas y pozos en su valor exacto
const XMAX = nb * ANCHO;
const xv = v => Math.min(XMAX - ANCHO / 2, Math.max(0, v));
const fmt = v => Math.round(v / 100) * 100 >= 1000 ? (Math.round(v / 100) * 100).toString().replace(/\B(?=(\d{3})+(?!\d))/g, '.') : String(Math.round(v));
const ann = [];
const banda = (c, mae, color) => ann.push({ type: 'box', xScaleID: 'x-lin', yScaleID: 'y-axis-0',
  xMin: xv(c - mae), xMax: xv(c + mae), backgroundColor: color, borderWidth: 0 });
const linea = (c, color, texto, pos, yAdj) => ann.push({ type: 'line', mode: 'vertical', scaleID: 'x-lin', value: xv(c),
  borderColor: color, borderWidth: 3, label: { enabled: true, content: texto, position: pos, yAdjust: yAdj, backgroundColor: color, fontSize: 12 } });
const qRef = ref?.referencia_por_area_a?.q12_m3, qTab = tab?.tabpfn_a?.q12_m3;
if (qTab) banda(qTab, MAE.tabpfn, 'rgba(230,126,34,0.12)'); else if (qRef) banda(qRef, MAE.ref, 'rgba(41,128,185,0.12)');
// Si las dos estimaciones quedan muy cerca, las etiquetas se separan en altura
if (qRef) linea(qRef, 'rgba(41,128,185,1)', `Referencia: ${fmt(qRef)} m³`, 'top', 6);
if (qTab) linea(qTab, 'rgba(211,84,0,1)', `TabPFN: ${fmt(qTab)} m³`, 'top', 34);
// Pozos parecidos: triángulos verdes en su Q12 exacto, apoyados sobre la barra de su intervalo
const maxC = Math.max(...cuentas, 1), paso = maxC * 0.07, apilados = {};
const puntos = par.map(p => { const i = bin(p.q12_m3); apilados[i] = (apilados[i] || 0) + 1;
  return { x: xv(p.q12_m3), y: cuentas[i] + paso * apilados[i] }; });
const ymax = Math.ceil((Math.max(maxC, ...puntos.map(p => p.y)) + paso * 2) / 10) * 10;
const datasets = [{ type: 'bar', label: 'Pozos del área', data: cuentas, backgroundColor: 'rgba(127,140,141,0.5)', xAxisID: 'x-axis-0' }];
if (puntos.length) datasets.push({ type: 'line', label: 'Pozos de diseño parecido (Q12 real)', data: puntos, xAxisID: 'x-lin',
  showLine: false, fill: false, pointStyle: 'triangle', pointRotation: 180, pointRadius: 11,
  pointBackgroundColor: 'rgba(30,132,73,1)', pointBorderColor: 'white', pointBorderWidth: 1.5 });
const chart = { type: 'bar', data: { labels, datasets },
  options: { legend: { display: true, position: 'bottom', labels: { usePointStyle: true } },
    title: { display: true, fontSize: 15, text: [`Q12 observado de ${ambito} (2016–2025)`, 'y la estimación para el pozo consultado'] },
    scales: { xAxes: [{ id: 'x-axis-0', scaleLabel: { display: true, labelString: 'Q12 (miles de m³)' }, gridLines: { display: false } },
                      { id: 'x-lin', type: 'linear', display: false, ticks: { min: 0, max: XMAX }, gridLines: { display: false } }],
              yAxes: [{ id: 'y-axis-0', scaleLabel: { display: true, labelString: 'Cantidad de pozos' }, ticks: { beginAtZero: true, precision: 0, max: ymax } }] },
    annotation: { drawTime: 'afterDatasetsDraw', annotations: ann } } };
const miles = v => String(v).replace(/\B(?=(\d{3})+(?!\d))/g, '.');
const banda_txt = qTab ? `TabPFN ± ${miles(MAE.tabpfn)} m³` : `referencia ± ${miles(MAE.ref)} m³`;
const corto = op => String(op ?? '').replace(/\b(S\.?A\.?|S\.?R\.?L\.?|LTD|LLC|EXPLORATION|ARGENTINA)\b\.?/gi, '')
  .replace(/\s+/g, ' ').trim().slice(0, 28);
const lineaPar = p => `- ${p.anio} · ${corto(p.operadora)} · rama ${miles(Math.round(p.rama_m))} m → ${miles(Math.round(p.q12_m3))} m³`;
const base = `Barras: Q12 observado de ${ambito}. Líneas: estimaciones. Zona sombreada: ${banda_txt}, el error medio (MAE) en la prueba 2024–2025.`;
const bloquePar = par.length ? `\n\nEn verde, los ${par.length} pozos reales de diseño más parecido, con su Q12 observado (sirven para comparar, no son una predicción):\n${par.map(lineaPar).join('\n')}` : '';
let conMail = false;
try { const sd = $getWorkflowStaticData('global'); conMail = !!(sd.correos || {})[$('Control de acceso').first().json.usuario]; } catch (e) { conMail = false; }
const nota = par.length ? (conMail ? '\n\nLa lista detallada de estos pozos también te llega por mail.'
  : '\n\nLa lista detallada de estos pozos te llega por mail si lo activás con /mail tu@correo.com') : '';
// Telegram admite hasta 1024 caracteres en el pie de una foto: si no entra la lista, va solo el rango.
let caption = base + bloquePar + nota;
if (caption.length > 1000) caption = base + (par.length ? ` En verde: los ${par.length} pozos de diseño más parecido (Q12 observado de ${miles(Math.round(parInfo.q12_min))} a ${miles(Math.round(parInfo.q12_max))} m³).` : '') + nota;
const caption_mail = base + (par.length ? ` En verde: los ${par.length} pozos de diseño más parecido (Q12 observado de ${miles(Math.round(parInfo.q12_min))} a ${miles(Math.round(parInfo.q12_max))} m³; el detalle está más abajo).` : '');
return [{ json: { chat_id: $('Control de acceso').first().json.chat_id, caption, caption_mail,
  quickchart: { chart, width: 800, height: 450, backgroundColor: 'white', version: '2' } }, pairedItem: { item: 0 } }];
