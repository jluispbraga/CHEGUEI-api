from rest_framework.routers import DefaultRouter

from beat import views

router = DefaultRouter()
router.register("journey", views.JourneyView)
router.register("journey_record", views.JourneyRecordView)
router.register("holiday", views.HolidayView)
router.register("payroll", views.PayrollViewSet, basename="payroll")
urlpatterns = router.urls
