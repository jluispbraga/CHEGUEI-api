from rest_framework.routers import DefaultRouter

from core import views

router = DefaultRouter()
router.register('user', views.UserView)
router.register('user_face_image', views.UserFaceImageView)
router.register('group', views.GroupView)
router.register('user_group', views.UserGroupView)
router.register('permission', views.PermissionView)
urlpatterns = router.urls
