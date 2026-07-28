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

from fastapi import Depends, HTTPException, status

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
