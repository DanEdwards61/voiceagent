"""
Config Loader
Loads per-client YAML configuration files from the clients/ directory.
"""

from pathlib import Path
import yaml

CLIENTS_DIR = Path(__file__).parent.parent / "clients"


def load_client_config(client_id: str) -> dict | None:
    """
    Load and return the config for a given client_id.
    Reads clients/{client_id}.yaml and injects client_id into the returned dict.
    Returns None if the file doesn't exist or can't be parsed.
    """
    config_path = CLIENTS_DIR / f"{client_id}.yaml"
    if not config_path.exists():
        print(f"[CONFIG] No config file found for client '{client_id}' at {config_path}")
        return None

    try:
        with open(config_path) as f:
            config = yaml.safe_load(f)
        config["client_id"] = client_id
        return config
    except Exception as e:
        print(f"[CONFIG] Failed to load config for '{client_id}': {e}")
        return None


def get_skill_config(config: dict, skill_name: str) -> dict | None:
    """
    Return the config block for a skill if it exists and is enabled.
    Returns None if the skill is absent or has enabled: false.
    """
    skill_cfg = config.get("skills", {}).get(skill_name)
    if skill_cfg and skill_cfg.get("enabled"):
        return skill_cfg
    return None
