/* Market Monitor: veilig opslaan naar GitHub met een tijdelijk toegangstoken. */
(() => {
  'use strict';
  const owner = 'BrokeFred', repo = 'etf-monitor';
  const storageKey = 'market-monitor-fondsen-v1';
  const api = `https://api.github.com/repos/${owner}/${repo}`;
  let token = '';
  const section = document.getElementById('fondsen');
  if (!section) return;
  const card = document.createElement('div');
  card.className = 'card';
  const heading = document.createElement('h2');
  heading.textContent = 'Rechtstreeks opslaan op GitHub';
  const note = document.createElement('p');
  note.className = 'muted';
  note.textContent = 'Bewaar eerst je wijzigingen via Toevoegen of Wijziging opslaan. Klik daarna hier om je hele fondsenlijst op GitHub te zetten. Je toegangstoken wordt niet opgeslagen.';
  const label = document.createElement('label');
  label.htmlFor = 'githubToken';
  label.textContent = 'GitHub-toegangstoken (alleen voor deze sessie)';
  const input = document.createElement('input');
  input.id = 'githubToken'; input.type = 'password'; input.autocomplete = 'off';
  input.placeholder = 'github_pat_...';
  const button = document.createElement('button');
  button.type = 'button'; button.className = 'primary';
  button.textContent = 'Opslaan op GitHub en dashboard bijwerken';
  const status = document.createElement('p');
  status.setAttribute('role', 'status'); status.setAttribute('aria-live', 'polite');
  card.append(heading, note, label, input, document.createElement('br'), button, status);
  section.append(card);
  function headers(t) {
    return {Accept:'application/vnd.github+json', Authorization:`Bearer ${t}`,
      'X-GitHub-Api-Version':'2022-11-28'};
  }
  async function responseJson(response) {
    const body = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(body.message || `GitHub HTTP ${response.status}`);
    return body;
  }
  function base64Utf8(s) {
    const bytes = new TextEncoder().encode(s);
    let binary = '';
    for (const b of bytes) binary += String.fromCharCode(b);
    return btoa(binary);
  }
  button.addEventListener('click', async () => {
    button.disabled = true;
    try {
      token = input.value.trim(); input.value = '';
      if (!token) throw new Error('Vul eerst je GitHub-toegangstoken in.');
      const saved = localStorage.getItem(storageKey);
      if (!saved) throw new Error('Geen lokale fondsenlijst gevonden.');
      const funds = JSON.parse(saved);
      if (!Array.isArray(funds) || funds.length > 20 || funds.some(f =>
        !f || typeof f.naam !== 'string' || !f.naam.trim() ||
        typeof f.ticker !== 'string' || !/^[A-Z0-9.^=\-]{1,30}$/.test(f.ticker))) {
        throw new Error('De fondsenlijst is ongeldig.');
      }
      status.textContent = 'Huidige GitHub-versie controleren...';
      const fileUrl = `${api}/contents/fondsen.json`;
      const current = await responseJson(await fetch(fileUrl + '?ref=main', {headers:headers(token)}));
      if (!current.sha) throw new Error('GitHub gaf geen bestandsversie terug.');
      const content = base64Utf8(JSON.stringify(funds, null, 2) + '\n');
      status.textContent = 'Fondsenlijst opslaan...';
      await responseJson(await fetch(fileUrl, {
        method:'PUT', headers:{...headers(token), 'Content-Type':'application/json'},
        body:JSON.stringify({message:'Fondsen bijgewerkt vanuit Market Monitor', content,
          sha:current.sha, branch:'main'})
      }));
      status.textContent = 'Fondsenlijst opgeslagen. Dashboard-workflow starten...';
      const run = await fetch(`${api}/actions/workflows/dashboard.yml/dispatches`, {
        method:'POST', headers:{...headers(token), 'Content-Type':'application/json'},
        body:JSON.stringify({ref:'main'})
      });
      if (run.status !== 204) {
        const err = await run.json().catch(() => ({}));
        status.textContent = 'Fondsen opgeslagen, maar de workflow is niet gestart: ' + (err.message || `HTTP ${run.status}`) + '. Start Dashboard bijwerken handmatig.';
      } else {
        status.textContent = 'Gelukt: fondsen.json opgeslagen en Dashboard bijwerken gestart. Bekijk straks de nieuwe koersen.';
      }
    } catch (err) {
      status.textContent = 'Niet gelukt: ' + err.message;
    } finally {
      token = ''; button.disabled = false;
    }
  });
})();
