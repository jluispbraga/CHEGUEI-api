from rest_framework.routers import DefaultRouter

from registration import views

router = DefaultRouter()
router.register('', views.UserView)
router.register('group', views.GroupView)
urlpatterns = router.urls
