# app/ml/custom.py
from keras import layers as L
from keras.saving import register_keras_serializable
import tensorflow as tf

@register_keras_serializable(package="Custom")
class SpecAugment(L.Layer):
    """No-op en inferencia (serving). Sólo identidad."""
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
    Atención temporal compatible con Keras 3 + mixed precision.
    Devuelve (contexto, pesos). Aseguramos que la Dense hija
    esté construida al deserializar para poder restaurar pesos.
    """
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Creamos la Dense ya aquí y con dtype de cómputo
        self.dense = L.Dense(1, dtype=self.compute_dtype)

    def build(self, input_shape):
        # input_shape = (B, T, D). Asegura que la Dense esté build
        D = int(input_shape[-1])
        self.dense.build((None, D))
        super().build(input_shape)

    def build_from_config(self, config):
        """
        Keras 3 puede llamar esto durante la carga.
        Si hay build_config con input_shape, pre-construimos la Dense.
        """
        build_cfg = config.get("build_config", {}) if isinstance(config, dict) else {}
        input_shape = build_cfg.get("input_shape", None)
        if input_shape is not None:
            # input_shape típicamente [None, T, D]
            D = int(input_shape[-1])
            # Asegura que exista y esté build antes de set_weights
            if self.dense is None:
                self.dense = L.Dense(1, dtype=self.compute_dtype)
            self.dense.build((None, D))
        # marca la capa como build; el grafo la revalidará al primer call
        self.built = True

    def call(self, h):
        # h: [B, T, D] (posible float16)
        e = self.dense(h)                 # [B, T, 1]
        a = tf.nn.softmax(e, axis=1)      # [B, T, 1]
        a = tf.cast(a, h.dtype)           # match dtype con h (evita F16/F32 clash)
        ctx = tf.reduce_sum(h * a, axis=1)  # [B, D]
        return ctx, tf.squeeze(a, -1)       # ([B, D], [B, T])

    def compute_output_shape(self, input_shape):
        b, t, d = input_shape[0], input_shape[1], input_shape[2]
        return (b, d), (b, t)
