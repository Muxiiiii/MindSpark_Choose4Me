"""Compact product gallery with direction-locked Tinder-style voting."""
from __future__ import annotations

import streamlit as st

CSS = """
:host { display:block; }
.c4m-vote-root { width:100%; min-width:0; }
.wrap { width:min(100%,390px); margin:auto; color:#16161d; font-family:system-ui,sans-serif; padding:16px 9px 28px; box-sizing:border-box; }
.stack { position:relative; isolation:isolate; margin:0 8px; } .c4m-vote-root { overflow-x:clip; } .card { touch-action:pan-y; }
.stack::before,.stack::after { content:""; position:absolute; inset:9px 5px -3px; border-radius:29px; z-index:-1; pointer-events:none; }
.stack::before { background:#CDB4F6; transform:rotate(-3deg); }
.stack::after { background:#E3F36B; transform:rotate(3deg); }
.gallery-only .stack::before,.gallery-only .stack::after { display:none; }
.card { background:white; border-radius:28px; box-shadow:0 9px 25px rgba(22,22,29,.13); overflow:hidden; }
.track { position:relative; width:100%; min-width:0; overflow:hidden; touch-action:pan-y; } .track-inner { display:flex; width:100%; transition:transform .2s ease; will-change:transform; }
.track::-webkit-scrollbar { display:none; }
.slide { flex:0 0 100%; width:100%; min-width:100%; max-width:100%; box-sizing:border-box; display:flex; justify-content:center; background:#f5f4f8; }
.slide img { width:100%; max-width:100%; height:clamp(120px,25dvh,210px); object-fit:contain; display:block; cursor:zoom-in; }
.tools { display:flex; align-items:center; justify-content:space-between; gap:8px; padding:9px 15px; }
.nav { display:flex; align-items:center; gap:8px; }
.nav button,.zoom { border:0; background:#F3F0FA; color:#535366; border-radius:999px; min-height:30px; padding:4px 10px; cursor:pointer; font-size:12px; }
.counter { font-size:12px; color:#6b6b78; }
.body { padding:10px 18px 18px; touch-action:pan-y; cursor:grab; user-select:none; } .card { position:relative; } .stamp { position:absolute; top:12px; left:12px; z-index:4; pointer-events:none; border:3px solid currentColor; border-radius:8px; padding:5px 10px; font-size:22px; font-weight:900; background:white; transform:rotate(-10deg); }
.title { font-weight:800; font-size:18px; letter-spacing:-.025em; line-height:1.2; overflow-wrap:anywhere; }
.price { font-size:16px; font-weight:800; margin-top:4px; }
.over { color:#c62828; }
.budget { font-size:12px; color:#6b6b78; margin-left:6px; }
.details { margin:9px 0 0; font-size:12px; line-height:1.45; }
.details summary { cursor:pointer; color:#535366; font-weight:600; padding:8px 0; }
.label { font-weight:750; color:#777383; font-size:10px; letter-spacing:.06em; text-transform:uppercase; margin-top:10px; }
.need { overflow-wrap:anywhere; } .chips { display:flex; flex-wrap:wrap; gap:5px; margin-top:5px; } .chip { border:1px solid #ded8ee; background:#F4F0FC; border-radius:999px; padding:4px 9px; font-size:11px; line-height:1.2; } .highlight-chip { background:#F3F7D9; border-color:#E5EDAC; } .brand { font-size:11px; color:#777383; margin-bottom:5px; }
.votes { position:sticky; bottom:max(8px,env(safe-area-inset-bottom)); z-index:5; display:flex; justify-content:center; align-items:flex-start; gap:clamp(12px,5vw,24px); padding:6px 0 4px; margin-top:22px; background:transparent; }
.vote-col { display:flex; flex-direction:column; align-items:center; gap:4px; min-width:64px; }
.vote-label { font-size:11px; color:#6b6b78; white-space:nowrap; }
.vote-col.middle { padding-top:5px; }
.vote-col.middle .vote { width:46px; height:46px; min-height:46px; font-size:21px; }
.vote { width:56px; height:56px; min-height:56px; border:0; border-radius:50%; font-weight:800; font-size:25px; color:#16161d; cursor:pointer; touch-action:manipulation; box-shadow:0 5px 15px rgba(22,22,29,.15); transition:transform .15s; }
.vote:hover { transform:scale(1.07); } .vote:active { transform:scale(.94); }
.vote:disabled { opacity:.55; }
dialog { width:min(92vw,760px); max-height:85dvh; overflow:auto; border:0; border-radius:12px; padding:12px; }
dialog::backdrop { background:rgba(0,0,0,.65); }
dialog img { display:block; width:100%; height:auto; margin:10px 0; }
@media(max-width:480px) { .body { padding:10px 15px 16px; } .slide img { height:clamp(105px,22dvh,175px); } }
"""
JS = """
export default function({data,setTriggerValue,parentElement}) {
  const root = parentElement.querySelector(".c4m-vote-root");
  if (!root) throw new Error("Vote component mount missing");
  root.replaceChildren();
  const mk=(tag,cls,text)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e;};
  const button=(cls,text,action)=>{const e=mk('button',cls,text);e.type='button';e.onclick=action;return e;};
  const wrap=mk('div','wrap'),card=mk('div','card'),body=mk('div','body');
  const photos=(data.images?.length?data.images:[data.image]).filter(Boolean);
  if(photos.length){
    const track=mk('div','track');track.tabIndex=0;track.setAttribute('aria-label','Product photos, swipe horizontally');
    const inner=mk('div','track-inner');track.append(inner);
    const dialog=mk('dialog');
    const close=button('zoom','Close ×',()=>dialog.close());close.style.cssText='position:sticky;top:0;display:block;margin-left:auto;z-index:1;background:white';
    dialog.append(close);
    let index=0;
    const full=()=>{if(!dialog.open){dialog.showModal();const photo=dialog.querySelectorAll('img')[index];if(photo)photo.scrollIntoView({block:'nearest'});}};
    photos.forEach((src,i)=>{
      const slide=mk('div','slide'),img=mk('img');img.src=src;img.alt='Product photo '+(i+1);img.draggable=false;
      img.onclick=full;slide.append(img);inner.append(slide);
      const large=mk('img');large.src=src;large.alt=img.alt;dialog.append(large);
    });
    const tools=mk('div','tools'),nav=mk('div','nav'),count=mk('span','counter','1 / '+photos.length);
    const go=delta=>{index=Math.max(0,Math.min(photos.length-1,index+delta));inner.style.transform='translateX('+(-index*100)+'%)';count.textContent=(index+1)+' / '+photos.length;};
    if(photos.length>1){
      const prev=button('','‹',()=>go(-1)),next=button('','›',()=>go(1));
      prev.setAttribute('aria-label','Previous image');next.setAttribute('aria-label','Next image');
      nav.append(prev,count,next);
    }else nav.append(count);
    if(photos.length>1){
      let start=null, suppress=false;
      track.addEventListener('pointerdown',e=>{if(!e.isPrimary)return;start={x:e.clientX,y:e.clientY,id:e.pointerId};suppress=false;track.setPointerCapture(e.pointerId);});
      track.addEventListener('pointerup',e=>{if(!start||start.id!==e.pointerId)return;const dx=e.clientX-start.x,dy=e.clientY-start.y;start=null;if(Math.abs(dx)>25&&Math.abs(dx)>Math.abs(dy)){suppress=true;go(dx<0?1:-1);}});
      track.addEventListener('pointercancel',()=>{start=null;});
      track.addEventListener('click',e=>{if(suppress){e.stopImmediatePropagation();e.preventDefault();suppress=false;}else if(e.target===track)full();},true);
    }
    tools.append(nav,button('zoom','View full images',full));card.append(track,tools);wrap.append(dialog);
  }
  if(data.brand)body.append(mk('div','brand',data.brand));
  body.append(mk('div','title',data.title||'Product'));
  const price=mk('div','price'+(data.over_budget?' over':''),data.price);
  if(data.budget)price.append(mk('span','budget','Budget '+data.budget));
  body.append(price);
  const details=mk('div','details');
  const add=(label,text)=>{if(text){details.append(mk('div','label',label),mk('div','need',text));}};
  const chips=(label,items,extra='')=>{if(!items?.length)return;details.append(mk('div','label',label));const row=mk('div','chips');items.forEach(t=>row.append(mk('span','chip '+extra,t)));details.append(row);};
  add('For',data.use);chips('Must-haves',data.must_haves);add('Unsure about',data.doubt);chips('Highlights',data.highlights,'highlight-chip');
  body.append(details);card.append(body);
  const votes=mk('div','votes');
  let done=false;
  const stamp=mk('div','stamp');stamp.hidden=true;card.append(stamp);
  const mark=value=>{stamp.hidden=false;stamp.textContent=value==='support'?'BUY IT':value==='against'?'NOT NOW':'NOT SURE';stamp.style.color=value==='support'?'#398a28':value==='against'?'#c84c24':'#7050ae';};
  const vote=(value)=>{if(done)return;done=true;votes.querySelectorAll('button').forEach(b=>b.disabled=true);mark(value);
    card.style.transition='transform .2s ease, opacity .2s';card.style.transform=value==='support'?'translateX(110%) rotate(12deg)':value==='against'?'translateX(-110%) rotate(-12deg)':'translateY(30px)';card.style.opacity='0';setTimeout(()=>setTriggerValue('vote',value),200);};
  if(!data.gallery_only){
    [['against','✕','Not now','#F26A3D'],['not_sure','?','Not sure','#CDB4F6'],['support','♥','Buy it','#E3F36B']].forEach(([v,symbol,label,color])=>{const col=mk('div','vote-col'+(v==='not_sure'?' middle':''));const b=button('vote',symbol,()=>vote(v));b.setAttribute('aria-label',label);b.style.background=color;if(v==='against')b.style.color='white';col.append(b,mk('div','vote-label',label));votes.append(col);});
  }
  if(!data.gallery_only){
    // Vote from the card except the multi-image carousel and interactive controls.
    // Native vertical scrolling remains enabled; canceled gestures never vote.
    const hint=mk('div','counter','Swipe here ← / → to vote');hint.style.cssText='text-align:center;padding:5px 0 9px;color:#6b6b78';body.prepend(hint);
    if(photos.length<=1){card.style.touchAction='pan-y';const track=card.querySelector('.track');if(track){track.style.touchAction='pan-y';track.style.overflowX='hidden';}}
    let gesture=null;
    const reset=()=>{gesture=null;if(done)return;card.style.transition='transform .15s ease';card.style.transform='';stamp.hidden=true;};
    // Capture immediately on a stationary wrapper, not on the card that moves.
    body.addEventListener('pointerdown',e=>{
      if(done||!e.isPrimary||(e.pointerType==='mouse'&&e.button!==0))return;
      gesture={id:e.pointerId,x:e.clientX,y:e.clientY,t:performance.now(),locked:false};
      body.setPointerCapture(e.pointerId);
    });
    const move=e=>{
      if(!gesture||gesture.id!==e.pointerId||done)return;
      const dx=e.clientX-gesture.x,dy=e.clientY-gesture.y;
      if(!gesture.locked){
        if(Math.abs(dy)>10&&Math.abs(dy)>=Math.abs(dx)){reset();return;}
        if(Math.abs(dx)<6||Math.abs(dx)<1.15*Math.abs(dy))return;
        gesture.locked=true;card.style.transition='none';
      }
      card.style.transform='translateX('+dx+'px) rotate('+Math.max(-12,Math.min(12,dx/15))+'deg)';
      if(Math.abs(dx)>18)mark(dx>0?'support':'against');else stamp.hidden=true;
    };
    const end=e=>{
      if(!gesture||gesture.id!==e.pointerId)return;
      const dx=e.clientX-gesture.x,dy=e.clientY-gesture.y;
      const speed=Math.abs(dx)/Math.max(1,performance.now()-gesture.t);
      const enough=Math.abs(dx)>=Math.max(38,card.clientWidth*.12)||(Math.abs(dx)>=22&&speed>.35);
      if(enough&&Math.abs(dx)>1.2*Math.abs(dy)){gesture=null;vote(dx>0?'support':'against');}else reset();
    };
    body.addEventListener('pointermove',move);
    body.addEventListener('pointerup',end);
    body.addEventListener('pointercancel',reset);
    body.addEventListener('lostpointercapture',()=>{if(gesture)reset();});
    if(photos.length<=1){
      const track=card.querySelector('.track');
      if(track){
        track.addEventListener('pointerdown',e=>{if(done||!e.isPrimary)return;gesture={id:e.pointerId,x:e.clientX,y:e.clientY,t:performance.now(),locked:false};track.setPointerCapture(e.pointerId);});
        track.addEventListener('pointermove',move);track.addEventListener('pointerup',end);track.addEventListener('pointercancel',reset);
        track.addEventListener('click',e=>{if(done){e.stopImmediatePropagation();e.preventDefault();}else if(e.target===track){const image=track.querySelector('img');if(image)image.click();}},true);
      }
    }
  }
  const stack=mk('div','stack');stack.append(card);wrap.append(stack);if(!data.gallery_only)wrap.append(votes);else wrap.classList.add('gallery-only');
  root.append(wrap);
}
"""
_swipe = st.components.v2.component("c4m_swipe_card", html='<div class="c4m-vote-root"></div>', css=CSS, js=JS)

def swipe_card(data: dict, key: str) -> str | None:
    result = _swipe(data=data, key=key, on_vote_change=lambda: None)
    return getattr(result, "vote", None)
