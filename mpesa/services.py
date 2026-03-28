from .models import Contribution
from members.models import Member

# Create
def create_contribution(member_id, amount):
    member = Member.objects.get(id=member_id)
    return Contribution.objects.create(member=member, amount=amount)

# Read
def get_all_contributions():
    return Contribution.objects.all()

# Update
def update_contribution(contribution_id, **kwargs):
    contribution = Contribution.objects.get(id=contribution_id)
    for key, value in kwargs.items():
        setattr(contribution, key, value)
    contribution.save()
    return contribution

# Delete
def delete_contribution(contribution_id):
    contribution = Contribution.objects.get(id=contribution_id)
    contribution.delete()
    return True

def delete_all_contributions_for_member(member_id):
    """
    Deletes all contributions for a given member.
    Returns the number of contributions deleted.
    """
    contributions = Contribution.objects.filter(member_id=member_id)
    deleted_count = contributions.count()
    contributions.delete()
    return deleted_count
