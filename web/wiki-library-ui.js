"use strict";
// kOA Doc Server - read-only local wiki library (works beside the legacy wiki panel).
(() => {
  const byId = x => document.getElementById(x);
  let rows = [];
  let current = null;
  const selected = new Set();
  const text = (id, v) => { if (byId(id)) byId(id).textContent = String(v); };
  const api = async url => {
    const response = await fetch(url, {cache:'no-store'});
    const json = await response.json();
    if (!response.ok) throw new Error(json.error || `HTTP ${response.status}`);
    return json;
  };
  const post = async (url, body) => {
    const response = await fetch(url, {method:'POST',headers:{'Content-Type':'application/json','X-KOA-CSRF':app.state.csrf},body:JSON.stringify(body)});
    const json = await response.json();
    if (!response.ok) throw new Error(json.error || `HTTP ${response.status}`);
    return json;
  };
  const classification = item => item.kind === 'KIN_CITY_REFERENCE'
    ? 'Référence KinCity — pas le wiki du dépôt cité'
    : item.kind === 'SNAPSHOT_ALIAS' ? 'Dépôt confirmé par snapshot'
    : item.kind === 'WIKI_CHECKOUT' ? 'Wiki local — dépôt à identifier' : 'Dépôt frère reconnu';
  function drawList() {
    const list=byId('wiki-library-list');
    const filter=byId('wiki-library-search').value.trim().toLocaleLowerCase();
    list.replaceChildren();
    const items=rows.filter(r=>!filter || (r.name+' '+r.relative_path+' '+(r.repository_path||'')).toLocaleLowerCase().includes(filter));
    for(const item of items){
      const row=document.createElement('div'); row.className='wiki-library-item';
      const checkbox=document.createElement('input'); checkbox.type='checkbox'; checkbox.checked=selected.has(item.id);
      checkbox.setAttribute('aria-label','Sélectionner '+item.name);
      checkbox.addEventListener('change',()=>{ if(checkbox.checked)selected.add(item.id);else selected.delete(item.id);updateCount(); });
      const button=document.createElement('button'); button.type='button';
      button.className='wiki-library-open'; button.textContent=item.name;
      button.addEventListener('click',()=>openWiki(item.id));
      const meta=document.createElement('small'); meta.textContent=`${item.pages} pages · ${classification(item)} · ${item.relative_path}`;
      row.append(checkbox,button,meta); list.append(row);
    }
    text('wiki-library-count',`${rows.length} wikis locaux · ${items.length} affichés`);
    updateCount();
  }
  function updateCount(){text('wiki-library-selected',`${selected.size} sélectionné(s)`);}
  async function refresh(force=false){
    text('wiki-library-status','Recherche locale…');
    try{
      const data=await api('/api/wikis/local-catalog'+(force?'?refresh=1':''));
      rows=data.wikis||[];
      const ids=new Set(rows.map(x=>x.id));
      for(const id of selected){if(!ids.has(id))selected.delete(id);}
      if(!selected.size)rows.forEach(x=>selected.add(x.id));
      drawList();
      text('wiki-library-status',data.truncated?'Balayage limité (voir MAX_DIRS).':'Chemins locaux inspectés en lecture seule. Références KinCity séparées.');
    }catch(e){text('wiki-library-status','Erreur : '+e.message);}
  }
  async function openWiki(id){
    current=id;
    const item=rows.find(x=>x.id===id);
    text('wiki-library-source',(item?.path||'')+'\n'+(item?.repository_path||'Dépôt non identifié automatiquement'));
    text('wiki-library-preview','Sélectionner une page');
    try{
      const data=await api('/api/wikis/local-pages?id='+encodeURIComponent(id));
      const list=byId('wiki-library-pages'); list.replaceChildren();
      for(const page of data.pages){
        const btn=document.createElement('button'); btn.type='button'; btn.textContent=page.name;
        btn.disabled=!page.available;btn.className='wiki-library-page';
        btn.addEventListener('click',()=>openPage(id,page.name));list.append(btn);
      }
      if(!data.pages.length)text('wiki-library-preview','Aucune page Markdown à la racine.');
    }catch(e){text('wiki-library-preview','Erreur : '+e.message);}
  }
  async function openPage(id,name){
    text('wiki-library-preview','Lecture de '+name+'…');
    try{
      const data=await api('/api/wikis/local-page?id='+encodeURIComponent(id)+'&name='+encodeURIComponent(name));
      text('wiki-library-preview',data.text);text('wiki-library-preview-name',name+' · SHA-256 '+data.sha256.slice(0,12)+'…');
    }catch(e){text('wiki-library-preview','Erreur : '+e.message);}
  }
  async function exportWikis(){
    if(!selected.size){text('wiki-library-export-result','Choisir au moins un wiki.');return;}
    if(!confirm(`Exporter ${selected.size} wikis locaux en ZIP (Markdown uniquement) ?`))return;
    const btn=byId('wiki-library-export');btn.disabled=true;
    text('wiki-library-export-result','Création ZIP…');
    try{
      const res=await post('/api/wikis/local-export',{ids:[...selected],max_mb:Number(byId('wiki-library-budget').value),confirm:'EXPORT LOCAL WIKIS'});
      const out=byId('wiki-library-export-result');out.replaceChildren();
      const label=document.createElement('span');
      label.textContent=`${res.summary.included_pages} pages · ${res.summary.skipped_pages} exclues · ${res.summary.status} · SHA-256 ${res.sha256} `;
      const a=document.createElement('a');a.href=res.download_url;a.textContent='Télécharger le ZIP';a.download=res.filename;
      out.append(label,a);
    }catch(e){text('wiki-library-export-result','Échec : '+e.message);}
    finally{btn.disabled=false;}
  }
  byId('wiki-library-refresh')?.addEventListener('click',()=>refresh(true));
  byId('wiki-library-search')?.addEventListener('input',drawList);
  byId('wiki-library-all')?.addEventListener('click',()=>{rows.forEach(x=>selected.add(x.id));drawList();});
  byId('wiki-library-none')?.addEventListener('click',()=>{selected.clear();drawList();});
  byId('wiki-library-export')?.addEventListener('click',exportWikis);
  // Defer scripts execute in order; initialize lazily on Wikis click.
  document.querySelector('[data-tab="wikis"]')?.addEventListener('click',()=>{if(!rows.length)refresh();});
  if(document.querySelector('#page-wikis:not(.hidden)')) refresh();
})();
