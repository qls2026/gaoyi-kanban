// 阳光高考（学信网 gaokao.chsi.com.cn）最新条目提取 —— 浏览器内执行
(() => {
  const NAME = {zcdh: '招生政策', gzdt: '工作动态', gkzx: '高考资讯'};
  const out = [];
  const seen = new Set();
  document.querySelectorAll('a[href]').forEach(a => {
    const href = a.getAttribute('href') || '';
    const p = href.split('/');
    if (p.length < 6 || !p[4] || !/^\d{8}$/.test(p[4])) return;
    if (!/^[a-z]{2,6}$/.test(p[2])) return;
    if (seen.has(href)) return;
    seen.add(href);
    out.push({
      src: 'chsi',
      col: NAME[p[2]] || p[2],
      date: p[4].slice(0, 4) + '-' + p[4].slice(4, 6) + '-' + p[4].slice(6, 8),
      title: (a.getAttribute('title') || a.textContent).replace(/\s+/g, ' ').trim().slice(0, 120),
      url: 'https://gaokao.chsi.com.cn/' + p.join('/')
    });
  });
  return JSON.stringify(out);
})()
