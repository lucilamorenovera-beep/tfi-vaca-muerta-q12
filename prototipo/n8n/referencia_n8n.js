// Etapa 11 — Referencia por área (a) dentro de n8n (nodo Code Tool). Código generado con IA (Claude).
// Mediana de Q12 por área con los 1606 pozos 2016–2025 (misma regla que src/05_referencia.py;
// respaldo con la mediana general si el área tiene < 5 pozos). Tabla calculada desde
// vm/prototipo/datos/pozos_2016_2025.csv (SHA-256 336e811a…).
const REF = {"areas":{"AGUA DEL CAJON":[1,10678.14],"AGUADA CÁNEPA":[12,40284.18],"AGUADA DEL CHAÑAR":[56,30789.44],"AGUADA FEDERAL":[23,29114.25],"AGUILA MORA":[2,36771.13],"AL NORTE DE LA DORSAL":[1,11141.45],"BAJADA DE AÑELO":[7,3060.25],"BAJADA DEL PALO ESTE":[25,43457.87],"BAJADA DEL PALO OESTE":[139,45300.24],"BAJO DEL CHOIQUE - LA INVERNADA":[15,64613.1],"BAJO DEL TORO NORTE":[18,31267.12],"BANDURRIA CENTRO":[23,14300.37],"BANDURRIA NORTE":[4,10852.78],"BANDURRIA SUR":[186,38118.07],"CHIHUIDO DE LA SIERRA NEGRA":[2,11761.42],"CN VII A":[1,10548.47],"COIRON AMARGO SUR ESTE":[28,39182.57],"COIRON AMARGO SUR OESTE":[39,32458.76],"CONFLUENCIA NORTE":[4,65303.56],"CONFLUENCIA SUR":[1,43928.73],"CRUZ DE LORENA":[58,32833.32],"EL TRAPIAL ESTE":[35,30163.99],"LA AMARGA CHICA":[284,34337.07],"LA ANGOSTURA SUR I":[44,41489.81],"LA ANGOSTURA SUR II":[11,43784.28],"LA ESCALONADA":[3,71072.91],"LAS MANADAS":[3,8694.12],"LINDERO ATRAVESADO":[61,30114.76],"LOMA AMARILLA SUR":[4,16752.4],"LOMA CAMPANA":[373,35632.82],"LOMA JARILLOSA ESTE":[6,35358.56],"LOMA LA LATA - SIERRA BARROSA":[4,1324.27],"LOS TOLDOS II ESTE":[8,18838.52],"MATA MORA NORTE":[36,35271.98],"NARAMBUENA":[4,20034.17],"PASO DE LAS BARDAS NORTE":[1,7703.5],"PUESTO PARADA":[14,30192.06],"RINCON DE ARANDA":[24,35922.56],"RIO NEUQUEN":[2,21920.78],"SAN ROQUE":[2,18913.04],"SIERRAS BLANCAS":[42,34263.1]},"mediana_general":35503.6,"n_total":1606,"rama_max":4965.0};
const norm = s => String(s ?? '').normalize('NFKD').replace(/[\u0300-\u036f]/g, '')
  .toUpperCase().replace(/[.,]/g, ' ').replace(/\s+/g, ' ').trim();
let q = query;
if (typeof q === 'string') { try { q = JSON.parse(q); } catch (e) { q = { area: q }; } }
const area_txt = q.area, rama = Number(q.rama_m);
if (!area_txt) return JSON.stringify({ error: 'Falta el área del pozo.', areas_validas: Object.keys(REF.areas) });
const idx = Object.fromEntries(Object.keys(REF.areas).map(a => [norm(a), a]));
let clave = norm(area_txt), area = idx[clave];
if (!area) {
  const cand = Object.entries(idx).filter(([k]) => k.includes(clave) || clave.includes(k)).map(([, v]) => v);
  if (cand.length === 1) area = cand[0];
  else if (cand.length > 1) return JSON.stringify({ error: 'Área ambigua: ' + area_txt, sugerencias: cand });
}
const avisos = [];
const n = area ? REF.areas[area][0] : 0;
let ref;
if (n >= 5) ref = { q12_m3: REF.areas[area][1], metodo: 'mediana de Q12 de los ' + n + ' pozos del área (2016–2025)' };
else ref = { q12_m3: REF.mediana_general, metodo: 'respaldo: mediana general de los ' + REF.n_total + ' pozos (el área tiene ' + n + ' < 5)' };
if (!area) avisos.push('El área «' + area_txt + '» no tiene pozos previos en los datos: la referencia usa la mediana general. En áreas nuevas el modelo no sirve (etapa 10). Áreas válidas: ' + Object.keys(REF.areas).join(', '));
else if (n < 5) avisos.push('El área tiene solo ' + n + ' pozo(s) previos: la referencia usa la mediana general.');
if (!isNaN(rama)) {
  if (rama < 500) return JSON.stringify({ error: 'La rama es menor que 500 m: el modelo es solo para pozos horizontales.' });
  if (rama > REF.rama_max) avisos.push('La rama supera la máxima de los datos (' + REF.rama_max + ' m).');
  if (rama > 4477) avisos.push('Rama mayor que 4477 m: en la prueba, el error en esos pozos fue aproximadamente el doble.');
  ref.q12_por_metro_m3_m = Math.round(ref.q12_m3 / rama * 100) / 100;
}
ref.modelo_elegido_por_la_regla = true;
return JSON.stringify({
  area_usada: area || norm(area_txt), referencia_por_area_a: ref, avisos,
  error_esperado: 'MAE de la referencia por área (a) en la prueba 2024–2025: 13.087 m³. Todos los modelos subestiman los pozos muy productivos y sobrestiman los poco productivos.'
});
