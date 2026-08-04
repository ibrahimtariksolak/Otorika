"""Ortak FastAPI dependency'leri (auth dahil)."""
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.user import User, UserRole

_bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Kimlik doğrulama gerekli (Authorization: Bearer <token>).",
        )

    user_id = decode_access_token(credentials.credentials)
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Geçersiz veya süresi dolmuş token.",
        )

    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Kullanıcı bulunamadı.")
    return user


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """
    Yalnızca admin rolündeki kullanıcılara izin verir.

    Yetkilendirmenin TEK gerçek sınırı burasıdır. Arayüzde admin
    bağlantılarını gizlemek bir güvenlik önlemi değildir -- kullanıcı
    /admin adresine elle gidebilir ya da API'yi doğrudan çağırabilir.
    Bu yüzden her admin uç noktası bu dependency'i kullanmak zorundadır.

    401 değil 403 dönüyoruz: kullanıcı kimliğini doğrulamış durumda,
    sorun kimlik değil yetki.
    """
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bu işlem için yönetici yetkisi gerekli.",
        )
    return current_user


def get_current_user_optional(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    db: Session = Depends(get_db),
) -> User | None:
    """
    Girişi ZORUNLU KILMAYAN kimlik çözümleyici.

    Herkese açık ama giriş yapmış kullanıcı için ekstra davranışı olan uç
    noktalar içindir -- örn. satın alma öncesi rapor hesap gerektirmez, ama
    kullanıcı giriş yapmışsa sorgu geçmişine kaydedilir.

    Geçersiz/süresi dolmuş token 401 ile reddedilmez, None döner: kullanıcının
    token'ı bayatladı diye herkese açık bir sayfanın kırılması doğru olmaz.
    """
    if credentials is None:
        return None
    user_id = decode_access_token(credentials.credentials)
    if user_id is None:
        return None
    return db.get(User, user_id)
