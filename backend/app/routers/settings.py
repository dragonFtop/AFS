import os

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import config
from ..db import SessionLocal
from ..models import Setting
from ..schemas import SettingsResponse, SettingsUpdate

router = APIRouter(prefix="/api/settings", tags=["settings"])

DEFAULT_USER = {
    "daily_brief_time": "09:00",
    "email": "",
    "sections": {
        "review": True,
        "quiz": True,
        "report": True,
        "plan": True,
        "hotspot": True,
    },
}

SYSTEM_ENV_MAP = {
    "llm_base_url": "OPENAI_BASE_URL",
    "llm_api_key": "OPENAI_API_KEY",
    "llm_model": "LLM_MODEL",
    "embedding_model": "EMBEDDING_MODEL",
    "hf_endpoint": "HF_ENDPOINT",
    "smtp_host": "SMTP_HOST",
    "smtp_port": "SMTP_PORT",
    "smtp_user": "SMTP_USER",
    "smtp_password": "SMTP_PASSWORD",
    "smtp_from": "SMTP_FROM",
    "smtp_ssl": "SMTP_SSL",
}


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _read_user_settings(db: Session) -> dict:
    row = db.query(Setting).filter(Setting.key == "user_settings").first()
    return row.value if row else DEFAULT_USER


def _read_system_settings() -> dict:
    return {
        "llm_base_url": config.OPENAI_BASE_URL,
        "llm_api_key": config.OPENAI_API_KEY,
        "llm_model": config.LLM_MODEL,
        "embedding_model": config.EMBEDDING_MODEL,
        "hf_endpoint": config.HF_ENDPOINT,
        "smtp_host": config.SMTP_HOST,
        "smtp_port": str(config.SMTP_PORT),
        "smtp_user": config.SMTP_USER,
        "smtp_password": config.SMTP_PASSWORD,
        "smtp_from": config.SMTP_FROM,
        "smtp_ssl": "true" if config.SMTP_SSL else "false",
    }


def _format_env_value(value) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def _write_env(system: dict) -> None:
    env_path = config.BASE_DIR / ".env"
    lines = env_path.read_text(encoding="utf-8").splitlines() if env_path.exists() else []

    for field, env_key in SYSTEM_ENV_MAP.items():
        if field not in system:
            continue
        new_line = f"{env_key}={_format_env_value(system[field])}"
        replaced = False
        for i, line in enumerate(lines):
            if line.strip().startswith(env_key + "="):
                lines[i] = new_line
                replaced = True
                break
        if not replaced:
            lines.append(new_line)

    env_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _apply_to_config(system: dict) -> None:
    """把刚保存的系统配置同步到运行中的 config，无需重启即可生效。"""
    for field, env_key in SYSTEM_ENV_MAP.items():
        if field not in system:
            continue
        value = system[field]
        if env_key == "SMTP_PORT":
            config.SMTP_PORT = int(value)
        elif env_key == "SMTP_SSL":
            config.SMTP_SSL = str(value).lower() == "true"
        else:
            setattr(config, env_key, str(value))

    os.environ["HF_ENDPOINT"] = config.HF_ENDPOINT

    from .. import llm

    llm._llm_client = None


@router.get("", response_model=SettingsResponse)
def get_settings(db: Session = Depends(get_db)):
    return {"user": _read_user_settings(db), "system": _read_system_settings()}


@router.put("", response_model=SettingsResponse)
def update_settings(payload: SettingsUpdate, db: Session = Depends(get_db)):
    if payload.user:
        row = db.query(Setting).filter(Setting.key == "user_settings").first()
        merged = {**_read_user_settings(db), **payload.user}
        if row:
            row.value = merged
        else:
            db.add(Setting(key="user_settings", value=merged))
        db.commit()

    if payload.system:
        _write_env(payload.system)
        _apply_to_config(payload.system)

    return {"user": _read_user_settings(db), "system": _read_system_settings()}
