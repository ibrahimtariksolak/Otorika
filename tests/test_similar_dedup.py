"""
Benzer kayıt aramasında tekilleştirme testleri.

Gerçek kullanımda ekranda birbirinin aynı iki kart çıkıyordu:

    Yağ içi triger kayışının çözünmesi — Citroen C4 · 1.2 PureTech · %14
    Yağ içi triger kayışının çözünmesi — Citroen C4 Cactus · 1.2 PureTech · %14

Sebep: model araması `ilike '%C4%'` olduğu için "C4" yazan kullanıcıya
"C4 Cactus" da eşleşiyor ve editoryal seed aynı arızayı iki model için
ayrı kayıt tutuyor.
"""
import uuid

import pytest

from app.models.chronic_issue import (
    ChronicIssue,
    ChronicIssueConfidence,
    ChronicIssueSourceType,
)
from app.services.chronic_issue_service import find_similar_issues
from app.services.embedding_service import get_embedding_provider

_TITLE = "Yağ içi triger kayışının çözünmesi"
_SYMPTOM = "Motordan tıkırtı, yağ uyarı lambası, ileri aşamada motorun aniden durması."
_CAUSE = "Yağ banyosunda çalışan triger kayışının kaplaması zamanla çözünüyor."


def _add(db, *, brand, model, engine="1.2 PureTech", title=_TITLE, verification=10):
    issue = ChronicIssue(
        brand=brand,
        model=model,
        engine_code=engine,
        year_from=2013,
        year_to=2022,
        title=title,
        symptom=_SYMPTOM,
        probable_cause=_CAUSE,
        source_type=ChronicIssueSourceType.EDITORIAL,
        source_note="Test kaydı",
        confidence=ChronicIssueConfidence.HIGH,
        verification_count=verification,
        # Gerçek benzerlik değil, tekilleştirme davranışı ölçülüyor --
        # ama embedding şart: NULL embedding'li kayıt aramada görünmez.
        embedding=get_embedding_provider().embed(f"{_SYMPTOM} {_CAUSE}"),
    )
    db.add(issue)
    db.flush()
    return issue


@pytest.fixture()
def brand(db_session):
    name = f"Marka{uuid.uuid4().hex[:6]}"
    return name


@pytest.fixture()
def semantic_search_on(monkeypatch):
    """
    Tekilleştirme testleri için anlamsal aramayı açar ve eşiği kaldırır.

    Gerekli çünkü testlerde VOYAGE_API_KEY yok (stub sağlayıcı devrede) ve
    stub'ın ürettiği benzerlikler rastgeledir. Bu testlerin ölçtüğü şey
    benzerlik kalitesi DEĞİL, aynı arızanın tek kart olarak dönmesi --
    dolayısıyla eşiği devre dışı bırakıp davranışı izole ediyoruz.

    Eşiğin KENDİSİ ayrıca test ediliyor (bkz. dosya sonu).
    """
    import app.services.chronic_issue_service as svc

    monkeypatch.setattr(svc, "semantic_search_available", lambda: True)
    monkeypatch.setattr(svc, "MIN_SIMILARITY", -1.0)


def test_same_fault_on_model_variants_appears_once(db_session, brand, semantic_search_on):
    """C4 ve C4 Cactus aynı motoru ve aynı arızayı taşıyor -> tek kart."""
    _add(db_session, brand=brand, model="C4")
    _add(db_session, brand=brand, model="C4 Cactus")

    results = find_similar_issues(
        db_session, query_text="motordan tıkırtı geliyor", brand=brand, model="C4"
    )

    titles = [issue.title for issue, _ in results]
    assert titles.count(_TITLE) == 1, f"aynı arıza birden fazla kez döndü: {titles}"


def test_exact_model_match_is_preferred(db_session, brand, semantic_search_on):
    """
    "C4" arayan kullanıcıya "C4 Cactus" kaydını göstermek, bilgi aynı olsa
    bile yanlış araca bakıyormuş hissi verir.
    """
    _add(db_session, brand=brand, model="C4 Cactus")
    _add(db_session, brand=brand, model="C4")

    results = find_similar_issues(
        db_session, query_text="motordan tıkırtı geliyor", brand=brand, model="C4"
    )
    assert results, "en az bir sonuç dönmeli"
    assert results[0][0].model == "C4"


def test_different_engines_are_not_merged(db_session, brand, semantic_search_on):
    """
    Aynı başlık farklı motorda farklı arızadır; tekilleştirme bunları
    birleştirmemeli -- aksi hâlde kullanıcı kendi motoruna ait kaydı
    göremezdi.
    """
    _add(db_session, brand=brand, model="C4", engine="1.2 PureTech")
    _add(db_session, brand=brand, model="C4", engine="1.6 BlueHDi")

    results = find_similar_issues(
        db_session, query_text="motordan tıkırtı geliyor", brand=brand, model="C4"
    )
    engines = {issue.engine_code for issue, _ in results}
    assert engines == {"1.2 PureTech", "1.6 BlueHDi"}


def test_different_faults_are_kept(db_session, brand, semantic_search_on):
    """Tekilleştirme farklı arızaları elememelidir."""
    _add(db_session, brand=brand, model="C4", title="Yağ içi triger kayışı")
    _add(db_session, brand=brand, model="C4", title="Turbo aktüatör arızası")

    results = find_similar_issues(
        db_session, query_text="motordan tıkırtı geliyor", brand=brand, model="C4"
    )
    assert len({issue.title for issue, _ in results}) == 2


def test_dedup_is_case_insensitive(db_session, brand, semantic_search_on):
    _add(db_session, brand=brand, model="C4", title="Triger kayışı çözünmesi")
    _add(db_session, brand=brand, model="C4 Cactus", title="TRİGER KAYIŞI ÇÖZÜNMESİ")

    results = find_similar_issues(
        db_session, query_text="motordan tıkırtı geliyor", brand=brand, model="C4"
    )
    assert len(results) == 1


# --------------------------------------------------------------------------
# Anlamsal arama gerçekten çalışıyor mu?
# --------------------------------------------------------------------------
#
# Stub sağlayıcı SHA-256 özetinden vektör üretir; hiçbir anlamsal karşılığı
# yoktur. Kullanıcı "sgu" gibi anlamsız bir metin yazdığında %2 eşleşmeyle
# bir kayıt dönüyordu ve bu gerçek bir ölçüm sanılıyordu.
#
# Daha kötüsü: teşhis akışı bu eşleşmeleri Claude'a "bu araçta bilinen
# kronik arızalar" diye bağlam veriyordu -- LLM uydurma veriyle besleniyordu.


def test_no_results_when_semantic_search_unavailable(db_session, brand, monkeypatch):
    """
    Embedding sağlayıcısı yapılandırılmamışsa RASTGELE kayıt dönmemeli.

    Boş bağlam, yanlış bağlamdan iyidir.
    """
    import app.services.chronic_issue_service as svc

    _add(db_session, brand=brand, model="C4")
    monkeypatch.setattr(svc, "semantic_search_available", lambda: False)

    results = svc.find_similar_issues(
        db_session, query_text="sgu", brand=brand, model="C4"
    )
    assert results == []


def test_low_similarity_matches_are_dropped(db_session, brand, monkeypatch):
    """
    Eşik altındaki 'benzerlik' gürültüdür, sonuç değildir.

    %2 eşleşme "bu kayıt tarifinle ilgisiz" demektir; onu sonuç diye
    göstermek kullanıcıyı yanlış kayda yönlendirir.
    """
    import app.services.chronic_issue_service as svc

    _add(db_session, brand=brand, model="C4")
    monkeypatch.setattr(svc, "semantic_search_available", lambda: True)
    # Eşiği 1.0 yaparak "hiçbir eşleşme yeterince iyi değil" durumunu kur.
    monkeypatch.setattr(svc, "MIN_SIMILARITY", 1.01)

    results = svc.find_similar_issues(
        db_session, query_text="alakasız bir metin", brand=brand, model="C4"
    )
    assert results == []
