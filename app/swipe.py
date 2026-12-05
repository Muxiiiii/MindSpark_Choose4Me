"""Compact product gallery with direction-locked Tinder-style voting."""
from __future__ import annotations

import streamlit as st

CSS = """
:host { display:block; }
.c4m-vote-root { width:100%; min-width:0; }
.wrap { width:min(100%,440px); margin:auto; color:#16161d; font-family:system-ui,sans-serif; padding:0 0 16px; }
.card { background:white; border-radius:20px; box-shadow:0 5px 20px rgba(22,22,29,.10); overflow:hidden; }
.track { width:100%; min-width:0; display:flex; overflow-x:auto; scroll-snap-type:x mandatory; scrollbar-width:none; touch-action:pan-x pan-y; }
.track::-webkit-scrollbar { display:none; }
.slide { flex:0 0 100%; min-width:0; scroll-snap-align:start; display:flex; justify-content:center; background:#f5f4f8; }
.slide img { width:100%; max-width:100%; height:clamp(105px,23dvh,205px); object-fit:contain; display:block; cursor:zoom-in; }
.tools { display:flex; align-items:center; justify-content:space-between; gap:6px; padding:4px 10px; }
.nav { display:flex; align-items:center; gap:8px; }
.nav button,.zoom { border:1px solid #ddd; background:white; color:#16161d; border-radius:9px; min-height:34px; padding:5px 9px; cursor:pointer; font-size:12px; }
.counter { font-size:12px; color:#6b6b78; }
.body { padding:6px 12px 8px; touch-action:pan-y; cursor:grab; } .card { position:relative; } .stamp { position:absolute; top:12px; left:12px; z-index:4; pointer-events:none; border:3px solid currentColor; border-radius:8px; padding:5px 10px; font-size:22px; font-weight:900; background:white; transform:rotate(-10deg); }
.title { font-weight:800; font-size:16px; line-height:1.25; overflow-wrap:anywhere; }
.price { font-size:14px; font-weight:700; margin-top:3px; }
.over { color:#c62828; }
.budget { font-size:12px; color:#6b6b78; margin-left:6px; }
.details { margin:4px 0 0; font-size:12px; line-height:1.3; }
.details summary { cursor:pointer; color:#535366; font-weight:600; padding:8px 0; }
.label { font-weight:700; margin-top:4px; }
.need { overflow-wrap:anywhere; }
.votes { position:sticky; bottom:max(8px,env(safe-area-inset-bottom)); z-index:5; display:flex; gap:8px; background:#fff; padding:8px; border-radius:15px; margin-top:8px; box-shadow:0 3px 14px rgba(22,22,29,.12); }
.vote { flex:1; min-width:0; min-height:48px; border:0; border-radius:11px; font-weight:750; font-size:13px; color:#16161d; cursor:pointer; touch-action:manipulation; }
.vote:disabled { opacity:.55; }
dialog { width:min(92vw,760px); max-height:85dvh; overflow:auto; border:0; border-radius:12px; padding:12px; }
dialog::backdrop { background:rgba(0,0,0,.65); }
dialog img { display:block; width:100%; height:auto; margin:10px 0; }
@media(max-width:480px) { .body { padding:6px 12px 8px; } .slide img { height:clamp(100px,21dvh,170px); } }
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
    const dialog=mk('dialog');
    const close=button('zoom','Close ×',()=>dialog.close());close.style.cssText='position:sticky;top:0;display:block;margin-left:auto;z-index:1;background:white';
    dialog.append(close);
    let index=0;
    const full=()=>{if(!dialog.open){dialog.showModal();const photo=dialog.querySelectorAll('img')[index];if(photo)photo.scrollIntoView({block:'nearest'});}};
    photos.forEach((src,i)=>{
      const slide=mk('div','slide'),img=mk('img');img.src=src;img.alt='Product photo '+(i+1);img.draggable=false;
      img.onclick=full;slide.append(img);track.append(slide);
      const large=mk('img');large.src=src;large.alt=img.alt;dialog.append(large);
    });
    const tools=mk('div','tools'),nav=mk('div','nav'),count=mk('span','counter','1 / '+photos.length);
    const go=delta=>{index=Math.max(0,Math.min(photos.length-1,index+delta));track.scrollTo({left:index*track.clientWidth,behavior:'smooth'});};
    if(photos.length>1){
      const prev=button('','‹',()=>go(-1)),next=button('','›',()=>go(1));
      prev.setAttribute('aria-label','Previous image');next.setAttribute('aria-label','Next image');
      nav.append(prev,count,next);
    }else nav.append(count);
    track.addEventListener('scroll',()=>{index=Math.max(0,Math.min(photos.length-1,Math.round(track.scrollLeft/Math.max(1,track.clientWidth))));count.textContent=(index+1)+' / '+photos.length;},{passive:true});
    tools.append(nav,button('zoom','View full images',full));card.append(track,tools);wrap.append(dialog);
  }
  body.append(mk('div','title',data.title||'Product'));
  const price=mk('div','price'+(data.over_budget?' over':''),data.price);
  if(data.budget)price.append(mk('span','budget','Budget '+data.budget));
  body.append(price);
  const details=mk('div','details');
  const add=(label,text)=>{if(text){details.append(mk('div','label',label),mk('div','need',text));}};
  add('Brand',data.brand);add('Highlights',(data.highlights||[]).join(' · '));add('For',data.use);add('Must-haves',(data.must_haves||[]).join(' · '));add('Unsure about',data.doubt);
  body.append(details);card.append(body);
  const votes=mk('div','votes');
  let done=false;
  const stamp=mk('div','stamp');stamp.hidden=true;card.append(stamp);
  const mark=value=>{stamp.hidden=false;stamp.textContent=value==='support'?'BUY IT':value==='against'?'NOT NOW':'NOT SURE';stamp.style.color=value==='support'?'#398a28':value==='against'?'#c84c24':'#7050ae';};
  const vote=(value)=>{if(done)return;done=true;votes.querySelectorAll('button').forEach(b=>b.disabled=true);mark(value);
    card.style.transition='transform .2s ease, opacity .2s';card.style.transform=value==='support'?'translateX(110%) rotate(12deg)':value==='against'?'translateX(-110%) rotate(-12deg)':'translateY(30px)';card.style.opacity='0';setTimeout(()=>setTriggerValue('vote',value),200);};
  if(!data.gallery_only){
    [['against','✕ Not now','#F26A3D'],['not_sure','? Not sure','#CDB4F6'],['support','♥ Buy it','#E3F36B']].forEach(([v,label,color])=>{const b=button('vote',label,()=>vote(v));b.style.background=color;if(v==='against')b.style.color='white';votes.append(b);});
  }
  if(!data.gallery_only){
    // Only the text portion of the card votes by swipe. Photos scroll independently.
    // Native vertical scrolling remains enabled; canceled gestures never vote.
    const hint=mk('div','counter','Swipe here ← / → to vote');hint.style.cssText='text-align:center;padding:5px 0;color:#6b6b78';body.prepend(hint);
    let gesture=null;
    const reset=()=>{gesture=null;card.style.transition='transform .15s ease';card.style.transform='';stamp.hidden=true;};
    body.addEventListener('pointerdown',e=>{if(done||!e.isPrimary||(e.pointerType==='mouse'&&e.button!==0))return;gesture={id:e.pointerId,x:e.clientX,y:e.clientY,locked:false,dx:0};});
    body.addEventListener('pointermove',e=>{
      if(!gesture||e.pointerId!==gesture.id||done)return;
      const dx=e.clientX-gesture.x,dy=e.clientY-gesture.y;
      if(!gesture.locked){
        if(Math.abs(dy)>12&&Math.abs(dy)>=Math.abs(dx)){reset();return;}
        if(Math.abs(dx)<18||Math.abs(dx)<1.7*Math.abs(dy))return;
        gesture.locked=true;body.setPointerCapture(e.pointerId);card.style.transition='none';
      }
      gesture.dx=dx;card.style.transform='translateX('+dx*.75+'px) rotate('+Math.max(-12,Math.min(12,dx/15))+'deg)';
      if(Math.abs(dx)>45)mark(dx>0?'support':'against');else stamp.hidden=true;
    });
    body.addEventListener('pointerup',e=>{
      if(!gesture||e.pointerId!==gesture.id)return;
      const dx=e.clientX-gesture.x,dy=e.clientY-gesture.y;
      if(gesture.locked&&Math.abs(dx)>=Math.max(85,body.clientWidth*.28)&&Math.abs(dx)>1.7*Math.abs(dy)){gesture=null;vote(dx>0?'support':'against');}
      else reset();
    });
    body.addEventListener('pointercancel',reset);
    body.addEventListener('lostpointercapture',()=>{if(gesture)reset();});
    body.addEventListener('pointerleave',()=>{if(gesture&&!gesture.locked)reset();});
  }
  wrap.append(card);if(!data.gallery_only)wrap.append(votes);
  root.append(wrap);
}
"""
_swipe = st.components.v2.component("c4m_swipe_card", html='<div class="c4m-vote-root"></div>', css=CSS, js=JS)

def swipe_card(data: dict, key: str) -> str | None:
    result = _swipe(data=data, key=key, on_vote_change=lambda: None)
    return getattr(result, "vote", None)
