import fitz
import sys, pathlib, json
p=pathlib.Path(__file__).resolve().parent
file=next((p.parent/'民主计划经济的制度设计').glob('*.pdf'))
d=fitz.open(file)
print('size',file.stat().st_size,'pages',len(d),'bookmarks',len(d.get_toc()),'links',sum(len(pg.get_links()) for pg in d))
print('toc refs',[a.get('page',a.get('uri')) for a in d[1].get_links()])
for k,pg in enumerate(d):
    if k>1:
        boxes=[b[:4] for b in pg.get_text('blocks') if b[1]>47 and b[1]<792]
        if not boxes or max(b[2] for b in boxes)>544 or max(b[3] for b in boxes)>789:print(k+1,'bbox issue')
    if '�' in pg.get_text() or '□' in pg.get_text(): print(k+1,'glyph')
    pg.get_pixmap(matrix=fitz.Matrix(.46,.46)).save(p/f's_{k+1}.png')
    if k+1 in [1,2,5,8,11,13,14,17,19,24,25,30,32,37]:
        pg.get_pixmap(matrix=fitz.Matrix(1.36,1.36)).save(p/f'l_{k+1}.png')
