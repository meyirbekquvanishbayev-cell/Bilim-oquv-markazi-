# “Bilim” o‘quv markazi — loyihani amalga oshirish rejasi

Asos — [texnik topshiriq, 1.0-versiya](TZ.md). Reja tuzilgan sana — 18.12.2026.

## 1. Ish jadvali va dastlabki qarorlar

**Maqsad** — o‘qituvchi telefonda yo‘qlama qiladi, ota-ona Telegram orqali xabar oladi, rahbar esa har bir guruhning tasdiqlangan tushumi va muddati o‘tgan qarzini ko‘radi.

**Taxminiy muddat — 9 hafta, 45 ish kuni.** Hisob bir nafar dasturchi haftasiga 5 kun ishlashi va markaz xodimlari har hafta natijani tekshirishi asosida tuzildi. Muddat ish boshlangan kundan sanaladi. Eski yozuvlardagi tafovutlar yoki kechikkan qarorlar jadvalga ta’sir qilishi mumkin.

| Bosqich | Hafta oxirida ko‘rsatiladigan natija |
| --- | --- |
| 1-hafta · Kirish | Xodim o‘z hisobi bilan kiradi va faqat ruxsat berilgan bo‘limlarni ko‘radi. |
| 2-hafta · Davomat | O‘qituvchi sinov guruhida telefon orqali yo‘qlamani tasdiqlaydi. |
| 3-hafta · Telegram | Sinovdagi ota-ona farzandining holati va tuzatish xabarini oladi. |
| 4-hafta · Hisob | Ikki kursga qatnaydigan bola uchun chegirmali hisoblar alohida ochiladi. |
| 5-hafta · To‘lov | Kassir qisman to‘lov kiritadi. Tekshiruvchi tasdiqlagach, qoldiq kamayadi. |
| 6-hafta · Hisobot | Rahbar qarzdorlarni guruh bo‘yicha ajratadi va ro‘yxatni Excelga chiqaradi. |
| 7-hafta · Tekshiruv | To‘qqizta qabul sinovi, yuklama va zaxiradan tiklash tekshiriladi. |
| 8-hafta · Sinov guruhi | Bir guruhning bir haftalik elektron qaydlari daftar va kassa bilan solishtiriladi. |
| 9-hafta · Ishga tushirish | Sinov muvaffaqiyatli yakunlansa, qolgan 11 guruh ulanadi va tizim topshiriladi. |

### Birinchi uchrashuvda kim nima tayyorlaydi?

- [ ] Rahbar sinov guruhini, uning o‘qituvchisini va kassa qaydlarini tekshiruvchi xodimni belgilaydi.
- [ ] Administrator dars jadvali va shaxsiy ma’lumotlari olib tashlangan Excel namunasini beradi. Dasturchi ustunlarni TZ bilan solishtiradi.
- [ ] O‘qituvchi telefonda yo‘qlama qilish tartibini, kassir esa bitta qisman to‘lov qanday qayd etilishini ko‘rsatadi.

> Birinchi versiyaga Telegram orqali to‘lov eslatmalari, ota-ona so‘rovi bo‘yicha oylik hisobot va bank bilan avtomatik solishtirish kirmaydi. Tushumni vakolatli xodim tekshiradi.

## 2. Xodimlar, davomat va Telegram

### 1-hafta · 1–5-ish kunlari · Kirish va vakolatlar

**Mas’ullar** — dasturchi va rahbar. **Talablar** — F-01, N-01.

- [ ] Rahbar bilan rollar jadvalini tuzish. To‘lovni kiritish, tekshirish, bekor qilish va imtiyozni tasdiqlash vakolatlarini alohida belgilash.
- [ ] Mavjud Django loyihasida PostgreSQL, Asia/Tashkent va o‘zbekcha interfeysni sozlash. Maxfiy qiymatlarni koddan tashqarida saqlash.
- [ ] Kirish, chiqish, hisobni faolsizlantirish, serverda huquqlarni tekshirish va muhim o‘zgarishlar jurnalini yaratish. Sun’iy ma’lumotli sinov hisoblarini tayyorlash.

> Hafta yakuni — o‘qituvchi to‘lovlar manzilini to‘g‘ridan to‘g‘ri ocholmaydi. Faolsizlantirilgan xodim tizimga qayta kira olmaydi.

### 2-hafta · 6–10-ish kunlari · Guruhdan yo‘qlamagacha

**Mas’ullar** — dasturchi, administrator va o‘qituvchi. **Talablar** — F-02, F-03, N-02. Kirish huquqlari tayyor bo‘lishi kerak.

- [ ] Fan, guruh, jadval, o‘quvchi kodi, ota-ona va a’zolik sanalarini bog‘lash. Guruh almashtirish va arxivlashda tarixni saqlash.
- [ ] Jadvaldan darslarni yaratish. “Bugungi darslar” sahifasida o‘qituvchining faqat o‘z guruhlari va dars kunidagi faol a’zolarini ko‘rsatish.
- [ ] “Hamma keldi”, to‘rtta davomat holati, qoralama, yakuniy tekshiruv va sabab bilan tuzatishni ishlab chiqish. Barcha satrlar belgilanmaguncha tasdiqlashni cheklash.

> Hafta yakuni — 360 piksel kenglikdagi ekranda yo‘qlama gorizontal surmasdan bajariladi. Bir kundagi ikki dars alohida saqlanadi. Begona guruhga kirish rad etiladi.

### 3-hafta · 11–15-ish kunlari · Telegram xabarlari

**Mas’ullar** — dasturchi va administrator. **Talablar** — F-03, F-04, N-01. Rahbar qaysi holatlarda xabar yuborilishini va ulanmagan oilaga kim qo‘ng‘iroq qilishini belgilaydi.

- [ ] Ota-onani bir martalik havola orqali shaxsiy chatga ulash. Administrator tekshiruvi, bir nechta farzand va eski ulanishni bekor qilishni qo‘llash.
- [ ] Davomat va xabar navbatini birga saqlash. Fon jarayonida manzil hamda eng so‘nggi holatni tekshirish. Qoralama yoki bekor qilingan darsdan xabar yubormaslik.
- [ ] Tuzatish, vaqtinchalik xatoda qayta urinish va yuborilmagan xabarlar ro‘yxatini sinov chatlarida tekshirish.

> Hafta yakuni — qayta saqlash xabarni takrorlamaydi. Bot bloklansa ham yo‘qlama saqlanadi va administrator muammoni ko‘radi.

## 3. Hisoblar, to‘lovlar va hisobotlar

### 4-hafta · 16–20-ish kunlari · Oylik hisob va chegirma

**Mas’ullar** — dasturchi va rahbar. **Talablar** — F-05, F-07. Guruh a’zoligi va oilaviy bog‘lanishlar 2-haftada tayyorlanadi.

- [ ] Rahbar bilan guruh tariflari, oxirgi to‘lov kuni va oy o‘rtasida kelish, ketish yoki tanaffus qilish qoidalarini yozib olish. Noaniq hisoblarni xodim tekshiruviga chiqarish.
- [ ] A’lochilik mezoni, oiladagi qaysi bolalar chegirma olishi, foizlar, amal muddati, yaxlitlash va ikki imtiyoz birga kelgandagi qoidani kelishish.
- [ ] Bir bolani oilada bir marta sanash. Tasdiqlangan imtiyoz va narxni har bir a’zolik uchun oylik hisobda saqlash. Takroriy yaratish va eski oylarning o‘zgarishini cheklash.

> Hafta yakuni — sinov misolida 500 000 so‘mdan 15% chegirilgach, hisob 425 000 so‘m bo‘ladi. Amaldagi chegirma foizini markaz belgilaydi.

### 5-hafta · 21–25-ish kunlari · Tushumni tekshirish

**Mas’ullar** — dasturchi, kassir va tekshiruvchi. **Talablar** — F-06, N-01. To‘lovlar 4-haftada ochilgan hisoblarga bog‘lanadi.

- [ ] Summa, sana, usul va hujjat raqamini kiritish. Bitta tushumni bir necha kursga taqsimlashda jami summani tekshirish.
- [ ] “Tekshiruvda”, “Tasdiqlangan”, “Rad etilgan” va “Bekor qilingan” holatlarini joriy qilish. Sabab, xodim, vaqt va bekor qilingan yozuv tarixini saqlash.
- [ ] Tasdiqlash vaqtida qoldiqni qayta tekshirish. Takroriy, manfiy, nol va ortiqcha to‘lovlarni to‘xtatish. Avans masalasini rahbar bilan alohida kelishish.

> Hafta yakuni — 300 000 so‘m tekshiruvda turganda qoldiq 425 000 so‘m. Tasdiqlansa 125 000 so‘m qoladi. Bekor qilinsa qoldiq 425 000 so‘mga qaytadi.

### 6-hafta · 26–30-ish kunlari · Rahbar paneli va Excel

**Mas’ullar** — dasturchi, administrator va rahbar. **Talablar** — F-08, F-09.

- [ ] Davomat, tugallanmagan darslar, kurs oyi bo‘yicha hisoblar va pul kelgan sana bo‘yicha tushumlarni alohida ko‘rsatish.
- [ ] To‘liq to‘laganlar, qisman to‘laganlar, to‘lamaganlar, qarzdorlar va tekshiruvdagi tushumlar ro‘yxatini tuzish. Oy, fan, guruh va o‘quvchi bo‘yicha filtrlash hamda Excel eksportini qo‘shish.
- [ ] Excel importida qator xatolari va jami summalarni oldindan ko‘rsatish. Boshlang‘ich qarzni yangi tushumdan ajratish va qayta yuklanganda takrorlanishini tekshirish.

> Hafta yakuni — muddati o‘tmagan qoldiq qarzga kirmaydi. Filtrlangan ro‘yxat va Excel faylidagi jami summalar mos keladi.

## 4. Sinov va markazga topshirish

### 7-hafta · 31–35-ish kunlari · Ishga tayyorlik

**Mas’ullar** — dasturchi, administrator va sinov guruhining o‘qituvchisi. **Talablar** — N-01, N-02 va 5-bo‘limdagi barcha qabul sinovlari.

- [ ] Sinov bazasida 12 guruh, 180 a’zolik va bir vaqtda ishlaydigan 5 xodimni modellashtirish. Ro‘yxat ochish va davomat saqlash amallarining kamida 95 foizi 2 soniya ichida tugashini tekshirish. Telegram javobini alohida o‘lchash.
- [ ] HTTPS, xodimlar huquqlari, maxfiy qiymatlar va jurnallarni tekshirish. Kundalik himoyalangan zaxira nusxasini sozlash va alohida bazaga tiklab ko‘rish.
- [ ] Qabul sinovlarini bajarish, xatolarni tuzatib qayta tekshirish. Administrator va o‘qituvchiga sinov ma’lumotlarida qisqa amaliy mashg‘ulot o‘tkazish.

> Haqiqiy ma’lumotlarga o‘tishdan oldin begona ma’lumotga kirish, xato manzilga xabar yuborish, noto‘g‘ri hisoblash va tiklash bilan bog‘liq muammolar bartaraf etiladi.

### 8-hafta · 36–40-ish kunlari · Bir guruhda bir haftalik sinov

**Mas’ullar** — o‘qituvchi, administrator, kassir va dasturchi. Sinov davomida daftar va elektron tizim parallel yuritiladi.

- [ ] Boshlanishida guruh ro‘yxati, tasdiqlangan ota-ona aloqalari, tariflar, qarz oylari va boshlang‘ich qoldiqlarni solishtirib, bitta guruhni import qilish.
- [ ] Har darsdan so‘ng belgilangan bolalar soni va holatlarini daftar bilan tekshirish. Ulanmagan oilalar va ketmagan xabarlarni administratorga berish.
- [ ] Kun oxirida kassa tushumi va tizimdagi tasdiqlangan summani solishtirish. Har bir farq uchun sabab, mas’ul va qayta tekshiruv natijasini yozish.

> Kengaytirish sharti — o‘quvchilar kesimidagi qoldiqlar, davomat va jami tushum mos keladi. Farq qolsa, qolgan guruhlarni ulash kechiktiriladi.

### 9-hafta · 41–45-ish kunlari · Qolgan 11 guruh

**Mas’ullar** — dasturchi, administrator va rahbar. Sinov natijalarini rahbar ko‘rib chiqadi.

- [ ] Har bir importdan oldin zaxira olish. Qolgan guruhlarni fanlar bo‘yicha navbat bilan ulash. Har safar a’zolar soni va qoldiqlarni asl ro‘yxat bilan tekshirish.
- [ ] Xodimlarga o‘z vazifalarini bajartirib ko‘rish. Muammolar bo‘yicha murojaat qilinadigan mas’ulni va asosiy hisob elektron tizimga o‘tadigan sanani qayd etish.
- [ ] Rahbarga kod, migratsiyalar, kalitlarsiz sozlash namunasi, Excel shabloni, sinov bayonnomasi, zaxiralash va tiklash yo‘riqnomasi hamda xodimlar qo‘llanmasini topshirish.

## 5. Qabul sinovlari va natijalarni qayd etish

Quyidagi sinovlar tegishli funksiyani ishlab chiqish vaqtida bajariladi va 7-haftada birgalikda takrorlanadi. Har bir natija uchun sana, tekshirgan xodim va dalil sinov bayonnomasida qayd etiladi. Boshlang‘ich holatda sinovlar hali o‘tkazilmagan.

### Kirish, davomat va xabarlar

- [ ] **Q-01** — 2-hafta. O‘qituvchi boshqa guruh manzili orqali o‘quvchilarni ham, to‘lovlarni ham ko‘ra olmaydi.
- [ ] **Q-02** — 3-hafta. Ota-ona o‘zining ikki farzandi bo‘yicha xabar oladi. Begona bolaga oid xabar kelmaydi. Ishlatilgan yoki bekor qilingan havola qayta ishlamaydi.
- [ ] **Q-03** — 3-hafta. Bir xil davomat ikki marta saqlansa, bitta xabar yaratiladi. “Kelmadi”dan “Kechikdi”ga tuzatish faqat tegishli ota-onaga boradi.
- [ ] **Q-07** — 3-hafta. Bot bloklanganda davomat yo‘qolmaydi. Administrator jo‘natilmagan xabarni topadi.

### Hisoblar va pul tushumi

- [ ] **Q-04** — 5–6-haftalar. 300 000 so‘mlik to‘lov rad etilsa 425 000 so‘m, tasdiqlansa 125 000 so‘m qoladi. Qoldiq muddatning ertasi kuni qarzga o‘tadi.
- [ ] **Q-05** — 4–5-haftalar. Bir kurs hisobi yopilganda ikkinchi kurs qoldig‘i va yangi chegirma berilganda oldingi oylar o‘zgarmaydi.
- [ ] **Q-08** — 5-hafta. Tasdiqlash tugmasi ikki marta bosilsa, tushum bir marta hisoblanadi. Bekor qilinganda qoldiq tiklanadi va sabab jurnalga yoziladi.

### Excel va zaxira nusxasi

- [ ] **Q-06** — 6-hafta. Importdan oldin xatolar va jami summalar ko‘rinadi. Faylni qayta yuklash o‘quvchilar yoki eski qarzlar sonini oshirmaydi.
- [ ] **Q-09** — 6–7-haftalar. Filtrlangan Excel hisoboti bilan ekrandagi jami summa teng. Zaxira nusxasi sinov bazasiga muvaffaqiyatli tiklanadi.

### Muammo aniqlanganda

| Muammo | Birinchi chora va mas’ul |
| --- | --- |
| Ota-ona noto‘g‘ri bog‘langan | Administrator ulanishni to‘xtatadi. Dasturchi navbatdagi xabarlar manzilini tekshiradi. |
| Qoldiqda farq bor | Kassir hujjatni topadi. Tekshiruvchi xato yozuvni sabab bilan tuzatib, hisobni qayta solishtiradi. |
| Importda tafovut bor | Administrator keyingi guruhni yuklashni to‘xtatadi. Dasturchi farqni sinov bazasida tekshiradi. |
