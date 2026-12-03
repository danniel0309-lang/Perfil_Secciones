/* Perfil Vial Web: el navegador NO implementa fórmulas de ingeniería;
   envía datos por fetch() a los modelos Python originales vía FastAPI. */
(() => {
  'use strict';
  const $ = (id) => document.getElementById(id);
  const estado = { ejemploVia: false, registro: null, trabajando: false, imagenActual: null, numeroImagen: 0 };
  let timerAviso;
  const textos = {
    longitud_m: 'Longitud', excavacion_m3: 'Excavación',
    relleno_geometrico_m3: 'Relleno geométrico',
    asfalto_compactado_m3: 'Asfalto compactado',
    base_compactada_m3: 'Base compactada',
    pendiente_media_eje_pct: 'Pendiente media del eje',
    secciones: 'Secciones', sumideros: 'Sumideros', tramos: 'Tramos', pozos: 'Pozos', numero_tubos: 'Tubos teóricos',
    numero_cruces: 'Cruces', longitud_tubo_m: 'Longitud efectiva de tubo',
    ancho_izq_m: 'Semiancho IZQ', ancho_der_m: 'Semiancho DER',
    laminas_seccion:'Secciones disponibles', tipo_pendiente:'Modo transversal',
    diametros_exteriores_pulg:'Diámetros exteriores (pulg.)'
  };

  function aviso(mensaje, error = false) {
    const el = $('mensaje');
    el.textContent = mensaje;
    el.className = `toast show${error ? ' error' : ''}`;
    clearTimeout(timerAviso);
    timerAviso = setTimeout(() => { el.className = 'toast'; }, 7000);
  }
  function activar(pantalla) {
    document.querySelectorAll('[data-tab]').forEach(b => b.classList.toggle('active', b.dataset.tab === pantalla));
    document.querySelectorAll('.vista').forEach(s => s.classList.toggle('active', s.id === 'vista-' + pantalla));
    if (pantalla === 'historial') actualizarHistorial().catch(e=>aviso(e.message,true));
  }
  document.querySelectorAll('[data-tab]').forEach(b => b.addEventListener('click', () => activar(b.dataset.tab)));

  function clave() { return sessionStorage.getItem('perfil_web_clave') || ''; }
  function cabeceras(json = false) {
    const h = {};
    if (json) h['Content-Type'] = 'application/json';
    if (clave()) h['X-Access-Key'] = clave();
    return h;
  }
  async function peticion(url, opciones = {}) {
    const res = await fetch(url, { ...opciones, headers: { ...cabeceras(false), ...(opciones.headers || {}) } });
    if (!res.ok) {
      let detalle;
      try { detalle = (await res.json()).detail; } catch { detalle = `Error HTTP ${res.status}`; }
      if (Array.isArray(detalle)) detalle = detalle.map(x => `${x.loc ? x.loc.join('.') + ': ' : ''}${x.msg || x}`).join('; ');
      if (res.status === 401) $('keybar').classList.add('visible');
      throw new Error(String(detalle || 'Error HTTP ' + res.status));
    }
    return res.json();
  }
  $('guardar-clave').addEventListener('click', async () => {
    sessionStorage.setItem('perfil_web_clave', $('clave').value);
    try { await actualizarHistorial(); aviso('Clave aplicada a las peticiones.'); }
    catch (e) { aviso(e.message, true); }
  });
  async function comprobarEstado() {
    try {
      const datos = await peticion('/api/estado');
      $('estado-servidor').textContent = '● Servidor activo · ' + datos.version;
      $('estado-servidor').classList.add('ok');
      $('keybar').classList.toggle('visible', !!datos.clave_requerida);
    } catch { $('estado-servidor').textContent = 'Sin conexión con el servidor'; }
  }

  const nombresVia = ['nombre', 'paso_m', 'ancho_izq_m', 'ancho_der_m', 'bombeo_pct',
    'tipo_pendiente', 'asfalto_m', 'base_m', 'subbase_m', 'rajon_m',
    'incremento_suministro_pct', 'pendiente_minima_pct'];
  function leerVia() {
    const form = $('form-via');
    if (!form.reportValidity()) throw new Error('Revisa los campos obligatorios de Diseño Vial.');
    const d = {};
    for (const n of nombresVia) {
      const val = form.elements[n].value;
      d[n] = n === 'nombre' || n === 'tipo_pendiente' ? val : n === 'paso_m' && val === '' ? null : Number(val);
    }
    d.sumideros = leerFilas('sumideros');
    return d;
  }
  function asignarVia(obj) {
    for (const n of nombresVia) if (obj[n] !== undefined) $('form-via').elements[n].value = obj[n];
    asignarFilas('sumideros', obj.sumideros || []);
  }
  $('archivo-via').addEventListener('change', () => {
    if ($('archivo-via').files.length) { estado.ejemploVia = false; $('ejemplo-via').textContent = 'Usar CSV de ejemplo académico'; }
  });
  $('ejemplo-via').addEventListener('click', () => {
    estado.ejemploVia = true;
    $('archivo-via').value = '';
    $('ejemplo-via').textContent = '✓ Seleccionado: CSV de ejemplo académico';
    aviso('CSV sintético del proyecto seleccionado. Introduce los semianchos en metros.');
  });

  // Una ficha por pozo; los N-1 tramos solo tienen propiedades de tubería.
  const MAX_POZOS=201;
  function nuevaEtiqueta(texto, valor, tipo='text', key='', obligatorio=true) {
    const label=el('label','',texto), input=el('input');
    input.type=tipo; input.dataset.key=key; input.required=obligatorio;
    if(tipo==='number') input.step='any';
    input.value=valor??''; label.appendChild(input);return label;
  }
  function campoDe(card,key){return card.querySelector(`[data-key="${key}"]`);}
  function leerTarjeta(card){
    const obj={};card.querySelectorAll('[data-key]').forEach(c=>{
      obj[c.dataset.key]=c.value;
    });return obj;
  }
  const fichas=()=>[...$('pozos').children].map(leerTarjeta);
  const conexiones=()=>[...$('tramos').children].map(leerTarjeta);
  function selector(label,key,opciones,valor){
    const l=el('label','',label),s=el('select');s.dataset.key=key;
    opciones.forEach(([v,t])=>s.add(new Option(t,v)));s.value=valor??opciones[0][0];l.appendChild(s);return l;
  }
  function actualizarConexiones(){
    const pozos=[...$('pozos').children],tramos=[...$('tramos').children];
    tramos.forEach((t,i)=>{
      const a=pozos[i],b=pozos[i+1];
      const nombre=p=>campoDe(p,'nombre').value.trim();
      t.querySelector('.tramo-nombres').textContent=`${nombre(a)||'Pozo '+(i+1)} → ${nombre(b)||'Pozo '+(i+2)}`;
      const modo=campoDe(t,'modo').value, d=campoDe(t,'diametro_exterior_pulg');
      const cambioAMedido=t.dataset.modoAnterior==='diametro'&&modo==='cotas';t.dataset.modoAnterior=modo;
      d.required=modo==='diametro';d.disabled=modo!=='diametro';d.parentElement.hidden=modo!=='diametro';
      for(const [p,lado] of [[a,'salida'],[b,'entrada']]){
        const batea=campoDe(p,'batea_'+lado),lomo=campoDe(p,'lomo_'+lado);
        batea.readOnly=modo==='diametro';batea.required=modo==='cotas';
        if(modo==='diametro'){
          const v=Number(d.value),l=Number(lomo.value);
          batea.value=d.value!==''&&lomo.value!==''&&v>0?(l-v*0.0254).toFixed(6):'';
          batea.parentElement.firstChild.textContent=`BATEA ${lado} exterior (m) · calculada`;
        }else {if(cambioAMedido)batea.value='';batea.parentElement.firstChild.textContent=`BATEA ${lado} exterior (m) · medida`;}
      }
    });
  }
  function dibujarRed(pozos, tramos){
    $('pozos').replaceChildren();$('tramos').replaceChildren();
    pozos.forEach((p,i)=>{
      const card=el('article','tramo pozo-card');card.dataset.pozo=String(i+1);
      const tit=el('div','tramo-title');tit.appendChild(el('strong','',`POZO ${i+1} · ${i===0?'SALIDA':i===pozos.length-1?'ENTRADA':'ENTRADA Y SALIDA'}`));card.appendChild(tit);
      const comun=el('div','fields');
      comun.append(nuevaEtiqueta('Nombre del pozo',p.nombre,'text','nombre'),nuevaEtiqueta('Abscisa (m)',p.abscisa,'number','abscisa'),nuevaEtiqueta('Cota rasante (m)',p.rasante,'number','rasante'));
      campoDe(comun,'abscisa').min='0';card.appendChild(comun);
      for(const lado of ['entrada','salida']){
        if((lado==='entrada'&&i===0)||(lado==='salida'&&i===pozos.length-1))continue;
        const bloque=el('section','conexion-pozo');bloque.appendChild(el('div','col-title',lado==='entrada'?'ENTRADA · agua que llega del tramo anterior':'SALIDA · agua que sale hacia el tramo siguiente'));
        const campos=el('div','fields');campos.append(nuevaEtiqueta(`LOMO ${lado} exterior (m)`,p['lomo_'+lado],'number','lomo_'+lado),nuevaEtiqueta(`BATEA ${lado} exterior (m)`,p['batea_'+lado],'number','batea_'+lado,false));
        bloque.appendChild(campos);card.appendChild(bloque);
      }
      card.addEventListener('input',actualizarConexiones);$('pozos').appendChild(card);
    });
    for(let i=0;i<pozos.length-1;i++){
      const t=tramos[i]||{};const card=el('article','tramo tramo-config');card.dataset.tramo=String(i+1);
      const titulo=el('div','tramo-title');titulo.appendChild(el('strong','',`TRAMO ${i+1}`));card.append(titulo,el('p','tramo-nombres',''));
      const campos=el('div','fields');
      campos.append(selector('Material','material',[['PVC','PVC (blanco)'],['CONCRETO','Concreto (gris)']],t.material),selector('Tipo de red','red',[['PLUVIAL','Pluvial'],['RESIDUAL','Residual']],t.red));
      // Alternativa explícita para recuperar cotas ya medidas de V12 sin cambiarlas.
      campos.append(selector('Datos de sección','modo',[['diametro','Diámetro exterior por tramo (V10.9)'],['cotas','Lomo y batea medidos en ambos extremos']],t.modo),nuevaEtiqueta('Diámetro EXTERIOR (pulg)',t.diametro_exterior_pulg,'number','diametro_exterior_pulg'));
      campoDe(campos,'diametro_exterior_pulg').min='0.000001';card.appendChild(campos);
      card.addEventListener('input',actualizarConexiones);card.addEventListener('change',actualizarConexiones);$('tramos').appendChild(card);
    }
    $('cantidad-pozos').value=String(pozos.length);
    $('contador-red').textContent=`${pozos.length} pozos · ${pozos.length-1} tramos consecutivos`;
    $('quitar-pozo').disabled=pozos.length<=2; $('anadir-tramo').disabled=pozos.length>=MAX_POZOS;
    actualizarConexiones();
  }
  function ajustarPozos(n){
    const p=fichas(),t=conexiones();
    if(!Number.isInteger(n)||n<2||n>MAX_POZOS){aviso(`Indica entre 2 y ${MAX_POZOS} pozos.`,true);$('cantidad-pozos').value=p.length;return;}
    if(n<p.length){
      if(!confirm(`Quitar los últimos ${p.length-n} pozo(s) y sus tramos?`)){$('cantidad-pozos').value=p.length;return;}
      // Evitar que cruces de tramos eliminados queden apuntando a una red inexistente.
      [...$('interferencias').children].forEach(c=>{if(Number(c.querySelector('[data-key="tramo"]').value)>=n)c.remove();});sincronizarFilas('interferencias');
    }
    while(p.length<n)p.push({});p.length=n;
    dibujarRed(p,t.slice(0,n-1));
  }
  function leerRed(){
    const form=$('form-red');
    if(!form.reportValidity())throw new Error('Completa nombres, abscisas, rasantes y conexiones de los pozos.');
    if(Number($('cantidad-pozos').value)!==fichas().length)throw new Error('Presiona GENERAR / ACTUALIZAR POZOS antes de calcular.');
    const t=conexiones(), p=fichas();
    const pozos=p.map((v,i)=>{
      const obj={nombre:v.nombre.trim(),abscisa:Number(v.abscisa),rasante:Number(v.rasante)};
      if(i>0){obj.lomo_entrada=Number(v.lomo_entrada);if(t[i-1].modo==='cotas')obj.batea_entrada=Number(v.batea_entrada);}
      if(i<p.length-1){obj.lomo_salida=Number(v.lomo_salida);if(t[i].modo==='cotas')obj.batea_salida=Number(v.batea_salida);}
      return obj;
    });
    const conf=t.map(v=>({material:v.material,red:v.red,...(v.modo==='diametro'?{diametro_exterior_pulg:Number(v.diametro_exterior_pulg)}:{})}));
    const parametros={};$('params-red').querySelectorAll('input[name]').forEach(i=>{if(i.value==='')throw new Error('Completa los parámetros de zanja.');parametros[i.name]=Number(i.value);});
    return {nombre:form.elements.nombre.value,pozos,conexiones:conf,parametros,interferencias:leerFilas('interferencias')};
  }
  function asignarRed(obj){
    $('form-red').elements.nombre.value=obj.nombre;
    if(obj.pozos){dibujarRed(obj.pozos,obj.conexiones.map(t=>({...t,modo:t.diametro_exterior_pulg!=null?'diametro':'cotas'})));}
    else {
      // Los registros de V11/V12 se almacenan como pares de extremos. No unimos identidades contradictorias.
      const p=[],t=[];
      for(const [i,tr] of obj.tramos.entries()){
        const {inicio:a,fin:b}=tr;
        const comun=x=>({nombre:x.nombre,abscisa:x.abscisa_m,rasante:x.cota_rasante_m});
        if(i===0)p.push(comun(a));
        else if(p[i].nombre.trim().toUpperCase()!==a.nombre.trim().toUpperCase()||p[i].abscisa!==a.abscisa_m||p[i].rasante!==a.cota_rasante_m)
          throw new Error('El historial anterior tiene pozos compartidos incompatibles. No se cambian tus datos: crea una nueva red con los pozos correctos.');
        Object.assign(p[i],{lomo_salida:a.cota_lomo_exterior_m,batea_salida:a.cota_batea_exterior_m});
        p.push({...comun(b),lomo_entrada:b.cota_lomo_exterior_m,batea_entrada:b.cota_batea_exterior_m});
        const d1=a.cota_lomo_exterior_m-a.cota_batea_exterior_m,d2=b.cota_lomo_exterior_m-b.cota_batea_exterior_m;
        const igual=Math.abs(d1-d2)<1e-9;
        t.push({material:tr.material,red:tr.red,modo:igual?'diametro':'cotas',diametro_exterior_pulg:igual?d1/0.0254:''});
      }
      dibujarRed(p,t);
    }
    Object.entries(obj.parametros||{}).forEach(([k,v])=>{if($('form-red').elements[k])$('form-red').elements[k].value=v;});
    asignarFilas('interferencias',obj.interferencias||[]);
  }
  $('anadir-tramo').onclick=()=>ajustarPozos(fichas().length+1);
  $('quitar-pozo').onclick=()=>ajustarPozos(fichas().length-1);
  $('ajustar-pozos').onclick=()=>ajustarPozos(Number($('cantidad-pozos').value));
  $('limpiar-red').onclick=()=>{if(confirm('¿Vaciar los datos del formulario? Los cálculos guardados no se eliminan.')){dibujarRed([{},{}],[{}]);asignarFilas('interferencias',[]);$('form-red').elements.nombre.value='';}};
  $('ejemplo-red').onclick=()=>{
    asignarRed({nombre:'Tres pozos · ejemplo sintético',parametros:{sobreancho_total_m:.6,cama_triturado_m:.1,longitud_efectiva_tubo_m:5.85,asfalto_m:.08,base_m:.8,subbase_m:0,rajon_m:0,incremento_suministro_pct:0},
      pozos:[{nombre:'PZ1',abscisa:0,rasante:100,lomo_salida:98.6},{nombre:'PZ2',abscisa:30,rasante:99.6,lomo_entrada:98.15,lomo_salida:98.13},{nombre:'PZ3',abscisa:60,rasante:99,lomo_entrada:97.68}],
      conexiones:[{material:'PVC',red:'PLUVIAL',diametro_exterior_pulg:12},{material:'CONCRETO',red:'PLUVIAL',diametro_exterior_pulg:10}],interferencias:[]});
    aviso('Tres pozos y dos tramos cargados con valores SINTÉTICOS, no mediciones de campo.');
  };

  function numero(v) { return typeof v === 'number' ? new Intl.NumberFormat('es-CO', {maximumFractionDigits:3}).format(v) : String(v); }
  function unidad(k) { return k.endsWith('_m3') ? ' m³' : k.endsWith('_pct') ? ' %' : k.endsWith('_m') ? ' m' : ''; }
  function el(tag, cls, texto) { const e = document.createElement(tag); if (cls) e.className = cls; if (texto !== undefined) e.textContent = texto; return e; }
  async function descargarDesde(url,nombre,opts={}){
    const r=await fetch(url,{...opts,headers:{...cabeceras(),...(opts.headers||{})}});
    if(!r.ok){let detalle;try{detalle=(await r.json()).detail;}catch{}throw new Error(detalle||'No se pudo descargar (HTTP '+r.status+').');}
    const archivo=await r.blob(),link=el('a'),local=URL.createObjectURL(archivo);link.href=local;link.download=nombre;document.body.appendChild(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(local),3000);
  }
  async function descargar(id,nombre){try{await descargarDesde(`/api/calculos/${id}/archivos/${encodeURIComponent(nombre)}`,nombre);}catch(e){aviso(e.message,true);}}
  // Componentes sin JSON: listas de sumideros y cruces medidos.
  const SUMIDERO = [['nombre','Identificación','text'],['abscisa_m','Abscisa (m)','number'],
    ['costado','Costado','select'],['cota_rejilla_m','Cota de rejilla (m)','number'],
    ['cota_rasante_reportada_m','Cota rasante medida (m; opcional)','optional']];
  const CRUCE = [['tramo','N.º tramo','number'],['abscisa_m','Abscisa (m)','number'],
    ['servicio','Servicio','servicio'],['otro','Otra red (nombre)','optional-text'],
    ['cota_superior_m','Cota LOMO exterior (m)','number'],
    ['diametro_exterior_pulg','Diámetro EXTERIOR (pulg)','number']];
  function nuevaFila(grupo, datos={}) {
    const raiz=$(grupo); if(raiz.children.length>=100){aviso('Límite de registros alcanzado.',true);return;}
    const tarjeta=el('article','repeat-card');tarjeta.dataset.grupo=grupo;
    const campos=grupo==='sumideros'?SUMIDERO:CRUCE;
    if(grupo==='interferencias'){datos={...datos};if(datos.cota_inferior_m!=null&&datos.diametro_exterior_pulg==null)datos.diametro_exterior_pulg=(datos.cota_superior_m-datos.cota_inferior_m)/0.0254;const opciones=['AGUA POTABLE','GAS','TELEFONIA','ELECTRICA','OTRO'];if(datos.servicio&&!opciones.includes(datos.servicio)){datos.otro=datos.servicio;datos.servicio='OTRO';}}
    const titulo=el('div','repeat-title');titulo.appendChild(el('strong','',grupo==='sumideros'?'Sumidero':'Cruce con servicio'));
    const quitar=el('button','secondary','Eliminar fila');quitar.type='button';quitar.onclick=()=>tarjeta.remove();sincronizarFilas(grupo);
    titulo.appendChild(quitar);tarjeta.appendChild(titulo);
    const grilla=el('div','fields');
    for(const [clave, rotulo, tipo] of campos){
      const etiqueta=el('label','',rotulo);let input;
      if(tipo==='select') {input=el('select');for(const c of ['IZQ','DER'])input.add(new Option(c,c));}
      else if(tipo==='servicio'){input=el('select');for(const c of ['AGUA POTABLE','GAS','TELEFONIA','ELECTRICA','OTRO'])input.add(new Option(c,c));}
      else {input=el('input');input.type=['text','optional-text'].includes(tipo)?'text':'number';if(tipo==='number'||tipo==='optional')input.step='any';}
      input.dataset.key=clave;input.value=datos[clave]??(clave==='costado'?'IZQ':clave==='servicio'?'AGUA POTABLE':'');input.required=!tipo.startsWith('optional');if(clave==='diametro_exterior_pulg')input.min='0.000001';
      etiqueta.appendChild(input);grilla.appendChild(etiqueta);
    }
    tarjeta.appendChild(grilla);raiz.appendChild(tarjeta);sincronizarFilas(grupo);
    if(grupo==='interferencias'){const servicio=campoDe(tarjeta,'servicio'),otro=campoDe(tarjeta,'otro');const cambiar=()=>{otro.required=servicio.value==='OTRO';otro.disabled=!otro.required;otro.parentElement.hidden=!otro.required;};servicio.onchange=cambiar;cambiar();}
  }
  function leerFilas(grupo){
    return [...$(grupo).children].map(tarjeta=>{
      const obj={};tarjeta.querySelectorAll('[data-key]').forEach(c=>{
        if(c.value.trim()==='' && !c.required) return;
        if(c.value.trim()==='')throw new Error('Completa los campos de '+grupo+'.');
        if(!c.disabled)obj[c.dataset.key] = c.type==='number'? Number(c.value) : c.value;
      });
      return obj;
    });
  }
  function sincronizarFilas(grupo){$('cantidad-'+grupo).value=String($(grupo).children.length);}
  function ajustarFilas(grupo){const n=Number($('cantidad-'+grupo).value),raiz=$(grupo);if(!Number.isInteger(n)||n<0||n>100){aviso('Indica un número entre 0 y 100.',true);sincronizarFilas(grupo);return;}if(n<raiz.children.length&&!confirm('¿Quitar las últimas filas?')){sincronizarFilas(grupo);return;}while(raiz.children.length>n)raiz.lastElementChild.remove();while(raiz.children.length<n)nuevaFila(grupo);sincronizarFilas(grupo);}
  function asignarFilas(grupo, filas){$(grupo).replaceChildren();filas.forEach(f=>nuevaFila(grupo,f));sincronizarFilas(grupo);}
  for(const grupo of ['sumideros','interferencias'])$('ajustar-'+grupo).onclick=()=>ajustarFilas(grupo);
  $('limpiar-via').onclick=()=>{if(confirm('¿Vaciar los campos de diseño? Se conservan los resultados guardados.')){$('form-via').reset();asignarFilas('sumideros',[]);estado.ejemploVia=false;$('ejemplo-via').textContent='Usar CSV de ejemplo académico';}};
  $('anadir-sumidero').onclick=()=>nuevaFila('sumideros');
  $('anadir-cruce').onclick=()=>nuevaFila('interferencias');

  function rotuloImagen(n){
    if(n==='perfil_tres_cotas.png')return 'Perfil BV IZQ / EJE / BV DER';
    if(n==='red_perfil_longitudinal.png')return 'Lámina longitudinal general (pozos)';
    if(n.startsWith('seccion_'))return 'Sección transversal ' + n.match(/[0-9]+/)[0];
    if(n.startsWith('red_perfil_tramo_'))return 'Lámina individual del tramo ' + n.match(/[0-9]+/)[0];
    return n.replaceAll('_',' ').replace('.png','');
  }
  let zoom=100;
  function ajustarZoom(n){zoom=Math.max(25,Math.min(400,n));$('visor-grande-img').style.width=zoom+'%';$('nivel-zoom').textContent=zoom+'%';}
  $('zoom-mas').onclick=()=>ajustarZoom(zoom+25);$('zoom-menos').onclick=()=>ajustarZoom(zoom-25);$('zoom-restablecer').onclick=()=>ajustarZoom(100);
  function abrirImagenGrande(url,nombre){
    const modal = $('visor-grande');const img=$('visor-grande-img');img.src=url;
    $('visor-nombre').textContent=nombre||'Perfil Vial';ajustarZoom(100);
    modal.showModal();
  }
  $('visor-cerrar').addEventListener('click',()=>$('visor-grande').close());
  $('visor-grande').addEventListener('click',e=>{if(e.target.id==='visor-grande') e.currentTarget.close();});
  $('visor-grande').addEventListener('close',()=>{$('visor-grande-img').src='';});
  async function mostrarImagen(r,img,archivo,indice=null){
    try{
      const ruta=indice === null
        ? `/api/calculos/${r.id}/imagenes/${encodeURIComponent(archivo)}`
        : `/api/calculos/${r.id}/secciones/${indice}.png`;
      const response=await fetch(ruta,{headers:cabeceras()});
      if(!response.ok){ const err=await response.json();throw new Error(String(err.detail||'No se pudo dibujar la sección.'));}
      const url=URL.createObjectURL(await response.blob());
      if(img.dataset.objectUrl)URL.revokeObjectURL(img.dataset.objectUrl);
      img.dataset.objectUrl=url;img.src=url;
      img.alt=indice===null?rotuloImagen(archivo):'Sección transversal por abscisa';
    }catch(e){aviso(e.message,true);}
  }
  function construirComplementos(r,zona,img){
    const graficas=r.archivos.filter(n=>n.endsWith('.png'));
    const csvs=r.archivos.filter(n=>n.endsWith('.csv'));
    const cont=el('section','result-extras');
    cont.appendChild(el('h3','extras-title','Explorador de láminas técnicas'));
    cont.appendChild(el('p','extras-help','Selecciona cualquier perfil del cálculo. Las secciones por abscisa se dibujan cuando las solicitas; no cambian tus cotas de origen.'));
    const controles=el('div','gallery-controls');
    const selector=el('select');selector.setAttribute('aria-label','Seleccionar lámina');
    graficas.forEach(n=>selector.add(new Option(rotuloImagen(n),n)));
    selector.value=r.tipo==='via'?'perfil_tres_cotas.png':'red_perfil_longitudinal.png';
    selector.onchange=()=>mostrarImagen(r,img,selector.value);
    controles.appendChild(selector);
    const previo=el('button','secondary','← Anterior'),siguiente=el('button','secondary','Siguiente →');
    previo.type=siguiente.type='button';
    const rotar=d=>{const i=Math.max(0,graficas.indexOf(selector.value));selector.value=graficas[(i+d+graficas.length)%graficas.length];selector.dispatchEvent(new Event('change'));};
    previo.onclick=()=>rotar(-1);siguiente.onclick=()=>rotar(1);
    controles.append(previo,siguiente);cont.appendChild(controles);
    if(r.tipo==='via' && r.resumen.secciones_estaciones?.length){
      const group=el('div','station-controls');
      group.appendChild(el('label','', 'Sección transversal por abscisa (todas las estaciones medidas)'));
      const select=el('select');
      r.resumen.secciones_estaciones.forEach(s=>select.add(new Option(s.abscisa, String(s.indice))));
      const b=el('button','primary','Dibujar esta sección');b.type='button';
      b.onclick=()=>mostrarImagen(r,img,'',Number(select.value));
      group.append(select,b);cont.appendChild(group);
    }
    const seleccion=el('details','advanced');seleccion.appendChild(el('summary','','Exportar láminas seleccionadas / todas las abscisas'));
    const opciones=el('div','selection-list');const checks=[];
    function marca(titulo,valor,tipo){const label=el('label','');const check=el('input');check.type='checkbox';check.value=valor;check.dataset.tipo=tipo;checks.push(check);label.append(check,el('span','',titulo));opciones.appendChild(label);}
    graficas.filter(n=>!/^seccion_\d+\.png$/.test(n)).forEach(n=>marca(rotuloImagen(n),n,'archivo'));
    (r.resumen.secciones_estaciones||[]).forEach(s=>marca('Sección de diseño · '+s.abscisa,String(s.indice),'estacion'));
    const botones=el('div','actions-row');for(const [texto,valor] of [['Marcar todas',true],['Limpiar selección',false]]){const b=el('button','secondary',texto);b.type='button';b.onclick=()=>checks.forEach(c=>c.checked=valor);botones.appendChild(b);}
    const progreso=el('p','extras-help','Las secciones se generan bajo demanda. Una selección grande tarda más.');
    for(const formato of ['pdf','zip']){const b=el('button','secondary','Exportar '+formato.toUpperCase());b.type='button';b.onclick=async()=>{const elegidas=checks.filter(c=>c.checked);if(!elegidas.length){aviso('Marca al menos una lámina.',true);return;}b.disabled=true;progreso.textContent='Generando láminas seleccionadas…';try{await descargarDesde(`/api/calculos/${r.id}/exportar-laminas`,`laminas_seleccionadas.${formato}`,{method:'POST',headers:cabeceras(true),body:JSON.stringify({formato,archivos:elegidas.filter(c=>c.dataset.tipo==='archivo').map(c=>c.value),estaciones:elegidas.filter(c=>c.dataset.tipo==='estacion').map(c=>Number(c.value))})});progreso.textContent='Descarga generada.';}catch(e){progreso.textContent=e.message;aviso(e.message,true);}finally{b.disabled=false;}};botones.appendChild(b);}
    seleccion.append(botones,opciones,progreso);cont.appendChild(seleccion);
    cont.appendChild(el('h3','extras-title','Carteras con cotas y cantidades'));
    cont.appendChild(el('p','extras-help','Puedes buscar por abscisa, pozo o número de tubo y cambiar de página. Excel y CSV conservan todas las filas. Las cotas teóricas no son mediciones de instalación.'));
    const cabecera=el('div','table-controls');const tablaSelect=el('select');tablaSelect.setAttribute('aria-label','Seleccionar cartera CSV');
    const prioritarios=r.tipo==='red'?['red_cartera_instalacion.csv','red_tramos.csv','red_interferencias.csv','red_cantidades.csv']:
      ['cartera_vial.csv','cantidades_via.csv','volumenes_movimiento_tierras.csv','control_drenaje.csv'];
    csvs.sort((a,b)=>{const pos=n=>prioritarios.includes(n)?prioritarios.indexOf(n):100;return pos(a)-pos(b)||a.localeCompare(b);});
    csvs.forEach(n=>tablaSelect.add(new Option(n.replace('.csv','').replaceAll('_',' '),n)));
    const buscar=el('input');buscar.placeholder='Buscar pozo, abscisa, cota...';buscar.setAttribute('aria-label','Buscar en cartera');
    const boton=el('button','secondary','Buscar');boton.type='button';
    const vistaCotas=el('select');vistaCotas.setAttribute('aria-label','Vista de cotas');
    function actualizarVistaCotas(){vistaCotas.replaceChildren();const nombre=tablaSelect.value;const vistas=nombre==='red_cartera_instalacion.csv'?[['inicio','Cotas INICIO de cada tubo'],['final','Cotas FINAL de cada tubo']]:nombre==='cartera_vial.csv'?[['cotas','Cotas existentes y proyectadas']]:[];vistas.push(['completa','Todas las columnas']);vistas.forEach(([v,t])=>vistaCotas.add(new Option(t,v)));}
    actualizarVistaCotas();cabecera.append(tablaSelect,vistaCotas,buscar,boton);cont.appendChild(cabecera);
    const exportar=el('div','actions-row');for(const formato of ['csv','xlsx','docx']){const b=el('button','secondary','Cartera '+formato.toUpperCase());b.type='button';b.onclick=async()=>{try{const n=tablaSelect.value;await descargarDesde(formato==='csv'?`/api/calculos/${r.id}/archivos/${encodeURIComponent(n)}`:`/api/calculos/${r.id}/exportar-tabla/${encodeURIComponent(n)}?formato=${formato}`,n.replace(/\.csv$/,'.'+formato));}catch(e){aviso(e.message,true);}};exportar.appendChild(b);}cont.appendChild(exportar);
    const estadoTabla=el('p','table-caption','');const contTabla=el('div','table-scroll');cont.append(estadoTabla,contTabla);
    const paginador=el('div','pagination');
    const anterior=el('button','secondary','← Anterior'),proxima=el('button','secondary','Siguiente →');
    anterior.type=proxima.type='button';paginador.append(anterior,proxima);cont.appendChild(paginador);
    let pagina=1;let paginas=1;let peticionTabla=0;
    async function cargarTabla(){
      if(!cont.isConnected)return;const token=++peticionTabla;
      try{
        const nombre=tablaSelect.value;
        const url=`/api/calculos/${r.id}/tablas/${encodeURIComponent(nombre)}?pagina=${pagina}&por_pagina=50&buscar=${encodeURIComponent(buscar.value)}&vista=${vistaCotas.value}`;
        const datos=await peticion(url);
        if(!cont.isConnected||token!==peticionTabla)return;
        paginas=datos.total_paginas;
        estadoTabla.textContent=`${datos.total} fila(s) · página ${datos.pagina} de ${paginas} · ${datos.cabeceras.length} columnas`;
        contTabla.replaceChildren();
        const table=el('table','technical-table');const thead=el('thead');const row=el('tr');
        datos.cabeceras.forEach(n=>row.appendChild(el('th','',n)));thead.appendChild(row);table.appendChild(thead);
        const tbody=el('tbody');datos.filas.forEach(f=>{const tr=el('tr');f.forEach(v=>tr.appendChild(el('td','',v)));tbody.appendChild(tr);});
        table.appendChild(tbody);contTabla.appendChild(table);
        anterior.disabled=pagina<=1;proxima.disabled=pagina>=paginas;
      }catch(e){estadoTabla.textContent=e.message;aviso(e.message,true);}
    }
    tablaSelect.onchange=()=>{actualizarVistaCotas();pagina=1;cargarTabla();};
    vistaCotas.onchange=()=>{pagina=1;cargarTabla();};
    boton.onclick=()=>{pagina=1;cargarTabla();};
    buscar.addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();pagina=1;cargarTabla();}});
    anterior.onclick=()=>{pagina=Math.max(1,pagina-1);cargarTabla();};
    proxima.onclick=()=>{pagina=Math.min(paginas,pagina+1);cargarTabla();};
    zona.appendChild(cont);if(csvs.length)cargarTabla();
  }

  function mostrar(r) {
    estado.registro = r;
    const zona = $('resultado-' + r.tipo); const previa=zona.querySelector('img[data-object-url]');if(previa)URL.revokeObjectURL(previa.dataset.objectUrl);zona.replaceChildren();
    
    const head = el('div', 'result-title');
    const name = el('h3', '', r.nombre); const sub = el('small', '', `ID #${r.id} · ${r.fecha}`);
    head.append(name, sub); zona.appendChild(head);
    const img = document.createElement('img'); img.src = 'data:image/png;base64,' + r.imagen_b64;
    img.alt = r.tipo === 'via' ? 'Perfil longitudinal BV izquierda, eje y BV derecha' : 'Perfil de alcantarillado entre pozos';
    zona.appendChild(img);
    const accionesImagen = el('div', 'actions-row');
    const ampliar = el('button', 'secondary', '⤢ Ampliar imagen'); ampliar.type='button';
    ampliar.onclick=()=>abrirImagenGrande(img.src,r.nombre); accionesImagen.appendChild(ampliar);
    const guardarImagen = el('button','secondary','↓ Descargar imagen visible');guardarImagen.type='button';
    guardarImagen.onclick=()=>{
      const enlace=document.createElement('a');enlace.href=img.src;
      enlace.download=r.tipo==='via'?'perfil_o_seccion_vial.png':'perfil_o_tramo_alcantarillado.png';
      document.body.appendChild(enlace);enlace.click();enlace.remove();
    };
    accionesImagen.appendChild(guardarImagen);zona.appendChild(accionesImagen);
    const met = el('div', 'metrics');
    for (const [k,v] of Object.entries(r.resumen)) {
      if (['advertencias', 'nota', 'secciones_estaciones'].includes(k)) continue;
      const tarjeta = el('div', 'metric'); tarjeta.append(el('span','',textos[k] || k),el('strong','',Array.isArray(v) ? v.join(' · ') : numero(v)+unidad(k))); met.appendChild(tarjeta);
    }
    zona.appendChild(met);
    zona.appendChild(el('div', 'notice', r.resumen.nota || '')); 
    const avisos = r.resumen.advertencias || [];
    if (avisos.length) {
      const warnings = el('div', 'notice warning'); warnings.appendChild(el('strong', '', `${avisos.length} advertencia(s) geométricas`));
      avisos.forEach(a => warnings.appendChild(el('p', '', '• ' + a))); zona.appendChild(warnings);
    }
    construirComplementos(r, zona, img);
    const descarga = el('div', 'downloads');
    const importantes = ['paquete.zip', 'carteras_y_cantidades.xlsx', 'laminas_perfiles_y_secciones.pdf', 'memoria_obra.docx'];
    importantes.forEach(n => { if(n !== 'paquete.zip' && !r.archivos.includes(n)) return;
      const titulos={'paquete.zip':'↓ Todo en ZIP','carteras_y_cantidades.xlsx':'↓ Carteras Excel',
        'laminas_perfiles_y_secciones.pdf':'↓ Láminas PDF','memoria_obra.docx':'↓ Memoria Word'};
      const b=el('button','download-highlight', titulos[n]);b.type='button';
      b.onclick=()=>descargar(r.id,n);descarga.appendChild(b); });
    zona.appendChild(descarga);
    const detalle = el('details', 'advanced');const resumen = el('summary','',`Ver y descargar los ${r.archivos.length} archivos generados`);
    detalle.appendChild(resumen);const lista=el('div','downloads');
    for (const n of r.archivos) { const b=el('button','', '↓ '+n); b.type='button';b.onclick=()=>descargar(r.id,n);lista.appendChild(b); }
    detalle.appendChild(lista);zona.appendChild(detalle);
    const actualizar = el('button', 'secondary full', 'Actualizar cálculo (PUT) con los datos del formulario');
    actualizar.type = 'button'; actualizar.onclick = () => modificarActual(r); zona.appendChild(actualizar);
    aviso('Cálculo generado y guardado en SQLite · ID #' + r.id);
  }
  async function ejecutar(cuerpo) {
    if (estado.trabajando) return;
    estado.trabajando = true;
    const mensaje=document.querySelector('.vista.active .estado-calculo');if(mensaje){mensaje.textContent='Calculando…';mensaje.classList.remove('warning');}
    document.querySelectorAll('button.primary').forEach(b => b.disabled = true);
    try { const resultado = await cuerpo(); mostrar(resultado);if(resultado.tipo==='via'){$('archivo-via').value='';estado.ejemploVia=false;$('ejemplo-via').textContent='Usar CSV de ejemplo académico';}if(mensaje)mensaje.textContent=`Cálculo generado · ID #${resultado.id}`; }
    catch (e) { aviso(e.message, true); const activo=document.querySelector('.vista.active');const error=activo?.querySelector('.estado-calculo');if(error){error.textContent=e.message;error.classList.add('warning');} }
    finally { estado.trabajando = false; document.querySelectorAll('button.primary').forEach(b => b.disabled = false); }
  }
  $('form-via').addEventListener('submit', (e) => {
    e.preventDefault();
    ejecutar(async () => {
      const datos = leerVia(); const archivo = $('archivo-via').files[0];
      if (estado.ejemploVia && !archivo) return peticion('/api/calculos/via/ejemplo', { method:'POST', headers:cabeceras(true), body:JSON.stringify(datos) });
      if (!archivo) throw new Error('Selecciona un CSV o pulsa «Usar CSV de ejemplo académico».');
      const body = new FormData(); body.append('datos_json', JSON.stringify(datos)); body.append('archivo', archivo);
      return peticion('/api/calculos/via', { method:'POST', body });
    });
  });
  $('form-red').addEventListener('invalid',()=>{$('form-red').querySelector('.estado-calculo').textContent='Completa los campos obligatorios marcados antes de calcular.';},true);
  $('form-red').addEventListener('submit', (e) => {
    e.preventDefault(); ejecutar(() => peticion('/api/calculos/red', {method:'POST',headers:cabeceras(true),body:JSON.stringify(leerRed())}));
  });
  function modificarActual(r) {
    if (!r) { aviso('Selecciona primero un cálculo.', true); return; }
    ejecutar(async () => {
      if(r.tipo==='via' && ($('archivo-via').files.length||estado.ejemploVia))throw new Error('Para un CSV nuevo, usa Calcular vía. Actualizar conserva el CSV guardado; vuelve a abrir el registro en Historial.');
      const datos = r.tipo === 'via' ? leerVia() : leerRed();
      const {nombre, ...otros} = datos;
      return peticion(`/api/calculos/${r.id}`, {method:'PUT',headers:cabeceras(true),body:JSON.stringify({nombre,datos:otros})});
    });
  }

  async function actualizarHistorial() {
    const nombre = $('buscar-nombre').value; const tipo = $('buscar-tipo').value;
    const datos = await peticion(`/api/calculos?nombre=${encodeURIComponent(nombre)}&tipo=${encodeURIComponent(tipo)}`);
    const lista = $('historial-lista'); lista.replaceChildren();
    const a=$('comparar-a'),b=$('comparar-b');a.replaceChildren();b.replaceChildren();for(const x of datos){a.add(new Option(x.nombre+' (#'+x.id+')',x.id));b.add(new Option(x.nombre+' (#'+x.id+')',x.id));}if(datos.length>1)b.selectedIndex=1;$('comparar-calculos').disabled=datos.length<2;$('comparacion-resultado').replaceChildren();
    if (!datos.length) { lista.appendChild(el('div', 'empty', 'No hay cálculos guardados con esos filtros.')); return; }
    datos.forEach(item => {
      const fila = el('div', 'history-item'); const info = el('div');
      info.append(el('strong', '', `${item.tipo === 'via' ? 'VÍA' : 'RED'} · ${item.nombre}`),
                  el('small','', `#${item.id} · ${item.fecha} · ${item.resumen.longitud_m || 0} m`));
      const botones = el('div', 'actions');
      const ver = el('button', 'secondary', 'Abrir');
      ver.onclick = async () => {
        try {
          const r = await peticion(`/api/calculos/${item.id}`);
          if (r.tipo === 'via') { asignarVia(r.datos); estado.ejemploVia = false; $('archivo-via').value=''; }
          else asignarRed(r.datos);
          activar(r.tipo); mostrar(r);
          window.scrollTo({top:0, behavior:'smooth'});
        } catch (e) { aviso(e.message, true); }
      };
      const borrar = el('button','danger','Eliminar');
      borrar.onclick = async () => {
        if (!confirm(`¿Eliminar el cálculo #${item.id} (${item.nombre})?`)) return;
        try { await peticion(`/api/calculos/${item.id}`, {method:'DELETE'}); await actualizarHistorial(); aviso('Cálculo eliminado.'); }
        catch (e) { aviso(e.message,true); }
      };
      botones.append(ver,borrar);fila.append(info,botones);lista.appendChild(fila);
    });
  }
  $('comparar-calculos').onclick=async()=>{try{const a=$('comparar-a').value,b=$('comparar-b').value;if(a===b)throw new Error('Selecciona dos cálculos diferentes.');const [x,y]=await Promise.all([peticion('/api/calculos/'+a),peticion('/api/calculos/'+b)]);if(x.tipo!==y.tipo)throw new Error('Compara dos cálculos del mismo módulo.');const zona=$('comparacion-resultado');zona.replaceChildren();const tabla=el('table','technical-table');const encabezado=el('tr');['Indicador',x.nombre,y.nombre].forEach(v=>encabezado.appendChild(el('th','',v)));tabla.appendChild(encabezado);const claves=Object.keys(x.resumen).filter(k=>typeof x.resumen[k]==='number'&&typeof y.resumen[k]==='number');for(const k of claves){const tr=el('tr');[textos[k]||k,numero(x.resumen[k])+unidad(k),numero(y.resumen[k])+unidad(k)].forEach(v=>tr.appendChild(el('td','',v)));tabla.appendChild(tr);}zona.append(tabla,el('p','extras-help','Comparación descriptiva de resultados guardados; no es una comprobación hidráulica ni normativa.'));}catch(e){aviso(e.message,true);}};
  $('refrescar').addEventListener('click', () => actualizarHistorial().catch(e => aviso(e.message, true)));
  $('buscar').addEventListener('click', () => actualizarHistorial().catch(e => aviso(e.message, true)));
  dibujarRed([{},{}],[{}]);
  comprobarEstado();
})();
