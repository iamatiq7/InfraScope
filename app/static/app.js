const table = document.getElementById("grid");
if (table) {
  const $ = id => document.getElementById(id), size = 10;
  const heads = [...table.tHead.rows[0].cells], all = [...table.tBodies[0].rows];
  let page = 0;
  const text = (r, i) => r.cells[i].textContent;
  $("col").add(new Option("Filter by column", ""));
  heads.forEach((h, i) => $("col").add(new Option(h.textContent, i)));
  function values() {
    const i = $("col").value;
    $("val").replaceChildren(new Option("All values", ""));
    if (i !== "") [...new Set(all.map(r => text(r, i)))].sort().forEach(v => $("val").add(new Option(v, v)));
  }
  function draw() {
    const q = $("q").value.toLowerCase(), i = $("col").value, v = $("val").value;
    const hits = all.filter(r => [...r.cells].some(c => c.textContent.toLowerCase().includes(q)) && (!v || text(r, i) === v));
    const pages = Math.max(1, Math.ceil(hits.length / size));
    page = Math.min(page, pages - 1);
    table.tBodies[0].replaceChildren(...hits.slice(page * size, (page + 1) * size));
    $("info").textContent = `${hits.length} results, page ${page + 1} of ${pages}`;
    $("prev").disabled = page === 0;
    $("next").disabled = page >= pages - 1;
  }
  heads.forEach((h, i) => h.onclick = () => {
    const dir = h.getAttribute("aria-sort") === "ascending" ? -1 : 1;
    heads.forEach(x => x.setAttribute("aria-sort", "none"));
    h.setAttribute("aria-sort", dir === 1 ? "ascending" : "descending");
    all.sort((a, b) => dir * text(a, i).localeCompare(text(b, i), undefined, {numeric: true}));
    draw();
  });
  $("q").oninput = $("val").onchange = () => { page = 0; draw(); };
  $("col").onchange = () => { values(); page = 0; draw(); };
  $("prev").onclick = () => { page--; draw(); };
  $("next").onclick = () => { page++; draw(); };
  const params = new URLSearchParams(location.search);
  const start = heads.findIndex(h => h.textContent === params.get("col"));
  if (start >= 0) $("col").value = start;
  values();
  if (start >= 0) $("val").value = params.get("val") ?? "";
  draw();
}
