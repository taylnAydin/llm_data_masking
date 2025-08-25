# LLM Data Masking (TR PII)

A Turkish-focused hybrid PII masking tool. Detects **Turkish ID Numbers (with checksum), Phone Numbers, Emails, License Plates, Organizations (ORG), Names, Dates**, and replaces them with deterministic `{LABEL_n}` tokens. Developed as a Proof-of-Concept.

## Features
- **NLP**: spaCy TR (`tr_core_news_trf`) + optional spaCy EN (`en_core_web_sm`)
- **Presidio**: Email, phone + custom regex detectors (PLATE/WAREHOUSE/MATERIAL)
- **Heuristic & Regex**: ORG suffixes (A.Ş., Ltd., ŞTİ., Üniversitesİ, Belediyesi…), TitleCase/ALLCAPS names, date patterns, 444-style phone numbers
- **Conflict resolution**: field + source priority
- **Deterministic masking**: via `run_id` with DB-backed or session-level mapping
## Project Structure

```text
llm_data_masking/
├── masking/
│   ├── engines/            # NLP engines (spaCy TR/EN, Presidio)
│   ├── utils/              # Helpers (heuristics, regex, validators, tokens, conflict resolution)
│   ├── patterns.py         # Regex patterns (PHONE, EMAIL, PLATE, etc.)
│   └── masker.py           # Main masking orchestrator
├── db/
│   └── vault_repository.py # DB-based deterministic token mapping
├── tests/
│   ├── test_orgs.py        # ORG masking tests
│   ├── test_plates.py      # License plate masking tests
│   └── ...                 # Other test modules
├── requirements.txt        # Python dependencies
├── README.md               # Project documentation
└── .gitignore              # Git ignore rules
```

## Installation
```bash
git clone https://github.com/taylnAydin/llm_data_masking.git
cd llm_data_masking
pip install --upgrade pip
pip install -r requirements.txt




# (Optional: manual model installation)
# Turkish model (alternative)
# pip install https://huggingface.co/turkish-nlp-suite/tr_core_news_trf/resolve/main/tr_core_news_trf-1.0-py3-none-any.whl
# English model (optional alternative)
# python -m spacy download en_core_web_sm
```

## Tests

You can run the provided test scripts to see masking examples in action:

```bash
# ORG masking tests
python -m tests.test_orgs

# License plate masking tests
python -m tests.test_plates
