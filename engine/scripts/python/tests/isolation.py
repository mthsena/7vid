"""Testes não dependem da identidade real dos canais em production/: vinhetas vêm de uma pasta vazia e não há marca d'água,
salvo quando o teste aponta outras (test_bookends, test_watermark)."""
import tempfile
from pathlib import Path
from core import production

EMPTY=tempfile.TemporaryDirectory()
production.bookends_dir=lambda p:Path(EMPTY.name)
production.watermark=lambda p:None
