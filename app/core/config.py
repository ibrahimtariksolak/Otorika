"""
Uygulama genelinde kullanilan konfigurasyon.
Tum gizli degerler .env dosyasindan okunur (bkz. .env.example).
"""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Genel
    app_name: str = "OtoIQ API"
    environment: str = "development"
    api_v1_prefix: str = "/api/v1"

    # CORS: virgülle ayrılmış izinli origin listesi (ör.
    # "https://otoiq.vercel.app,https://www.otoiq.com"). Geliştirmede
    # varsayılan "*" ile her origin'e izin verilir; üretimde (deployment)
    # bu değeri gerçek frontend domain'inize ayarlamanız gerekir -- aksi
    # halde (önceki davranışta olduğu gibi) origin listesi boş kalıp
    # frontend API'ye hiç erişemez.
    cors_origins: str = "*"

    @property
    def cors_origin_list(self) -> list[str]:
        if self.cors_origins.strip() == "*":
            return ["*"]
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    # Veritabani
    database_url: str = "postgresql+psycopg://otoiq:otoiq@localhost:5432/otoiq"

    # Claude API (teshis modulu icin)
    # anthropic_base_url bos ise gercek Anthropic API'ye gidilir. Yerel/ucretsiz
    # model (or. Ollama uzerinden DeepSeek-R1) kullanmak icin bunu bir LiteLLM
    # proxy adresine (or. http://localhost:4000) ayarlayin -- bkz. README
    # "Yerel LLM ile calistirma" bolumu.
    anthropic_api_key: str = ""
    anthropic_base_url: str = ""
    anthropic_model: str = "claude-sonnet-5"

    # Embedding / RAG (kronik ariza eslestirmesi icin)
    voyage_api_key: str = ""
    embedding_model: str = "voyage-3-lite"
    chronic_issue_match_top_k: int = 5
    chronic_issue_min_similarity: float = 0.75

    # Harita entegrasyonu (servis eslestirme modulu)
    mapbox_token: str = ""

    # Guvenlik
    jwt_secret: str = "CHANGE_ME_IN_PRODUCTION"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 24


@lru_cache
def get_settings() -> Settings:
    return Settings()
