const $ = id => document.getElementById(id);
const player = new Audio();
let history, usage, trust, recorder, trustPoints, approaches;

player.onplay = () => $("portrait").classList.add("speaking");
player.onpause = player.onended = () => $("portrait").classList.remove("speaking");

// Optional expression photos. If one is missing, demo.jpg is used.
$("face").onerror = e => {
  if (!e.target.src.endsWith("demo.jpg")) e.target.src = "/static/demo.jpg";
};

function showTrust(value) {
  trust = value;
  trustPoints.push(value);
  $("fill").style.width = value * 10 + "%";
  $("fill").style.background = value <= 3 ? "#e5383b" : value <= 6 ? "#f08c00" : "#2f9e5b";
  const [mood, file] = value <= 3 ? ["Feeling anxious", "worried"]
    : value <= 6 ? ["A little unsure", "demo"] : ["Feeling safe", "relaxed"];
  $("mood").textContent = `${mood} (${value} out of 10)`;
  $("face").src = `/static/${file}.jpg`;
}

function addMessage(kind, text, tag) {
  const div = document.createElement("div");
  div.className = "msg " + kind;
  div.textContent = text;
  if (tag) div.appendChild(Object.assign(document.createElement("small"), { textContent: tag }));
  $("chat").appendChild(div);
  $("chat").scrollTop = $("chat").scrollHeight;
}

function say(text, audio) {
  $("line").textContent = text;
  if (!audio) return;
  player.src = "data:audio/wav;base64," + audio;
  player.play().catch(() => {});
}

function setBusy(busy, message = "") {
  ["startBtn", "talkBtn", "endBtn"].forEach(id => $(id).disabled = busy);
  $("status").textContent = message;
}

function setMode(active) {
  $("talkBtn").hidden = $("endBtn").hidden = !active;
  $("startBtn").hidden = active;
  $("startBtn").textContent = "Start a new session";
}

async function api(path, options) {
  const res = await fetch(path, { method: "POST", ...options });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.message || "Something went wrong. Please try again.");
  return data;
}

const addUsage = u => Object.keys(usage).forEach(k => usage[k] += u[k] || 0);

$("startBtn").onclick = async () => {
  history = []; trustPoints = []; approaches = [];
  usage = { stt_seconds: 0, tts_characters: 0, prompt_tokens: 0, completion_tokens: 0 };
  $("chat").textContent = "";
  $("report").hidden = true;
  setBusy(true, "Margaret is getting ready…");
  try {
    const data = await api("/api/start");
    addUsage(data.usage);
    showTrust(data.trust);
    history.push({ role: "margaret", text: data.margaret_reply });
    addMessage("margaret", data.margaret_reply);
    say(data.margaret_reply, data.audio_base64);
    setMode(true);
    setBusy(false, "Press Speak and talk to Margaret.");
  } catch (err) {
    setBusy(false, err.message);
  }
};

async function record() {
  const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
  const media = new MediaRecorder(stream);
  const context = new AudioContext();
  const analyser = context.createAnalyser();
  context.createMediaStreamSource(stream).connect(analyser);
  const samples = new Float32Array(analyser.fftSize);
  const chunks = [], levels = [], started = Date.now();
  const pen = $("wave").getContext("2d");
  let lastVoice = 0;

  const stop = () => { if (media.state !== "inactive") media.stop(); };
  const timer = setInterval(() => {
    analyser.getFloatTimeDomainData(samples);
    const level = Math.sqrt(samples.reduce((sum, s) => sum + s * s, 0) / samples.length);
    const now = Date.now();
    if (level > 0.02) lastVoice = now;

    levels.push(level);
    if (levels.length > 100) levels.shift();
    pen.clearRect(0, 0, 600, 70);
    pen.fillStyle = "#e5383b";
    levels.forEach((l, i) => {
      const h = Math.max(2, Math.min(70, l * 500));
      pen.fillRect(i * 6, 35 - h / 2, 3, h);
    });
    $("timer").textContent = "0:" + String(Math.floor((now - started) / 1000)).padStart(2, "0");

    if ((lastVoice && now - lastVoice > 2000) || (!lastVoice && now - started > 10000)
        || now - started > 28000) stop();
  }, 50);

  const done = new Promise(resolve => {
    media.ondataavailable = e => chunks.push(e.data);
    media.onstop = () => {
      clearInterval(timer);
      pen.clearRect(0, 0, 600, 70);
      $("timer").textContent = "";
      stream.getTracks().forEach(t => t.stop());
      context.close();
      resolve(new Blob(chunks, { type: media.mimeType }));
    };
  });
  media.start();
  return { stop, done };
}

// Gnani needs 16 kHz mono 16-bit WAV
async function toWav(blob) {
  const context = new AudioContext();
  const audio = await context.decodeAudioData(await blob.arrayBuffer());
  context.close();
  const offline = new OfflineAudioContext(1, Math.ceil(audio.duration * 16000), 16000);
  const source = offline.createBufferSource();
  source.buffer = audio;
  source.connect(offline.destination);
  source.start();
  const data = (await offline.startRendering()).getChannelData(0);
  const view = new DataView(new ArrayBuffer(44 + data.length * 2));
  const text = (at, s) => [...s].forEach((c, i) => view.setUint8(at + i, c.charCodeAt(0)));
  text(0, "RIFF"); view.setUint32(4, 36 + data.length * 2, true);
  text(8, "WAVEfmt "); view.setUint32(16, 16, true);
  view.setUint16(20, 1, true); view.setUint16(22, 1, true);
  view.setUint32(24, 16000, true); view.setUint32(28, 32000, true);
  view.setUint16(32, 2, true); view.setUint16(34, 16, true);
  text(36, "data"); view.setUint32(40, data.length * 2, true);
  data.forEach((s, i) => view.setInt16(44 + i * 2, Math.max(-1, Math.min(1, s)) * 0x7fff, true));
  return new Blob([view], { type: "audio/wav" });
}

$("talkBtn").onclick = async () => {
  if (recorder) return recorder.stop();
  player.pause();
  try {
    recorder = await record();
  } catch {
    $("status").textContent = "Microphone is blocked. Allow it in the address bar.";
    return;
  }
  $("talkBtn").textContent = "Stop";
  $("talkBtn").classList.add("recording");
  $("endBtn").disabled = true;
  $("status").textContent = "Listening…";
  const blob = await recorder.done;
  recorder = null;
  $("talkBtn").textContent = "Speak";
  $("talkBtn").classList.remove("recording");
  await sendTurn(blob);
};

async function sendTurn(blob) {
  setBusy(true, "Margaret is thinking…");
  try {
    const form = new FormData();
    form.append("audio", await toWav(blob), "speech.wav");
    form.append("history", JSON.stringify(history));
    form.append("trust", trust);
    const data = await api("/api/turn", { body: form });
    addUsage(data.usage);
    if (data.retry) return setBusy(false, "I didn’t hear anything. Please try again.");
    say(data.margaret_reply, data.audio_base64);

    if (data.distress_flag) {
      addMessage("student", data.transcript);
      addMessage("pause", data.margaret_reply, "Role play paused");
      setMode(false);
      $("mood").textContent = "Role play paused";
      return setBusy(false);
    }
    history.push({ role: "student", text: data.transcript },
                 { role: "margaret", text: data.margaret_reply });
    approaches.push(data.student_approach);
    addMessage("student", data.transcript, "You sounded " + data.student_approach);
    addMessage("margaret", data.margaret_reply);
    showTrust(data.trust);
    setBusy(false);
  } catch (err) {
    setBusy(false, err.message);
  }
}

$("endBtn").onclick = async () => {
  player.pause();
  setBusy(true, "Writing your feedback…");
  try {
    const data = await api("/api/feedback", {
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ history, usage })
    });
    showReport(data);
    setMode(false);
    setBusy(false);
  } catch (err) {
    setBusy(false, err.message);
  }
};

// Server text is escaped before it goes into the page
const safe = s => String(s).replace(/[&<>"]/g, c => `&#${c.charCodeAt(0)};`);

function showReport({ feedback, overall_tip, usage: u, cost }) {
  const patient = approaches.filter(a => a === "patient").length;
  const step = 580 / Math.max(1, trustPoints.length - 1);
  const points = trustPoints.map((t, i) => `${10 + i * step},${110 - t * 10}`).join(" ");
  const stat = (value, label) => `<div class="card"><b class="big">${value}</b>${label}</div>`;

  $("report").innerHTML = `
    <h2>Your session</h2>
    <div class="grid">
      ${stat(`${patient} of ${approaches.length}`, "replies sounded patient")}
      ${stat(`${trustPoints[0]} → ${trust}`, "Margaret’s trust, out of 10")}
      ${stat(`₹${cost.total_inr.toFixed(2)}`, "estimated session cost")}
    </div>
    <div class="card"><h3>How her trust changed</h3>
      <svg viewBox="0 0 600 120" preserveAspectRatio="none">
        <polyline points="${points}" fill="none" stroke="#e5383b" stroke-width="3"/>
      </svg></div>
    <div class="grid">${Object.entries(feedback).map(([area, item]) => `
      <div class="card"><h3>${safe(area)}</h3>${safe(item.comment)}
        <blockquote>“${safe(item.quote)}”</blockquote>
        <small>${item.quote_matched ? "Your words" : "Example line from your session"}</small>
      </div>`).join("")}
    </div>
    <div class="card tip">Try next time: ${safe(overall_tip)}</div>
    <p><small>${u.stt_seconds.toFixed(1)} s heard, ${u.tts_characters} characters spoken,
      ${u.prompt_tokens + u.completion_tokens} AI tokens. ${safe(cost.note)}.</small></p>`;
  $("report").hidden = false;
  $("report").scrollIntoView({ behavior: "smooth" });
}