from rest_framework.routers import DefaultRouter

from beat import views

router = DefaultRouter()
router.register('journey', views.JourneyView)
router.register('journey_record', views.JourneyRecordView)
urlpatterns = router.urls
