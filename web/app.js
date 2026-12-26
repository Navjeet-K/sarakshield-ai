const speedSlider = document.getElementById("speed-slider");
const sliderVal = document.getElementById("slider-val");
const zoneSelect = document.getElementById("zone-select");
const gaugeValue = document.getElementById("gauge-value");
const gaugeFill = document.getElementById("gauge-fill");
const zoneBadge = document.getElementById("zone-badge");
const gpsPill = document.getElementById("gps-pill");
const screenAlert = document.getElementById("screen-alert");
const alertHeadline = document.getElementById("alert-headline");
const alertDetail = document.getElementById("alert-detail");
const potholeHud = document.getElementById("pothole-hud");
const potholeHudText = document.getElementById("pothole-hud-text");
const visionImg = document.getElementById("vision-img");
const visionBadge = document.getElementById("vision-badge");
const nhTotalDist = document.getElementById("nh-total-dist");
const nhSegLabel = document.getElementById("nh-seg-label");
const nhSegDist = document.getElementById("nh-seg-dist");
const nhProgressFill = document.getElementById("nh-progress-fill");
const nhRunningAvg = document.getElementById("nh-running-avg");
const nhTrendBadge = document.getElementById("nh-trend-badge");
const nhHistory = document.getElementById("nh-history");
const alertsFeed = document.getElementById("alerts-feed");
const sosCard = document.getElementById("sos-card");
const sosStatus = document.getElementById("sos-status");
const sosBody = document.getElementById("sos-body");
const crowdPotholeNote = document.getElementById("crowd-pothole-note");

let crashCountdownTimer = null;
let crashCountdownSec = 0;

async function postJson(url, payload = {}) {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return res.json();
}

function renderState(s) {
  const speed = Math.round(s.speed_kmh);
  speedSlider.value = speed;
  sliderVal.textContent = speed;
  zoneSelect.value = s.zone_key;
  zoneBadge.textContent = `Limit: ${s.legal_limit_kmh} km/h`;
  gpsPill.textContent = `GPS: ${s.lat.toFixed(5)}, ${s.lon.toFixed(5)}`;

  // Speedometer arc (0 to 160 km/h -> dashoffset 314 down to 0)
  gaugeValue.textContent = speed;
  const pct = Math.min(1, Math.max(0, speed / 160));
  gaugeFill.style.strokeDashoffset = String(314 * (1 - pct));
  const lvl = s.screen_alert.level.toLowerCase();
  gaugeFill.style.stroke = lvl === "overspeed" ? "#ef4444" : lvl === "caution" ? "#f59e0b" : "#22c55e";

  // Screen alert banner
  screenAlert.className = `alert-banner ${lvl}`;
  alertHeadline.textContent = s.screen_alert.headline;
  alertDetail.textContent = s.screen_alert.detail;

  // Vision & Pothole HUD
  const v = s.vision || {};
  if (v.annotated_image_b64) visionImg.src = v.annotated_image_b64;
  visionBadge.textContent = `${v.pothole_count || 0} Hazard(s)${v.max_depth_cm ? ` · ~${v.max_depth_cm} cm` : ""}`;
  if (v.pothole_count > 0) {
    potholeHud.className = "pothole-hud warn";
    potholeHudText.textContent = v.hud_warning;
  } else {
    potholeHud.className = "pothole-hud clear";
    potholeHudText.textContent = "ROAD SURFACE CLEAR";
  }

  const cp = s.crowdsourced_potholes || [];
  if (cp.length > 0) {
    const latest = cp[cp.length - 1];
    crowdPotholeNote.textContent = `Crowdsourced Hazard Map: ${cp.length} pothole(s) shared (latest: ~${latest.max_depth_cm} cm @ ${latest.lat}, ${latest.lon})`;
  } else {
    crowdPotholeNote.textContent = "Crowdsourced Hazard Map: 0 potholes shared with upcoming vehicles.";
  }

  // NH 5 km Corridor
  const c = s.corridor;
  nhTotalDist.textContent = `${c.total_distance_km.toFixed(2)} km`;
  nhSegLabel.textContent = `Segment #${c.current_segment_index} (${((c.current_segment_index - 1) * 5)}–${c.current_segment_index * 5} km)`;
  nhSegDist.textContent = `${c.segment_distance_km.toFixed(2)} / 5.0 km`;
  nhProgressFill.style.width = `${c.segment_progress_pct}%`;
  nhRunningAvg.textContent = `${c.running_avg_kmh.toFixed(1)} km/h`;

  if (c.last_segment) {
    const ls = c.last_segment;
    const arrow = ls.trend === "INCREASED" ? "↑" : ls.trend === "DECREASED" ? "↓" : "→";
    const deltaStr = ls.delta_kmh !== null ? ` (${ls.delta_kmh > 0 ? "+" : ""}${ls.delta_kmh} km/h)` : "";
    nhTrendBadge.textContent = `${arrow} ${ls.trend}${deltaStr}`;
    nhTrendBadge.style.color = ls.status === "VIOLATION" ? "#fca5a5" : "#86efac";
  } else {
    nhTrendBadge.textContent = "Waiting for 5 km mark";
    nhTrendBadge.style.color = "#cbd5e1";
  }

  if (c.history && c.history.length > 0) {
    nhHistory.innerHTML = [...c.history].reverse().map((h) => {
      const tagColor = h.status === "VIOLATION" ? "#ef4444" : "#22c55e";
      const delta = h.delta_kmh !== null ? ` | ${h.trend} (${h.delta_kmh > 0 ? "+" : ""}${h.delta_kmh})` : " | BASELINE";
      return `<div class="history-item">
        <span><strong>${h.start_km}–${h.end_km} km</strong>: ${h.avg_speed_kmh} km/h${delta}</span>
        <strong style="color:${tagColor}">${h.status}</strong>
      </div>`;
    }).join("");
  } else {
    nhHistory.innerHTML = `<div class="empty-note">Cross 5.0 km (or click "+2.5 km Jump" twice) to see 5 km average speed &amp; increase/decrease report.</div>`;
  }

  // Trusted contact feed
  const rec = s.trusted_contact.recent_alerts || [];
  if (rec.length > 0) {
    alertsFeed.innerHTML = rec.map((a) => {
      const isSos = a.alert_type === "COLLISION_112";
      const t = new Date(a.timestamp * 1000).toLocaleTimeString();
      return `<div class="sms-item ${isSos ? "sos" : ""}">
        <div class="sms-meta">To: ${a.recipient_name} · ${a.alert_type} · ${t}</div>
        <div>${a.message}</div>
      </div>`;
    }).join("");
  } else {
    alertsFeed.innerHTML = `<div class="empty-note">No speed-limit violations yet.</div>`;
  }

  // 112 Emergency SOS
  const e = s.emergency_112;
  if (crashCountdownTimer !== null) {
    return; // Countdown UI is active
  }
  if (e) {
    sosCard.classList.add("dispatched");
    sosStatus.className = "sos-status active";
    sosStatus.textContent = `112 DISPATCHED (${e.generation_time_ms} ms)`;
    const fm = e.five_min_summary;
    sosBody.innerHTML = `
      <div class="sos-grid">
        <div class="sos-box"><strong>Impact:</strong> ${e.impact_g_force}G @ ${e.impact_speed_kmh} km/h</div>
        <div class="sos-box"><strong>GPS:</strong> <a href="${e.location.maps_url}" target="_blank" style="color:#38bdf8">${e.location.lat}, ${e.location.lon}</a></div>
        <div class="sos-box"><strong>5-Min Avg / Peak:</strong> ${fm.avg_speed_kmh} / ${fm.peak_speed_kmh} km/h</div>
        <div class="sos-box"><strong>Overspeed / Potholes:</strong> ${fm.overspeed_time_pct}% / ${fm.potholes_encountered}</div>
      </div>
      <div class="sos-summary">${e.summary_text}</div>
    `;
  } else {
    sosCard.classList.remove("dispatched");
    sosStatus.className = "sos-status standby";
    sosStatus.textContent = "STANDBY";
    sosBody.innerHTML = `<p class="empty-note">Rolling 5-minute blackbox buffer active. On collision impact, AI dials <strong>112</strong>, shares GPS location, and sends a 5-minute vehicle telemetry summary within seconds.</p>`;
  }
}

async function tickNow(dtSec = 1.0) {
  const s = await postJson("/api/tick", {
    speed_kmh: Number(speedSlider.value),
    zone_key: zoneSelect.value,
    dt_sec: dtSec,
  });
  renderState(s);
}

speedSlider.addEventListener("input", () => {
  sliderVal.textContent = speedSlider.value;
});
speedSlider.addEventListener("change", () => tickNow(1.0));
zoneSelect.addEventListener("change", () => tickNow(1.0));

document.getElementById("btn-ff-5km").addEventListener("click", async () => {
  const spd = Math.max(30, Number(speedSlider.value));
  const dtFor25Km = (2.5 / spd) * 3600;
  const s = await postJson("/api/tick", { speed_kmh: spd, zone_key: zoneSelect.value, dt_sec: dtFor25Km });
  renderState(s);
});

document.getElementById("btn-overspeed").addEventListener("click", async () => {
  speedSlider.value = 108;
  const s = await postJson("/api/tick", { speed_kmh: 108, zone_key: zoneSelect.value, dt_sec: 2.0 });
  renderState(s);
});

async function dispatchCollisionNow() {
  if (crashCountdownTimer) {
    clearInterval(crashCountdownTimer);
    crashCountdownTimer = null;
  }
  const res = await postJson("/api/emergency/collision", { impact_g: 7.4 });
  renderState(res.state);
}

function cancelCrashCountdown() {
  if (crashCountdownTimer) {
    clearInterval(crashCountdownTimer);
    crashCountdownTimer = null;
  }
  fetch("/api/state").then((r) => r.json()).then(renderState);
}

function renderCrashCountdown() {
  sosCard.classList.add("dispatched");
  sosStatus.className = "sos-status active";
  sosStatus.textContent = `VERIFYING (${crashCountdownSec}s)`;
  sosBody.innerHTML = `
    <div class="sos-summary" style="margin-bottom:8px;">
      <strong>CRASH DETECTED (7.4G + Sudden Stop)</strong><br/>
      Dialing <strong>112</strong> with GPS &amp; 5-min summary in <strong>${crashCountdownSec}s</strong>...
    </div>
    <div style="display:flex; gap:8px;">
      <button class="btn btn-secondary" id="btn-cancel-112" style="flex:1; background:#16a34a;">I AM SAFE — CANCEL 112</button>
      <button class="btn btn-danger" id="btn-now-112">Dispatch 112 Now</button>
    </div>
  `;
  document.getElementById("btn-cancel-112").addEventListener("click", cancelCrashCountdown);
  document.getElementById("btn-now-112").addEventListener("click", dispatchCollisionNow);
}

document.getElementById("btn-collision").addEventListener("click", () => {
  if (crashCountdownTimer) return;
  crashCountdownSec = 15;
  renderCrashCountdown();
  crashCountdownTimer = setInterval(() => {
    crashCountdownSec -= 1;
    if (crashCountdownSec <= 0) {
      dispatchCollisionNow();
    } else {
      renderCrashCountdown();
    }
  }, 1000);
});

document.getElementById("btn-reset").addEventListener("click", async () => {
  if (crashCountdownTimer) {
    clearInterval(crashCountdownTimer);
    crashCountdownTimer = null;
  }
  const s = await postJson("/api/reset", {});
  renderState(s);
});

document.querySelectorAll("[data-sample]").forEach((btn) => {
  btn.addEventListener("click", async () => {
    const s = await postJson("/api/vision/scan", { sample_name: btn.dataset.sample });
    renderState(s);
  });
});

document.getElementById("upload-road").addEventListener("change", (ev) => {
  const file = ev.target.files[0];
  if (!file) return;
  const reader = new FileReader();
  reader.onload = async () => {
    const s = await postJson("/api/vision/scan", { image_b64: reader.result });
    renderState(s);
  };
  reader.readAsDataURL(file);
});

// Live 1-second telemetry heartbeat
setInterval(() => tickNow(1.0), 1500);
fetch("/api/state").then((r) => r.json()).then(renderState);
