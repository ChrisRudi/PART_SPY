// Lässt das umgeschriebene Programm in MicroPython laufen. Aufruf durch test_programm.py: node test_programm.mjs MICROPYTHON.mjs ORDNER
import {readFileSync, writeFileSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
const [, , wo, ordner] = process.argv;
const {loadMicroPython} = await import(pathToFileURL(wo));
// pystack: 12 KB für verschachtelte Aufrufe. Am Gerät liegen sie auf dem Stapel mit 42 KB, siehe allein.h
const mp = await loadMicroPython({heapsize: 6e6, pystack: 3 * 1024, linebuffer: true});
for (const [name, text] of Object.entries(JSON.parse(readFileSync(ordner + '/programm.json', 'utf8')))) mp.FS.writeFile('/' + name, text);
mp.FS.writeFile('/faelle.json', readFileSync(ordner + '/faelle.json'));
try { mp.runPython("import sys; sys.path.insert(0, '/'); import pruefen"); } catch (e) { console.log(String(e.message)); }
writeFileSync(ordner + '/antworten.json', mp.FS.readFile('/antworten.json'));
