"""Paste images directly from the clipboard, without saving a file."""
import base64
import streamlit as st

JS = """
export default function({parentElement, data, setStateValue}) {
  parentElement.replaceChildren();
  let images = Array.isArray(data.images) ? [...data.images] : [];
  const area = document.createElement('div');
  area.tabIndex = 0;
  area.textContent = 'Click here, then Ctrl+V / Cmd+V to paste an image';
  area.style.cssText = 'border:2px dashed #aaa;border-radius:12px;padding:16px;cursor:text;text-align:center';
  const clear = document.createElement('button');
  clear.textContent = 'Clear pasted images';
  clear.style.cssText = 'margin-top:8px;padding:6px 12px';
  clear.onclick = () => { images = []; setStateValue('images', images); };
  area.addEventListener('paste', async (event) => {
    const files = Array.from(event.clipboardData.items).filter(i => i.kind === 'file' && i.type.startsWith('image/')).map(i => i.getAsFile());
    if (!files.length) return;
    event.preventDefault();
    for (const file of files) {
      if (images.length >= 3 || !file || file.size > 12000000) continue;
      const value = await new Promise((resolve, reject) => {
        const reader = new FileReader(); reader.onload = () => resolve(reader.result);
        reader.onerror = reject; reader.readAsDataURL(file);
      });
      images.push(value);
    }
    setStateValue('images', images);
  });
  parentElement.append(area, clear);
}
"""
_component = st.components.v2.component("c4m_clipboard", js=JS)

def paste_images(key: str) -> list[bytes]:
    state_key = key + "_saved"
    result = _component(key=key, data={"images": st.session_state.get(state_key, [])},
                        default={"images": []}, on_images_change=lambda: None)
    images = getattr(result, "images", None)
    if isinstance(images, list):
        st.session_state[state_key] = images[:3]
    output = []
    for value in st.session_state.get(state_key, []):
        try:
            prefix, encoded = value.split(",", 1)
            if prefix.startswith("data:image/") and len(encoded) <= 16000000:
                output.append(base64.b64decode(encoded, validate=True))
        except (ValueError, TypeError, AttributeError):
            continue
    return output
