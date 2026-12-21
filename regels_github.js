/* Market Monitor: signaalregels naar GitHub opslaan. Geen token bewaren. */
(() => {
  'use strict';
  const OWNER = 'BrokeFred', REPO = 'etf-monitor', BRANCH = 'main';
  const API = `https://api.github.com/repos/${OWNER}/${REPO}/contents/regels.json`;
  const HEADERS = token => ({
    'Accept': 'application/vnd.github+json',
    'Authorization': `Bearer ${token}`,
    'X-GitHub-Api-Version': '2022-11-28'
  });
  const signalTab = document.querySelector('[data-tab="signalen"]') ||
    [...document.querySelectorAll('[data-tab]')].find(e => /signalen/i.test(e.textContent));
  const section = signalTab ? document.getElementById(signalTab.dataset.tab) :
    [...document.querySelectorAll('section')].find(e => /signalen/i.test(e.id));
  if (!section) { console.warn('Signalenbeheer niet gevonden'); return; }
  const panel = document.createElement('div');
  panel.className = 'card';
  const title = document.createElement('h2'); title.textContent = 'Regels opslaan op GitHub';
  const explanation = document.createElement('p');
  explanation.textContent = 'Sla je huidige signaalregels op als regels.json in je repository. Het token wordt niet opgeslagen.';
  const label = document.createElement('label'); label.textContent = 'GitHub-toegangstoken';
  const tokenInput = document.createElement('input'); tokenInput.type = 'password';
  tokenInput.autocomplete = 'off'; tokenInput.placeholder = 'github_pat_...';
  label.append(tokenInput);
  const button = document.createElement('button'); button.type = 'button';
  button.className = 'primary'; button.textContent = 'Regels opslaan op GitHub';
  const status = document.createElement('p'); status.setAttribute('role', 'status');
  status.setAttribute('aria-live', 'polite');
  panel.append(title, explanation, label, button, status); section.append(panel);
  function getRules() {
    const key = 'market-monitor-regels-v1';
    const opgeslagen = localStorage.getItem(key);

    if (opgeslagen === null) {
        throw new Error('Geen lokaal opgeslagen signaalregels gevonden.');
    }

    const regels = JSON.parse(opgeslagen);

    if (!Array.isArray(regels)) {
        throw new Error('Ongeldig formaat van signaalregels.');
    }

    return regels;
  }
  function base64Utf8(str) {
    const bytes = new TextEncoder().encode(str);
    let binary = '';
    for (let i = 0; i < bytes.length; i += 8192)
      binary += String.fromCharCode(...bytes.subarray(i, i + 8192));
    return btoa(binary);
  }
  button.addEventListener('click', async () => {
    const token = tokenInput.value.trim();
    if (!token) { status.textContent = 'Vul eerst je token in.'; return; }
    button.disabled = true;
    status.textContent = 'Regels opslaan...';
    try {
      const rules = getRules();
      const existing = await fetch(API + '?ref=' + BRANCH, {headers: HEADERS(token), cache:'no-store'});
      let sha;
      if (existing.ok) sha = (await existing.json()).sha;
      else if (existing.status !== 404) throw new Error(`GitHub lezen: HTTP ${existing.status}`);
      const body = {
        message: 'Signaalregels bijwerken via Market Monitor',
        content: base64Utf8(JSON.stringify(rules, null, 2) + '\n'),
        branch: BRANCH,
        ...(sha ? {sha} : {})
      };
      const response = await fetch(API, {
        method: 'PUT', headers: {...HEADERS(token), 'Content-Type':'application/json'},
        body: JSON.stringify(body)
      });
      if (!response.ok) throw new Error(`GitHub opslaan: HTTP ${response.status}`);
      status.textContent = `${rules.length} regel(s) opgeslagen in regels.json op GitHub. Python gebruikt deze regels nog niet automatisch.`;
    } catch (err) {
      status.textContent = 'Opslaan mislukt: ' + err.message;
    } finally {
      tokenInput.value = '';
      button.disabled = false;
    }
  });
})();
