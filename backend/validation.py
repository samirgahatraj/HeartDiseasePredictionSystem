"""Centralized server-side input validation and sanitization."""

import math
import re
from flask import request


class ValidationError(Exception):
    """Raised when client input fails schema or clinical bounds validation."""

    def __init__(self, message: str, details: dict | None = None):
        super().__init__(message)
        self.message = message
        self.details = details or {}


EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")
PHONE_REGEX = re.compile(r"^[0-9+\-\s()]{7,20}$")
DOCTOR_ID_REGEX = re.compile(r"^[A-Za-z0-9_-]{3,50}$")

# Clinical validation rules for all 13 Cleveland/Kaggle Heart Disease features
# Note: ca=4 and thal=0 are missing-value codes in heart.csv and are rejected on input.
PREDICTION_FEATURE_SPECS = {
    "age": {"type": "float", "min": 1.0, "max": 120.0, "label": "Age"},
    "sex": {"type": "enum", "allowed": {0, 1}, "label": "Sex (0=Female, 1=Male)"},
    "cp": {"type": "enum", "allowed": {0, 1, 2, 3}, "label": "Chest Pain Type (0-3)"},
    "trestbps": {"type": "float", "min": 50.0, "max": 300.0, "label": "Resting Blood Pressure"},
    "chol": {"type": "float", "min": 80.0, "max": 700.0, "label": "Serum Cholesterol"},
    "fbs": {"type": "enum", "allowed": {0, 1}, "label": "Fasting Blood Sugar > 120 mg/dl (0 or 1)"},
    "restecg": {"type": "enum", "allowed": {0, 1, 2}, "label": "Resting ECG (0-2)"},
    "thalach": {"type": "float", "min": 40.0, "max": 250.0, "label": "Maximum Heart Rate"},
    "exang": {"type": "enum", "allowed": {0, 1}, "label": "Exercise Induced Angina (0 or 1)"},
    "oldpeak": {"type": "float", "min": 0.0, "max": 10.0, "label": "ST Depression (oldpeak)"},
    "slope": {"type": "enum", "allowed": {0, 1, 2}, "label": "Slope of Peak Exercise ST (0-2)"},
    "ca": {"type": "enum", "allowed": {0, 1, 2, 3}, "label": "Major Vessels ca (0-3)"},
    "thal": {"type": "enum", "allowed": {1, 2, 3}, "label": "Thalassemia thal (1-3)"},
}


def parse_json_body() -> dict:
    """Parse request JSON strictly as a dict; raise ValidationError otherwise."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ValidationError("Request body must be a valid JSON object.")
    return data


def sanitize_str(val, max_length: int = 255) -> str:
    """Strip whitespace and truncate scalar strings safely."""
    if val is None or isinstance(val, (dict, list, bool)):
        return ""
    return str(val).strip()[:max_length]


def validate_email(email: str) -> bool:
    """Validate email format and bounds."""
    if not isinstance(email, str):
        return False
    clean = email.strip()
    if len(clean) < 3 or len(clean) > 120 or any(ch.isspace() for ch in clean):
        return False
    return bool(EMAIL_REGEX.match(clean))


def validate_password(password: str, min_length: int = 8) -> tuple[bool, str]:
    """Enforce minimum password length and reject overly long passwords."""
    if not isinstance(password, str) or not password:
        return False, "Password is required"
    if len(password) < min_length:
        return False, f"Password must be at least {min_length} characters"
    if len(password) > 128:
        return False, "Password is too long (maximum 128 characters)"
    return True, ""


def validate_required_str(
    data: dict,
    field: str,
    min_len: int = 1,
    max_len: int = 255,
    label: str | None = None,
) -> str:
    """Extract and validate a required non-empty scalar string field."""
    raw = data.get(field)
    if raw is None or isinstance(raw, (dict, list, bool)):
        raise ValidationError(f"{label or field} is required.")
    cleaned = str(raw).strip()
    if len(cleaned) < min_len:
        raise ValidationError(
            f"{label or field} must be at least {min_len} character(s)."
        )
    if len(cleaned) > max_len:
        raise ValidationError(
            f"{label or field} must be at most {max_len} characters."
        )
    return cleaned


def validate_positive_int(val, field: str = "id") -> int:
    """Validate a strict positive integer (rejects booleans and floats)."""
    if isinstance(val, bool) or val is None or val == "":
        raise ValidationError(f"{field} must be a positive integer.")
    try:
        if isinstance(val, float) and not val.is_integer():
            raise ValueError
        if isinstance(val, str):
            val = val.strip()
            if not re.fullmatch(r"\d+", val):
                raise ValueError
        parsed = int(val)
    except (ValueError, TypeError) as exc:
        raise ValidationError(f"{field} must be a positive integer.") from exc

    if parsed <= 0:
        raise ValidationError(f"{field} must be a positive integer.")
    return parsed


def validate_rating(val) -> int:
    """Validate feedback rating strictly as integer 1..5."""
    if isinstance(val, bool) or val is None or val == "":
        raise ValidationError("Rating must be an integer between 1 and 5.")
    try:
        if isinstance(val, float) and not val.is_integer():
            raise ValueError
        if isinstance(val, str):
            val = val.strip()
            if not re.fullmatch(r"-?\d+", val):
                raise ValueError
        parsed = int(val)
    except (ValueError, TypeError) as exc:
        raise ValidationError("Rating must be an integer between 1 and 5.") from exc

    if parsed < 1 or parsed > 5:
        raise ValidationError("Rating must be between 1 and 5.")
    return parsed


def _parse_strict_float(val, label: str) -> float:
    if isinstance(val, bool) or val is None or val == "":
        raise ValidationError(f"{label} is required and must be a number.")
    if isinstance(val, (list, dict)):
        raise ValidationError(f"{label} must be a number.")
    try:
        num = float(val)
    except (ValueError, TypeError) as exc:
        raise ValidationError(f"{label} must be a valid number.") from exc
    if not math.isfinite(num):
        raise ValidationError(f"{label} must be a finite number.")
    return num


def _parse_strict_int(val, label: str) -> int:
    if isinstance(val, bool) or val is None or val == "":
        raise ValidationError(f"{label} is required and must be an integer.")
    if isinstance(val, (list, dict)):
        raise ValidationError(f"{label} must be an integer.")
    if isinstance(val, float):
        if not math.isfinite(val) or not val.is_integer():
            raise ValidationError(f"{label} must be an integer.")
        return int(val)
    if isinstance(val, str):
        s = val.strip()
        if not re.fullmatch(r"-?\d+", s):
            raise ValidationError(f"{label} must be an integer.")
        return int(s)
    if isinstance(val, int):
        return val
    raise ValidationError(f"{label} must be an integer.")


def validate_prediction_features(data: dict) -> dict:
    """Strictly validate all 13 clinical features without silent defaults."""
    if not isinstance(data, dict):
        raise ValidationError("Prediction payload must be a JSON object.")

    cleaned = {}
    errors = {}

    for field, spec in PREDICTION_FEATURE_SPECS.items():
        if field not in data or data.get(field) is None or str(data.get(field)).strip() == "":
            errors[field] = f"{spec['label']} is required."
            continue

        raw_val = data[field]
        try:
            if spec["type"] == "float":
                num = _parse_strict_float(raw_val, spec["label"])
                if num < spec["min"] or num > spec["max"]:
                    errors[field] = (
                        f"{spec['label']} must be between {spec['min']} and {spec['max']}."
                    )
                else:
                    cleaned[field] = float(num)
            elif spec["type"] == "enum":
                ival = _parse_strict_int(raw_val, spec["label"])
                if ival not in spec["allowed"]:
                    allowed_str = ", ".join(str(x) for x in sorted(spec["allowed"]))
                    errors[field] = f"{spec['label']} must be one of: {allowed_str}."
                else:
                    cleaned[field] = ival
        except ValidationError as err:
            errors[field] = err.message

    if errors:
        first_msg = next(iter(errors.values()))
        raise ValidationError(
            f"Invalid clinical input: {first_msg}",
            details=errors,
        )

    return cleaned


def validate_doctor_registration(data: dict) -> dict:
    """Validate doctor provisioning payload (admin-only)."""
    doctor_id = validate_required_str(data, "doctor_id", min_len=3, max_len=50, label="Doctor ID")
    if not DOCTOR_ID_REGEX.match(doctor_id):
        raise ValidationError(
            "Doctor ID may only contain letters, digits, hyphens, and underscores (3-50 chars)."
        )
    name = validate_required_str(data, "name", min_len=2, max_len=100, label="Full name")
    email = validate_required_str(data, "email", min_len=3, max_len=120, label="Email").lower()
    if not validate_email(email):
        raise ValidationError("Invalid email address format.")
    password = data.get("password")
    if not isinstance(password, str):
        raise ValidationError("Password is required.")
    password = password.strip()
    valid_pw, pw_err = validate_password(password, min_length=8)
    if not valid_pw:
        raise ValidationError(pw_err)
    specialization = validate_required_str(
        data, "specialization", min_len=2, max_len=100, label="Specialization"
    )
    clinic_hospital = validate_required_str(
        data, "clinic_hospital", min_len=2, max_len=150, label="Clinic / Hospital"
    )
    phone = validate_required_str(data, "phone", min_len=7, max_len=20, label="Phone number")
    if not PHONE_REGEX.match(phone):
        raise ValidationError("Invalid phone number format.")

    return {
        "doctor_id": doctor_id,
        "name": name,
        "email": email,
        "password": password,
        "specialization": specialization,
        "clinic_hospital": clinic_hospital,
        "phone": phone,
    }
