import html
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import threading
import urllib.parse
import uuid
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from main import check_ffmpeg, create_short, download_video


def detect_default_output_dir() -> str:
    """Use Android Downloads folder on Termux when writable, else ./output."""
    android_downloads = "/sdcard/Download/yt-shorts"
    if os.path.isdir("/sdcard/Download") and os.access("/sdcard/Download", os.W_OK):
        os.makedirs(android_downloads, exist_ok=True)
        return android_downloads
    local_output = os.path.abspath("output")
    os.makedirs(local_output, exist_ok=True)
    return local_output


OUTPUT_DIR = detect_default_output_dir()
JOBS = {}
JOBS_LOCK = threading.Lock()


def sanitize_filename(name: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9._-]+", "_", (name or "short").strip())
    cleaned = cleaned.strip("._") or "short"
    if not cleaned.lower().endswith(".mp4"):
        cleaned += ".mp4"
    return cleaned


def validate_youtube_url(url: str) -> bool:
    parsed = urllib.parse.urlparse(url.strip())
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


def run_clip_job(job_id: str, url: str, start: str, end: str, duration: str, filename: str):
    def update(status: str, message: str, output_file: str = "", error: str = ""):
        with JOBS_LOCK:
            JOBS[job_id].update({
                "status": status,
                "message": message,
                "output_file": output_file,
                "error": error,
            })

    try:
        check_ffmpeg()
        update("running", "Downloading YouTube video...")
        out_name = sanitize_filename(filename)
        out_path = os.path.join(OUTPUT_DIR, out_name)

        with tempfile.TemporaryDirectory() as temp_dir:
            source_path = download_video(url, temp_dir)
            update("running", "Converting to 9:16 vertical Short (1080x1920)...")
            create_short(
                input_path=source_path,
                start=start or "00:00:00",
                end=end or None,
                duration=duration or None,
                output_path=out_path,
            )

        update("done", "Ready to download or share!", output_file=out_name)
    except Exception as exc:
        update("error", "Failed to create Short.", error=str(exc))


MOBILE_HTML = r"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
  <meta name="theme-color" content="#0f172a" />
  <meta name="mobile-web-app-capable" content="yes" />
  <meta name="apple-mobile-web-app-capable" content="yes" />
  <title>YT Shorts Clipper — Android App</title>
  <link rel="manifest" href="/manifest.json" />
  <style>
    :root {
      --bg: #090d16;
      --card: #121a2b;
      --border: rgba(148, 163, 184, 0.16);
      --text: #f8fafc;
      --muted: #94a3b8;
      --accent: #ef4444;
      --accent-2: #f97316;
      --ok: #22c55e;
    }
    * { box-sizing: border-box; -webkit-tap-highlight-color: transparent; }
    body {
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: radial-gradient(circle at top, #1b1024 0%, var(--bg) 55%);
      color: var(--text);
      min-height: 100dvh;
      padding: 16px 14px calc(24px + env(safe-area-inset-bottom));
    }
    .wrap { max-width: 480px; margin: 0 auto; display: flex; flex-direction: column; gap: 14px; }
    .header { display: flex; align-items: center; justify-content: space-between; padding: 6px 2px; }
    .brand { display: flex; align-items: center; gap: 10px; }
    .logo {
      width: 40px; height: 40px; border-radius: 12px;
      background: linear-gradient(135deg, var(--accent), var(--accent-2));
      display: grid; place-items: center; font-weight: 800; font-size: 18px;
      box-shadow: 0 8px 24px rgba(239, 68, 68, 0.35);
    }
    h1 { margin: 0; font-size: 18px; line-height: 1.2; }
    .sub { margin: 2px 0 0; font-size: 12px; color: var(--muted); }
    .pill {
      font-size: 11px; font-weight: 700; padding: 6px 10px; border-radius: 999px;
      background: rgba(34, 197, 94, 0.12); color: #4ade80; border: 1px solid rgba(34, 197, 94, 0.25);
    }
    .card {
      background: var(--card); border: 1px solid var(--border);
      border-radius: 20px; padding: 16px; display: flex; flex-direction: column; gap: 12px;
      box-shadow: 0 14px 35px rgba(0, 0, 0, 0.28);
    }
    label { font-size: 12px; font-weight: 700; color: #cbd5e1; display: block; margin-bottom: 6px; }
    .row { display: flex; gap: 8px; }
    input, button { font-family: inherit; touch-action: manipulation; }
    input[type="text"], input[type="url"], input[type="number"] {
      width: 100%; padding: 13px 14px; border-radius: 14px; border: 1px solid var(--border);
      background: #0b1220; color: var(--text); font-size: 16px; outline: none;
    }
    input:focus { border-color: var(--accent); }
    .btn {
      border: 0; border-radius: 14px; padding: 14px 16px; font-size: 15px; font-weight: 700;
      cursor: pointer; display: inline-flex; align-items: center; justify-content: center; gap: 8px;
      transition: transform 0.1s ease, opacity 0.2s ease;
    }
    .btn:active { transform: scale(0.98); }
    .btn-primary {
      width: 100%; color: #fff;
      background: linear-gradient(135deg, var(--accent), var(--accent-2));
      box-shadow: 0 10px 24px rgba(239, 68, 68, 0.3);
    }
    .btn-primary:disabled { opacity: 0.55; cursor: not-allowed; }
    .btn-ghost {
      background: rgba(255, 255, 255, 0.06); color: var(--text);
      border: 1px solid var(--border); padding: 12px 14px; font-size: 13px; white-space: nowrap;
    }
    .chips { display: flex; gap: 8px; flex-wrap: wrap; }
    .chip {
      flex: 1 1 20%; min-width: 68px; padding: 10px 8px; border-radius: 12px;
      border: 1px solid var(--border); background: #0b1220; color: #e2e8f0;
      font-size: 13px; font-weight: 700; text-align: center; cursor: pointer;
    }
    .chip.active { background: rgba(239, 68, 68, 0.16); border-color: var(--accent); color: #fca5a5; }
    .tabs { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; background: #0b1220; padding: 4px; border-radius: 14px; }
    .tab { padding: 10px; border-radius: 10px; border: 0; background: transparent; color: var(--muted); font-weight: 700; font-size: 13px; cursor: pointer; }
    .tab.active { background: #1e293b; color: #fff; }
    .status {
      padding: 14px; border-radius: 16px; border: 1px solid var(--border);
      background: rgba(15, 23, 42, 0.9); font-size: 14px; display: none; flex-direction: column; gap: 10px;
    }
    .status.show { display: flex; }
    .status.ok { border-color: rgba(34, 197, 94, 0.4); }
    .status.err { border-color: rgba(239, 68, 68, 0.45); color: #fca5a5; }
    .dl-btn {
      text-decoration: none; text-align: center; padding: 13px; border-radius: 12px;
      background: var(--ok); color: #052e16; font-weight: 800; font-size: 15px;
    }
    .list-item {
      display: flex; align-items: center; justify-content: space-between; gap: 10px;
      padding: 12px; border-radius: 14px; background: #0b1220; border: 1px solid var(--border);
    }
    .list-name { font-size: 13px; font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .list-dl {
      text-decoration: none; padding: 8px 12px; border-radius: 10px; font-size: 12px; font-weight: 700;
      background: rgba(59, 130, 246, 0.16); color: #93c5fd; flex-shrink: 0;
    }
    .hint { font-size: 11px; color: var(--muted); line-height: 1.45; }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="header">
      <div class="brand">
        <div class="logo">▶</div>
        <div>
          <h1>YT Shorts Clipper</h1>
          <p class="sub">1080×1920 Vertical Shorts Maker</p>
        </div>
      </div>
      <span class="pill" id="envBadge">Android Ready</span>
    </div>

    <form class="card" id="clipForm">
      <div>
        <label for="url">1. Paste YouTube Video Link</label>
        <div class="row">
          <input id="url" type="url" placeholder="https://youtube.com/watch?v=..." required />
          <button type="button" class="btn btn-ghost" id="pasteBtn">Paste</button>
        </div>
      </div>

      <div class="tabs">
        <button type="button" class="tab active" data-mode="duration">By Duration</button>
        <button type="button" class="tab" data-mode="end">By End Time</button>
      </div>

      <div class="row">
        <div style="flex:1">
          <label for="start">Start Time</label>
          <input id="start" type="text" value="00:00:00" placeholder="00:00:15" />
        </div>
        <div style="flex:1" id="durationWrap">
          <label for="duration">Length (sec)</label>
          <input id="duration" type="text" value="30" placeholder="30" />
        </div>
        <div style="flex:1; display:none" id="endWrap">
          <label for="end">End Time</label>
          <input id="end" type="text" placeholder="00:00:45" />
        </div>
      </div>

      <div id="presetBox">
        <label>Quick Short Length</label>
        <div class="chips">
          <button type="button" class="chip" data-sec="15">15s</button>
          <button type="button" class="chip active" data-sec="30">30s</button>
          <button type="button" class="chip" data-sec="45">45s</button>
          <button type="button" class="chip" data-sec="59">59s</button>
        </div>
      </div>

      <div>
        <label for="filename">Output File Name</label>
        <input id="filename" type="text" value="my_short.mp4" placeholder="my_short.mp4" />
      </div>

      <button type="submit" class="btn btn-primary" id="submitBtn">Create 9:16 Short</button>
      <p class="hint">Saved locally to: <strong id="outDirText">__OUTPUT_DIR__</strong></p>
    </form>

    <div class="status" id="statusBox">
      <div id="statusMsg">Working...</div>
      <a id="downloadLink" class="dl-btn" style="display:none" href="#">Download MP4 Short</a>
    </div>

    <div class="card">
      <div class="row" style="align-items:center; justify-content:space-between;">
        <label style="margin:0">Recent Shorts</label>
        <button type="button" class="btn btn-ghost" style="padding:6px 10px; font-size:12px" id="refreshBtn">Refresh</button>
      </div>
      <div id="filesList" style="display:flex; flex-direction:column; gap:8px;">
        <span class="hint">No clips created yet.</span>
      </div>
    </div>
  </div>

  <script>
    const urlInput = document.getElementById("url");
    const startInput = document.getElementById("start");
    const durationInput = document.getElementById("duration");
    const endInput = document.getElementById("end");
    const filenameInput = document.getElementById("filename");
    const durationWrap = document.getElementById("durationWrap");
    const endWrap = document.getElementById("endWrap");
    const presetBox = document.getElementById("presetBox");
    const statusBox = document.getElementById("statusBox");
    const statusMsg = document.getElementById("statusMsg");
    const downloadLink = document.getElementById("downloadLink");
    const submitBtn = document.getElementById("submitBtn");
    const filesList = document.getElementById("filesList");
    let mode = "duration";

    document.querySelectorAll(".tab").forEach((tab) => {
      tab.addEventListener("click", () => {
        document.querySelectorAll(".tab").forEach((t) => t.classList.remove("active"));
        tab.classList.add("active");
        mode = tab.dataset.mode;
        durationWrap.style.display = mode === "duration" ? "block" : "none";
        presetBox.style.display = mode === "duration" ? "block" : "none";
        endWrap.style.display = mode === "end" ? "block" : "none";
      });
    });

    document.querySelectorAll(".chip").forEach((chip) => {
      chip.addEventListener("click", () => {
        document.querySelectorAll(".chip").forEach((c) => c.classList.remove("active"));
        chip.classList.add("active");
        durationInput.value = chip.dataset.sec;
      });
    });

    document.getElementById("pasteBtn").addEventListener("click", async () => {
      try {
        const text = await navigator.clipboard.readText();
        if (text) urlInput.value = text.trim();
      } catch {
        urlInput.focus();
      }
    });

    async function loadFiles() {
      try {
        const res = await fetch("/api/files");
        const data = await res.json();
        if (!data.files || data.files.length === 0) {
          filesList.innerHTML = '<span class="hint">No clips created yet.</span>';
          return;
        }
        filesList.innerHTML = "";
        data.files.forEach((f) => {
          const row = document.createElement("div");
          row.className = "list-item";
          const name = document.createElement("span");
          name.className = "list-name";
          name.textContent = `${f.name} (${f.size_mb} MB)`;
          const a = document.createElement("a");
          a.className = "list-dl";
          a.href = `/download/${encodeURIComponent(f.name)}`;
          a.textContent = "Save";
          row.append(name, a);
          filesList.append(row);
        });
      } catch {}
    }

    async function pollJob(jobId) {
      const res = await fetch(`/api/status/${jobId}`);
      const job = await res.json();
      statusBox.classList.add("show");
      if (job.status === "done") {
        statusBox.classList.remove("err");
        statusBox.classList.add("ok");
        statusMsg.textContent = "✅ " + job.message;
        downloadLink.href = `/download/${encodeURIComponent(job.output_file)}`;
        downloadLink.style.display = "block";
        submitBtn.disabled = false;
        submitBtn.textContent = "Create 9:16 Short";
        loadFiles();
        return;
      }
      if (job.status === "error") {
        statusBox.classList.remove("ok");
        statusBox.classList.add("err");
        statusMsg.textContent = "❌ " + (job.error || job.message);
        submitBtn.disabled = false;
        submitBtn.textContent = "Create 9:16 Short";
        return;
      }
      statusMsg.textContent = "⏳ " + job.message;
      setTimeout(() => pollJob(jobId), 1200);
    }

    document.getElementById("clipForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      submitBtn.disabled = true;
      submitBtn.textContent = "Processing...";
      statusBox.className = "status show";
      statusMsg.textContent = "⏳ Starting clip job...";
      downloadLink.style.display = "none";

      try {
        const res = await fetch("/api/clip", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            url: urlInput.value.trim(),
            start: startInput.value.trim(),
            duration: mode === "duration" ? durationInput.value.trim() : "",
            end: mode === "end" ? endInput.value.trim() : "",
            filename: filenameInput.value.trim(),
          }),
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || "Request failed");
        pollJob(data.job_id);
      } catch (err) {
        statusBox.classList.add("err");
        statusMsg.textContent = "❌ " + err.message;
        submitBtn.disabled = false;
        submitBtn.textContent = "Create 9:16 Short";
      }
    });

    document.getElementById("refreshBtn").addEventListener("click", loadFiles);
    loadFiles();
  </script>
</body>
</html>
"""


class MobileClipperHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def _send_json(self, payload, status=HTTPStatus.OK):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path == "/":
            page = MOBILE_HTML.replace("__OUTPUT_DIR__", html.escape(OUTPUT_DIR)).encode("utf-8")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(page)))
            self.end_headers()
            self.wfile.write(page)
            return

        if path == "/manifest.json":
            manifest = {
                "name": "YT Shorts Clipper",
                "short_name": "ShortsClip",
                "start_url": "/",
                "display": "standalone",
                "background_color": "#090d16",
                "theme_color": "#0f172a",
            }
            self._send_json(manifest)
            return

        if path == "/api/files":
            items = []
            if os.path.isdir(OUTPUT_DIR):
                for name in sorted(os.listdir(OUTPUT_DIR), reverse=True):
                    full = os.path.join(OUTPUT_DIR, name)
                    if os.path.isfile(full) and name.lower().endswith(".mp4"):
                        items.append({
                            "name": name,
                            "size_mb": round(os.path.getsize(full) / (1024 * 1024), 2),
                        })
            self._send_json({"files": items[:15], "output_dir": OUTPUT_DIR})
            return

        if path.startswith("/api/status/"):
            job_id = path.split("/api/status/", 1)[1]
            with JOBS_LOCK:
                job = JOBS.get(job_id)
            if not job:
                self._send_json({"error": "Job not found"}, HTTPStatus.NOT_FOUND)
                return
            self._send_json(job)
            return

        if path.startswith("/download/"):
            raw_name = urllib.parse.unquote(path.split("/download/", 1)[1])
            safe_name = os.path.basename(raw_name)
            file_path = os.path.join(OUTPUT_DIR, safe_name)
            if not os.path.isfile(file_path):
                self._send_json({"error": "File not found"}, HTTPStatus.NOT_FOUND)
                return
            size = os.path.getsize(file_path)
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "video/mp4")
            self.send_header("Content-Disposition", f'attachment; filename="{safe_name}"')
            self.send_header("Content-Length", str(size))
            self.end_headers()
            with open(file_path, "rb") as f:
                while chunk := f.read(65536):
                    self.wfile.write(chunk)
            return

        self._send_json({"error": "Not found"}, HTTPStatus.NOT_FOUND)

    def do_POST(self):
        if self.path != "/api/clip":
            self._send_json({"error": "Not found"}, HTTPStatus.NOT_FOUND)
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length)
            data = json.loads(raw.decode("utf-8"))
        except Exception:
            self._send_json({"error": "Invalid JSON payload"}, HTTPStatus.BAD_REQUEST)
            return

        url = str(data.get("url", "")).strip()
        start = str(data.get("start", "00:00:00")).strip() or "00:00:00"
        end = str(data.get("end", "")).strip()
        duration = str(data.get("duration", "")).strip()
        filename = str(data.get("filename", "short.mp4")).strip()

        if not validate_youtube_url(url):
            self._send_json({"error": "Please enter a valid http/https YouTube URL."}, HTTPStatus.BAD_REQUEST)
            return

        job_id = uuid.uuid4().hex[:10]
        with JOBS_LOCK:
            JOBS[job_id] = {"status": "queued", "message": "Queued...", "output_file": "", "error": ""}

        worker = threading.Thread(
            target=run_clip_job,
            args=(job_id, url, start, end, duration, filename),
            daemon=True,
        )
        worker.start()
        self._send_json({"job_id": job_id}, HTTPStatus.ACCEPTED)


def get_lan_ip() -> str:
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.connect(("8.8.8.8", 80))
        ip = sock.getsockname()[0]
        sock.close()
        return ip
    except Exception:
        return "127.0.0.1"


def main():
    host = os.environ.get("YT_SHORTS_HOST", "0.0.0.0")
    port = int(os.environ.get("YT_SHORTS_PORT", "8080"))
    server = ThreadingHTTPServer((host, port), MobileClipperHandler)
    local_url = f"http://127.0.0.1:{port}"
    lan_url = f"http://{get_lan_ip()}:{port}"

    print("=" * 52)
    print("  YT Shorts Clipper — Android & Mobile Web App")
    print("=" * 52)
    print(f"  Local Phone / Termux : {local_url}")
    print(f"  Same Wi-Fi Phone URL : {lan_url}")
    print(f"  Output Folder        : {OUTPUT_DIR}")
    print("  Press Ctrl+C to stop.")
    print("=" * 52)

    if os.environ.get("PREFIX", "").startswith("/data/data/com.termux"):
        subprocess.Popen(["termux-open-url", local_url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    elif os.environ.get("YT_SHORTS_NO_BROWSER") != "1":
        threading.Timer(0.6, lambda: webbrowser.open(local_url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped YT Shorts Clipper app.")
        server.server_close()


if __name__ == "__main__":
    main()
