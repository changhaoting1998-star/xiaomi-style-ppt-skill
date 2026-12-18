// Export the validated layout. Neither backend downloads resources.
import fs from 'node:fs/promises';
import path from 'node:path';
import {createRequire} from 'node:module';
import {pathToFileURL} from 'node:url';

const [input,output,engine='artifact',renderDir] = process.argv.slice(2);
if (!input || !output || !['artifact','pptxgenjs'].includes(engine)) {
  throw Error('node export.mjs plan.json deck.pptx [artifact|pptxgenjs] [render-folder (artifact only)]');
}
const requireFromProject=createRequire(path.resolve('package.json'));
const requireHere=createRequire(import.meta.url);
function locate(name) {
  try { return requireFromProject.resolve(name); }
  catch { return requireHere.resolve(name); }
}
const plan=JSON.parse(await fs.readFile(input,'utf8'));
const {width,height}=plan;
const font=process.env.PPT_FONT || (process.platform==='darwin'?'PingFang SC':process.platform==='win32'?'Microsoft YaHei':'Noto Sans CJK SC');
const position=([left,top,width,height])=>({left,top,width,height});
if (engine==='artifact') {
  const {Presentation,PresentationFile}=await import(pathToFileURL(locate('@oai/artifact-tool')).href);
  const deck=Presentation.create({slideSize:{width,height}});
  if (renderDir) await fs.mkdir(renderDir,{recursive:true});
  for (const [index,p] of plan.slides.entries()) {
    const slide=deck.slides.add();
    slide.background.fill=p.bg;
    for (const [j,e] of p.elements.entries()) {
      const pos=position(e.box);
      if(e.src) {
        const [mime,b64]=e.src.split(',');
        const data=Uint8Array.from(Buffer.from(b64,'base64'));
        slide.images.add({blob:data.buffer,contentType:mime.slice(5,-7),fit:'contain',alt:e.alt,position:pos});
        continue;
      }
      const obj=slide.shapes.add({name:e.role+'-'+j,geometry:'textbox',position:pos,
        fill:'none',line:{width:0,fill:'none',style:'solid'}});
      obj.text=e.text;
      obj.text.style={typeface:font,fontSize:e.size,bold:e.bold,color:e.color,alignment:e.align,
        verticalAlignment:'middle',wrap:'none',autoFit:'none',insets:{left:0,top:0,right:0,bottom:0}};
    }
    slide.speakerNotes.text=p.notes;
    if (renderDir) {
      const png=await deck.export({slide,format:'png',scale:1});
      await fs.writeFile(path.join(renderDir,String(index+1).padStart(3,'0')+'.png'),new Uint8Array(await png.arrayBuffer()));
    }
  }
  await (await PresentationFile.exportPptx(deck)).save(output);
} else {
  if(renderDir) throw Error('PNG rendering requires the artifact backend');
  const PptxGenJS=requireFromProject(locate('pptxgenjs'));
  const deck=new PptxGenJS();
  deck.author='Keynote studio';
  deck.title=plan.title;
  deck.defineLayout({name:'STAGE',width:width/96,height:height/96});
  deck.layout='STAGE';
  for(const p of plan.slides) {
    const slide=deck.addSlide();
    slide.background={color:p.bg.slice(1)};
    for (const [j,e] of p.elements.entries()) {
      const [x,y,w,h]=e.box.map(n=>n/96);
      if(e.src) {
        slide.addImage({data:e.src,x,y,w,h,sizing:{type:'contain',w,h},altText:e.alt});
      } else {
        slide.addText(e.text,{x,y,w,h,objectName:e.role+'-'+j,margin:0,fontFace:font,
          fontSize:e.size*.75,color:e.color.slice(1),bold:e.bold,align:e.align,valign:'middle',
          paraSpaceAfter:0,paraSpaceBefore:0,wrap:false,lang:'zh-CN'});
      }
    }
    slide.addNotes(p.notes);
  }
  await deck.writeFile({fileName:output});
}
