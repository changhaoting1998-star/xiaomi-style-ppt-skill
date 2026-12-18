"""Validate a keynote storyboard and render it into a portable scene plan and HTML."""
import argparse, base64, json, math, re, unicodedata
from html import escape
from pathlib import Path

PALETTE = {
    "dark": ["#08090C", "#F8F8F6", "#C0C2CC", "#F3CDA7"],
    "light": ["#F3F2F6", "#18191D", "#505360", "#943E27"],
    "night": ["#07152B", "#F6FAFF", "#BACBE2", "#96D2FF"],
}
SIMPLE = {"opening","statement","chapter","closing"}
NEEDS = {"metric","price","compare","trend"}
KINDS = SIMPLE | NEEDS | {"hero","photo","lineup"}
FIELDS = {"kind","title","notes","tone","scope","source"}
EXTRA = {"metric":{"value","unit"},"price":{"value","unit"},
         "hero":{"image","alt","side","detail"},"photo":{"image","alt"},
         "lineup":{"items"},"compare":{"items"},"trend":{"items","unit"}}

def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def string(obj, key):
    s = obj.get(key)
    require(isinstance(s,str) and s.strip() and not re.search('[\x00-\x08\x0b-\x1f]',s),
            f"请填写有效的 {key}")
    return s.strip()

def em(text):
    return sum(1 if unicodedata.east_asian_width(c) in "WFA" else
               .36 if c in " .,'il:!" else .71 for c in text)

def blob(root, name):
    file=(root/name).resolve()
    require(root in file.parents and file.is_file(), "图片需放在输入文件同目录或子目录")
    require(file.stat().st_size<=24*1024**2, "单图超过 24 MB，请先压缩")
    b=file.read_bytes()
    typ="png" if b.startswith(b"\x89PNG\r\n\x1a\n") else "jpeg" if b.startswith(b"\xff\xd8\xff") else ""
    require(typ, "仅支持 PNG、JPEG")
    return "data:image/"+typ+";base64,"+base64.b64encode(b).decode()

def render(d, root):
    require(isinstance(d,dict) and set(d)<={"title","slides","ratio","demo"}, "检查顶层字段")
    ratio=d.get("ratio","16:9")
    require(isinstance(ratio,str) and re.fullmatch(r'\d{1,4}(?:\.\d{1,3})?:\d{1,4}(?:\.\d{1,3})?',ratio),"画幅用 宽:高 表示")
    a,b=map(float,ratio.split(":"))
    require(b and 1.32<=a/b<=4.5, "支持 4:3 至 4.5:1")
    W,H=round(720*a/b),720
    slides=d.get("slides")
    require(isinstance(slides,list) and slides,"缺少 slides")
    demo=d.get("demo",False)
    require(type(demo)==bool,"demo 必须是布尔值")
    result={"title":string(d,"title"),"width":W,"height":H,"slides":[],"warnings":[]}
    for i,s in enumerate(slides,1):
        tag=f'第 {i} 页'
        def warn(m): result["warnings"].append(tag+" · "+m)
        try:
            require(isinstance(s,dict),"需要页面对象")
            kind=string(s,"kind")
            require(kind in KINDS, "未知页型 "+kind)
            extra=set(s)-FIELDS-EXTRA.get(kind,set())
            require(not extra, f"本页有未使用字段 {sorted(extra)}")
            tone=string(s,"tone") if "tone" in s else "dark"
            require(tone in PALETTE,"未知配色")
            bg,fg,muted,accent=PALETTE[tone]
            title=string(s,"title")
            notes=string(s,"notes") if "notes" in s else ""
            if not notes: warn("补口播和翻页时机")
            if kind in NEEDS:
                string(s,"scope")
                string(s,"source")
            source=string(s,"source") if "source" in s else ""
            if source: notes+="\n依据 · "+source
            if re.search(r"第一|领先|唯一|首创|最强|全球首|百分之百|[0-9]",title) and not source:
                warn("复核标题中的数字或绝对判断，补来源和范围")
            if demo: notes="虚构示例，不能作为实测数据\n"+notes
            elements=[]
            def text(role,t,x,y,w,h,size,color=fg,align="center",bold=False,minimum=28):
                require(isinstance(t,str) and t.strip(),role+" 不能为空")
                length=max(em(line) for line in t.split("\n"))
                px=math.floor(min(size,H*h/(1.32*len(t.split("\n"))),W*w*.94/max(.1,length)))
                require(px>=minimum,role+" 过长，请缩写或拆页，勿缩小到不可读")
                elements.append(dict(role=role,text=t,box=[round(x*W),round(y*H),round(w*W),round(h*H)],
                                     size=px,color=color,align=align,bold=bold))
            if kind in SIMPLE:
                big=kind in {"opening","chapter"}
                text("headline",title,.07,.205,.86,.46,106 if big else 80,accent if kind=="chapter" else fg,
                     bold=big,minimum=42)
            elif kind in {"metric","price"}:
                value=string(s,"value")
                unit=string(s,"unit")
                require(re.search(r'\d',value),"value 缺少数字")
                text("headline",title,.07,.127,.86,.133,52)
                # Reserve a separate baseline for the unit so it never competes with the figure.
                size=min(192, W*.80/(em(value)+em(unit)*.38+.14))
                vw=em(value)*size*1.06/W
                uw=em(unit)*size*.38*1.06/W
                start=(1-vw-uw-.014)/2
                text("figure",value,start,.275,vw,.415,size,accent,"right",True,76)
                text("unit",unit,start+vw+.014,.482,uw,.151,size*.38,accent,"left",False,28)
            elif kind in {"compare","lineup","trend"}:
                items=s.get("items")
                require(isinstance(items,list) and 2<=len(items)<=(5 if kind=="trend" else 3),"项目数量不合适")
                require(all(isinstance(r,list) and len(r)==2 and all(isinstance(t,str) and t.strip() for t in r) for r in items),
                        "items 每项需要 [标签, 内容] 两个字符串")
                require(len({r[0] for r in items})==len(items),"标签重复")
                require(all("\n" not in t for row in items for t in row),"并排数据请用单行")
                if kind=="trend":
                    unit=string(s,"unit")
                    require(all(re.fullmatch(r'-?\d{1,10}(?:\.\d{1,6})?',v) for _,v in items),"趋势值需为十进制数")
                    title+="（"+unit+"）"
                text("headline",title,.07,.108,.86,.15,60,bold=True,minimum=38)
                step=.9/len(items)
                size=min(96 if kind=="compare" else 68,W*(step-.03)*.94/max(em(r[1]) for r in items))
                for j,(label,value) in enumerate(items):
                    x=.065+j*step
                    text("label",label,x,.334,step-.03,.105,36,muted)
                    text("result",value,x,.445,step-.03,.23,size,
                         accent if j==len(items)-1 and kind!="lineup" else fg,bold=True,minimum=36)
            else:
                alt=string(s,"alt")
                image=blob(root,string(s,"image"))
                if kind=="photo":
                    box=[.055,.046,.89,.621]
                    text("caption",title,.06,.68,.88,.105,41)
                else:
                    side=s.get("side","right")
                    require(side in ("left","right"),"side 是图片所在一侧")
                    left=.065 if side=="right" else .59
                    box=[.46 if side=="right" else .035,.07,.50,.661]
                    text("headline",title,left,.17,.35,.32,64,fg,"left",True,36)
                    if "detail" in s:
                        text("detail",string(s,"detail"),left,.50,.35,.18,34,muted,"left")
                elements.append(dict(role="image",src=image,alt=alt,box=[round(p*(W if j%2==0 else H)) for j,p in enumerate(box)]))
            footer=string(s,"scope") if "scope" in s else ""
            if demo: footer="虚构示例"+("  ·  "+footer if footer else "")
            if footer:
                text("scope",footer,.052,.795,.896,.081,24,muted,minimum=20)
            if len(elements)>1 and sum(len(e.get("text","")) for e in elements)>65:
                warn("核对是否应拆为主讲页和备查页")
            result["slides"].append(dict(kind=kind,tone=tone,bg=bg,notes=notes.strip(),elements=elements))
            if i>=3:
                last=result["slides"][-3:]
                if len({p["kind"] for p in last})==1:warn("连续三页同构，确认是否在做有意递进")
                if last[0]["tone"]==last[2]["tone"]!=last[1]["tone"]:warn("明暗来回切换，检查是否对应情节转折")
        except ValueError as err:
            raise ValueError(tag+" · "+str(err)) from err
    return result

def html(plan):
    W,H=plan["width"],plan["height"]
    out=['<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>'+escape(plan["title"])+'</title>',"""
<style>
*{box-sizing:border-box}body{margin:0;background:#202124;color:#ddd;font-family:"PingFang SC","Microsoft YaHei",sans-serif}
main{display:grid;place-items:center;height:100dvh}section{position:relative;container-type:inline-size;overflow:hidden}
section>*{position:absolute;margin:0;display:flex;align-items:center;line-height:1.2;white-space:pre;object-fit:contain}
aside{position:fixed;bottom:0;padding:14px;background:#202124ef;max-width:100%;white-space:pre-wrap}
nav{position:fixed;right:1rem;bottom:.5rem;font:14px system-ui;opacity:.12}nav:hover,nav:focus-within{opacity:1}button{font:inherit}
[hidden]{display:none!important}@media print{main{display:block;height:auto}section{break-after:page;width:100%!important}nav,aside{display:none}*{print-color-adjust:exact}}
</style><main>"""]
    for i,p in enumerate(plan["slides"]):
        out.append(f'<section style="background:{p["bg"]};aspect-ratio:{W}/{H};width:min(100vw,{W/H*100}dvh)"'+(' hidden' if i else '')+'>')
        for e in p["elements"]:
            x,y,w,h=e["box"]
            css=f'left:{100*x/W}%;top:{100*y/H}%;width:{100*w/W}%;height:{100*h/H}%;'
            if "src" in e:
                out.append(f'<img style="{css}" alt="{escape(e["alt"])}" src="{e["src"]}">')
            else:
                align={"center":"center","left":"flex-start","right":"flex-end"}[e["align"]]
                css+=f'justify-content:{align};text-align:{e["align"]};font-size:{100*e["size"]/W}cqw;color:{e["color"]};font-weight:{700 if e["bold"] else 400}'
                out.append(f'<p style="{css}">'+escape(e["text"])+'</p>')
        out.append('</section><aside hidden>'+escape(p["notes"])+'</aside>')
    out.append("""</main><nav><button id="prev">←</button> <span></span> <button id="next">→</button> <button id="tips">讲者备注 N</button></nav>
<script>
const pages=[...document.querySelectorAll('section')],notes=[...document.querySelectorAll('aside')];
let i=0,show=false;
function go(delta){i=Math.max(0,Math.min(pages.length-1,i+delta));pages.forEach((p,j)=>{p.hidden=j!==i;notes[j].hidden=j!==i||!show});document.querySelector('span').textContent=(i+1)+' / '+pages.length}
document.querySelector('#prev').onclick=()=>go(-1);document.querySelector('#next').onclick=()=>go(1);
document.querySelector('#tips').onclick=()=>{show=!show;go(0)};
onkeydown=e=>{if(e.key==='ArrowRight'||(e.key===' '&&e.target.tagName!=='BUTTON'))go(1);if(e.key==='ArrowLeft')go(-1);if(e.key.toLowerCase()==='n')document.querySelector('#tips').click()};
onbeforeprint=()=>pages.forEach(p=>p.hidden=false);onafterprint=()=>go(0);go(0)
</script></html>""")
    return ''.join(out)

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input",type=Path)
    ap.add_argument("output",type=Path)
    args=ap.parse_args()
    try:
        data=render(json.loads(args.input.read_text(encoding="utf8")),args.input.resolve().parent)
        args.output.mkdir(parents=True,exist_ok=True)
        for name,content in [("plan.json",json.dumps(data,ensure_ascii=False,indent=2)),("index.html",html(data))]:
            (args.output/name).write_text(content,encoding="utf8")
        print(str(len(data["slides"]))+" 页",*data["warnings"],sep="\n")
    except (ValueError,OSError) as err:
        ap.error(str(err))
