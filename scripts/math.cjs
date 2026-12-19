// A single local KaTeX pass; the HTML receives typeset markup, never a runtime CDN.
const katex = require('../vendor/katex/katex.min.js');
const formulas = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));
const result = formulas.map(([tex, displayMode], i) => {
  try {
    const markup = katex.renderToString(tex, {
      displayMode, throwOnError: true, trust: false, strict: 'error',
      maxExpand: 1000, maxSize: 20, output: 'htmlAndMathml'
    });
    if (/class="katex-error"|style="color:#cc0000/i.test(markup))
      throw Error('命令不受支持，请改用离线可排版的等价写法');
    return markup;
  } catch (error) {
    console.error('公式 '+(i+1)+' 排版失败 '+tex.slice(0,70)+'\n'+error.message.slice(0,250));
    process.exit(1);
  }
});
process.stdout.write(JSON.stringify(result));
