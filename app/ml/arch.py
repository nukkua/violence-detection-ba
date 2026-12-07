from keras import layers as L, models
from keras.saving import register_keras_serializable
import tensorflow as tf

@register_keras_serializable(package="Custom")
class SpecAugment(L.Layer):
    # No-op during inference; applied masking during training
    def __init__(self, time_mask=40, freq_mask=8, **kwargs):
        super().__init__(**kwargs)
        self.time_mask = time_mask
        self.freq_mask = freq_mask
    def call(self, x, training=None): return x

@register_keras_serializable(package="Custom")
class TemporalAttention(L.Layer):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.dense = L.Dense(1)
    def call(self, h):
        e = self.dense(h)                # [B,T,1]
        a = tf.nn.softmax(e, axis=1)     # [B,T,1]
        a = tf.cast(a, h.dtype)
        ctx = tf.reduce_sum(h * a, axis=1)   # [B,D]
        return ctx, tf.squeeze(a, -1)

def build_crnn_model(n_mels=64):
    mel_in = L.Input(shape=(n_mels, None), name="mel")

    x = SpecAugment(time_mask=40, freq_mask=8, name="specaug")(mel_in)

    x = L.Reshape((n_mels, -1, 1))(x)
    def conv_block(x, f, pool):
        x = L.Conv2D(f, 3, padding="same")(x)
        x = L.BatchNormalization()(x)
        x = L.Activation("gelu")(x)
        return L.MaxPooling2D(pool)(x)

    x = conv_block(x, 32, pool=(2,2))
    x = conv_block(x, 64, pool=(2,1))
    x = conv_block(x, 128, pool=(2,1))

    x = L.Permute((2,1,3))(x)                      # [B, T', M', C]
    feat_size = (n_mels // 8) * 128               # M' = n_mels/8
    x = L.Reshape((-1, feat_size))(x)             # [B, T', D]

    x = L.Bidirectional(L.GRU(128, return_sequences=True, dropout=0.1))(x)
    x = L.Dropout(0.3)(x)

    ctx, _ = TemporalAttention(name="temporal_attention")(x)
    out = L.Dense(1, activation="sigmoid", dtype="float32", name="violence_prob")(ctx)

    return models.Model(mel_in, out, name="CRNN_Att")
