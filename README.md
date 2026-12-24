# Eslatma boti (Telegram)

Kundalik ishlar, namoz vaqti (azon bilan), dori, tugʻilgan kun va muhim ishlar eslatmalari.

## Oʻrnatish
```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env            # BOT_TOKEN ni @BotFather dan olib yozing
python main.py
```

## Azon
`assets/azon.mp3` faylini qoʻying (toʻliq azon). Ixtiyoriy: bomdod uchun alohida `assets/azon_bomdod.mp3`.
Fayl boʻlmasa bot faqat matn yuboradi.

## Namoz vaqtlari
Aladhan API orqali olinadi (shahar boʻyicha). `.env` dagi `PRAYER_METHOD` / `PRAYER_SCHOOL`
orqali hisoblash usulini oʻzgartirish mumkin. Vaqtlar mahalliy diniy taqvimdan 1–2 daqiqa farq qilishi mumkin.

## Serverda doimiy ishlatish (systemd)
`/etc/systemd/system/eslatma-bot.service`:
```
[Unit]
Description=Eslatma bot
After=network-online.target

[Service]
WorkingDirectory=/home/USER/eslatma_bot
ExecStart=/home/USER/eslatma_bot/venv/bin/python main.py
Restart=always

[Install]
WantedBy=multi-user.target
```
`sudo systemctl enable --now eslatma-bot`

## Tuzilma
- `main.py` — ishga tushirish
- `config.py` — sozlamalar
- `database.py` — SQLite (eslatmalar qayta ishga tushganda ham saqlanadi)
- `keyboards.py` — tugmalar
- `scheduler.py` — har daqiqa eslatmalarni yuboruvchi
- `prayer.py` — namoz vaqtlari (API)
- `parsers.py` — matn/sana tahlili
- `handlers/` — bo'limlar: start, daily, prayer, medicine, birthday, important, manage
