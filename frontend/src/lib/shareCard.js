// Erzeugt ein Teilen-Bild (PNG, 1080 × 1350) eines Steckbriefs: Name, Eckdaten, Aromarose,
// Deine Note und Deine letzte Notiz. Alles im Browser, ohne Server.
import { AROMAS, PROPS, euro } from './api.js';

const W = 1080, H = 1350;
const C = { bg: '#f6f1e7', card: '#fffdf8', ink: '#2b1d14', soft: '#6b5646', line: '#e6dccb', head: '#3b2a1f', accent: '#b5542a', you: '#2f6f8f' };

const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);

function wrap(text, max, lines) {
  const words = String(text ?? '').split(/\s+/).filter(Boolean);
  const out = [];
  let cur = '';
  for (const w of words) {
    if ((cur + ' ' + w).trim().length > max) {
      out.push(cur.trim());
      cur = w;
      if (out.length === lines) break;
    } else cur += ' ' + w;
  }
  if (out.length < lines && cur.trim()) out.push(cur.trim());
  if (out.length === lines && words.join(' ').length > out.join(' ').length) out[lines - 1] = out[lines - 1].replace(/.{0,2}$/, '…');
  return out;
}

function rose(values, mine, cx, cy, r) {
  const ang = (i) => ((i * 30 - 15 - 90) * Math.PI) / 180;
  const pt = (a, rad) => [cx + rad * Math.cos(a), cy + rad * Math.sin(a)];
  let svg = '';
  for (const ring of [2, 4, 6, 8]) svg += `<circle cx="${cx}" cy="${cy}" r="${(r * ring) / 8}" fill="none" stroke="${C.line}" stroke-width="2"/>`;
  AROMAS.forEach((a, i) => {
    const [x, y] = pt(ang(i), r);
    svg += `<line x1="${cx}" y1="${cy}" x2="${x}" y2="${y}" stroke="${C.line}" stroke-width="1.5"/>`;
  });
  if (values) {
    AROMAS.forEach((a, i) => {
      const rad = (r * (values[a.key] ?? 0)) / 8;
      if (rad <= 0) return;
      const [x0, y0] = pt(ang(i), rad);
      const [x1, y1] = pt(ang(i + 1), rad);
      svg += `<path d="M${cx} ${cy}L${x0} ${y0}A${rad} ${rad} 0 0 1 ${x1} ${y1}Z" fill="${a.color}" fill-opacity="0.88" stroke="#fff" stroke-width="2"/>`;
    });
  }
  if (mine) {
    let d = '';
    AROMAS.forEach((a, i) => {
      const rad = (r * (mine[a.key] ?? 0)) / 8;
      const [x0, y0] = pt(ang(i), rad);
      const [x1, y1] = pt(ang(i + 1), rad);
      d += `${i ? 'L' : 'M'}${x0} ${y0}A${rad} ${rad} 0 0 1 ${x1} ${y1}`;
    });
    svg += `<path d="${d}Z" fill="none" stroke="${C.you}" stroke-width="6"/>`;
  }
  AROMAS.forEach((a, i) => {
    const mid = (ang(i) + ang(i + 1)) / 2;
    const [x, y] = pt(mid, r + 44);
    svg += `<text x="${x}" y="${y + 10}" text-anchor="middle" font-size="28" fill="${C.soft}">${esc(a.label)}</text>`;
  });
  return svg;
}

function buildSvg(d, mine, hasImage) {
  const snap = d.snapshot ?? {};
  const c = d.cigar ?? {};
  const textX = hasImage ? 330 : 70;
  const titleLines = wrap(d.name, hasImage ? 26 : 34, 2);
  const sub = [c.format_name, c.ring_gauge && c.length_cm ? `${c.ring_gauge} × ${c.length_cm} cm` : null, c.country].filter(Boolean).join(' · ');
  const strength = snap.props?.staerke;
  const chips = [
    d.my_rating ? `★ ${String(d.my_rating).replace('.', ',')}/10 bei mir` : null,
    snap.price_single != null ? euro(snap.price_single) : null,
    strength ? `Stärke ${strength}/8` : null,
    d.sessions ? `${d.sessions}× geraucht` : null
  ].filter(Boolean);
  const top = snap.aromas
    ? AROMAS.filter((a) => snap.aromas[a.key] != null).sort((x, y) => snap.aromas[y.key] - snap.aromas[x.key]).slice(0, 3).map((a) => a.label)
    : [];
  const note = (d.smoke_sessions ?? []).find((s) => s.notes)?.notes;
  const noteLines = note ? wrap(note, 52, 3) : [];

  let s = `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" font-family="-apple-system, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif">`;
  s += `<rect width="${W}" height="${H}" fill="${C.bg}"/>`;
  s += `<rect width="${W}" height="90" fill="${C.head}"/>`;
  s += `<text x="70" y="58" font-family="Georgia, serif" font-size="38" fill="#f3e7d3">Cigarumo</text>`;
  s += `<rect x="40" y="120" width="${W - 80}" height="${H - 160}" rx="28" fill="${C.card}" stroke="${C.line}" stroke-width="2"/>`;
  if (hasImage) s += `<rect x="70" y="150" width="230" height="230" rx="20" fill="#fff" stroke="${C.line}" stroke-width="2"/>`;
  titleLines.forEach((l, i) => {
    s += `<text x="${textX}" y="${205 + i * 58}" font-family="Georgia, serif" font-size="50" font-weight="600" fill="${C.ink}">${esc(l)}</text>`;
  });
  const subY = 205 + titleLines.length * 58 + 4;
  s += `<text x="${textX}" y="${subY}" font-size="30" fill="${C.soft}">${esc(sub)}</text>`;
  let chipX = textX;
  const chipY = subY + 30;
  for (const ch of chips) {
    const w = ch.length * 15 + 36;
    if (chipX + w > W - 70) break;
    s += `<rect x="${chipX}" y="${chipY}" width="${w}" height="50" rx="25" fill="${ch.startsWith('★') ? C.accent : C.line}"/>`;
    s += `<text x="${chipX + w / 2}" y="${chipY + 34}" text-anchor="middle" font-size="26" fill="${ch.startsWith('★') ? '#fff' : C.ink}">${esc(ch)}</text>`;
    chipX += w + 12;
  }

  const cy = 730, R = 250;
  if (snap.aromas) {
    s += rose(snap.aromas, mine, W / 2, cy, R);
  } else {
    s += `<text x="${W / 2}" y="${cy}" text-anchor="middle" font-size="32" fill="${C.soft}">Kein Aromaprofil vorhanden</text>`;
  }
  let y = cy + R + 110; // unter dem untersten Aroma-Label
  if (top.length) {
    s += `<text x="${W / 2}" y="${y}" text-anchor="middle" font-size="30" fill="${C.ink}">Dominant: <tspan font-weight="700">${esc(top.join(' · '))}</tspan></text>`;
    y += 44;
  }
  if (mine) {
    s += `<text x="${W / 2}" y="${y}" text-anchor="middle" font-size="24" fill="${C.you}">Blaue Linie: meine Wahrnehmung</text>`;
    y += 40;
  }
  noteLines.forEach((l, i) => {
    s += `<text x="${W / 2}" y="${y + 6 + i * 36}" text-anchor="middle" font-size="27" font-style="italic" fill="${C.soft}">${esc((i === 0 ? '„' : '') + l + (i === noteLines.length - 1 ? '“' : ''))}</text>`;
  });
  const src = snap.source === 'excel' ? 'Aromen aus meiner Sammlung' : `Aromen: Ø aus ${snap.aroma_count ?? '?'} Bewertungen auf cigarworld.de`;
  s += `<text x="${W / 2}" y="${H - 66}" text-anchor="middle" font-size="22" fill="${C.soft}">${esc(src)}</text>`;
  s += `</svg>`;
  return s;
}

function loadImage(src) {
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.onload = () => resolve(img);
    img.onerror = reject;
    img.src = src;
  });
}

/** Liefert { blob, url, filename } des Teilen-Bilds. */
export async function makeShareImage(d, mine = null) {
  let product = null;
  if (d.image) product = await loadImage(d.image).catch(() => null);
  const svg = buildSvg(d, mine, !!product);
  const base = await loadImage('data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg));
  const canvas = document.createElement('canvas');
  canvas.width = W;
  canvas.height = H;
  const ctx = canvas.getContext('2d');
  ctx.drawImage(base, 0, 0);
  if (product) {
    // Produktbild separat zeichnen (Safari mag eingebettete Bilder in SVG auf Canvas nicht immer)
    const box = 210, x = 80, y = 160;
    const scale = Math.min(box / product.width, box / product.height);
    const w = product.width * scale, h = product.height * scale;
    ctx.drawImage(product, x + (box - w) / 2, y + (box - h) / 2, w, h);
  }
  const blob = await new Promise((r) => canvas.toBlob(r, 'image/png'));
  const filename = `${d.name.replace(/[^\p{L}\p{N} _.-]/gu, '').trim().replace(/\s+/g, '-') || 'zigarre'}.png`;
  return { blob, url: URL.createObjectURL(blob), filename };
}
