"use strict";
/* R4: explicit local composition of completed indexed captures. Independent controls. */
(() => {
  const $u = id => document.getElementById(id);
  let preview = null, running = false, busy = false, job = null, timer = null;
  const profile = $u('unified-profile'), unknown = $u('unified-unknown'), list = $u('unified-sources');
  const result = $u('unified-result'), planText = $u('unified-plan'), build = $u('unified-build');
  const refresh = $u('unified-refresh'), inspect = $u('unified-preview');
  if (!profile || !list || !result) return;
  const amount = n => new Intl.NumberFormat('fr-CA', {maximumFractionDigits:2}).format(n / 1048576) + ' Mio';
  function options() { return {sources:[...list.querySelectorAll('input:checked')].map(x=>x.value),profile:profile.value,include_unknown:unknown.checked}; }
  function invalidate() { preview=null; build.disabled=true; planText.textContent='Prévisualisation requise.'; }
  function controls() {
    refresh.disabled=busy||running;inspect.disabled=busy||running;
    profile.disabled=busy||running;unknown.disabled=busy||running||['orientation','total'].includes(profile.value);
    for(const input of list.querySelectorAll('input')) input.disabled=busy||running;
    build.disabled=busy||running||!preview||!preview.selected_rows;
  }
  async function catalog() {
    invalidate();busy=true;controls();
    try {
      const data=await getJson('/api/export/unified/sources');list.replaceChildren();
      for(const row of data.sources) {
        const label=document.createElement('label');label.className='wiki-export-opt';
        const input=document.createElement('input');input.type='checkbox';input.value=row.name;
        const text=document.createElement('span');text.textContent=row.name+' · '+amount(row.bytes);
        label.append(input,text);list.append(label);
      }
      result.textContent=data.sources.length ? 'Sélectionner de 1 à 8 captures indexées R3 ou ultérieures.' : 'Aucune capture trouvée. Générer d’abord un export DocServer.';
      if(data.truncated)result.textContent+=' Liste limitée aux 1 000 premiers fichiers.';
    } catch(e) { result.textContent='Liste indisponible : '+e.message; }
    finally {busy=false;controls();}
  }
  async function prepare() {
    const o=options();invalidate();
    if(o.sources.length<1||o.sources.length>8){result.textContent='Sélectionner de 1 à 8 captures.';return;}
    busy=true;controls();result.textContent='Lecture des index et préparation…';
    try {
      preview=await postJson('/api/export/unified/preview',o);
      const lines=[`Profil : ${preview.profile}`,`État des captures : ${preview.source_status}`,`Retenus : ${preview.selected_rows} / ${preview.available_rows} entrées · ${amount(preview.selected_bytes)}`,'',...preview.sources.map(s=>`${s.name} — ${s.capture_status} (${s.rows} entrées indexées)${s.unrepresented_artifacts.length?' · artefacts non représentés : '+s.unrepresented_artifacts.length:''}`),'','Catégorie : retenus / disponibles'];
      for(const [k,v] of Object.entries(preview.categories).sort((a,b)=>a[0].localeCompare(b[0])))lines.push(`${k} : ${v.selected_rows} / ${v.available_rows} · ${amount(v.selected_bytes)}`);
      lines.push('',`Groupes représentés : ${preview.coverage.filter(x=>x.selected_rows>0).length} / ${preview.coverage.length}`, 'Les omissions du profil et des captures sont conservées dans le corpus.');
      planText.textContent=lines.join('\n');result.textContent=preview.selected_rows?'Prévisualisation prête. Vérifier avant de confirmer.':'Aucun fichier retenu pour ce profil.';
    }catch(e){preview=null;result.textContent='Prévisualisation refusée : '+e.message;}
    finally{busy=false;controls();}
  }
  async function poll(){
    if(!job)return;
    try{
      const s=await getJson('/api/export/unified/jobs/'+encodeURIComponent(job));
      if(s.status==='RUNNING'){result.textContent=`${s.phase} · ${s.done||0}/${s.total??'?'} · ${s.current||''}`;return;}
      clearInterval(timer);timer=null;running=false;invalidate();controls();
      if(s.status!=='COMPLETE'){result.textContent='Composition refusée : '+(s.error||'Erreur inconnue');return;}
      const r=s.result,m=r.manifest;result.replaceChildren();
      const p=document.createElement('p');p.textContent=`Corpus construit : ${m.selected_rows} entrées · ${amount(m.selected_bytes)} · captures ${m.source_status} · ${m.profile_excluded_rows} omissions de profil.`;
      const a=document.createElement('a');a.href=r.download_url;a.download=r.filename;a.textContent='Télécharger '+r.filename;
      const h=document.createElement('p');h.textContent='SHA-256 : '+r.sha256;h.className='tiny-muted';result.append(p,a,h);
    }catch(e){clearInterval(timer);timer=null;running=false;invalidate();controls();result.textContent='Suivi indisponible : '+e.message+' ; le travail local peut encore être en cours.';}
  }
  async function start(){
    if(!preview||!preview.selected_rows||running)return;
    const o=options();const warn=preview.source_status==='PARTIAL'?' Les captures déclarent des omissions.':'';
    if(!window.confirm('Composer un nouveau corpus local à partir des captures sélectionnées ?'+warn+' Les originaux resteront intacts.'))return;
    const digest=preview.plan_sha256;running=true;controls();
    try{const response=await postJson('/api/export/unified/build',{...o,plan_sha256:digest,confirm:'BUILD UNIFIED CORPUS'});job=response.id;timer=setInterval(poll,1500);await poll();}
    catch(e){running=false;controls();result.textContent='Lancement refusé : '+e.message;}
  }
  refresh.addEventListener('click',catalog);inspect.addEventListener('click',prepare);build.addEventListener('click',start);
  list.addEventListener('change',()=>{invalidate();controls();});profile.addEventListener('change',()=>{if(['orientation','total'].includes(profile.value))unknown.checked=false;invalidate();controls();});unknown.addEventListener('change',()=>{invalidate();controls();});
  controls();
})();
