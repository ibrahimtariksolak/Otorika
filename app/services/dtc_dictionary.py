"""
OBD-II jenerik arıza kodu sözlüğü (Türkçe).

Kapsam ve sınırlar -- katkı vermeden önce okuyun:

- YALNIZCA jenerik kodlar: P0xxx, P2xxx, U0xxx. Bunların anlamı SAE J2012 ile
  tüm markalarda aynıdır. P1xxx, B1xxx, C1xxx, U1xxx gibi ÜRETİCİYE ÖZEL
  kodlar buraya GİRMEZ: aynı kod Renault'da başka, Ford'da başka bir şey
  demektir. Eskiden sözlükte "C1000 = şasi genel arızası" vardı; bu, tek bir
  markanın anlamını herkese genellemekti ve kaldırıldı. Üreticiye özel kodlar
  dtc_service'teki yapısal çözümlemeyle ("üreticiye özel şanzıman kodu")
  cevaplanır.
- Metinler Otorika'nın KENDİ Türkçe ifadesidir. SAE J2012'nin İngilizce
  başlıkları telifli bir standardın metnidir; bir kodun ne anlama geldiği
  (olgu) değil, o cümlenin kendisi korunur. Bu yüzden başka bir sitenin ya da
  veri setinin açıklamaları buraya kopyalanmaz -- açık kaynak bir depoda bu
  doğrudan telif ihlali olur.
- "Olası nedenler" en sık rastlanan nedenlerdir, tam liste değildir ve sıra
  bir olasılık iddiası taşımaz. Arayüz bunu böyle sunar.
- Aciliyet: high = sürüşe devam etmek hasarı büyütebilir ya da güvenliği
  etkiler; medium = yakın zamanda bakılmalı; low = acil değil.

Tekrarlayan aileler (silindir 1..8, oksijen sensörü bank/sensör, vites 1..5)
elle tek tek yazılmak yerine küçük üreticilerle kurulur: aynı cümlenin sekiz
kopyasında bir tanesinin yanlış düzeltilmesi riskini ortadan kaldırır.
"""
from __future__ import annotations

from dataclasses import dataclass

from app.services.issue_category import IssueCategory as C


@dataclass(frozen=True)
class Entry:
    title: str
    description: str
    urgency: str  # low | medium | high
    causes: tuple[str, ...]
    category: C | None = None


KNOWN: dict[str, Entry] = {}


def _add(code: str, title: str, description: str, urgency: str,
         causes: tuple[str, ...], category: C | None = None) -> None:
    # Aynı kodun iki kez tanımlanması sessizce sonuncuyu kazandırırdı;
    # sözlük büyüdükçe bu kolayca olur. Modül yüklenirken patlasın.
    if code in KNOWN:
        raise ValueError(f"DTC sözlüğünde yinelenen kod: {code}")
    if urgency not in ("low", "medium", "high"):
        raise ValueError(f"{code}: geçersiz aciliyet {urgency!r}")
    KNOWN[code] = Entry(title, description, urgency, causes, category)


# Sensör devresi kodları çoğu zaman dörtlü gelir: devre / aralık-performans /
# düşük / yüksek. Nedenler de ortaktır, yalnızca sensör adı değişir.
_CIRCUIT_CAUSES = ("Sensör arızası", "Kablo veya konnektörde kopukluk/oksitlenme")
_LOW_CAUSES = ("Sensör arızası", "Sinyal kablosunda kısa devre (şaseye)", "Konnektör teması")
_HIGH_CAUSES = ("Sensör arızası", "Sinyal kablosunda kopukluk", "Şase bağlantısı zayıf")


def _sensor_quad(base: int, name: str, category: C, perf_causes: tuple[str, ...],
                 *, urgency: str = "medium", prefix: str = "P0") -> None:
    """
    base: devre kodu; base+1 aralık/performans, base+2 düşük, base+3 yüksek.

    `name` küçük harfle başlar ve cümle içinde olduğu gibi kullanılır;
    başlıkta yalnızca ilk harf büyütülür. str.lower() kullanılmıyor: hem
    kısaltmaları bozar ("(MAF)" -> "(maf)") hem Türkçe I/İ'yi yanlış çevirir.
    """
    title = name[0].upper() + name[1:]

    def code(n: int) -> str:
        return f"{prefix}{n:03d}"

    _add(code(base), f"{title} devre arızası",
         f"Motor kontrol ünitesi, {name} devresinde bir arıza algıladı.",
         urgency, _CIRCUIT_CAUSES, category)
    _add(code(base + 1), f"{title} sinyali aralık dışı / performans sorunu",
         f"{title} çalışıyor ama bildirdiği değer diğer sensörlerle ya da beklenen "
         f"aralıkla tutarlı değil.",
         urgency, perf_causes, category)
    _add(code(base + 2), f"{title} sinyali düşük",
         f"{title} devresinden beklenenden düşük gerilim geliyor.",
         urgency, _LOW_CAUSES, category)
    _add(code(base + 3), f"{title} sinyali yüksek",
         f"{title} devresinden beklenenden yüksek gerilim geliyor.",
         urgency, _HIGH_CAUSES, category)


# ---------------------------------------------------------------------------
# P00xx -- değişken supap zamanlaması, oksijen sensörü ısıtıcıları, yakıt basıncı
# ---------------------------------------------------------------------------

for bank, (circ, adv, ret, b_circ, b_adv, b_ret) in {
    1: ("P0010", "P0011", "P0012", "P0013", "P0014", "P0015"),
    2: ("P0020", "P0021", "P0022", "P0023", "P0024", "P0025"),
}.items():
    _vvt_causes = ("Motor yağı seviyesi düşük veya yanlış viskozitede",
                   "VVT (değişken supap zamanlama) solenoidi kirli/arızalı",
                   "Triger zinciri uzaması")
    _add(circ, f"Eksantrik ayar ünitesi \"A\" devre arızası (bank {bank})",
         "Emme eksantriği zamanlamasını ayarlayan solenoidin elektrik devresinde arıza var.",
         "medium", ("VVT solenoidi arızası", "Kablo/konnektör sorunu"), C.ENGINE)
    _add(adv, f"Eksantrik \"A\" zamanlaması fazla avans (bank {bank})",
         "Emme eksantriği, kontrol ünitesinin istediğinden daha ileri konumda kalıyor.",
         "medium", _vvt_causes, C.ENGINE)
    _add(ret, f"Eksantrik \"A\" zamanlaması fazla rötar (bank {bank})",
         "Emme eksantriği, kontrol ünitesinin istediğinden daha geri konumda kalıyor.",
         "medium", _vvt_causes, C.ENGINE)
    _add(b_circ, f"Eksantrik ayar ünitesi \"B\" devre arızası (bank {bank})",
         "Egzoz eksantriği zamanlamasını ayarlayan solenoidin elektrik devresinde arıza var.",
         "medium", ("VVT solenoidi arızası", "Kablo/konnektör sorunu"), C.ENGINE)
    _add(b_adv, f"Eksantrik \"B\" zamanlaması fazla avans (bank {bank})",
         "Egzoz eksantriği, kontrol ünitesinin istediğinden daha ileri konumda kalıyor.",
         "medium", _vvt_causes, C.ENGINE)
    _add(b_ret, f"Eksantrik \"B\" zamanlaması fazla rötar (bank {bank})",
         "Egzoz eksantriği, kontrol ünitesinin istediğinden daha geri konumda kalıyor.",
         "medium", _vvt_causes, C.ENGINE)

_correlation_causes = ("Triger zinciri/kayışı uzaması veya diş atlaması",
                       "Zincir gerdirici arızası", "Krank veya eksantrik sensörü arızası")
for code, bank, sensor in (("P0016", 1, "A"), ("P0017", 1, "B"),
                           ("P0018", 2, "A"), ("P0019", 2, "B")):
    _add(code, f"Krank–eksantrik konum uyumsuzluğu (bank {bank}, sensör {sensor})",
         "Krank mili ile eksantrik mili sensörlerinin bildirdiği konumlar birbirini "
         "tutmuyor. Zamanlama kaymışsa motor ciddi hasar görebilir.",
         "high", _correlation_causes, C.ENGINE)

for code, bank, sensor in (("P0030", 1, 1), ("P0036", 1, 2),
                           ("P0050", 2, 1), ("P0056", 2, 2)):
    _add(code, f"Oksijen sensörü ısıtıcı kontrol devresi (bank {bank}, sensör {sensor})",
         "Oksijen sensörünü hızla çalışma sıcaklığına getiren ısıtıcının kontrol "
         "devresinde arıza var.",
         "low", ("Oksijen sensörü ısıtıcısı yanmış", "Sigorta veya kablo sorunu"), C.FUEL)

_add("P0087", "Yakıt rayı basıncı çok düşük",
     "Yakıt rayındaki basınç beklenen değerin altında; güç kaybı ve stop etme görülebilir.",
     "high", ("Yakıt filtresi tıkalı", "Yüksek basınç pompası aşınması",
              "Enjektör geri dönüş kaçağı", "Depo içi besleme pompası zayıf"), C.FUEL)
_add("P0088", "Yakıt rayı basıncı çok yüksek",
     "Yakıt rayındaki basınç izin verilen sınırın üstünde.",
     "high", ("Basınç regülatörü/dozaj valfi arızası", "Yakıt basınç sensörü arızası"), C.FUEL)
_add("P0089", "Yakıt basınç regülatörü performans sorunu",
     "Yakıt basıncı, regülatörün hedeflediği değeri takip edemiyor.",
     "medium", ("Basınç regülatörü arızası", "Yakıt filtresi tıkalı", "Basınç sensörü arızası"), C.FUEL)
_add("P0093", "Yakıt sisteminde büyük kaçak",
     "Yakıt basıncı hızla düşüyor; sistemde büyük bir kaçak olabilir. Yangın riski "
     "nedeniyle araç kontrol edilmeden kullanılmamalı.",
     "high", ("Yakıt hattı veya bağlantı kaçağı", "Enjektör sızdırması",
              "Yüksek basınç pompası kaçağı"), C.FUEL)

# ---------------------------------------------------------------------------
# P01xx -- hava/yakıt ölçümü sensörleri, oksijen sensörleri, karışım
# ---------------------------------------------------------------------------

_sensor_quad(100, "hava debimetresi (MAF)", C.FUEL,
             ("Debimetre kirlenmesi", "Hava filtresi tıkalı", "Emme hattında kaçak"))
_sensor_quad(105, "emme manifoldu basınç sensörü (MAP)", C.FUEL,
             ("Sensör hortumu çatlak/çıkmış", "Emme hattında kaçak", "Sensör arızası"))
_add("P0110", "Emme havası sıcaklık sensörü devre arızası",
     "Emilen havanın sıcaklığını ölçen sensörün devresinde arıza var.",
     "low", _CIRCUIT_CAUSES, C.FUEL)
_add("P0112", "Emme havası sıcaklık sensörü sinyali düşük",
     "Sensör, olduğundan çok daha sıcak hava bildiriyor (düşük gerilim).",
     "low", _LOW_CAUSES, C.FUEL)
_add("P0113", "Emme havası sıcaklık sensörü sinyali yüksek",
     "Sensör, olduğundan çok daha soğuk hava bildiriyor (yüksek gerilim).",
     "low", _HIGH_CAUSES, C.FUEL)
_sensor_quad(115, "motor soğutma suyu sıcaklık sensörü", C.ENGINE,
             ("Termostat arızası", "Sensör arızası", "Soğutma suyu seviyesi düşük"))
_sensor_quad(120, "gaz kelebeği/pedal konum sensörü \"A\"", C.FUEL,
             ("Gaz kelebeği gövdesi kirli", "Sensör aşınması", "Konnektör teması"))
_add("P0125", "Kapalı çevrim için soğutma suyu sıcaklığı yetersiz",
     "Motor, yakıt kontrolünün sensörlere göre çalışmasına yetecek sıcaklığa geç "
     "ulaşıyor ya da hiç ulaşmıyor.",
     "low", ("Termostat açık kalmış", "Soğutma suyu sıcaklık sensörü arızası"), C.ENGINE)
_add("P0128", "Motor çalışma sıcaklığına ulaşamıyor",
     "Soğutma suyu sıcaklığı beklenen sürede termostatın açılma sıcaklığına çıkmıyor; "
     "yakıt tüketimi artar, kalorifer geç ısınır.",
     "medium", ("Termostat açık kalmış", "Soğutma suyu sıcaklık sensörü arızası"), C.ENGINE)

_O2_SERIES = {
    # (devre, düşük, yüksek, yavaş, aktivite yok, ısıtıcı): (bank, sensör)
    (130, 131, 132, 133, 134, 135): (1, 1),
    (136, 137, 138, 139, 140, 141): (1, 2),
    (150, 151, 152, 153, 154, 155): (2, 1),
    (156, 157, 158, 159, 160, 161): (2, 2),
}
for (circ, low, high, slow, idle, heater), (bank, sensor) in _O2_SERIES.items():
    where = f"bank {bank}, sensör {sensor}"
    role = ("katalizörden önce, karışımı ölçer" if sensor == 1
            else "katalizörden sonra, katalizörün verimini izler")
    _add(f"P0{circ}", f"Oksijen (lambda) sensörü devre arızası ({where})",
         f"Oksijen sensörünün ({role}) devresinde arıza var.",
         "medium", ("Oksijen sensörü arızası", "Kablo/konnektör hasarı"), C.FUEL)
    _add(f"P0{low}", f"Oksijen sensörü gerilimi düşük ({where})",
         "Sensör sürekli fakir karışım bildiriyor ya da sinyal kablosu şaseye kaçıyor.",
         "medium", ("Oksijen sensörü arızası", "Sensörden önce egzoz kaçağı",
                    "Kablo kısa devresi"), C.FUEL)
    _add(f"P0{high}", f"Oksijen sensörü gerilimi yüksek ({where})",
         "Sensör sürekli zengin karışım bildiriyor ya da sinyal kablosu gerilime kaçıyor.",
         "medium", ("Oksijen sensörü arızası", "Enjektör sızdırması", "Kablo kısa devresi"), C.FUEL)
    _add(f"P0{slow}", f"Oksijen sensörü yavaş tepki veriyor ({where})",
         "Sensör karışımdaki değişime olması gerekenden yavaş cevap veriyor; genelde yaşlanma belirtisidir.",
         "low", ("Oksijen sensörü ömrünü doldurmuş", "Sensörde yağ/antifriz kalıntısı"), C.FUEL)
    _add(f"P0{idle}", f"Oksijen sensöründen sinyal gelmiyor ({where})",
         "Sensörün çıkışı değişmiyor; ya sensör ölmüş ya da devre kopuk.",
         "medium", ("Oksijen sensörü arızası", "Kablo kopukluğu", "Isıtıcı çalışmıyor"), C.FUEL)
    _add(f"P0{heater}", f"Oksijen sensörü ısıtıcı devre arızası ({where})",
         "Sensörün ısıtıcı devresinde arıza var; soğuk motorda karışım kontrolü gecikir.",
         "low", ("Isıtıcı elemanı yanmış", "Sigorta veya kablo sorunu"), C.FUEL)

for code, bank, kind in (("P0170", 1, None), ("P0171", 1, "lean"), ("P0172", 1, "rich"),
                         ("P0173", 2, None), ("P0174", 2, "lean"), ("P0175", 2, "rich")):
    if kind is None:
        _add(code, f"Yakıt düzeltme arızası (bank {bank})",
             "Kontrol ünitesi karışımı düzeltmek için izin verilen sınıra kadar müdahale "
             "etti ve yine de hedefe ulaşamadı.",
             "medium", ("Emme kaçağı", "Yakıt basıncı sorunu", "Debimetre veya oksijen sensörü"), C.FUEL)
    elif kind == "lean":
        _add(code, f"Karışım fakir (bank {bank})",
             "Motora giden karışımda yakıta göre fazla hava var; tekleme ve güç kaybı görülebilir.",
             "medium", ("Emme manifoldu veya vakum hortumu kaçağı", "Debimetre kirli",
                        "Yakıt pompası zayıf / filtre tıkalı", "Enjektör tıkalı"), C.FUEL)
    else:
        _add(code, f"Karışım zengin (bank {bank})",
             "Motora giden karışımda havaya göre fazla yakıt var; tüketim artar, katalizör zarar görebilir.",
             "medium", ("Enjektör sızdırması", "Yakıt basıncı yüksek", "Debimetre hatalı ölçüm",
                        "Hava filtresi tıkalı"), C.FUEL)

_sensor_quad(190, "yakıt rayı basınç sensörü", C.FUEL,
             ("Sensör arızası", "Gerçek basınç sorunu (pompa/regülatör)"))

# ---------------------------------------------------------------------------
# P02xx -- enjektörler, aşırı ısınma, turbo
# ---------------------------------------------------------------------------

_add("P0200", "Enjektör devre arızası",
     "Enjektörlerin elektrik devrelerinden birinde ya da ortak beslemede arıza var.",
     "high", ("Enjektör bobini arızası", "Kablo demeti hasarı", "Enjektör sürücü devresi"), C.FUEL)
for cyl in range(1, 9):
    _add(f"P020{cyl}", f"Enjektör devre arızası (silindir {cyl})",
         f"{cyl}. silindirin enjektör devresinde kopukluk ya da kısa devre var; "
         f"o silindir teklemeye başlar.",
         "high", ("Enjektör bobini arızası", "Konnektör/kablo hasarı"), C.FUEL)

_add("P0217", "Motor aşırı ısınma durumu",
     "Soğutma suyu sıcaklığı güvenli sınırın üstüne çıktı. Araç hemen durdurulmalı; "
     "devam etmek silindir kapak contasını ve motoru bozabilir.",
     "high", ("Soğutma suyu eksik / kaçak", "Termostat kapalı kalmış", "Fan çalışmıyor",
              "Su pompası arızası", "Silindir kapak contası"), C.ENGINE)
_add("P0218", "Şanzıman yağı aşırı ısınma durumu",
     "Şanzıman yağı sıcaklığı güvenli sınırın üstünde; şanzımanın iç parçaları zarar görebilir.",
     "high", ("Şanzıman yağı eskimiş/eksik", "Şanzıman yağ soğutucusu tıkalı",
              "Ağır yük/römork çekme"), C.TRANSMISSION)
_add("P0219", "Motor aşırı devir durumu",
     "Motor izin verilen en yüksek devrin üstüne çıktı.",
     "medium", ("Yanlış vitese düşürme", "Devir sensörü hatalı sinyal"), C.ENGINE)
_add("P0230", "Yakıt pompası birincil devre arızası",
     "Yakıt pompasını süren röle ya da devrede arıza var; motor çalışmayabilir.",
     "high", ("Yakıt pompası rölesi", "Sigorta", "Kablo/konnektör"), C.FUEL)
_add("P0234", "Turbo aşırı basınç",
     "Turbo beslemesi izin verilen sınırın üstüne çıkıyor; motor kendini korumak için güç kesebilir.",
     "high", ("Wastegate/aktüatör sıkışması", "Basınç sensörü arızası",
              "Yazılım değişikliği (chip tuning)"), C.FUEL)
_sensor_quad(235, "turbo besleme basınç sensörü \"A\"", C.FUEL,
             ("Sensör arızası", "Basınç hortumu çatlak", "Turbo performans sorunu"))
_add("P0243", "Turbo wastegate solenoidi \"A\" devre arızası",
     "Turbo basıncını sınırlayan wastegate'i süren solenoidin devresinde arıza var.",
     "medium", ("Solenoid arızası", "Vakum hortumu çatlak", "Kablo/konnektör"), C.FUEL)
_add("P0299", "Turbo yetersiz basınç",
     "Turbo beklenen besleme basıncını üretemiyor; belirgin güç kaybı hissedilir.",
     "high", ("Turbo aktüatör/VNT mekanizması sıkışması",
              "Emme hattında kaçak (intercooler hortumu)",
              "Turbo kanat mekanizmasında kurum", "Turbo aşınması"), C.FUEL)

# ---------------------------------------------------------------------------
# P03xx -- tekleme, vuruntu, krank/eksantrik sensörleri, ateşleme, kızdırma
# ---------------------------------------------------------------------------

_add("P0300", "Rastgele silindirlerde tekleme",
     "Birden fazla silindirde düzensiz ateşleme algılandı. Sürekli teklemede yanmamış "
     "yakıt katalizörü kısa sürede bozar.",
     "high", ("Buji/bobin arızası", "Enjektör arızası", "Emme kaçağı",
              "Sıkıştırma kaybı", "Yakıt kalitesi"), C.ENGINE)
for cyl in range(1, 9):
    _add(f"P030{cyl}", f"Silindir {cyl}'de tekleme",
         f"{cyl}. silindirde ateşleme düzensiz. Buji ya da bobin o silindirde "
         f"başka bir silindirle yer değiştirilerek arızanın peşinden gidip gitmediği denenebilir.",
         "high", ("Buji aşınmış", "Ateşleme bobini arızası", "Enjektör arızası",
                  "Supap veya segman kaynaklı sıkıştırma kaybı"), C.ENGINE)

_add("P0325", "Vuruntu sensörü 1 devre arızası (bank 1)",
     "Vuruntu sensörünün devresinde arıza var; kontrol ünitesi güvenlik için ateşlemeyi "
     "geciktirir, güç ve tüketim kötüleşir.",
     "medium", ("Vuruntu sensörü arızası", "Kablo hasarı", "Sensör sıkma torku yanlış"), C.ENGINE)
_add("P0326", "Vuruntu sensörü 1 aralık dışı / performans (bank 1)",
     "Vuruntu sensörü sinyali beklenen aralıkta değil.",
     "medium", ("Sensör arızası", "Gerçek vuruntu (düşük oktan yakıt)", "Motor mekanik sesi"), C.ENGINE)
_add("P0327", "Vuruntu sensörü 1 sinyali düşük (bank 1)",
     "Vuruntu sensöründen beklenenden düşük sinyal geliyor.",
     "medium", _LOW_CAUSES, C.ENGINE)
_add("P0328", "Vuruntu sensörü 1 sinyali yüksek (bank 1)",
     "Vuruntu sensöründen beklenenden yüksek sinyal geliyor.",
     "medium", _HIGH_CAUSES, C.ENGINE)
_add("P0330", "Vuruntu sensörü 2 devre arızası (bank 2)",
     "İkinci sıra silindirlerin vuruntu sensörü devresinde arıza var.",
     "medium", ("Vuruntu sensörü arızası", "Kablo hasarı"), C.ENGINE)

_sensor_quad(335, "krank mili konum sensörü \"A\"", C.ENGINE,
             ("Sensör arızası", "Sensör ile volan dişlisi arasında kir/metal tozu",
              "Volan dişlisi hasarı"), urgency="high")
_add("P0339", "Krank mili konum sensörü \"A\" kesintili sinyal",
     "Krank sensörü sinyali ara ara kayboluyor; motor sürüş sırasında aniden stop edebilir.",
     "high", ("Sensör arızası", "Gevşek konnektör", "Kablo sürtünmesi"), C.ENGINE)
_sensor_quad(340, "eksantrik mili konum sensörü \"A\" (bank 1)", C.ENGINE,
             ("Sensör arızası", "Triger zamanlaması kaymış", "Eksantrik tetik çarkı hasarı"))
_add("P0345", "Eksantrik mili konum sensörü \"A\" devre arızası (bank 2)",
     "İkinci sıra silindirlerin eksantrik sensörü devresinde arıza var.",
     "medium", _CIRCUIT_CAUSES, C.ENGINE)

for cyl, letter in zip(range(1, 9), "ABCDEFGH"):
    _add(f"P035{cyl}", f"Ateşleme bobini \"{letter}\" devre arızası (silindir {cyl})",
         f"{cyl}. silindirin ateşleme bobininin birincil/ikincil devresinde arıza var; "
         f"genelde o silindirde tekleme de görülür.",
         "high", ("Ateşleme bobini arızası", "Bobin konnektörü/kablosu", "Buji"), C.ENGINE)

_add("P0380", "Kızdırma bujisi devresi \"A\" arızası",
     "Dizel motorda kızdırma bujilerinin devresinde arıza var; soğukta zor çalışma ve "
     "ilk dakikalarda beyaz duman görülür.",
     "medium", ("Kızdırma bujisi yanmış", "Kızdırma rölesi/modülü", "Kablo"), C.ENGINE)
_add("P0381", "Kızdırma bujisi gösterge lambası devre arızası",
     "Gösterge panelindeki kızdırma uyarı lambasının devresinde arıza var.",
     "low", ("Lamba/gösterge devresi", "Kablo"), C.ELECTRICAL)
_add("P0382", "Kızdırma bujisi devresi \"B\" arızası",
     "Dizel motorda ikinci kızdırma devresinde arıza var.",
     "medium", ("Kızdırma bujisi yanmış", "Kızdırma rölesi/modülü"), C.ENGINE)

# ---------------------------------------------------------------------------
# P04xx -- emisyon: EGR, katalizör, EVAP, fan
# ---------------------------------------------------------------------------

_add("P0400", "EGR akış arızası",
     "Egzoz gazı geri dönüşüm (EGR) akışı beklenen değerde değil.",
     "medium", ("EGR valfi kurumlanmış", "EGR hattı tıkalı", "EGR sensörü"), C.FUEL)
_add("P0401", "EGR akışı yetersiz",
     "EGR sistemi beklenen akışı sağlayamıyor; dizelde çok sık görülür.",
     "medium", ("EGR valfi kurum bağlaması", "EGR soğutucusu tıkalı",
                "EGR borusu tıkanması"), C.FUEL)
_add("P0402", "EGR akışı aşırı",
     "EGR valfi gereğinden fazla egzoz gazını emmeye geri veriyor; rölantide titreme olabilir.",
     "medium", ("EGR valfi açık kalmış", "EGR kontrol solenoidi arızası"), C.FUEL)
_add("P0403", "EGR kontrol devresi arızası",
     "EGR valfini süren devrede arıza var.",
     "medium", ("EGR valfi motoru/solenoidi", "Kablo/konnektör"), C.FUEL)
_add("P0404", "EGR kontrol devresi aralık dışı / performans",
     "EGR valfi istenen konuma gelmiyor ya da konum geri bildirimi tutarsız.",
     "medium", ("EGR valfi sıkışması (kurum)", "EGR konum sensörü"), C.FUEL)
_add("P0405", "EGR sensörü \"A\" sinyali düşük",
     "EGR konum sensöründen beklenenden düşük gerilim geliyor.",
     "medium", _LOW_CAUSES, C.FUEL)
_add("P0406", "EGR sensörü \"A\" sinyali yüksek",
     "EGR konum sensöründen beklenenden yüksek gerilim geliyor.",
     "medium", _HIGH_CAUSES, C.FUEL)
_add("P0410", "İkincil hava enjeksiyon sistemi arızası",
     "Soğuk çalıştırmada egzoza hava basan ikincil hava sisteminde arıza var.",
     "low", ("İkincil hava pompası arızası", "Kontrol valfi", "Hortum çatlağı"), C.FUEL)
_add("P0411", "İkincil hava enjeksiyonu yanlış akış",
     "İkincil hava sisteminin akışı beklenen değerde değil.",
     "low", ("Pompa zayıf", "Çek valf tıkalı", "Hortum kaçağı"), C.FUEL)

for code, bank, warmup in (("P0420", 1, False), ("P0421", 1, True),
                           ("P0430", 2, False), ("P0431", 2, True)):
    title = (f"Ön katalizör ısınma verimi düşük (bank {bank})" if warmup
             else f"Katalizör verimi eşiğin altında (bank {bank})")
    _add(code, title,
         "Katalitik konvertörün dönüştürme verimi düşük. Önce motorun tekleme ya da yağ "
         "yakma gibi katalizörü bozan bir sorunu olmadığından emin olunmalı; yoksa yeni "
         "katalizör de kısa sürede bozulur.",
         "medium", ("Katalizör ömrünü doldurmuş", "Arka oksijen sensörü arızası",
                    "Motorda yağ yakma veya tekleme", "Egzoz kaçağı"), C.FUEL)

_add("P0440", "Yakıt buharı (EVAP) sistemi arızası",
     "Depodaki yakıt buharını toplayan sistemde bir arıza var.",
     "low", ("Depo kapağı", "EVAP hortumu", "Purge veya havalandırma valfi"), C.FUEL)
_add("P0441", "EVAP sistemi yanlış purge akışı",
     "Kömür kanisterinden motora çekilen buhar akışı beklenen değerde değil.",
     "low", ("Purge valfi arızası", "Hortum tıkalı/çatlak"), C.FUEL)
_add("P0442", "EVAP sisteminde küçük kaçak",
     "Yakıt buharı sisteminde küçük bir kaçak tespit edildi.",
     "low", ("Depo kapağı contası", "EVAP hortumunda kılcal çatlak", "Purge valfi"), C.FUEL)
_add("P0443", "EVAP purge kontrol valfi devre arızası",
     "Purge valfini süren devrede arıza var.",
     "low", ("Purge valfi bobini", "Kablo/konnektör"), C.FUEL)
_add("P0446", "EVAP havalandırma kontrol devresi arızası",
     "Kanister havalandırma valfinin devresinde ya da kendisinde arıza var.",
     "low", ("Havalandırma valfi tıkalı/arızalı", "Kanister filtresi tıkalı"), C.FUEL)
_add("P0449", "EVAP havalandırma valfi/solenoidi devre arızası",
     "Kanister havalandırma solenoidinin elektrik devresinde arıza var.",
     "low", ("Solenoid arızası", "Kablo/konnektör"), C.FUEL)
_add("P0455", "EVAP sisteminde büyük kaçak",
     "Yakıt buharı sisteminde büyük bir kaçak tespit edildi; en sık sebep açık ya da "
     "gevşek depo kapağıdır.",
     "low", ("Depo kapağı gevşek/arızalı", "EVAP hortumu çıkmış/çatlak",
             "Purge valfi açık kalmış"), C.FUEL)
_add("P0456", "EVAP sisteminde çok küçük kaçak",
     "Yakıt buharı sisteminde çok küçük bir kaçak tespit edildi.",
     "low", ("Depo kapağı contası", "Hortum bağlantısı"), C.FUEL)
_sensor_quad(460, "yakıt seviye sensörü \"A\"", C.FUEL,
             ("Depo içi şamandıra/sensör aşınması", "Konnektör teması"), urgency="low")
_add("P0480", "Soğutma fanı 1 kontrol devresi arızası",
     "Radyatör fanını süren devrede arıza var; trafikte aşırı ısınma riski doğar.",
     "high", ("Fan rölesi", "Fan motoru", "Sigorta veya kablo"), C.ENGINE)
_add("P0481", "Soğutma fanı 2 kontrol devresi arızası",
     "İkinci radyatör fanını süren devrede arıza var.",
     "medium", ("Fan rölesi", "Fan motoru", "Kablo"), C.ENGINE)

# ---------------------------------------------------------------------------
# P05xx -- araç hızı, rölanti, yağ basıncı, gerilim
# ---------------------------------------------------------------------------

_add("P0500", "Araç hız sensörü \"A\" arızası",
     "Araç hız sensöründen sinyal gelmiyor; hız göstergesi, vites geçişleri ve ABS etkilenebilir.",
     "medium", ("Hız sensörü arızası", "Kablo/konnektör", "ABS tekerlek sensörü (bazı araçlarda)"),
     C.ELECTRICAL)
_add("P0501", "Araç hız sensörü \"A\" aralık dışı / performans",
     "Hız sensörünün bildirdiği hız diğer verilerle tutarlı değil.",
     "medium", ("Sensör arızası", "Lastik ölçüsü değiştirilmiş", "Kablo"), C.ELECTRICAL)
_add("P0502", "Araç hız sensörü \"A\" sinyali düşük",
     "Hız sensöründen beklenenden düşük sinyal geliyor.",
     "medium", _LOW_CAUSES, C.ELECTRICAL)
_add("P0503", "Araç hız sensörü \"A\" kesintili/düzensiz sinyal",
     "Hız sensörü sinyali ara ara kayboluyor ya da sıçrıyor.",
     "medium", ("Sensör arızası", "Gevşek konnektör", "Elektriksel parazit"), C.ELECTRICAL)
_add("P0505", "Rölanti kontrol sistemi arızası",
     "Rölanti devrini ayarlayan sistem hedef devri tutturamıyor.",
     "medium", ("Gaz kelebeği/rölanti valfi kirli", "Emme kaçağı"), C.ENGINE)
_add("P0506", "Rölanti devri beklenenden düşük",
     "Motor rölantide hedeflenen devrin altında dönüyor; stop etme eğilimi olabilir.",
     "low", ("Gaz kelebeği kirli", "Rölanti valfi tıkalı", "Klima/alternatör yükü"), C.ENGINE)
_add("P0507", "Rölanti devri beklenenden yüksek",
     "Motor rölantide hedeflenen devrin üstünde dönüyor.",
     "low", ("Emme veya vakum kaçağı", "Gaz kelebeği tam kapanmıyor"), C.ENGINE)
_add("P0520", "Motor yağ basıncı sensörü/müşiri devre arızası",
     "Yağ basıncını ölçen sensörün devresinde arıza var. Gerçek basınç kaybı ile "
     "sensör arızası ayırt edilmeden araç uzun süre kullanılmamalı.",
     "high", ("Yağ basınç sensörü arızası", "Kablo/konnektör"), C.ENGINE)
_add("P0521", "Motor yağ basıncı sensörü aralık dışı / performans",
     "Yağ basıncı sensörü beklenmeyen değerler bildiriyor.",
     "high", ("Yağ seviyesi düşük", "Yanlış viskozitede yağ", "Yağ pompası aşınması",
              "Sensör arızası"), C.ENGINE)
_add("P0522", "Motor yağ basıncı sensörü sinyali düşük",
     "Sensör çok düşük yağ basıncı bildiriyor. Gerçekse motor dakikalar içinde hasar görebilir.",
     "high", ("Yağ seviyesi düşük", "Yağ pompası arızası", "Sensör/kablo kısa devresi"), C.ENGINE)
_add("P0523", "Motor yağ basıncı sensörü sinyali yüksek",
     "Sensör beklenenden yüksek yağ basıncı bildiriyor.",
     "medium", ("Sensör arızası", "Sinyal kablosu kopuk"), C.ENGINE)
_add("P0524", "Motor yağ basıncı çok düşük",
     "Motor yağ basıncı güvenli sınırın altında. Motor hemen durdurulmalı ve yağ seviyesi "
     "kontrol edilmeli.",
     "high", ("Yağ seviyesi düşük / kaçak", "Yağ pompası aşınması", "Yağ süzgeci tıkalı",
              "Yatak aşınması"), C.ENGINE)
_add("P0530", "Klima soğutucu basınç sensörü \"A\" devre arızası",
     "Klima gaz basıncı sensörünün devresinde arıza var; klima kompresörü devreye girmeyebilir.",
     "low", _CIRCUIT_CAUSES, C.ELECTRICAL)
_add("P0532", "Klima soğutucu basınç sensörü \"A\" sinyali düşük",
     "Sensör çok düşük gaz basıncı bildiriyor; gaz eksik olabilir.",
     "low", ("Klima gazı eksik/kaçak", "Sensör arızası"), C.ELECTRICAL)
_add("P0533", "Klima soğutucu basınç sensörü \"A\" sinyali yüksek",
     "Sensör çok yüksek gaz basıncı bildiriyor.",
     "low", ("Fazla gaz dolumu", "Kondenser tıkalı/fan çalışmıyor", "Sensör arızası"), C.ELECTRICAL)
_add("P0560", "Sistem gerilimi arızası",
     "Araç elektrik sisteminin gerilimi kararsız ya da beklenen aralıkta değil.",
     "medium", ("Akü", "Alternatör", "Şase bağlantıları"), C.ELECTRICAL)
_add("P0562", "Sistem gerilimi düşük",
     "Araç elektrik sistemindeki gerilim beklenen değerin altında.",
     "medium", ("Akü zayıf/ömrünü doldurmuş", "Alternatör arızası",
                "Şarj kablosu/kontak sorunu"), C.ELECTRICAL)
_add("P0563", "Sistem gerilimi yüksek",
     "Araç elektrik sistemindeki gerilim beklenen değerin üstünde; elektronik üniteler zarar görebilir.",
     "high", ("Alternatör konjektörü (voltaj regülatörü) arızası", "Takviye cihazı bağlıyken çalıştırma"),
     C.ELECTRICAL)
_add("P0571", "Fren müşiri \"A\" devre arızası",
     "Fren pedalı müşirinin devresinde arıza var; stop lambaları ve hız sabitleyici etkilenebilir.",
     "medium", ("Fren müşiri arızası/ayarsız", "Kablo"), C.BRAKES)

# ---------------------------------------------------------------------------
# P06xx -- kontrol ünitesi ve çıkış devreleri
# ---------------------------------------------------------------------------

_add("P0600", "Seri haberleşme hattı arızası",
     "Motor kontrol ünitesi diğer bir üniteyle seri hat üzerinden haberleşemiyor.",
     "medium", ("Haberleşme hattı kablosu", "Karşı ünite arızası"), C.ELECTRICAL)
for code, what in (("P0601", "bellek sağlama toplamı (checksum) hatası"),
                   ("P0602", "programlama hatası"),
                   ("P0603", "kalıcı bellek (KAM) hatası"),
                   ("P0604", "RAM hatası"),
                   ("P0605", "ROM hatası"),
                   ("P0606", "işlemci arızası"),
                   ("P0607", "performans sorunu")):
    _add(code, f"Kontrol ünitesi dahili {what}",
         "Motor kontrol ünitesi kendi iç denetiminde bir hata buldu. Önce besleme ve şase "
         "bağlantıları kontrol edilmeli; ünite değişimi ya da yazılım güncellemesi gerekebilir.",
         "high" if code in ("P0601", "P0606") else "medium",
         ("Akü/besleme gerilimi sorunu", "Şase bağlantısı", "Yazılım hatası",
          "Kontrol ünitesi arızası"), C.ELECTRICAL)
_add("P0627", "Yakıt pompası \"A\" kontrol devresi açık",
     "Yakıt pompasını süren kontrol devresinde kopukluk var; motor çalışmayabilir.",
     "high", ("Yakıt pompası rölesi/modülü", "Kablo/konnektör", "Yakıt pompası"), C.FUEL)
_add("P0641", "Sensör referans gerilimi \"A\" devre arızası",
     "Kontrol ünitesinin sensörlere verdiği 5 V referans hattında sorun var; aynı anda "
     "birçok sensör kodu görülebilir.",
     "high", ("Sensörlerden birinde kısa devre", "Kablo demeti hasarı"), C.ELECTRICAL)
_add("P0651", "Sensör referans gerilimi \"B\" devre arızası",
     "İkinci 5 V referans hattında sorun var.",
     "high", ("Sensörlerden birinde kısa devre", "Kablo demeti hasarı"), C.ELECTRICAL)
_add("P0670", "Kızdırma bujisi kontrol modülü devre arızası",
     "Dizel kızdırma modülünün kontrol devresinde arıza var.",
     "medium", ("Kızdırma modülü/rölesi", "Kablo"), C.ENGINE)
for cyl in range(1, 7):
    _add(f"P067{cyl}", f"Kızdırma bujisi devre arızası (silindir {cyl})",
         f"{cyl}. silindirin kızdırma bujisi devresinde arıza var; çoğu zaman buji yanmıştır.",
         "low", ("Kızdırma bujisi yanmış", "Konnektör/kablo"), C.ENGINE)

# ---------------------------------------------------------------------------
# P07xx -- şanzıman
# ---------------------------------------------------------------------------

_add("P0700", "Şanzıman kontrol sistemi arızası",
     "Şanzıman kontrol ünitesi bir arıza bildiriyor; ayrıntı için şanzıman modülünün "
     "kendi kodları okutulmalı.",
     "high", ("Şanzıman yağı eskimiş/seviyesi düşük", "Solenoid valf arızası",
              "Kontrol ünitesi arızası"), C.TRANSMISSION)
_add("P0705", "Vites konum (PRNDL) sensörü devre arızası",
     "Vites kolunun hangi konumda olduğunu bildiren sensörde arıza var; marş basmayabilir "
     "ya da geri vites lambası yanmayabilir.",
     "medium", ("Vites konum sensörü/müşiri ayarsız veya arızalı", "Kablo"), C.TRANSMISSION)
_add("P0710", "Şanzıman yağı sıcaklık sensörü \"A\" devre arızası",
     "Şanzıman yağı sıcaklık sensörünün devresinde arıza var.",
     "medium", _CIRCUIT_CAUSES, C.TRANSMISSION)
_add("P0715", "Şanzıman giriş/türbin devri sensörü \"A\" devre arızası",
     "Şanzıman giriş milinin devrini ölçen sensörde arıza var; sert ya da hatalı vites "
     "geçişleri görülür.",
     "high", ("Devir sensörü arızası", "Kablo/konnektör", "Şanzıman içi sorun"), C.TRANSMISSION)
_add("P0720", "Şanzıman çıkış devri sensörü devre arızası",
     "Şanzıman çıkış milinin devrini ölçen sensörde arıza var.",
     "high", ("Devir sensörü arızası", "Kablo/konnektör"), C.TRANSMISSION)
_add("P0725", "Motor devri giriş devresi arızası",
     "Şanzıman kontrol ünitesi motor devri bilgisini alamıyor.",
     "medium", ("Haberleşme/kablo sorunu", "Krank sensörü"), C.TRANSMISSION)
_add("P0730", "Yanlış vites oranı",
     "Şanzımanın giriş ve çıkış devirleri seçili vitesin oranını tutmuyor; şanzıman "
     "içinde kayma olabilir.",
     "high", ("Şanzıman yağı eksik/eskimiş", "Kavrama paketleri aşınmış",
              "Solenoid valf arızası"), C.TRANSMISSION)
for gear in range(1, 6):
    _add(f"P073{gear}", f"{gear}. viteste yanlış oran",
         f"{gear}. viteste giriş ve çıkış devirleri beklenen oranı tutmuyor; o viteste kayma var.",
         "high", ("Şanzıman yağı eksik/eskimiş", "İlgili kavrama/fren bandı aşınmış",
                  "Solenoid valf"), C.TRANSMISSION)
_add("P0736", "Geri viteste yanlış oran",
     "Geri viteste giriş ve çıkış devirleri beklenen oranı tutmuyor.",
     "high", ("Şanzıman yağı eksik/eskimiş", "Geri vites kavraması aşınmış"), C.TRANSMISSION)
_add("P0740", "Tork konvertörü kilitleme solenoidi devre arızası",
     "Tork konvertörünü kilitleyen kavramanın solenoid devresinde arıza var; yüksek "
     "hızda devir yüksek kalır, tüketim artar.",
     "medium", ("Kilitleme solenoidi arızası", "Kablo/konnektör"), C.TRANSMISSION)
_add("P0741", "Tork konvertörü kilitleme kavraması performans / açık kalma",
     "Tork konvertörü kilitleme kavraması devreye girmiyor ya da kayıyor.",
     "medium", ("Şanzıman yağı eskimiş", "Kilitleme kavraması aşınmış", "Solenoid"), C.TRANSMISSION)
for code, letter in (("P0750", "A"), ("P0755", "B"), ("P0760", "C"),
                     ("P0765", "D"), ("P0770", "E")):
    _add(code, f"Vites solenoidi \"{letter}\" arızası",
         f"Otomatik şanzımanda vites geçişini yöneten \"{letter}\" solenoidinin devresinde "
         f"ya da kendisinde arıza var; şanzıman acil durum moduna geçebilir.",
         "high", ("Solenoid arızası", "Şanzıman yağı kirli", "Kablo/konnektör"), C.TRANSMISSION)
_add("P0780", "Vites geçiş arızası",
     "Şanzıman istenen vitese geçemedi ya da geçiş beklenenden uzun sürdü.",
     "high", ("Şanzıman yağı eksik/eskimiş", "Solenoid valf", "Valf gövdesi"), C.TRANSMISSION)
_add("P0850", "Park/boş konum müşiri giriş devresi arızası",
     "Aracın park ya da boşta olduğunu bildiren müşirde arıza var.",
     "low", ("Müşir ayarsız/arızalı", "Kablo"), C.TRANSMISSION)

# ---------------------------------------------------------------------------
# P2xxx -- partikül filtresi, gaz kelebeği, karışım, turbo, SCR
# ---------------------------------------------------------------------------

_add("P2002", "Partikül filtresi (DPF) verimi düşük (bank 1)",
     "DPF beklenen filtreleme verimini sağlayamıyor; genelde tıkanma ya da filtrenin "
     "delinmesi/sökülmesi göstergesidir.",
     "high", ("Kısa mesafe kullanımı (rejenerasyon tamamlanmıyor)",
              "Diferansiyel basınç sensörü arızası", "DPF hasarlı veya sökülmüş"), C.FUEL)
_add("P2003", "Partikül filtresi (DPF) verimi düşük (bank 2)",
     "İkinci egzoz hattındaki DPF beklenen verimi sağlayamıyor.",
     "high", ("Rejenerasyon tamamlanmıyor", "Basınç sensörü arızası"), C.FUEL)
_add("P2015", "Emme manifoldu kapakçık konum sensörü aralık dışı (bank 1)",
     "Emme manifoldundaki girdap/runner kapakçıklarının konumu beklenen değerde değil.",
     "medium", ("Kapakçık mekanizması kurumla sıkışmış", "Aktüatör arızası",
                "Konum sensörü"), C.FUEL)
_add("P2096", "Katalizör sonrası yakıt düzeltmesi çok fakir (bank 1)",
     "Arka oksijen sensörüne göre karışım sürekli fakir tarafta kalıyor.",
     "medium", ("Egzoz kaçağı", "Emme kaçağı", "Oksijen sensörü"), C.FUEL)
_add("P2097", "Katalizör sonrası yakıt düzeltmesi çok zengin (bank 1)",
     "Arka oksijen sensörüne göre karışım sürekli zengin tarafta kalıyor.",
     "medium", ("Enjektör sızdırması", "Oksijen sensörü", "Katalizör verimi"), C.FUEL)
_add("P2101", "Gaz kelebeği motoru devresi aralık dışı / performans",
     "Elektronik gaz kelebeğinin motoru istenen konumu sağlayamıyor; araç acil durum "
     "moduna (güç sınırlı) geçebilir.",
     "high", ("Gaz kelebeği gövdesi kirli/arızalı", "Konnektör", "Kablo"), C.FUEL)
_add("P2135", "Gaz kelebeği/pedal konum sensörü A–B gerilim uyumsuzluğu",
     "Aynı konumu ölçen iki sensörün değerleri birbirini tutmuyor; araç güç sınırlı moda "
     "geçebilir.",
     "high", ("Gaz kelebeği gövdesi sensörü aşınmış", "Konnektör teması"), C.FUEL)
_add("P2138", "Gaz pedalı konum sensörü D–E gerilim uyumsuzluğu",
     "Gaz pedalındaki iki sensörün değerleri birbirini tutmuyor; araç güç sınırlı moda geçebilir.",
     "high", ("Gaz pedalı sensörü aşınmış", "Konnektör/kablo"), C.FUEL)
_add("P2187", "Rölantide karışım çok fakir (bank 1)",
     "Karışım yalnızca rölantide fakirleşiyor; çoğunlukla küçük bir vakum kaçağı demektir.",
     "medium", ("Vakum hortumu çatlak", "Emme manifoldu contası", "Karter havalandırma (PCV) valfi"),
     C.FUEL)
_add("P2188", "Rölantide karışım çok zengin (bank 1)",
     "Karışım yalnızca rölantide zenginleşiyor.",
     "medium", ("Enjektör sızdırması", "Purge valfi açık kalmış", "Debimetre"), C.FUEL)
_add("P2195", "Oksijen sensörü sinyali fakirde takılı (bank 1, sensör 1)",
     "Ön oksijen sensörü sürekli fakir karışım bildiriyor.",
     "medium", ("Oksijen sensörü arızası", "Emme kaçağı", "Sensörden önce egzoz kaçağı"), C.FUEL)
_add("P2196", "Oksijen sensörü sinyali zenginde takılı (bank 1, sensör 1)",
     "Ön oksijen sensörü sürekli zengin karışım bildiriyor.",
     "medium", ("Oksijen sensörü arızası", "Enjektör sızdırması", "Yakıt basıncı yüksek"), C.FUEL)
_add("P203F", "AdBlue (redüktan) seviyesi çok düşük",
     "SCR sistemi için gereken AdBlue azaldı; doldurulmazsa araç bir süre sonra "
     "yeniden çalıştırılamayabilir.",
     "medium", ("AdBlue bitmiş", "Seviye sensörü arızası"), C.FUEL)
_add("P20EE", "SCR NOx katalizörü verimi eşiğin altında (bank 1)",
     "AdBlue'lu SCR sistemi azot oksitleri yeterince temizleyemiyor.",
     "medium", ("AdBlue kalitesi düşük/sulandırılmış", "AdBlue enjektörü tıkalı",
                "NOx sensörü arızası", "SCR katalizörü yaşlanmış"), C.FUEL)
_add("P2263", "Turbo/kompresör besleme sistemi performans sorunu",
     "Turbo besleme basıncı istenen değeri takip edemiyor.",
     "high", ("Emme hattı kaçağı", "Turbo aktüatörü", "Turbo aşınması"), C.FUEL)
_add("P2279", "Emme havası sisteminde kaçak",
     "Debimetreden sonra ölçülmeyen hava motora giriyor.",
     "medium", ("Emme hortumu/kelepçe gevşek", "Manifold contası", "PCV hattı çatlak"), C.FUEL)
_add("P242F", "Partikül filtresinde (DPF) kül birikmesi",
     "DPF'de rejenerasyonla yakılamayan kül birikti; filtre temizlenmeli ya da değişmeli.",
     "high", ("Yüksek kilometrede kül birikimi", "Motorun yağ yakması",
              "Düşük kül (low-SAPS) olmayan yağ kullanımı"), C.FUEL)
_add("P2452", "DPF diferansiyel basınç sensörü \"A\" devre arızası",
     "DPF'nin tıkanmasını ölçen basınç sensörünün devresinde arıza var; rejenerasyon "
     "doğru zamanda başlamaz.",
     "medium", ("Basınç sensörü arızası", "Sensör hortumu çatlak/çıkmış", "Kablo"), C.FUEL)
_add("P2453", "DPF diferansiyel basınç sensörü \"A\" aralık dışı / performans",
     "DPF basınç sensörünün değeri motor yüküyle tutarlı değil.",
     "medium", ("Sensör hortumları ters/tıkalı", "Sensör arızası", "DPF tıkalı"), C.FUEL)
_add("P2458", "DPF rejenerasyon süresi aşıldı",
     "Partikül filtresi rejenerasyonu izin verilen sürede tamamlanamadı.",
     "high", ("Kısa mesafe kullanımı", "Egzoz sıcaklık sensörü", "DPF aşırı dolu"), C.FUEL)
_add("P2463", "DPF'de aşırı kurum birikmesi",
     "Partikül filtresinde izin verilen sınırın üstünde kurum birikti.",
     "high", ("Sürekli kısa mesafe kullanımı", "Rejenerasyon döngüsü yarıda kesiliyor",
              "EGR veya enjektör kaynaklı fazla is"), C.FUEL)

# ---------------------------------------------------------------------------
# U0xxx -- ağ / haberleşme (jenerik)
# ---------------------------------------------------------------------------

_add("U0001", "Yüksek hızlı CAN haberleşme hattı arızası",
     "Ünitelerin birbiriyle konuştuğu ana CAN hattında arıza var; aynı anda birçok "
     "uyarı lambası yanabilir.",
     "high", ("CAN hattı kablo/konnektör hasarı", "Bir ünitenin hattı kilitlemesi",
              "Akü gerilimi düşük"), C.ELECTRICAL)
_add("U0073", "Kontrol modülü haberleşme hattı \"A\" kapalı",
     "Bir ünite haberleşme hattını kullanılamaz durumda buldu.",
     "high", ("CAN hattı kısa devresi", "Arızalı ünite", "Konnektör"), C.ELECTRICAL)
for code, unit, urgency in (
    ("U0100", "motor kontrol ünitesi (ECM/PCM)", "high"),
    ("U0101", "şanzıman kontrol ünitesi (TCM)", "high"),
    ("U0121", "ABS kontrol ünitesi", "high"),
    ("U0140", "gövde kontrol ünitesi (BCM)", "medium"),
    ("U0151", "hava yastığı kontrol ünitesi", "high"),
    ("U0155", "gösterge paneli", "medium"),
):
    _add(code, f"{unit[0].upper()}{unit[1:]} ile haberleşme kesildi",
         f"Araç içi haberleşme hattında {unit} yanıt vermiyor.",
         urgency, ("Ünitenin besleme veya şase bağlantısı", "CAN hattı kablo/konnektör sorunu",
                   "Akü gerilimi düşük", "Ünite arızası"), C.ELECTRICAL)
