const pages = [
  { url: "/", title: "Planbord: de handleiding", words: "start begin handleiding planbord" },
  { url: "/taken/", title: "Taken beheren", words: "taak taken maken bord kaart kolom" },
  { url: "/over/", title: "Over deze handleiding", words: "eigenaar versie fout melden" },
];
const dlg = document.querySelector("dialog.search");
const input = dlg.querySelector("input");
const list = dlg.querySelector(".results");
const status = dlg.querySelector(".status");
function openSearch() { if (!dlg.open) { dlg.showModal(); input.focus(); } }
function search() {
  const q = input.value.trim().toLowerCase();
  const key = q.slice(0, 4);
  const hits = q ? pages.filter((p) => p.words.split(" ").some((w) => w.startsWith(key))) : [];
  list.innerHTML = hits.map((p) => '<li><a href="' + p.url + '">' + p.title + "</a></li>").join("");
  status.textContent = q ? (hits.length ? hits.length + " resultaten voor " + q : "Geen resultaten voor " + q) : "";
}
input.addEventListener("input", search);
document.addEventListener("keydown", (e) => {
  const typing = ["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement.tagName);
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); openSearch(); }
  else if (e.key === "/" && !dlg.open && !typing) { e.preventDefault(); openSearch(); }
});
document.querySelector(".search-open").addEventListener("click", openSearch);
dlg.querySelector(".close").addEventListener("click", () => dlg.close());
const btn = document.querySelector("button.menu");
const nav = document.getElementById("zijbalk");
function setMenu(open) { btn.setAttribute("aria-expanded", String(open)); nav.classList.toggle("open", open); }
btn.addEventListener("click", () => setMenu(btn.getAttribute("aria-expanded") !== "true"));
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && btn.getAttribute("aria-expanded") === "true") { setMenu(false); btn.focus(); }
});
const sel = document.querySelector("select.theme");
sel.value = localStorage.getItem("theme") || "auto";
sel.addEventListener("change", () => {
  localStorage.setItem("theme", sel.value);
  const dark = sel.value === "dark" || (sel.value === "auto" && matchMedia("(prefers-color-scheme: dark)").matches);
  document.documentElement.dataset.theme = dark ? "dark" : "light";
});
