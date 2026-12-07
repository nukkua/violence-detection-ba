from pathlib import Path

import keras
import tensorflow as tf
tf.keras.mixed_precision.set_global_policy("float32")
import numpy as np

from app.ml.arch import build_crnn_model  # model architecture


WEIGHTS_PATH = Path(__file__).resolve().parent / "crnn_att.weights.h5"
_model = None

def load_model():
    global _model
    if _model is None:
        m = build_crnn_model(n_mels=64)
        m.load_weights(WEIGHTS_PATH)
        _model = m
    return _model

def predict_from_wav_bytes(wav_bytes: bytes) -> float:
    import io, numpy as np, soundfile as sf, tensorflow as tf

    # 1) WAV mono 16k
    y, sr = sf.read(io.BytesIO(wav_bytes), always_2d=False)
    if sr != 16000:
        raise ValueError(f"Esperaba 16kHz, recibido {sr}")
    if y.ndim > 1:
        y = y.mean(axis=1)

    # 2) Pad or trim to four seconds
    SR = 16000
    CLIP_SECONDS = 4.0
    TARGET = int(SR * CLIP_SECONDS)
    if y.shape[0] < TARGET:
        y = np.pad(y, (0, TARGET - y.shape[0]))
    else:
        y = y[:TARGET]

    # 3) Match the log-mel preprocessing used in training
    x = tf.convert_to_tensor(y, dtype=tf.float32)

    N_FFT, HOP = 400, 160
    N_MELS = 64
    FMIN, FMAX = 60.0, 7600.0

    stft = tf.signal.stft(
        x, frame_length=N_FFT, frame_step=HOP, fft_length=N_FFT,
        window_fn=tf.signal.hann_window, pad_end=True
    )
    spect = tf.abs(stft) ** 2  # power

    mel_mat = tf.signal.linear_to_mel_weight_matrix(
        num_mel_bins=N_MELS,
        num_spectrogram_bins=N_FFT // 2 + 1,
        sample_rate=SR,
        lower_edge_hertz=FMIN,
        upper_edge_hertz=FMAX,
    )
    mel = tf.tensordot(spect, mel_mat, axes=1)   # [frames, mels]
    mel = tf.transpose(mel, (1, 0))              # [mels, time]

    logmel = tf.math.log(mel + 1e-10)            # natural logarithm
    mean = tf.reduce_mean(logmel, axis=[0, 1], keepdims=True)
    std  = tf.math.reduce_std(logmel, axis=[0, 1], keepdims=True)
    logmel = (logmel - mean) / (std + 1e-6)      # per-clip z-score normalization

    # 4) Batch and run inference with the same named input used in training
    x_in = tf.expand_dims(logmel, 0)             # [1, 64, T]
    m = load_model()
    y_pred = m.predict({"mel": x_in.numpy()}, verbose=0)  # input name: 'mel'
    prob = float(y_pred.item())
    return max(0.0, min(1.0, prob))
