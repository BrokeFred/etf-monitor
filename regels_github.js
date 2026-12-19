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
    // Signalenbeheer bewaart regels lokaal. Zoek de sleutel zonder een vaste naam aan te nemen.
    const matches = [];
    for (let i = 0; i < localStorage.length; i++) {
      const key = localStorage.key(i);
      if (!/regel|signal/i.test(key)) continue;
      try {
        const obj = JSON.parse(localStorage.getItem(key));
        const arr = Array.isArray(obj) ? obj : (Array.isArray(obj?.regels) ? obj.regels : null);
        if (arr && arr.every(x => x && typeof x === 'object' && !Array.isArray(x)))
          matches.push({key, arr});
      } catch (_) { /* niet ons JSON-formaat */ }
    }
    if (matches.length !== 1) throw new Error(`Kon de opgeslagen signaalregels niet eenduidig vinden (${matches.length} kandidaten). Download voorlopig regels.json via Signalenbeheer.`);
    return matches[0].arr;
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
