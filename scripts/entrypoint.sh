#!/bin/bash
set -e

echo "Aguardando PostgreSQL..."
until python -c "
import sys
from sqlalchemy import create_engine, text
from src.config.settings import get_settings
try:
    engine = create_engine(get_settings().database_url)
    with engine.connect() as conn:
        conn.execute(text('SELECT 1'))
    sys.exit(0)
except Exception:
    sys.exit(1)
" 2>/dev/null; do
    sleep 2
done
echo "PostgreSQL disponível."

echo "Executando migrations..."
alembic upgrade head

echo "Executando seed..."
python scripts/seed_db.py

echo "Iniciando Streamlit..."
exec streamlit run app.py --server.address=0.0.0.0 --server.port=8501
