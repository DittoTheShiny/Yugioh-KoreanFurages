# 사용자 매뉴얼 PDF: python3 tools/manual/build.py "2026-12-24 (목) 23:20" → manual.pdf (Playwright, 글꼴 Pretendard 또는 Noto Sans CJK KR)
import asyncio,sys,os
from playwright.async_api import async_playwright
D=os.path.dirname(os.path.abspath(__file__));T=sys.argv[1];F=sys.argv[2] if len(sys.argv)>2 else ''
async def main():
    h=open(D+'/manual.html',encoding='utf8').read().replace('@T@',T)
    if F: h=h.replace('<style>','<style>@font-face{font-family:Pretendard;src:url("file://%s");font-weight:100 900}'%os.path.abspath(F),1)
    p=D+'/_out.html';open(p,'w',encoding='utf8').write(h)
    async with async_playwright() as w:
        b=await w.chromium.launch();g=await b.new_page();await g.goto('file://'+p);await g.evaluate('document.fonts.ready')
        await g.pdf(path=D+'/../../manual.pdf',prefer_css_page_size=True,print_background=True,tagged=True,outline=True,display_header_footer=True,header_template='<i></i>',footer_template='<div style="font-size:7pt;color:#777;width:100%;text-align:right;padding-right:16mm"><span class="pageNumber"></span> / <span class="totalPages"></span></div>');await b.close()
    os.remove(p)
asyncio.run(main())
