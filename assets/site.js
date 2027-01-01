(function () {
  var doc = document.documentElement;
  var bar = document.getElementById('progress');
  var toTop = document.getElementById('toTop');
  function onScroll() {
    var max = doc.scrollHeight - doc.clientHeight;
    var p = max > 0 ? Math.min(1, Math.max(0, doc.scrollTop / max)) : 0;
    if (bar) bar.style.transform = 'scaleX(' + p + ')';
    if (toTop) toTop.classList.toggle('show', doc.scrollTop > 650);
  }
  window.addEventListener('scroll', onScroll, {passive: true});
  onScroll();

  var box = document.querySelector('.toc-box');
  if (box && window.matchMedia('(max-width: 900px)').matches) box.open = false;

  var btn = document.getElementById('menuBtn');
  var drawer = document.getElementById('tocDrawer');
  var overlay = document.getElementById('drawerOverlay');
  var closeBtn = document.getElementById('closeDrawer');
  var target = document.getElementById('drawerToc');
  var src = document.querySelector('.toc-box .toc-list');
  if (src && target && !target.children.length) target.appendChild(src.cloneNode(true));

  function openDrawer() {
    if (!drawer) return;
    drawer.classList.add('open');
    drawer.setAttribute('aria-hidden', 'false');
    if (overlay) overlay.classList.add('show');
    if (btn) btn.setAttribute('aria-expanded', 'true');
    document.body.classList.add('drawer-open');
  }
  function closeDrawer() {
    if (!drawer) return;
    drawer.classList.remove('open');
    drawer.setAttribute('aria-hidden', 'true');
    if (overlay) overlay.classList.remove('show');
    if (btn) btn.setAttribute('aria-expanded', 'false');
    document.body.classList.remove('drawer-open');
  }
  if (btn) btn.addEventListener('click', openDrawer);
  if (closeBtn) closeBtn.addEventListener('click', closeDrawer);
  if (overlay) overlay.addEventListener('click', closeDrawer);
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') closeDrawer();
  });
  if (target) target.addEventListener('click', function (e) {
    if (e.target.closest && e.target.closest('a')) closeDrawer();
  });
  window.addEventListener('resize', function () {
    if (window.innerWidth > 900) closeDrawer();
  });
})();

(function () {
  function norm(value) {
    return String(value || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '');
  }

  var grid = document.getElementById('courseGrid');
  if (grid) {
    var cards = Array.prototype.slice.call(grid.querySelectorAll('.course-card'));
    var search = document.getElementById('catalogSearch');
    var count = document.getElementById('catalogCount');
    var empty = document.getElementById('catalogEmpty');
    var chips = Array.prototype.slice.call(document.querySelectorAll('#categoryFilters .filter-chip'));
    var active = 'all';
    function applyCatalog() {
      var terms = norm(search ? search.value : '').trim().split(/\s+/).filter(Boolean);
      var visible = 0;
      cards.forEach(function (card) {
        var haystack = norm(card.getAttribute('data-search') || '');
        var categoryOk = active === 'all' || card.getAttribute('data-category') === active;
        var queryOk = terms.every(function (term) { return haystack.indexOf(term) !== -1; });
        var show = categoryOk && queryOk;
        card.hidden = !show;
        if (show) visible += 1;
      });
      if (count) count.textContent = visible === cards.length
        ? visible + ' contenus'
        : visible + ' contenus sur ' + cards.length;
      if (empty) empty.hidden = visible !== 0;
    }
    chips.forEach(function (chip) {
      chip.addEventListener('click', function () {
        active = chip.getAttribute('data-filter') || 'all';
        chips.forEach(function (other) {
          var on = other === chip;
          other.classList.toggle('active', on);
          other.setAttribute('aria-pressed', on ? 'true' : 'false');
        });
        applyCatalog();
      });
    });
    if (search) search.addEventListener('input', applyCatalog);
    applyCatalog();
  }

  var menuSearch = document.getElementById('menuSearch');
  if (menuSearch) {
    var groups = Array.prototype.slice.call(document.querySelectorAll('#siteMenu .menu-group'));
    var menuEmpty = document.getElementById('menuEmpty');
    menuSearch.addEventListener('input', function () {
      var terms = norm(menuSearch.value).trim().split(/\s+/).filter(Boolean);
      var anyGroup = false;
      groups.forEach(function (group) {
        var items = Array.prototype.slice.call(group.querySelectorAll('li[data-search]'));
        var visible = 0;
        items.forEach(function (item) {
          var haystack = norm(item.getAttribute('data-search') || '');
          var ok = terms.every(function (term) { return haystack.indexOf(term) !== -1; });
          item.hidden = !ok;
          if (ok) visible += 1;
        });
        group.hidden = visible === 0;
        if (visible > 0) {
          anyGroup = true;
          if (terms.length) group.open = true;
        }
      });
      if (menuEmpty) menuEmpty.hidden = anyGroup;
    });
  }
})();

(function () {
  if (!window.mermaid || !document.querySelector('pre.mermaid')) return;
  window.mermaid.initialize({
    startOnLoad: false,
    theme: 'base',
    securityLevel: 'loose',
    themeVariables: {
      primaryColor: '#eef8f8',
      primaryTextColor: '#172033',
      primaryBorderColor: '#0e7c86',
      lineColor: '#596579',
      secondaryColor: '#fff7e8',
      tertiaryColor: '#f7f9fc',
      fontFamily: 'Segoe UI, Roboto, Arial, sans-serif',
      fontSize: '14px'
    }
  });
  window.mermaid.run({ querySelector: 'pre.mermaid' }).catch(function (err) {
    console.error('Mermaid', err);
  });
})();


(function () {
  var body = document.body;
  var switchEl = document.querySelector('.niveau-switch');
  if (!body || !body.hasAttribute('data-depth') || !switchEl) return;
  var buttons = Array.prototype.slice.call(switchEl.querySelectorAll('button[data-level]'));
  var saved = null;
  try { saved = window.localStorage.getItem('niveau-lecture'); } catch (e) {}
  var allowed = ['comprendre', 'maitriser', 'approfondir'];
  var current = allowed.indexOf(saved) !== -1 ? saved : (body.getAttribute('data-depth') || 'maitriser');
  function openDetails(open) {
    var details = document.querySelectorAll('details[data-niveau="approfondir"]');
    Array.prototype.forEach.call(details, function (detail) { detail.open = open; });
  }
  function applyDepth(level, persist) {
    if (allowed.indexOf(level) === -1) level = 'maitriser';
    current = level;
    body.setAttribute('data-depth', level);
    buttons.forEach(function (button) {
      var on = button.getAttribute('data-level') === level;
      button.classList.toggle('active', on);
      button.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
    openDetails(level === 'approfondir');
    if (persist) {
      try { window.localStorage.setItem('niveau-lecture', level); } catch (e) {}
    }
  }
  buttons.forEach(function (button) {
    button.addEventListener('click', function () {
      applyDepth(button.getAttribute('data-level'), true);
    });
  });
  applyDepth(current, false);
  window.addEventListener('beforeprint', function () {
    body.setAttribute('data-depth', 'approfondir');
    openDetails(true);
  });
  window.addEventListener('afterprint', function () {
    applyDepth(current, false);
  });
})();
