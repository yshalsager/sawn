const api = "https://api.github.com/repos/yshalsager/sawn/releases";
const releasePath = "https://github.com/yshalsager/sawn/releases/download/";

async function get(path) {
  const response = await fetch(api + path, { credentials: "omit" });
  if (!response.ok) throw new Error(`GitHub API: ${response.status}`);
  return response.json();
}

async function cached(name, load) {
  const key = `sawn:releases:v1:${name}`;
  try {
    const entry = JSON.parse(sessionStorage.getItem(key));
    if (entry && Date.now() - entry.at < 15 * 60 * 1000) return entry.value;
  } catch { /* Storage is optional. */ }
  const value = await load();
  try {
    sessionStorage.setItem(key, JSON.stringify({ at: Date.now(), value }));
  } catch { /* Storage is optional. */ }
  return value;
}

async function showLatest() {
  const release = await cached("latest", () => get("/latest"));
  if (!/^v[\w.-]+$/.test(release.tag_name) || !Array.isArray(release.assets)) return;
  let found = false;
  for (const link of document.querySelectorAll("[data-abi]")) {
    const abi = link.dataset.abi;
    const name = `sawn_${release.tag_name}${abi === "arm" ? "" : `_${abi}`}.apk`;
    const url = `${releasePath}${release.tag_name}/${name}`;
    const asset = release.assets.find(a => a.name === name && a.browser_download_url === url);
    if (!asset) continue;
    link.href = url;
    found = true;
    if (asset.size > 0) {
      const size = link.querySelector(".size");
      size.textContent = `${(asset.size / 1048576).toFixed(1)} MiB`;
      size.hidden = false;
    }
  }
  const date = new Date(release.published_at);
  if (!found || !release.published_at || !Number.isFinite(date.getTime())) return;
  const time = document.getElementById("published");
  time.dateTime = date.toISOString();
  time.textContent = new Intl.DateTimeFormat("ar", {
    dateStyle: "medium", calendar: "gregory", timeZone: "UTC"
  }).format(date);
  document.getElementById("version").textContent = release.tag_name.slice(1);
  document.getElementById("release").hidden = false;
}

async function countDownloads() {
  let total = 0;
  for (let page = 1; ; page++) {
    const releases = await get(`?per_page=100&page=${page}`);
    for (const release of releases) {
      for (const asset of release.assets) {
        if (/\.apk$/i.test(asset.name)) total += asset.download_count;
      }
    }
    if (releases.length < 100) return total;
  }
}

async function showDownloads() {
  const total = await cached("count", countDownloads);
  if (!Number.isSafeInteger(total) || total <= 0) return;
  document.getElementById("count").textContent = total.toLocaleString("ar");
  document.getElementById("downloads-total").hidden = false;
}

showLatest().catch(() => { /* Keep the fallback links. */ });
showDownloads().catch(() => { /* Leave the counter hidden. */ });
