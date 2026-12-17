"""Free offline narration with Kokoro (ONNX). Model files are downloaded once and cached."""
import os, re, urllib.request
import numpy as np, soundfile as sf

MODEL_DIR = os.environ.get('KOKORO_DIR', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '.kokoro'))
URLS = {'kokoro.onnx': 'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.int8.onnx',
        'voices.bin': 'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin'}
VOICE = 'af_heart'
SR = 24000
_k = None

def _engine():
    global _k
    if _k is None:
        os.makedirs(MODEL_DIR, exist_ok=True)
        for name, url in URLS.items():
            p = os.path.join(MODEL_DIR, name)
            if not os.path.exists(p) or os.path.getsize(p) < 1_000_000: urllib.request.urlretrieve(url, p)
        from kokoro_onnx import Kokoro
        _k = Kokoro(os.path.join(MODEL_DIR, 'kokoro.onnx'), os.path.join(MODEL_DIR, 'voices.bin'))
    return _k

def _say(text, speed, v):
    s, sr = _engine().create(text, voice=v, speed=speed, lang='en-us' if v[0] == 'a' else 'en-gb')
    assert sr == SR
    a = np.abs(s); idx = np.where(a > 0.01)[0]
    return s[max(0, idx[0] - 300):idx[-1] + 600] if len(idx) else s

def synth(texts, out_dir, v=None, speed=1.0):
    """one wav per line; the hook is a touch faster. Returns total seconds of speech."""
    v = v or VOICE; os.makedirs(out_dir, exist_ok=True); tot = 0
    for i, t in enumerate(texts):
        t = re.sub(r'\s+', ' ', t).strip()
        s = _say(t, min(1.3, (1.08 if i == 0 else 1.02) * speed), v)
        sf.write(os.path.join(out_dir, f'{i:02d}.wav'), s.astype(np.float32), SR, subtype='PCM_16'); tot += len(s) / SR
    return tot
