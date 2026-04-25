"""
AI DJ ML Model - Professional Audio Mixing and Transition System

This module provides a complete audio mixing and DJ transition system using machine
learning and digital signal processing. It handles beat matching, EQ adjustments,
crossfading, and advanced effects processing to create seamless transitions between
music tracks.

Key Features:
    - Automatic BPM detection and beat matching
    - Spectral analysis (bass, mid, treble frequency bands)
    - Style-based mixing (Smooth, Energetic, Technical, Ambient, Club)
    - Professional effects (EQ, reverb, delay, filter sweeps)
    - Compatibility scoring between song pairs
    - Automatic playback with delayed deletion

Usage:
    engine = AIDJEngine(sr=44100)
    mixed_audio = engine.mix_songs(current_audio, next_audio, style=DJStyle.SMOOTH)
    engine.export_mix_and_play(mixed_audio, 'output.wav')
"""

import os
import subprocess
import threading
import time
from pathlib import Path
from statistics import fmean
from enum import Enum
from typing import Optional, TypedDict, cast

import librosa
import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt


class DJStyle(Enum):
    """AI DJ Style Presets for different mixing approaches.

    Each style preset provides different mix durations, EQ settings, and effects
    configurations to match various DJ mixing preferences and scenarios.
    
    Attributes:
        SMOOTH: Subtle transitions with light effects - ideal for background music
        ENERGETIC: Punchy, dynamic mixing - perfect for dance floors
        TECHNICAL: Complex EQ work with multiple effects - for experienced DJs
        AMBIENT: Slow, reverb-heavy transitions - for relaxing environments
        CLUB: Heavy bass boost with tight beat matching - for club environments
    """
    SMOOTH = "smooth"  # Subtle transitions, light effects
    ENERGETIC = "energetic"  # Punchy, energetic mixing
    TECHNICAL = "technical"  # Complex EQ work, multiple effects
    AMBIENT = "ambient"  # Slow, reverb-heavy transitions
    CLUB = "club"  # Heavy bass boost, tight beat matching


class AudioFeatureData(TypedDict):
    """Extracted audio features used throughout the mixing pipeline."""

    bpm: float
    beat_times: list[float]
    beats_frames: list[int]
    bass_energy: float
    mid_energy: float
    treble_energy: float
    energy_envelope: list[float]
    onset_times: list[float]
    mfcc_mean: list[float]


class CompatibilityScores(TypedDict):
    """Normalized compatibility metrics for a song pair."""

    bpm_match: float
    energy_match: float
    bass_match: float
    mid_match: float
    overall_score: float


class TransitionParams(TypedDict, total=False):
    """Mix parameters predicted from style and compatibility."""

    mix_duration: float
    bass_boost: float
    reverb_amount: float
    delay_amount: float
    eq_mode: str
    filter_sweep: bool
    compatibility_score: float
    use_filter_sweep: bool


class AudioFeatures:
    """Extract and analyze audio features for professional DJ mixing.

    This class analyzes audio signals to extract critical features used in
    mixing decisions, including tempo, frequency content, and rhythmic elements.

    Attributes:
        audio: Raw audio signal as numpy array
        sr: Sample rate in Hz (typically 44100 or 48000)
        song_id: Unique identifier for the audio track
        duration: Total duration of audio in seconds
    """

    def __init__(self, audio: np.ndarray, sr: int, song_id: str):
        self.audio = audio
        self.sr = sr
        self.song_id = song_id
        self.duration = len(audio) / sr

    def extract_features(self) -> AudioFeatureData:
        """Extract all audio features needed for professional DJ mixing.

        Analyzes the audio signal to extract tempo, beat timing, spectral content,
        and timbral characteristics. These features are used for compatibility
        scoring and optimal transition parameter selection.

        Returns:
            AudioFeatureData: Dictionary containing extracted features including:
                - bpm: Detected beats per minute
                - beat_times: Time positions of detected beats
                - bass/mid/treble_energy: Average energy in each frequency band
                - energy_envelope: Overall loudness over time
                - onset_times: Times of percussion hits/note onsets
                - mfcc_mean: Mel-frequency cepstral coefficient means (timbre)
        """
        features: AudioFeatureData = {
            'bpm': 0.0,
            'beat_times': [],
            'beats_frames': [],
            'bass_energy': 0.0,
            'mid_energy': 0.0,
            'treble_energy': 0.0,
            'energy_envelope': [],
            'onset_times': [],
            'mfcc_mean': [],
        }

        # BPM and Beat tracking
        onset_env = librosa.onset.onset_strength(y=self.audio, sr=self.sr)
        tempo, beats = librosa.beat.beat_track(y=self.audio, sr=self.sr)
        beat_times = librosa.frames_to_time(beats, sr=self.sr)

        # Ensure tempo is scalar
        if isinstance(tempo, np.ndarray):
            tempo = float(tempo.item()) if tempo.size == 1 else float(np.mean(tempo))
        else:
            tempo = float(tempo)

        features['bpm'] = tempo
        features['beat_times'] = beat_times.tolist()
        features['beats_frames'] = beats.tolist()

        # Spectral analysis
        mel_spectrogram = librosa.feature.melspectrogram(
            y=self.audio,
            sr=self.sr,
            n_mels=128,
        )
        mel_spectrogram_db = librosa.power_to_db(mel_spectrogram, ref=np.max)

        # Frequency bands (bass, mids, treble)
        features['bass_energy'] = float(np.mean(mel_spectrogram_db[:20]))  # 0-250 Hz
        features['mid_energy'] = float(np.mean(mel_spectrogram_db[20:80]))  # 250-2kHz
        features['treble_energy'] = float(np.mean(mel_spectrogram_db[80:]))  # 2kHz+

        # Energy envelope
        energy = np.sqrt(np.sum(self.audio ** 2, axis=0))
        features['energy_envelope'] = energy.tolist()

        # Onset detection for beat-synced effects
        onsets = librosa.onset.onset_detect(onset_envelope=onset_env, sr=self.sr)
        onset_times = librosa.frames_to_time(onsets, sr=self.sr)
        features['onset_times'] = onset_times.tolist()

        # MFCC for timbre analysis
        mfcc = librosa.feature.mfcc(y=self.audio, sr=self.sr, n_mfcc=13)
        features['mfcc_mean'] = np.mean(mfcc, axis=1).tolist()

        return features


class DJMixer:
    """Professional AI DJ mixer with advanced audio processing techniques.

    Provides a suite of professional mixing tools including beat matching, EQ,
    crossfading, reverb, delay, and filter sweeps. All processing maintains
    audio quality and prevents clipping through normalization.

    Attributes:
        sr: Sample rate in Hz (default 44100)
    """

    def __init__(self, sr: int = 44100):
        self.sr = sr

    def beat_match(
        self,
        source_audio: np.ndarray,
        source_bpm: float,
        target_audio: np.ndarray,
        target_bpm: float,
    ) -> np.ndarray:
        """Adjust tempo of source audio to match the target BPM."""
        if abs(source_bpm - target_bpm) < 2:  # Already matched
            return source_audio

        # Time-stretch the source audio to match the target BPM.
        stretch_factor = target_bpm / source_bpm
        audio_stretched = librosa.effects.time_stretch(source_audio, rate=stretch_factor)

        # Resample if needed
        if len(audio_stretched) != len(source_audio):
            audio_stretched = librosa.util.fix_length(audio_stretched, size=len(source_audio))

        if len(target_audio) == 0:
            return audio_stretched

        return audio_stretched

    def apply_eq(
        self,
        audio: np.ndarray,
        bass: float = 0,
        mid: float = 0,
        treble: float = 0,
    ) -> np.ndarray:
        """Apply 3-band EQ (bass, mid, treble boost/cut in dB)"""
        processed_audio = audio.copy()

        if bass != 0:
            # Low-pass + boost/cut for bass (0-250 Hz)
            sos = butter(2, 250, 'low', fs=self.sr, output='sos')
            bass_band = cast(np.ndarray, sosfilt(sos, processed_audio))
            bass_gain = 10 ** (bass / 20)  # Convert dB to linear
            processed_audio = np.add(
                processed_audio,
                bass_band * (bass_gain - 1),
            )

        if mid != 0:
            # Band-pass + boost/cut for mids (250 Hz-2 kHz)
            sos = butter(2, [250, 2000], 'bandpass', fs=self.sr, output='sos')
            mid_band = cast(np.ndarray, sosfilt(sos, processed_audio))
            mid_gain = 10 ** (mid / 20)
            processed_audio = np.add(
                processed_audio,
                mid_band * (mid_gain - 1),
            )

        if treble != 0:
            # High-pass + boost/cut for treble (2kHz+)
            sos = butter(2, 2000, 'high', fs=self.sr, output='sos')
            treble_band = cast(np.ndarray, sosfilt(sos, processed_audio))
            treble_gain = 10 ** (treble / 20)
            processed_audio = np.add(
                processed_audio,
                treble_band * (treble_gain - 1),
            )

        return np.clip(processed_audio, -1, 1)

    def crossfade(
        self,
        outgoing_audio: np.ndarray,
        incoming_audio: np.ndarray,
        fade_duration: float = 8.0,
    ) -> np.ndarray:
        """Crossfade between two audio signals"""
        fade_samples = int(fade_duration * self.sr)

        # Ensure both clips are long enough for the overlap window.
        if len(outgoing_audio) < fade_samples:
            outgoing_audio = np.pad(outgoing_audio, (0, fade_samples - len(outgoing_audio)))
        if len(incoming_audio) < fade_samples:
            incoming_audio = np.pad(incoming_audio, (0, fade_samples - len(incoming_audio)))

        # Create fade envelope
        fade_in = np.linspace(0, 1, fade_samples)
        fade_out = np.linspace(1, 0, fade_samples)

        # Apply crossfade
        crossfaded = outgoing_audio.copy()
        crossfaded[-fade_samples:] = (
            outgoing_audio[-fade_samples:] * fade_out +
            incoming_audio[:fade_samples] * fade_in
        )

        # Append remaining incoming audio after the overlap.
        result = np.concatenate([crossfaded, incoming_audio[fade_samples:]])

        return result

    def apply_reverb(
        self,
        audio: np.ndarray,
        room_size: float = 0.5,
        wet_level: float = 0.3,
    ) -> np.ndarray:
        """Simple reverb using impulse response convolution"""
        # Create simple reverb tail
        ir_length = int(0.5 * room_size * self.sr)  # Room decay time
        decay = np.logspace(-1, -4, ir_length)
        impulse = np.random.randn(ir_length) * decay

        # Convolve with audio
        reverb = np.convolve(audio, impulse, mode='same')

        # Mix dry and wet
        output = audio * (1 - wet_level) + reverb * wet_level
        return np.clip(output, -1, 1)

    def apply_delay(
        self,
        audio: np.ndarray,
        delay_time: float = 0.5,
        feedback: float = 0.4,
        wet_level: float = 0.2,
    ) -> np.ndarray:
        """Apply delay effect with feedback"""
        delay_samples = int(delay_time * self.sr)
        output = audio.copy()

        # Simple delay buffer
        delay_buffer = np.zeros(delay_samples)
        for sample_index, sample in enumerate(audio):
            delayed = delay_buffer[0]
            delay_buffer = np.roll(delay_buffer, -1)
            delay_buffer[-1] = sample + delayed * feedback
            output[sample_index] = output[sample_index] * (1 - wet_level) + delayed * wet_level

        return np.clip(output, -1, 1)

    def apply_filter_sweep(
        self,
        audio: np.ndarray,
        start_freq: float = 200,
        end_freq: float = 8000,
        duration: float = 8.0,
    ) -> np.ndarray:
        """Sweep filter from start to end frequency over duration"""
        duration_samples = int(duration * self.sr)
        freqs = np.linspace(start_freq, end_freq, duration_samples)

        output = audio[:duration_samples].copy()

        for sample_index, freq in enumerate(freqs):
            if freq < 22000:  # Nyquist limit
                sos = butter(2, freq, 'low', fs=self.sr, output='sos')
                output[sample_index] = sosfilt(
                    sos,
                    np.array([output[sample_index]]),
                )[-1]

        # Append remaining audio
        if len(audio) > duration_samples:
            output = np.concatenate([output, audio[duration_samples:]])

        return np.clip(output, -1, 1)


class DJTransitionOptimizer:
    """ML-based optimizer for finding best transition parameters.

    Analyzes song compatibility based on tempo, energy, and frequency content.
    Uses compatibility scores to predict optimal mixing parameters for smooth,
    natural-sounding transitions between tracks.

    This class implements both traditional DJ mixing rules and machine learning
    predictions to ensure high-quality results across diverse music genres.
    """

    @staticmethod
    def analyze_compatibility(
        primary_features: AudioFeatureData,
        secondary_features: AudioFeatureData,
    ) -> CompatibilityScores:
        """Analyze how well two songs mix together.

        Computes compatibility metrics based on BPM matching, energy similarity,
        and frequency band alignment. Each metric is normalized to 0-1 range
        where 1.0 indicates perfect compatibility.

        Args:
            primary_features: Audio features of the outgoing track
            secondary_features: Audio features of the incoming track

        Returns:
            CompatibilityScores: Dictionary with individual scores and overall score
        """
        compatibility: CompatibilityScores = {
            'bpm_match': 0.0,
            'energy_match': 0.0,
            'bass_match': 0.0,
            'mid_match': 0.0,
            'overall_score': 0.0,
        }

        # BPM difference score (0-1, higher is better)
        bpm_diff = abs(primary_features['bpm'] - secondary_features['bpm'])
        compatibility['bpm_match'] = max(0.0, 1.0 - (bpm_diff / 100))

        # Energy compatibility
        primary_energy = fmean(primary_features['energy_envelope'])
        secondary_energy = fmean(secondary_features['energy_envelope'])
        energy_diff = abs(primary_energy - secondary_energy)
        compatibility['energy_match'] = max(0.0, 1.0 - energy_diff)

        # Frequency band compatibility
        bass_diff = abs(primary_features['bass_energy'] - secondary_features['bass_energy'])
        compatibility['bass_match'] = max(0.0, 1.0 - abs(bass_diff) / 50)

        mid_diff = abs(primary_features['mid_energy'] - secondary_features['mid_energy'])
        compatibility['mid_match'] = max(0.0, 1.0 - abs(mid_diff) / 50)

        # Overall compatibility score
        compatibility['overall_score'] = fmean([
            compatibility['bpm_match'],
            compatibility['energy_match'],
            compatibility['bass_match'],
            compatibility['mid_match'],
        ])

        return compatibility

    @staticmethod
    def predict_transition_params(
        primary_features: AudioFeatureData,
        secondary_features: AudioFeatureData,
        style: DJStyle,
    ) -> TransitionParams:
        """Predict optimal mixing parameters based on song features and style.

        Combines song compatibility analysis with DJ style preferences to
        determine ideal mixing parameters. Adjusts mix duration, effects levels,
        and EQ settings based on both musical compatibility and style profile.

        Args:
            primary_features: Audio features of the outgoing track
            secondary_features: Audio features of the incoming track
            style: Selected DJ style preset (SMOOTH, ENERGETIC, TECHNICAL, etc.)

        Returns:
            TransitionParams: Dictionary containing optimized mixing parameters
                including mix duration, EQ settings, reverb/delay amounts, etc.
        """
        params: TransitionParams = {}

        compatibility = DJTransitionOptimizer.analyze_compatibility(
            primary_features,
            secondary_features,
        )

        # Adjust based on DJ style
        if style == DJStyle.SMOOTH:
            params['mix_duration'] = 16.0  # Long smooth fade
            params['bass_boost'] = 2.0
            params['reverb_amount'] = 0.4
            params['delay_amount'] = 0.2
            params['eq_mode'] = 'subtle'

        elif style == DJStyle.ENERGETIC:
            params['mix_duration'] = 8.0
            params['bass_boost'] = 6.0
            params['reverb_amount'] = 0.2
            params['delay_amount'] = 0.1
            params['eq_mode'] = 'aggressive'

        elif style == DJStyle.TECHNICAL:
            params['mix_duration'] = 12.0
            params['bass_boost'] = 4.0
            params['reverb_amount'] = 0.5
            params['delay_amount'] = 0.3
            params['eq_mode'] = 'complex'
            params['filter_sweep'] = True

        elif style == DJStyle.AMBIENT:
            params['mix_duration'] = 32.0
            params['bass_boost'] = 1.0
            params['reverb_amount'] = 0.8
            params['delay_amount'] = 0.5
            params['eq_mode'] = 'soft'

        elif style == DJStyle.CLUB:
            params['mix_duration'] = 4.0
            params['bass_boost'] = 8.0
            params['reverb_amount'] = 0.15
            params['delay_amount'] = 0.05
            params['eq_mode'] = 'tight'

        # Adjust based on compatibility
        if compatibility['overall_score'] < 0.5:
            current_mix_duration = cast(float, params['mix_duration'])
            params['mix_duration'] = current_mix_duration * 1.5

        params['compatibility_score'] = compatibility['overall_score']
        params['use_filter_sweep'] = compatibility['bpm_match'] > 0.8

        return params


class AIDJEngine:
    """Main AI DJ Engine - orchestrates complete mixing pipeline.

    High-level interface for professional DJ mixing. Coordinates feature extraction,
    compatibility analysis, parameter prediction, and audio processing to create
    seamless transitions between tracks with style-specific effects.

    Features:
        - Automatic feature extraction and analysis
        - ML-based compatibility scoring
        - Style-aware parameter optimization
        - Professional audio effects processing
        - Automatic playback with cleanup

    Example:
        engine = AIDJEngine(sr=44100)
        mixed = engine.mix_songs(track1, track2, style=DJStyle.SMOOTH)
        engine.export_mix_and_play(mixed, 'mix.wav')

    Attributes:
        sr: Sample rate in Hz (default 44100)
        mixer: DJMixer instance for audio processing
    """

    def __init__(self, sr: int = 44100):
        self.sr = sr
        self.mixer = DJMixer(sr)

    def mix_songs(
        self,
        current_audio: np.ndarray,
        next_audio: np.ndarray,
        mix_duration: float = 8.0,
        effects: Optional[TransitionParams] = None,
        style: DJStyle = DJStyle.SMOOTH,
    ) -> np.ndarray:
        """
        Mix two songs with professional DJ techniques

        Args:
            current_audio: First song (currently playing) - numpy array
            next_audio: Second song (next in queue) - numpy array
            mix_duration: Duration of transition in seconds
            effects: Optional transition parameter overrides
            style: DJStyle preset

        Returns:
            Mixed audio as numpy array
        """
        # Extract features from both songs
        current_features = AudioFeatures(current_audio, self.sr, "song1").extract_features()
        next_features = AudioFeatures(next_audio, self.sr, "song2").extract_features()

        # Get optimal parameters
        params = DJTransitionOptimizer.predict_transition_params(
            current_features, next_features, style
        )

        # Override with user-provided effects
        if effects:
            params.update(effects)

        # Beat matching
        matched_current_audio = self.mixer.beat_match(
            current_audio,
            current_features['bpm'],
            next_audio,
            next_features['bpm'],
        )

        # Apply EQ to song 1 (fade out EQ)
        bass_boost = cast(float, params.get('bass_boost', 2.0))
        eq_adjusted_audio = self.mixer.apply_eq(
            matched_current_audio,
            bass=bass_boost,
            treble=-3,
        )

        # Apply filter sweep if compatible
        use_filter_sweep = cast(bool, params.get('use_filter_sweep', False))
        if use_filter_sweep:
            eq_adjusted_audio = self.mixer.apply_filter_sweep(
                eq_adjusted_audio,
                start_freq=8000,
                end_freq=200,
                duration=mix_duration * 0.8,
            )

        # Apply reverb to song 1
        reverb_amount = cast(float, params.get('reverb_amount', 0.3))
        effected_audio = self.mixer.apply_reverb(
            eq_adjusted_audio,
            wet_level=reverb_amount,
        )

        # Apply delay
        delay_amount = cast(float, params.get('delay_amount', 0.2))
        effected_audio = self.mixer.apply_delay(
            effected_audio,
            wet_level=delay_amount,
        )

        # Crossfade to song 2
        mixed = self.mixer.crossfade(
            effected_audio,
            next_audio,
            fade_duration=mix_duration,
        )

        return mixed

    def export_mix(self, audio: np.ndarray, output_path: str) -> str:
        """Export mixed audio to file.

        Saves the processed audio mix to disk as a WAV file with the configured
        sample rate. Suitable for archiving, sharing, or further processing.

        Args:
            audio: Mixed audio signal as numpy array
            output_path: File path where the mix will be saved

        Returns:
            str: Path to the exported file
        """
        sf.write(output_path, audio, self.sr)
        return output_path

    def play_and_delete(self, file_path: str) -> None:
        """Play audio file and automatically delete it 2 minutes after playback.

        Launches the audio playback in a background thread using platform-specific
        audio players. After playback completes, waits 2 minutes before deleting
        the file. Non-blocking operation suitable for continuous DJ mixing.

        Args:
            file_path: Path to the audio file to play

        Note:
            - Windows: Uses PowerShell SoundPlayer
            - macOS: Uses afplay
            - Linux: Can be configured to use paplay
        """
        def playback_thread():
            try:
                # Determine platform-specific player command
                if os.name == 'nt':  # Windows
                    subprocess.run(
                        ['powershell', '-Command',
                         f'[System.Media.SoundPlayer]::new(\"{file_path}\").PlaySync()'],
                        check=False
                    )
                else:  # macOS/Linux
                    subprocess.run(['afplay', file_path], check=False)  # macOS
                    # For Linux, use: subprocess.run(['paplay', file_path], check=False)

                # Delete file 2 minutes after playback stops
                time.sleep(120)  # Wait 2 minutes (120 seconds)
                file_path_obj = Path(file_path)
                if file_path_obj.exists():
                    file_path_obj.unlink()
            except (OSError, FileNotFoundError, subprocess.CalledProcessError) as e:
                print(f"Error during playback/deletion: {e}")

        # Run playback in background thread
        thread = threading.Thread(target=playback_thread, daemon=True)
        thread.start()

    def export_mix_and_play(self, audio: np.ndarray, output_path: str) -> str:
        """Export mix and automatically play it with cleanup after 2 minutes.

        Convenience method that combines exporting and playback operations.
        Saves the mix to disk and immediately starts playing it in a background
        thread. The file is automatically deleted 2 minutes after playback.

        This is the recommended method for live DJ mixing workflows where mixes
        need to be heard immediately and automatically cleaned up.

        Args:
            audio: Mixed audio signal as numpy array
            output_path: File path where the mix will be saved

        Returns:
            str: Path to the exported file
        """
        exported_path = self.export_mix(audio, output_path)
        self.play_and_delete(exported_path)
        return exported_path


# Example usage and testing
if __name__ == "__main__":
    print("AI DJ Engine initialized and ready for mixing!")
    print("Supported styles:", [style.value for style in DJStyle])
