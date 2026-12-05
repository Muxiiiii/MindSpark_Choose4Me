"""Tinder-style swipe card for friends: right = buy it, left = not now, down = not sure.

Built with st.components.v2 (inline HTML/CSS/JS, no build step). All product text is
inserted with textContent, never innerHTML, because it comes from web pages and the model.
"""
from __future__ import annotations

import streamlit as st

CSS = """
:host { display:block; }
.wrap { display:flex; flex-direction:column; align-items:center; padding:8px 0 40px;
  font-family: "Source Sans Pro", system-ui, -apple-system, sans-serif; color:#16161D; user-select:none; }
.stack { position:relative; width:min(360px, 100%); height:auto; isolation:isolate; }
.back { position:absolute; inset:18px 14px -6px; border-radius:32px; transform:rotate(-4deg); }
.back.b2 { transform:rotate(3deg); inset:12px 8px 0; }
.card { position:relative; inset:auto; border-radius:32px; background:#fff; overflow:hidden; touch-action:none;
  box-shadow:0 14px 40px rgba(22,22,29,.14); cursor:grab; display:flex; flex-direction:column; }
.card.drag { cursor:grabbing; }
.img { height:clamp(150px, 35vw, 240px); background-size:contain; background-repeat:no-repeat; background-color:#f5f4f8; background-position:center; display:flex; align-items:center;
  justify-content:center; font-size:72px; font-weight:800; flex-shrink:0; }
.body { padding:14px 20px 16px; overflow:hidden; display:flex; flex-direction:column; gap:6px; }
.brand { font-size:13px; color:#6B6B78; }
.title { font-size:20px; font-weight:800; letter-spacing:-.02em; line-height:1.15; }
.price { font-size:17px; font-weight:700; }
.chips { display:flex; flex-wrap:wrap; gap:6px; }
.chip { font-size:12.5px; border-radius:999px; padding:3px 10px; border:1px solid #16161D; color:#16161D; background:#fff; }
.label { font-size:12px; font-weight:700; text-transform:uppercase; letter-spacing:.06em; color:#6B6B78; margin-top:4px; }
.need { font-size:14px; line-height:1.3; }
.stamp { position:absolute; top:26px; padding:6px 14px; border:4px solid; border-radius:14px; font-size:26px;
  font-weight:900; opacity:0; transform:rotate(-12deg); background:rgba(255,255,255,.85); }
.stamp.yes { left:22px; color:#3E9B2F; border-color:#3E9B2F; }
.stamp.no { right:22px; color:#F26A3D; border-color:#F26A3D; transform:rotate(12deg); }
.stamp.maybe { left:50%; top:40%; transform:translateX(-50%); color:#3E4FE0; border-color:#3E4FE0; }
.btns { display:flex; gap:clamp(8px, 4vw, 22px); margin:24px 0 20px; align-items:flex-start; position:relative; z-index:3; width:100%; justify-content:center; }
.col { display:flex; flex-direction:column; align-items:center; gap:8px; width:72px; }
.col .btn.small { margin:7px 0; }
.lbl { font-size:12.5px; color:#6B6B78; white-space:nowrap; }
.btn { border:none; border-radius:50%; width:64px; height:64px; font-size:26px; cursor:pointer;
  box-shadow:0 8px 20px rgba(22,22,29,.14); transition:transform .12s; }
.btn:hover { transform:scale(1.08); }
.btn.small { width:50px; height:50px; font-size:20px; }
.hint { font-size:13px; color:#6B6B78; margin-top:10px; }
.img.noimg { height:64px; font-size:38px; }
"""

JS = """
export default function(component) {
  const { data, setTriggerValue, parentElement } = component;
  const old = parentElement.querySelector('.wrap'); if (old) old.remove();
  const mk = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls;
    if (text !== undefined) e.textContent = text; return e; };
  const colors = data.colors;

  const wrap = mk('div', 'wrap');
  const stack = mk('div', 'stack');
  const b1 = mk('div', 'back'); b1.style.background = colors[1];
  const b2 = mk('div', 'back b2'); b2.style.background = colors[0];
  const card = mk('div', 'card');

  const img = mk('div', 'img');
  if (data.image) { img.style.backgroundImage = 'url("' + encodeURI(data.image).replace(/"/g, '%22') + '")'; }
  else { img.style.background = colors[0]; img.classList.add('noimg'); img.textContent = (data.title || '?').slice(0, 1); }
  const body = mk('div', 'body');
  if (data.brand) body.appendChild(mk('div', 'brand', data.brand));
  body.appendChild(mk('div', 'title', data.title || 'Product'));
  body.appendChild(mk('div', 'price', data.price));
  if (data.highlights && data.highlights.length) {
    const chips = mk('div', 'chips');
    data.highlights.forEach((h) => chips.appendChild(mk('span', 'chip', h)));
    body.appendChild(chips);
  }
  if (data.use) { body.appendChild(mk('div', 'label', 'For')); body.appendChild(mk('div', 'need', data.use)); }
  if (data.must_haves && data.must_haves.length) {
    body.appendChild(mk('div', 'label', 'Must-haves'));
    data.must_haves.forEach(m => body.appendChild(mk('div', 'need', '• ' + m)));
  }
  if (data.doubt) {
    body.appendChild(mk('div', 'label', 'Unsure about'));
    body.appendChild(mk('div', 'need', data.doubt));
  }
  const yes = mk('div', 'stamp yes', 'BUY IT');
  const no = mk('div', 'stamp no', 'NOT NOW');
  const maybe = mk('div', 'stamp maybe', 'NOT SURE');
  card.append(img, body, yes, no, maybe);
  stack.append(b1, b2, card);

  const btns = mk('div', 'btns');
  const bNo = mk('button', 'btn', '✕'); bNo.style.background = '#F26A3D'; bNo.style.color = '#fff';
  const bMaybe = mk('button', 'btn small', '?'); bMaybe.style.background = '#CDB4F6';
  const bYes = mk('button', 'btn', '♥'); bYes.style.background = '#E3F36B';
  bNo.title = 'Not now'; bMaybe.title = 'Not sure'; bYes.title = 'Buy it';
  const col = (b, text) => { const c = mk('div', 'col'); c.append(b, mk('div', 'lbl', text)); return c; };
  btns.append(col(bNo, 'not now ←'), col(bMaybe, 'not sure ↓'), col(bYes, 'buy it →'));
  wrap.append(stack, btns);
  parentElement.appendChild(wrap);
  // Fit the card to its content (short cards keep the buttons on the first screen of a phone).
  const photos = (data.images || []).filter(Boolean);
  if (photos.length) {
    const zoom = mk('button', 'hint', 'View full images');
    zoom.style.cssText = 'padding:10px 16px;cursor:pointer;margin:8px 0;border:1px solid #aaa;border-radius:10px;background:white';
    const dialog = mk('dialog');
    dialog.style.cssText = 'width:min(92vw,760px);max-height:85vh;overflow:auto;border:0;border-radius:12px;padding:12px';
    const close = mk('button', '', 'Close ×');
    close.style.cssText = 'position:sticky;top:0;display:block;margin-left:auto;padding:10px;z-index:1';
    close.onclick = () => dialog.close();
    dialog.append(close);
    photos.forEach(src => {const photo = mk('img'); photo.src = src; photo.alt = 'Product image'; photo.style.cssText = 'display:block;width:100%;height:auto;margin:10px 0'; dialog.append(photo);});
    zoom.onclick = () => dialog.showModal();
    wrap.insertBefore(zoom, btns); wrap.append(dialog);
    img.style.cursor = 'zoom-in';
    img.addEventListener('pointerdown', e => e.stopPropagation());
    img.addEventListener('click', () => dialog.showModal());
  }

  let done = false;
  const decide = (vote) => {
    if (done) return; done = true;
    const x = vote === 'support' ? 700 : vote === 'against' ? -700 : 0;
    const y = vote === 'not_sure' ? 700 : 40;
    const r = vote === 'support' ? 25 : vote === 'against' ? -25 : 0;
    (vote === 'support' ? yes : vote === 'against' ? no : maybe).style.opacity = 1;
    card.style.transition = 'transform .35s ease-in, opacity .35s';
    card.style.transform = `translate(${x}px, ${y}px) rotate(${r}deg)`;
    card.style.opacity = 0;
    setTimeout(() => setTriggerValue('vote', vote), 330);
  };
  bYes.onclick = () => decide('support');
  bNo.onclick = () => decide('against');
  bMaybe.onclick = () => decide('not_sure');

  let startX = 0, startY = 0, dx = 0, dy = 0, dragging = false;
  card.addEventListener('pointerdown', e => { if (done) return; dragging = true; startX = e.clientX;
    startY = e.clientY; card.setPointerCapture(e.pointerId); card.classList.add('drag'); card.style.transition = 'none'; });
  card.addEventListener('pointermove', e => { if (!dragging) return; dx = e.clientX - startX; dy = e.clientY - startY;
    const down = dy > Math.abs(dx);  // mostly downward = not sure
    card.style.transform = down ? `translate(${dx * 0.3}px, ${dy}px)` : `translate(${dx}px, ${dy * 0.3}px) rotate(${dx / 18}deg)`;
    yes.style.opacity = down ? 0 : Math.max(0, Math.min(1, dx / 110));
    no.style.opacity = down ? 0 : Math.max(0, Math.min(1, -dx / 110));
    maybe.style.opacity = down ? Math.max(0, Math.min(1, dy / 110)) : 0; });
  const end = () => { if (!dragging) return; dragging = false; card.classList.remove('drag');
    if (dy > 110 && dy > Math.abs(dx)) decide('not_sure');
    else if (dx > 110) decide('support'); else if (dx < -110) decide('against');
    else { card.style.transition = 'transform .25s'; card.style.transform = ''; yes.style.opacity = 0; no.style.opacity = 0; maybe.style.opacity = 0; }
    dx = 0; dy = 0; };
  card.addEventListener('pointerup', end);
  card.addEventListener('pointercancel', end);
}
"""

_swipe = st.components.v2.component("c4m_swipe_card", css=CSS, js=JS)


def swipe_card(data: dict, key: str) -> str | None:
    """Show the card; returns 'support' / 'against' / 'not_sure' on the run after a swipe."""
    result = _swipe(data=data, key=key, on_vote_change=lambda: None)
    return getattr(result, "vote", None)
