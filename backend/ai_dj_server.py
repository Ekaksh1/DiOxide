"""
Flask API Server for AI DJ Engine
Handles audio mixing requests from React frontend
"""

import atexit
import json
import os
import uuid
from io import BytesIO
from pathlib import Path

import joblib
import librosa
import numpy as np
import requests
import soundfile as sf
from flask import Flask, jsonify, request, send_file
from flask_cors import CORS

from ai_dj_backend import AIDJEngine, DJStyle, AudioFeatures, DJTransitionOptimizer
from config import get_config, logger
from task_queue import BackgroundTaskQueue, TaskQueueFullError

# Load configuration
config = get_config()
log = logger(__name__)

app = Flask(__name__)
CORS(app, resources={
    r"/api/*": {"origins": config.cors_origins.split(",")}
})

# Set Flask configuration
app.config['MAX_CONTENT_LENGTH'] = config.max_content_length
app.config['ENV'] = config.environment
app.config['DEBUG'] = config.flask_debug

# Configuration from config.py
UPLOAD_FOLDER = str(config.upload_folder)
MAX_AUDIO_LENGTH = config.max_audio_length
SR = config.sample_rate

# Load trained models
MODEL_DIR = config.trained_models_dir
MODEL_STATE = {
    'transition_model': None,
    'transition_scaler': None,
    'training_metadata': None,
}


class AudioDownloadError(RuntimeError):
    """Raised when audio cannot be downloaded or decoded."""


MODEL_LOAD_ERRORS = (
    OSError,
    EOFError,
    TypeError,
    ValueError,
    json.JSONDecodeError,
)
LIBROSA_LOAD_ERRORS = (
    OSError,
    TypeError,
    ValueError,
    RuntimeError,
)
ML_PREDICTION_ERRORS = (
    AttributeError,
    KeyError,
    TypeError,
    ValueError,
    RuntimeError,
)
API_REQUEST_ERRORS = (
    AudioDownloadError,
    OSError,
    KeyError,
    TypeError,
    ValueError,
    RuntimeError,
)

def load_trained_models():
    """Load pre-trained ML models if available"""
    try:
        model_path = MODEL_DIR / 'transition_model.joblib'
        scaler_path = MODEL_DIR / 'transition_scaler.joblib'
        metadata_path = MODEL_DIR / 'training_metadata.json'

        if model_path.exists() and scaler_path.exists():
            MODEL_STATE['transition_model'] = joblib.load(model_path)
            MODEL_STATE['transition_scaler'] = joblib.load(scaler_path)

            if metadata_path.exists():
                with open(metadata_path, 'r', encoding='utf-8') as metadata_file:
                    MODEL_STATE['training_metadata'] = json.load(metadata_file)

            log.info("AI DJ Model loaded: Trained ML model ready for use")
            return True
    except MODEL_LOAD_ERRORS as model_load_error:
        log.warning("Could not load trained models: %s", model_load_error)
    except (RuntimeError, IOError) as model_error:
        log.warning("Unexpected error loading models: %s", model_error)
        log.info("Server will run with rule-based mixing (no ML model)")

    return False

# Load models on startup
load_trained_models()
# Initialize AI DJ Engine
engine = AIDJEngine(sr=SR)


def cleanup_expired_task_artifacts(task_snapshot):
    """Delete expired mix files when their task metadata ages out."""
    result = task_snapshot.get('result') or {}
    file_path = result.get('file_path')
    if task_snapshot.get('task_type') != 'mix' or not file_path:
        return

    try:
        Path(file_path).unlink(missing_ok=True)
    except OSError:
        log.warning("Failed to remove expired mix file: %s", file_path, exc_info=True)


task_queue = BackgroundTaskQueue(
    worker_count=config.background_worker_count,
    max_queue_size=config.task_queue_size,
    result_ttl_seconds=config.task_result_ttl_seconds,
    logger=log,
    on_expire=cleanup_expired_task_artifacts,
)
atexit.register(task_queue.shutdown)


def download_audio_from_url(url: str) -> np.ndarray:
    """Download audio from URL and return as numpy array"""
    try:
        local_path = Path(url).expanduser()
        if local_path.exists():
            audio_data, _ = librosa.load(str(local_path), sr=SR, mono=True)
            max_samples = MAX_AUDIO_LENGTH * SR
            if len(audio_data) > max_samples:
                audio_data = audio_data[:max_samples]
            return audio_data

        # Special handling for M3U8/HLS streams (JioSaavn)
        if '.m3u8' in url.lower() or 'm3u8' in url.lower():
            # Save as M3U8 and use librosa's ffmpeg support
            try:
                log.debug("Detected HLS stream, using librosa with ffmpeg...")
                audio_data, _ = librosa.load(url, sr=SR, mono=True)
                max_samples = MAX_AUDIO_LENGTH * SR
                if len(audio_data) > max_samples:
                    audio_data = audio_data[:max_samples]
                return audio_data
            except LIBROSA_LOAD_ERRORS as hls_error:
                log.warning("HLS loading failed: %s, trying alternative method...", hls_error)
                raise AudioDownloadError(
                    f"Cannot load HLS stream: {hls_error}"
                ) from hls_error

        # Download the audio file with headers to avoid blocks
        headers = {
            'User-Agent': (
                'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            )
        }
        response = requests.get(
            url,
            timeout=config.request_timeout,
            headers=headers,
            allow_redirects=True
        )
        response.raise_for_status()

        # Detect format from content-type or URL
        content_type = response.headers.get('content-type', '').lower()
        file_ext = None

        if 'audio/mpeg' in content_type or 'audio/mp3' in content_type:
            file_ext = 'mp3'
        elif 'audio/wav' in content_type:
            file_ext = 'wav'
        elif 'audio/aac' in content_type or 'audio/mp4' in content_type:
            file_ext = 'aac'
        elif 'audio/ogg' in content_type or 'audio/vorbis' in content_type:
            file_ext = 'ogg'
        elif 'application/octet-stream' in content_type:
            # Binary data, try to detect from content or assume MP3
            file_ext = 'mp3'
        else:
            # Try to extract from URL
            if '.mp3' in url.lower():
                file_ext = 'mp3'
            elif '.wav' in url.lower():
                file_ext = 'wav'
            elif '.aac' in url.lower():
                file_ext = 'aac'
            elif '.ogg' in url.lower():
                file_ext = 'ogg'
            elif '.m4a' in url.lower():
                file_ext = 'aac'

        # Validate response has content
        if len(response.content) < 100:
            raise AudioDownloadError(
                f"Audio file too small ({len(response.content)} bytes). URL might be invalid."
            )

        # Save to temp file first (more reliable than BytesIO with some formats)
        temp_suffix = f".{file_ext}" if file_ext else ".tmp"
        temp_path = Path(config.temp_folder) / f"temp_{uuid.uuid4()}{temp_suffix}"
        temp_path.write_bytes(response.content)

        try:
            # Load from temp file
            audio_data, _ = librosa.load(str(temp_path), sr=SR, mono=True)
        except LIBROSA_LOAD_ERRORS as file_load_error:
            # Last resort: try decoding from bytes directly.
            try:
                audio_bytes = BytesIO(response.content)
                audio_data, _ = librosa.load(audio_bytes, sr=SR, mono=True)
            except LIBROSA_LOAD_ERRORS as bytes_load_error:
                raise file_load_error from bytes_load_error
        finally:
            # Clean up temp file
            try:
                temp_path.unlink()
            except OSError:
                pass

        # Limit duration
        max_samples = MAX_AUDIO_LENGTH * SR
        if len(audio_data) > max_samples:
            audio_data = audio_data[:max_samples]

        return audio_data
    except (requests.RequestException, AudioDownloadError, OSError, ValueError) as download_error:
        error_msg = str(download_error)
        raise AudioDownloadError(
            f"Failed to download/load audio: {error_msg}"
        ) from download_error



@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint"""
    model_type = "trained" if MODEL_STATE['transition_model'] is not None else "default"
    return jsonify({
        'status': 'healthy',
        'service': 'AI DJ Engine',
        'model': model_type,
        'queue': task_queue.stats(),
    })


def predict_compatibility_ml(
    primary_features,
    secondary_features
) -> float:
    """
    Use trained ML model to predict compatibility.
    Falls back to rule-based if model not available.
    """
    if (
        MODEL_STATE['transition_model'] is None or
        MODEL_STATE['transition_scaler'] is None
    ):
        # Fallback to rule-based analysis
        return DJTransitionOptimizer.analyze_compatibility(
            primary_features,
            secondary_features,
        )['overall_score']

    try:
        # Prepare feature vector for ML model
        feature_vector = np.array([
            primary_features.get('bpm', 120), primary_features.get('energy', 0.5),
            primary_features.get('bass_energy', -40), primary_features.get('mid_energy', -40),
            primary_features.get('treble_energy', -40), primary_features.get('mfcc_mean', 0),
            primary_features.get('mfcc_std', 0), primary_features.get('spectral_centroid', 2000),
            primary_features.get('zero_crossing_rate', 0.1),
            len(primary_features.get('onset_times', [])),
            secondary_features.get('bpm', 120), secondary_features.get('energy', 0.5),
            secondary_features.get('bass_energy', -40), secondary_features.get('mid_energy', -40),
            secondary_features.get('treble_energy', -40), secondary_features.get('mfcc_mean', 0),
            secondary_features.get('mfcc_std', 0),
            secondary_features.get('spectral_centroid', 2000),
            secondary_features.get('zero_crossing_rate', 0.1),
            len(secondary_features.get('onset_times', [])),
        ]).reshape(1, -1)

        # Scale and predict
        feature_scaled = MODEL_STATE['transition_scaler'].transform(feature_vector)
        compatibility = float(MODEL_STATE['transition_model'].predict(feature_scaled)[0])

        # Ensure compatibility is in valid range
        return max(0.0, min(1.0, compatibility))

    except ML_PREDICTION_ERRORS as prediction_error:
        log.warning("ML prediction error: %s, using rule-based fallback", prediction_error)
        return DJTransitionOptimizer.analyze_compatibility(
            primary_features,
            secondary_features,
        )['overall_score']


def build_analysis_result(primary_features, secondary_features):
    """Assemble the analysis payload returned to clients."""
    ml_compatibility_score = predict_compatibility_ml(primary_features, secondary_features)
    compatibility = DJTransitionOptimizer.analyze_compatibility(
        primary_features,
        secondary_features,
    )
    final_compatibility_score = (
        0.6 * ml_compatibility_score +
        0.4 * compatibility['overall_score']
    )

    return {
        'compatibility_score': final_compatibility_score,
        'ml_score': ml_compatibility_score,
        'rule_based_score': compatibility['overall_score'],
        'bpm_match': compatibility['bpm_match'],
        'energy_match': compatibility['energy_match'],
        'bass_match': compatibility['bass_match'],
        'mid_match': compatibility['mid_match'],
        'song1_bpm': primary_features['bpm'],
        'song2_bpm': secondary_features['bpm'],
        'song1_energy': float(np.mean(primary_features['energy_envelope'])),
        'song2_energy': float(np.mean(secondary_features['energy_envelope'])),
        'recommendations': {
            'suggested_mix_duration': 8.0 if final_compatibility_score > 0.7 else 12.0,
            'suggested_style': 'smooth' if final_compatibility_score > 0.7 else 'technical'
        },
        'model_info': {
            'type': 'hybrid' if MODEL_STATE['transition_model'] else 'rule_based',
            'trained_pairs': (
                MODEL_STATE['training_metadata'].get('num_training_pairs', 0)
                if MODEL_STATE['training_metadata'] else 0
            ),
        },
    }


def queue_analysis_job(primary_song_url, secondary_song_url):
    """Queue an analysis job and return its id."""
    def perform_analysis(set_progress):
        song1_preview = primary_song_url[:50]
        log.info("Downloading song 1: %s...", song1_preview)
        set_progress(15)
        primary_audio = download_audio_from_url(primary_song_url)

        song2_preview = secondary_song_url[:50]
        log.info("Downloading song 2: %s...", song2_preview)
        set_progress(35)
        secondary_audio = download_audio_from_url(secondary_song_url)

        set_progress(60)
        primary_features = AudioFeatures(primary_audio, SR, "song1").extract_features()
        set_progress(80)
        secondary_features = AudioFeatures(secondary_audio, SR, "song2").extract_features()
        set_progress(95)

        return build_analysis_result(primary_features, secondary_features)

    return task_queue.submit('analysis', perform_analysis)


def queue_mix_job(mix_id, primary_song_url, secondary_song_url, mix_duration, effects, style):
    """Queue a mix generation job and return its id."""
    def perform_mix(set_progress):
        set_progress(10)
        log.info("[%s] Downloading songs...", mix_id)
        primary_audio = download_audio_from_url(primary_song_url)
        set_progress(30)
        secondary_audio = download_audio_from_url(secondary_song_url)

        set_progress(55)
        log.info("[%s] Mixing with style: %s...", mix_id, style.value)
        mixed_audio = engine.mix_songs(
            primary_audio,
            secondary_audio,
            mix_duration=mix_duration,
            effects=effects,
            style=style,
        )

        set_progress(85)
        mix_filename = f"{mix_id}.wav"
        mix_path = Path(UPLOAD_FOLDER) / mix_filename
        sf.write(mix_path, mixed_audio, SR)

        log.info("[%s] Mix completed!", mix_id)
        return {
            'download_url': f"/api/dj/mix/download/{mix_id}",
            'file_path': str(mix_path),
        }

    return task_queue.submit('mix', perform_mix, task_id=mix_id)


@app.route('/api/dj/analyze', methods=['POST'])
def analyze_songs():
    """
    Queue analysis of two songs for mixing compatibility.

    Request:
    {
        "song1_url": "https://...",
        "song2_url": "https://..."
    }

    Queued response:
    {
        "analysis_id": "uuid",
        "status": "queued",
        "progress": 0,
        "status_url": "/api/dj/analyze/status/uuid"
    }

    Final status response:
    {
        "compatibility_score": 0.85,
        "bpm_match": 0.92,
        "energy_match": 0.78,
        "recommendations": {...}
    }
    """
    try:
        payload = request.get_json(silent=True) or {}
        primary_song_url = payload.get('song1_url')
        secondary_song_url = payload.get('song2_url')

        if not primary_song_url or not secondary_song_url:
            return jsonify({'error': 'Missing song URLs'}), 400

        analysis_id = queue_analysis_job(primary_song_url, secondary_song_url)

        return jsonify({
            'analysis_id': analysis_id,
            'status': 'queued',
            'progress': 0,
            'status_url': f"/api/dj/analyze/status/{analysis_id}",
            'message': 'Analysis queued. Poll the status endpoint for results.',
        }), 202

    except API_REQUEST_ERRORS as analysis_error:
        return jsonify({'error': str(analysis_error)}), 500
    except TaskQueueFullError as queue_error:
        return jsonify({'error': str(queue_error)}), 503


@app.route('/api/dj/analyze/status/<analysis_id>', methods=['GET'])
def get_analysis_status(analysis_id):
    """Check status of an analysis operation."""
    task_snapshot = task_queue.get(analysis_id)
    if task_snapshot is None or task_snapshot['task_type'] != 'analysis':
        return jsonify({'error': 'Analysis ID not found'}), 404

    response = {
        'analysis_id': analysis_id,
        'status': task_snapshot['status'],
        'progress': task_snapshot['progress'],
    }

    if task_snapshot['status'] == 'completed':
        response.update(task_snapshot['result'] or {})
    elif task_snapshot['status'] == 'failed':
        response['error'] = task_snapshot.get('error', 'Unknown error')

    return jsonify(response)


@app.route('/api/dj/model/info', methods=['GET'])
def get_model_info():
    """Get current model training status and info"""
    return jsonify({
        'model_type': 'hybrid' if MODEL_STATE['transition_model'] else 'rule_based',
        'is_trained': MODEL_STATE['transition_model'] is not None,
        'training_data': {
            'num_training_pairs': (
                MODEL_STATE['training_metadata'].get('num_training_pairs', 0)
                if MODEL_STATE['training_metadata'] else 0
            ),
            'model_r2_score': (
                MODEL_STATE['training_metadata'].get('transition_model_r2', 0)
                if MODEL_STATE['training_metadata'] else 0
            ),
            'feature_count': (
                len(MODEL_STATE['training_metadata'].get('feature_names', []))
                if MODEL_STATE['training_metadata'] else 0
            ),
        },
        'features': (
            MODEL_STATE['training_metadata'].get('feature_names', [])
            if MODEL_STATE['training_metadata'] else []
        ),
    })


@app.route('/api/dj/mix', methods=['POST'])
def create_mix():
    """
    Queue creation of an AI DJ mix of two songs.

    Request:
    {
        "song1_url": "https://...",
        "song2_url": "https://...",
        "mix_duration": 8.0,
        "style": "smooth|energetic|technical|ambient|club",
        "effects": {
            "bass_boost": 4.0,
            "reverb_amount": 0.3,
            "delay_amount": 0.2
        }
    }

    Queued response:
    {
        "mix_id": "uuid",
        "status": "queued",
        "progress": 0,
        "status_url": "/api/dj/mix/status/uuid"
    }
    """
    try:
        payload = request.get_json(silent=True) or {}
        primary_song_url = payload.get('song1_url')
        secondary_song_url = payload.get('song2_url')
        mix_duration = float(payload.get('mix_duration', 8.0))
        style_name = payload.get('style', 'smooth').upper()
        effects = payload.get('effects', {})

        if not primary_song_url or not secondary_song_url:
            return jsonify({'error': 'Missing song URLs'}), 400

        # Validate parameters
        mix_duration = max(2.0, min(32.0, mix_duration))  # 2-32 seconds

        try:
            style = DJStyle[style_name]
        except KeyError:
            valid_styles = [style_option.name for style_option in DJStyle]
            return jsonify({
                'error': f'Invalid style. Must be one of: {valid_styles}'
            }), 400

        mix_id = str(uuid.uuid4())
        queue_mix_job(
            mix_id,
            primary_song_url,
            secondary_song_url,
            mix_duration,
            effects,
            style,
        )

        return jsonify({
            'mix_id': mix_id,
            'status': 'queued',
            'progress': 0,
            'status_url': f"/api/dj/mix/status/{mix_id}",
            'message': 'Mixing queued. Use the status endpoint to track progress.',
        }), 202

    except (KeyError, TypeError, ValueError) as mix_request_error:
        return jsonify({'error': str(mix_request_error)}), 500
    except TaskQueueFullError as queue_error:
        return jsonify({'error': str(queue_error)}), 503


@app.route('/api/dj/mix/status/<mix_id>', methods=['GET'])
def get_mix_status(mix_id):
    """Check status of a mixing operation"""
    task_snapshot = task_queue.get(mix_id)
    if task_snapshot is None or task_snapshot['task_type'] != 'mix':
        return jsonify({'error': 'Mix ID not found'}), 404

    response = {
        'mix_id': mix_id,
        'status': task_snapshot['status'],
        'progress': task_snapshot['progress'],
    }

    if task_snapshot['status'] == 'completed':
        mix_result = task_snapshot.get('result') or {}
        response['download_url'] = mix_result.get('download_url', f"/api/dj/mix/download/{mix_id}")
    elif task_snapshot['status'] == 'failed':
        response['error'] = task_snapshot.get('error', 'Unknown error')

    return jsonify(response)


@app.route('/api/dj/mix/download/<mix_id>', methods=['GET'])
def download_mix(mix_id):
    """Download completed mix"""
    task_snapshot = task_queue.get(mix_id)
    if task_snapshot is None or task_snapshot['task_type'] != 'mix':
        return jsonify({'error': 'Mix ID not found'}), 404

    if task_snapshot['status'] != 'completed':
        return jsonify({'error': f"Mix status: {task_snapshot['status']}"}), 400

    mix_result = task_snapshot.get('result') or {}
    file_path = mix_result.get('file_path')
    if not file_path or not os.path.exists(file_path):
        return jsonify({'error': 'Mix file not found'}), 404

    return send_file(
        file_path,
        mimetype='audio/wav',
        as_attachment=True,
        download_name=f'ai_dj_mix_{mix_id}.wav'
    )


@app.route('/api/dj/styles', methods=['GET'])
def get_styles():
    """Get available AI DJ styles"""
    return jsonify({
        'styles': [
            {
                'name': style.name,
                'value': style.value,
                'description': {
                    'SMOOTH': 'Subtle transitions with light effects',
                    'ENERGETIC': 'Punchy, energetic mixing',
                    'TECHNICAL': 'Complex EQ work with multiple effects',
                    'AMBIENT': 'Slow, reverb-heavy transitions',
                    'CLUB': 'Heavy bass boost with tight beat matching'
                }.get(style.name, '')
            }
            for style in DJStyle
        ]
    })


if __name__ == '__main__':
    log.info("AI DJ Engine Server Starting...")
    log.info("Environment: %s", config.environment)
    log.info("Sample Rate: %s Hz", SR)
    log.info("Upload folder: %s", UPLOAD_FOLDER)
    log.info("API will be available at http://%s:%s", config.flask_host, config.flask_port)
    model_status = 'Trained' if MODEL_STATE['transition_model'] else 'Rule-based (default)'
    log.info("Model Status: %s", model_status)
    app.run(
        debug=config.flask_debug,
        use_reloader=False,
        host=config.flask_host,
        port=config.flask_port
    )
