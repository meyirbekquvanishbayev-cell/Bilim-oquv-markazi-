# Bilim — davomat va to‘lov nazorati

Mavjud Django loyihasida server orqali tayyorlanadigan HTML sahifalar, mahalliy CSS, JavaScript va SVG fayllar ishlatiladi. Frontendni alohida ishga tushirish yoki Node.js o‘rnatish shart emas. Talablar [TZ.md](TZ.md) va [REJA.md](REJA.md) fayllarida.

## Shu kompyuterda ochish

[Mahalliy sayt](http://127.0.0.1:8000/) · [Kirish sahifasi](http://127.0.0.1:8000/kirish/)

Server to‘xtaganida loyiha papkasida `./start.sh` buyrug‘ini bajaring. U alohida mahalliy PostgreSQL xizmatini tekshiradi, migratsiyalarni qo‘llaydi va Django serverini ishga tushiradi. 8000-port band bo‘lsa, masalan, `./start.sh 8010` ishlatish mumkin. Django serveri Ctrl+C bilan, mahalliy baza esa `./local-db.sh stop` bilan to‘xtatiladi.

Hozirgi sinov bazasida 12 guruh va 144 sun’iy o‘quvchi bor. Sinov paroli ma’lumotlarni yaratganda bir marta chiqarilgan. Parolni o‘zgartirish uchun `.venv/bin/python manage.py changepassword admin` ishlating. Sinov ma’lumotlariga haqiqiy bolalar ma’lumotlarini aralashtirmang.

| Sinov logini | Nimalarni tekshirish mumkin |
| --- | --- |
| admin | Administrator, rahbar, kassir va tekshiruvchi vakolatlari birlashtirilgan |
| ustoz, matematika, it | O‘z guruhlaridagi darslar va yo‘qlama |
| kassir | Hisob ochish va tushum kiritish |
| tekshiruvchi | Kassa yoki bank yozuvi bilan solishtirish, tasdiqlash, rad etish, bekor qilish |
| rahbar | Umumiy hisobotlar, imtiyoz va to‘liq bo‘lmagan oy hisobini tasdiqlash |

## Xodimlar uchun qisqa yo‘riqnoma

1. **Xodimlar** bo‘limida o‘qituvchi oching. **Guruhlar** bo‘limida uni guruhga biriktirib, fan, jadval, narx va to‘lov kunini kiriting.
2. **Telegram** bo‘limida ota-ona yarating. **O‘quvchilar** orqali o‘quvchi oching, tekshirilgan ota-onani tanlang va profilidan guruhga qo‘shing. Guruh almashtirganda eski a’zolikka oxirgi dars sanasini qo‘ying. Bir o‘quvchiga bir nechta guruh biriktirish mumkin.
3. **Davomat** bo‘limida darsni tanlang. “Hamma keldi”dan keyin kerakli belgilarni tuzating. “Tekshirish” orqali ro‘yxatni ko‘rib, tasdiqlang. Qoralama xabar yaratmaydi. Tuzatish uchun sabab yozing.
4. **Chegirmalar** bo‘limida asos va muddatni kiriting. Rahbar tasdiqlagach, **Hisoblar** sahifasida oyni tanlab “Hisoblarni ochish”ni bosing. Mavjud hisob o‘zgarmaydi. Ikki chegirma mos kelsa, hozir kattasi olinadi. Oy o‘rtasidagi a’zolik uchun o‘quvchi ismini bosib rahbar yakuniy haqni tasdiqlaydi.
5. **To‘lovlar** orqali o‘quvchini tanlang va tushumni ochiq hisoblar o‘rtasida taqsimlang. Har tushumning kvitansiya raqami alohida bo‘lsin. Tekshiruvchi “Tekshirish”ni ochib, hujjatga solishtiradi. Tasdiqlanmagan to‘lov qoldiqdan ayrilmaydi. Saytning o‘zi pul yechmaydi.
6. **Hisoblar** bo‘limida “Qarzdor” va “Barcha oylar”ni tanlash eski qarzlarni ham ko‘rsatadi. Qarz muddatning ertasi kuni boshlanadi. O‘quvchi ismini bosish kurslar tafsilotini ochadi. Excel fayli tanlangan filtrlar bo‘yicha beriladi.
7. **O‘quvchilar → Excel import** bo‘limidan shablonni oling. Importdan oldin guruh nomlari va tariflarini moslang. Tekshiruvdan keyin ko‘rsatilgan qatorlarni va boshlang‘ich qarzni asl daftar bilan solishtiring, so‘ng tasdiqlang.

## Yangi muhit

Python 3.12, PostgreSQL 16 va pip bilan sinovdan o‘tkazilgan. Linuxdagi mahalliy baza skripti PostgreSQL server buyruqlari va pg_config talab qiladi.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp -n .env.example .env
.venv/bin/python -c 'import secrets; print(secrets.token_urlsafe(52))'
```

Yangi kalitni faqat yangi muhitdagi .env faylining DJANGO_SECRET_KEY qiymatiga yozing. Mahalliy PostgreSQL uchun DB_NAME=bilim va DB_HOST=.pgdata belgilang, so‘ng `./local-db.sh` buyrug‘ini bajaring. DB_NAME bo‘sh bo‘lsa SQLite ishlatiladi. Bu variant sodda mahalliy sinov uchun mo‘ljallangan.

```bash
.venv/bin/python manage.py migrate
.venv/bin/python manage.py createsuperuser
.venv/bin/python manage.py runserver 127.0.0.1:8000
```

Bo‘sh bazada sun’iy ma’lumot kerak bo‘lsa, DJANGO_DEBUG=1 va BILIM_DEMO=1 bilan createsuperuser o‘rniga `.venv/bin/python manage.py seed_demo` ishlatiladi. Demo ma’lumotlarini yaratish parolni yangidan hosil qiladi. Faqat BILIM_DEMO=0 qilish demo hisoblarini o‘chirmaydi.

## Telegram va kunlik ishlar

Haqiqiy xizmat uchun alohida toza baza oching. .env ichida BILIM_DEMO=0, TELEGRAM_BOT_NAME va TELEGRAM_BOT_TOKEN ni belgilang. Bitta fon jarayonini `.venv/bin/python manage.py telegram_worker` orqali ishga tushirish kerak. Bot yangilanishlarni o‘zi so‘rab oladi. Botda boshqa webhook yoki parallel so‘rovchi bo‘lmasligi kerak.

Administrator ota-onani tekshirib, 20 daqiqalik bir martalik havola beradi. Ota-ona shaxsiy chatda Start tugmasini bosadi. Administrator boshqa ishonchli aloqa kanali orqali shaxs va chatni tekshirib, ulanishni tasdiqlaydi. Shundan keyingi tasdiqlangan darslar uchun xabarlar navbatga qo‘yiladi. “Yuborildi” bot xizmatidan javob olinganini bildiradi. “Tekshiring” yoki “Bloklangan” holatida administrator aloqa ma’lumotini tekshiradi.

`.venv/bin/python manage.py prepare_day` bugungi darslar va joriy oy uchun mavjud bo‘lmagan hisoblarni ochadi. Uni har kuni ishga tushirishdan avval yangi oy chegirmalari tasdiqlangan bo‘lsin. Avtomatik jadval hali o‘rnatilmagan.

## Tekshiruv va zaxiralash

- `.venv/bin/python manage.py test` alohida test bazasini ishlatadi. Parallel sinov uchun PostgreSQL va test bazasini yaratish vakolati kerak.
- `./local-backup.sh verify` mahalliy bilim bazasini backups papkasiga saqlaydi. Vaqtinchalik yangi bazaga tiklab, o‘quvchi va davomat soni, tasdiqlangan to‘lovlar summasini solishtiradi. Faqat o‘zi yaratgan vaqtinchalik bazani o‘chiradi.
- Tiklashda yangi bo‘sh bazaga `pg_restore --no-owner --exit-on-error -d YANGI_BAZA NUSXA.dump` bilan nusxani tiklang. Mahalliy klaster uchun PGHOST qiymati loyihadagi .pgdata papkasining to‘liq yo‘li bo‘ladi. Natijani tekshirgach, ulanish sozlamasini almashtiring.
- Internetga chiqarishdan oldin DJANGO_DEBUG=0, alohida maxfiy kalit, domen, HTTPS, ishlab chiqarish serveri, statik fayllar, cheklangan baza foydalanuvchisi va kundalik himoyalangan zaxiralashni sozlang. `manage.py check --deploy` natijasini tekshiring.

Haqiqiy narxlar, chegirmalar va ota-onalar bilan xabar almashish tartibi markaz tomonidan tasdiqlanishi kerak. Bir guruhdagi bir haftalik amaliy sinov va qolgan 11 guruhni real ma’lumot bilan ulash hali o‘tkazilmagan.

## O‘qituvchi paneli

O‘qituvchi hisobida [bosh sahifa](http://127.0.0.1:8000/ustoz/) ochiladi. O‘quvchi ro‘yxati, hisobotlar va darslar shu o‘qituvchiga biriktirilgan guruhlar bilan cheklangan.

- **Dars jadvali** haftalar bo‘yicha asosiy, sinov va qayta darslarni ko‘rsatadi. Administrator “Guruhlar”da xona va dars davomiyligini kiritadi. Kelajakdagi haftalar jadvaldan hisoblanadi. Davomatga o‘tib, darsni tasdiqlashdan oldin mavzuni kiriting. “Hisobotlar”da oy va guruh bo‘yicha mavzular, o‘tilgan darslar, kechikishlar va davomat foizi bor.
- **Guruhlarim** bo‘limida o‘quvchilar sonini bosing. “Tanaffus” orqali kursdan vaqtincha ozod qilish mumkin. Boshlanish va tugash kunlari ham tanaffusga kiradi. “Bugundan qaytarish” tanaffusni muddatidan oldin tugatadi. O‘sha oraliqda bola yo‘qlamaga kiritilmaydi. Oldingi hisoblar saqlanadi, tanaffusga to‘g‘ri kelgan yangi hisoblarni rahbar tekshiradi.
- **Tavsiya** orqali a’lochi o‘quvchi haqida asos yoziladi. Rahbar “Chegirmalar”da tavsiyani ko‘rib, foiz va oylarni tasdiqlaydi yoki sabab bilan rad etadi. Qaror o‘qituvchiga ichki bildirishnoma sifatida boradi.
- **Sinov darslari** orqali birinchi tashrif yoziladi, keyin natija belgilanadi. “Kursga yozildi” tanlangach, administrator o‘quvchi kodini tekshirib, guruhga qabul qiladi. Sinovning o‘zi oylik hisob ochmaydi.
- **Qoldirilgan darslar** orqali qayta dars vaqti belgilanadi. Darsdan keyin “Qayta o‘tildi”ni belgilang. Avvalgi davomat saqlanadi. Bir kursda ketma-ket uch marta “Kelmadi” yoki “Sababli kelmadi” qayd etilsa, administrator panelida ogohlantirish chiqadi. “Keldi” yoki “Kechikdi” belgisi ketma-ketlikni uzadi.
- **Bildirishnomalar** sayt ichida ishlaydi. Yangi o‘quvchi, guruh o‘zgarishi va bugungi darslar haqidagi xabarlar shu yerda. Dars eslatmasi panel ochilganda yoki prepare_day bajarilganda yaratiladi. **Profil** orqali ism, familiya, elektron pochta va parol o‘zgartiriladi.
- **Maoshlar** bo‘limida rahbar har bir o‘qituvchiga stavka va boshlanish oyini belgilaydi. Keyingi stavka kuchga kirguncha shu qiymat amal qiladi. O‘qituvchi “Maoshim”da faqat o‘z summasini ko‘radi. To‘lov amalga oshirilmaydi, faqat hisoblanadi.

Darsbay usulda tanlangan oydagi tasdiqlangan asosiy darslar soni stavkaga ko‘paytiriladi. Sinov va qayta darslar alohida haq sifatida qo‘shilmaydi. Foiz usulida shu oydagi tasdiqlangan tushumning o‘qituvchi hisoblariga biriktirilgan qismi olinadi. Bekor qilingan to‘lovlar hisobdan chiqariladi. Dars tasdiqlanganda va hisob ochilganda guruh o‘qituvchisi saqlanadi. Yangilanishdan oldingi yozuvlarga migratsiya vaqtidagi guruh o‘qituvchisi biriktirilgan. Tarixda o‘qituvchi almashgan bo‘lsa, haqiqiy maoshdan oldin shu qaydlarni solishtiring.
