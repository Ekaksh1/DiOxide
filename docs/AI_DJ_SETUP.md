# AI DJ Engine Setup Guide

## Overview
The AI DJ Engine is a professional audio mixing system that uses machine learning to create seamless transitions between songs. It performs beat matching, EQ adjustments, crossfading, and applies professional DJ effects.

## Features

### Audio Analysis
- **BPM Detection**: Extracts tempo from songs
- **Beat Tracking**: Identifies beat positions and onsets
- **Spectral Analysis**: Analyzes frequency bands (bass, mids, treble)
- **Energy Envelope**: Measures dynamic energy changes
- **MFCC Analysis**: Extracts timbre characteristics

### Mixing Techniques
- **Beat Matching**: Adjusts tempo while preserving pitch
- **3-Band EQ**: Bass, mid, and treble control
- **Crossfading**: Smooth audio transitions
- **Reverb**: Room simulation effects
- **Delay**: Echoing effects with feedback
- **Filter Sweep**: Frequency sweep transitions

### DJ Styles (Presets)

1. **SMOOTH** (Subtle & Musical)
   - Mix Duration: 16 seconds
   - Bass Boost: +2 dB
   - Reverb: 40% wet
   - Delay: 20% wet
   - Best for: Jazz, ambient, downtempo

2. **ENERGETIC** (Punchy & Tight)
   - Mix Duration: 8 seconds
   - Bass Boost: +6 dB
   - Reverb: 20% wet
   - Delay: 10% wet
   - Best for: House, techno, upbeat pop

3. **TECHNICAL** (Complex & Creative)
   - Mix Duration: 12 seconds
   - Bass Boost: +4 dB
   - Reverb: 50% wet
   - Delay: 30% wet
   - Filter Sweep: Enabled
   - Best for: Progressive, deep house, experimental

4. **AMBIENT** (Ethereal & Spacious)
   - Mix Duration: 32 seconds
   - Bass Boost: +1 dB
   - Reverb: 80% wet
   - Delay: 50% wet
   - Best for: Ambient, downtempo, chillout

5. **CLUB** (Energetic & Tight)
   - Mix Duration: 4 seconds
   - Bass Boost: +8 dB
   - Reverb: 15% wet
   - Delay: 5% wet
   - Best for: Club, EDM, high-energy pop

## Installation

### 1. Install Python Dependencies

```bash
pip install -r requirements_ai_dj.txt
pip install librosa[extra]
```

**Note**: First time installation may take a few minutes as dependencies compile. The `librosa[extra]` includes optional audio I/O backends for better format support.

### 2. System Requirements

- Python 3.8+
- 2GB RAM (minimum)
- 500MB disk space for audio files

## Running the Server

### Development Mode
```bash
python ai_dj_server.py
```

Server will start at `http://localhost:5000`

### Production Mode
```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 ai_dj_server:app
```

## API Endpoints

### 1. Health Check
```
GET /health
```

### 2. Analyze Two Songs
```
POST /api/dj/analyze

Request:
{
  "song1_url": "https://...",
  "song2_url": "https://..."
}

Response:
{
  "analysis_id": "uuid",
  "status": "queued",
  "progress": 0,
  "status_url": "/api/dj/analyze/status/uuid"
}
```

### 3. Check Analysis Status
```
GET /api/dj/analyze/status/{analysis_id}

Response:
{
  "analysis_id": "uuid",
  "status": "queued|processing|completed|failed",
  "progress": 85,
  "compatibility_score": 0.85
}
```

### 4. Create AI DJ Mix
```
POST /api/dj/mix

Request:
{
  "song1_url": "https://...",
  "song2_url": "https://...",
  "mix_duration": 8.0,
  "style": "smooth",
  "effects": {
    "bass_boost": 4.0,
    "reverb_amount": 0.3,
    "delay_amount": 0.2
  }
}

Response:
{
  "mix_id": "uuid",
  "status": "queued",
  "progress": 0,
  "status_url": "/api/dj/mix/status/uuid"
}
```

### 5. Check Mix Status
```
GET /api/dj/mix/status/{mix_id}

Response:
{
  "mix_id": "uuid",
  "status": "queued|processing|completed|failed",
  "progress": 85,
  "download_url": "/api/dj/mix/download/uuid"
}
```

### 6. Download Mixed Audio
```
GET /api/dj/mix/download/{mix_id}

Returns: WAV file (44.1kHz, 16-bit stereo)
```

### 7. Get Available Styles
```
GET /api/dj/styles

Response:
{
  "styles": [
    {
      "name": "SMOOTH",
      "value": "smooth",
      "description": "Subtle transitions..."
    },
    ...
  ]
}
```

### 7. Get Effect Presets
```
GET /api/dj/presets

Response:
{
  "smooth": {
    "mix_duration": 16.0,
    "bass_boost": 2.0,
    "reverb_amount": 0.4,
    "delay_amount": 0.2
  },
  ...
}
```

## Integration with React Frontend

### Example: Call AI DJ from React

```javascript
// Call when AI DJ button is clicked
async function mixSongs() {
  const currentSong = getCurrentSongUrl(); // Your current song
  const nextSong = getNextQueueSongUrl();   // Your next song
  
  try {
    // Start mixing
    const response = await fetch('http://localhost:5000/api/dj/mix', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        song1_url: currentSong,
        song2_url: nextSong,
        mix_duration: 8.0,
        style: 'smooth',
        effects: {
          bass_boost: 4.0,
          reverb_amount: 0.3,
          delay_amount: 0.2
        }
      })
    });
    
    const data = await response.json();
    const mixId = data.mix_id;
    
    // Poll for completion
    const pollInterval = setInterval(async () => {
      const statusRes = await fetch(
        `http://localhost:5000/api/dj/mix/status/${mixId}`
      );
      const status = await statusRes.json();
      
      if (status.status === 'completed') {
        clearInterval(pollInterval);
        
        // Play the mixed audio
        const audioUrl = `http://localhost:5000${status.download_url}`;
        playAudio(audioUrl);
      } else if (status.status === 'failed') {
        clearInterval(pollInterval);
        console.error('Mixing failed:', status.error);
      }
    }, 1000);
    
  } catch (error) {
    console.error('Error calling AI DJ:', error);
  }
}
```

## Configuration

### Adjust in `ai_dj_server.py`:

```python
# Maximum audio length (seconds)
MAX_AUDIO_LENGTH = 300  # 5 minutes

# Sample rate (Hz)
SR = 44100  # CD quality

# Upload folder
UPLOAD_FOLDER = './ai_dj_mixes'
```

## Performance Tips

1. **Reduce audio length**: Lower `MAX_AUDIO_LENGTH` for faster processing
2. **Use lower sample rate**: Set `SR = 22050` for faster (lower quality) mixing
3. **Limit effects**: Disable expensive effects in presets for faster mixing
4. **Caching**: Cache analyzed features to avoid re-analyzing the same songs

## Troubleshooting

### Issue: "Failed to download audio"
- Check if URLs are accessible
- Verify CORS headers if using cross-origin URLs
- Check internet connection

### Issue: Slow mixing
- Reduce `MAX_AUDIO_LENGTH`
- Use lower sample rate
- Reduce audio quality

### Issue: Audio quality issues
- Increase sample rate to `SR = 48000`
- Check if input audio files are valid

## Advanced Customization

### Create Custom DJ Style

Edit `ai_dj_backend.py`:

```python
class DJStyle(Enum):
    CUSTOM = "custom"  # Add this

# In DJTransitionOptimizer.predict_transition_params():
elif style == DJStyle.CUSTOM:
    params['mix_duration'] = 10.0
    params['bass_boost'] = 3.5
    params['reverb_amount'] = 0.35
    params['delay_amount'] = 0.25
    params['eq_mode'] = 'balanced'
```

### Modify Effect Parameters

Adjust in `DJTransitionOptimizer.predict_transition_params()`:

```python
params['mix_duration'] = 8.0      # Fade duration (seconds)
params['bass_boost'] = 4.0        # Bass boost (dB)
params['reverb_amount'] = 0.3     # Reverb wet level (0-1)
params['delay_amount'] = 0.2      # Delay wet level (0-1)
params['use_filter_sweep'] = True # Enable filter sweep
```

## License

MIT License - Feel free to use and modify for your project

## Support

For issues or questions, check:
1. API endpoint logs
2. Audio file validity
3. Server connectivity
4. RAM availability
