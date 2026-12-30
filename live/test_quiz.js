// node --test test_quiz.js
const test = require('node:test');
const assert = require('node:assert/strict');
const code = require('node:fs').readFileSync(__dirname + '/pruefungen.js', 'utf8');
const {rueckmeldung, aufloesung} = new Function('location', code + ';return {rueckmeldung, aufloesung}')({});
const q = {runde: 2, frage: 'Welches Bauteil?', choices: {0: 'Spule', 1: 'LED'}, answer: '1',
  tally: {0: 2, 1: 1}, angaben: ['Messdaten'], stand: {}, phase: 'geloest'};
function handy(choice, runde = 2) {
  const ich = {choice, runde, points: choice === '1' ? 900 : 0};
  return rueckmeldung(q, ich) + aufloesung(q, null, ich);
}
test('Falsche Antwort ist rot und die richtige Lösung steht direkt darunter', () => {
  const html = handy('0');
  assert.match(html, /class="defekt"[^>]*>Falsche Antwort<\/h2><p>Richtige Antwort: <strong>LED/);
  assert.match(html, /Deine Antwort: Spule/);
  assert.doesNotMatch(html, /✓|class="ok"/);
});
test('Nur eine richtige Antwort aus der aktuellen Runde bekommt einen Haken', () => {
  assert.match(handy('1'), /✓ Richtig · \+900/);
  for (const html of [handy(null), handy('1', 1)]) {
    assert.match(html, /Keine Antwort/);
    assert.doesNotMatch(html, /✓|Falsche Antwort/);
  }
});
test('Spielleitung sieht Frage, Lösung und Abstimmung getrennt', () => {
  const html = aufloesung(q, null);
  assert.match(html, /Welches Bauteil.*Richtige Antwort: LED.*Antworten der Klasse.*✓ LED/);
  assert.doesNotMatch(html, /Deine Antwort|Falsche Antwort/);
});
