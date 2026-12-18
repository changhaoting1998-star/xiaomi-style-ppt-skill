"""Read-only audit of native, top-level PowerPoint text and geometry."""
import argparse, json, posixpath, re, zipfile
from xml.etree import ElementTree as ET
from pathlib import Path
from itertools import combinations

NS={'p':'http://schemas.openxmlformats.org/presentationml/2006/main',
    'a':'http://schemas.openxmlformats.org/drawingml/2006/main',
    'r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}

def luminance(rgb):
    def linear(c):
        c=c/255
        return c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4
    return sum(linear(int(rgb[j:j+2],16))*k for j,k in [(0,.2126),(2,.7152),(4,.0722)])

def audit(file):
    with zipfile.ZipFile(file) as z:
        require=sum(f.file_size for f in z.infolist() if f.filename.endswith(('.xml','.rels')))
        if require>128*1024**2: raise ValueError('XML 超过审阅上限')
        def xml(name):
            data=z.read(name)
            if b'<!DOCTYPE' in data.upper(): raise ValueError('不支持 DTD')
            return ET.fromstring(data)
        deck=xml('ppt/presentation.xml')
        links={rel.get('Id'):rel.get('Target') for rel in xml('ppt/_rels/presentation.xml.rels')
               if rel.get('Type','').endswith('/slide') and rel.get('TargetMode')!='External'}
        dim=deck.find('p:sldSz',NS)
        W,H=[int(dim.get(k)) for k in ('cx','cy')]
        report=[]
        for page,item in enumerate(deck.findall('p:sldIdLst/p:sldId',NS),1):
            target=links[item.get('{'+NS['r']+'}id')]
            doc=xml(posixpath.normpath(posixpath.join('ppt',target)).lstrip('/'))
            tree=doc.find('p:cSld/p:spTree',NS)
            bg=doc.find('p:cSld/p:bg/p:bgPr/a:solidFill/a:srgbClr',NS)
            checks=[]
            boxes=[]
            sizes=[]
            chars=0
            count=0
            if tree.find('p:grpSp',NS) is not None: checks.append("组合对象需渲染复核")
            if tree.find('p:graphicFrame',NS) is not None: checks.append("检查图表或表格的坐标轴、单位及口径")
            for idx,shape in enumerate(tree.findall('p:sp',NS)+tree.findall('p:pic',NS),1):
                t=''.join(n.text or '' for n in shape.findall('.//a:t',NS)).strip()
                chars+=len(t)
                count+=bool(t)
                name=shape.find('.//p:cNvPr',NS)
                label=(name.get('name') if name is not None else None) or str(idx)
                xf=shape.find('p:spPr/a:xfrm',NS)
                if xf is None:
                    if t: checks.append(label+" · 位置继承，请看母版")
                    continue
                if xf.get('rot','0')!='0':
                    checks.append(label+" · 旋转对象需目检")
                    continue
                off,ext=xf.find('a:off',NS),xf.find('a:ext',NS)
                if off is None or ext is None: continue
                x,y=int(off.get('x')),int(off.get('y'))
                w,h=int(ext.get('cx')),int(ext.get('cy'))
                if x<-9525 or y<-9525 or x+w>W+9525 or y+h>H+9525:
                    checks.append(label+" · 超出画布，核实是否有意出血")
                if not t: continue
                if y+h>.90*H: checks.append(label+" · 核查舞台下沿遮挡")
                boxes.append((label,x,y,w,h))
                for run in shape.findall('.//a:rPr',NS):
                    sz=float(run.get('sz','0'))/100
                    if sz: sizes.append(sz)
                    fg=run.find('a:solidFill/a:srgbClr',NS)
                    if bg is not None and fg is not None and shape.find('p:spPr/a:solidFill',NS) is None:
                        l1,l2=sorted(luminance(v.get('val')) for v in (bg,fg))
                        if (l2+.05)/(l1+.05)<(3 if sz>=18 else 4.5): checks.append(label+" · 与纯色页底对比偏低，复核实际背景")
            for (a,x,y,w,h),(b,u,v,l,m) in combinations(boxes,2):
                area=max(0,min(x+w,u+l)-max(x,u))*max(0,min(y+h,v+m)-max(y,v))
                if area>.08*min(w*h,l*m): checks.append(f'{a} / {b} · 文本框相交，检查字形')
            if chars>85: checks.append("正文偏多，分离主结论与备查材料")
            if not count: checks.append("未发现顶层可编辑文字，确认是否为纯图页")
            if sizes and min(sizes)*12700/H<.025: checks.append("小字不足页高的 2.5%，请在后排复核")
            if sizes and max(sizes)*12700/H<.057:checks.append("缺少明显的主视觉文字，核对焦点")
            report.append(dict(page=page,characters=chars,text_boxes=count,
                               min_pt=min(sizes,default=None),max_pt=max(sizes,default=None),
                               review=list(dict.fromkeys(checks))))
        if not report: raise ValueError('未读到幻灯片')
        return report

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('input',type=Path)
    ap.add_argument('--json',action='store_true')
    ap.add_argument('--strict',action='store_true')
    a=ap.parse_args()
    try: report=audit(a.input)
    except (KeyError,ET.ParseError,ValueError,OSError,zipfile.BadZipFile,AttributeError,TypeError,ZeroDivisionError) as err:
        ap.error("无法解析标准 PPTX · "+str(err))
    if a.json: print(json.dumps(report,ensure_ascii=False,indent=2))
    else:
        for r in report:
            print('P%02d  %d 字  %d 文本框  '%(r['page'],r['characters'],r['text_boxes'])+(' / '.join(r['review']) or '未触发规则'))
    if a.strict and any(p['review'] for p in report): raise SystemExit(1)
