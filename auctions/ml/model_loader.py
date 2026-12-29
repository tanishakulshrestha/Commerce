import os
import joblib
from django.conf import settings

_model = None  # cache

def get_model():
    global _model

    if _model is None:
        model_path = os.path.join(
            settings.BASE_DIR,
            "auctions",
            "ml",
            "price_model.pkl"
        )
        _model = joblib.load(model_path)

    return _model
