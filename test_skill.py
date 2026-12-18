"""Run with python3 -B -m unittest test_skill from the repository root."""
from pathlib import Path
import unittest, sys, tempfile, json, zipfile, itertools, copy
root=Path(__file__).resolve().parent/'xiaomi-style-ppt'
sys.path.insert(0,str(root/'scripts'))
from build import render,html
from audit import audit

demo=json.loads((root/'assets/demo.json').read_text(encoding="utf8"))

class SkillTest(unittest.TestCase):
    def test_aspect_and_bounds(self):
        for ratio in ['4:3','16:9','21:9','4.35:1']:
            d=copy.deepcopy(demo)
            d['ratio']=ratio
            d['slides'].extend([
                dict(kind='price',title='标准版',value='1299',unit='元起',scope='示例',source='虚构'),
                dict(kind='lineup',title='选材',items=[['一','纸'],['二','木'],['三','布']]),
                dict(kind='trend',title='试验',items=[['一月','-1'],['二月','2']],unit='次',scope='示例',source='虚构'),
                dict(kind='chapter',title='再来一次')])
            plan=render(d,root)
            for page in plan['slides']:
                boxes=[e['box'] for e in page['elements']]
                for x,y,w,h in boxes:
                    self.assertTrue(0<=x<x+w<=plan['width'] and 0<=y<y+h<=plan['height']*.9)
                for (x,y,w,h),(X,Y,W,H) in itertools.combinations(boxes,2):
                    self.assertTrue(x+w<=X or X+W<=x or y+h<=Y or Y+H<=y)
    def test_rejects_invalid_facts_and_overflow(self):
        for key,bad in [('source',''),('unit',''),('value','甲'),('value','8'*50),('title','甲'*150),('tone','fake'),('unknown','x')]:
            d=copy.deepcopy(demo)
            d['slides'][3][key]=bad
            with self.assertRaises(ValueError):render(d,root)
    def test_private_path(self):
        with self.assertRaises(ValueError):
            render(dict(title='试',slides=[dict(kind='hero',image='../test_skill.py',alt='试',title='试')]),root)
    def test_escaping(self):
        d=copy.deepcopy(demo)
        d['slides'][0]['title']='<img src=x>'
        s=html(render(d,root))
        self.assertNotIn('<img src=x>',s)
        self.assertIn('&lt;img src=x&gt;',s)
    def test_detect_offscreen(self):
        p='http://schemas.openxmlformats.org/presentationml/2006/main'
        a='http://schemas.openxmlformats.org/drawingml/2006/main'
        r='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
        with tempfile.TemporaryDirectory() as tmp:
            file=Path(tmp)/'fixture.pptx'
            with zipfile.ZipFile(file,'w') as z:
                z.writestr('ppt/presentation.xml',f'<p:presentation xmlns:p="{p}" xmlns:r="{r}"><p:sldIdLst><p:sldId r:id="a"/></p:sldIdLst><p:sldSz cx="100000" cy="100000"/></p:presentation>')
                z.writestr('ppt/_rels/presentation.xml.rels',f'<Relationships><Relationship Id="a" Target="slides/slide5.xml" Type="{r}/slide"/></Relationships>')
                z.writestr('ppt/slides/slide5.xml',f'<p:sld xmlns:p="{p}" xmlns:a="{a}"><p:cSld><p:spTree><p:sp><p:spPr><a:xfrm><a:off x="120000" y="0"/><a:ext cx="20000" cy="20000"/></a:xfrm></p:spPr><p:txBody><a:p><a:r><a:t>主标题</a:t></a:r></a:p></p:txBody></p:sp></p:spTree></p:cSld></p:sld>')
            first=audit(file)[0]
            self.assertEqual(first['characters'],3)
            self.assertTrue(any('超出画布' in t for t in first['review']))
if __name__=='__main__':unittest.main()
