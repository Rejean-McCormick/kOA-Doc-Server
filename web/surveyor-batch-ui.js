"use strict";
/* RepoSurveyor full batch UI FIX4: all available projects, sequential queue. ALL_AVAILABLE_BATCH_UI_FIX4 */
(() => {
  const el = id => document.getElementById(id);
  const selected = new Set();
  let catalog = [];
  let job = null;
  let busy = false;
  let pollTimer = null;
  let polling = false;
  let engineAvailable = false;
  const availableCount = () => catalog.filter(x=>x.available).length;
  const allMode = () => el("batch-limit").value === "all";
  const limit = () => allMode() ? availableCount() : Number(el("batch-limit").value || 5);
  const limitValue = () => allMode() ? "all" : limit();
  const label = (text, cls) => {const node=document.createElement("span");node.textContent=text;if(cls)node.className=cls;return node;};
  const message = text => {el("batch-info").textContent=text;};
  const displayName = row => row.label || row.key;
  const matches = row => [displayName(row),row.key,row.repository_identity||""]
    .some(value=>value.toLocaleLowerCase().includes(el("batch-filter").value.trim().toLocaleLowerCase()));
  const counted = () => {
    el("batch-count").textContent = `${selected.size} selected · ${allMode()?"all available":"limit "+limit()}`;
    el("batch-run").disabled = !engineAvailable || selected.size===0 || busy || selected.size>limit();
    el("batch-retry").disabled = busy || !job || !job.items.some(x=>x.status==="FAILED");
    el("batch-select-all").disabled = busy || !engineAvailable;
    el("batch-select-missing").disabled = busy || !engineAvailable || !catalog.some(x=>x.available&&!x.has_current);
    el("batch-select-visible").disabled = busy || !engineAvailable;
    el("batch-clear").disabled = busy;
    el("batch-limit").disabled = busy;
  };
  const renderChoices = () => {
    const list=el("batch-projects");list.replaceChildren();
    const fragment=document.createDocumentFragment();
    let visible=0;
    for(const row of catalog){
      if(!matches(row))continue;
      visible++;
      const line=document.createElement("label");line.className="batch-project";
      const check=document.createElement("input");check.type="checkbox";check.checked=selected.has(row.key);
      check.disabled=!row.available || busy;check.setAttribute("aria-label",`Include ${displayName(row)}`);
      check.addEventListener("change",()=>{
        if(check.checked){
          if(selected.size>=limit()){
            check.checked=false;message(`Current selection limit: ${limit()} repositories.`);return;
          }
          selected.add(row.key);
        }else selected.delete(row.key);
        counted();
      });
      line.append(check,label(displayName(row)),label(row.available?(row.has_current?"Current profile exists":"Ready"):"Not found",row.available?(row.has_current?"batch-tag ready":"batch-tag"):"batch-tag muted"));
      if(!row.available)line.classList.add("batch-unavailable");
      fragment.append(line);
    }
    if(!visible)fragment.append(label("No repositories match this filter.","tiny-muted"));
    list.append(fragment);
    el("batch-total").textContent=`${catalog.filter(x=>x.available).length} available / ${catalog.length} declared`;
    counted();
  };
  const renderJob = () => {
    const table=el("batch-results");table.replaceChildren();
    if(!job){el("batch-progress").value=0;el("batch-progress").max=1;message("No batch started in this server session.");counted();return;}
    el("batch-progress").max=job.requested||1;el("batch-progress").value=job.completed||0;
    const brief=`${job.completed}/${job.requested} processed · ${job.generated} succeeded · ${job.failed} failed · ${job.status}`;
    message(brief + " · Results are not a maturity score.");
    for(const row of job.items){
      const line=document.createElement("div");line.className="batch-result-row";
      const name=label(displayName(row),"batch-result-name");
      const status=label(row.status,"batch-status batch-"+row.status.toLowerCase());
      line.append(name,status);
      if(row.status==="FAILED")line.append(label(row.error||"Unknown failure","batch-error"));
      if(row.status==="SUCCESS"){
        for(const kind of ["profile","brief"]){
          const btn=document.createElement("button");btn.type="button";btn.className="btn btn-ghost batch-view";
          btn.textContent=kind==="profile"?"View profile":"View brief";
          btn.addEventListener("click",()=>viewCurrent(row.key,kind));line.append(btn);
        }
      }
      table.append(line);
    }
    counted();
  };
  const viewCurrent=async(key,kind)=>{
    const name=catalog.find(row=>row.key===key);
    el("batch-reader-title").textContent=`${name?displayName(name):key} — ${kind==="profile"?"ENGINEERING_PROFILE.md":"AI_NAVIGATION_BRIEF.md"}`;
    el("batch-reader").textContent="Loading current profile…";
    try{
      const result=await getJson(`/api/ai-docs/profile?key=${encodeURIComponent(key)}&kind=${kind}`);
      el("batch-reader").textContent=result.text;
    }catch(error){el("batch-reader").textContent="Unable to read current profile: "+error.message;}
  };
  const stopPolling=()=>{if(pollTimer){clearInterval(pollTimer);pollTimer=null;}};
  const refreshJob=async()=>{
    if(polling)return;
    polling=true;
    try{
      job=await getJson("/api/survey/batch");
      busy=job.status==="RUNNING";
      renderJob();renderChoices();
      if(!busy){stopPolling(); await loadCatalog();}
    }catch(e){stopPolling();busy=false;message("Batch status error: "+e.message);counted();}
    finally{polling=false;}
  };
  const startPolling=()=>{stopPolling();pollTimer=setInterval(refreshJob,1800);};
  const launch=async keys=>{
    if(!engineAvailable)return message("Install or repair the native RepoSurveyor engine first.");
    if(!keys.length || keys.length>limit())return message("Select up to "+limit()+" available projects.");
    if(!confirm(`Generate ${keys.length} current RepoSurveyor profiles? This reads local code and replaces only previously validated current profiles outside the repositories. No files in owner repositories will be written. Each survey can take several minutes.`))return;
    busy=true;counted();renderChoices();
    try{
      job=await postJson("/api/survey/batch",{keys,limit:limitValue(),confirm:"GENERATE REPOSURVEYOR BATCH"});
      renderJob();startPolling();
    }catch(e){busy=false;message("Unable to start batch: "+e.message);counted();renderChoices();}
  };
  const loadCatalog=async()=>{
    try{
      const result=await getJson("/api/survey/batch/catalog");
      catalog=result.projects;engineAvailable=result.engine_available;
      const opt=el("batch-limit").querySelector('option[value="all"]');
      if(opt)opt.textContent=`All available (${availableCount()})`;
      el("batch-engine").textContent=engineAvailable?"RepoSurveyor detected":"RepoSurveyor unavailable";
      el("batch-engine").className="small-pill "+(engineAvailable?"ok":"warn");
      // Remove only no-longer-declared selections, not off-screen selections.
      const available=new Set(catalog.filter(x=>x.available).map(x=>x.key));
      for(const key of selected)if(!available.has(key))selected.delete(key);
      renderChoices();
      return true;
    }catch(e){
      catalog=[];engineAvailable=false;
      el("batch-engine").textContent="Project list unavailable";
      el("batch-engine").className="small-pill warn";
      el("batch-total").textContent="Project list unavailable";
      renderChoices();
      message("Unable to load project list: "+e.message+". Click Refresh to retry.");
      return false;
    }
  };
  el("batch-filter").addEventListener("input",renderChoices);
  el("batch-limit").addEventListener("change",()=>{
    while(selected.size>limit())selected.delete(Array.from(selected).pop());
    renderChoices();
  });
  el("batch-select-visible").addEventListener("click",()=>{
    for(const row of catalog){
      if(selected.size>=limit())break;
      if(row.available && matches(row))selected.add(row.key);
    }
    renderChoices();
  });
  el("batch-select-all").addEventListener("click",()=>{
    // Explicitly switch to full-batch mode; do not silently truncate at 20.
    el("batch-limit").value="all";
    selected.clear();
    for(const row of catalog){if(row.available)selected.add(row.key);}
    renderChoices();
  });
  el("batch-select-missing").addEventListener("click",()=>{
    el("batch-limit").value="all";
    selected.clear();
    for(const row of catalog){if(row.available&&!row.has_current)selected.add(row.key);}
    renderChoices();
  });
  el("batch-clear").addEventListener("click",()=>{selected.clear();renderChoices();});
  el("batch-run").addEventListener("click",()=>launch(Array.from(selected)));
  el("batch-retry").addEventListener("click",()=>{
    if(!job)return;
    const failed=job.items.filter(x=>x.status==="FAILED").map(x=>x.key);
    // A retry is a fresh opt-in batch with a fresh confirmation.
    launch(failed.slice(0,limit()));
  });
  el("batch-refresh").addEventListener("click",async()=>{if(await loadCatalog())await refreshJob();});
  loadCatalog().then(ok=>{if(ok)refreshJob();});
})();
