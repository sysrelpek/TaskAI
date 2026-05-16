import os

class ApplicationConfigurationService:
    @staticmethod
    def load_environment_variables(env_file_path: str = "config.env") -> None:
        if os.path.exists(env_file_path):
            with open(env_file_path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#") or "=" not in line: continue
                    key, value = line.split("=", 1)
                    os.environ[key.strip()] = value.strip()

    @classmethod
    def get_string(cls, key: str, default_value: str = "") -> str:
        return os.environ.get(key, default_value)

    @classmethod
    def get_int(cls, key: str, default_value: int = 0) -> int:
        try: return int(os.environ.get(key, str(default_value)))
        except ValueError: return default_value
