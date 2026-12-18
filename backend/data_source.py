"""
مصدر بيانات العطور.

الترتيب:
1) لو USE_FIREBASE=1 (الافتراضي) ومعاك ملف الـ Service Account -> يقرأ من Firestore
   (مع كاش محلي في .cache/perfumes.json عشان ما نقرأش من Firestore كل مرة).
2) لو حصل أي خطأ أو الملف مش موجود -> يرجع تلقائيًا لملف perfumes_enriched.csv.

الـ credentials: إما ملف (FIREBASE_CREDENTIALS) أو محتوى JSON كامل في
متغير بيئة FIREBASE_CREDENTIALS_JSON (مفيد عند الاستضافة).

الصور: لو العطر ليه cloudinary_url بنستخدمه، وإلا بنستخدم image_url القديم.
"""
import csv
import json
import os
import time
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent / ".env")
except ImportError:
    pass

BASE_DIR = Path(__file__).parent
CSV_FILE = BASE_DIR / "perfumes_enriched.csv"
CACHE_FILE = BASE_DIR / ".cache" / "perfumes.json"


def _clean(record):
    """نخلي كل القيم نصوص (زي ما كانت من الـ CSV) عشان باقي الكود يفضل شغال."""
    return {k: ("" if v is None else str(v)) for k, v in record.items()}


def _load_csv():
    with open(CSV_FILE, encoding="utf-8-sig") as f:
        return [_clean(r) for r in csv.DictReader(f)]


def get_firebase_credential():
    from firebase_admin import credentials

    raw_json = os.environ.get("FIREBASE_CREDENTIALS_JSON")
    if raw_json:
        return credentials.Certificate(json.loads(raw_json))

    cred_path = Path(os.environ.get("FIREBASE_CREDENTIALS", "serviceAccountKey.json"))
    if not cred_path.is_absolute():
        cred_path = BASE_DIR / cred_path
    if not cred_path.exists():
        raise FileNotFoundError(f"Firebase credentials not found: {cred_path}")
    return credentials.Certificate(str(cred_path))


def _load_firestore():
    import firebase_admin
    from firebase_admin import firestore

    if not firebase_admin._apps:
        firebase_admin.initialize_app(get_firebase_credential())

    collection = os.environ.get("FIRESTORE_COLLECTION", "perfumes")
    docs = firestore.client().collection(collection).stream()
    return [_clean(d.to_dict()) for d in docs]


def _read_cache():
    hours = float(os.environ.get("FIRESTORE_CACHE_HOURS", "24"))
    if hours <= 0 or not CACHE_FILE.exists():
        return None
    if time.time() - CACHE_FILE.stat().st_mtime > hours * 3600:
        return None
    try:
        return json.loads(CACHE_FILE.read_text(encoding="utf-8"))
    except Exception:
        return None


def _write_cache(rows):
    try:
        CACHE_FILE.parent.mkdir(exist_ok=True)
        CACHE_FILE.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass


def load_perfumes():
    rows, source = None, "csv"

    if os.environ.get("USE_FIREBASE", "1") == "1":
        rows = _read_cache()
        if rows:
            source = "firestore-cache"
        else:
            try:
                rows = _load_firestore()
                if rows:
                    _write_cache(rows)
                    source = "firestore"
                else:
                    rows = None
            except Exception as error:
                print(f"[data_source] Firestore unavailable ({error}); using CSV.")
                rows = None

    if not rows:
        rows = _load_csv()
        source = "csv"

    # الصورة: Cloudinary أولًا ثم الرابط القديم
    for row in rows:
        row["image_url"] = row.get("cloudinary_url") or row.get("image_url", "")

    rows.sort(key=lambda r: r.get("id", ""))  # ترتيب ثابت بغض النظر عن المصدر
    print(f"[data_source] Loaded {len(rows)} perfumes from {source}.")
    return rows

def normalize_gender(value):
    value = str(value or "").strip().lower()
    aliases = {"men": "men", "male": "men", "man": "men", "for men": "men", "masculine": "men", "رجالي": "men", "women": "women", "female": "women", "woman": "women", "for women": "women", "feminine": "women", "حريمي": "women", "نسائي": "women", "unisex": "unisex", "women and men": "unisex", "men and women": "unisex", "for women and men": "unisex", "للجنسين": "unisex"}
    return aliases.get(value, "")

def perfume_gender(record):
    return normalize_gender(record.get("gender")) or normalize_gender(record.get("target_gender"))
