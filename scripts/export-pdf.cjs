// Render all lesson pages offline with the same print path as the footer action.
const {pathToFileURL} = require('node:url');
const path = require('node:path');
const fs = require('node:fs');
const assert = require('node:assert/strict');
const os = require('node:os');
function browserDriver() {
  let entry;
  try { entry = require.resolve('playwright'); }
  catch {
    // Codex desktop can supply a managed Node dependency set outside NODE_PATH.
    const managed = path.join(os.homedir(), '.cache', 'codex-runtimes',
      'codex-primary-runtime', 'dependencies', 'node', 'node_modules', 'playwright');
    if (!fs.existsSync(managed)) throw new Error('请通过 NODE_PATH 指向已安装 Playwright 的 node_modules');
    entry = managed;
  }
  return require(entry);
}
const {chromium} = browserDriver();
const [file,output]=process.argv.slice(2);
if(!file || !fs.existsSync(file) || !output || !/\.pdf$/i.test(output) || path.resolve(file)===path.resolve(output))
  throw new Error('node export-pdf.cjs LESSON.html LESSON.pdf');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME_PATH || undefined});
 try {
   const tab=await browser.newPage({offline:true,viewport:{width:1600,height:900}});
   const errors=[];
   tab.on('pageerror',err=>errors.push(err.message));
   await tab.goto(pathToFileURL(path.resolve(file)).href);
   const count=await tab.locator('#stage article[data-page]').count();
   assert(count>0 && await tab.locator('#pdf').count()===1,'需要含整套 PDF 导出功能的网页');
   await tab.evaluate(()=>{window.print=()=>{window.dispatchEvent(new Event('beforeprint'));window.readyToPrint=true}});
   await tab.click('#pdf');
   await tab.waitForFunction(()=>window.readyToPrint || !document.querySelector('#status').hidden);
   if(!await tab.evaluate(()=>window.readyToPrint)) throw new Error(await tab.locator('#status').textContent());
   await tab.emulateMedia({media:'print'});
   await tab.evaluate(async()=>{await document.fonts.ready});
   assert.equal(await tab.locator('.print-page').count(),count,'打印页数不符');
   const bad=await tab.evaluate(()=>Array.from(document.querySelectorAll('.print-page')).flatMap((sheet,i)=>{
     const page=sheet.querySelector('article');
     const boxes=[sheet,...sheet.querySelectorAll('.rail,article,.story,.evidence,.blocks,table')];
     const fail=page.dataset.page!==String(i+1) || page.hasAttribute('data-print-overflow') ||
       boxes.some(e=>e.scrollHeight>e.clientHeight+2 || e.scrollWidth>e.clientWidth+2) ||
       Array.from(sheet.querySelectorAll('img')).some(img=>!img.naturalWidth);
     return fail?[i+1]:[];
   }));
   if(bad.length) throw new Error('打印时排版或图片异常，页码 '+bad.join(', '));
   const result=await tab.pdf({preferCSSPageSize:true,printBackground:true,displayHeaderFooter:false});
   if(errors.length) throw new Error(errors[0]);
   const n=(result.toString('latin1').match(/\/Type\s*\/Page\b/g)||[]).length;
   assert.equal(n,count,'Chromium PDF 页数不符');
   fs.mkdirSync(path.dirname(path.resolve(output)),{recursive:true});
   fs.writeFileSync(output,result);
   console.log(n+' 页 · '+output);
 }finally{await browser.close()}
})().catch(err=>{console.error(err.message);process.exitCode=1});
