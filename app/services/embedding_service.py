"""
Embedding sağlayıcısı soyutlaması.

Claude'un kendi embedding endpoint'i yok — Anthropic, embedding işlemleri için
Voyage AI'yi resmi olarak önerir (bkz. docs.claude.com). Bu modül, sağlayıcıyı
tek noktadan değiştirebilmek için bir Protocol arkasına gizler.

Geliştirme/test ortamında VOYAGE_API_KEY tanımlı değilse `LocalStubEmbeddingProvider`
devreye girer: deterministik (hash tabanlı) sahte vektörler üretir. Bu sayede
API anahtarı olmadan da kod uçtan uca çalışır, ama üretim ortamında gerçek
semantik arama için mutlaka VoyageEmbeddingProvider kullanılmalıdır.
"""
import hashlib
from typing import Protocol

from app.core.config import get_settings
from app.models.chronic_issue import EMBEDDING_DIM

settings = get_settings()


class EmbeddingProvider(Protocol):
    def embed(self, text: str) -> list[float]: ...


class VoyageEmbeddingProvider:
    """Üretim ortamı için Voyage AI istemcisi. `pip install voyageai` gerektirir."""

    def __init__(self, api_key: str, model: str = "voyage-3-lite") -> None:
        import voyageai  # local import: yalnızca bu sınıf kullanıldığında gerekli

        self._client = voyageai.Client(api_key=api_key)
        self._model = model

    def embed(self, text: str) -> list[float]:
        result = self._client.embed([text], model=self._model, input_type="query")
        return result.embeddings[0]


class LocalStubEmbeddingProvider:
    """
    API anahtarı olmadan yerel geliştirme/test için deterministik sahte embedding.
    Gerçek semantik benzerlik ARAMASI YAPMAZ — yalnızca kodun uçtan uca
    çalışmasını sağlar. Üretimde kullanılmamalıdır.
    """

    def embed(self, text: str) -> list[float]:
        digest = hashlib.sha256(text.lower().encode("utf-8")).digest()
        # digest'i EMBEDDING_DIM uzunluğunda, [-1, 1] aralığında bir vektöre yay.
        values = (digest * ((EMBEDDING_DIM // len(digest)) + 1))[:EMBEDDING_DIM]
        return [(b / 127.5) - 1.0 for b in values]


def get_embedding_provider() -> EmbeddingProvider:
    voyage_key = getattr(settings, "voyage_api_key", "") or ""
    if voyage_key:
        return VoyageEmbeddingProvider(api_key=voyage_key)
    return LocalStubEmbeddingProvider()


def semantic_search_available() -> bool:
    """
    Anlamsal arama GERÇEKTEN çalışıyor mu?

    Bunu sormak zorundayız çünkü stub sağlayıcı sessizce devreye giriyor
    ve ürettiği vektörler SHA-256 özetinden geliyor -- yani hiçbir anlamsal
    karşılığı yok. Sonuç: "sgu" gibi anlamsız bir metin bile bir kayda
    "%2 eşleşme" ile bağlanıyor ve kullanıcı bunu gerçek bir ölçüm sanıyor.

    Daha kötüsü: teşhis akışı (RAG) bu eşleşmeleri Claude'a "bu araçta
    bilinen kronik arızalar" diye bağlam olarak veriyordu. Rastgele
    seçilmiş kayıtlarla beslenen bir teşhis, projenin "her iddianın
    arkasında izlenebilir bir kayıt var" iddiasının tam tersi.

    Çalışmayan bir özelliği çalışıyormuş gibi sunmaktansa kapalı olduğunu
    söylemek gerekir.
    """
    return bool(getattr(settings, "voyage_api_key", "") or "")
