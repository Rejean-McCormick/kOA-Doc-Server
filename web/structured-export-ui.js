"use strict";
/* Independent structured full export: existing documents/context buttons unchanged. */
let structuredTimer = null;
let structuredJob = null;

async function pollStructuredExport() {
  if (!structuredJob) return;
  const target = $('structured-export-result');
  try {
    const state = await getJson('/api/export/structured/' + encodeURIComponent(structuredJob));
    const count = fmt(state.included_files || 0);
    const bytes = fmt(state.included_bytes || 0);
    if (state.status === 'RUNNING') {
      target.textContent = `Export en cours : ${count} fichiers · ${bytes} octets\n${state.current || 'Préparation des index…'}`;
      return;
    }
    clearInterval(structuredTimer);
    structuredTimer = null;
    $('btn-export-structured').disabled = false;
    if (state.status === 'FAILED') {
      target.textContent = 'Export arrêté sans archive : ' + (state.error || 'Erreur inconnue');
      return;
    }
    const res = state.result;
    const s = res.summary;
    target.textContent = '';
    const heading = document.createElement('strong');
    heading.textContent = `${s.status} · ${fmt(s.files_included)} fichiers · ${fmt(s.bytes_included)} octets`;
    const note = document.createElement('p');
    note.textContent = `${fmt(s.documents_included)} documents, ${fmt(s.wiki_pages_included)} pages wiki, ${fmt(s.projects_selected)} projets, ${fmt(s.wikis_detected)} wikis · ${fmt(s.skipped_files)} exclusions · ${fmt(s.scope_excluded_directories || 0)} dossiers et ${fmt(s.scope_excluded_files || 0)} fichiers historiques hors périmètre · ${fmt(s.missing_sources)} sources absentes. Aucun contexte IA tronqué.`;
    const a = document.createElement('a');
    a.href = res.download_url;
    a.download = res.filename;
    a.textContent = 'Télécharger ' + res.filename + ' ↓';
    const digest = document.createElement('p');
    digest.className = 'tiny-muted';
    digest.textContent = 'SHA-256 : ' + res.sha256;
    target.append(heading, note, a, digest);
  } catch (error) {
    if (structuredTimer) clearInterval(structuredTimer);
    structuredTimer = null;
    $('btn-export-structured').disabled = false;
    target.textContent = 'Lecture du suivi impossible : ' + error.message;
  }
}

async function startStructuredExport() {
  const button = $('btn-export-structured');
  const target = $('structured-export-result');
  const scope = $('structured-export-scope').value;
  if (scope === 'selected' && !app.selected.size) {
    target.textContent = 'Aucun projet sélectionné. Choisir des dépôts dans Explorer ou sélectionner Tout le catalogue.';
    return;
  }
  const include_history = $('structured-export-history').checked;
  const include_wikis = $('structured-export-wikis').checked;
  if (!confirm('Créer un export documentaire total structuré, en lecture seule ? Les fichiers exclus ou manquants seront déclarés dans EXCLUSIONS.json.')) return;
  button.disabled = true;
  target.textContent = 'Création de la tâche d’export…';
  try {
    const result = await postJson('/api/export/structured', {
      confirm: 'EXPORT TOTAL STRUCTURE',
      scope,
      repositories: scope === 'selected' ? [...app.selected] : [],
      include_wikis,
      include_history,
      max_mb: Number($('structured-export-budget').value)
    });
    structuredJob = result.id;
    await pollStructuredExport();
    if (structuredJob && structuredTimer === null && button.disabled) {
      structuredTimer = setInterval(pollStructuredExport, 1800);
    }
  } catch (error) {
    button.disabled = false;
    target.textContent = 'Export refusé : ' + error.message;
  }
}

$('btn-export-structured').addEventListener('click', startStructuredExport);
