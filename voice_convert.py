#!/usr/bin/env python3
"""
Voice Conversion using FreeVC (No Text Required)
Directly converts voice timbre while preserving exact speech content.
Perfect for Tunisian dialect — your pronunciation stays intact.
"""

import os
import sys

# Force CPU ONLY (Prevents crashes on older GPUs like MX110)
os.environ["CUDA_VISIBLE_DEVICES"] = ""

import argparse
import subprocess
from pathlib import Path


def convert_to_wav(input_path, output_path=None):
    """Convert any audio format to WAV (16kHz mono) for FreeVC compatibility."""
    if output_path is None:
        output_path = str(Path(input_path).with_suffix(".wav"))
        # Avoid overwriting the original if it's already .wav
        if output_path == input_path:
            output_path = str(Path(input_path).with_suffix("")) + "_converted.wav"

    try:
        subprocess.run(
            [
                "ffmpeg", "-y", "-i", input_path,
                "-ar", "16000", "-ac", "1", "-sample_fmt", "s16",
                output_path,
            ],
            capture_output=True,
            check=True,
        )
        return output_path
    except FileNotFoundError:
        # ffmpeg not available, try pydub
        from pydub import AudioSegment

        audio = AudioSegment.from_file(input_path)
        audio = audio.set_frame_rate(16000).set_channels(1).set_sample_width(2)
        audio.export(output_path, format="wav")
        return output_path


def voice_convert(source_audio, target_voice_audio, output_path):
    """
    Convert source audio to sound like target voice.
    No text involved — preserves exact speech/pronunciation.

    Args:
        source_audio: Path to YOUR recording (what you say in Tunisian)
        target_voice_audio: Path to the voice you want to sound like
        output_path: Where to save the result
    """
    from TTS.api import TTS

    print("=" * 60)
    print("VOICE CONVERSION (No Text — Preserves Tunisian Dialect)")
    print("=" * 60)
    print(f"  Source (your voice):  {source_audio}")
    print(f"  Target (clone from): {target_voice_audio}")
    print(f"  Output:              {output_path}")
    print()

    # Ensure output directory exists
    output_dir = os.path.dirname(output_path)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir, exist_ok=True)

    # Convert inputs to WAV if needed (FreeVC needs WAV)
    temp_files = []

    if not source_audio.lower().endswith(".wav"):
        print("[1/4] Converting source to WAV...")
        source_wav = convert_to_wav(source_audio, "/tmp/_vc_source.wav")
        temp_files.append(source_wav)
    else:
        source_wav = source_audio
        print("[1/4] Source is already WAV ✓")

    if not target_voice_audio.lower().endswith(".wav"):
        print("[2/4] Converting target voice to WAV...")
        target_wav = convert_to_wav(target_voice_audio, "/tmp/_vc_target.wav")
        temp_files.append(target_wav)
    else:
        target_wav = target_voice_audio
        print("[2/4] Target is already WAV ✓")

    # Load FreeVC model
    print("[3/4] Loading FreeVC model (first run downloads ~100MB)...")
    tts = TTS("voice_conversion_models/multilingual/vctk/freevc24", gpu=False)
    print("       Model loaded ✓")

    # Run voice conversion
    print("[4/4] Converting voice (this may take a minute on CPU)...")
    tts.voice_conversion_to_file(
        source_wav=source_wav,
        target_wav=target_wav,
        file_path=output_path,
    )

    # Cleanup temp files
    for f in temp_files:
        try:
            os.remove(f)
        except OSError:
            pass

    if os.path.exists(output_path):
        size_kb = os.path.getsize(output_path) / 1024
        print()
        print("=" * 60)
        print(f"✅ SUCCESS! Output saved: {output_path} ({size_kb:.0f} KB)")
        print("=" * 60)
        return True
    else:
        print("❌ Conversion failed — no output file created")
        return False


def main():
    parser = argparse.ArgumentParser(
        description="Voice Conversion — change voice timbre without touching speech content.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Convert your Tunisian recording to sound like another voice
  python3 voice_convert.py -s my_recording.m4a -t target_voice.mp3 -o output.wav

  # The speech content stays EXACTLY the same — only the voice changes
  # Perfect for Tunisian dialect since no text/transcription is involved
        """,
    )

    parser.add_argument(
        "-s", "--source",
        required=True,
        help="Your recording (the speech to keep, voice to change)",
    )
    parser.add_argument(
        "-t", "--target",
        required=True,
        help="Target voice sample (the voice you want to sound like)",
    )
    parser.add_argument(
        "-o", "--output",
        default="output_converted.wav",
        help="Output path (default: output_converted.wav)",
    )

    args = parser.parse_args()

    # Validate inputs
    if not os.path.exists(args.source):
        print(f"Error: Source file not found: {args.source}")
        sys.exit(1)
    if not os.path.exists(args.target):
        print(f"Error: Target voice file not found: {args.target}")
        sys.exit(1)

    success = voice_convert(args.source, args.target, args.output)
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
