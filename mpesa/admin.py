from django.contrib import admin
from django.db.models import Sum
from .models import SavingGoal, Member, Contribution, MpesaTransaction

# Member admin with total contributions
@admin.register(Member)
class MemberAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'phone_number', 'role', 'total_contributions')
    search_fields = ('name', 'phone_number')
    list_filter = ('role',)
    ordering = ('name',)

    # Show total contributions
    def total_contributions(self, obj):
        return obj.contribution_set.aggregate(total=Sum('amount'))['total'] or 0
    total_contributions.short_description = 'Total Contributions'

# Contribution admin
@admin.register(Contribution)
class ContributionAdmin(admin.ModelAdmin):
    list_display = ('id', 'member', 'amount', 'date')
    search_fields = ('member__name',)
    list_filter = ('date',)
    ordering = ('-date',)

# MpesaTransaction admin
@admin.register(MpesaTransaction)
class MpesaTransactionAdmin(admin.ModelAdmin):
    list_display = ('id', 'member', 'amount', 'status')
    search_fields = ('member__name',)
    list_filter = ('status',)
    ordering = ('id',)

# SavingGoal admin with progress
@admin.register(SavingGoal)
class SavingGoalAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'target_amount', 'saved_amount', 'progress', 'deadline')
    search_fields = ('title',)
    list_filter = ('deadline',)
    ordering = ('-deadline',)

    # Show progress as percentage
    def progress(self, obj):
        if obj.target_amount > 0:
            return f"{(obj.saved_amount / obj.target_amount) * 100:.2f}%"
        return "0%"
    progress.short_description = 'Progress'
