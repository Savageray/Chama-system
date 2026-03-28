from django.db import models
from members.models import Member



# Storing daily contributions
class Contribution(models.Model):
    member = models.ForeignKey(Member, on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    date = models.DateField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.member.name} - {self.amount}"


# Storing payout order
class PayoutSchedule(models.Model):
    member = models.ForeignKey(Member, on_delete=models.CASCADE)
    payout_date = models.DateField()
    
    def __str__(self):
        return f"{self.member.name} - {self.payout_date}"


# Storing M-PESA transactions (THIS IS YOUR CORE API TABLE)
class MpesaTransaction(models.Model):
    member = models.ForeignKey(Member, on_delete=models.SET_NULL, null=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    mpesa_receipt = models.CharField(max_length=20, blank=True, null=True,unique=True)
    phone_number = models.CharField(max_length=15)
    transaction_date = models.DateTimeField(auto_now_add=True)

    status = models.CharField(max_length=20, default="Pending")

    merchant_request_id = models.CharField(max_length=100, blank=True, null=True)
    checkout_request_id = models.CharField(max_length=100, blank=True, null=True)
    result_code = models.IntegerField(blank=True, null=True)
    result_desc = models.CharField(max_length=200, blank=True, null=True)

    def __str__(self):
        return f"{self.member.name if self.member else self.phone_number} - {self.amount}"


# Storing member saving goals
class SavingGoal(models.Model):
    member = models.ForeignKey(Member, on_delete=models.CASCADE)
    name = models.CharField(max_length=255)
    target_amount = models.DecimalField(max_digits=10, decimal_places=2)
    saved_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    deadline = models.DateField()
    
    def update_status(self):
        if self.saved_amount >= self.target_amount:
            self.status = "Completed"
        elif self.saved_amount > 0:
            self.status = "In Progress"
        else:
            self.status = "Pending"
        self.save()

    def __str__(self):
        return f"{self.member.name} - {self.name} ({self.saved_amount}/{self.target_amount})"


