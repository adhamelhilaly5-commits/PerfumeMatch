from pathlib import Path

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer


class OnnxSentenceEncoder:
    def __init__(self, model_dir):
        model_dir = Path(model_dir)
        self.tokenizer = Tokenizer.from_file(str(model_dir / "tokenizer.json"))
        self.session = ort.InferenceSession(
            str(model_dir / "model.onnx"),
            providers=["CPUExecutionProvider"],
        )
        self.input_names = {item.name: item for item in self.session.get_inputs()}
        self.dimension = 384

    def encode(self, texts, batch_size=32, normalize_embeddings=True,
               convert_to_numpy=True, show_progress_bar=False):
        del batch_size, convert_to_numpy, show_progress_bar
        encoded = []

        for text in texts:
            token = self.tokenizer.encode(text)
            input_ids = np.asarray([token.ids], dtype=np.int64)
            attention_mask = np.asarray([token.attention_mask], dtype=np.int64)
            inputs = {}

            if "input_ids" in self.input_names:
                inputs["input_ids"] = input_ids
            if "attention_mask" in self.input_names:
                inputs["attention_mask"] = attention_mask
            if "token_type_ids" in self.input_names:
                inputs["token_type_ids"] = np.asarray([token.type_ids], dtype=np.int64)

            output = self.session.run(None, inputs)
            token_embeddings = output[0]
            mask = attention_mask[:, :, None].astype(np.float32)
            pooled = (token_embeddings * mask).sum(axis=1) / np.maximum(mask.sum(axis=1), 1e-9)
            vector = pooled[0].astype(np.float32)

            if normalize_embeddings:
                norm = np.linalg.norm(vector)
                if norm:
                    vector = vector / norm

            encoded.append(vector)

        return np.asarray(encoded, dtype=np.float32)
