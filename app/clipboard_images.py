"""Unified file selection, drag-and-drop and clipboard image input."""
import base64
import streamlit as st

JS = """
export default function({parentElement, data, setStateValue}) {
  parentElement.replaceChildren();
  let images = Array.isArray(data.images) ? [...data.images] : [];
  const area = document.createElement('div');
  area.tabIndex = 0;
  area.style.cssText = 'border:1.5px dashed #b5b2c5;border-radius:16px;padding:22px 16px;background:#f8f7fc;text-align:center;outline-offset:3px';
  const input = document.createElement('input');
  input.type = 'file'; input.accept = 'image/png,image/jpeg,image/webp'; input.multiple = true; input.hidden = true;
  const button = document.createElement('button');
  button.type = 'button'; button.textContent = '＋ Add images';
  button.style.cssText = 'border:1px solid #d4d0df;border-radius:10px;background:white;color:#16161d;font-weight:600;padding:10px 18px;cursor:pointer';
  const hint = document.createElement('div');
  hint.textContent = 'Drag & drop or click here and paste (Ctrl+V / Cmd+V)';
  hint.style.cssText = 'font-size:13px;color:#6b6b78;margin-top:10px';
  const status = document.createElement('div');
  status.setAttribute('role','status');
  status.style.cssText = 'font-size:12px;color:#6b6b78;margin-top:6px';
  status.textContent = images.length + ' / 3 images · PNG, JPG, WEBP · 12 MB each';
  const gallery = document.createElement('div');
  gallery.style.cssText = 'display:flex;flex-wrap:wrap;justify-content:center;gap:10px;margin-top:12px';
  function renderGallery() {
  gallery.replaceChildren();
  images.forEach((src,i) => {
    const item = document.createElement('div'); item.style.cssText = 'position:relative;width:100px;height:100px';
    const img = document.createElement('img'); img.src = src; img.alt = 'Product image '+(i+1);
    img.style.cssText = 'width:100%;height:100%;object-fit:contain;background:white;border-radius:10px';
    const remove = document.createElement('button'); remove.type='button'; remove.textContent='×';
    remove.setAttribute('aria-label','Remove image '+(i+1));
    remove.style.cssText='position:absolute;top:2px;right:2px;border:1px solid #ddd;border-radius:50%;background:white;color:#16161d;width:26px;height:26px;cursor:pointer';
    remove.onclick = () => { if (busy) return; images.splice(i,1); renderGallery(); status.textContent = images.length + ' / 3 images · Saving…'; setStateValue('images',[...images]); };
    item.append(img,remove); gallery.append(item);
  });
  }
  let busy = false;
  renderGallery();
  async function addFiles(files) {
    if (busy) return;
    busy = true;
    status.textContent = "Preparing images…";
    let changed = false, skipped = false;
    try {
      for (const file of files) {
        if (images.length >= 3 || !file || file.size > 12000000 || !['image/png','image/jpeg','image/webp'].includes(file.type)) { skipped=true; continue; }
        try {
          // Compress before sending anything through Streamlit's widget state.
          const url = URL.createObjectURL(file);
          let value;
          try {
            const photo = new Image();
            await new Promise((resolve,reject) => {
              photo.onload=resolve; photo.onerror=reject; photo.src=url;
            });
            const scale = Math.min(1, 1600 / photo.naturalWidth, 3200 / photo.naturalHeight);
            const canvas = document.createElement('canvas');
            canvas.width = Math.max(1, Math.round(photo.naturalWidth * scale));
            canvas.height = Math.max(1, Math.round(photo.naturalHeight * scale));
            const ctx = canvas.getContext('2d', {alpha:false});
            ctx.fillStyle='#fff'; ctx.fillRect(0,0,canvas.width,canvas.height);
            ctx.drawImage(photo,0,0,canvas.width,canvas.height);
            const encode = quality => new Promise((resolve,reject) => {
              canvas.toBlob(blob => {
                if (!blob) { reject(new Error('Image encoding failed')); return; }
                const reader = new FileReader();
                reader.onload = () => resolve(reader.result);
                reader.onerror = reject;
                reader.readAsDataURL(blob);
              }, 'image/jpeg', quality);
            });
            value = await encode(0.86);
            if (value.length > 1200000) value = await encode(0.74);
          } finally { URL.revokeObjectURL(url); }
          images.push(value); changed=true;
          renderGallery();
          status.textContent = images.length + " / 3 images · Preparing…";
        } catch (_) { skipped=true; }
      }
      if (changed) {
        status.textContent = images.length + ' / 3 images · Saving…';
        await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
        setStateValue('images',[...images]);
      } else if (!skipped) {
        status.textContent = images.length + ' / 3 images';
      }
      if (skipped) status.textContent='Maximum 3 images, PNG/JPG/WEBP, 12 MB each.';
    } finally { busy=false; input.value=''; }
  }
  button.onclick=()=>input.click();
  input.onchange=()=>addFiles(Array.from(input.files));
  area.addEventListener('click',e=>{if(e.target===area || e.target===hint || e.target===status) area.focus();});
  area.addEventListener('paste',event=>{
    const files=Array.from(event.clipboardData?.items || []).filter(i=>i.kind==='file' && i.type.startsWith('image/')).map(i=>i.getAsFile());
    if(files.length){event.preventDefault();addFiles(files);}
  });
  area.addEventListener('dragover',event=>{event.preventDefault();area.style.borderColor='#635bd8';});
  area.addEventListener('dragleave',()=>{area.style.borderColor='#b5b2c5';});
  area.addEventListener('drop',event=>{event.preventDefault();area.style.borderColor='#b5b2c5';addFiles(Array.from(event.dataTransfer.files));});
  area.append(input,button,hint,status,gallery);
  parentElement.append(area);
}
"""
_component = st.components.v2.component("c4m_clipboard", js=JS)

def paste_images(key: str) -> list[bytes]:
    state_key = key + "_saved"

    def sync_images():
        current = st.session_state.get(key, {})
        images = current.get("images")
        if isinstance(images, list):
            st.session_state[state_key] = images[:3]

    # Read the newly received widget state BEFORE mounting the frontend.
    # Otherwise data contains the previous run's images and overwrites its preview.
    sync_images()
    initial = st.session_state.get(state_key, [])
    result = _component(key=key, data={"images": initial},
                        default={"images": []}, on_images_change=sync_images)
    images = getattr(result, "images", None)
    if isinstance(images, list):
        st.session_state[state_key] = images[:3]
    return saved_images(key)


@st.fragment
def image_picker(key: str) -> None:
    """Only rerun the picker on an image change, not the full shopper page."""
    paste_images(key)


def saved_images(key: str) -> list[bytes]:
    """Read current images at poll submission, including fragment updates."""
    output = []
    for value in st.session_state.get(key + "_saved", []):
        try:
            prefix, encoded = value.split(",", 1)
            if prefix.startswith("data:image/") and len(encoded) <= 16000000:
                output.append(base64.b64decode(encoded, validate=True))
        except (ValueError, TypeError, AttributeError):
            continue
    return output
