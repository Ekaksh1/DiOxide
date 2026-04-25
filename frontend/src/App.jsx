import React, { useState, useEffect, useRef } from 'react';
import { Search, Play, Pause, SkipForward, SkipBack, Volume2, Music, Loader2, Sparkles, X, ListMusic, ListPlus, Trash2, LayoutList, GripVertical, Settings, Moon, Sun, Globe, Monitor, VolumeX, Volume1, Menu, Mic2, Eye, EyeOff, ArrowRight, Sliders, Download, Clock, Shuffle, Repeat, Repeat1, BarChart3, TrendingUp, History, WandSparkles } from 'lucide-react';
import './App.css';

const API_MIRRORS = [
  'https://saavn.sumit.co/api/search/songs',
  'https://saavn.dev/api/search/songs',
  'https://jiosaavn-api-sigma.vercel.app/api/search/songs'
];

const AI_DJ_API_BASE = 'http://localhost:5000';

const AI_DJ_STYLE_PRESETS = {
  smooth: { mix_duration: 16, bass_boost: 2, reverb_amount: 0.4, delay_amount: 0.2 },
  energetic: { mix_duration: 8, bass_boost: 6, reverb_amount: 0.2, delay_amount: 0.1 },
  technical: { mix_duration: 12, bass_boost: 4, reverb_amount: 0.5, delay_amount: 0.3 },
  ambient: { mix_duration: 24, bass_boost: 1, reverb_amount: 0.8, delay_amount: 0.5 },
  club: { mix_duration: 4, bass_boost: 8, reverb_amount: 0.15, delay_amount: 0.05 }
};

function App() {
  const [query, setQuery] = useState('');
  const [songs, setSongs] = useState([]);
  const [suggestions, setSuggestions] = useState([]);
  const [queue, setQueue] = useState([]);
  const [isQueueOpen, setIsQueueOpen] = useState(false);
  const [isSettingsOpen, setIsSettingsOpen] = useState(false);
  const [isLyricsOpen, setIsLyricsOpen] = useState(false);
  const [currentView, setCurrentView] = useState('home');
  const [showPassword, setShowPassword] = useState(false);
  const [authLoading, setAuthLoading] = useState(false);
  const [isLoginMode, setIsLoginMode] = useState(false);
  const [theme, setTheme] = useState('dark');
  const [audioQuality, setAudioQuality] = useState('high');
  const [loading, setLoading] = useState(false);
  const [loadingSuggestions, setLoadingSuggestions] = useState(false);
  const [showSuggestions, setShowSuggestions] = useState(false);
  const [isPlaying, setIsPlaying] = useState(false);
  const [currentSong, setCurrentSong] = useState(null);
  const [isTrackTransitionEnabled, setIsTrackTransitionEnabled] = useState(true);
  const [playbackVolume, setPlaybackVolume] = useState(() => {
    const persisted = Number(localStorage.getItem('dioxide-playback-volume'));
    return Number.isFinite(persisted) ? Math.max(0, Math.min(1, persisted)) : 1;
  });
  const [playSequence, setPlaySequence] = useState([]);
  const [currentTrackPosition, setCurrentTrackPosition] = useState(-1);
  const [lyricsLines, setLyricsLines] = useState([]);
  const [lyricsLoading, setLyricsLoading] = useState(false);
  const [lyricsMessage, setLyricsMessage] = useState('');
  const [listeningHistory, setListeningHistory] = useState([]);
  const [recommendedSongs, setRecommendedSongs] = useState([]);
  const [loadingRecommendations, setLoadingRecommendations] = useState(false);
  const [trendingSongs, setTrendingSongs] = useState([]);
  const [searchHistory, setSearchHistory] = useState(() => {
    try {
      const persisted = localStorage.getItem('dioxide-search-history');
      return persisted ? JSON.parse(persisted) : [];
    } catch (error) {
      return [];
    }
  });
  const [progress, setProgress] = useState(0);
  const [currentTime, setCurrentTime] = useState(0);
  const [currentDuration, setCurrentDuration] = useState(0);
  const [hoverProgress, setHoverProgress] = useState(null);
  const [playbackRate, setPlaybackRate] = useState(() => {
    const persisted = Number(localStorage.getItem('dioxide-playback-rate'));
    return Number.isFinite(persisted) && persisted > 0 ? persisted : 1;
  });
  const [repeatMode, setRepeatMode] = useState(() => localStorage.getItem('dioxide-repeat-mode') || 'off');
  const [shuffleEnabled, setShuffleEnabled] = useState(() => localStorage.getItem('dioxide-shuffle-enabled') === 'true');
  const [crossfadeDuration, setCrossfadeDuration] = useState(() => {
    const persisted = Number(localStorage.getItem('dioxide-crossfade-duration'));
    return Number.isFinite(persisted) && persisted >= 0.5 ? persisted : 1;
  });

  // AI DJ State
  const [isAIDJModalOpen, setIsAIDJModalOpen] = useState(false);
  const [aiDJEnabled, setAIDJEnabled] = useState(() => localStorage.getItem('dioxide-ai-dj-enabled') === 'true');
  const [aiDJAnalyzing, setAIDJAnalyzing] = useState(false);
  const [aiDJMixing, setAIDJMixing] = useState(false);
  const [aiDJProgress, setAIDJProgress] = useState(0);
  const [aiDJMixDuration, setAIDJMixDuration] = useState(8);
  const [aiDJStyle, setAIDJStyle] = useState('smooth');
  const [aiDJEffects, setAIDJEffects] = useState({
    bass_boost: 4.0,
    reverb_amount: 0.3,
    delay_amount: 0.2
  });
  const [aiDJAnalysis, setAIDJAnalysis] = useState(null);
  const [aiDJMixes, setAIDJMixes] = useState([]);

  const audioRef = useRef(null);
  const searchTimeout = useRef(null);
  const searchContainerRef = useRef(null);
  const transitionIntervalRef = useRef(null);
  const aiDJAnalysisPollRef = useRef(null);
  const aiDJPollRef = useRef(null);
  const progressTrackRef = useRef(null);

  // Click outside to close results
  useEffect(() => {
    const handleClickOutside = (event) => {
      if (searchContainerRef.current && !searchContainerRef.current.contains(event.target)) {
        setShowSuggestions(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  useEffect(() => {
    localStorage.setItem('dioxide-playback-volume', String(playbackVolume));
  }, [playbackVolume]);

  useEffect(() => {
    localStorage.setItem('dioxide-playback-rate', String(playbackRate));
  }, [playbackRate]);

  useEffect(() => {
    localStorage.setItem('dioxide-repeat-mode', repeatMode);
  }, [repeatMode]);

  useEffect(() => {
    localStorage.setItem('dioxide-shuffle-enabled', String(shuffleEnabled));
  }, [shuffleEnabled]);

  useEffect(() => {
    localStorage.setItem('dioxide-crossfade-duration', String(crossfadeDuration));
  }, [crossfadeDuration]);

  useEffect(() => {
    localStorage.setItem('dioxide-search-history', JSON.stringify(searchHistory.slice(0, 8)));
  }, [searchHistory]);

  useEffect(() => {
    localStorage.setItem('dioxide-ai-dj-enabled', String(aiDJEnabled));
  }, [aiDJEnabled]);

  useEffect(() => {
    const preset = AI_DJ_STYLE_PRESETS[aiDJStyle];
    if (!preset) return;
    setAIDJMixDuration(preset.mix_duration);
    setAIDJEffects({
      bass_boost: preset.bass_boost,
      reverb_amount: preset.reverb_amount,
      delay_amount: preset.delay_amount
    });
  }, [aiDJStyle]);

  useEffect(() => {
    const fetchTrending = async () => {
      let results = [];
      for (const mirror of API_MIRRORS) {
        try {
          const response = await fetch(`${mirror}?query=${encodeURIComponent('trending songs india')}`);
          if (!response.ok) continue;
          const data = await response.json();
          const parsed = data.data?.results || data.data || [];
          if (Array.isArray(parsed) && parsed.length > 0) {
            results = parsed.slice(0, 8);
            break;
          }
        } catch (error) {
          console.error('Trending fetch failed:', error);
        }
      }
      setTrendingSongs(results);
    };

    fetchTrending();
  }, []);


  // Debounced Search for Suggestions
  useEffect(() => {
    if (searchTimeout.current) clearTimeout(searchTimeout.current);

    if (query.trim().length > 2) {
      setLoadingSuggestions(true);
      setShowSuggestions(true);
      searchTimeout.current = setTimeout(async () => {
        let success = false;
        for (const mirror of API_MIRRORS) {
          try {
            const response = await fetch(`${mirror}?query=${encodeURIComponent(query)}`);
            if (!response.ok) continue;
            const data = await response.json();
            const results = data.data?.results || data.data || [];
            if (Array.isArray(results) && results.length > 0) {
              setSuggestions(results.slice(0, 10));
              success = true;
              break;
            }
          } catch (error) {
            console.error(`Mirror ${mirror} failed:`, error);
          }
        }
        if (!success) setSuggestions([]);
        setLoadingSuggestions(false);
      }, 400);
    } else {
      setSuggestions([]);
      setShowSuggestions(false);
      setLoadingSuggestions(false);
    }

    return () => clearTimeout(searchTimeout.current);
  }, [query]);

  // Search songs from API
  const [isAISearch, setIsAISearch] = useState(false);

  // AI Semantic Mapping - Translates vibes into optimized search queries
  const processAIIntent = (rawQuery) => {
    const q = rawQuery.toLowerCase().trim();
    
    // Stop words or phrases that trigger "AI Mode"
    const aiTriggers = ['feeling', 'play', 'show me', 'music for', 'vibe', 'mood', 'like', 'similar to', 'searching for'];
    const hasTrigger = aiTriggers.some(t => q.includes(t));
    
    if (q.split(' ').length > 2 || hasTrigger) {
      setIsAISearch(true);
      
      // Smart transformations - remove fluff but keep core entities
      let transformed = q
        .replace(/\b(i want to hear|i want to play|can you play|play|show me|music for|vibe|mood|songs like|similar to|searching for|the song|the track)\b/g, '')
        .replace(/\b(please|kindly|hey dioxide)\b/g, '')
        .trim();

      // Ensure common artist names aren't stripped if they are part of a vibe request
      // But also don't over-optimize if it looks like a direct song/artist search
      
      // Add context based on keywords
      if (q.includes('gym') || q.includes('workout')) transformed += ' motivation';
      if (q.includes('chill') || q.includes('sleep') || q.includes('study')) transformed += ' lofi';
      if (q.includes('party') || q.includes('dance')) transformed += ' remix';
      
      return transformed || q;
    }
    
    setIsAISearch(false);
    return rawQuery;
  };

  const handleAuth = (e) => {
    e.preventDefault();
    setAuthLoading(true);
    setTimeout(() => {
      setAuthLoading(false);
      setCurrentView('home');
    }, 1500);
  };

  const searchSongs = async (e, searchQuery) => {
    if (e) e.preventDefault();
    const rawInput = searchQuery || query;
    if (!rawInput) return;

    setSearchHistory((prev) => {
      const cleaned = rawInput.trim();
      if (!cleaned) return prev;
      return [cleaned, ...prev.filter((entry) => entry.toLowerCase() !== cleaned.toLowerCase())].slice(0, 8);
    });

    const finalQuery = processAIIntent(rawInput);
    setLoading(true);
    setShowSuggestions(false);

    let success = false;
    for (const mirror of API_MIRRORS) {
      try {
        const response = await fetch(`${mirror}?query=${encodeURIComponent(finalQuery)}`);
        if (!response.ok) continue;
        const data = await response.json();
        const results = data.data?.results || data.data || [];
        if (Array.isArray(results) && results.length > 0) {
          setSongs(results);
          success = true;
          break;
        }
      } catch (error) {
        console.error(`Main Search Mirror ${mirror} failed:`, error);
      }
    }

    if (!success) {
      setSongs([]);
      // If still not found, try a very broad search on the last mirror
      try {
        const fallbackRes = await fetch(`${API_MIRRORS[1]}?query=${encodeURIComponent(rawInput)}`);
        const fallbackData = await fallbackRes.json();
        const fallbackResults = fallbackData.data?.results || fallbackData.data || [];
        setSongs(Array.isArray(fallbackResults) ? fallbackResults : []);
      } catch (fallbackError) {
        console.error('Fallback search failed', fallbackError);
      }
    }
    setLoading(false);
  };

  const fetchRecommendedSongs = React.useCallback(async (history) => {
    setLoadingRecommendations(true);

    const recentHistory = history.slice(-3).reverse();
    const artistSeed = recentHistory.map((track) => track?.artists?.primary?.[0]?.name).find(Boolean);
    const songSeed = recentHistory.map((track) => track?.name).find(Boolean);
    const fallbackSeed = 'top hits';
    const seedQuery = artistSeed || songSeed || fallbackSeed;

    let fetched = [];
    for (const mirror of API_MIRRORS) {
      try {
        const response = await fetch(`${mirror}?query=${encodeURIComponent(seedQuery)}`);
        if (!response.ok) continue;
        const data = await response.json();
        const results = data.data?.results || data.data || [];
        if (Array.isArray(results) && results.length > 0) {
          fetched = results;
          break;
        }
      } catch (error) {
        console.error(`Recommendation mirror ${mirror} failed:`, error);
      }
    }

    const seen = new Set();
    const listenedIds = new Set(history.map((track) => track.id));
    const deduped = fetched.filter((song) => {
      if (!song?.id || seen.has(song.id) || listenedIds.has(song.id)) return false;
      seen.add(song.id);
      return true;
    }).slice(0, 12);

    setRecommendedSongs(deduped);
    setLoadingRecommendations(false);
  }, []);

  const normalizeTrackMetadata = React.useCallback((value = '') => {
    return value
      .replace(/&amp;/gi, '&')
      .replace(/&#039;|&apos;/gi, "'")
      .replace(/&quot;/gi, '"')
      .replace(/\([^)]*\)|\[[^\]]*\]/g, '')
      .replace(/\b(feat\.?|ft\.?)\b.*$/i, '')
      .replace(/[-–|].*$/g, '')
      .trim();
  }, []);

  const extractCleanLyrics = React.useCallback((rawLyrics = '') => {
    return rawLyrics
      .replace(/\r/g, '')
      .split('\n')
      .map((line) => line.replace(/^\s*\[[^\]]+\]\s*/, '').trim())
      .filter(Boolean);
  }, []);

  useEffect(() => {
    let cancelled = false;

    const fetchLyricsForCurrentSong = async () => {
      if (!currentSong) {
        setLyricsLines([]);
        setLyricsMessage('Play a song to see lyrics.');
        setLyricsLoading(false);
        return;
      }

      const artistName = normalizeTrackMetadata(currentSong?.artists?.primary?.[0]?.name || '');
      const trackName = normalizeTrackMetadata(currentSong?.name || '');

      if (!artistName || !trackName) {
        setLyricsLines([]);
        setLyricsMessage('No lyrics available for this track yet.');
        return;
      }

      setLyricsLoading(true);
      setLyricsLines([]);
      setLyricsMessage('Fetching lyrics...');

      const lyricFetchers = [
        async () => {
          const response = await fetch(`https://lrclib.net/api/get?artist_name=${encodeURIComponent(artistName)}&track_name=${encodeURIComponent(trackName)}`);
          if (!response.ok) return [];
          const data = await response.json();
          return extractCleanLyrics(data?.plainLyrics || data?.syncedLyrics || '');
        },
        async () => {
          const response = await fetch(`https://lrclib.net/api/search?artist_name=${encodeURIComponent(artistName)}&track_name=${encodeURIComponent(trackName)}`);
          if (!response.ok) return [];
          const data = await response.json();
          if (!Array.isArray(data) || data.length === 0) return [];
          const bestMatch = data[0];
          return extractCleanLyrics(bestMatch?.plainLyrics || bestMatch?.syncedLyrics || '');
        },
        async () => {
          const response = await fetch(`https://api.lyrics.ovh/v1/${encodeURIComponent(artistName)}/${encodeURIComponent(trackName)}`);
          if (!response.ok) return [];
          const data = await response.json();
          return extractCleanLyrics(data?.lyrics || '');
        }
      ];

      let fetchedLyrics = [];
      for (const fetcher of lyricFetchers) {
        try {
          const lines = await fetcher();
          if (lines.length > 0) {
            fetchedLyrics = lines;
            break;
          }
        } catch (error) {
          console.error('Lyrics source failed:', error);
        }
      }

      if (cancelled) return;

      if (fetchedLyrics.length > 0) {
        setLyricsLines(fetchedLyrics);
        setLyricsMessage('');
      } else {
        setLyricsLines([]);
        setLyricsMessage('No lyrics available for this track yet.');
      }

      setLyricsLoading(false);
    };

    fetchLyricsForCurrentSong();

    return () => {
      cancelled = true;
    };
  }, [currentSong, normalizeTrackMetadata, extractCleanLyrics]);

  // Queue Management
  const addToQueue = (song) => {
    setQueue(prev => [...prev, song]);
  };

  const removeFromQueue = (id) => {
    setQueue(prev => prev.filter(s => s.id !== id));
  };

  const [draggedIndex, setDraggedIndex] = useState(null);

  const handleDragStart = (e, index) => {
    setDraggedIndex(index);
    e.dataTransfer.effectAllowed = 'move';
    e.target.style.opacity = '0.4';
  };

  const handleDragEnd = (e) => {
    e.target.style.opacity = '1';
    setDraggedIndex(null);
  };

  const handleDragOver = (e, index) => {
    e.preventDefault();
  };

  const handleDrop = (e, targetIndex) => {
    e.preventDefault();
    if (draggedIndex === null || draggedIndex === targetIndex) return;
    const newQueue = [...queue];
    const draggedItem = newQueue[draggedIndex];
    newQueue.splice(draggedIndex, 1);
    newQueue.splice(targetIndex, 0, draggedItem);
    setQueue(newQueue);
    setDraggedIndex(null);
  };

  const togglePlay = React.useCallback(() => {
    if (audioRef.current) {
      if (isPlaying) {
        audioRef.current.pause();
      } else {
        audioRef.current.play().catch(e => console.error("Playback failed", e));
      }
      setIsPlaying(!isPlaying);
    }
  }, [isPlaying]);

  const applyFadeInTransition = React.useCallback((targetVolume) => {
    if (!audioRef.current) return;

    if (transitionIntervalRef.current) {
      clearInterval(transitionIntervalRef.current);
      transitionIntervalRef.current = null;
    }

    const safeTarget = Number.isFinite(targetVolume) ? Math.max(0, Math.min(1, targetVolume)) : 1;
    const totalSteps = Math.max(8, Math.round(crossfadeDuration * 12));
    const stepDuration = Math.max(40, Math.round((crossfadeDuration * 1000) / totalSteps));
    let step = 0;

    audioRef.current.volume = 0;
    transitionIntervalRef.current = setInterval(() => {
      if (!audioRef.current) return;
      step += 1;
      const nextVolume = (safeTarget / totalSteps) * step;
      audioRef.current.volume = Math.min(safeTarget, nextVolume);

      if (step >= totalSteps) {
        clearInterval(transitionIntervalRef.current);
        transitionIntervalRef.current = null;
        audioRef.current.volume = safeTarget;
      }
    }, stepDuration);
  }, [crossfadeDuration]);

  useEffect(() => {
    return () => {
      if (transitionIntervalRef.current) {
        clearInterval(transitionIntervalRef.current);
        transitionIntervalRef.current = null;
      }
    };
  }, []);

  const handlePlaySong = React.useCallback((song, options = {}) => {
    const { withTransition = false, fromNavigation = false } = options;

    if (!song.downloadUrl || song.downloadUrl.length === 0) {
      alert('No streamable link found for this track.');
      return;
    }

    const downloadUrl = song.downloadUrl[song.downloadUrl.length - 1].url;
    
    if (currentSong?.id === song.id) {
      togglePlay();
    } else {
      if (!fromNavigation) {
        setPlaySequence((prev) => {
          const branch = currentTrackPosition >= 0 ? prev.slice(0, currentTrackPosition + 1) : prev;
          const next = [...branch, song].slice(-100);
          setCurrentTrackPosition(next.length - 1);
          return next;
        });
      }

      setListeningHistory((prev) => {
        const deduped = prev.filter((item) => item.id !== song.id);
        return [...deduped, song].slice(-20);
      });
      setCurrentSong({
        ...song,
        url: downloadUrl,
        image: song.image[song.image.length - 1].url
      });
      setIsPlaying(true);
      if (audioRef.current) {
        if (transitionIntervalRef.current) {
          clearInterval(transitionIntervalRef.current);
          transitionIntervalRef.current = null;
        }

        audioRef.current.src = downloadUrl;
        audioRef.current.load();
        audioRef.current.play().catch(err => {
          console.error('Playback failed:', err);
        });

        if (withTransition && isTrackTransitionEnabled) {
          applyFadeInTransition(playbackVolume);
        } else {
          audioRef.current.volume = playbackVolume;
        }
      }
    }
  }, [currentSong, togglePlay, currentTrackPosition, isTrackTransitionEnabled, applyFadeInTransition, playbackVolume]);

  useEffect(() => {
    fetchRecommendedSongs(listeningHistory);
  }, [listeningHistory, fetchRecommendedSongs]);

  const playNextFromQueue = React.useCallback(() => {
    if (queue.length > 0) {
      const nextSong = queue[0];
      setQueue(prev => prev.slice(1));
      handlePlaySong(nextSong, { withTransition: isTrackTransitionEnabled });
    }
  }, [queue, handlePlaySong, isTrackTransitionEnabled]);

  const getActiveList = React.useCallback(() => {
    if (songs.length > 0) return songs;
    if (recommendedSongs.length > 0) return recommendedSongs;
    if (trendingSongs.length > 0) return trendingSongs;
    return [];
  }, [songs, recommendedSongs, trendingSongs]);

  const getRandomTrackFromList = React.useCallback((list, currentId) => {
    if (!Array.isArray(list) || list.length === 0) return null;
    if (list.length === 1) return list[0];
    const candidates = list.filter((track) => track.id !== currentId);
    if (candidates.length === 0) return list[0];
    return candidates[Math.floor(Math.random() * candidates.length)];
  }, []);

  const handleNextTrack = React.useCallback(() => {
    if (queue.length > 0) {
      const nextSong = queue[0];
      setQueue((prev) => prev.slice(1));
      handlePlaySong(nextSong, { withTransition: isTrackTransitionEnabled });
      return;
    }

    if (currentTrackPosition >= 0 && currentTrackPosition < playSequence.length - 1) {
      const nextSong = playSequence[currentTrackPosition + 1];
      setCurrentTrackPosition((prev) => prev + 1);
      handlePlaySong(nextSong, { withTransition: isTrackTransitionEnabled, fromNavigation: true });
      return;
    }

    const activeList = getActiveList();
    if (!currentSong || activeList.length === 0) return;

    if (shuffleEnabled) {
      const randomSong = getRandomTrackFromList(activeList, currentSong.id);
      if (randomSong) {
        handlePlaySong(randomSong, { withTransition: isTrackTransitionEnabled });
      }
      return;
    }

    const currentIndex = activeList.findIndex((song) => song.id === currentSong.id);
    if (currentIndex === -1) return;
    const wraps = repeatMode === 'all';
    const nextIndex = currentIndex + 1;
    if (nextIndex >= activeList.length && !wraps) return;
    const nextSong = activeList[nextIndex % activeList.length];
    handlePlaySong(nextSong, { withTransition: isTrackTransitionEnabled });
  }, [queue, currentTrackPosition, playSequence, currentSong, handlePlaySong, isTrackTransitionEnabled, getActiveList, shuffleEnabled, getRandomTrackFromList, repeatMode]);

  const handlePreviousTrack = React.useCallback(() => {
    if (audioRef.current && audioRef.current.currentTime > 5) {
      audioRef.current.currentTime = 0;
      return;
    }

    if (currentTrackPosition > 0 && playSequence.length > 0) {
      const previousSong = playSequence[currentTrackPosition - 1];
      setCurrentTrackPosition((prev) => prev - 1);
      handlePlaySong(previousSong, { withTransition: false, fromNavigation: true });
      return;
    }

    const activeList = getActiveList();
    if (!currentSong || activeList.length === 0) return;

    if (shuffleEnabled) {
      const randomSong = getRandomTrackFromList(activeList, currentSong.id);
      if (randomSong) {
        handlePlaySong(randomSong, { withTransition: false });
      }
      return;
    }

    const currentIndex = activeList.findIndex((song) => song.id === currentSong.id);
    if (currentIndex === -1) return;
    const previousIndex = (currentIndex - 1 + activeList.length) % activeList.length;
    handlePlaySong(activeList[previousIndex], { withTransition: false });
  }, [currentTrackPosition, playSequence, currentSong, handlePlaySong, getActiveList, shuffleEnabled, getRandomTrackFromList]);

  const handleTrackEnd = React.useCallback(() => {
    setIsPlaying(false);
    setProgress(0);

    if (repeatMode === 'one' && currentSong) {
      handlePlaySong(currentSong, { withTransition: false, fromNavigation: true });
      return;
    }

    if (queue.length > 0) {
      playNextFromQueue();
      return;
    }

    const activeList = getActiveList();
    if (!currentSong || activeList.length === 0) return;

    if (shuffleEnabled) {
      const randomSong = getRandomTrackFromList(activeList, currentSong.id);
      if (randomSong) {
        handlePlaySong(randomSong, { withTransition: isTrackTransitionEnabled });
      }
      return;
    }

    const currentIndex = activeList.findIndex((song) => song.id === currentSong.id);
    if (currentIndex === -1) return;

    const nextIndex = currentIndex + 1;
    if (nextIndex >= activeList.length && repeatMode !== 'all') return;

    const nextSong = activeList[nextIndex % activeList.length];
    handlePlaySong(nextSong, { withTransition: isTrackTransitionEnabled });
  }, [repeatMode, currentSong, queue.length, playNextFromQueue, getActiveList, shuffleEnabled, getRandomTrackFromList, handlePlaySong, isTrackTransitionEnabled]);

  // AI DJ Functions
  const getSongUrl = (song) => {
    if (!song) return '';
    
    // Try direct URL first
    if (typeof song.url === 'string' && song.url.length > 0) return song.url;
    
    // Try downloadUrl array (JioSaavn format)
    if (Array.isArray(song.downloadUrl) && song.downloadUrl.length > 0) {
      // Get highest quality (last in array usually)
      for (let i = song.downloadUrl.length - 1; i >= 0; i--) {
        const urlObj = song.downloadUrl[i];
        if (urlObj && urlObj.url && typeof urlObj.url === 'string') {
          return urlObj.url;
        }
      }
    }
    
    // Fallback: try other potential URL fields
    if (song.link && typeof song.link === 'string') return song.link;
    if (song.media && typeof song.media === 'string') return song.media;
    
    return '';
  };

  const analyzeForMixing = React.useCallback(async () => {
    if (!currentSong || queue.length === 0) {
      alert('Need a current song and next song in queue');
      return;
    }

    try {
      if (aiDJAnalysisPollRef.current) {
        clearInterval(aiDJAnalysisPollRef.current);
        aiDJAnalysisPollRef.current = null;
      }

      setAIDJAnalyzing(true);
      setAIDJAnalysis(null);
      setAIDJProgress(0);

      const response = await fetch(`${AI_DJ_API_BASE}/api/dj/analyze`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          song1_url: getSongUrl(currentSong),
          song2_url: getSongUrl(queue[0])
        })
      });

      if (!response.ok) {
        const payload = await response.json().catch(() => ({}));
        throw new Error(payload.error || 'Analysis failed');
      }
      const data = await response.json();
      const analysisId = data.analysis_id;

      aiDJAnalysisPollRef.current = setInterval(async () => {
        try {
          const statusRes = await fetch(`${AI_DJ_API_BASE}/api/dj/analyze/status/${analysisId}`);
          const status = await statusRes.json();

          if (status.status === 'queued' || status.status === 'processing') {
            setAIDJProgress(status.progress || 10);
          } else if (status.status === 'completed') {
            clearInterval(aiDJAnalysisPollRef.current);
            aiDJAnalysisPollRef.current = null;
            setAIDJAnalysis(status);
            setAIDJProgress(100);
            setAIDJAnalyzing(false);
          } else if (status.status === 'failed') {
            clearInterval(aiDJAnalysisPollRef.current);
            aiDJAnalysisPollRef.current = null;
            setAIDJAnalyzing(false);
            throw new Error(status.error || 'Analysis failed');
          }
        } catch (pollError) {
          console.error('Analysis polling error:', pollError);
          if (aiDJAnalysisPollRef.current) {
            clearInterval(aiDJAnalysisPollRef.current);
            aiDJAnalysisPollRef.current = null;
          }
          setAIDJAnalyzing(false);
          const errorMsg = pollError.message || 'Analysis failed';
          let helpText = '';

          if (errorMsg.includes('Failed to download')) {
            helpText = '\n\nTip: The song URLs from the search results might not have valid audio. Try searching for different songs.';
          } else if (errorMsg.includes('Format not recognised')) {
            helpText = '\n\nTip: The audio format is not supported. Try different songs from the search results.';
          }

          alert(`Failed to analyze songs. Make sure AI DJ server is running on ${AI_DJ_API_BASE}.\n\nDetails: ${errorMsg}${helpText}`);
        }
      }, 1000);
    } catch (error) {
      console.error('Analysis error:', error);
      setAIDJAnalyzing(false);
      const errorMsg = error.message || 'Analysis failed';
      let helpText = '';
      
      if (errorMsg.includes('Failed to download')) {
        helpText = '\n\nTip: The song URLs from the search results might not have valid audio. Try searching for different songs.';
      } else if (errorMsg.includes('Format not recognised')) {
        helpText = '\n\nTip: The audio format is not supported. Try different songs from the search results.';
      }
      
      alert(`Failed to analyze songs. Make sure AI DJ server is running on ${AI_DJ_API_BASE}.\n\nDetails: ${errorMsg}${helpText}`);
    }
  }, [currentSong, queue]);

  const startAIDJMix = React.useCallback(async () => {
    if (!currentSong || queue.length === 0) {
      alert('Need a current song and next song in queue');
      return;
    }

    try {
      setAIDJMixing(true);
      setAIDJProgress(0);

      const response = await fetch(`${AI_DJ_API_BASE}/api/dj/mix`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          song1_url: getSongUrl(currentSong),
          song2_url: getSongUrl(queue[0]),
          mix_duration: aiDJMixDuration,
          style: aiDJStyle,
          effects: aiDJEffects
        })
      });

      if (!response.ok) {
        const payload = await response.json().catch(() => ({}));
        throw new Error(payload.error || 'Mixing request failed');
      }
      const data = await response.json();
      const mixId = data.mix_id;

      // Poll for completion
      aiDJPollRef.current = setInterval(async () => {
        try {
          const statusRes = await fetch(`${AI_DJ_API_BASE}/api/dj/mix/status/${mixId}`);
          const status = await statusRes.json();

          if (status.status === 'queued' || status.status === 'processing') {
            setAIDJProgress(status.progress || 50);
          } else if (status.status === 'completed') {
            clearInterval(aiDJPollRef.current);
            aiDJPollRef.current = null;
            setAIDJProgress(100);
            
            // Save to mix history
            setAIDJMixes(prev => [...prev, {
              id: mixId,
              currentSong: currentSong.name,
              nextSong: queue[0].name,
              style: aiDJStyle,
              duration: aiDJMixDuration,
              timestamp: new Date(),
              downloadUrl: `${AI_DJ_API_BASE}${status.download_url}`
            }]);

            // Play the mix
            setTimeout(() => {
              const audioUrl = `${AI_DJ_API_BASE}${status.download_url}`;
              audioRef.current.src = audioUrl;
              audioRef.current.play();
              setIsPlaying(true);
              setAIDJMixing(false);
              setIsAIDJModalOpen(false);
            }, 500);
          } else if (status.status === 'failed') {
            clearInterval(aiDJPollRef.current);
            aiDJPollRef.current = null;
            setAIDJMixing(false);
            alert('Mixing failed: ' + status.error);
          }
        } catch (error) {
          console.error('Status polling error:', error);
        }
      }, 1000);

    } catch (error) {
      console.error('Mixing error:', error);
      alert('Failed to start mixing: ' + error.message);
      setAIDJMixing(false);
    }
  }, [currentSong, queue, aiDJMixDuration, aiDJStyle, aiDJEffects]);

  useEffect(() => {
    if (audioRef.current && !transitionIntervalRef.current) {
      audioRef.current.volume = playbackVolume;
    }
  }, [playbackVolume]);

  useEffect(() => {
    if (audioRef.current) {
      audioRef.current.playbackRate = playbackRate;
    }
  }, [playbackRate, currentSong]);

  useEffect(() => {
    return () => {
      if (aiDJAnalysisPollRef.current) {
        clearInterval(aiDJAnalysisPollRef.current);
        aiDJAnalysisPollRef.current = null;
      }
      if (aiDJPollRef.current) {
        clearInterval(aiDJPollRef.current);
        aiDJPollRef.current = null;
      }
    };
  }, []);

  // Update progress
  useEffect(() => {
    const audio = audioRef.current;
    if (!audio) return;

    const handleTimeUpdate = () => {
      setCurrentTime(audio.currentTime);
      setProgress((audio.currentTime / audio.duration) * 100);
    };

    const handleLoadedMetadata = () => {
      setCurrentDuration(audio.duration);
    };

    const handleEnded = () => {
      handleTrackEnd();
    };

    const handleError = () => {
      console.error('Audio failed to load');
      setIsPlaying(false);
    };

    audio.addEventListener('timeupdate', handleTimeUpdate);
    audio.addEventListener('loadedmetadata', handleLoadedMetadata);
    audio.addEventListener('ended', handleEnded);
    audio.addEventListener('error', handleError);

    return () => {
      audio.removeEventListener('timeupdate', handleTimeUpdate);
      audio.removeEventListener('loadedmetadata', handleLoadedMetadata);
      audio.removeEventListener('ended', handleEnded);
      audio.removeEventListener('error', handleError);
    };
  }, [queue, handlePlaySong, handleTrackEnd]);

  useEffect(() => {
    const handleKeyDown = (event) => {
      const targetTag = event.target?.tagName?.toLowerCase();
      if (targetTag === 'input' || targetTag === 'textarea') return;

      if (event.code === 'Space') {
        event.preventDefault();
        togglePlay();
      }

      if (event.code === 'ArrowRight' && event.shiftKey) {
        event.preventDefault();
        handleNextTrack();
      }

      if (event.code === 'ArrowLeft' && event.shiftKey) {
        event.preventDefault();
        handlePreviousTrack();
      }

      if (event.code === 'KeyL' && event.shiftKey) {
        event.preventDefault();
        setIsLyricsOpen((prev) => !prev);
      }

      if (event.code === 'KeyQ' && event.shiftKey) {
        event.preventDefault();
        setIsQueueOpen((prev) => !prev);
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [togglePlay, handleNextTrack, handlePreviousTrack]);

  const handleSeek = (e) => {
    if (!audioRef.current?.duration) return;
    const seekTime = (e.target.value / 100) * audioRef.current.duration;
    audioRef.current.currentTime = seekTime;
    setProgress(e.target.value);
  };

  const handleProgressHover = (event) => {
    if (!audioRef.current?.duration || !progressTrackRef.current) return;
    const rect = progressTrackRef.current.getBoundingClientRect();
    const ratio = Math.max(0, Math.min(1, (event.clientX - rect.left) / rect.width));
    setHoverProgress({
      left: ratio * 100,
      time: audioRef.current.duration * ratio
    });
  };

  const handleProgressLeave = () => {
    setHoverProgress(null);
  };

  const cycleRepeatMode = () => {
    setRepeatMode((prev) => {
      if (prev === 'off') return 'all';
      if (prev === 'all') return 'one';
      return 'off';
    });
  };

  const formatTime = (time) => {
    if (isNaN(time)) return '0:00';
    const minutes = Math.floor(time / 60);
    const seconds = Math.floor(time % 60);
    return `${minutes}:${seconds.toString().padStart(2, '0')}`;
  };

  return (
    <div className={`app-container ${currentView === 'login' ? 'login-active' : ''} ${currentView === 'settings' ? 'settings-active' : ''}`}>
      {currentView === 'home' && (
        <>
          <div className="side-ribbon">
            <button className={`ribbon-btn ${isQueueOpen ? 'active' : ''}`} onClick={() => setIsQueueOpen(!isQueueOpen)} title="Queue">
              <ListMusic size={24} />
            </button>
            <button className={`ribbon-btn ${isLyricsOpen ? 'active' : ''}`} onClick={() => setIsLyricsOpen(!isLyricsOpen)} title="Lyrics">
              <Mic2 size={24} />
            </button>
            <button type="button" className={`ribbon-btn ai-dj-ribbon-btn ${isAIDJModalOpen ? 'active' : ''} ${!aiDJEnabled ? 'disabled' : ''}`} onClick={() => aiDJEnabled && setIsAIDJModalOpen(!isAIDJModalOpen)} title={aiDJEnabled ? "AI DJ (Active)" : "AI DJ (Disabled - Enable in Settings)"} disabled={!aiDJEnabled}>
              <Sparkles size={24} />
            </button>
          </div>

          <header className="header">
            <div className="logo-container">
              <h1 className="title">DiOxide</h1>
            </div>
            
            <form className="search-container omnibox" onSubmit={searchSongs} ref={searchContainerRef}>
              <div className={`search-input-wrapper ${isAISearch ? 'ai-active' : ''}`}>
                {isAISearch ? (
                  <Sparkles className="icon-left ai-sparkle-fixed" size={20} />
                ) : (
                  <Search className="icon-left" size={20} />
                )}
                <input
                  type="text"
                  className="search-input"
                  placeholder="Tell me a vibe or search for a song..."
                  value={query}
                  onChange={(e) => {
                    const val = e.target.value;
                    setQuery(val);
                    // Real-time AI detection
                    const aiTriggers = ['feeling', 'play', 'show me', 'music for', 'vibe', 'mood', 'like'];
                    setIsAISearch(val.split(' ').length > 2 || aiTriggers.some(t => val.toLowerCase().includes(t)));
                  }}
                  onFocus={() => setShowSuggestions(true)}
                />
                {query && (
                  <div className="icon-right-group">
                    <button type="button" className="clear-btn" onClick={() => { setQuery(''); setIsAISearch(false); }}>
                      <X size={18} />
                    </button>
                    <div className="divider"></div>
                    <Music size={18} className="secondary-icon" />
                  </div>
                )}
              </div>
              
              {showSuggestions && (
                <div className="omnibox-dropdown">
                  <div className="dropdown-nav">
                    <div className="nav-group">
                      <button className="nav-btn">↑</button>
                      <button className="nav-btn">↓</button>
                      <span className="nav-label">Navigate</span>
                    </div>
                    <div className="nav-group">
                      <span className="nav-key">Enter</span>
                      <span className="nav-label">Search</span>
                    </div>
                  </div>

                  <div className="dropdown-scroll">
                    {loadingSuggestions ? (
                      <div className="dropdown-item searching">
                        <Loader2 className="animate-spin" size={18} />
                        <span>Searching...</span>
                      </div>
                    ) : suggestions.length > 0 ? (
                      <div className="section-group">
                        {suggestions.slice(0, 6).map((item) => (
                          <div key={`res-${item.id}`} className="dropdown-item result" onClick={() => { setQuery(item.name); searchSongs(null, item.name); }}>
                            <img src={item.image[0].url} alt="" className="result-thumb" />
                            <div className="item-info">
                              <span className="result-name">{item.name}</span>
                              <span className="result-meta">Song • {item.artists.primary[0]?.name}</span>
                            </div>
                            <button 
                              className="add-btn" 
                              onClick={(e) => { e.stopPropagation(); addToQueue(item); }}
                              title="Add to Queue"
                            >
                              <ListPlus size={16} />
                            </button>
                          </div>
                        ))}
                      </div>
                    ) : searchHistory.length > 0 ? (
                      <div className="section-group">
                        <div className="search-history-header">
                          <span><History size={14} /> Recent searches</span>
                          <button type="button" className="clear-history-btn" onClick={() => setSearchHistory([])}>Clear</button>
                        </div>
                        {searchHistory.map((entry) => (
                          <div key={entry} className="dropdown-item result" onClick={() => { setQuery(entry); searchSongs(null, entry); }}>
                            <History size={16} />
                            <div className="item-info">
                              <span className="result-name">{entry}</span>
                              <span className="result-meta">Recent query</span>
                            </div>
                          </div>
                        ))}
                      </div>
                    ) : (
                      <div className="dropdown-item no-results">
                        <span>No results found</span>
                      </div>
                    )}
                  </div>
                </div>
              )}
            </form>

            <div className="auth-group">
              <button className="avatar-btn" onClick={() => setCurrentView('login')} title="User Profile">
                <img 
                  src="https://api.dicebear.com/7.x/avataaars/svg?seed=Dioxide&backgroundColor=06b6d4" 
                  alt="User" 
                  className="user-avatar-img"
                />
              </button>
              <button className="header-settings-btn" onClick={() => setCurrentView('settings')} title="Settings">
                <Settings size={24} />
              </button>
            </div>
          </header>
        </>
      )}

      {currentView === 'home' && (
        <>
          <main className="container">
            {loading ? (
              <div className="empty-state">
                <Loader2 className="animate-spin" size={48} color="var(--accent-cyan)" />
                <p style={{ marginTop: '1rem' }}>Mining the database...</p>
              </div>
            ) : songs.length > 0 ? (
              <div className="results-grid">
                {songs.map((song) => (
                  <div
                    key={song.id}
                    className={`song-card ${currentSong?.id === song.id ? 'active' : ''}`}
                    onClick={() => handlePlaySong(song)}
                  >
                    <img src={song.image[song.image.length - 1]?.url} alt="" />
                    <div className="song-info">
                      <h3>{song.name}</h3>
                      <p>{song.artists.primary[0]?.name}</p>
                    </div>
                    <div className="song-duration">
                      {song.duration && !isNaN(song.duration) ? formatTime(song.duration) : (typeof song.duration === 'string' && song.duration.includes(':') ? song.duration : '--:--')}
                    </div>
                    <div className="card-actions">
                      <button
                        className="action-icon-btn"
                        title="Play"
                        onClick={(e) => { e.stopPropagation(); handlePlaySong(song); }}
                      >
                        {isPlaying && currentSong?.id === song.id ? <Pause size={20} fill="currentColor" /> : <Play size={20} fill="currentColor" />}
                      </button>
                      <button
                        className="action-icon-btn"
                        title="Add to Queue"
                        onClick={(e) => { e.stopPropagation(); addToQueue(song); }}
                      >
                        <ListPlus size={20} />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="recommendations-section">
                {trendingSongs.length > 0 && (
                  <div className="trending-strip">
                    <div className="trending-header">
                      <h3><TrendingUp size={16} /> Trending now</h3>
                    </div>
                    <div className="trending-list">
                      {trendingSongs.slice(0, 5).map((song) => (
                        <button key={`trend-${song.id}`} className="trending-item" onClick={() => handlePlaySong(song)}>
                          <img src={song.image[song.image.length - 1]?.url} alt="" />
                          <span>{song.name}</span>
                        </button>
                      ))}
                    </div>
                  </div>
                )}

                <div className="recommendations-header">
                  <h2>{listeningHistory.length > 0 ? 'Suggested from your listening' : 'Fresh picks for you'}</h2>
                  <p>{listeningHistory.length > 0 ? 'Based on your recently played tracks.' : 'Play songs to personalize recommendations even more.'}</p>
                </div>

                {loadingRecommendations ? (
                  <div className="empty-state">
                    <Loader2 className="animate-spin" size={42} color="var(--accent-cyan)" />
                    <p style={{ marginTop: '1rem' }}>Finding tracks for you...</p>
                  </div>
                ) : recommendedSongs.length > 0 ? (
                  <div className="results-grid fresh-picks-grid">
                    {recommendedSongs.map((song) => (
                      <div
                        key={song.id}
                        className={`song-card ${currentSong?.id === song.id ? 'active' : ''}`}
                        onClick={() => handlePlaySong(song)}
                      >
                        <img src={song.image[song.image.length - 1]?.url} alt="" />
                        <div className="song-info">
                          <h3>{song.name}</h3>
                          <p>{song.artists.primary[0]?.name}</p>
                        </div>
                        <div className="song-duration">
                          {song.duration && !isNaN(song.duration) ? formatTime(song.duration) : (typeof song.duration === 'string' && song.duration.includes(':') ? song.duration : '--:--')}
                        </div>
                        <div className="card-actions">
                          <button
                            className="action-icon-btn"
                            title="Play"
                            onClick={(e) => { e.stopPropagation(); handlePlaySong(song); }}
                          >
                            {isPlaying && currentSong?.id === song.id ? <Pause size={20} fill="currentColor" /> : <Play size={20} fill="currentColor" />}
                          </button>
                          <button
                            className="action-icon-btn"
                            title="Add to Queue"
                            onClick={(e) => { e.stopPropagation(); addToQueue(song); }}
                          >
                            <ListPlus size={20} />
                          </button>
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <div className="empty-state">
                    <Music size={64} color="var(--text-secondary)" style={{ marginBottom: '1rem' }} />
                    <h2>No suggestions right now</h2>
                    <p>Try playing a track and we will tune recommendations for you.</p>
                  </div>
                )}
              </div>
            )}
          </main>

          <audio ref={audioRef} />

          {currentSong && (
            <div className="player-bar glass fade-in">
              <div className="now-playing">
                <img src={currentSong.image} alt={currentSong.name} />
                <div className="song-info">
                  <h3>{currentSong.name}</h3>
                  <p>{currentSong.artists.primary[0]?.name || 'System Artist'}</p>
                </div>
              </div>

              <div className="player-controls">
                <div className="control-buttons">
                  <button className={`control-btn ${shuffleEnabled ? 'active-toggle' : ''}`} onClick={() => setShuffleEnabled((prev) => !prev)} title="Shuffle">
                    <Shuffle size={18} />
                  </button>
                  <button className="control-btn" onClick={handlePreviousTrack}><SkipBack fill="white" size={20} /></button>
                  <button className="control-btn play-pause-btn" onClick={togglePlay}>
                    {isPlaying ? <Pause fill="black" size={24} /> : <Play fill="black" size={24} />}
                  </button>
                  <button className="control-btn" onClick={handleNextTrack}><SkipForward fill="white" size={20} /></button>
                  <button className={`control-btn ${repeatMode !== 'off' ? 'active-toggle' : ''}`} onClick={cycleRepeatMode} title={`Repeat: ${repeatMode}`}>
                    {repeatMode === 'one' ? <Repeat1 size={18} /> : <Repeat size={18} />}
                  </button>
                </div>

                <div className="progress-container">
                  <span className="time">{formatTime(currentTime)}</span>
                  <div className="progress-input-wrap" ref={progressTrackRef} onMouseMove={handleProgressHover} onMouseLeave={handleProgressLeave}>
                    <input
                      type="range"
                      className="progress-bar"
                      min="0"
                      max="100"
                      value={progress}
                      onChange={handleSeek}
                      style={{
                        background: `linear-gradient(to right, var(--accent-cyan) ${progress}%, #3f3f46 ${progress}%)`
                      }}
                    />
                    {hoverProgress && (
                      <div className="seek-tooltip" style={{ left: `${hoverProgress.left}%` }}>
                        {formatTime(hoverProgress.time)}
                      </div>
                    )}
                  </div>
                  <span className="time">{formatTime(currentDuration)}</span>
                </div>
              </div>

              <div className="extra-controls">
                <Volume2 color="var(--text-secondary)" size={20} />
                <input
                  type="range"
                  className="volume-slider"
                  min="0"
                  max="1"
                  step="0.01"
                  value={playbackVolume}
                  onChange={(e) => {
                    const value = Number(e.target.value);
                    setPlaybackVolume(value);
                    if (audioRef.current) {
                      audioRef.current.volume = value;
                    }
                  }}
                />
                <div className="speed-control">
                  <Sliders size={16} />
                  <select value={playbackRate} onChange={(e) => setPlaybackRate(Number(e.target.value))}>
                    {[0.75, 1, 1.25, 1.5, 2].map((speed) => (
                      <option key={speed} value={speed}>{speed}x</option>
                    ))}
                  </select>
                </div>
              </div>
            </div>
          )}
        </>
      )}

      {currentView === 'login' && (
        <main className="login-page-view fade-in">
          <div className="login-card glass">
            <div className="login-side-panel">
              <div className="side-panel-content">
                <div className="side-panel-header">
                  <h1 className="side-logo">DiOxide</h1>
                  <button className="back-website-btn" onClick={() => setCurrentView('home')}>
                    Back to website <ArrowRight size={16} />
                  </button>
                </div>
                <div className="side-panel-footer">
                  <h2>Capturing Moments,<br />Creating Memories</h2>
                </div>
              </div>
            </div>

            <div className="login-form-panel">
              <div className="form-header">
                <h1>{isLoginMode ? 'Welcome back' : 'Create an account'}</h1>
                <p>
                  {isLoginMode ? 'New to DiOxide?' : 'Already have an account?'}
                  <span className="accent-cyan-text clickable" onClick={() => setIsLoginMode(!isLoginMode)}>
                    {isLoginMode ? ' Sign up' : ' Log in'}
                  </span>
                </p>
              </div>

              <form className="login-form-structured" onSubmit={handleAuth}>
                {!isLoginMode && (
                  <div className="name-row">
                    <div className="input-field">
                      <input type="text" placeholder="First name" defaultValue="Fletcher" />
                    </div>
                    <div className="input-field">
                      <input type="text" placeholder="Last name" />
                    </div>
                  </div>
                )}

                <div className="input-field">
                  <input type="email" placeholder="Email" />
                </div>

                <div className="input-field password-field">
                  <input
                    type={showPassword ? 'text' : 'password'}
                    placeholder="Enter your password"
                  />
                  <button type="button" className="toggle-pass" onClick={() => setShowPassword(!showPassword)}>
                    {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                  </button>
                </div>

                <div className="terms-checkbox">
                  <input type="checkbox" id="terms" defaultChecked />
                  <label htmlFor="terms">I agree to the <span className="underline">Terms & Conditions</span></label>
                </div>

                <button type="submit" className="create-acc-btn" disabled={authLoading}>
                  {authLoading ? (
                    <Loader2 className="animate-spin" size={20} />
                  ) : (
                    <>{isLoginMode ? 'Log in' : 'Create account'} <ArrowRight size={18} /></>
                  )}
                </button>
              </form>

              <div className="structured-divider">
                <span>Or register with</span>
              </div>

              <div className="structured-socials">
                <button className="social-pill">
                  <img src="https://www.google.com/favicon.ico" alt="" size={16} /> Google
                </button>
                <button className="social-pill">
                  <Music size={16} fill="white" /> Apple
                </button>
              </div>
            </div>
          </div>
        </main>
      )}

      {currentView === 'settings' && (
        <main className="login-page-view">
          <div className="login-card settings-shell">
            <div className="login-side-panel settings-side-panel">
              <div className="settings-brand-row">
                <h1 className="side-logo">DiOxide</h1>
                <button className="back-to-site" onClick={() => setCurrentView('home')}>
                  <ArrowRight className="mirror-icon" size={16} /> Back to player
                </button>
              </div>

              <div className="settings-nav-list">
                <button className="settings-nav-item active" type="button">
                  <Moon size={18} />
                  <span>Appearance</span>
                </button>
                <button className="settings-nav-item" type="button">
                  <Globe size={18} />
                  <span>Audio Quality</span>
                </button>
                <button className="settings-nav-item" type="button">
                  <Sparkles size={18} />
                  <span>AI Features</span>
                </button>
              </div>

              <div className="settings-side-footer">
                <p>Personalize your player experience.</p>
              </div>
            </div>

            <div className="login-form-panel settings-page-content settings-main-panel">
              <div className="form-header">
                <h1>Settings</h1>
                <p>Customize DiOxide exactly how you like it.</p>
              </div>

              <div className="settings-grid">
                <div className="settings-card-item">
                  <div className="item-label">
                    <Moon size={20} className="accent-cyan-text" />
                    <span>Appearance</span>
                  </div>
                  <div className="theme-selection-grid">
                    <button className={`theme-tile ${theme === 'dark' ? 'active' : ''}`} onClick={() => setTheme('dark')}>
                      <Moon size={24} />
                      <span>Dark</span>
                    </button>
                    <button className={`theme-tile ${theme === 'light' ? 'active' : ''}`} onClick={() => setTheme('light')}>
                      <Sun size={24} />
                      <span>Light</span>
                    </button>
                  </div>
                </div>

                <div className="settings-card-item">
                  <div className="item-label">
                    <Globe size={20} className="accent-cyan-text" />
                    <span>Audio Quality</span>
                  </div>
                  <div className="quality-options">
                    {['low', 'medium', 'high'].map((q) => (
                      <button
                        key={q}
                        className={`quality-pill ${audioQuality === q ? 'active' : ''}`}
                        onClick={() => setAudioQuality(q)}
                      >
                        {q.charAt(0).toUpperCase() + q.slice(1)}
                      </button>
                    ))}
                  </div>
                </div>

                <div className="settings-card-item">
                  <div className="item-label">
                    <Sparkles size={20} className="accent-cyan-text" />
                    <span>AI Features</span>
                  </div>
                  <div className="toggle-row">
                    <span>Enhanced Suggestions</span>
                    <div className="mock-toggle active"></div>
                  </div>
                </div>

                <div className="settings-card-item">
                  <div className="item-label">
                    <WandSparkles size={20} className="accent-cyan-text" />
                    <span>Playback</span>
                  </div>
                  <div className="toggle-row">
                    <span>Track Transition Fade</span>
                    <button type="button" className={`quality-pill ${isTrackTransitionEnabled ? 'active' : ''}`} onClick={() => setIsTrackTransitionEnabled((prev) => !prev)}>
                      {isTrackTransitionEnabled ? 'On' : 'Off'}
                    </button>
                  </div>
                  <div className="control-group settings-control-inline">
                    <label>Crossfade Duration: {crossfadeDuration.toFixed(1)}s</label>
                    <input
                      type="range"
                      min="0.5"
                      max="4"
                      step="0.1"
                      value={crossfadeDuration}
                      onChange={(e) => setCrossfadeDuration(Number(e.target.value))}
                      className="slider"
                    />
                  </div>
                </div>

                <div className="settings-card-item">
                  <div className="item-label">
                    <WandSparkles size={20} className="accent-cyan-text" />
                    <span>AI DJ Engine</span>
                  </div>
                  <div className="settings-control-inline">
                    <label className="toggle-label">
                      <input
                        type="checkbox"
                        checked={aiDJEnabled}
                        onChange={(e) => setAIDJEnabled(e.target.checked)}
                        className="toggle-input"
                      />
                      <span className="toggle-slider"></span>
                      <span className="toggle-text">{aiDJEnabled ? 'AI DJ Active' : 'AI DJ Inactive'}</span>
                    </label>
                    {aiDJEnabled && (
                      <div style={{ marginTop: '12px', padding: '12px', backgroundColor: 'rgba(0, 255, 200, 0.05)', borderRadius: '6px', fontSize: '12px', color: '#00ffc8' }}>
                        ✓ AI DJ Engine is running. Click the wand button in the ribbon to access mixing controls.
                      </div>
                    )}
                  </div>
                </div>

                <div className="settings-card-item">
                  <div className="item-label">
                    <BarChart3 size={20} className="accent-cyan-text" />
                    <span>Listening Stats</span>
                  </div>
                  <div className="stats-grid">
                    <div className="stat-chip">
                      <strong>{listeningHistory.length}</strong>
                      <span>Recent tracks</span>
                    </div>
                    <div className="stat-chip">
                      <strong>{queue.length}</strong>
                      <span>Queued tracks</span>
                    </div>
                    <div className="stat-chip">
                      <strong>{aiDJMixes.length}</strong>
                      <span>AI mixes</span>
                    </div>
                    <div className="stat-chip">
                      <strong>{searchHistory.length}</strong>
                      <span>Saved searches</span>
                    </div>
                  </div>
                </div>

                <div className="settings-card-item">
                  <div className="item-label">
                    <Menu size={20} className="accent-cyan-text" />
                    <span>Keyboard Shortcuts</span>
                  </div>
                  <div className="shortcut-list">
                    <p><kbd>Space</kbd> Play / Pause</p>
                    <p><kbd>Shift</kbd> + <kbd>→</kbd> Next track</p>
                    <p><kbd>Shift</kbd> + <kbd>←</kbd> Previous track</p>
                    <p><kbd>Shift</kbd> + <kbd>Q</kbd> Toggle Queue</p>
                    <p><kbd>Shift</kbd> + <kbd>L</kbd> Toggle Lyrics</p>
                  </div>
                </div>
              </div>

              <div className="settings-footer">
                <button className="save-settings-btn" onClick={() => setCurrentView('home')}>
                  Save & Close
                </button>
              </div>
            </div>
          </div>
        </main>
      )}

      {currentView === 'home' && (
        <>
          {(isQueueOpen || isSettingsOpen || isLyricsOpen) && (
            <div
              className="drawer-overlay"
              onClick={() => { setIsQueueOpen(false); setIsSettingsOpen(false); setIsLyricsOpen(false); }}
            />
          )}

          <div className={`queue-drawer ${isQueueOpen ? 'open' : ''}`}>
            <div className="drawer-header">
              <div className="drawer-title">
                <ListMusic size={20} className="accent-cyan-text" />
                <span>Up Next</span>
              </div>
              <button className="close-drawer" onClick={() => setIsQueueOpen(false)}>
                <X size={20} />
              </button>
            </div>

            <div className="drawer-content">
              {queue.length > 0 ? (
                queue.map((item, index) => (
                  <div
                    key={`${item.id}-${index}`}
                    className={`queue-item ${draggedIndex === index ? 'dragging' : ''}`}
                    draggable
                    onDragStart={(e) => handleDragStart(e, index)}
                    onDragEnd={handleDragEnd}
                    onDragOver={(e) => handleDragOver(e, index)}
                    onDrop={(e) => handleDrop(e, index)}
                  >
                    <div className="item-prefix">
                      <GripVertical size={16} className="grab-handle" />
                    </div>
                    <img src={item.image[0].url} alt="" />
                    <div className="queue-item-info">
                      <span className="queue-song-name">{item.name}</span>
                      <span className="queue-song-artist">{item.artists.primary[0]?.name}</span>
                    </div>
                    <button className="remove-queue-btn" onClick={() => removeFromQueue(item.id)}>
                      <Trash2 size={16} />
                    </button>
                  </div>
                ))
              ) : (
                <div className="empty-queue-msg">
                  <LayoutList size={40} className="grey-text" style={{ marginBottom: '1rem' }} />
                  <p>Your queue is empty.</p>
                  <span>Add tracks to keep the vibe going!</span>
                </div>
              )}
            </div>
          </div>

          <div className={`queue-drawer lyrics-drawer ${isLyricsOpen ? 'open' : ''}`}>
            <div className="drawer-header">
              <div className="drawer-title">
                <Mic2 size={20} className="accent-cyan-text" />
                <span>Lyrics</span>
              </div>
              <button className="close-drawer" onClick={() => setIsLyricsOpen(false)}>
                <X size={20} />
              </button>
            </div>
            <div className="drawer-content">
              <div className="lyrics-body">
                {currentSong ? (
                  lyricsLoading ? (
                    <div className="lyrics-text">
                      <p className="lyrics-line highlighted">Fetching lyrics...</p>
                      <p className="lyrics-line">Tuning into the right words...</p>
                    </div>
                  ) : lyricsLines.length > 0 ? (
                    <div className="lyrics-text">
                      {lyricsLines.map((line, index) => (
                        <p key={`${line}-${index}`} className={`lyrics-line ${index === 0 ? 'highlighted' : ''}`}>
                          {line}
                        </p>
                      ))}
                    </div>
                  ) : (
                    <div className="lyrics-text">
                      <p className="lyrics-line highlighted">{lyricsMessage || 'No lyrics available for this track yet.'}</p>
                    </div>
                  )
                ) : (
                  <div className="empty-queue-msg">
                    <Music size={40} className="grey-text" style={{ marginBottom: '1rem' }} />
                    <p>Play a song to see lyrics.</p>
                  </div>
                )}
              </div>
            </div>
          </div>

          {/* AI DJ Modal */}
          {isAIDJModalOpen && (
            <>
              <div className="modal-overlay" onClick={() => !aiDJMixing && !aiDJAnalyzing && setIsAIDJModalOpen(false)} />
              <div className="ai-dj-modal">
                <div className="modal-header">
                  <h2>AI DJ Mixer</h2>
                  <button className="modal-close" onClick={() => !aiDJMixing && !aiDJAnalyzing && setIsAIDJModalOpen(false)}>
                    <X size={24} />
                  </button>
                </div>

                <div className="modal-content">
                  {/* Song Info */}
                  <div className="ai-dj-song-info">
                    <div className="info-item">
                      <span className="label">Current:</span>
                      <span className="value">{currentSong?.name || 'No song'}</span>
                    </div>
                    <div className="info-item">
                      <span className="label">Next:</span>
                      <span className="value">{queue[0]?.name || 'Empty queue'}</span>
                    </div>
                  </div>

                  {/* Analyze Button */}
                  {!aiDJMixing && !aiDJAnalyzing && !aiDJAnalysis && (
                    <button className="btn-analyze" onClick={analyzeForMixing}>
                      <Search size={16} />
                      Analyze Compatibility
                    </button>
                  )}

                  {/* Analysis Results */}
                  {aiDJAnalysis && (
                    <div className="analysis-results">
                      <h3>Compatibility Score: {(aiDJAnalysis.compatibility_score * 100).toFixed(0)}%</h3>
                      <p className="analysis-subline">
                        BPM: {Math.round(aiDJAnalysis.song1_bpm || 0)} → {Math.round(aiDJAnalysis.song2_bpm || 0)}
                      </p>
                      <div className="analysis-grid">
                        <div className="analysis-item">
                          <span>BPM Match</span>
                          <div className="progress-bar">
                            <div className="progress-fill" style={{width: `${aiDJAnalysis.bpm_match * 100}%`}} />
                          </div>
                        </div>
                        <div className="analysis-item">
                          <span>Energy Match</span>
                          <div className="progress-bar">
                            <div className="progress-fill" style={{width: `${aiDJAnalysis.energy_match * 100}%`}} />
                          </div>
                        </div>
                      </div>
                    </div>
                  )}

                  {/* Controls */}
                  {!aiDJMixing && !aiDJAnalyzing && (
                    <div className="ai-dj-controls">
                      {/* DJ Style */}
                      <div className="control-group">
                        <label>DJ Style</label>
                        <div className="style-buttons">
                          {['smooth', 'energetic', 'technical', 'ambient', 'club'].map(style => (
                            <button
                              key={style}
                              className={`style-btn ${aiDJStyle === style ? 'active' : ''}`}
                              onClick={() => setAIDJStyle(style)}
                            >
                              {style.charAt(0).toUpperCase() + style.slice(1)}
                            </button>
                          ))}
                        </div>
                      </div>

                      {/* Mix Duration */}
                      <div className="control-group">
                        <label>Mix Duration: {aiDJMixDuration}s</label>
                        <input
                          type="range"
                          min="2"
                          max="32"
                          value={aiDJMixDuration}
                          onChange={(e) => setAIDJMixDuration(Number(e.target.value))}
                          className="slider"
                        />
                      </div>

                      {/* Bass Boost */}
                      <div className="control-group">
                        <label>Bass Boost: {aiDJEffects.bass_boost.toFixed(1)} dB</label>
                        <input
                          type="range"
                          min="0"
                          max="8"
                          step="0.5"
                          value={aiDJEffects.bass_boost}
                          onChange={(e) => setAIDJEffects({...aiDJEffects, bass_boost: Number(e.target.value)})}
                          className="slider"
                        />
                      </div>

                      {/* Reverb */}
                      <div className="control-group">
                        <label>Reverb: {(aiDJEffects.reverb_amount * 100).toFixed(0)}%</label>
                        <input
                          type="range"
                          min="0"
                          max="1"
                          step="0.05"
                          value={aiDJEffects.reverb_amount}
                          onChange={(e) => setAIDJEffects({...aiDJEffects, reverb_amount: Number(e.target.value)})}
                          className="slider"
                        />
                      </div>

                      {/* Delay */}
                      <div className="control-group">
                        <label>Delay: {(aiDJEffects.delay_amount * 100).toFixed(0)}%</label>
                        <input
                          type="range"
                          min="0"
                          max="1"
                          step="0.05"
                          value={aiDJEffects.delay_amount}
                          onChange={(e) => setAIDJEffects({...aiDJEffects, delay_amount: Number(e.target.value)})}
                          className="slider"
                        />
                      </div>

                      {/* Start Mixing Button */}
                      <button className="btn-start-mix" onClick={startAIDJMix}>
                        <Sparkles size={18} />
                        Start AI DJ Mix
                      </button>
                    </div>
                  )}

                  {/* Analysis and Mixing Progress */}
                  {(aiDJAnalyzing || aiDJMixing) && (
                    <div className="mixing-progress">
                      <div className="progress-info">
                        <Loader2 size={24} className="spinner" />
                        <h3>{aiDJAnalyzing ? 'Analyzing Tracks...' : 'Creating Mix...'}</h3>
                        <p>{aiDJProgress}%</p>
                      </div>
                      <div className="mini-visualizer" aria-hidden="true">
                        <span></span><span></span><span></span><span></span><span></span>
                      </div>
                      <div className="progress-bar">
                        <div className="progress-fill" style={{width: `${aiDJProgress}%`}} />
                      </div>
                    </div>
                  )}

                  {/* Mix History */}
                  {aiDJMixes.length > 0 && !aiDJMixing && !aiDJAnalyzing && (
                    <div className="mix-history">
                      <h3>Recent Mixes</h3>
                      <div className="mixes-list">
                        {aiDJMixes.slice(-3).reverse().map((mix) => (
                          <div key={mix.id} className="mix-item">
                            <div className="mix-info">
                              <span className="mix-style">{mix.style}</span>
                              <span className="mix-duration"><Clock size={14} /> {mix.duration}s</span>
                            </div>
                            <span className="mix-track-pair">{mix.currentSong} → {mix.nextSong}</span>
                            <a href={mix.downloadUrl} download className="btn-download">
                              <Download size={16} />
                            </a>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              </div>
            </>
          )}
        </>
      )}
    </div>
  );
}

export default App;
