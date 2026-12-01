"""Standalone responsive HTML; all outside content is escaped."""
from html import escape


def page(title,sections,cfg):
    s=''.join(f'<section><h2>{escape(t)}</h2>{body}</section>' for t,body in sections)
    return f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{escape(title)}</title>
<style>body{{margin:0;background:{cfg['background']};color:{cfg['text']};font:16px/1.5 system-ui,sans-serif}}main{{max-width:1180px;margin:auto;padding:clamp(12px,4vw,48px)}}h1,h2,a{{color:{cfg['primary']}}}section{{background:{cfg['secondary']};border-radius:8px;padding:1rem;margin:1rem 0;overflow:auto}}table{{border-collapse:collapse;width:100%}}td,th{{text-align:left;padding:.45rem;border-bottom:1px solid #518474}}.warning{{color:#ffd39a}}details{{margin:.5rem 0}}</style><main><h1>{escape(title)}</h1>{s}</main></html>'''


def table(headers,rows):
    cells=lambda tag,seq:''.join(f'<{tag}>{escape("Unavailable" if x is None else str(x))}</{tag}>' for x in seq)
    return '<table><thead><tr>'+cells('th',headers)+'</tr></thead><tbody>'+''.join('<tr>'+cells('td',r)+'</tr>' for r in rows)+'</tbody></table>'
