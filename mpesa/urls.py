from django.urls import path
from . import views
from .views import test_access_token
from .views import test_stk_push
from .views import stk_push_callback
from .views import register_user, login_user

urlpatterns = [
    path('members/', views.get_members, name='get_members'),
    path('members/<int:id>/',views.get_member,name='get_member'),
    path('add-member/', views.add_member, name='add_member'),
    path("members/update/<int:member_id>/", views.update_member, name="update_member"),
    path("members/delete/<int:member_id>/", views.delete_member, name="delete_member"),
    path('members/totals/', views.get_members_totals, name='get_members_totals'),

    path('goals/', views.get_goals, name='get_goals'),
    path('add-goal/', views.add_goal, name='add_goal'),

    path('test-token/', test_access_token, name='test_token'),
    path('test-stk/', test_stk_push, name='test_stk'),
    path('callback/', stk_push_callback, name='stk_callback'),

    path('contributions/', views.get_contributions, name='get_contributions'),
    path('contributions/<int:id>/', views.get_contribution, name='get_contribution'),
    path('add-contribution/', views.add_contribution, name='add_contribution'),
    path('contributions/update/<int:contribution_id>/', views.update_contribution, name='update_contribution'),
    path('contributions/delete/<int:contribution_id>/', views.delete_contribution, name='delete_contribution'),


    path('transactions/', views.get_transactions, name='get_transactions'),
    path('transactions/update/<int:transaction_id>/', views.update_transaction, name='update_transaction'),
    path('transactions/delete/<int:transaction_id>/', views.delete_transaction, name='delete_transaction'),
    path('add-transaction/', views.add_transaction,name='add_transaction'),
    
    path('delete-goal/<int:goal_id>/', views.delete_goal, name='delete_goal'),
    path("auth/register/", register_user),
    path("auth/login/", login_user),

    path('goals/update/<int:goal_id>/', views.update_goal, name='update_goal'),
]