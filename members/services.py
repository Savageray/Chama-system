from .models import Member

def create_member(name, phone_number):
    """
    Create a new member and save to the database.
    """
    member = Member.objects.create(
        name=name,
        phone_number=phone_number,
    )
    return member

def get_member(member_id):
    """
    Retrieve a single member by ID.
    """
    try:
        return Member.objects.get(id=member_id)
    except Member.DoesNotExist:
        return None

def get_all_members():
    """
    Retrieve all members.
    """
    return Member.objects.all()

def update_member(member_id, name=None, phone_number=None):
    """
    Update member information.
    """
    member = get_member(member_id)
    if not member:
        return None
    
    if name:
        member.name = name
    if phone_number:
        member.phone_number = phone_number
    
    member.save()
    return member

def delete_member(member_id):
    """
    Delete a member by ID.
    """
    member = get_member(member_id)
    if not member:
        return False
    member.delete()
    return True

