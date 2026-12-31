
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User
from django.contrib.auth import authenticate
from django.contrib.auth import login as auth_login
from django.contrib.auth import logout as auth_logout
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required
from django.utils.http import url_has_allowed_host_and_scheme
from django.conf import settings
from django.db import connection

from .models import Profile
from product.models import Address, Order, Wishlist


# =====================================
# REGISTER
# =====================================

def register(request):

    if request.method == 'POST':

        username = request.POST.get('username', '').strip()
        full_name = request.POST.get('full_name', '').strip()
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')

        if not all([username, full_name, email, phone, password]):
            messages.error(request, 'Please fill all required fields.')
            return redirect('register')

        if password != confirm_password:
            messages.error(request, 'Passwords do not match!')
            return redirect('register')

        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists!')
            return redirect('register')

        if User.objects.filter(email=email).exists():
            messages.error(request, 'Email already registered!')
            return redirect('register')

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password
        )

        Profile.objects.create(
            user=user,
            full_name=full_name,
            phone=phone
        )

        messages.success(
            request,
            'Account created successfully! Please login.'
        )

        return redirect('login')

    return render(request, 'register.html')


# =====================================
# LOGIN
# =====================================


def login(request):

    if request.method == 'POST':

        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:

            auth_login(request, user)

            messages.success(request, 'Login successful!')

            next_url = (
                request.POST.get('next')
                or request.GET.get('next')
            )

            if next_url and url_has_allowed_host_and_scheme(
                url=next_url,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure()
            ):
                return redirect(next_url)

            return redirect('product')

        messages.error(request, 'Invalid username or password!')

    return render(request, 'login.html')


# =====================================
# LOGOUT
# =====================================

@require_POST
def logout(request):

    auth_logout(request)

    messages.success(request, 'You have been logged out.')

    return redirect('product')


# =====================================
# MY ACCOUNT DASHBOARD
# =====================================

@login_required(login_url='login')
def my_account(request):

    profile, created = Profile.objects.get_or_create(
        user=request.user,
        defaults={
            'full_name': request.user.get_full_name() or request.user.username,
            'phone': ''
        }
    )

    orders = Order.objects.filter(
        user=request.user
    ).order_by('-created_at')[:5]

    addresses = Address.objects.filter(
        user=request.user
    ).order_by('-is_default', '-id')

    wishlist_count = Wishlist.objects.filter(
        user=request.user
    ).count()

    total_orders = Order.objects.filter(
        user=request.user
    ).count()

    return render(request, 'my_account.html', {
        'profile': profile,
        'orders': orders,
        'addresses': addresses,
        'wishlist_count': wishlist_count,
        'total_orders': total_orders,
    })


# =====================================
# EDIT PROFILE
# =====================================

@login_required(login_url='login')
def edit_profile(request):

    profile, created = Profile.objects.get_or_create(
        user=request.user,
        defaults={
            'full_name': request.user.get_full_name() or request.user.username,
            'phone': ''
        }
    )

    if request.method == 'POST':

        full_name = request.POST.get('full_name', '').strip()
        phone = request.POST.get('phone', '').strip()
        email = request.POST.get('email', '').strip()
        profile_image = request.POST.get('profile_image', '').strip()

        if not full_name or not phone or not email:
            messages.error(request, 'Please fill all required fields.')
            return redirect('edit_profile')

        if len(phone) > 15:
            messages.error(
                request,
                'Phone number cannot exceed 15 characters.'
            )
            return redirect('edit_profile')

        if User.objects.filter(email=email).exclude(
            id=request.user.id
        ).exists():
            messages.error(
                request,
                'This email is already registered.'
            )
            return redirect('edit_profile')

        request.user.email = email
        request.user.save(update_fields=['email'])

        profile.full_name = full_name
        profile.phone = phone
        profile.profile_image = profile_image
        profile.save()

        messages.success(request, 'Profile updated successfully!')

        return redirect('my_account')

    return render(request, 'edit_profile.html', {
        'profile': profile
    })


# =====================================
# ADD ADDRESS
# =====================================

@login_required(login_url='login')
def add_address(request):

    if request.method == 'POST':

        full_name = request.POST.get('full_name', '').strip()
        phone = request.POST.get('phone', '').strip()
        address = request.POST.get('address', '').strip()
        city = request.POST.get('city', '').strip()
        state = request.POST.get('state', '').strip()
        pincode = request.POST.get('pincode', '').strip()
        is_default = request.POST.get('is_default') == 'on'

        if not all([full_name, phone, address, city, state, pincode]):
            messages.error(request, 'Please fill all address details.')
            return redirect('add_address')

        if not phone.isdigit() or not (10 <= len(phone) <= 15):
            messages.error(request, 'Please enter a valid phone number.')
            return redirect('add_address')

        if not pincode.isdigit() or len(pincode) != 6:
            messages.error(request, 'Please enter a valid 6-digit pincode.')
            return redirect('add_address')

        if is_default:
            Address.objects.filter(
                user=request.user
            ).update(is_default=False)

        Address.objects.create(
            user=request.user,
            full_name=full_name,
            phone=phone,
            address=address,
            city=city,
            state=state,
            pincode=pincode,
            is_default=is_default
        )

        messages.success(request, 'Address added successfully!')

        return redirect('my_account')

    return render(request, 'address_form.html', {
        'address': None,
        'page_title': 'Add New Address'
    })


# =====================================
# EDIT ADDRESS
# =====================================

@login_required(login_url='login')
def edit_address(request, id):

    address_obj = get_object_or_404(
        Address,
        id=id,
        user=request.user
    )

    if request.method == 'POST':

        full_name = request.POST.get('full_name', '').strip()
        phone = request.POST.get('phone', '').strip()
        address = request.POST.get('address', '').strip()
        city = request.POST.get('city', '').strip()
        state = request.POST.get('state', '').strip()
        pincode = request.POST.get('pincode', '').strip()
        is_default = request.POST.get('is_default') == 'on'

        if not all([full_name, phone, address, city, state, pincode]):
            messages.error(request, 'Please fill all address details.')
            return redirect('edit_address', id=id)

        if not phone.isdigit() or not (10 <= len(phone) <= 15):
            messages.error(request, 'Please enter a valid phone number.')
            return redirect('edit_address', id=id)

        if not pincode.isdigit() or len(pincode) != 6:
            messages.error(request, 'Please enter a valid 6-digit pincode.')
            return redirect('edit_address', id=id)

        if is_default:
            Address.objects.filter(
                user=request.user
            ).update(is_default=False)

        address_obj.full_name = full_name
        address_obj.phone = phone
        address_obj.address = address
        address_obj.city = city
        address_obj.state = state
        address_obj.pincode = pincode
        address_obj.is_default = is_default

        address_obj.save()

        messages.success(request, 'Address updated successfully!')

        return redirect('my_account')

    return render(request, 'address_form.html', {
        'address': address_obj,
        'page_title': 'Edit Address'
    })


# =====================================
# DELETE ADDRESS
# =====================================

@login_required(login_url='login')
@require_POST
def delete_address(request, id):

    address_obj = get_object_or_404(
        Address,
        id=id,
        user=request.user
    )

    address_obj.delete()

    messages.success(request, 'Address deleted successfully!')

    return redirect('my_account')
