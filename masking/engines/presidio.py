"""
masking/engines/presidio.py
----------------------------

Bu dosya, Microsoft Presidio AnalyzerEngine'i tek noktadan yüklemek için kullanılır.
Amaç: masker.py içinde Presidio yapılandırmasını sadeleştirmek.

Sağladıkları:
- EMAIL ve PHONE gibi built-in Presidio entity'leri
- Custom recognizer'lar (PLATE, WAREHOUSE, MATERIAL)

Kullanım:
    from masking.engines.presidio import get_presidio_analyzer, PRESIDIO_TO_LABEL
    analyzer = get_presidio_analyzer()
    results = analyzer.analyze(text="...", language="en")
"""

from presidio_analyzer import AnalyzerEngine, PatternRecognizer, Pattern
from presidio_analyzer.nlp_engine import NlpEngineProvider

# Presidio entity türlerinin bizim LABEL'lara eşleştirilmesi
PRESIDIO_TO_LABEL = {
    "EMAIL_ADDRESS": "EMAIL",
    "PHONE_NUMBER": "PHONE",
}

_analyzer = None  # Tek seferlik cache (singleton gibi çalışacak)

def get_presidio_analyzer():
    """
    AnalyzerEngine nesnesini döner.
    - İlk çağrıda NLP motorunu oluşturur.
    - Custom pattern recognizer'ları ekler.
    - Sonraki çağrılarda cache'den döner.
    """
    global _analyzer
    if _analyzer is not None:
        return _analyzer

    # NLP motor yapılandırması (en_core_web_sm kullanılacak)
    cfg = {
        "nlp_engine_name": "spacy",
        "models": [{"lang_code": "en", "model_name": "en_core_web_sm"}],
    }
    provider = NlpEngineProvider(nlp_configuration=cfg)
    engine = provider.create_engine()

    analyzer = AnalyzerEngine(nlp_engine=engine, supported_languages=["en", "tr"])

    # --- Custom recognizer eklemeleri ---
    analyzer.registry.add_recognizer(PatternRecognizer(
        supported_entity="PLATE",
        patterns=[Pattern(
            name="plate_tr",
            regex=r"(?i)\b\d{2}\s?[A-ZÇĞİÖŞÜ]{1,3}\s?\d{1,4}\b",
            score=0.75
        )]
    ))
    analyzer.registry.add_recognizer(PatternRecognizer(
        supported_entity="WAREHOUSE",
        patterns=[Pattern(
            name="wh",
            regex=r"(?i)\bwarehouse_\d+\b",
            score=0.75
        )]
    ))
    analyzer.registry.add_recognizer(PatternRecognizer(
        supported_entity="MATERIAL",
        patterns=[Pattern(
            name="mat",
            regex=r"(?i)\bmaterial\s+[A-Z]{2,6}\d{2,6}\b",
            score=0.75
        )]
    ))

    _analyzer = analyzer
    return _analyzer