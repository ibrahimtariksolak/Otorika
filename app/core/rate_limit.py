"""
Basit, bellek-içi (in-memory) rate limiting.

`/diagnosis` uç noktası her çağrıda bir LLM'e istek attığı için maliyetli;
kötüye kullanıma (ör. bir kullanıcının scripti sürekli teşhis isteği
göndermesi) karşı kullanıcı başına bir üst sınır burada uygulanır.

Not: Bu limiter process içi (in-memory) state tutar. Tek instance'lı bir
dağıtımda (ör. Railway'de tek replica) doğru çalışır. İleride birden fazla
instance/worker ile yatay ölçeklendirme gerekirse, her instance kendi
sayacını tutacağı için limit instance sayısıyla orantılı gevşer -- o noktada
paylaşılan bir backend'e (ör. Redis + slowapi) geçilmelidir. Şimdilik MVP
için bu basit çözüm yeterlidir.
"""
import time
from collections import defaultdict, deque
from threading import Lock

from fastapi import Depends, HTTPException, Request, status

from app.api.deps import get_current_user
from app.models.user import User


class InMemoryRateLimiter:
    """Kullanıcı başına sliding-window rate limit."""

    def __init__(self, max_requests: int, window_seconds: int):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def check(self, key: str) -> tuple[bool, int]:
        """
        `key` için bu isteğe izin var mı kontrol eder; izin varsa isteği
        pencereye kaydeder. Dönüş: (izin_verildi_mi, saniye_cinsinden_bekleme).
        """
        now = time.monotonic()
        with self._lock:
            hits = self._hits[key]
            while hits and now - hits[0] > self.window_seconds:
                hits.popleft()
            if len(hits) >= self.max_requests:
                retry_after = int(self.window_seconds - (now - hits[0])) + 1
                return False, retry_after
            hits.append(now)
            return True, 0

    def reset(self, key: str | None = None) -> None:
        """Testlerde/gerektiğinde sayaçları sıfırlamak için."""
        with self._lock:
            if key is None:
                self._hits.clear()
            else:
                self._hits.pop(key, None)


# Saatte kullanıcı başına en fazla 10 teşhis isteği -- LLM maliyetini makul
# tutarken normal kullanımı (birden fazla araç, birkaç teşhis denemesi)
# engellemeyecek şekilde seçildi.
diagnosis_rate_limiter = InMemoryRateLimiter(max_requests=10, window_seconds=3600)


def enforce_diagnosis_rate_limit(current_user: User = Depends(get_current_user)) -> User:
    """
    `get_current_user` ile aynı sözleşmeye sahip bir drop-in dependency --
    kullanıcıyı doğrular ve döndürür, ayrıca rate limit uygular. Limit
    aşılırsa 429 döner (Retry-After header'ı ile).
    """
    allowed, retry_after = diagnosis_rate_limiter.check(str(current_user.id))
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=(
                f"Çok fazla teşhis isteği gönderildi. "
                f"Lütfen {retry_after} saniye sonra tekrar deneyin."
            ),
            headers={"Retry-After": str(retry_after)},
        )
    return current_user


# Saatte kullanıcı başına en fazla 20 arıza bildirimi. Teşhisten daha yüksek,
# çünkü LLM maliyeti yok; buradaki amaç maliyet değil spam kontrolü -- tek bir
# script'in kronik arıza havuzunu çöp kayıtlarla doldurmasını engellemek.
issue_report_rate_limiter = InMemoryRateLimiter(max_requests=20, window_seconds=3600)


# --------------------------------------------------------------------------
# Kimlik doğrulama uç noktaları -- IP bazlı
# --------------------------------------------------------------------------
#
# Giriş/kayıt uç noktaları henüz kimliği doğrulanmamış istekler alır, bu
# yüzden kullanıcı kimliğine göre sayaç tutulamaz; anahtar IP adresidir.
#
# Sayılar bilinçli olarak farklı:
#   - login  : 10/5dk  -> brute-force parola denemesini yavaşlatır ama
#              yanlış yazan gerçek kullanıcıyı cezalandırmaz
#   - register: 5/saat -> aynı IP'den sahte hesap üretimini sınırlar
login_rate_limiter = InMemoryRateLimiter(max_requests=10, window_seconds=300)
register_rate_limiter = InMemoryRateLimiter(max_requests=5, window_seconds=3600)


def _client_ip(request: Request) -> str:
    """
    İstemci IP'si. Ters vekil (reverse proxy) arkasındaysa X-Forwarded-For
    başlığındaki İLK adres gerçek istemcidir.

    UYARI: Bu başlık istemci tarafından uydurulabilir. Railway/Vercel gibi
    başlığı kendisi yazan bir platformun arkasında güvenilirdir; doğrudan
    internete açık çalıştırılıyorsa güvenilmez ve limit atlatılabilir.
    """
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _enforce_ip_limit(request: Request, limiter: InMemoryRateLimiter, action: str) -> None:
    allowed, retry_after = limiter.check(_client_ip(request))
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=(
                f"Çok fazla {action} denemesi yapıldı. "
                f"Lütfen {retry_after} saniye sonra tekrar deneyin."
            ),
            headers={"Retry-After": str(retry_after)},
        )


def enforce_login_rate_limit(request: Request) -> None:
    """Parola deneme (brute-force) saldırılarını yavaşlatır."""
    _enforce_ip_limit(request, login_rate_limiter, "giriş")


def enforce_register_rate_limit(request: Request) -> None:
    """Aynı IP'den toplu sahte hesap açılmasını sınırlar."""
    _enforce_ip_limit(request, register_rate_limiter, "kayıt")


# --------------------------------------------------------------------------
# Hizli (kayitsiz) teshis -- anonim LLM cagrisi, iki katmanli sinir
# --------------------------------------------------------------------------
#
# Bu uc giris istemedigi icin kullanici basina sayac tutulamaz. IP basina
# sinir tek basina YETMEZ: X-Forwarded-For istemci tarafindan uydurulabilir
# (bkz. _client_ip), yani kararli bir saldirgan her istekte farkli bir IP
# yazip siniri atlatir. Her cagri para harcadigi icin maliyetin bir UST
# SINIRI olmali -- o da IP'den bagimsiz toplam saatlik tavan.
#
#   IP basina : 3/saat  -> merak edip deneyen gercek kullaniciya yeter;
#               daha fazlasini isteyene "garajina ekle" daveti zaten var
#   toplam    : 120/saat -> en kotu durumda bile saatlik maliyet sinirli
quick_diagnosis_ip_limiter = InMemoryRateLimiter(max_requests=3, window_seconds=3600)
quick_diagnosis_global_limiter = InMemoryRateLimiter(max_requests=120, window_seconds=3600)


def enforce_quick_diagnosis_rate_limit(request: Request) -> None:
    # Once IP: kendi sinirina takilan istemci toplam butceden yemesin.
    _enforce_ip_limit(request, quick_diagnosis_ip_limiter, "hızlı teşhis")
    allowed, retry_after = quick_diagnosis_global_limiter.check("global")
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=(
                "Hızlı teşhis şu an yoğun. Lütfen biraz sonra tekrar deneyin "
                "ya da aracını garajına ekleyerek teşhis iste."
            ),
            headers={"Retry-After": str(retry_after)},
        )


def enforce_issue_report_rate_limit(current_user: User = Depends(get_current_user)) -> User:
    """Kullanıcı arıza bildirimi (crowdsource) uç noktası için rate limit."""
    allowed, retry_after = issue_report_rate_limiter.check(str(current_user.id))
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=(
                f"Çok fazla arıza bildirimi gönderildi. "
                f"Lütfen {retry_after} saniye sonra tekrar deneyin."
            ),
            headers={"Retry-After": str(retry_after)},
        )
    return current_user
