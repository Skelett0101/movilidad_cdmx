/* Atención al usuario: selector de transporte, pasos, evidencia y mapa, sin recargar la página. */
(function () {
  'use strict';

  var raiz = document.getElementById('au');
  if (!raiz) return;

  var MAX_FOTOS = 6;
  var sistema = '';
  var archivos = [];
  var urls = [];

  /* ---------- Selector de transporte ---------- */
  var toggle = document.getElementById('au-toggle');
  var lista = document.getElementById('au-lista');
  var actual = document.getElementById('au-actual');
  var campoEstacion = document.getElementById('estacion');

  function abrirLista(abrir) {
    lista.hidden = !abrir;
    toggle.setAttribute('aria-expanded', abrir ? 'true' : 'false');
  }

  toggle.addEventListener('click', function () { abrirLista(lista.hidden); });

  document.addEventListener('click', function (e) {
    if (!raiz.querySelector('.au-selector').contains(e.target)) abrirLista(false);
  });

  raiz.querySelectorAll('.au-sis').forEach(function (btn) {
    btn.addEventListener('click', function () {
      raiz.querySelectorAll('.au-sis').forEach(function (b) { b.classList.remove('activo'); });
      btn.classList.add('activo');
      sistema = btn.dataset.clave;

      actual.innerHTML = '';
      actual.appendChild(btn.querySelector('.au-ico').cloneNode(true));

      var texto = document.createElement('span');
      var nombre = document.createElement('b');
      nombre.textContent = btn.dataset.nombre;
      var pista = document.createElement('small');
      pista.textContent = 'Sistema seleccionado · cambia haciendo clic aquí';
      texto.appendChild(nombre);
      texto.appendChild(pista);
      actual.appendChild(texto);

      raiz.style.setProperty('--sis', btn.style.getPropertyValue('--sis'));
      document.getElementById('au-sistema').value = btn.dataset.nombre;
      campoEstacion.setAttribute('list', 'est-' + sistema);
      abrirLista(false);
      marcarNota('');
    });
  });

  /* ---------- Pasos: datos / evidencia (misma pantalla) ---------- */
  var pasos = raiz.querySelectorAll('.au-paso');

  function verPaso(nombre) {
    pasos.forEach(function (p) {
      var activo = p.dataset.vista === nombre;
      p.classList.toggle('activo', activo);
      p.setAttribute('aria-selected', activo ? 'true' : 'false');
      document.getElementById('vista-' + p.dataset.vista).hidden = !activo;
    });
  }

  pasos.forEach(function (p) {
    p.addEventListener('click', function () { verPaso(p.dataset.vista); });
  });

  /* ---------- Evidencia: galería o cámara ---------- */
  var galeria = document.getElementById('au-galeria');
  var camara = document.getElementById('au-camara');
  var thumbs = document.getElementById('au-thumbs');
  var cuenta = document.getElementById('au-cuenta');

  function pintarEvidencia() {
    urls.forEach(function (u) { URL.revokeObjectURL(u); });
    urls = [];
    thumbs.innerHTML = '';

    archivos.forEach(function (archivo, i) {
      var url = URL.createObjectURL(archivo);
      urls.push(url);

      var caja = document.createElement('div');
      caja.className = 'au-thumb';

      var img = document.createElement('img');
      img.src = url;
      img.alt = 'Evidencia ' + (i + 1);

      var quitar = document.createElement('button');
      quitar.type = 'button';
      quitar.textContent = '×';
      quitar.setAttribute('aria-label', 'Quitar evidencia ' + (i + 1));
      quitar.addEventListener('click', function () {
        archivos.splice(i, 1);
        pintarEvidencia();
      });

      caja.appendChild(img);
      caja.appendChild(quitar);
      thumbs.appendChild(caja);
    });

    cuenta.textContent = String(archivos.length);
    cuenta.hidden = archivos.length === 0;
  }

  function agregarArchivos(fuente) {
    Array.prototype.forEach.call(fuente, function (archivo) {
      if (archivos.length >= MAX_FOTOS) return;
      if (!/^image\//.test(archivo.type)) return;
      archivos.push(archivo);
    });
    galeria.value = '';
    camara.value = '';
    pintarEvidencia();
  }

  galeria.addEventListener('change', function () { agregarArchivos(galeria.files); });
  camara.addEventListener('change', function () { agregarArchivos(camara.files); });

  /* ---------- Mapa en capa ---------- */
  var capa = document.getElementById('au-capa');
  var btnMapa = document.getElementById('au-mapa');
  var btnCerrar = document.getElementById('au-capa-cerrar');
  var focoPrevio = null;

  function abrirMapa() {
    focoPrevio = document.activeElement;
    capa.hidden = false;
    btnCerrar.focus();
  }

  function cerrarMapa() {
    if (capa.hidden) return;
    capa.hidden = true;
    if (focoPrevio) focoPrevio.focus();
  }

  btnMapa.addEventListener('click', abrirMapa);
  btnCerrar.addEventListener('click', cerrarMapa);
  capa.addEventListener('click', function (e) { if (e.target === capa) cerrarMapa(); });

  document.addEventListener('keydown', function (e) {
    if (e.key !== 'Escape') return;
    cerrarMapa();
    abrirLista(false);
  });

  /* ---------- Revisión del reporte ---------- */
  var form = document.getElementById('au-form');
  var urlEnvio = form.dataset.url;
  var csrf = form.querySelector('[name="csrfmiddlewaretoken"]');
  var botonEnviar = form.querySelector('.au-enviar');
  var nota = document.getElementById('au-nota');
  var resumen = document.getElementById('au-resumen');
  var resumenLista = document.getElementById('au-resumen-lista');

  function marcarNota(texto) {
    nota.textContent = texto;
  }

  function fila(termino, valor) {
    var dt = document.createElement('dt');
    dt.textContent = termino;
    var dd = document.createElement('dd');
    dd.textContent = valor;
    resumenLista.appendChild(dt);
    resumenLista.appendChild(dd);
  }

  form.addEventListener('submit', function (e) {
    e.preventDefault();

    var descripcion = document.getElementById('descripcion').value.trim();
    var estacion = campoEstacion.value.trim();

    if (!sistema) {
      marcarNota('Primero elige el sistema de transporte.');
      abrirLista(true);
      return;
    }
    if (descripcion.length < 10) {
      marcarNota('Describe los hechos con al menos 10 caracteres.');
      verPaso('datos');
      document.getElementById('descripcion').focus();
      return;
    }
    if (!estacion) {
      marcarNota('Escribe la estación o el punto de referencia.');
      verPaso('datos');
      campoEstacion.focus();
      return;
    }

    /* El reporte se manda como JSON al departamento de Seguridad y jurídico. */
    botonEnviar.disabled = true;
    marcarNota('Enviando el reporte…');

    fetch(urlEnvio, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-CSRFToken': csrf ? csrf.value : ''
      },
      body: JSON.stringify({
        sistema: sistema,
        tipo: document.getElementById('tipo').value,
        descripcion: descripcion,
        estacion: estacion,
        referencias: document.getElementById('referencias').value.trim(),
        evidencia: archivos.map(function (archivo) { return archivo.name; })
      })
    })
      .then(function (respuesta) {
        return respuesta.json().catch(function () { return {}; });
      })
      .then(function (datos) {
        if (!datos.ok) {
          marcarNota(datos.mensaje || 'No se pudo enviar el reporte. Intenta de nuevo.');
          return;
        }

        resumenLista.innerHTML = '';
        fila('Sistema', document.getElementById('au-sistema').value);
        fila('Tipo', document.getElementById('tipo').value);
        fila('Estación', estacion);
        fila('Hechos', descripcion);

        var referencias = document.getElementById('referencias').value.trim();
        if (referencias) fila('Referencias', referencias);

        fila('Evidencia', archivos.length === 0
          ? 'Sin imágenes'
          : archivos.length + (archivos.length === 1 ? ' imagen adjunta' : ' imágenes adjuntas'));
        fila('Enviado a', datos.destino + ' · folio ' + datos.folio);

        resumen.hidden = false;
        resumen.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
        marcarNota(datos.mensaje + ' Folio ' + datos.folio + '.');
      })
      .catch(function () {
        marcarNota('No se pudo enviar el reporte. Revisa tu conexión e intenta de nuevo.');
      })
      .then(function () {
        botonEnviar.disabled = false;
      });
  });

  document.getElementById('au-resumen-cerrar').addEventListener('click', function () {
    resumen.hidden = true;
    verPaso('datos');
  });
})();
