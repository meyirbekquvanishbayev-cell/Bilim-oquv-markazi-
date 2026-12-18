# Texnik topshiriq (TZ) — “Bilim” o‘quv markazi

**Loyiha** — Davomat va to‘lov nazorati tizimi  
**Buyurtmachi** — “Bilim” o‘quv markazi  
**Versiya** — 1.0 · 18.12.2026 · Kelishish uchun loyiha

## 1. Maqsad va foydalanuvchilar

**Maqsad.** Daftar va alohida Excel jadvallaridagi takroriy ishlarni kamaytirish, ota-onaga dars natijasini bildirish hamda har bir o‘quvchi uchun oylik to‘lov va qarzni tekshirish imkonini yaratish.

O‘qituvchi va administrator telefon yoki kompyuterdagi brauzerda ishlaydi. Ota-ona farzandining davomatini Telegram botdan shaxsiy xabar orqali biladi. Birinchi versiyada pulni markaz qabul qiladi, tizim esa tekshirilgan tushum va qoldiqni hisoblaydi.

Ingliz tili, matematika va IT bo‘yicha 12 ta guruhda 10–15 nafardan o‘quvchi bor. Bu 120–180 ta guruh a’zoligini anglatadi. Masalan, Malika ingliz tili va IT kurslariga qatnasa, uning profili bitta, darslari va oylik hisoblari har bir kurs uchun alohida bo‘ladi.

### F-01. Kirish va vakolatlar

| Foydalanuvchi | Asosiy ish joyi va vakolati |
| --- | --- |
| O‘qituvchi | **Bugungi darslar** sahifasida faqat o‘z guruhlarini ochadi, yo‘qlama qiladi va oldingi darslarni ko‘radi. To‘lovlarga kirish huquqi yo‘q. |
| Administrator | **Guruhlar**, **O‘quvchilar** va **Xabarlar** bo‘limlarida jadval, guruh a’zoligi, oilaviy bog‘lanish va botga ulanishni boshqaradi. |
| Kassir yoki vakolatli administrator | **To‘lovlar** bo‘limida tushum kiritadi. **Tekshiruv** bo‘limida tasdiqlash vakolati bor xodim bank ko‘chirmasi yoki kassa qaydiga solishtiradi. |
| Rahbar | **Hisobotlar** bo‘limida davomat, tushum, chegirmalar va qarzlarni ko‘radi. Imtiyozlarni tasdiqlaydi. |
| Ota-ona | **Telegram bot** orqali faqat o‘ziga bog‘langan farzandlarning davomat xabarlarini oladi. Alohida saytga kirish talab qilinmaydi. |

Kichik jamoada bir xodimga bir nechta vakolat berish mumkin. Har bir xodim shaxsiy login va parol bilan kiradi. Ishdan ketgan xodimning kirish huquqi bekor qilinadi.

### F-02. Guruhlar va o‘quvchilar

- Administrator fan, guruh nomi, o‘qituvchi, dars kunlari va vaqti, oylik tarif hamda to‘lov muddatini belgilaydi. Jadval bo‘yicha darslar yaratiladi.
- O‘quvchi kartasida yagona kod, ism-familiya, ota-ona aloqasi, guruhlar va a’zolik sanalari saqlanadi. Qidiruv ism, kod yoki guruh bo‘yicha ishlaydi.
- Guruh almashtirilsa, oldingi a’zolik tugatiladi va yangisi ochiladi. Arxivlash oldingi davomat, qarz va to‘lov tarixini saqlaydi.

## 2. Davomat va Telegram bot

### F-03. O‘qituvchi yo‘qlamasi

1. O‘qituvchi sana, vaqt va guruhni tanlaydi. Ro‘yxatda dars sanasida guruh a’zoligi faol bo‘lgan bolalar chiqadi. Bitta guruhning bir kundagi ikkita darsi alohida yuritiladi.
2. “Hamma keldi” tugmasi bilan ro‘yxatni tez belgilab, istisnolarni tuzatishi mumkin. Holatlar — **keldi**, **kechikdi**, **kelmadi**, **sababli kelmadi**. Belgilanmagan satr yo‘qlik hisoblanmaydi.
3. “Tasdiqlash” oldidan o‘quvchilar soni va kelmaganlarning ismlari ko‘rsatiladi. Barcha satrlar to‘ldirilgach, yo‘qlama tasdiqlanadi. Qoralama yoki bekor qilingan dars uchun xabar ketmaydi. Rahbar yakunlanmagan darslarni ko‘radi.
4. Har bir bolaning holati uning tasdiqlangan ota-onasiga shaxsiy chatda yuboriladi. Dars vaqti jadvaldan olinadi. Xabar o‘qituvchining qaydini bildiradi.
5. Masalan, kechikkan bola avval “Kelmadi” deb belgilangan bo‘lsa, o‘qituvchi sababini yozib holatni tuzatadi. Avvalgi xabar yuborilgan bo‘lsa, faqat shu bolaning ota-onasiga tuzatish boradi. O‘zgarmagan ro‘yxat qayta saqlansa, yangi xabar yaratilmaydi.

**Namunaviy xabar**

> Bilim • 18-dekabr, 15:00 • IT-02  
> Malika bugungi IT darsiga kelmadi. Savol bo‘lsa, markaz bilan bog‘laning.

**Tuzatish**

> Bilim • 18-dekabr, 15:00 • IT-02  
> Malikaning davomati yangilandi. Avvalgi “Kelmadi” belgisi “Kechikdi”ga o‘zgartirildi.

### F-04. Ota-onani ulash va xatolarni boshqarish

- Administrator ota-onaning shaxsini va farzandga aloqasini tekshiradi. Ota-onaga alohida, qisqa muddat amal qiladigan bir martalik havola beradi. Havolada ism yoki telefon bo‘lmaydi.
- Ota-ona botda **Start** tugmasini bosadi. [Telegram botining start havolasi](https://core.telegram.org/bots/features#deep-linking) orqali kelgan tasodifiy kod tekshiriladi. Administrator ulanishni avvaldan ma’lum aloqa kanali orqali tasdiqlagach, shaxsiy chat faollashadi. Guruh chatiga ulash rad etiladi.
- Ikki farzand bitta ota-onaga, bitta bola esa bir nechta tasdiqlangan ota-onaga bog‘lanishi mumkin. Aloqa almashsa, eski ulanish o‘chiriladi va navbatdagi xabarlar ham qayta tekshiriladi.
- [Telegram sendMessage](https://core.telegram.org/bots/api#sendmessage) muvaffaqiyatli javob bersa, “Yuborildi” belgilanadi. Bu ota-ona xabarni o‘qiganini anglatmaydi. Vaqtinchalik xatoda tizim qayta urinadi. Ulanmagan, bloklangan yoki yuborilishi noaniq xabarlar administratorga ko‘rsatiladi.

## 3. Oylik hisob va to‘lov tekshiruvi

### F-05. Hisob yaratish

Har oy faol a’zolik uchun bitta hisob ochiladi. Unda guruh, oy, narx, imtiyoz sababi va summasi, to‘lov muddati saqlanadi. Yangi tarif yoki imtiyoz avval yopilgan oylarni o‘zgartirmaydi.

Oylik hisoblarni yaratish takroran ishga tushirilsa ham mavjud oy uchun ikkinchi hisob ochilmaydi. Oy o‘rtasidagi a’zolik yoki guruh almashishi alohida ko‘rib chiqiladi. Haq hisoblash qoidasi tasdiqlanmaguncha bunday hisobni xodim tekshiradi.

### F-06. To‘lov kiritish va tasdiqlash

1. Kassir ism yoki o‘quvchi kodi bo‘yicha qidiradi. Guruh, oy, qoldiqni tekshirib, summa, sana, usul (naqd, karta, o‘tkazma) va kvitansiya yoki operatsiya raqamini kiritadi.
2. Yozuv **Tekshiruvda** ro‘yxatiga tushadi. Tekshiruvchi asl kassa qaydi yoki bank ko‘chirmasi bilan solishtiradi. Mos bo‘lsa **Tasdiqlash**, mos kelmasa sababini yozib **Rad etish** tanlanadi. Faqat tasdiqlangan summa hisobga olinadi.
3. Qisman to‘lash mumkin. Bir o‘quvchining bitta to‘lovi bir necha kursni qoplasa, summa tegishli hisoblarga taqsimlanadi. Taqsimot jami tushumga teng bo‘lishi shart. Tizim takroriy operatsiyani, nol yoki manfiy summani hamda qoldiqdan ortiq to‘lovni tasdiqlashga yo‘l qo‘ymaydi.
4. Tasdiqlangan yozuv o‘chirib yuborilmaydi. Vakolatli xodim bekor qilish sababini yozadi. Tizim qoldiqni qayta hisoblaydi va zarur bo‘lsa yangi to‘lov kiritiladi. Kim, qachon va nimani o‘zgartirgani saqlanadi.

**Hisoblangan haq** = oylik narx − tasdiqlangan chegirma.  
**Qoldiq** = hisoblangan haq − amaldagi tasdiqlangan to‘lovlar yig‘indisi.

“Tekshiruvda” holatidan “Tasdiqlangan” yoki “Rad etilgan” holatiga o‘tish mumkin. Faqat tasdiqlangan to‘lovni bekor qilish mumkin. Rad etilgan yozuv tuzatilsa, avvalgi yozuvga bog‘langan yangi so‘rov ochiladi.

### F-07. A’lochilik va oilaviy chegirma

Administrator a’lochilik uchun baho yoki test natijasini kiritadi. Oilaviy chegirma uchun tizim bir oilaga bog‘langan, faol kursga qatnaydigan farzandlarni sanaydi. Bir bola ikki guruhda o‘qisa ham bir marta sanaladi. Familiya bir xilligi yetarli asos bo‘lmaydi. Tizim mos imtiyozlarni taklif qiladi, vakolatli xodim tasdiqlaydi. Foiz va amal qilish muddatini markaz belgilaydi.

Har bir o‘quvchi va guruh uchun imtiyozga asos bo‘lgan qaror, boshlanish va tugash oyi, tasdiqlovchi hamda foiz saqlanadi. Chegirma 0–100% oralig‘ida belgilanadi. Hisoblangan chegirmani eng yaqin butun so‘mga yaxlitlash taklif qilinadi.

## 4. Hisoblash namunasi va hisobotlar

### Ikki imtiyoz bir vaqtda qo‘llanishi mumkin bo‘lgan holat

**Misol uchun** oylik 500 000 so‘m, a’lochilik 15%, oilaviy imtiyoz 10% bo‘lsin. Ikkalasi mos kelsa, kattasini qo‘llashni taklif qilamiz. Bu raqamlar va qoida markaz bilan kelishiladi.

| Amal | Natija |
| --- | ---: |
| 15% chegirma | 75 000 so‘m |
| To‘lanishi kerak | 425 000 so‘m |
| 300 000 so‘m tekshiruvda | Qoldiq 425 000 so‘m |
| 300 000 so‘m tasdiqlandi | Qoldiq 125 000 so‘m |
| Yana 125 000 so‘m tasdiqlandi | Qoldiq 0 so‘m |

Masalan, to‘lovning oxirgi kuni 10-dekabr bo‘lsa, 125 000 so‘m qoldiq 11-dekabrdan qarz hisoblanadi. Qoldiq muddat tugashidan oldin yopilsa, o‘quvchi qarzdorlar ro‘yxatiga kirmaydi.

### F-08. Ro‘yxatlar va hisobotlar

Oy, fan, guruh va o‘quvchi bo‘yicha qidirish hamda Excelga chiqarish rejalashtiriladi.

| Ro‘yxat | Tanlash qoidasi |
| --- | --- |
| To‘liq to‘laganlar | Tanlangan davrda to‘lanishi kerak bo‘lgan barcha hisoblar yopilgan. To‘liq imtiyozli hisoblar alohida belgilanadi. |
| Qisman to‘laganlar | Tasdiqlangan to‘lov bor, qoldiq ham bor. |
| To‘lamaganlar | To‘lanishi kerak bo‘lgan summa musbat, tasdiqlangan to‘lov yo‘q. |
| Qarzdorlar | To‘lov muddati o‘tgan va qoldiq musbat. Qisman to‘lagan bola ham bu ro‘yxatga tushishi mumkin. |
| Tekshiruvda | Hali tasdiqlanmagan yoki rad qilinmagan tushumlar. |

O‘quvchi bir necha kursga qatnasa, umumiy ro‘yxatda bir marta chiqadi. Tafsilotlarda guruh va oylar kesimida qoldiq ochiladi. Avvalgi oylardan qolgan qarz joriy oy hisobi yopilganda ham umumiy qarzdorlikda ko‘rinadi. **Oylik hisob** kurs oyi bo‘yicha, **haqiqiy tushum** pul kelgan sana bo‘yicha yuritiladi.

Rahbar bosh sahifada faol o‘quvchilar va guruhlar soni, bugungi o‘tilgan va yo‘qlamasi tugallanmagan darslar, kelmaganlar, oylik tushum va jami muddati o‘tgan qarzni ko‘radi. Har bir jamlanmadan tegishli ro‘yxatga o‘tish mumkin.

Davomat foizi = (keldi + kechikdi) / tasdiqlangan davomat yozuvlari × 100. Sababli va sababsiz yo‘qlik alohida sanaladi. Bekor qilingan darslar chiqarib tashlanadi. Yozuv bo‘lmasa “Ma’lumot yo‘q” chiqadi.

## 5. Texnik tuzilma va ma’lumotlar

Mavjud **Django** loyihasini bitta veb-ilova sifatida rivojlantirish yetarli. Telefon ekraniga mos Django sahifalari, xodimlar uchun Django autentifikatsiyasi va rollari, markazning umumiy bazasi uchun **PostgreSQL** taklif qilinadi. Telegram bilan ishlash uchun bitta fon jarayoni yetadi. Birinchi bosqichda alohida mobil ilova talab qilinmaydi.

| Ma’lumotlar | Saqlanadigan bog‘lanish va cheklov |
| --- | --- |
| User, Group, CourseGroup | Django foydalanuvchisi va huquqlari. O‘quv guruhi uchun fan, o‘qituvchi, tarif, jadval va faol davr. |
| Student, Guardian, StudentGuardian | O‘quvchi kodi, tasdiqlangan ota-ona va shaxsiy chat. Har bir bola bilan aloqa alohida boshqariladi. |
| Enrollment | O‘quvchi, guruh, boshlash va tugatish sanasi. Shu guruhda faol a’zolik takrorlanmaydi. |
| Lesson, Attendance | Guruh va boshlanish vaqti darsni aniqlaydi. Dars va a’zolik juftligi uchun bitta davomat yozuvi, holat va tahrir raqami. |
| Discount, MonthlyBill | Imtiyoz turi, asos, miqdor, amal davri va tasdiqlovchi. Har bir a’zolik va oyga yagona hisob. |
| Payment, PaymentAllocation | Tushum raqami, sana, usul, summa, holat, kirituvchi va tekshiruvchi. Taqsimot har bir hisobga qancha yo‘naltirilganini saqlaydi. |
| Notification, AuditLog | Xabar navbati, urinishlar va natija. Muhim o‘zgarishlar uchun xodim, vaqt, eski va yangi qiymat hamda sabab. |

### N-01. Ma’lumotlar yaxlitligi va himoyasi

- Davomat va xabar navbati bitta tranzaksiyada yoziladi. Davomat yozuvi, tahrir raqami va qabul qiluvchi bo‘yicha bitta xabar yozuvi yaratiladi. Fon jarayoni faqat saqlangan, dolzarb xabarlarni jo‘natadi. Telegram vaqtincha ishlamasa ham yo‘qlama saqlanadi.
- Summalar butun so‘mda saqlanadi. Tasdiqlash paytida tegishli hisoblar tranzaksiya ichida bloklanadi va qoldiq qayta tekshiriladi. Bir yozuvni ikki marta tasdiqlash tushumni oshirmaydi.
- Har bir so‘rovda server xodim vakolati va guruhga kirish huquqini tekshiradi. Ota-onaga umumiy ro‘yxat yoki boshqa bolalar ma’lumoti chiqmaydi. Bot kaliti koddan tashqarida saqlanadi.
- Mahalliy vaqt — Asia/Tashkent. Haqiqiy ma’lumotlar bilan ishlashdan oldin HTTPS, cheklangan kirish, kundalik himoyalangan zaxira nusxa va tiklash sinovi yo‘lga qo‘yiladi.
- Davomat holati o‘zgarganda tarix saqlanadi. Eski holat hali yuborilmagan bo‘lsa, faqat yangi holat jo‘natiladi.
- O‘quvchi va oila aloqalari faqat vakolatli xodimlarga ochiladi. Eksport va ulanishni bekor qilish amallari jurnalga yoziladi. Parol va bir martalik kodlar jurnalga tushmaydi.

## 6. Ma’lumotlarni ko‘chirish va joriy etish

### F-09. Excel bilan ishlash

- Import shablonida o‘quvchi kodi, ism-familiya, ota-ona aloqasi, guruh kodi, a’zolik sanasi, tarif, imtiyoz asosi va foizi, boshlang‘ich qarz, qarz oyi hamda muddati bo‘ladi. Bir bola ikki guruhga kirsa, bir xil kod bilan ikki qator beriladi.
- Administrator faylni yuklaydi. Dastur topilmagan guruh, yaroqsiz sana, takroriy satr, manfiy summa va bir kodga turli ism berilgan holatlarni qator raqami bilan ko‘rsatadi. Tasdiqlashgacha asosiy bazaga yozilmaydi.
- Boshlang‘ich qarz alohida qoldiq sifatida saqlanadi. U yangi tushumga qo‘shilmaydi. Xuddi shu oy uchun eski qarz va yangi hisob takroran yaratilmaydi.
- Hisobotni yuklab olishda tanlangan filtrlar saqlanadi. Qarzdorlar faylida o‘quvchi kodi, ism, guruh, oy, muddat, hisoblangan haq, to‘langan summa va qarz bo‘ladi.

### N-02. Ishlash talablari

Interfeys o‘zbek tilida, lotin yozuvida bo‘ladi. Kengligi 360 piksel bo‘lgan ekranda o‘qituvchi yo‘qlamani gorizontal surmasdan tugata olishi kerak. Sinov uchun 12 guruh, 180 a’zolik va bir vaqtning o‘zida ishlaydigan 5 nafar xodim taklif qilinadi. Oddiy ro‘yxatlarni ochish va yo‘qlamani saqlash amallarining kamida 95 foizi sinov muhitida 2 soniyada yakunlanishi maqsad qilinadi. Telegram javobi alohida o‘lchanadi.

### Joriy etish bosqichlari

| Bosqich | Yakunida nima tekshiriladi? |
| --- | --- |
| 1. Ma’lumotlarni tayyorlash | Excel nusxasi va daftar solishtiriladi. O‘quvchi kodi, ism, guruh, ota-ona aloqasi, tarif, imtiyoz, boshlang‘ich qoldiq va uning oyi aniqlanadi. Noaniq satrlar qo‘lda tekshiriladi. |
| 2. Bir guruhda davomat | Sinov hisoblari bilan o‘qituvchi yo‘qlama qiladi. Telegram ulanishi, xato tuzatish, qayta saqlash va aloqa uzilishi tekshiriladi. |
| 3. To‘lov nazorati | Bir oylik hisoblar ochiladi. Qisman to‘lov, rad etish, takroriy tasdiqlash, imtiyozlar va qarzdorlar ro‘yxati asl qaydlar bilan solishtiriladi. |
| 4. Sinov va kengaytirish | Bir guruhda bir hafta parallel hisob yuritish tavsiya etiladi. Davomat, tasdiqlangan tushum va qoldiq mos kelgach, qolgan 11 guruh ko‘chiriladi. |

## 7. Qabul qilish va topshirish

### Qabul sinovlari

- **Q-01** — O‘qituvchi boshqa guruh manzilini ochsa ham, o‘quvchilar ro‘yxati va to‘lovlarni ko‘rmaydi.
- **Q-02** — Ikki farzandi bor ota-ona ikkala farzandining xabarini oladi. Begona bolaga oid xabar kelmaydi. Bekor qilingan yoki ishlatilgan havola qayta ulashga yaramaydi.
- **Q-03** — Bir xil davomat ikki marta saqlansa, ikkinchi xabar yaratilmaydi. “Kelmadi”dan “Kechikdi”ga o‘zgarsa, tegishli ota-onaga tuzatish yuboriladi.
- **Q-04** — 4-bo‘limdagi misolda 300 000 so‘m rad etilsa, qoldiq 425 000 so‘m bo‘lib qoladi. Tasdiqlansa, 125 000 so‘m qoladi. Muddatning ertasi kuni shu summa qarzga o‘tadi.
- **Q-05** — Ikki kursdan birining hisobi yopilsa, ikkinchi kurs qoldig‘i yo‘qolmaydi. Yangi oyda chegirma o‘zgarsa, oldingi hisoblar o‘zgarmaydi.
- **Q-06** — Bir xil Excel fayli qayta yuklanganda o‘quvchilar va boshlang‘ich qarzlar ikki marta yaratilmaydi. Importdan avval xatolar va jami summalarni ko‘rish mumkin.
- **Q-07** — Ota-ona botni bloklasa, yo‘qlama saqlanadi va administrator yuborilmagan xabarni topa oladi.
- **Q-08** — Tasdiqlash tugmasi ikki marta bosilganda summa bir marta hisoblanadi. Bekor qilishdan keyin qoldiq tiklanadi va sabab jurnalda qoladi.
- **Q-09** — Filtrlangan Excel hisobotidagi jami summa ekrandagi jamiga mos keladi. Zaxira nusxasidan sinov bazasini tiklash muvaffaqiyatli tugaydi.

### Topshiriladigan natijalar

Ishlab chiqish tugaganda Django loyiha kodi, baza migratsiyalari, maxfiy kalitlarsiz sozlash namunasi, Excel import shabloni, sinov natijalari, zaxiralash va tiklash yo‘riqnomasi hamda o‘qituvchi va administrator uchun qisqa qo‘llanma topshiriladi.

### Markaz rahbari bilan kelishiladigan qarorlar

1. Har bir guruhning oylik narxi va oxirgi to‘lov kuni qanday? Oy o‘rtasida kelgan, ketgan yoki kursni vaqtincha to‘xtatgan bola uchun haq qanday hisoblanadi?
2. A’lochilik qaysi natijaga qarab beriladi? Oilaviy chegirma barcha farzandlargami yoki ikkinchisidan boshlabmi? Foizlar, muddat va ikkala imtiyoz birga kelgandagi qoida qanday?
3. Tushumni kim kiritadi va kim tasdiqlaydi? Ortiqcha pulni keyingi oyga avans sifatida o‘tkazish kerakmi?
4. Har bir dars natijasi yuborilsinmi yoki faqat kechikish va kelmaslikmi? Botga ulanmagan ota-onaga kim qo‘ng‘iroq qiladi?

**Birinchi versiyadan tashqarida** — Telegram orqali to‘lov eslatmalari, ota-onaning oylik hisobotni so‘rashi, zarurat bo‘lsa bank yoki to‘lov provayderi bilan avtomatik solishtirish.
