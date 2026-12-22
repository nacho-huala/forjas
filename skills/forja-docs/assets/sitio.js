(function () {
  'use strict';
  var raiz = document.documentElement, clave = 'forja-docs-tema';
  var $ = function (s, d) { return (d || document).querySelector(s); };
  var $$ = function (s, d) { return Array.prototype.slice.call((d || document).querySelectorAll(s)); };

  function mostrar(mover) {
    var h = decodeURIComponent(location.hash.slice(1)), el = h && document.getElementById(h);
    var vista = el ? el.closest('.vista') : $('.vista'), grupo = el && el.closest('.grupo');
    if (!vista) return;
    $$('.vista').forEach(function (v) { v.classList.toggle('activa', v === vista); });
    var grupos = $$('.grupo', vista);
    if (grupos.length) {
      grupo = grupo || $('.grupo.activa', vista) || grupos[0];
      grupos.forEach(function (g) { g.classList.toggle('activa', g === grupo); });
    }
    $$('.lateral a, .grupos a').forEach(function (a) {
      var id = decodeURIComponent(a.hash.slice(1));
      if (id === vista.id || (grupo && id === grupo.id)) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current');
    });
    document.title = $('h1', vista).textContent + ' | ' + $('.proyecto').textContent;
    if (!mover) return;
    if (el && el !== vista && el !== grupo) el.scrollIntoView();
    else if (!grupo || el !== grupo) { scrollTo(0, 0); vista.focus({ preventScroll: true }); }
  }
  addEventListener('hashchange', function () { mostrar(true); });
  mostrar(!!location.hash);

  $('#tema').addEventListener('click', function () {
    var t = raiz.dataset.tema === 'oscuro' ? 'claro' : 'oscuro';
    window.ponerTema(t);
    try { localStorage.setItem(clave, t); } catch (e) { /* sin almacenamiento: dura esta visita */ }
  });

  // Tablas: ficha con todas las columnas y resalte de relaciones.
  var dialogo = $('#dialogo');
  function abrir(nombre) {
    var f = $$('.ficha[data-ficha]').filter(function (x) { return x.dataset.ficha === nombre; })[0];
    if (!f || !dialogo.showModal) return;
    dialogo.replaceChildren(f.cloneNode(true));
    dialogo.setAttribute('aria-label', 'Tabla ' + nombre);
    var b = document.createElement('button');
    b.className = 'boton'; b.type = 'button'; b.textContent = 'Cerrar';
    b.addEventListener('click', function () { dialogo.close(); });
    $('header', dialogo).append(b);
    if (!dialogo.open) dialogo.showModal();
    dialogo.scrollTop = 0;
  }
  if (dialogo) {
    dialogo.addEventListener('click', function (e) { if (e.target === dialogo) dialogo.close(); });
    dialogo.addEventListener('click', function (e) { if (e.target.closest('a')) dialogo.close(); });
  }
  document.addEventListener('click', function (e) {
    var t = e.target.closest('[data-tabla]');
    if (t) abrir(t.dataset.tabla);
  });
  document.addEventListener('keydown', function (e) {
    var t = e.target.closest && e.target.closest('g[data-tabla]');
    if (t && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); abrir(t.dataset.tabla); }
  });
  $$('svg.er').forEach(function (svg) {
    function enfocar(n) {
      svg.classList.toggle('enfoca', !!n);
      var vivas = {}; vivas[n] = 1;
      $$('.rel', svg).forEach(function (r) {
        var si = r.dataset.a === n || r.dataset.b === n;
        r.classList.toggle('viva', si);
        if (si) { vivas[r.dataset.a] = 1; vivas[r.dataset.b] = 1; }
      });
      $$('.tabla', svg).forEach(function (t) { t.classList.toggle('viva', !!vivas[t.dataset.tabla]); });
    }
    $$('.tabla', svg).forEach(function (t) {
      t.addEventListener('pointerenter', function (e) { if (e.pointerType === 'mouse') enfocar(t.dataset.tabla); });
      t.addEventListener('pointerleave', function () { enfocar(null); });
      t.addEventListener('focus', function () { if (t.matches(':focus-visible')) enfocar(t.dataset.tabla); });
      t.addEventListener('blur', function () { enfocar(null); });
    });
  });

  // Filtros: texto y área.
  $$('[data-filtra]').forEach(function (caja) {
    var zona = document.getElementById(caja.dataset.filtra), texto = $('input', caja), area = $('select', caja), cuenta = $('[role=status]', caja);
    var plano = function (s) { return s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, ''); };
    function filtrar() {
      var q = plano(texto ? texto.value : ''), a = area ? area.value : '', n = 0, items = $$('[data-item]', zona);
      items.forEach(function (i) {
        var si = plano(i.textContent).indexOf(q) >= 0 && (!a || i.dataset.item === a);
        i.hidden = !si; if (si) n++;
      });
      cuenta.textContent = q || a ? (n ? n + ' de ' + items.length : 'Nada coincide. Borra el filtro para ver todo.') : '';
    }
    [texto, area].forEach(function (c) { if (c) c.addEventListener('input', filtrar); });
  });
})();
