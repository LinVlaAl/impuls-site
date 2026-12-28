"""Offer UI is injected into the existing basket closure after corrections."""
from pathlib import Path
CSS = """<style>.offer-overlay{position:fixed;inset:0;z-index:20000;background:#172238aa;overflow:auto;padding:12px;overscroll-behavior:contain}.offer-panel{background:white;color:#182438;max-width:1100px;margin:auto;padding:20px;border-radius:12px;overflow-wrap:anywhere}.offer-actions{display:flex;gap:12px;align-items:center;justify-content:space-between;flex-wrap:wrap}.offer-actions button{min-height:44px}.offer-fields{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,260px),1fr));gap:12px}.offer-fields label{display:grid;gap:6px}.offer-fields input,.offer-fields textarea{width:100%;min-height:44px;box-sizing:border-box;font:inherit}.offer-fields textarea{min-height:90px}#offerPreview{margin-top:20px;border-top:2px solid #ccd3de}#offerPreview .offer-table{font-size:12px}@media(max-width:600px){.offer-panel{padding:12px}.offer-fields input{font-size:16px}}</style>"""
def enrich_offer(html, root):
    anchor = '  function cartText() {'
    assert html.count(anchor)==1
    html=html.replace(anchor,(Path(root)/'js/11-commercialOffer.js').read_text()+'\n'+anchor)
    anchor='<button id="cartExport" type="button">'
    assert html.count(anchor)==1
    html=html.replace(anchor,'<button id="cartOffer" type="button">КП / печать</button>'+anchor)
    anchor="    document.getElementById('cartExport').addEventListener"
    assert html.count(anchor)==1
    html=html.replace(anchor,"    document.getElementById('cartOffer').addEventListener('click', offerOpen);\n"+anchor)
    return html.replace('</head>',CSS+'</head>',1)
