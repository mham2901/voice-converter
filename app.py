#!/usr/bin/env python3
"""
Voice Conversion Web App
Upload two audio files, get a voice-converted output.
Uses FreeVC — no text needed, preserves exact pronunciation.
"""

import os
import sys
import uuid
import time
import shutil

# Force CPU ONLY (Prevents crashes on older GPUs like MX110)
os.environ["CUDA_VISIBLE_DEVICES"] = ""

from flask import Flask, request, jsonify, send_file, render_template_string
from pathlib import Path

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 100 * 1024 * 1024  # 100MB max upload

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads")
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "outputs")
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Global model (loaded once)
_tts_model = None


def get_model():
    """Lazy-load FreeVC model (only once)."""
    global _tts_model
    if _tts_model is None:
        print("[Server] Loading FreeVC model (first time only)...")
        from TTS.api import TTS
        _tts_model = TTS("voice_conversion_models/multilingual/vctk/freevc24", gpu=False)
        print("[Server] FreeVC model loaded ✓")
    return _tts_model


def convert_to_wav(input_path):
    """Convert any audio to WAV 16kHz mono."""
    output_path = str(Path(input_path).with_suffix("")) + "_16k.wav"
    try:
        import subprocess
        subprocess.run(
            ["ffmpeg", "-y", "-i", input_path,
             "-ar", "16000", "-ac", "1", "-sample_fmt", "s16",
             output_path],
            capture_output=True, check=True,
        )
    except (FileNotFoundError, Exception):
        from pydub import AudioSegment
        audio = AudioSegment.from_file(input_path)
        audio = audio.set_frame_rate(16000).set_channels(1).set_sample_width(2)
        audio.export(output_path, format="wav")
    return output_path


HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Voice Converter — Tunisian Dialect</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap" rel="stylesheet">
    <style>
        *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

        :root {
            --bg-primary: #0a0a0f;
            --bg-card: rgba(255, 255, 255, 0.03);
            --bg-card-hover: rgba(255, 255, 255, 0.06);
            --border: rgba(255, 255, 255, 0.08);
            --border-active: rgba(139, 92, 246, 0.5);
            --text-primary: #f0f0f5;
            --text-secondary: #8888a0;
            --text-muted: #555568;
            --accent-1: #8b5cf6;
            --accent-2: #06b6d4;
            --accent-gradient: linear-gradient(135deg, #8b5cf6, #06b6d4);
            --success: #10b981;
            --error: #ef4444;
            --glow: 0 0 40px rgba(139, 92, 246, 0.15);
        }

        body {
            font-family: 'Inter', -apple-system, sans-serif;
            background: var(--bg-primary);
            color: var(--text-primary);
            min-height: 100vh;
            overflow-x: hidden;
        }

        /* Animated gradient background */
        body::before {
            content: '';
            position: fixed;
            inset: 0;
            background:
                radial-gradient(ellipse 80% 50% at 20% 20%, rgba(139, 92, 246, 0.08), transparent),
                radial-gradient(ellipse 60% 40% at 80% 80%, rgba(6, 182, 212, 0.06), transparent),
                radial-gradient(ellipse 50% 50% at 50% 50%, rgba(139, 92, 246, 0.03), transparent);
            z-index: -1;
            animation: bgPulse 8s ease-in-out infinite alternate;
        }

        @keyframes bgPulse {
            0% { opacity: 0.6; }
            100% { opacity: 1; }
        }

        .container {
            max-width: 720px;
            margin: 0 auto;
            padding: 40px 24px 60px;
        }

        /* Header */
        .header {
            text-align: center;
            margin-bottom: 48px;
        }

        .header-icon {
            width: 64px;
            height: 64px;
            border-radius: 20px;
            background: var(--accent-gradient);
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-size: 28px;
            margin-bottom: 20px;
            box-shadow: var(--glow);
        }

        .header h1 {
            font-size: 2rem;
            font-weight: 800;
            letter-spacing: -0.03em;
            background: var(--accent-gradient);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
            margin-bottom: 8px;
        }

        .header p {
            color: var(--text-secondary);
            font-size: 0.95rem;
            line-height: 1.5;
        }

        /* Upload Cards */
        .upload-grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 16px;
            margin-bottom: 24px;
        }

        .upload-card {
            border: 1.5px dashed var(--border);
            border-radius: 16px;
            padding: 32px 20px;
            text-align: center;
            cursor: pointer;
            transition: all 0.3s ease;
            background: var(--bg-card);
            position: relative;
            overflow: hidden;
        }

        .upload-card:hover {
            border-color: var(--border-active);
            background: var(--bg-card-hover);
            transform: translateY(-2px);
            box-shadow: var(--glow);
        }

        .upload-card.has-file {
            border-color: var(--success);
            border-style: solid;
        }

        .upload-card.has-file .upload-icon {
            background: rgba(16, 185, 129, 0.15);
        }

        .upload-icon {
            width: 48px;
            height: 48px;
            border-radius: 14px;
            background: rgba(139, 92, 246, 0.1);
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-size: 22px;
            margin-bottom: 14px;
            transition: all 0.3s;
        }

        .upload-card:nth-child(2) .upload-icon {
            background: rgba(6, 182, 212, 0.1);
        }

        .upload-label {
            font-weight: 600;
            font-size: 0.9rem;
            margin-bottom: 4px;
            color: var(--text-primary);
        }

        .upload-desc {
            font-size: 0.78rem;
            color: var(--text-muted);
            line-height: 1.4;
        }

        .upload-filename {
            font-size: 0.78rem;
            color: var(--success);
            margin-top: 8px;
            font-weight: 500;
            word-break: break-all;
        }

        .upload-card input[type="file"] {
            display: none;
        }

        /* Audio preview */
        .audio-preview {
            margin-top: 12px;
        }

        .audio-preview audio {
            width: 100%;
            height: 36px;
            border-radius: 8px;
        }

        /* Convert Button */
        .convert-btn {
            width: 100%;
            padding: 16px;
            border: none;
            border-radius: 14px;
            background: var(--accent-gradient);
            color: white;
            font-family: 'Inter', sans-serif;
            font-size: 1rem;
            font-weight: 700;
            letter-spacing: 0.02em;
            cursor: pointer;
            transition: all 0.3s;
            position: relative;
            overflow: hidden;
        }

        .convert-btn:hover:not(:disabled) {
            transform: translateY(-2px);
            box-shadow: 0 8px 30px rgba(139, 92, 246, 0.35);
        }

        .convert-btn:disabled {
            opacity: 0.4;
            cursor: not-allowed;
            transform: none;
        }

        .convert-btn.loading {
            pointer-events: none;
        }

        /* Progress */
        .progress-section {
            display: none;
            margin-top: 24px;
        }

        .progress-section.visible {
            display: block;
            animation: fadeIn 0.3s ease;
        }

        .progress-bar-outer {
            width: 100%;
            height: 6px;
            border-radius: 3px;
            background: rgba(255, 255, 255, 0.06);
            overflow: hidden;
            margin-bottom: 12px;
        }

        .progress-bar-inner {
            height: 100%;
            border-radius: 3px;
            background: var(--accent-gradient);
            width: 0%;
            transition: width 0.5s ease;
        }

        .progress-bar-inner.indeterminate {
            width: 30%;
            animation: indeterminate 1.5s ease-in-out infinite;
        }

        @keyframes indeterminate {
            0% { transform: translateX(-100%); }
            100% { transform: translateX(400%); }
        }

        .progress-text {
            text-align: center;
            font-size: 0.85rem;
            color: var(--text-secondary);
        }

        /* Result */
        .result-section {
            display: none;
            margin-top: 32px;
        }

        .result-section.visible {
            display: block;
            animation: fadeIn 0.4s ease;
        }

        .result-card {
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-radius: 16px;
            padding: 28px;
            text-align: center;
        }

        .result-card.success {
            border-color: rgba(16, 185, 129, 0.3);
        }

        .result-card.error {
            border-color: rgba(239, 68, 68, 0.3);
        }

        .result-icon {
            font-size: 40px;
            margin-bottom: 12px;
        }

        .result-title {
            font-size: 1.1rem;
            font-weight: 700;
            margin-bottom: 6px;
        }

        .result-subtitle {
            font-size: 0.85rem;
            color: var(--text-secondary);
            margin-bottom: 20px;
        }

        .result-audio {
            margin: 16px 0 20px;
        }

        .result-audio audio {
            width: 100%;
            height: 44px;
            border-radius: 10px;
        }

        .download-btn {
            display: inline-flex;
            align-items: center;
            gap: 8px;
            padding: 12px 28px;
            border-radius: 10px;
            background: rgba(16, 185, 129, 0.12);
            color: var(--success);
            font-family: 'Inter', sans-serif;
            font-size: 0.9rem;
            font-weight: 600;
            text-decoration: none;
            border: 1px solid rgba(16, 185, 129, 0.2);
            transition: all 0.3s;
        }

        .download-btn:hover {
            background: rgba(16, 185, 129, 0.2);
            transform: translateY(-1px);
        }

        .error-text {
            color: var(--error);
            font-size: 0.85rem;
        }

        /* Footer */
        .footer {
            text-align: center;
            margin-top: 48px;
            padding-top: 24px;
            border-top: 1px solid var(--border);
        }

        .footer p {
            font-size: 0.78rem;
            color: var(--text-muted);
            line-height: 1.6;
        }

        .footer .tech {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            padding: 4px 10px;
            border-radius: 6px;
            background: rgba(255, 255, 255, 0.03);
            font-size: 0.72rem;
            color: var(--text-secondary);
            margin-top: 8px;
        }

        @keyframes fadeIn {
            from { opacity: 0; transform: translateY(8px); }
            to { opacity: 1; transform: translateY(0); }
        }

        /* Responsive */
        @media (max-width: 520px) {
            .upload-grid { grid-template-columns: 1fr; }
            .header h1 { font-size: 1.5rem; }
            .container { padding: 24px 16px 40px; }
        }
    </style>
</head>
<body>
    <div class="container">
        <header class="header">
            <div class="header-icon">🎙️</div>
            <h1>Voice Converter</h1>
            <p>Upload a target voice and your recording.<br>
            Your speech stays the same — only the voice changes.</p>
        </header>

        <div class="upload-grid">
            <div class="upload-card" id="targetCard" onclick="document.getElementById('targetFile').click()">
                <div class="upload-icon">🎯</div>
                <div class="upload-label">Target Voice</div>
                <div class="upload-desc">The voice you want to<br>sound like</div>
                <div class="upload-filename" id="targetName"></div>
                <div class="audio-preview" id="targetPreview"></div>
                <input type="file" id="targetFile" accept="audio/*" onchange="handleFile(this, 'target')">
            </div>
            <div class="upload-card" id="sourceCard" onclick="document.getElementById('sourceFile').click()">
                <div class="upload-icon">🗣️</div>
                <div class="upload-label">Your Recording</div>
                <div class="upload-desc">Your voice in Tunisian<br>dialect</div>
                <div class="upload-filename" id="sourceName"></div>
                <div class="audio-preview" id="sourcePreview"></div>
                <input type="file" id="sourceFile" accept="audio/*" onchange="handleFile(this, 'source')">
            </div>
        </div>

        <button class="convert-btn" id="convertBtn" onclick="convert()" disabled>
            Convert Voice
        </button>

        <div class="progress-section" id="progressSection">
            <div class="progress-bar-outer">
                <div class="progress-bar-inner indeterminate" id="progressBar"></div>
            </div>
            <div class="progress-text" id="progressText">Processing — this may take a minute...</div>
        </div>

        <div class="result-section" id="resultSection"></div>

        <footer class="footer">
            <p>100% local — your audio never leaves this machine.</p>
            <div class="tech">⚡ Powered by FreeVC · CPU Inference</div>
        </footer>
    </div>

    <script>
        let files = { source: null, target: null };

        function handleFile(input, type) {
            const file = input.files[0];
            if (!file) return;

            files[type] = file;

            // Update card UI
            const card = document.getElementById(type + 'Card');
            const nameEl = document.getElementById(type + 'Name');
            const previewEl = document.getElementById(type + 'Preview');

            card.classList.add('has-file');
            nameEl.textContent = file.name;

            // Audio preview
            const url = URL.createObjectURL(file);
            previewEl.innerHTML = '<audio controls src="' + url + '"></audio>';

            updateButton();
        }

        function updateButton() {
            const btn = document.getElementById('convertBtn');
            btn.disabled = !(files.source && files.target);
        }

        async function convert() {
            const btn = document.getElementById('convertBtn');
            const progress = document.getElementById('progressSection');
            const result = document.getElementById('resultSection');

            btn.disabled = true;
            btn.textContent = 'Converting...';
            btn.classList.add('loading');
            progress.classList.add('visible');
            result.classList.remove('visible');

            const formData = new FormData();
            formData.append('source', files.source);
            formData.append('target', files.target);

            try {
                const resp = await fetch('/convert', { method: 'POST', body: formData });
                const data = await resp.json();

                progress.classList.remove('visible');

                if (data.success) {
                    result.innerHTML = `
                        <div class="result-card success">
                            <div class="result-icon">✅</div>
                            <div class="result-title">Conversion Complete!</div>
                            <div class="result-subtitle">Processed in ${data.duration}s</div>
                            <div class="result-audio">
                                <audio controls src="/download/${data.file}"></audio>
                            </div>
                            <a href="/download/${data.file}" download class="download-btn">
                                ⬇ Download WAV
                            </a>
                        </div>
                    `;
                } else {
                    result.innerHTML = `
                        <div class="result-card error">
                            <div class="result-icon">❌</div>
                            <div class="result-title">Conversion Failed</div>
                            <p class="error-text">${data.error}</p>
                        </div>
                    `;
                }

                result.classList.add('visible');
            } catch (err) {
                progress.classList.remove('visible');
                result.innerHTML = `
                    <div class="result-card error">
                        <div class="result-icon">❌</div>
                        <div class="result-title">Connection Error</div>
                        <p class="error-text">${err.message}</p>
                    </div>
                `;
                result.classList.add('visible');
            } finally {
                btn.disabled = false;
                btn.textContent = 'Convert Voice';
                btn.classList.remove('loading');
            }
        }
    </script>
</body>
</html>"""


@app.route("/")
def index():
    return render_template_string(HTML_PAGE)


@app.route("/convert", methods=["POST"])
def convert():
    start_time = time.time()

    source_file = request.files.get("source")
    target_file = request.files.get("target")

    if not source_file or not target_file:
        return jsonify({"success": False, "error": "Both audio files are required."})

    # Save uploads
    job_id = str(uuid.uuid4())[:8]
    source_path = os.path.join(UPLOAD_DIR, f"{job_id}_source_{source_file.filename}")
    target_path = os.path.join(UPLOAD_DIR, f"{job_id}_target_{target_file.filename}")
    source_file.save(source_path)
    target_file.save(target_path)

    try:
        # Convert to WAV if needed
        source_wav = convert_to_wav(source_path) if not source_path.endswith(".wav") else source_path
        target_wav = convert_to_wav(target_path) if not target_path.endswith(".wav") else target_path

        # Run voice conversion
        output_filename = f"{job_id}_converted.wav"
        output_path = os.path.join(OUTPUT_DIR, output_filename)

        model = get_model()
        model.voice_conversion_to_file(
            source_wav=source_wav,
            target_wav=target_wav,
            file_path=output_path,
        )

        elapsed = round(time.time() - start_time, 1)

        # Cleanup uploads
        for f in [source_path, target_path, source_wav, target_wav]:
            try:
                if os.path.exists(f):
                    os.remove(f)
            except OSError:
                pass

        return jsonify({
            "success": True,
            "file": output_filename,
            "duration": elapsed,
        })

    except Exception as e:
        return jsonify({"success": False, "error": str(e)})


@app.route("/download/<filename>")
def download(filename):
    filepath = os.path.join(OUTPUT_DIR, filename)
    if os.path.exists(filepath):
        return send_file(filepath, mimetype="audio/wav", as_attachment=False)
    return "File not found", 404


if __name__ == "__main__":
    print("\n" + "=" * 50)
    print("  Voice Converter — http://localhost:5000")
    print("=" * 50 + "\n")
    # Pre-load the model at startup
    get_model()
    app.run(host="0.0.0.0", port=5000, debug=False)
