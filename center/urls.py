from django.urls import path

from . import finance as f
from . import sheets, telegram
from . import teaching as t
from . import views as v

urlpatterns = [
    path("ustoz/", t.dashboard, name="teacher_home"),
    path("jadval/", t.timetable, name="timetable"),
    path("guruhlar/<int:pk>/", t.members, name="members"),
    path("tanaffus/<int:pk>/", t.pause, name="pause"),
    path("davom/<int:pk>/", t.resume, name="resume"),
    path("sinov/", t.trials, name="trials"),
    path("sinov/yangi/", t.trial_add, name="trial_add"),
    path("sinov/<int:pk>/", t.trial_result, name="trial_result"),
    path("sinov/<int:pk>/qabul/", t.trial_join, name="trial_join"),
    path("qoldirilgan/", t.missed, name="missed"),
    path("qayta/<int:pk>/", t.makeup, name="makeup"),
    path("tavsiya/<int:pk>/", t.recommend, name="recommend"),
    path("qaror/<int:pk>/", t.decide, name="decide"),
    path("hisobotlar/", t.reports, name="reports"),
    path("bildirishnomalar/", t.inbox, name="inbox"),
    path("profil/", t.profile, name="profile"),
    path("maosh/", t.salaries, name="salaries"),
    path("", v.home, name="home"),
    path("darslar/", v.lessons, name="lessons"),
    path("davomat/<int:pk>/", v.attendance, name="attendance"),
    path("guruhlar/", v.groups, name="groups"),
    path("oquvchilar/", v.students, name="students"),
    path("oquvchi/<int:pk>/", v.student, name="student"),
    path("azolik/<int:pk>/", v.enroll, name="enroll"),
    path("azolik/<int:pk>/<int:entry>/", v.enroll, name="end"),
    path("xodimlar/", v.staff, name="staff"),
    path("yangi/<slug:kind>/", v.edit, name="add"),
    path("tahrir/<slug:kind>/<int:pk>/", v.edit, name="edit"),
    path("hisoblar/", f.bills, name="bills"),
    path("hisoblar/yaratish/", f.generate, name="generate"),
    path("hisoblar/<int:pk>/", f.review_bill, name="review_bill"),
    path("tolovlar/", f.payments, name="payments"),
    path("tolovlar/kiritish/", f.pay, name="pay"),
    path("tolovlar/<int:pk>/", f.review_payment, name="review_payment"),
    path("chegirmalar/", v.discounts, name="discounts"),
    path("chegirmalar/<int:pk>/", v.approve_discount, name="approve_discount"),
    path("excel/", sheets.upload, name="upload"),
    path("telegram/", telegram.notices, name="notices"),
    path("jurnal/", v.journal, name="journal"),
]
