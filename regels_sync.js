/* Market Monitor: synchroniseer regels.json tussen GitHub Pages en lokale browser.
   Laad dit NA signalenbeheer.js en regels_github.js.
   GitHub is de bron; niet-gepubliceerde lokale wijzigingen worden nooit stil overschreven. */
(() => {
  'use strict';
  const KEY = 'market-monitor-regels-v1';
  const BASE = 'market-monitor-regels-github-basis-v1';
  const url = 'regels.json';
  const $ = id => document.getElementById(id);
  const canonical = data => JSON.stringify(data);
  const parse = text => {
    const value = JSON.parse(text);
    if (!Array.isArray(value)) throw new Error('regels.json is geen lijst');
    return value;
  };
  const message = text => {
    const target = $('sb-status');
    if (target) target.textContent = text;
  };

  // Corrigeer de verouderde tekst van de oorspronkelijke regelbouwer.
  const section = $('signalen');
  if (section) {
    const notice = section.querySelector('.notice');
    if (notice) notice.textContent =
      'Wijzigingen worden eerst lokaal opgeslagen. Klik op Opslaan op GitHub om ze beschikbaar te maken voor de automatische signaalcontrole en Telegram. Niet-opgeslagen wijzigingen blijven op dit apparaat.';
  }

  async function synchronize() {
    let remote;
    try {
      const verseUrl = new URL(url, window.location.href);
      verseUrl.searchParams.set('_t', Date.now());

      const response = await fetch(verseUrl.toString(), {cache:'no-store'});
      if (!response.ok) throw new Error('HTTP ' + response.status);
      remote = parse(await response.text());
    } catch (err) {
      message('GitHub-regels niet geladen (' + err.message + '). Lokale regels blijven behouden.');
      return;
    }

    const remoteText = canonical(remote);
    let localText, baseText;
    try {
      localText = canonical(parse(localStorage.getItem(KEY) || '[]'));
      baseText = localStorage.getItem(BASE);
    } catch (_) {
      localText = null;
      baseText = localStorage.getItem(BASE);
    }

    // Geen verschil: registreer de GitHub-versie als laatst gesynchroniseerde basis.
    if (localText === remoteText) {
      localStorage.setItem(BASE, remoteText);
      message('Signaalregels zijn gelijk aan GitHub.');
      return;
    }

    // Bij lokale wijzigingen t.o.v. de laatst ingelezen GitHub-versie niet automatisch overschrijven.
    const localModified = baseText !== null && localText !== baseText;
    // Eerste synchronisatie met reeds bestaande lokale regels is ook potentieel een conflict.
    const firstConflict = baseText === null && localText !== canonical([]) && localText !== null;
    if (localModified || firstConflict) {
      const useGitHub = window.confirm(
        'Je lokale signaalregels verschillen van GitHub.\n\n' +
        'OK: laad de GitHub-regels (lokale wijzigingen worden vervangen).\n' +
        'Annuleren: behoud de lokale regels; publiceer ze desgewenst met Opslaan op GitHub.'
      );
      if (!useGitHub) {
        message('Lokale regels behouden. GitHub-regels niet overgenomen.');
        return;
      }
    }

    try {
      localStorage.setItem(KEY, remoteText);
      localStorage.setItem(BASE, remoteText);
    } catch (err) {
      message('Synchronisatie niet opgeslagen: ' + err.message);
      return;
    }
    // signalenbeheer.js houdt de regels intern bij: herladen is nodig om de lijst te vernieuwen.
    window.location.reload();
  }

  synchronize();
})();
