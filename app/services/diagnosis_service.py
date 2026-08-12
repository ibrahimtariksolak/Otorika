"""
Modul A -- AI Ariza Teshisi (RAG destekli).

Akis:
1. Kullanicinin ariza tarifi + arac bilgisi (marka/model/motor) alinir.
2. chronic_issue_service.find_similar_issues() ile kronik ariza veritabaninda
   en yakin kayitlar bulunur (RAG'in "retrieval" adimi).
3. Bulunan kayitlar, Claude'a sistem prompt'u icinde baglam olarak verilir.
4. Claude, tool-calling (structured output) ile yapilandirilmis bir teshis
   uretir -- serbest metin degil, dogrulanabilir alanlar (neden, aciliyet,
   maliyet araligi, guven seviyesi).

Bu tasarim, projenin "AI'i sus degil karar destegi icin kullanma" iddiasinin
somut karsiligidir: LLM halusinasyonu, gercek veritabani kayitlariyla
sinirlandirilir ve cikti serbest metin yerine denetlenebilir bir semaya
zorlanir.

Yerel/ucretsiz model destegi: settings.anthropic_base_url doluysa (or. bir
LiteLLM proxy adresi), Anthropic SDK o adrese konusur -- boylece Ollama
uzerinde calisan DeepSeek-R1 gibi bir model, kod hic degismeden "Anthropic
API'ymis gibi" kullanilabilir (bkz. README "Yerel LLM ile calistirma").
Kucuk/yerel modeller tool_choice ile zorlanan yapilandirilmis ciktiyi her
zaman dogru vermeyebilir; bu yuzden asagida bir metin-tabanli JSON fallback
(parse_fallback_text) da var.
"""
import json
import re

import anthropic
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.chronic_issue import ChronicIssue
from app.models.diagnosis import DiagnosisRequest, DiagnosisStatus
from app.models.vehicle import Vehicle
from app.services.chronic_issue_service import find_similar_issues
# seed/ normalde offline NHTSA hattı için ama redact_free_text jenerik ve
# tekrar kullanılabilir -- bkz. seed/redact.py başlığındaki gerekçe.
from seed.redact import redact_free_text

settings = get_settings()

DIAGNOSIS_TOOL = {
    "name": "submit_diagnosis",
    "description": "Arac arizasi icin yapilandirilmis on teshis sonucunu dondurur.",
    "input_schema": {
        "type": "object",
        "properties": {
            "diagnosis_summary": {
                "type": "string",
                "description": "Olasi arizanin kisa, anlasilir ozeti (kullaniciya gosterilecek).",
            },
            "probable_causes": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Olasi nedenlerin listesi, en olasidan en az olasiya sirali.",
            },
            "urgency_level": {
                "type": "string",
                "enum": ["low", "medium", "high", "critical"],
                "description": "Aracin kullanilmaya devam edilip edilemeyecegine dair aciliyet seviyesi.",
            },
            "estimated_cost_min_try": {"type": "number"},
            "estimated_cost_max_try": {"type": "number"},
            "confidence": {
                "type": "string",
                "enum": ["low", "medium", "high"],
                "description": "Teshisin guven seviyesi; kronik ariza veritabaninda eslesme varsa yuksektir.",
            },
            "based_on_known_chronic_issue": {
                "type": "boolean",
                "description": "Teshis, kronik ariza veritabanindaki bilinen bir kayda dayaniyor mu.",
            },
        },
        "required": [
            "diagnosis_summary",
            "probable_causes",
            "urgency_level",
            "confidence",
            "based_on_known_chronic_issue",
        ],
    },
}

SYSTEM_PROMPT = """Sen bir arac ariza teshis asistanisin. Gorevin, kullanicinin tarif ettigi
belirtilere gore olasi bir on teshis uretmek.

Kurallar:
- Bu bir on teshistir, kesin tani degildir; her zaman bir yetkili servisin fiziksel
  kontrolu gerektigini belirt.
- Sana verilen "Bilinen kronik ariza kayitlari" baglami varsa, once bunlari degerlendir
  ve eslesme varsa based_on_known_chronic_issue=true olarak isaretle, confidence'i buna
  gore yukselt.
- Baglamda eslesme yoksa, genel otomotiv bilgine dayanarak dikkatli bir tahmin yap ve
  confidence seviyesini dusuk/orta tut.
- Maliyet tahminlerini Turkiye piyasa kosullarina gore TL cinsinden ver.
- submit_diagnosis aracini kullanarak SADECE yapilandirilmis cikti uret.

Eger tool/fonksiyon cagirma ozelligini desteklemiyorsan (or. bazi yerel
modeller), bunun yerine BASKA HICBIR METIN EKLEMEDEN, SADECE asagidaki
anahtarlari birebir kullanan gecerli bir JSON nesnesi dondur. Kendi anahtar
adlarini UYDURMA -- asagidaki isimleri aynen kullan:
{
  "diagnosis_summary": "<kisa ozet>",
  "probable_causes": ["<neden 1>", "<neden 2>"],
  "urgency_level": "low" | "medium" | "high" | "critical",
  "estimated_cost_min_try": <sayi>,
  "estimated_cost_max_try": <sayi>,
  "confidence": "low" | "medium" | "high",
  "based_on_known_chronic_issue": true | false
}"""


def _build_context_block(matches: list[tuple[ChronicIssue, float]]) -> str:
    if not matches:
        return "Bilinen kronik ariza kayitlari: (bu marka/model/motor icin eslesme bulunamadi)"

    lines = ["Bilinen kronik ariza kayitlari (kronik ariza veritabanindan, benzerlik sirasina gore):"]
    for issue, similarity in matches:
        lines.append(
            f"- [{similarity:.2f}] {issue.brand} {issue.model} ({issue.engine_code or 'motor belirtilmemis'}, "
            f"{issue.year_from}-{issue.year_to}): {issue.title}. Belirti: {issue.symptom}. "
            f"Olasi neden: {issue.probable_cause}. "
            f"Tahmini maliyet: {issue.estimated_cost_min_try}-{issue.estimated_cost_max_try} TL. "
            f"Kaynak: {issue.source_type.value}, guven: {issue.confidence.value}."
        )
    return "\n".join(lines)


def _parse_fallback_text(text: str) -> dict | None:
    """
    Bazi yerel modeller (or. DeepSeek-R1) forced tool_choice'u tam
    desteklemeyebilir ve yaniti duz metin olarak doner. Bu fallback:
    1. DeepSeek-R1'in <think>...</think> akil yurutme bloklarini temizler,
    2. kalan metindeki ilk JSON nesnesini ayiklamaya calisir.
    Basarisiz olursa None doner ve teshis FAILED olarak isaretlenir.
    """
    cleaned = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()
    match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
    if not match:
        return None
    try:
        return json.loads(match.group())
    except json.JSONDecodeError:
        return None


def run_diagnosis(db: Session, vehicle: Vehicle, user_description: str) -> DiagnosisRequest:
    """Ana giris noktasi: RAG + Claude cagrisi yapar, sonucu DB'ye kaydeder."""

    # Kullanicinin serbest metni servis adi/telefon/plaka/e-posta icerebilir.
    # Depolamadan (asagida), embedding'e (find_similar_issues) ve LLM
    # promptuna (_build_context_block / asagidaki Claude cagrisi) gitmeden
    # ONCE, TEK yerde maskeleniyor -- ayni gerekce icin bkz. seed/redact.py
    # ve Settings._refuse_untrusted_llm_in_production. Baska hicbir yerde
    # tekrar cagirmaya gerek yok, cunku bu fonksiyonun geri kalani hep bu
    # yerel degiskeni kullaniyor.
    user_description = redact_free_text(user_description)

    # Anlamsal arama yapilandirilmamissa bu liste BOS doner (bkz.
    # chronic_issue_service). Eskiden stub saglayici rastgele kayitlar
    # donduruyordu ve bunlar Claude'a "bu araçta bilinen kronik arizalar"
    # diye baglam olarak veriliyordu -- yani LLM uydurma veriyle
    # besleniyordu. Bos baglam, yanlis baglamdan iyidir.
    matches = find_similar_issues(
        db,
        query_text=user_description,
        brand=vehicle.brand,
        model=vehicle.model,
        engine_code=vehicle.engine_code,
        top_k=settings.chronic_issue_match_top_k,
    )
    strong_matches = [
        (issue, sim) for issue, sim in matches if sim >= settings.chronic_issue_min_similarity
    ]
    context_block = _build_context_block(strong_matches)

    diagnosis_request = DiagnosisRequest(
        vehicle_id=vehicle.id,
        user_description=user_description,
        matched_chronic_issue_id=strong_matches[0][0].id if strong_matches else None,
        status=DiagnosisStatus.PENDING,
    )
    db.add(diagnosis_request)
    db.flush()

    client_kwargs = {
        "api_key": settings.anthropic_api_key or "sk-local-not-checked",
        # LiteLLM/Ollama yerel proxy bazen yuklenirken/yanit uretirken yavas
        # olabilir; yine de istegin sonsuza kadar asili kalmasini engellemek
        # icin makul bir ust sinir koyuyoruz.
        "timeout": 60.0,
    }
    if settings.anthropic_base_url:
        client_kwargs["base_url"] = settings.anthropic_base_url
    client = anthropic.Anthropic(**client_kwargs)

    try:
        response = client.messages.create(
            model=settings.anthropic_model,
            # DeepSeek-R1 gibi reasoning modelleri, asil cevaptan once uzun bir
            # <think>...</think> blogu uretir; bu yuzden yerel model kullanirken
            # 1024 token'lik bir siniri kolayca doldurup cevaba hic gelmeden
            # kesilebilir (bkz. test: stop_reason='max_tokens'). 3072, hem
            # dusunme surecine hem yapilandirilmis ciktiya yer birakir. Claude
            # ile calisirken bu fazlalik maliyeti onemsiz duzeydedir.
            max_tokens=3072,
            system=SYSTEM_PROMPT,
            tools=[DIAGNOSIS_TOOL],
            tool_choice={"type": "tool", "name": "submit_diagnosis"},
            messages=[
                {
                    "role": "user",
                    "content": (
                        f"Arac: {vehicle.brand} {vehicle.model} {vehicle.year} "
                        f"({vehicle.engine_code or 'motor kodu belirtilmemis'}), "
                        f"{vehicle.mileage_km} km.\n\n"
                        f"{context_block}\n\n"
                        f"Kullanicinin ariza tarifi: {user_description}"
                    ),
                }
            ],
        )
    except (anthropic.APIConnectionError, anthropic.APITimeoutError) as exc:
        # LLM sunucusuna (Anthropic API ya da yerel LiteLLM/Ollama) hic
        # ulasilamadi -- kullaniciya 500 + stack trace donmek yerine teshisi
        # FAILED olarak isaretleyip nedenini kaydediyoruz.
        diagnosis_request.status = DiagnosisStatus.FAILED
        diagnosis_request.llm_raw_response = {"error": f"llm_connection_error: {exc}"}
        db.add(diagnosis_request)
        db.flush()
        return diagnosis_request
    except anthropic.APIStatusError as exc:
        # Sunucuya ulasildi ama hata donduren bir HTTP durum kodu geldi
        # (ör. 401 gecersiz API anahtari, 429 rate limit, 5xx sunucu hatasi).
        diagnosis_request.status = DiagnosisStatus.FAILED
        diagnosis_request.llm_raw_response = {
            "error": f"llm_status_error: {exc.status_code} {exc.message}"
        }
        db.add(diagnosis_request)
        db.flush()
        return diagnosis_request

    tool_use_block = next(
        (block for block in response.content if block.type == "tool_use"), None
    )

    result: dict | None
    if tool_use_block is not None:
        result = tool_use_block.input
    else:
        # Yerel/kucuk model tool_choice'u yok saymis olabilir; duz metinden
        # yapilandirilmis cikti cikarmayi dene (bkz. _parse_fallback_text).
        text_block = next((b for b in response.content if b.type == "text"), None)
        result = _parse_fallback_text(text_block.text) if text_block else None

    # result var ama beklenen ana alan (diagnosis_summary) yoksa -- model
    # kendi uydurdugu bir sema dondurmus demektir (bkz. yerel model testinde
    # gorulen "diagnosis_name" ornegi). Bunu sessizce "completed" damgalayip
    # bos alanlarla gecmek yerine FAILED olarak isaretliyoruz ki sorun
    # gorunur olsun.
    if result is None or "diagnosis_summary" not in result:
        diagnosis_request.status = DiagnosisStatus.FAILED
        diagnosis_request.llm_raw_response = result
        db.add(diagnosis_request)
        db.flush()
        return diagnosis_request

    diagnosis_request.llm_diagnosis = result.get("diagnosis_summary")
    diagnosis_request.llm_raw_response = result
    diagnosis_request.estimated_cost_min_try = result.get("estimated_cost_min_try")
    diagnosis_request.estimated_cost_max_try = result.get("estimated_cost_max_try")
    diagnosis_request.urgency_level = result.get("urgency_level")
    diagnosis_request.status = DiagnosisStatus.COMPLETED

    db.add(diagnosis_request)
    db.flush()
    return diagnosis_request
