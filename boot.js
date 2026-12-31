// The one piece of JavaScript left: a browser cannot start Python by itself.
// This loads MicroPython (a small Python that runs in web pages), hands it the
// .py files named in the <script> tag, and imports the main one.
import { loadMicroPython } from './vendor/micropython/micropython.mjs';

const tag = document.querySelector('script[data-main]');
const here = new URL('.', tag.src);

try {
  const python = await loadMicroPython({
    heapsize: Number(tag.dataset.heap || 8) * 1024 * 1024,
    stdout: (line) => console.log(line),
    stderr: (line) => console.error(line),
  });
  for (const name of tag.dataset.py.split(' ')) {
    const res = await fetch(new URL(name, here));
    if (!res.ok) throw new Error(`${name}: ${res.status}`);
    python.FS.writeFile(name, await res.text());
  }
  await python.runPythonAsync(`import ${tag.dataset.main}`);
} catch (e) {
  console.error(e);
  const note = document.createElement('p');
  note.setAttribute('role', 'alert');
  note.textContent = 'This page could not start. Check your connection and reload.';
  document.body.prepend(note);
}
