"""
AI DJ ML Model Trainer
Trains the AI DJ transition optimizer using simulated and real audio data.
Improves transition prediction and compatibility scoring.
"""

import json
import warnings
from pathlib import Path
from typing import Tuple, Dict

import joblib
import librosa
import numpy as np
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.metrics import mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings('ignore')

# Configuration
MODEL_DIR = Path('./models')
MODELS_DIR = MODEL_DIR / 'trained_models'
DATA_DIR = Path('./training_data')
SR = 44100
MAX_AUDIO_LENGTH = 300  # 5 minutes


class TrainingDataGenerator:
    """Generate synthetic and real training data for DJ mixing"""

    @staticmethod
    def generate_synthetic_audio(duration=5, sr=44100, bpm=120, energy=0.5) -> np.ndarray:
        """Generate synthetic audio with controlled BPM and energy"""
        time_axis = np.linspace(0, duration, int(sr * duration))
        freq = bpm / 60  # Convert BPM to Hz

        # Base oscillation with BPM
        signal = np.sin(2 * np.pi * freq * time_axis)

        # Add harmonics
        signal += 0.5 * np.sin(2 * np.pi * freq * 2 * time_axis)  # Octave
        signal += 0.3 * np.sin(2 * np.pi * freq * 0.5 * time_axis)  # Sub

        # Add noise for energy
        noise = np.random.normal(0, energy, len(signal))
        signal = signal + noise

        # Normalize
        signal = signal / np.max(np.abs(signal))

        return signal.astype(np.float32)

    @staticmethod
    def extract_training_features(audio: np.ndarray, sr: int = 44100) -> Dict:
        """Extract all features needed for training"""
        features = {}

        # BPM
        onset_env = librosa.onset.onset_strength(y=audio, sr=sr)
        tempo, _ = librosa.beat.beat_track(y=audio, sr=sr)
        if isinstance(tempo, np.ndarray):
            tempo = float(tempo.item()) if tempo.size == 1 else float(np.mean(tempo))
        features['bpm'] = float(tempo)

        # Energy
        mel_spectrogram = librosa.feature.melspectrogram(y=audio, sr=sr, n_mels=128)
        mel_spectrogram_db = librosa.power_to_db(mel_spectrogram, ref=np.max)
        features['energy'] = float(np.mean(mel_spectrogram_db))

        # Frequency bands
        features['bass'] = float(np.mean(mel_spectrogram_db[:20]))
        features['mid'] = float(np.mean(mel_spectrogram_db[20:80]))
        features['treble'] = float(np.mean(mel_spectrogram_db[80:]))

        # MFCC (timbre)
        mfcc = librosa.feature.mfcc(y=audio, sr=sr, n_mfcc=13)
        features['mfcc_mean'] = float(np.mean(mfcc))
        features['mfcc_std'] = float(np.std(mfcc))

        # Spectral centroid
        spectral_centroid = librosa.feature.spectral_centroid(y=audio, sr=sr)[0]
        features['spectral_centroid'] = float(np.mean(spectral_centroid))

        # Zero crossing rate
        zcr = librosa.feature.zero_crossing_rate(audio)[0]
        features['zero_crossing_rate'] = float(np.mean(zcr))

        # Onset count (rhythm complexity)
        onsets = librosa.onset.onset_detect(onset_envelope=onset_env, sr=sr)
        features['onset_count'] = float(len(onsets))

        return features

    @staticmethod
    def calculate_compatibility_label(
        primary_features: Dict,
        secondary_features: Dict,
    ) -> float:
        """Calculate ground truth compatibility score (0-1)"""
        # BPM matching (most important)
        bpm_diff = abs(primary_features['bpm'] - secondary_features['bpm'])
        bpm_match = np.exp(-bpm_diff / 50)  # Decay with difference

        # Energy matching
        energy_diff = abs(primary_features['energy'] - secondary_features['energy'])
        energy_match = np.exp(-energy_diff / 20)

        # Frequency bands matching
        bass_match = np.exp(-abs(primary_features['bass'] - secondary_features['bass']) / 20)
        mid_match = np.exp(-abs(primary_features['mid'] - secondary_features['mid']) / 20)
        treble_match = np.exp(-abs(primary_features['treble'] - secondary_features['treble']) / 20)

        # MFCC matching (timbre)
        mfcc_diff = abs(primary_features['mfcc_mean'] - secondary_features['mfcc_mean'])
        mfcc_match = np.exp(-mfcc_diff / 10)

        # Overall compatibility
        compatibility = (
            bpm_match * 0.3 +
            energy_match * 0.15 +
            bass_match * 0.15 +
            mid_match * 0.15 +
            treble_match * 0.1 +
            mfcc_match * 0.15
        )

        return float(np.clip(compatibility, 0, 1))

    @staticmethod
    def generate_training_dataset(num_pairs: int = 500) -> Tuple[np.ndarray, np.ndarray]:
        """Generate training dataset of song pairs"""
        print(f"Generating {num_pairs} training pairs...")

        feature_rows = []  # Features (flattened feature vectors)
        labels = []  # Labels (compatibility scores)

        bpms = np.linspace(80, 200, 20)
        energies = np.linspace(0.3, 1.0, 10)

        for pair_index in range(num_pairs):
            # Random BPM and energy for two songs
            primary_bpm = np.random.choice(bpms)
            secondary_bpm = np.random.choice(bpms)
            primary_energy = np.random.choice(energies)
            secondary_energy = np.random.choice(energies)

            # Generate synthetic audio
            primary_audio = TrainingDataGenerator.generate_synthetic_audio(
                duration=3, bpm=primary_bpm, energy=primary_energy
            )
            secondary_audio = TrainingDataGenerator.generate_synthetic_audio(
                duration=3, bpm=secondary_bpm, energy=secondary_energy
            )

            # Extract features
            primary_features = TrainingDataGenerator.extract_training_features(primary_audio)
            secondary_features = TrainingDataGenerator.extract_training_features(secondary_audio)

            # Calculate label
            compatibility = TrainingDataGenerator.calculate_compatibility_label(
                primary_features,
                secondary_features,
            )

            # Create feature vector (flatten both feature dicts)
            feature_vector = np.array([
                primary_features['bpm'], primary_features['energy'], primary_features['bass'],
                primary_features['mid'], primary_features['treble'], primary_features['mfcc_mean'],
                primary_features['mfcc_std'], primary_features['spectral_centroid'],
                primary_features['zero_crossing_rate'], primary_features['onset_count'],
                secondary_features['bpm'], secondary_features['energy'], secondary_features['bass'],
                secondary_features['mid'],
                secondary_features['treble'],
                secondary_features['mfcc_mean'],
                secondary_features['mfcc_std'], secondary_features['spectral_centroid'],
                secondary_features['zero_crossing_rate'], secondary_features['onset_count']
            ])

            feature_rows.append(feature_vector)
            labels.append(compatibility)

            if (pair_index + 1) % 100 == 0:
                print(f"  Generated {pair_index + 1}/{num_pairs} pairs")

        return np.array(feature_rows), np.array(labels)


class AIDAJModelTrainer:
    """Train ML models for AI DJ transitions"""

    def __init__(self):
        self.models_dir = MODELS_DIR
        self.models_dir.mkdir(parents=True, exist_ok=True)
        self.scaler = StandardScaler()
        self.models = {}

    def train_transition_model(self, x_train, y_train, x_test, y_test, model_name='transition'):
        """Train a model to predict transition compatibility"""
        print(f"\nTraining {model_name} model...")

        # Normalize features
        x_train_scaled = self.scaler.fit_transform(x_train)
        x_test_scaled = self.scaler.transform(x_test)

        # Try multiple models and pick the best
        models = {
            'random_forest': RandomForestRegressor(
                n_estimators=200,
                max_depth=15,
                min_samples_split=5,
                min_samples_leaf=2,
                random_state=42,
                n_jobs=-1
            ),
            'gradient_boosting': GradientBoostingRegressor(
                n_estimators=150,
                learning_rate=0.1,
                max_depth=7,
                min_samples_split=5,
                random_state=42
            )
        }

        best_model = None
        best_score = -1
        best_name = None

        for model_name_key, model in models.items():
            print(f"  Training {model_name_key}...")
            model.fit(x_train_scaled, y_train)

            # Evaluate
            y_pred = model.predict(x_test_scaled)
            mse = mean_squared_error(y_test, y_pred)
            r2 = r2_score(y_test, y_pred)

            print(f"    MSE: {mse:.6f}, R²: {r2:.4f}")

            if r2 > best_score:
                best_score = r2
                best_model = model
                best_name = model_name_key

        print(f"  Best model: {best_name} (R² = {best_score:.4f})")

        # Save model
        model_path = self.models_dir / f'{model_name}_model.joblib'
        joblib.dump(best_model, model_path)
        print(f"  Saved to {model_path}")

        # Save scaler
        scaler_path = self.models_dir / f'{model_name}_scaler.joblib'
        joblib.dump(self.scaler, scaler_path)

        self.models[model_name] = best_model
        return best_model, best_score

    def train(self, num_pairs: int = 500, test_size: float = 0.2):
        """Train the complete DJ model"""
        print("="*60)
        print("AI DJ Model Training Pipeline")
        print("="*60)

        # Generate training data
        features, labels = TrainingDataGenerator.generate_training_dataset(num_pairs)

        # Split data
        x_train, x_test, y_train, y_test = train_test_split(
            features, labels, test_size=test_size, random_state=42
        )

        print("\nDataset split:")
        print(f"  Training: {len(x_train)} pairs")
        print(f"  Testing: {len(x_test)} pairs")

        # Train transition model
        _, transition_r2 = self.train_transition_model(
            x_train, y_train, x_test, y_test, 'transition'
        )

        # Save training metadata
        metadata = {
            'num_training_pairs': num_pairs,
            'transition_model_r2': float(transition_r2),
            'feature_names': [
                'bpm1', 'energy1', 'bass1', 'mid1', 'treble1', 'mfcc_mean1',
                'mfcc_std1', 'spectral_centroid1', 'zero_crossing_rate1', 'onset_count1',
                'bpm2', 'energy2', 'bass2', 'mid2', 'treble2', 'mfcc_mean2',
                'mfcc_std2', 'spectral_centroid2', 'zero_crossing_rate2', 'onset_count2'
            ]
        }

        metadata_path = self.models_dir / 'training_metadata.json'
        with open(metadata_path, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2)
        print(f"\nMetadata saved to {metadata_path}")

        print("\n" + "="*60)
        print("Training Complete!")
        print("="*60)
        print(f"Models saved in: {self.models_dir}")
        print("Ready to use for AI DJ mixing.")
        print("="*60)


def main():
    """Main training entry point"""
    trainer = AIDAJModelTrainer()

    # Train with 500 song pairs (adjustable)
    trainer.train(num_pairs=500)


if __name__ == '__main__':
    main()
