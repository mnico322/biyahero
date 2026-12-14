"""A bounded phone frame with scrolling content and an always-visible footer."""
import streamlit as st

PHONE_CSS = """
<style>
[data-testid="stAppViewContainer"] { background:#dde7e0; }
[data-testid="stHeader"] { display:none; }
[data-testid="stMainBlockContainer"] {
    max-width:390px; padding:16px 0; margin:0 auto;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stLayoutWrapper"] > .st-key-phone_shell) { gap:0!important; }
.st-key-phone_shell {
    position:relative; box-sizing:border-box; width:100%;
    height:min(844px, calc(100dvh - 32px))!important; min-height:min(844px, calc(100dvh - 32px))!important; flex-shrink:0!important;
    overflow:hidden; border:10px solid #1d3028; border-radius:44px;
    background:#f7f9f8; padding:28px 0 0;
    box-shadow:0 22px 60px #1b372a30, 0 0 0 2px #688173;
    gap:0!important;
}
.st-key-phone_shell::before {
    content:''; position:absolute; top:7px; left:50%; transform:translateX(-50%);
    width:100px; height:20px; background:#1d3028; border-radius:18px; z-index:8;
}
.st-key-phone_shell > [data-testid="stLayoutWrapper"] { flex:0 0 auto!important; }
.st-key-phone_shell > [data-testid="stLayoutWrapper"]:has(> .st-key-phone_content) {
    flex:1 1 0!important; min-height:0!important; overflow:hidden;
}
.st-key-phone_header { flex:0 0 auto; min-height:68px; padding:0 16px; }
.phone-status { display:flex; justify-content:space-between; padding:0 3px 4px;
    font:600 12px system-ui; color:#486452; }
.phone-brand { display:flex; justify-content:space-between; align-items:center;
    margin:5px 0 10px; font:800 26px system-ui; color:#087f5b; letter-spacing:-1px; }
.phone-brand span { font:600 11px system-ui; letter-spacing:0; background:#e5f2e9;
    padding:6px 9px; border-radius:20px; }
/* Only this middle region scrolls. The header and footer stay in the frame. */
.st-key-phone_content {
    height:100%!important; min-height:0!important; overflow-y:auto!important;
    overflow-x:hidden; padding:8px 16px 20px; scrollbar-width:thin;
    overscroll-behavior:contain;
}
.st-key-phone_content [data-testid="stLayoutWrapper"],
.st-key-phone_content [data-testid="stElementContainer"] { flex-shrink:0!important; }
.st-key-phone_shell h1 { font-size:26px; letter-spacing:-.8px; }
.st-key-phone_shell h2 { font-size:22px; }
.st-key-phone_shell h3 { font-size:18px; }
.st-key-phone_shell p, .st-key-phone_shell label { font-size:14px; }
.st-key-phone_shell [data-testid="stCaptionContainer"] p { font-size:12px; }
.st-key-phone_content [data-testid="stHorizontalBlock"] { flex-direction:column!important; gap:12px!important; }
.st-key-phone_content [data-testid="stColumn"] { width:100%!important; max-width:100%!important; flex:1 1 auto!important; min-width:0!important; }
.st-key-phone_shell [data-testid="stButton"] button,
.st-key-phone_shell [data-testid="stLinkButton"] a,
.st-key-phone_shell [data-testid="stFormSubmitButton"] button { min-height:44px; width:100%; }
.st-key-phone_shell [data-testid="stExpander"] summary { min-height:44px; }
.biyahero-hover-active .st-key-route_map .deck-tooltip,
.biyahero-hover-active .st-key-loading_directory_map .deck-tooltip { opacity:0!important; }
.st-key-route_map { min-height:320px; flex-shrink:0; }
.st-key-route_map [data-testid="stElementContainer"] { flex-shrink:0; }
.st-key-phone_shell [data-testid="stDeckGlJsonChart"] { min-height:320px; border-radius:16px; overflow:hidden; }
.st-key-phone_shell [data-testid="stMetricValue"] { font-size:26px; }
.st-key-mobile_nav {
    flex:0 0 auto!important; width:100%; background:#fff;
    padding:8px 5px 10px; border-top:1px solid #dde6e0;
    gap:0!important; z-index:20;
}
.st-key-mobile_nav [data-testid="stButtonGroup"] { width:100%; }
.st-key-mobile_nav [data-testid="stButtonGroup"] > div {
    width:100%; display:flex; flex-wrap:nowrap!important; gap:0!important;
}
.st-key-mobile_nav button { flex:1; min-width:0; font-size:11px!important;
    padding:9px 2px!important; min-height:46px; border:none!important;
    border-radius:9px!important; white-space:nowrap; }
.st-key-mobile_nav:after { content:''; display:block; width:95px; height:4px;
    border-radius:5px; background:#284136; margin:7px auto 0; }
.route-legend { display:flex; flex-wrap:wrap; gap:14px; font:600 12px system-ui;
    color:#526957; padding:8px 0 12px; }
.route-legend .jeep { color:#089765; }
.route-legend .train { color:#7a4cc2; }
.route-legend .walk { color:#c78517; }
@media (max-width:420px) {
    [data-testid="stMainBlockContainer"] { max-width:390px; padding:6px; }
    .st-key-phone_shell { border-width:6px; border-radius:32px;
        height:min(844px, calc(100dvh - 12px))!important; min-height:min(844px, calc(100dvh - 12px))!important; }
    .st-key-phone_header { padding:0 12px; }
    .st-key-phone_content { padding-left:12px; padding-right:12px; }
}
</style>
"""


# A tiny browser-side adapter is needed to position a tooltip relative to the
# cursor and outside the map's clipping boundary. All app/data logic stays Python.
CURSOR_TOOLTIP = r"""
<script>
(() => {
  const win = window.parent, doc = win.document;
  win.__biyaheroHoverCleanup?.();
  const popup = doc.createElement('div');
  popup.className = 'biyahero-hover-popup';
  popup.setAttribute('role', 'tooltip');
  Object.assign(popup.style, {
    position:'fixed', display:'none', zIndex:'1000000', pointerEvents:'none',
    background:'#fff', color:'#183c2d', border:'1px solid #d4e5db',
    borderRadius:'12px', padding:'12px 14px', boxShadow:'0 8px 28px #173c2933',
    font:'13px/1.5 system-ui', whiteSpace:'pre-line', boxSizing:'border-box'
  });
  doc.body.appendChild(popup);
  let point = null, pending = false;
  const sync = () => {
    pending = false;
    const native = doc.querySelector('.st-key-route_map .deck-tooltip, .st-key-loading_directory_map .deck-tooltip');
    if (!point || !native || win.getComputedStyle(native).display === 'none') {
      popup.style.display = 'none'; return;
    }
    const text = native.innerText;
    if (!text) { popup.style.display = 'none'; return; }
    if (popup.textContent !== text) popup.textContent = text;
    const frame = doc.querySelector('.st-key-phone_content')?.getBoundingClientRect();
    const leftBound = Math.max(8, (frame?.left ?? 0) + 8);
    const rightBound = Math.min(win.innerWidth - 8, (frame?.right ?? win.innerWidth) - 8);
    popup.style.maxWidth = Math.min(250, rightBound - leftBound) + 'px';
    popup.style.display = 'block';
    const box = popup.getBoundingClientRect();
    const left = Math.max(leftBound, Math.min(point.x - box.width / 2, rightBound - box.width));
    const top = Math.max(8, point.y - box.height - 12);
    popup.style.left = left + 'px'; popup.style.top = top + 'px';
  };
  const schedule = () => {
    if (!pending) { pending = true; win.requestAnimationFrame(sync); }
  };
  const move = event => {
    point = event.target.closest?.('.st-key-route_map, .st-key-loading_directory_map')
      ? {x:event.clientX, y:event.clientY} : null;
    schedule();
  };
  const hide = () => { point = null; popup.style.display = 'none'; };
  const observer = new win.MutationObserver(records => {
    if (records.some(r => r.target !== popup && !popup.contains(r.target))) schedule();
  });
  observer.observe(doc.body, {subtree:true, childList:true, attributes:true, attributeFilter:['style']});
  doc.addEventListener('pointermove', move, true);
  doc.addEventListener('scroll', hide, true);
  win.addEventListener('blur', hide);
  win.addEventListener('resize', hide);
  win.__biyaheroHoverCleanup = () => {
    observer.disconnect(); popup.remove();
    doc.body.classList.remove('biyahero-hover-active');
    doc.removeEventListener('pointermove', move, true);
    doc.removeEventListener('scroll', hide, true);
    win.removeEventListener('blur', hide); win.removeEventListener('resize', hide);
  };
  doc.body.classList.add('biyahero-hover-active');
})();
</script>
"""


def apply_phone_style():
    st.markdown(PHONE_CSS, unsafe_allow_html=True)
    st.iframe(CURSOR_TOOLTIP, height=1, width=1, tab_index=-1, alt="Map tooltip positioning")
