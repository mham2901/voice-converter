# Voice Converter

A local, privacy-first voice conversion web app. Uses FreeVC (Coqui TTS) to convert your voice to sound like another speaker while **preserving your exact pronunciation and speech content** — no text transcription involved.

## Features

- 🎙️ **100% Local** — Your audio never leaves your machine
- 🌐 **Web Interface** — Simple drag-and-drop upload
- ⚡ **CPU Compatible** — Runs without a GPU
- 🔒 **Privacy-First** — No cloud APIs, no data collection

## Requirements

- Python 3.8+
- ffmpeg (for audio conversion)
- ~100MB disk space (FreeVC model downloads on first run)

## Installation

1. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

2. **Install ffmpeg** (if not already installed)

   ```bash
   # Ubuntu / Debian
   sudo apt-get install ffmpeg

   # macOS
   brew install ffmpeg
   ```

## Usage

### Web App (Recommended)

```bash
python3 app.py
```

Open **http://localhost:5000** in your browser, upload:
- **Target Voice**: The voice you want to sound like
- **Your Recording**: Your speech (Tunisian dialect or any language)

Click **Convert Voice** and download the result.

### CLI

```bash
python3 voice_convert.py -s your_recording.m4a -t target_voice.mp3 -o output.wav
```

Arguments:
- `-s, --source`: Your recording (the speech to keep)
- `-t, --target`: Target voice sample (the voice you want to sound like)
- `-o, --output`: Output path (default: `output_converted.wav`)

## How It Works

Uses **FreeVC** (voice conversion without text) from Coqui TTS:
1. Your source audio and target voice are converted to 16kHz mono WAV
2. FreeVC model analyzes the target voice timbre
3. Your speech content is preserved exactly — only the voice changes
4. Result is saved as a WAV file

## File Structure

```
.
├── app.py              # Flask web application (run this)
├── voice_convert.py    # CLI tool
├── requirements.txt    # Python dependencies
├── LICENSE
└── README.md
```

## First-Run Notes

- On first run, FreeVC will download the model (~100MB) automatically
- Processing on CPU takes ~30-60 seconds per conversion
- Uploaded files are cleaned up automatically after conversion

## Audio Format Support

Input files can be any common format (MP3, M4A, WAV, etc.) — they're automatically converted to WAV 16kHz mono for processing.

Output is always WAV (uncompressed, best quality).

## License

See [LICENSE](LICENSE) file.

## Author

Mohamed Amine Mhadhbi

## Troubleshooting

### "ModuleNotFoundError"

```bash
pip install -r requirements.txt
```

### "ffmpeg not found"

Install ffmpeg (see Installation section above).

### Out of Memory / Slow Processing

- Close other applications to free RAM
- Use shorter audio clips (< 30 seconds) for faster results
- The model is CPU-optimized; GPU not required

## License

See LICENSE file.

## Acknowledgments

- Built with [Coqui TTS](https://github.com/coqui-ai/TTS) (FreeVC model)
- Powered by FreeVC — voice conversion without text

## How To Run

pip install -r requirements.txt
python3 app.py
# Open http://localhost:5000