# app/ml/custom.py
from keras import layers as L
from keras.saving import register_keras_serializable
import tensorflow as tf

@register_keras_serializable(package="Custom")
class SpecAugment(L.Layer):
    """Pass inputs through unchanged during inference."""
    def __init__(self, time_mask=40, freq_mask=8, **kwargs):
        super().__init__(**kwargs)
        self.time_mask = int(time_mask)
        self.freq_mask = int(freq_mask)
        self.supports_masking = True

    def call(self, x, training=None):
        return tf.identity(x)

    def compute_output_shape(self, input_shape):
        return input_shape


@register_keras_serializable(package="Custom")
class TemporalAttention(L.Layer):
    """
    Temporal attention compatible with Keras 3 and mixed precision.
    Returns (context, weights). The child Dense layer is built at
    deserialization so its weights can be restored.
    """
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Create the Dense layer with the compute dtype
        self.dense = L.Dense(1, dtype=self.compute_dtype)

    def build(self, input_shape):
        # input_shape = (B, T, D). Build the Dense layer with D input features
        D = int(input_shape[-1])
        self.dense.build((None, D))
        super().build(input_shape)

    def build_from_config(self, config):
        """
        Keras 3 can call this during loading.
        Build the Dense layer early if build_config includes input_shape.
        """
        build_cfg = config.get("build_config", {}) if isinstance(config, dict) else {}
        input_shape = build_cfg.get("input_shape", None)
        if input_shape is not None:
            # input_shape is typically [None, T, D]
            D = int(input_shape[-1])
            # Ensure the Dense layer exists and is built before set_weights
            if self.dense is None:
                self.dense = L.Dense(1, dtype=self.compute_dtype)
            self.dense.build((None, D))
        # Mark the layer as built; the graph revalidates it on the first call
        self.built = True

    def call(self, h):
        # h: [B, T, D] (possibly float16)
        e = self.dense(h)                 # [B, T, 1]
        a = tf.nn.softmax(e, axis=1)      # [B, T, 1]
        a = tf.cast(a, h.dtype)           # match h.dtype to avoid float16/float32 conflicts
        ctx = tf.reduce_sum(h * a, axis=1)  # [B, D]
        return ctx, tf.squeeze(a, -1)       # ([B, D], [B, T])

    def compute_output_shape(self, input_shape):
        b, t, d = input_shape[0], input_shape[1], input_shape[2]
        return (b, d), (b, t)
