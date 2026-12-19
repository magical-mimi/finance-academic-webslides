// Browser verification for a generated lesson. Requires Node 18+ and Playwright.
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
const args=process.argv.slice(2);
const at=args.indexOf('--baseline');
const baseline=at<0 ? null : args.splice(at,2)[1];
if (at>=0 && (!baseline || !fs.existsSync(baseline))) throw new Error('请指定有效的 --baseline 旧稿.html');
const [file, folder] = args;
if (!file || !fs.existsSync(file)) throw new Error('node check.cjs LESSON.html [screenshot-folder] [--baseline OLD.html]');
const base = pathToFileURL(path.resolve(file)).href;
const screens = [[1600,900],[1366,768],[1024,768],[1440,900],[1920,1080],[2560,1080]];
const results = [];
if (folder) fs.mkdirSync(folder, {recursive:true});

// Count slide text once. KaTeX contains two parallel representations of each formula.
function slideStats() {
  const slides=[...document.querySelectorAll('#stage article[data-page]')];
  if (slides[0]?.classList.contains('cover')) slides.shift();
  let chars=0,plots=0;
  for (const source of slides) {
    const el=source.cloneNode(true);
    plots+=el.querySelectorAll('img,svg.plot').length;
    el.querySelectorAll('.katex,.sr,svg,math,script,style').forEach(n=>n.remove());
    chars+=[...el.textContent.replace(/[\s\u200b\u3000]/gu,'')].length;
  }
  return {pages:slides.length,chars,plots};
}

async function compareContent(browser,current,previous) {
  // A reference HTML file is data only. Keep its scripts and network access disabled.
  const ref=await browser.newPage({offline:true,javaScriptEnabled:false});
  try {
    await ref.goto(pathToFileURL(path.resolve(previous)).href);
    const a=await ref.evaluate(slideStats), b=await current.evaluate(slideStats);
    if (!a.pages || !b.pages) throw new Error('对照需要两份含正文的课件');
    const ratio=(oldValue,newValue)=>oldValue ? (newValue*a.pages/(oldValue*b.pages)).toFixed(2)+' 倍' : '无基数';
    console.log('正文 '+a.pages+' → '+b.pages+' 页，平均每页文字 '+ratio(a.chars,b.chars)+'，图量 '+ratio(a.plots,b.plots)+'，图数 '+a.plots+' → '+b.plots);
    if(b.plots<a.plots) console.warn('请按图号核对缺失或合并的原图。');
  } finally { await ref.close(); }
}

/* Check rendered lesson prose once, without touching images or the source files. */
function reviewLanguage() {
  const errors = new Set(), attention = new Set();
  // Flag likely modal 得 for review. Polyphonic words and quoted language require human judgment.
  const modalBeforeAction = /(?<![获值取使懂记见赚所不赢])得(?=先|再|把|将|知道|了解|核对|计算|检验|确定|比较|区分|重新|考虑|估计|说明|控制|削减|满足|支付|提供|检查|分开|分清|分组|收集|合并)/u;
  const modalAfterPause = /(?:^|[，。！？：]|还|也|就|都|则|仍|通常|往往)得(?!到|分|出|益|失|当|以|力|知|奖|票|名|数)\p{Script=Han}/u;
  const fields = document.querySelectorAll('.brand, .rail button,article :is(h1,h2,h3,p,th,td,dt,dd,figcaption,caption,.method-item,.jump,.section-name,.math,[data-edit],[data-fixed],img,svg text)');
  for (const el of fields) {
    const label = el.closest('article')?.dataset.page || '导航';
    const line = (el.getAttribute('alt') || el.textContent || '').replace(/[\s\u200b\u3000]/gu,'');
    if (!line) continue;
    if (document.documentElement.lang==='en' && /^(?:it (?:is|should be) (?:important|worth|interesting) to (?:note|mention)|as (?:we )?can (?:see|be seen)|the (?:above|following) (?:chart|table|figure) shows)/i.test(el.textContent.trim()))
      attention.add('Slide '+label+' can open with the comparison. Keep the figure or table number nearby.');
    // Review generated prose in context. Never rewrite source titles, quotations or technical terms.
    if (line.includes('如果'))
      attention.add('第 '+label+' 页检查条件句，改用“若”。原题和逐字引文照录');
    if (modalBeforeAction.test(line) || modalAfterPause.test(line))
      attention.add('第 '+label+' 页核对“得”的读音，表示必要的 děi 改用“需”');
    const found = line.match(/不代表|不等于|不足以证明|尚需进一步确认|尚待进一步确认|还需进一步确认|仍需进一步确认|有待进一步证实|不能据此断言/u);
    if(found) errors.add('第 '+label+' 页含“'+found[0]+'”，请直接写明事实、适用条件或检验方法');
    if(/(?:并?不是|并非|不在于)[^。！？]{1,120}(?:而是|而在于)/u.test(line))
      attention.add('第 '+label+' 页有否定对比，检查是否必须纠正具体误解，优先直接陈述');
    if(/(?:值得一提的是|众所周知|毋庸置疑|让我们一起|不禁让人|敲响了警钟|拨开迷雾)/u.test(line) ||
       /(?:[^。！？]{1,5}[。！？]){3}/u.test(line))
      attention.add('第 '+label+' 页检查空泛开场或过度断句');
  }
  // Editorial prompts only. A question can be deliberate, especially in class exercises.
  const concise = el => (el?.textContent || '').replace(/[\s。！？!?，,、]/gu, '');
  for (const slide of document.querySelectorAll('#stage article[data-page]:not(.cover)')) {
    const title = concise(slide.querySelector('h1'));
    const lead = slide.querySelector('.lead');
    const label = '第 '+slide.dataset.page+' 页';
    if (title.length >= 8 && concise(lead).startsWith(title))
      attention.add(label+'导语重复标题，考虑改写为比较基准、量级或适用条件');
    if ([...slide.querySelectorAll('p')].some(el =>
        /^(?:从(?:图|表|上图|下图|上表|下表)[^，。！？]{0,12}?(?:中|里)?(?:我们)?可以(?:看出|看到)|(?:我们)?可以清楚地看到|通过以上分析(?:我们)?可以发现)/u.test(el.textContent.replace(/\s/gu,''))))
      attention.add(label+'可直接说出图表中的发现，保留图号和比较对象');
  }
  return {errors:[...errors],attention:[...attention]};
}

function measure() {
  const problems = [];
  const visible = sel => Array.from(document.querySelectorAll(sel)).filter(el=>el.getClientRects().length);
  const r = el => el.getBoundingClientRect();
  const stage = document.querySelector('#stage'), box = r(stage), foot = r(document.querySelector('footer'));
  const leaves = visible('article[data-page]'), page = leaves[0];
  const style = getComputedStyle(document.documentElement);
  if (style.getPropertyValue('--text-scale').trim()) {
    const scale = Number(style.getPropertyValue('--text-scale'));
    if (scale<2/3 || scale>.75 || !Number.isFinite(scale)) problems.push('字号比例超出紧凑版范围');
    if (Math.abs(foot.height * 900 / box.height - 32)>0.2) problems.push('底栏未保持 32px 设计高度');
    for (const el of visible('footer button, #count, #count b')) {
      const css = getComputedStyle(el);
      if (css.fontWeight !== '300') problems.push('底栏应为 300 细体');
      if (Math.abs(parseFloat(css.fontSize)-13)>.1) problems.push('底栏文字应为 13px');
      const rgb = css.color.match(/[0-9]+/g)?.slice(0,3).map(Number);
      if (!el.matches(':hover') && (!rgb || Math.max(...rgb)-Math.min(...rgb)>3))
        problems.push('底栏文字应为中性灰');
    }
    for (const cell of visible('table tbody th, table tbody td')) {
      const css = getComputedStyle(cell);
      if (parseFloat(css.borderTopWidth) || parseFloat(css.borderBottomWidth))
        problems.push('表体出现逐行横线');
    }
    for (const boundary of visible('table, thead, tfoot')) {
      const css = getComputedStyle(boundary);
      if (Math.max(parseFloat(css.borderTopWidth), parseFloat(css.borderBottomWidth))>1)
        problems.push('表格分隔线超过 1px');
    }
  }
  if (document.querySelector('.note,#hint,.model-note')) problems.push('存在页面尾注或常驻操作说明');
  for (const img of visible('.visual img')) {
    const box=r(img);
    if (!img.alt.trim() || box.width<1 || box.height<1 || getComputedStyle(img).objectFit!=='contain')
      problems.push('图像缺少替代文本、不可见或未完整显示');
    if (r(img.closest('button')).bottom>foot.top+1) problems.push('图像超出正文');
  }
  if (leaves.length !== 1) return ['每次应只显示一页'];
  const dates = visible('.report-date');
  if (document.querySelectorAll('.report-date').length > 1 || dates.some(date=>page.dataset.page!=='1' || !page.contains(date)))
    problems.push('汇报日期应只在首页出现一次');
  for (const date of dates) {
    const editable = date.querySelector('[data-edit]');
    if (!editable || !editable.textContent.trim() || r(date).bottom>foot.top)
      problems.push('首页日期缺失、不可编辑或越界');
    const h = page.querySelector('h1');
    if (!h.classList.contains('sr')) {
      const text = document.createRange();
      text.selectNodeContents(h);
      const a=r(date);
      for (const rect of text.getClientRects()) {
        if (Math.min(a.right,rect.right)>Math.max(a.left,rect.left)+1 &&
            Math.min(a.bottom,rect.bottom)>Math.max(a.top,rect.top)+1)
          problems.push('首页日期与标题相碰');
      }
    }
  }
  if (stage.hasAttribute('data-overflow')) problems.push('内容或导航过满，请拆分');
  if (Math.abs(box.width / box.height - 16/9) > .002 || box.x < -1 || box.y < -1 ||
      box.right > innerWidth+1 || box.bottom > innerHeight+1) problems.push('画面比例或边界');
  for (const el of [document.documentElement,document.body,stage,...visible('main,[role=tabpanel],.rail,article,.story,.evidence,.method,.method-item,.findings,.finding-column,.finding,.implication,.blocks,.block,.cell,.intro,nav,footer,th,td,[data-edit]')]) {
    if (el.scrollHeight > el.clientHeight+2 || el.scrollWidth > el.clientWidth+2)
      problems.push('溢出 ' + (el.className || el.tagName) + ' ' + el.textContent.trim().slice(0,16));
  }
  for (const el of visible('h1,h2,h3,p,button,.block,.row b,.math,table,img')) {
    const b = r(el);
    if (b.left < box.left-1 || b.right > box.right+1 || b.top < box.top-1 || b.bottom > box.bottom+1 ||
       (page.contains(el) && (b.bottom>foot.top+1 || b.top<r(page).top-1)))
      problems.push('画面外 ' + el.textContent.slice(0,15));
    if (el.tagName === 'IMG' && !el.naturalWidth) problems.push('图片加载失败');
  }
  for (const el of visible('.equation,.katex-display,.plot-head,.study-grid,.estimates,aside,dd,dt,caption,.plates,figure,figcaption,[data-fixed]')) {
    if (el.scrollWidth>el.clientWidth+2) problems.push('公式、旁注或表格过宽 '+el.textContent.slice(0,15));
  }
  for (const el of visible('.katex-html > .katex-base')) {
    const box = r(el.closest('.katex-display')||el.closest('td,th,dd,dt,p,h1,h2,h3,.block,article'));
    if (r(el).left<box.left-1 || r(el).right>box.right+1) problems.push('公式越过可用栏宽');
  }
  for (const el of visible('.katex .text')) {
    if (parseFloat(getComputedStyle(el).borderLeftWidth)>0) problems.push('正文样式污染公式');
  }
  for (const svg of visible('svg.plot')) {
    const rect=r(svg), labels=visible('svg.plot text').filter(el=>el.ownerSVGElement===svg).map(r);
    for (const [i,l] of labels.entries()) {
      if(l.left<rect.left-1 || l.right>rect.right+1 || l.bottom>rect.bottom+3) problems.push('图轴文字越界');
      if(labels.slice(i+1).some(v=>Math.min(l.right,v.right)>Math.max(l.left,v.left)+1 &&
        Math.min(l.bottom,v.bottom)>Math.max(l.top,v.top)+1)) problems.push('图轴刻度重叠');
    }
  }
  for (const nav of visible('[role=tablist]')) {
    const active = nav.querySelectorAll('[aria-selected=true]');
    if (active.length!==1 || !document.getElementById(active[0].getAttribute('aria-controls'))?.contains(page))
      problems.push('标签与面板不同步');
  }
  if (window.scrollX || window.scrollY) problems.push('视窗滚动');
  return [...new Set(problems)];
}

(async () => {
  const browser = await chromium.launch({executablePath:process.env.CHROME_PATH || undefined});
  try {
    const tab = await browser.newPage({offline:true,viewport:{width:1600,height:900}});
    tab.setDefaultTimeout(3000);
    tab.on('pageerror',e=>results.push(e.message));
    tab.on('request',r=>{if (/^https?:/.test(r.url())) results.push('外部资源 '+r.url().slice(0,70));});
    await tab.goto(base);
    await tab.evaluate(async()=>{
      await Promise.all([...document.fonts].filter(f=>f.family.includes('KaTeX')).map(f=>f.load()));
      await document.fonts.ready;
    });
    const count = await tab.locator('article[data-page]').count();
    assert(count > 0,'找不到演示页');
    if (baseline) await compareContent(browser,tab,baseline);
    const wording = await tab.evaluate(reviewLanguage);
    results.push(...wording.errors);
    for (const message of wording.attention) console.warn(message);
    assert(['low','medium'].includes(await tab.locator('html').getAttribute('data-density')));
    const english = (await tab.locator('html').getAttribute('lang'))==='en';
    assert.equal(await tab.locator('footer .actions > #pdf:last-child').textContent(),english?'Export PDF':'导出为 PDF');
    if (english) {
      assert.equal(await tab.locator('#edit').textContent(),'Edit text');
      assert.equal(await tab.locator('#next').textContent(),'Next');
      assert.equal(await tab.locator('#colors').textContent(),'Theme');
    }
    if (await tab.locator('html').getAttribute('data-cover') !== 'off')
      assert(await tab.locator('article[data-page="1"].cover').count()===1,'找不到独立封面');
    const active = () => tab.locator('article:visible').getAttribute('data-page');
    for (const [width,height] of screens) {
      await tab.setViewportSize({width,height});
      await tab.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve()))));
      await tab.keyboard.press('Home');
      for (let i=1;i<=count;i++) {
        assert.equal(await active(),String(i));
        for (const issue of await tab.evaluate(measure)) results.push(width+'×'+height+' 第 '+i+' 页 '+issue);
        if (width===1600 && await tab.locator('.visual:visible').count()) {
          const imgs=tab.locator('article:visible .visual img');
          await tab.locator('article:visible .visual').first().click();
          const viewer=tab.locator('#viewer[open] img');
          assert.equal(await viewer.getAttribute('alt'),await imgs.first().getAttribute('alt'));
          if (await imgs.count()>1) {
            await tab.keyboard.press('ArrowRight');
            assert.equal(await viewer.getAttribute('alt'),await imgs.nth(1).getAttribute('alt'));
            await tab.keyboard.press('ArrowLeft');
          }
          await tab.keyboard.press('Escape');
          assert.equal(await tab.locator('#viewer[open]').count(),0);
          assert.equal(await active(),String(i));
          await tab.keyboard.press('Escape');
        }
        if (folder && width===1600) await tab.screenshot({path:path.join(folder,'p'+String(i).padStart(3,'0')+'.png')});
        if (i<count) await tab.keyboard.press('ArrowRight');
      }
    }
    await tab.setViewportSize({width:1280,height:720});
    await tab.keyboard.press('Home');
    if (count>1) {
      await tab.keyboard.press('ArrowRight'); await tab.keyboard.press('ArrowLeft');
      assert.equal(await active(),'1');
    }
    const chapters=tab.locator('.row0 [role=tab]');
    if (await chapters.count()>1) {
      await tab.keyboard.press('ArrowDown'); assert.equal(await chapters.nth(1).getAttribute('aria-selected'),'true');
      await tab.keyboard.press('ArrowUp'); assert.equal(await active(),'1');
    }
    for(const t of await tab.locator('[role=tab]').all()) {
      const pathIds=await t.evaluate(el=>{
        const ids=[];
        for(let panel=el.closest('[role=tabpanel]');panel;panel=panel.parentElement.closest('[role=tabpanel]'))
          ids.unshift(panel.getAttribute('aria-labelledby'));
        return ids;
      });
      for(const id of pathIds) {
        const parent=tab.locator('#'+id);
        if(await parent.getAttribute('aria-selected')!=='true') await parent.click();
      }
      await t.click();
      assert.equal(await t.getAttribute('aria-selected'),'true');
    }
    for (const link of await tab.locator('button[data-jump]').all()) {
      const source=await link.evaluate(el=>el.closest('article').dataset.page);
      await tab.keyboard.press('Escape');
      await tab.keyboard.press('Home');
      for(let i=1;i<Number(source);i++) await tab.keyboard.press('ArrowRight');
      await link.click();
      assert.equal(await active(),await link.getAttribute('data-jump'));
    }
    const before=await active(), palettes=new Set();
    for(const option of await tab.locator('#palette button').all()){
      await tab.click('#colors'); await option.click();
      assert.equal(await active(),before);
      palettes.add(await tab.locator('#stage').evaluate(el=>getComputedStyle(el).backgroundColor));
    }
    assert.equal(palettes.size,4);
    await tab.reload();
    assert.equal(await active(),before);
    if (await tab.isEnabled('#edit')) {
      await tab.click('#edit');
      await tab.keyboard.press('ArrowLeft'); assert.equal(await active(),before);
      await tab.keyboard.press('Escape'); assert.equal(await active(),before);
    }
    const startUrl=tab.url();
    await tab.evaluate(()=>{window.print=()=>{window.dispatchEvent(new Event('beforeprint'));window.printReady=true}});
    await tab.click('#pdf');
    await tab.waitForFunction(()=>window.printReady || !document.querySelector('#status').hidden,null,{timeout:12000});
    assert.equal(await tab.locator('.print-page').count(),count,await tab.locator('#status').textContent());
    assert.equal(await tab.locator('.print-page footer,.print-page [data-print-overflow]').count(),0);
    await tab.evaluate(()=>window.dispatchEvent(new Event('afterprint')));
    assert.equal(await tab.locator('#print-deck').count(),0);
    assert.equal(await active(),before);
    assert.equal(tab.url(),startUrl);
    if(results.length) throw new Error(results.slice(0,18).join('\n'));
    console.log('通过 · '+count+' 页 × '+screens.length+' 种视窗，标签、四向键、四套配色、编辑、页码定位与整套打印预览正常');
  } finally { await browser.close(); }
})().catch(e=>{console.error(e.message);process.exitCode=1;});
