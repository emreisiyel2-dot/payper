# PAYPER

QR tabanlı restoran hesap bölme ve ödeme sistemi.

## Hızlı Başlangıç

```bash
# 1. DB + Redis başlat
docker compose -f infra/docker-compose.dev.yml up -d

# 2. Backend
cd apps/api
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp ../../.env.example .env
alembic upgrade head
python seed.py
uvicorn main:app --reload

# 3. Frontend (yeni terminal)
cd ../..
npm install
npm run dev
```

**Erişim:**
- API Docs: http://localhost:8000/docs
- Customer Web: http://localhost:5173
- Merchant Web: http://localhost:5174

**Demo giriş:** admin@payper.app / demo1234

## Yapı

```
apps/
  api/              # FastAPI modüler monolit
    domains/
      venue/        # Mekan ve masa yönetimi
      session/      # Masa ve müşteri session'ları
      menu/         # Menü
      order/        # Siparişler
      split/        # Hesap bölme motoru (kritik)
      payment/      # Ödeme (mock + iyzico-ready)
      pos/          # POS adaptörü (mock + genişletilebilir)
      merchant/     # Admin panel backend
  customer-web/     # Müşteri PWA (React + Vite)
  merchant-web/     # Admin panel (React + Vite)
packages/
  types/            # Paylaşılan TypeScript tipleri
infra/
  docker-compose.yml
  nginx/
```

## iyzico Entegrasyonu

`apps/api/domains/payment/adapters/iyzico.py` dosyasını tamamlayın ve `.env` içinde `PAYMENT_PROVIDER=iyzico` yapın.

## Testler

```bash
cd apps/api && pytest tests/ -v
```
