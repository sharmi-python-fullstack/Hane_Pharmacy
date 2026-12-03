"""Create or update admin user"""
from core.models import User

email = 'admin@hanepharmacy.com'
password = 'Admin@123'

admin = User.objects.filter(email=email).first()

if admin:
    admin.set_password(password)
    admin.is_staff = True
    admin.is_superuser = True
    admin.role = 'admin'
    admin.first_name = 'Admin'
    admin.last_name = 'User'
    admin.save()
    print('✅ Admin user updated')
else:
    admin = User.objects.create_superuser(
        email=email,
        password=password,
        first_name='Admin',
        last_name='User'
    )
    print('✅ Admin user created')

print(f'\n📧 Email: {admin.email}')
print(f'🔑 Password: {password}')
print(f'👤 Role: {admin.role}')
print(f'🔧 Staff: {admin.is_staff}')
print(f'⭐ Superuser: {admin.is_superuser}')
