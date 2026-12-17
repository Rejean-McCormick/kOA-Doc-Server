"use strict";
(() => {
  let preview = null, running = false, job = null;
  const select = $('sd-profile'), plan = $('sd-plan'), result = $('sd-result'), build = $('sd-build');
  function invalidate() { preview = null; build.disabled = true; }
  async function refresh() {
    invalidate(); select.replaceChildren();
    try {
      const data = await getJson('/api/smartdump/profiles');
      for (const p of data.profiles) { const opt = document.createElement('option'); opt.value = p.id; opt.textContent = p.label; select.append(opt); }
      plan.textContent = data.profiles.length ? `Bundled profiles: ${data.profiles.length}\n${data.root}\nPreview before building.` : `No compatible bundled profile found. Verify the DocServer installation.\n${data.root}`;
      $('sd-preview').disabled = !data.profiles.length;
    } catch (e) { plan.textContent = e.message; }
  }
  $('sd-refresh').addEventListener('click', refresh);
  for (const id of ['sd-profile','sd-mode','sd-docs','sd-wikis','sd-history','sd-budget']) $(id).addEventListener('change', invalidate);
  $('sd-preview').addEventListener('click', async () => {
    invalidate(); if (!select.value) return;
    const selected = select.value; const btn = $('sd-preview'); btn.disabled = true;
    plan.textContent = 'Resolving roots…';
    try {
      const data = await postJson('/api/smartdump/preview', {profile:selected,mode:$('sd-mode').value,documents:$('sd-docs').value});
      if (select.value !== selected) return;
      preview = data;
      const lines = ['C0 authority: '+data.plan.authority.root,'Declared code roots:',...data.plan.code.map(r=>`  ${r.id}: ${r.root}`),'Data inventory roots:',...data.plan.inventory.map(r=>`  ${r.id}: ${r.root}`),'Missing roots:',...data.plan.missing.map(r=>`  ${r.id}: ${(r.paths||[]).join(' | ')}`),`Requested documentation projects: ${data.document_repositories.length}`];
      plan.textContent = lines.join('\n'); build.disabled = running;
    } catch (e) { plan.textContent = 'Preview failed: '+e.message; }
    finally { btn.disabled = false; }
  });
  const fmt = n => Number(n).toLocaleString();
  function progressBar(el, done, total) {
    if (Number.isFinite(done) && Number.isFinite(total) && total > 0) {
      el.max=total; el.value=Math.max(0, Math.min(done,total));
    } else { el.max=1; el.removeAttribute('value'); }
  }
  function renderProgress(state) {
    const p=state.progress || {}, bar=$('sd-progress'), fileBar=$('sd-file-progress');
    $('sd-progress-panel').hidden=false;
    $('sd-phase').textContent=state.phase+' — '+(p.stage || 'Preparing');
    progressBar(bar,p.done,p.total);
    $('sd-count').textContent=Number.isFinite(p.done) && Number.isFinite(p.total) && p.total>0
      ? `${fmt(p.done)} / ${fmt(p.total)} (${Math.floor(100*p.done/p.total)}% of current phase)` : 'Working — total not yet known';
    const hasFiles=Number.isFinite(p.files_done) && Number.isFinite(p.files_total) && p.files_total>0;
    fileBar.hidden=!hasFiles;
    if(hasFiles) progressBar(fileBar,p.files_done,p.files_total);
    const detail=[p.root,p.step,hasFiles?`${fmt(p.files_done)} / ${fmt(p.files_total)} files`:null,
      Number.isFinite(p.entries_seen)?`${fmt(p.entries_seen)} entries scanned`:null,
      Number.isFinite(p.included_files)?`${fmt(p.included_files)} documents included`:null].filter(Boolean);
    $('sd-detail').textContent=detail.join(' · ');
    if(state.status==='FAILED') { bar.max=1; bar.value=0; fileBar.hidden=true; $('sd-count').textContent='Export failed'; }
    else if(state.status==='COMPLETE'||state.status==='PARTIAL') { bar.max=1; bar.value=1; fileBar.hidden=true; $('sd-count').textContent=state.status==='PARTIAL'?'Finished — partial export, review manifest':'Finished — archive verified'; }
  }
  async function poll() {
    try {
      const state = await getJson('/api/smartdump/jobs/'+encodeURIComponent(job));
      renderProgress(state);
      if (state.status === 'RUNNING') { result.textContent = `${state.phase} — ${state.current}`; setTimeout(poll,1500); return; }
      running = false; build.disabled = !preview;
      if (state.status === 'FAILED') { result.textContent = 'Delivery failed: '+state.error; return; }
      const r = state.result; result.textContent = `${state.status} — ${r.manifest.files.length} artifacts. `;
      const a=document.createElement('a'); a.href=r.download_url; a.download=r.filename; a.textContent='Download '+r.filename;
      const coverage=r.manifest.document_coverage; if(coverage && r.manifest.document_options?.applied) { const line=document.createElement('p'); line.textContent=`Documentation: ${coverage.matched_catalog_ids.length} matched projects; ${coverage.unmatched_code_roots.length} unmatched code roots; ${r.manifest.document_summary?.wiki_pages_included ?? 0} wiki pages.`; result.append(line); }
      const navigation=r.manifest.navigation_index; if(navigation) { const line=document.createElement('p'); line.textContent=`File navigation: ${fmt(navigation.rows)} entries — ${navigation.status}. See navigation/FILE_INDEX.json.`; result.append(line); }
      const hash=document.createElement('p'); hash.className='tiny-muted'; hash.textContent='SHA-256: '+r.sha256; result.append(a,hash);
    } catch(e) { result.textContent='Could not read job status: '+e.message; setTimeout(poll,3000); }
  }
  build.addEventListener('click', async () => {
    if (!preview || running) return;
    if (!confirm('Build the selected local SmartDump delivery? Inspect the preview and review the ZIP before sharing.')) return;
    running = true; build.disabled = true; result.textContent='Starting…';
    renderProgress({phase:'PLAN',status:'RUNNING',progress:{stage:'Preparing'}});
    try {
      const r=await postJson('/api/smartdump/delivery',{confirm:'BUILD SMARTDUMP DELIVERY',profile:preview.profile,fingerprints:preview.fingerprints,plan_sha256:preview.plan_sha256,mode:$('sd-mode').value,documents:$('sd-docs').value,include_wikis:$('sd-wikis').checked,include_history:$('sd-history').checked,max_mb:Number($('sd-budget').value)});
      job=r.id; poll();
    } catch(e) { running=false; build.disabled=!preview; renderProgress({phase:'FAILED',status:'FAILED'}); result.textContent=e.message; }
  });
  refresh();
})();
