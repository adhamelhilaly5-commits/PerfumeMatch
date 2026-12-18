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
        del convert_to_numpy, show_progress_bar
        encoded = []
        for start in range(0, len(texts), batch_size):
            batch = texts[start:start + batch_size]
            tokens = self.tokenizer.encode_batch(batch)
            max_length = max(len(token.ids) for token in tokens)
            input_ids = np.zeros((len(tokens), max_length), dtype=np.int64)
            attention_mask = np.zeros((len(tokens), max_length), dtype=np.int64)
            token_type_ids = np.zeros((len(tokens), max_length), dtype=np.int64)

            for row, token in enumerate(tokens):
                length = len(token.ids)
                input_ids[row, :length] = token.ids
                attention_mask[row, :length] = token.attention_mask
                token_type_ids[row, :length] = token.type_ids

            inputs = {}
            if "input_ids" in self.input_names:
                inputs["input_ids"] = input_ids
            if "attention_mask" in self.input_names:
                inputs["attention_mask"] = attention_mask
            if "token_type_ids" in self.input_names:
                inputs["token_type_ids"] = token_type_ids

            output = self.session.run(None, inputs)
            token_embeddings = output[0]
            mask = attention_mask[:, :, None].astype(np.float32)
            pooled = (token_embeddings * mask).sum(axis=1) / np.maximum(mask.sum(axis=1), 1e-9)
            vectors = pooled.astype(np.float32)

            if normalize_embeddings:
                norms = np.linalg.norm(vectors, axis=1, keepdims=True)
                vectors = np.divide(vectors, norms, out=np.zeros_like(vectors), where=norms != 0)

            encoded.extend(vectors)

        return np.asarray(encoded, dtype=np.float32)
