"""
Bir kullanıcıyı yönetici (admin) yapar.

Neden komut satırından: rol yükseltme HİÇBİR ZAMAN arayüzden yapılmamalı.
Arayüzde "beni admin yap" düğmesi olmayacağı açık; ama "kullanıcıyı admin
yap" düğmesi de tehlikelidir -- bir admin hesabı ele geçirildiğinde saldırgan
kalıcılık sağlamak için yeni adminler üretebilir. İlk admini sunucuya erişimi
olan kişinin oluşturması, sektörde yerleşik yaklaşımdır.

Kullanım:
    python -m scripts.make_admin ornek@eposta.com
    python -m scripts.make_admin ornek@eposta.com --revoke   # yetkiyi geri al
    python -m scripts.make_admin --list                      # mevcut adminler
"""
from __future__ import annotations

import argparse
import sys

from app.db.session import SessionLocal
from app.models.user import User, UserRole


def list_admins() -> None:
    db = SessionLocal()
    try:
        admins = db.query(User).filter(User.role == UserRole.ADMIN).all()
        if not admins:
            print("Kayıtlı yönetici yok.")
            return
        print(f"{len(admins)} yönetici:")
        for user in admins:
            print(f"  - {user.email}  ({user.full_name})")
    finally:
        db.close()


def set_role(email: str, revoke: bool) -> None:
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == email.strip().lower()).first()
        if user is None:
            print(f"HATA: '{email}' e-postasıyla kullanıcı bulunamadı.", file=sys.stderr)
            print("Önce uygulamadan bu e-postayla kayıt olun.", file=sys.stderr)
            raise SystemExit(1)

        target = UserRole.OWNER if revoke else UserRole.ADMIN
        if user.role == target:
            print(f"'{email}' zaten {target.value} rolünde, değişiklik yapılmadı.")
            return

        previous = user.role.value
        user.role = target
        db.add(user)
        db.commit()
        print(f"'{email}' rolü {previous} -> {target.value} olarak güncellendi.")
    finally:
        db.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Kullanıcıyı yönetici yapar.")
    parser.add_argument("email", nargs="?", help="Kullanıcının e-posta adresi")
    parser.add_argument(
        "--revoke", action="store_true", help="Yönetici yetkisini geri al"
    )
    parser.add_argument("--list", action="store_true", help="Mevcut yöneticileri listele")
    args = parser.parse_args()

    if args.list:
        list_admins()
        return
    if not args.email:
        parser.error("E-posta adresi gerekli (ya da --list kullanın).")
    set_role(args.email, args.revoke)


if __name__ == "__main__":
    main()
