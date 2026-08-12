"""
Üretimde vetlenmemiş LLM ucuna bağlanma koruması -- veritabanı gerektirmez.

NEDEN BU DOSYA VAR

Geliştirmede ücretsiz bir LLM sağlayıcısı kullanmak makul: LiteLLM proxy'si
sayesinde `ANTHROPIC_BASE_URL` yerel bir Ollama'ya ya da Google AI Studio'nun
ücretsiz Gemini katmanına yönlendirilebiliyor ve backend kodu hiç değişmiyor.

Tam da bu kolaylık bir tuzak: aynı `.env` üretime kopyalanırsa hiçbir şey
hata vermez, sistem çalışmaya devam eder ve gerçek kullanıcı verisi o uca
akmaya başlar. Sessiz, görünmez, geri alınamaz.

Riskin somut ölçüsü, LLM'e giden istemin içeriği:

    Kullanicinin ariza tarifi: {user_description}

`user_description` serbest metindir; kullanıcılar oraya servis adı, semt,
plaka, telefon yazar. Ücretsiz katmanların tipik şartı, gönderilen
istemlerin model eğitiminde kullanılması ve insan değerlendiricilerce
incelenebilmesidir.

Aşağıdaki testler korumanın hem DOĞRU durumlarda patladığını hem de
geliştirmeyi engellemediğini sınar.
"""
import pytest
from pydantic import ValidationError

from app.core.config import Settings

_PROXY = "http://localhost:4000"

# Üretimde ayrıca kontrol edilen JWT_SECRET/CORS_ORIGINS varsayılanlarının
# (bkz. test_production_defaults_guard.py) bu dosyadaki testleri yanlış
# sebepten patlatmaması için güvenli değerler -- burada test edilen şey
# yalnızca LLM ucu koruması.
_SAFE_PROD_OVERRIDES = {"jwt_secret": "gercek-bir-sir", "cors_origins": "https://example.com"}


def _settings(**overrides) -> Settings:
    """
    Ayarları .env'den BAĞIMSIZ kurar.

    `_env_file=None` kritik: aksi hâlde geliştiricinin gerçek .env dosyası
    okunur ve test onun içeriğine göre rastgele geçip kalır.
    """
    return Settings(_env_file=None, **overrides)


@pytest.mark.parametrize("environment", ["production", "PRODUCTION", "prod", " Production "])
def test_production_refuses_untrusted_llm_endpoint(environment):
    """
    Üretimde dolu bir base_url ile uygulama AÇILMAMALI.

    Ortam adı yazımı serbest olduğu için (`prod`, `PRODUCTION`, boşluklu)
    hepsi aynı şekilde ele alınmalı -- büyük/küçük harf farkı yüzünden
    korumanın atlanması, korumanın hiç olmamasından beterdir.
    """
    with pytest.raises(ValidationError) as exc:
        _settings(environment=environment, anthropic_base_url=_PROXY, **_SAFE_PROD_OVERRIDES)

    message = str(exc.value)
    assert "ANTHROPIC_BASE_URL" in message
    assert "LLM_ALLOW_UNTRUSTED_PROVIDER" in message, "çözüm yolu söylenmeli"
    assert _PROXY in message, "hangi adrese gidildiği söylenmeli"


def test_development_is_not_blocked():
    """
    Geliştirmede serbest olmalı -- korumanın amacı bu değil.

    Ücretsiz sağlayıcıyla denemeyi zorlaştırırsak koruma, kapatılmak için
    bir engele dönüşür.
    """
    settings = _settings(environment="development", anthropic_base_url=_PROXY)
    assert settings.anthropic_base_url == _PROXY


def test_production_with_official_api_is_allowed():
    """base_url boşsa resmî API'ye gidiliyordur; kısıtlanacak bir şey yok."""
    settings = _settings(
        environment="production", anthropic_api_key="sk-gercek", **_SAFE_PROD_OVERRIDES
    )
    assert settings.is_production
    assert settings.anthropic_base_url == ""


def test_explicit_declaration_unblocks_production():
    """
    Bayrak açıksa geçilmeli.

    Bu bir kaçış deliği değil, bir BEYAN: "bu ucu inceledim, sözleşmesi
    var, verimle eğitim yapmıyor." Karar yetkili birine ait; kodun işi o
    kararın kazara değil bilerek alınmasını sağlamak.
    """
    settings = _settings(
        environment="production",
        anthropic_base_url=_PROXY,
        llm_allow_untrusted_provider=True,
        **_SAFE_PROD_OVERRIDES,
    )
    assert settings.anthropic_base_url == _PROXY


def test_flag_defaults_to_closed():
    """
    Varsayılan KAPALI olmalı.

    Açık bir varsayılan, korumayı yalnızca ismen var kılardı.
    """
    assert _settings().llm_allow_untrusted_provider is False


def test_whitespace_only_base_url_is_not_treated_as_configured():
    """
    Yalnızca boşluktan ibaret bir değer "ayarlanmış" sayılmamalı.

    `.env` dosyalarında `ANTHROPIC_BASE_URL= ` gibi satırlar sık görülür;
    bunu gerçek bir adres sanıp üretimi durdurmak yanlış alarm olurdu.
    """
    settings = _settings(
        environment="production", anthropic_base_url="   ", **_SAFE_PROD_OVERRIDES
    )
    assert settings.is_production
