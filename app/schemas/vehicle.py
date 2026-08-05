import uuid
from datetime import date

from pydantic import BaseModel, ConfigDict, Field, field_validator

# --------------------------------------------------------------------------
# Model yılı sınırları
# --------------------------------------------------------------------------
#
# Sınırsız bırakıldığında kullanıcı 2098 ya da 1200 girebiliyordu; bu değer
# sonra rapor sorgusuna gidip "hiç kayıt yok" sonucu üretiyor ve hatanın
# kaynağı belirsiz kalıyordu.
#
# Alt sınır 1950: daha eski araçlar için kronik arıza veritabanı zaten boş.
# Üst sınır "gelecek yıl": otomotivde model yılı takvimin bir yıl önünde
# gidebilir (2026'da 2027 model satılır), ama iki yıl önü gerçek değildir.
MIN_MODEL_YEAR = 1950


def max_model_year() -> int:
    """Üst sınır çalışma anında hesaplanır -- sabit yazılsa her yıl eskir."""
    return date.today().year + 1


class VehicleBase(BaseModel):
    brand: str = Field(min_length=1, max_length=100)
    model: str = Field(min_length=1, max_length=100)
    engine_code: str | None = Field(default=None, max_length=50)
    year: int
    # Kilometre negatif olamaz; üst sınır 3 milyon km (ticari araçlarda bile
    # aşırı) -- amaç yazım hatasını yakalamak, gerçek aracı reddetmek değil.
    mileage_km: int = Field(default=0, ge=0, le=3_000_000)
    plate: str | None = Field(default=None, max_length=20)
    vin: str | None = Field(default=None, max_length=32)

    @field_validator("year")
    @classmethod
    def _year_in_range(cls, value: int) -> int:
        upper = max_model_year()
        if not (MIN_MODEL_YEAR <= value <= upper):
            raise ValueError(
                f"Model yılı {MIN_MODEL_YEAR}-{upper} aralığında olmalıdır."
            )
        return value


class VehicleCreate(VehicleBase):
    pass


class VehicleUpdate(BaseModel):
    """
    Kısmi güncelleme (PATCH). Tüm alanlar opsiyonel; yalnızca gönderilenler
    değişir.

    `year` doğrulaması burada da tekrarlanır -- güncellemede atlanırsa
    kullanıcı önce geçerli bir yılla kayıt açıp sonra 2098'e çekebilirdi.
    """

    brand: str | None = Field(default=None, min_length=1, max_length=100)
    model: str | None = Field(default=None, min_length=1, max_length=100)
    engine_code: str | None = Field(default=None, max_length=50)
    year: int | None = None
    mileage_km: int | None = Field(default=None, ge=0, le=3_000_000)
    plate: str | None = Field(default=None, max_length=20)
    vin: str | None = Field(default=None, max_length=32)

    @field_validator("year")
    @classmethod
    def _year_in_range(cls, value: int | None) -> int | None:
        if value is None:
            return value
        upper = max_model_year()
        if not (MIN_MODEL_YEAR <= value <= upper):
            raise ValueError(
                f"Model yılı {MIN_MODEL_YEAR}-{upper} aralığında olmalıdır."
            )
        return value


class VehicleRead(VehicleBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    owner_id: uuid.UUID
