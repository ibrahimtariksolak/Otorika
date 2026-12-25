"""
Uygulama genelinde kullanilan konfigurasyon.
Tum gizli degerler .env dosyasindan okunur (bkz. .env.example).
"""
from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Genel
    app_name: str = "Otorika API"
    environment: str = "development"
    api_v1_prefix: str = "/api/v1"

    # CORS: virgülle ayrılmış izinli origin listesi (ör.
    # "https://otorika.vercel.app,https://www.otorika.com"). Geliştirmede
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
    database_url: str = "postgresql+psycopg://otorika:otorika@localhost:5432/otorika"

    # LLM teshisi ACIK MI. Varsayilan KAPALI (2026-12-25 karari: "bu etapta
    # LLM baglamayacagiz"). Kapaliyken iki POST teshis ucu 503 doner ve LLM
    # istemcisi HIC kurulmaz -- anahtar bos diye sessizce bos bir "teshis"
    # dondurmek yerine (bkz. CLAUDE.md "sessiz basarisizlik"). Web ve mobil
    # arayuz bu yuzden teshis ekranlarini gostermez. Kod silinmedi cunku
    # ileride resmi ucretli API ile geri acilmasi bekleniyor.
    llm_enabled: bool = False

    # Claude API (teshis modulu icin; yalnizca llm_enabled=true iken)
    # anthropic_base_url bos ise gercek Anthropic API'ye gidilir. Yerel/ucretsiz
    # model (or. Ollama uzerinden DeepSeek-R1) kullanmak icin bunu bir LiteLLM
    # proxy adresine (or. http://localhost:4000) ayarlayin -- bkz. README
    # "Yerel LLM ile calistirma" bolumu.
    anthropic_api_key: str = ""
    anthropic_base_url: str = ""
    anthropic_model: str = "claude-sonnet-5"

    # Uretimde vetlenmemis bir LLM saglayicisina izin verir. VARSAYILAN
    # KAPALI ve oyle kalmali; aciklamasi asagidaki dogrulayicida.
    llm_allow_untrusted_provider: bool = False

    # Embedding / RAG (kronik ariza eslestirmesi icin)
    voyage_api_key: str = ""
    embedding_model: str = "voyage-3-lite"
    chronic_issue_match_top_k: int = 5
    chronic_issue_min_similarity: float = 0.75

    # Guvenlik
    jwt_secret: str = "CHANGE_ME_IN_PRODUCTION"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 24

    @property
    def is_production(self) -> bool:
        return self.environment.strip().lower() in ("production", "prod")

    @model_validator(mode="after")
    def _refuse_untrusted_llm_in_production(self) -> "Settings":
        """
        Uretimde vetlenmemis bir LLM ucuna baglanmayi REDDEDER.

        NEDEN BU KONTROL VAR

        Gelistirme sirasinda ucretsiz saglayicilar kullanmak makul ve
        ucuz: LiteLLM proxy'si sayesinde `ANTHROPIC_BASE_URL` bir yerel
        Ollama'ya ya da Google AI Studio'nun ucretsiz Gemini katmanina
        yonlendirilebiliyor ve backend kodu hic degismiyor.

        Ama tam da bu kolaylik bir tuzak: ayni `.env` uretime kopyalanirsa
        hicbir sey hata vermez, sistem calismaya devam eder ve GERCEK
        KULLANICI VERISI o uca akmaya baslar. Sessiz, gorunmez, geri
        alinamaz.

        Riskin somut olcusu, LLM'e giden istemin icerigi (bkz.
        diagnosis_service.run_diagnosis):

            Kullanicinin ariza tarifi: {user_description}

        `user_description` SERBEST METINDIR. Kullanicilar oraya servis
        adi, semt, plaka, telefon yazar. `run_diagnosis` bu metni artik
        LLM'e gondermeden ONCE seed/redact.py ile maskeliyor (yuksek
        guvenle: e-posta, telefon, VIN, plaka, adres, URL) -- ama kisi
        adlari gibi desen ile ayirt edilemeyen alanlar maskelenemez (bkz.
        seed/redact.py "durust sinir" notu). Bu yuzden asagidaki kontrol
        hala gecerli: maskeleme tek basina yeterli guvence degil.

        Ucretsiz katmanlarin tipik sarti, gonderilen istemlerin modeli
        gelistirmek icin kullanilmasi ve insan degerlendiricilerce
        incelenebilmesidir. KVKK acisindan bu iki ayri mesele dogurur:
        yurt disina aktarim (m.9) ve saglayicinin veriyi sizin adiniza
        islemek yerine KENDI amaci icin kullanmasi -- ki bu onu ayri bir
        veri sorumlusu yapar.

        NEDEN "base_url dolu" olcut olarak yeterli

        Proxy'nin arkasinda ne oldugunu kod goremez; `http://localhost:4000`
        bir Ollama da olabilir, disariya cikan bir kopru de. Dolayisiyla
        tek durustu olcut sudur: uretimde ya resmi API'ye dogrudan
        konusulur (base_url bos), ya da yetkili biri saglayiciyi
        DEGERLENDIRDIGINI acikca beyan eder.

        Bayragi acmak bir hata degil, bir BEYANDIR: "bu ucu inceledim,
        sozlesmesi var, verimle egitim yapmiyor."
        """
        if (
            self.is_production
            and self.anthropic_base_url.strip()
            and not self.llm_allow_untrusted_provider
        ):
            raise ValueError(
                "ENVIRONMENT=production iken ANTHROPIC_BASE_URL dolu: istekler "
                f"resmî API yerine {self.anthropic_base_url.strip()!r} adresine "
                "gidiyor ve kod bu adresin arkasında ne olduğunu göremiyor.\n\n"
                "Kullanıcının arıza tarifi serbest metindir; içinde kişisel veri "
                "olabilir. Ücretsiz LLM katmanları gönderilen istemleri model "
                "eğitimi için kullanır ve insan değerlendiriciler inceleyebilir "
                "-- bu, KVKK açısından yurt dışına aktarım ve sağlayıcının veriyi "
                "kendi amacıyla işlemesi demektir.\n\n"
                "Çözüm: üretimde ANTHROPIC_BASE_URL'i boş bırakıp resmî API'ye "
                "bağlanın. Sağlayıcıyı gerçekten değerlendirdiyseniz ve sözleşmeniz "
                "varsa LLM_ALLOW_UNTRUSTED_PROVIDER=true ile açıkça beyan edin."
            )
        return self

    @model_validator(mode="after")
    def _refuse_insecure_production_defaults(self) -> "Settings":
        """
        Uretimde degistirilmemis/guvensiz varsayilan degerlerle acilmayi
        REDDEDER: JWT_SECRET hala ornek deger ise ya da CORS_ORIGINS "*"
        birakilmissa.

        NEDEN BU KONTROL VAR

        Ikisi de ayni sekilde basarisiz olur: gelistirmede zararsiz bir
        varsayilan, .env kopyalanip uretime tasindiginda hicbir hata
        vermeden CANLIYA cikar.

        - JWT_SECRET=CHANGE_ME_IN_PRODUCTION ile imzalanan bir token,
          bu deger herkesce bilindigi (repo + .env.example icinde acik)
          icin sahtelenebilir -- kimlik dogrulamanin tamami boşa cikar.
        - CORS_ORIGINS=* + allow_credentials=True (bkz. app/main.py),
          herhangi bir sitenin kullanicinin tarayicisi uzerinden
          kimlik dogrulanmis istek atmasina izin verir.

        Bayrak/escape-hatch YOK -- bu ikisinin dogru degeri her zaman
        acik ve gizli bir sebep gerektirmez (LLM ucu kontrolunun aksine).
        Cozum daima ayni: .env'de gercek bir deger girin.
        """
        if not self.is_production:
            return self

        problems: list[str] = []
        if self.jwt_secret.strip() == "CHANGE_ME_IN_PRODUCTION":
            problems.append(
                "JWT_SECRET hala ornek deger 'CHANGE_ME_IN_PRODUCTION' -- "
                "gercek, rastgele uretilmis bir deger girin (ör. "
                "`python -c \"import secrets; print(secrets.token_urlsafe(48))\"`)."
            )
        if self.cors_origins.strip() == "*":
            problems.append(
                "CORS_ORIGINS hala '*' -- allow_credentials=True ile birlikte "
                "herhangi bir origin'in kimlik dogrulanmis istek atmasina izin "
                "verir. Gercek frontend domain'inizi girin, ör. "
                "CORS_ORIGINS=https://otorika.vercel.app"
            )
        if problems:
            raise ValueError(
                "ENVIRONMENT=production iken guvensiz varsayilan deger(ler) "
                "tespit edildi:\n\n" + "\n".join(f"- {p}" for p in problems)
            )
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
