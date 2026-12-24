"use strict";
const $ = id => document.getElementById(id);
function error(message) {
  $("error").textContent = message;
  clearTimeout(error.timer);
  error.timer = setTimeout(() => $("error").textContent = "", 8000);
}
async function api(url, method="GET", body) {
  const headers = {"X-Camera":"1"};
  if (typeof body === "string") headers["Content-Type"] = "application/json";
  const response = await fetch(url, {method, body, headers});
  if (response.status === 401 && url !== "/login") location.reload();
  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    throw new Error(data.error || (url === "/login" ? "Check your password." : "Request failed ("+response.status+")."));
  }
  return response;
}
window.addEventListener("unhandledrejection", e => error(e.reason.message));
if ($("login")) {
  $("login").onsubmit = async e => {
    e.preventDefault();
    await api("/login","POST",new FormData($("login")));
    location.reload();
  };
} else {
  const form = $("settings"), fields = form.elements;
  const dialog = document.querySelector("dialog");
  let live = false, timer, pending, saving = false, blobURL;
  let photos = [], choices = null;
  $("logout").onclick = async () => {
    stop();
    await api("/logout","POST");
    location.reload();
  };
  function sync() {
    for (const key of ["exposure","gain"]) fields[key].disabled = !$(key+"On").checked;
    fields.brightness.disabled = fields.contrast.value !== "Off";
    fields.contrast.disabled = fields.brightness.value !== "Off";
    for (const slider of form.querySelectorAll("input[type=range]"))
      slider.previousElementSibling.value = slider.disabled ? "Auto" : slider.value;
  }
  sync();
  form.oninput = sync;
  form.onreset = () => setTimeout(sync);
  form.onsubmit = e => e.preventDefault();
  function settings() {
    const data = {};
    for (const field of form.elements) {
      if (!field.name) continue;
      const v = field.value;
      data[field.name] = field.type === "checkbox" ? field.checked :
        field.disabled || v === "Off" ? null :
        ["white","size","effect"].includes(field.name) ? v : Number(v);
    }
    return JSON.stringify(data);
  }
  function showFrame(url, label) {
    if (blobURL) URL.revokeObjectURL(blobURL);
    blobURL = url.startsWith("blob:") ? url : null;
    $("idle").hidden = true;
    $("frame").src = url;
    $("frame").hidden = false;
    $("badge").textContent = label;
  }
  function stop() {
    live = false;
    clearTimeout(timer);
    $("preview").textContent = "Start preview";
    if ($("badge").textContent.startsWith("PREVIEW")) $("badge").textContent = "PAUSED";
  }
  async function nextFrame() {
    if (!live || saving) return;
    try {
      const response = await api("/api/preview","POST",settings());
      const blob = await response.blob();
      if (live && !saving) showFrame(URL.createObjectURL(blob),"PREVIEW · 320×240");
    } catch (e) {
      stop();
      error(e.message);
    }
  }
  async function loop() {
    if (pending || saving || !live) return;
    pending = nextFrame();
    await pending;
    pending = null;
    if (live && !saving) timer = setTimeout(loop, 500);
  }
  $("preview").onclick = () => {
    if (live) return stop();
    live = true;
    $("preview").textContent = "Stop preview";
    $("badge").textContent = "PREVIEW · STARTING";
    loop();
  };
  document.addEventListener("visibilitychange", () => { if (document.hidden) stop(); });
  const url = p => "/photo/"+encodeURIComponent(p.name);
  $("shoot").onclick = async () => {
    const data = settings();
    saving = true;
    stop();
    $("shoot").disabled = $("preview").disabled = true;
    $("message").textContent = "Capturing…";
    try {
      await pending;
      const shot = await (await api("/api/capture","POST",data)).json();
      showFrame(url(shot),"SAVED · "+JSON.parse(data).size);
      $("message").textContent = "Saved to Gallery. Start preview to resume.";
      if (!$("gallery").hidden) await load();
    } catch (e) {
      $("message").textContent = "Could not confirm capture. Check Gallery.";
      error(e.message);
    } finally {
      saving = false;
      $("shoot").disabled = $("preview").disabled = false;
    }
  };
  function tab(gallery) {
    stop();
    $("camera").hidden = gallery;
    $("gallery").hidden = !gallery;
    $("galleryTab").classList.toggle("active", gallery);
    $("cameraTab").classList.toggle("active", !gallery);
    if (gallery) load();
  }
  $("cameraTab").onclick = () => tab(false);
  $("galleryTab").onclick = () => tab(true);
  $("refresh").onclick = load;
  $("date").onchange = $("resolution").onchange = render;
  $("compare").onclick = () => { choices = choices ? null : []; render(); };
  async function load() {
    photos = await (await api("/photos")).json();
    choices = null;
    const select = $("resolution"), current = select.value;
    select.length = 1;
    for (const size of new Set(photos.map(p => p.size))) select.add(new Option(size,size));
    select.value = current;
    if (!select.value) select.selectedIndex = 0;
    render();
  }
  function node(tag, text="") {
    const el = document.createElement(tag);
    el.textContent = text;
    return el;
  }
  function render() {
    const visible = photos.filter(p => p.date.startsWith($("date").value) &&
      (!$("resolution").value || p.size === $("resolution").value));
    $("count").textContent = visible.length + (visible.length === 1 ? " photo" : " photos");
    $("compare").textContent = choices ? "Cancel" : "Compare";
    $("hint").textContent = !visible.length ? (photos.length ? "No matching photos." : "Take a photo to start your gallery.") :
      choices ? "Select two photos · "+choices.length+"/2" : "Newest first · Tap a photo for details";
    $("grid").replaceChildren();
    for (const p of visible) {
      const tile = node("button");
      const image = node("img");
      image.alt = p.name;
      image.loading = "lazy";
      image.src = url(p)+"?thumb";
      tile.append(image,p.date.replace("T"," "));
      tile.classList.toggle("selected",!!choices?.includes(p));
      tile.onclick = () => {
        if (!choices) return inspect([p]);
        if (choices.includes(p)) choices = []; else choices.push(p);
        if (choices.length === 2) { inspect(choices); choices = null; }
        render();
      };
      $("grid").append(tile);
    }
  }
  $("close").onclick = () => dialog.close();
  function inspect(items) {
    $("title").textContent = items.length === 2 ? "Compare" : "Photo details";
    $("viewer").replaceChildren();
    for (const p of items) {
      const card = node("article"), full = node("a"), image = node("img");
      full.href = image.src = url(p);
      image.alt = p.name;
      full.target = "_blank";
      full.rel = "noopener";
      full.append(image);
      const download = node("a","Download");
      download.href = url(p)+"?download";
      card.append(full,node("p",p.name),node("strong",p.size+" · "+Math.ceil(p.bytes/1024)+" KiB"),
        node("p",p.date.replace("T"," ")+(p.seconds ? " · "+p.seconds+" s" : "")),download);
      if (items.length === 1) {
        const remove = node("button","Move to trash");
        remove.className = "danger";
        remove.onclick = async () => {
          if (!confirm("Move "+p.name+" to trash on the Pi?")) return;
          dialog.close();
          await api(url(p),"DELETE");
          await load();
        };
        card.append(remove);
      }
      for (const [k,v] of Object.entries(p.settings || {}))
        card.append(node("p",k+" · "+(v ?? (["gain","exposure"].includes(k) ? "Auto" : "Off"))));
      $("viewer").append(card);
    }
    dialog.showModal();
  }
}
