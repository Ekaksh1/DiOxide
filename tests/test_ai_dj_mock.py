"""
Test script to verify AI DJ analysis with mock data.

Useful for testing without relying on external audio URLs.
"""

import time
import uuid
from pathlib import Path

import numpy as np
import requests
import soundfile as sf

API_BASE = "http://localhost:5000"
TEMP_FOLDER = Path("./temp_audio")
TEMP_FOLDER.mkdir(exist_ok=True)


def create_test_audio(bpm=120, energy=0.5, duration=5):
    """Create a test audio file with specific BPM and energy."""
    sr = 44100
    t = np.linspace(0, duration, int(sr * duration))

    freq = bpm / 60
    signal = np.sin(2 * np.pi * freq * t)
    harmonic = 0.5 * np.sin(2 * np.pi * freq * 2 * t)
    signal += harmonic
    noise = 0.3 * np.random.randn(len(signal)) * energy
    signal += noise
    signal = signal / np.max(np.abs(signal))

    return signal.astype(np.float32), sr


def wait_for_analysis(analysis_id, timeout=90):
    """Poll the async analysis endpoint until it completes."""
    deadline = time.time() + timeout

    while time.time() < deadline:
        response = requests.get(
            f"{API_BASE}/api/dj/analyze/status/{analysis_id}",
            timeout=10,
        )
        response.raise_for_status()
        payload = response.json()

        if payload["status"] == "completed":
            return payload
        if payload["status"] == "failed":
            raise RuntimeError(payload.get("error", "Analysis failed"))

        time.sleep(1)

    raise TimeoutError("Analysis did not finish before timeout")


def test_mock_analysis():
    """Test AI DJ analysis with local mock audio files."""
    print("=" * 60)
    print("AI DJ Analysis Test (with Mock Audio)")
    print("=" * 60)

    print("\n[1] Creating test audio files...")
    audio1, sr = create_test_audio(bpm=120, energy=0.7, duration=3)
    file1 = TEMP_FOLDER / f"test_song1_{uuid.uuid4().hex[:8]}.wav"
    sf.write(file1, audio1, sr)
    print(f"  Created test song 1: {file1.name}")

    audio2, sr = create_test_audio(bpm=124, energy=0.65, duration=3)
    file2 = TEMP_FOLDER / f"test_song2_{uuid.uuid4().hex[:8]}.wav"
    sf.write(file2, audio2, sr)
    print(f"  Created test song 2: {file2.name}")

    print("\n[2] Testing analysis endpoint...")
    try:
        response = requests.post(
            f"{API_BASE}/api/dj/analyze",
            json={"song1_url": str(file1), "song2_url": str(file2)},
            timeout=30,
        )
        response.raise_for_status()

        result = response.json()
        analysis_id = result.get("analysis_id")
        if analysis_id:
            print(f"  Queued analysis job: {analysis_id}")
            result = wait_for_analysis(analysis_id)

        print("  Analysis successful!")
        print(f"\n  Compatibility Score: {result['compatibility_score']:.2%}")
        print(f"  ML Score: {result['ml_score']:.2%}")
        print(f"  Rule-based Score: {result['rule_based_score']:.2%}")
        print(f"\n  BPM Match: {result['bpm_match']:.2%}")
        print(f"  Energy Match: {result['energy_match']:.2%}")
        print(f"  Bass Match: {result['bass_match']:.2%}")
        print(f"  Mid Match: {result['mid_match']:.2%}")
        print(f"\n  Song 1 BPM: {result['song1_bpm']:.1f}")
        print(f"  Song 2 BPM: {result['song2_bpm']:.1f}")
        print(f"\n  Model Type: {result['model_info']['type']}")
        print(f"  Trained Pairs: {result['model_info']['trained_pairs']}")

        if result["compatibility_score"] > 0.7:
            print("\n  High compatibility! These songs mix well!")
            print(
                f"    Suggested Duration: "
                f"{result['recommendations']['suggested_mix_duration']}s"
            )
            print(
                f"    Suggested Style: "
                f"{result['recommendations']['suggested_style']}"
            )
        else:
            print("\n  Medium/Low compatibility. May need a different approach.")

    except (requests.RequestException, RuntimeError, TimeoutError) as error:
        print(f"  Failed: {error}")

    print("\n[3] Testing model info endpoint...")
    try:
        response = requests.get(f"{API_BASE}/api/dj/model/info", timeout=10)
        response.raise_for_status()

        model_info = response.json()
        print("  Model info retrieved!")
        print(f"    Type: {model_info['model_type']}")
        print(f"    Trained: {model_info['is_trained']}")
        print(f"    Training Pairs: {model_info['training_data']['num_training_pairs']}")
        print(f"    R^2 Score: {model_info['training_data']['model_r2_score']:.4f}")
    except requests.RequestException as error:
        print(f"  Failed: {error}")

    print("\n[4] Cleaning up test files...")
    try:
        file1.unlink()
        file2.unlink()
        print("  Test files deleted")
    except (OSError, FileNotFoundError) as cleanup_error:
        print(f"  Cleanup warning: {cleanup_error}")

    print("\n" + "=" * 60)
    print("Test Complete!")
    print("=" * 60)


if __name__ == "__main__":
    print("\nMake sure the backend server is running!")
    print("Run: python ai_dj_server.py (in another terminal)")
    print("\nStarting test in 3 seconds...\n")

    time.sleep(3)
    test_mock_analysis()
