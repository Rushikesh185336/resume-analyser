from sentence_transformers import SentenceTransformer
import os
import logging

logger = logging.getLogger(__name__)
_MODEL = None

def get_sentence_model(model_name: str = None):
    global _MODEL
    if _MODEL is not None:
        return _MODEL
    
    name = model_name or os.environ.get("SBERT_MODEL", "all-MiniLM-L6-v2")
    logger.info(f"Loading Sentence Transformer model: {name}")
    _MODEL = SentenceTransformer(name)
    logger.info(f"Model loaded successfully")
    return _MODEL
