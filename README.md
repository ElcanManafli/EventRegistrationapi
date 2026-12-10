# Event Registration REST API

Python, FastAPI və SQLite istifadə edən REST API tədbirlər yaratmağa, iştirakçıları qeydiyyata almağa və boş yerlərin sayını yoxlamağa imkan verir.

## Layihənin işə salınması

Layihənin əsas qovluğunda bu əmrləri icra edin:

```bash
python -m pip install -r requirements.txt
uvicorn main:app --reload
```

Server `http://127.0.0.1:8000` ünvanında işə düşür. Swagger UI üçün `http://127.0.0.1:8000/docs` səhifəsini açın. `events.db` bazası və cədvəllər server ilk dəfə işə düşəndə yaradılır.

## Endpoint-lər

### Tədbir yaratmaq

`POST /events`

Sorğu:

```json
{
  "name": "Python Workshop",
  "date": "2026-12-20",
  "capacity": 50
}
```

Cavab — `201 Created`:

```json
{
  "id": 1,
  "name": "Python Workshop",
  "date": "2026-12-20",
  "capacity": 50
}
```

### Tədbirə qeydiyyatdan keçmək

`POST /events/{event_id}/registrations`

Sorğu:

```json
{
  "name": "Elcan Manaflı",
  "email": "elcan@example.com"
}
```

Cavab — `201 Created`:

```json
{
  "id": 1,
  "event_id": 1,
  "name": "Elcan Manaflı",
  "email": "elcan@example.com"
}
```

Tədbir mövcud deyilsə `404 Not Found`, boş yer qalmayıbsa və ya həmin e-poçt ünvanı tədbirə artıq qeydiyyatdan keçibsə `409 Conflict` qaytarılır.

### Tədbir məlumatlarını əldə etmək

`GET /events/{event_id}`

Sorğu: `GET /events/1`

Cavab — `200 OK`:

```json
{
  "id": 1,
  "name": "Python Workshop",
  "date": "2026-12-20",
  "capacity": 50,
  "registered_count": 1,
  "remaining_spots": 49
}
```

Tədbir mövcud deyilsə `404 Not Found` qaytarılır.

Sorğu məlumatları gözlənilən formatda deyilsə və ya tələb olunan şərtlərə uyğun gəlmirsə, API `422 Unprocessable Entity` cavabı və xətanın səbəbini göstərən `detail` sahəsi qaytarır.

## Suallar və Cavabları

### İki nəfər tədbirin son boş yerinə eyni anda qeydiyyatdan keçməyə çalışarsa, nə baş verər? Kod bu vəziyyətdə necə işləyir?

Qeydiyyat zamanı kod əvvəlcə SQLite bazasında yazma kilidini alır, sonra mövcud qeydiyyat sayını yoxlayır. Eyni anda gələn digər qeydiyyat sorğusu birinci sorğu tamamlanana qədər gözləyir, buna görə iki sorğu eyni son yeri tuta bilmir. Birinci sorğu qeydiyyatı tamamladıqdan sonra ikinci sorğu tutumu yenidən yoxlayır. Yer qalmayıbsa, API `409 Conflict` qaytarır və tədbirin tutumu aşılmır.

### Tədbir 100 000 nəfərlikdirsə və hamı bir dəqiqədə qeydiyyatdan keçməyə çalışırsa, ilk problem nə ola bilər və bunu necə həll etmək olar?

100 000 qeydiyyatın bir dəqiqədə gəlməsi saniyədə təxminən 1 667 yazma sorğusu deməkdir. SQLite yazmaları növbə ilə icra etdiyi üçün əsas problem bazaya yazma növbəsinin uzanması, cavabların gecikməsi və bəzi sorğularda `database is locked` xətasının çıxması ola bilər. Yüksək yazma yükünü idarə etmək üçün PostgreSQL-ə keçər, API serverlərini isə Load Balancer arxasında artırardım; Load Balancer sorğuları serverlər arasında bölür, amma bazadakı yazma darboğazını təkbaşına aradan qaldırmır. Qəfil yük artımında sorğuları növbəyə yığıb tədricən emal etmək gecikməni azaltmağa kömək edə bilər.