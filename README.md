# business-generator

Local-first market intelligence tool with LLM-backed analysis.

## Install

```bash
pip install business-generator
```

## Quick Start

```python
from business_generator import Analyzer
from business_generator.ingestion import ingest

ingest('docs/annual_report.pdf')
az = Analyzer(provider='openai', api_key='sk-...', model='gpt-4o')
result = az.analyze('Should we expand to SEA?')
print(result.narrative)
```
