# 🚖 AI Taxi Bot (Telegram Group)

Aqlli Telegram Taxi Bot - guruhlarda yo'lovchi va taxi e'lonlarini avtomatik aniqlaydi.

## ✨ Xususiyatlar

- 🤖 **AI Parser** - Oddiy matndan ma'no chiqaradi, imlo xatolarini tushunadi
- 📍 **Joylarni aniqlash** - Lotin va Kirill yozuvlarini qo'llab-quvvatlaydi
- 💰 **Balans tizimi** - Har bir yo'lovchi uchun 1000 so'm yechiladi
- 🎤 **Ovozli xabarlar** - Faster-Whisper orqali matnga aylantirish
- 🛡️ **Spam himoyasi** - 2 daqiqada maksimal 3 ta e'lon
- ⏱️ **Auto Close** - 60 daqiqadan keyin e'lonlar avtomatik yopiladi
- 📊 **Admin panel** - Balans to'ldirish va statistika
- 🔍 **@t1 qidiruv** - Barcha joylarni ko'rish va qidirish

## 📁 Loyiha tuzilmasi

```
yangitaxibot/
├── main.py           # Asosiy bot kodi
├── database.py       # SQLite ma'lumotlar bazasi
├── ai_parser.py      # AI parser moduli
├── locations.json    # Joylar va aliaslar
├── requirements.txt  # Kutubxonalar ro'yxati
└── README.md         # Hujjat
```

## 🚀 O'rnatish

### 1. Dependencies o'rnatish

```bash
cd yangitaxibot
pip install -r requirements.txt
```

### 2. Telegram Bot Token olish

1. [@BotFather](https://t.me/BotFather) ga murojaat qiling
2. `/newbot` buyrug'ini bosing
3. Bot nomini kiriting
4. Tokeningizni nusxalab oling

### 3. Konfiguratsiya

`main.py` faylida `TOKEN` o'zgaruvchisini sozlang yoki environment variable sifatida bering:

```bash
export TELEGRAM_BOT_TOKEN="sizning_tokeningiz"
```

Admin ID larni `main.py` da o'zgartiring:

```python
ADMIN_IDS = [123456789]  # O'zingizning Telegram ID ingiz
```

### 4. Joylarni sozlash

`locations.json` fayliga o'z hududlaringizni qo'shing:

```json
{
  "Qizilqosh": ["qizilqosh", "kizilqosh", "қизилқош"],
  "Ishtxon": ["ishtxon", "ishtiхon", "иштихон"]
}
```

## ▶️ Ishga tushirish

```bash
python main.py
```

## 📝 Buyruqlar

| Buyruq | Tavsif |
|--------|--------|
| `/start` | Ro'yxatdan o'tish (taxi haydovchilari uchun) |
| `/help` | Foydalanish qo'llanmasi |
| `/balans` | Balansni tekshirish (private chat) |
| `/admin` | Admin panel (faqat adminlar) |
| `/toldir` | Balans to'ldirish (`/toldir user_id summa`) |
| `@t1` | Barcha joylarni ko'rsatish |
| `@t1 isht` | Joylarni qidirish |
| `@t1 help` | Yordam |
| `@t1 route` | Namunaviy e'lonlar |

## 💡 Foydalanish misollari

### Yo'lovchi uchun

Guruhda shunchaki yozing:

```
Ishtxondaman, Qizilqoshga boraman
taxi kerak, Andoqdan uyga qaytaman
joy kerak, qishloqqa ketaman
```

### Taxi uchun

1. `/start` orqali ro'yxatdan o'ting
2. Telefon raqam va mashina nomerini yuboring: `+998901234567 01A123BC`
3. Guruhda e'lon qoldiring:

```
Qizilqoshdan Ishtxonga 2 kishiga joy bor
05:30 ketaman, Andoq tomonga
ertaga olib ketaman, 3 kishilik joy
```

## 🔧 Texnologiyalar

- Python 3.11
- python-telegram-bot==20.6
- SQLite (aiosqlite)
- Faster-Whisper (ovozni matnga aylantirish)
- Async Python

## 📊 Ma'lumotlar bazasi

Jadvallar:
- `users` - Foydalanuvchilar
- `drivers` - Taxi haydovchilari
- `orders` - Buyurtmalar
- `balances` - Balanslar
- `transactions` - Tranzaksiyalar
- `group_settings` - Guruh sozlamalari
- `spam_log` - Spam nazorati

## ⚙️ Konfiguratsiya parametrlari

| Parametr | Qiymat | Tavsif |
|----------|--------|--------|
| DEFAULT_LOCATION | Qizilqosh | Default qishloq |
| PASSENGER_FEE | 1000 so'm | Yo'lovchi narxi |
| ORDER_TIMEOUT | 60 daqiqa | E'lon muddati |
| SPAM_LIMIT | 3 ta/2 daqiqa | Spam limiti |
| MIN_BALANCE | 1000 so'm | Minimal balans |

## 🛡️ Xavfsizlik

- Bot bot admin bo'lishi kerak (xabarlarni o'chirish uchun)
- Faqat guruh a'zolari e'lon qoldira oladi
- Admin funksiyalari faqat ADMIN_IDS dagi foydalanuvchilar uchun

## 📝 Eslatmalar

1. Botni guruhga qo'shing va admin huquqini bering
2. Guruh nomida yoki tavsifida joy nomi bo'lsa, avtomatik aniqlanadi
3. Voice xabarlar avtomatik matnga aylantiriladi
4. Har bir e'lon 60 daqiqadan keyin avtomatik yopiladi

## 🐛 Muammolar

Agar muammo yuzaga kelsa:

1. Loglarni tekshiring
2. Token to'g'riligini tasdiqlang
3. Bot admin huquqiga ega ekanligini tekshiring
4. Dependencies o'rnatilganligini tekshiring

## 📄 Litsenziya

MIT License

## 👨‍💻 Muallif

Senior Python Backend Developer & AI Engineer

---

**🚖 Taxi Bot - Tez va qulay!**
