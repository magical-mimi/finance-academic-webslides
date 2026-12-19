(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const all = (sel, root = document) => [...root.querySelectorAll(sel)];
  const doc = document.documentElement, stage = $('stage'), status = $('status'), viewer = $('viewer');
  const pages = all('article[data-page]'), panels = all('[role="tabpanel"]');
  const chapters = all('.row0 [role="tab"]'), tabs = all('[role="tab"]');
  const colors = all('[data-color]'), key = 'lesson-color:' + location.pathname;
  const focus = el => el.focus({preventScroll:true});
  const first = t => pages.indexOf($(t.getAttribute('aria-controls')).querySelector('article'));
  const chapter = () => chapters.findIndex(t => t.getAttribute('aria-selected') === 'true');
  const pad = n => String(n).padStart(2, '0');
  const fromHash = () => Math.max(0, pages.findIndex(p => '#p' + p.dataset.page === location.hash));
  let index = 0, draft = null, dirty = false;
  function scale() {
    stage.style.setProperty('--scale', Math.min(innerWidth / 1600, innerHeight / 900));
  }
  function fit(target) {
    const page = target instanceof HTMLElement ? target : pages[index], story = page.querySelector('.story');
    if (!page.clientWidth && !page.closest('.print-page')) return true;
    const tooTall = () => {
      const css = getComputedStyle(page);
      return story.offsetHeight +
        parseFloat(css.paddingTop) + parseFloat(css.paddingBottom) > page.clientHeight + 1;
    };
    const tooWide = () => all('.equation,.katex-display,.plot-head,.estimates,.study-grid,.block',page)
      .some(el => el.scrollWidth > el.clientWidth + 2);
    let size = 0;
    page.dataset.size = size;
    while ((tooTall() || tooWide()) && size < 2) page.dataset.size = ++size;
    const crowded = all('.evidence,.finding,.method,.findings,.finding-column,.implication',page)
      .some(el => el.scrollHeight>el.clientHeight+2 || el.scrollWidth>el.clientWidth+2);
    const bad = crowded || tooTall() || tooWide() || page.scrollWidth > page.clientWidth + 1 ||
      all('.rail,footer',page.closest('.print-page') || stage).some(r => r.offsetWidth && r.scrollWidth > r.clientWidth + 1);
    if (page.closest('.print-page')) return !bad;
    stage.toggleAttribute('data-overflow', bad);
    status.hidden = !bad;
    status.textContent = bad ? '本页超出画面，请拆页' : '';
    return !bad;
  }
  function palette(open) {
    $('palette').hidden = !open;
    if(open) status.hidden = true;
    $('colors').setAttribute('aria-expanded', String(open));
  }
  function errorMessage(text) {
    status.hidden = false;
    status.textContent = text;
    setTimeout(() => { if(status.textContent === text) status.hidden = true; }, 2800);
  }
  function theme(name) {
    if (!colors.some(b => b.dataset.color === name)) return;
    doc.dataset.theme = name;
    colors.forEach(b => b.setAttribute('aria-pressed', String(b.dataset.color === name)));
  }
  function show(n, write = true, move = true) {
    if (draft || n < 0 || n >= pages.length) return;
    if(viewer.open) closeImage();
    palette(false);
    index = n;
    const page = pages[n];
    for (const panel of panels) panel.hidden = !panel.contains(page);
    for (const t of tabs) {
      const on = !$(t.getAttribute('aria-controls')).hidden;
      t.setAttribute('aria-selected', String(on));
      t.tabIndex = on ? 0 : -1;
    }
    $('edit').hidden = $('edit').disabled = !page.querySelector('[data-edit]');
    $('prev').disabled = !n;
    $('next').disabled = n === pages.length - 1;
    $('count').innerHTML = '<b>' + pad(n+1) + '</b> / ' + pad(pages.length);
    $('announce').textContent = page.querySelector('h1').textContent;
    const hash = '#p' + (n+1);
    if (write && location.hash !== hash) {
      try { history.pushState(null,'',hash); } catch { location.hash = hash; }
    }
    fit();
    if (move) focus(page);
  }
  tabs.forEach(t => t.onclick = e => {
    if (draft) return;
    show(first(t), true, e.detail > 0);
    if (!e.detail) focus(t);
  });
  $('prev').onclick = () => show(index-1);
  $('next').onclick = () => show(index+1);
  $('colors').onclick = e => {
    const open = $('palette').hidden;
    palette(open);
    if (open && !e.detail) focus($('palette').querySelector('[aria-pressed=true]'));
  };
  colors.forEach(b => b.onclick = () => {
    theme(b.dataset.color);
    try { localStorage.setItem(key, doc.dataset.theme); } catch {}
    palette(false);
    $('announce').textContent = '已切换为' + b.textContent;
    focus($('colors'));
  });
  document.addEventListener('click', e => {
    if (!e.target.closest('#colors,#palette')) palette(false);
  });
  $('full').onclick = async () => {
    try {
      if (document.fullscreenElement) await document.exitFullscreen();
      else await doc.requestFullscreen();
    } catch { errorMessage('浏览器未允许全屏'); }
  };
  document.addEventListener('fullscreenchange', () => {
    $('full').textContent = document.fullscreenElement ? '退出全屏' : '全屏';
    scale();
  });

  // Build only the active navigation path of each leaf. Never switch the live slide.
  function printDeck() {
    if ($('print-deck')) return;
    const deck = document.createElement('div');
    deck.id = 'print-deck';
    for (const page of pages) {
      const sheet = document.createElement('section');
      sheet.className = 'print-page';
      for (let panel = page.parentElement; panel.matches('[role=tabpanel]'); panel = panel.parentElement) {
        const rail = panel.parentElement.querySelector(':scope > .rail').cloneNode(true);
        for (const tab of all('[role=tab]',rail)) {
          tab.setAttribute('aria-selected', String(tab.getAttribute('aria-controls') === panel.id));
          tab.removeAttribute('aria-controls');
          tab.removeAttribute('id');
          tab.tabIndex = -1;
          tab.disabled = false;
        }
        sheet.prepend(rail);
      }
      const copy = page.cloneNode(true);
      for (const field of all('[contenteditable]',copy)) field.removeAttribute('contenteditable');
      const folio = document.createElement('div');
      folio.className = 'print-folio';
      folio.textContent = pad(page.dataset.page) + ' / ' + pad(pages.length);
      sheet.append(copy,folio);
      deck.append(sheet);
    }
    document.body.append(deck);
    for (const copy of all('article',deck)) {
      if (!fit(copy)) copy.setAttribute('data-print-overflow','');
    }
  }
  const clearPrint = () => $('print-deck')?.remove();
  window.addEventListener('beforeprint', printDeck);
  window.addEventListener('afterprint', clearPrint);
  $('pdf').onclick = async () => {
    if ($('pdf').disabled) return;
    palette(false);
    $('pdf').disabled = true;
    try {
      // Formula fonts on never-visited slides may still be unloaded.
      await Promise.all([...document.fonts].filter(f=>f.family.includes('KaTeX')).map(f=>f.load()));
      await document.fonts.ready;
      printDeck();
      await Promise.all(all('img',$('print-deck')).map(im=>im.decode()));
      const issue = $('print-deck').querySelector('[data-print-overflow]');
      if (issue) {
        errorMessage('第 ' + issue.dataset.page + ' 页超出画面，请拆页后导出');
        clearPrint();
        return;
      }
      window.print();
    } catch {
      clearPrint();
      errorMessage('未能导出，请检查浏览器打印权限或图片');
    } finally {
      $('pdf').disabled = false;
    }
  };

  // Only lesson text is editable. Keep the tab structure and chart scales intact.
  function toggleEdit(cancel = false) {
    const page = pages[index];
    if (draft) {
      if (!cancel && !fit()) return;
      all('[data-edit]', page).forEach(el => { el.removeAttribute('contenteditable'); delete el.dataset.lastSafe; });
      if (cancel) page.innerHTML = draft;
      else dirty ||= page.innerHTML !== draft;
      draft = null;
    } else {
      palette(false);
      draft = page.innerHTML;
      all('[data-edit]', page).forEach(el => el.setAttribute('contenteditable','plaintext-only'));
    }
    const on = !!draft;
    tabs.forEach(t => t.disabled = on);
    $('prev').disabled = on || !index;
    $('next').disabled = on || index === pages.length-1;
    $('edit').textContent = on ? '完成编辑' : '编辑文字';
    $('cancel').hidden = !on;
    $('save').hidden = on || !dirty;
    $('colors').hidden = on;
    fit();
    focus(on ? page.querySelector('[data-edit]') || page : page);
  }
  $('edit').onclick = () => toggleEdit();
  $('cancel').onclick = () => toggleEdit(true);
  document.addEventListener('beforeinput', e => {
    if (draft && ['insertParagraph','insertLineBreak','insertFromDrop'].includes(e.inputType)) e.preventDefault();
  });
  document.addEventListener('drop', e => { if (draft) e.preventDefault(); });
  document.addEventListener('input', e => {
    if (!draft || !e.target.matches('[data-edit]')) return;
    if (!fit()) {
      e.target.innerHTML = e.target.dataset.lastSafe ?? '';
      fit();
      errorMessage('文字过长，已撤回本次输入');
    }
    e.target.dataset.lastSafe = e.target.innerHTML;
  });
  document.addEventListener('focusin', e => {
    if (draft && e.target.matches('[data-edit]')) e.target.dataset.lastSafe = e.target.innerHTML;
  });
  document.addEventListener('focusout', e => {
    if (e.target.matches('[data-edit]')) delete e.target.dataset.lastSafe;
  });
  $('save').onclick = () => {
    clearPrint();
    const copy = doc.cloneNode(true);
    copy.querySelector('#pdf').disabled = false;
    copy.querySelector('#stage').classList.remove('ready');
    copy.querySelector('#full').textContent = '全屏';
    copy.querySelector('#save').hidden = true;
    copy.querySelector('#palette').hidden = true;
    copy.querySelector('#status').hidden = true;
    const url = URL.createObjectURL(new Blob(['<!doctype html>\n', copy.outerHTML],{type:'text/html;charset=utf-8'}));
    const link = document.createElement('a');
    link.href = url;
    link.download = document.title + '（修订）.html';
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 30000);
    $('announce').textContent = '已请求下载';
  };

  // Native modal keeps the background inert. Opening and closing never change the slide.
  let enlarged = null;
  function openImage(btn) {
    enlarged = btn;
    const pic = btn.querySelector('img').cloneNode();
    $('zoom').className = btn.classList.contains('white') ? 'white' : btn.classList.contains('dark') ? 'dark' : 'paper';
    $('zoom').replaceChildren(pic);
    viewer.setAttribute('aria-label',pic.alt);
    if (!viewer.open) viewer.showModal();
  }
  function closeImage() {
    viewer.close();
    $('zoom').replaceChildren();
    if(enlarged) focus(enlarged);
    enlarged = null;
  }
  stage.addEventListener('click', e=>{
    const jump=e.target.closest('button.jump');
    if (jump && !draft) { show(Number(jump.dataset.jump)-1); return; }
    const btn=e.target.closest('button.visual');
    if(btn && !draft) openImage(btn);
  });
  viewer.addEventListener('click',closeImage);
  viewer.addEventListener('cancel',e=>{ e.preventDefault(); closeImage(); });
  document.addEventListener('keydown', e => {
    if (e.altKey || e.metaKey || e.ctrlKey || e.shiftKey || e.isComposing || e.defaultPrevented) return;
    const k = e.key, el = e.target;
    if(viewer.open) {
      if (['Escape','Enter',' '].includes(k)) {e.preventDefault(); closeImage();}
      if (k==='ArrowLeft'||k==='ArrowRight') {
        e.preventDefault();
        const group = all('.visual',pages[index]);
        openImage(group[(group.indexOf(enlarged)+(k==='ArrowLeft'?-1:1)+group.length)%group.length]);
      }
      return;
    }
    if (draft) {
      if (k === 'Escape') { e.preventDefault(); toggleEdit(true); }
      return;
    }
    if (el.isContentEditable || el.closest('input,textarea,select,[role=slider]')) return;
    if (!$('palette').hidden) {
      if (k === 'Escape') { e.preventDefault(); palette(false); focus($('colors')); return; }
      if (k.startsWith('Arrow')) {
        e.preventDefault();
        const delta = ['ArrowRight','ArrowDown'].includes(k) ? 1 : -1;
        const at = colors.includes(el) ? colors.indexOf(el) : colors.findIndex(b => b.dataset.color === doc.dataset.theme);
        focus(colors[(at + delta + colors.length) % colors.length]);
        return;
      }
    }
    if (k === 'Escape') { focus(pages[index]); return; }
    if (el.matches('[role=tab]') && ['ArrowLeft','ArrowRight','Home','End'].includes(k)) {
      e.preventDefault();
      const group = all('[role=tab]', el.parentElement);
      const next = {ArrowLeft:group.indexOf(el)-1, ArrowRight:group.indexOf(el)+1, Home:0, End:group.length-1}[k];
      const tab = group[(next+group.length)%group.length];
      show(first(tab), true, false);
      focus(tab);
      return;
    }
    const dest = {ArrowRight:index+1, PageDown:index+1, ArrowLeft:index-1, PageUp:index-1,
      Home:0, End:pages.length-1, ArrowUp:first(chapters[Math.max(chapter()-1,0)]),
      ArrowDown:first(chapters[Math.min(chapter()+1,chapters.length-1)])};
    if (k === ' ' && !el.closest('button,a')) dest[k] = index+1;
    if (!(k in dest)) return;
    e.preventDefault();
    if ((k === 'ArrowUp' && chapter() === 0) || (k === 'ArrowDown' && chapter() === chapters.length-1)) return;
    show(dest[k]);
  });
  window.addEventListener('hashchange', () => {
    if (draft) {
      // Keep unsaved work intact when the presenter uses browser history.
      try { history.replaceState(null,'','#p'+(index+1)); } catch {}
      return;
    }
    show(fromHash(), false);
  });
  window.addEventListener('resize', scale);
  theme(doc.dataset.theme);
  try { theme(localStorage.getItem(key)); } catch {}
  scale();
  show(fromHash(), false, false);
  stage.classList.add('ready');
  document.fonts.addEventListener('loadingdone', fit);
  document.fonts.ready.then(fit);
})();
