from typing import Any, Dict, List
import numpy as np


def explain_tree_prediction(model: Any, feature_vector: np.ndarray, feature_names: List[str], top_k: int = 5) -> List[Dict[str, Any]]:
    """
    Compute genuine local feature attributions using SHAP TreeExplainer when available,
    falling back to model feature_importances_ weighted by active feature magnitude.
    """
    if model is None:
        return []

    try:
        import shap

        explainer = shap.TreeExplainer(model)
        shap_vals = explainer.shap_values(feature_vector)

        # Handle binary classification list/3D array formats across shap versions
        if isinstance(shap_vals, list):
            vals = np.asarray(shap_vals[1] if len(shap_vals) > 1 else shap_vals[0])[0]
        else:
            arr = np.asarray(shap_vals)
            if arr.ndim == 3:
                vals = arr[0, :, 1]
            elif arr.ndim == 2:
                vals = arr[0]
            else:
                vals = arr.flatten()

        items = []
        for idx, name in enumerate(feature_names):
            sv = float(vals[idx])
            fval = float(feature_vector[0][idx])
            items.append({
                "feature": name,
                "value": round(fval, 3),
                "shap_impact": round(sv, 4),
                "direction": "increases_risk" if sv > 0 else "reduces_risk",
                "method": "SHAP TreeExplainer",
            })
        items.sort(key=lambda x: abs(x["shap_impact"]), reverse=True)
        return items[:top_k]
    except Exception:
        # Fallback to global tree feature_importances_ for non-zero / notable features
        importances = getattr(model, "feature_importances_", None)
        if importances is None:
            return []
        items = []
        for idx, name in enumerate(feature_names):
            imp = float(importances[idx])
            fval = float(feature_vector[0][idx])
            items.append({
                "feature": name,
                "value": round(fval, 3),
                "shap_impact": round(imp * (1.0 if fval > 0 else 0.2), 4),
                "direction": "active_feature" if fval > 0 else "baseline",
                "method": "Tree Feature Importance",
            })
        items.sort(key=lambda x: abs(x["shap_impact"]), reverse=True)
        return items[:top_k]
