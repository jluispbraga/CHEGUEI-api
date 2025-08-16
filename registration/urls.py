from rest_framework.routers import DefaultRouter

from registration import views

router = DefaultRouter()
router.register('enterprise', views.EnterpriseView)
router.register('employee', views.EmployeeView)
router.register('beat', views.BeatView)
router.register('employee_beat', views.EmployeeBeatView)
urlpatterns = router.urls
