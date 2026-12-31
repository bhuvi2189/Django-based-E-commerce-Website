
from django.conf import settings
from django.core.mail import EmailMessage
from django.db import models, transaction
from decimal import Decimal
from io import BytesIO
from datetime import date

from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import get_user_model
from django.db.models import Q, Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone
from django.http import HttpResponse
from django.core import signing

from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4

from .email_utils import send_order_email

from .models import (
    Product,
    Category,
    Order,
    OrderItem,
    Wishlist,
    Coupon,
    Review,
    Address,
    ReturnRequest,
)


# ==========================================
# HELPER: CART DATA
# ==========================================

def get_cart_data(request):

    cart_items = request.session.get('cart', {})

    if not isinstance(cart_items, dict):
        cart_items = {}
        request.session['cart'] = {}
        request.session.modified = True

    products = []
    grand_total = Decimal('0.00')

    for product_id, raw_quantity in cart_items.items():

        try:
            quantity = int(raw_quantity)
            product_obj = Product.objects.filter(
                id=int(product_id),
                is_active=True
            ).first()

        except (TypeError, ValueError):
            continue

        if product_obj is None or quantity <= 0:
            continue

        quantity = min(quantity, product_obj.stock)

        if quantity <= 0:
            continue

        subtotal = (
            product_obj.price * quantity
        ).quantize(Decimal('0.01'))

        product_obj.quantity = quantity
        product_obj.subtotal = subtotal
        product_obj.line_total = subtotal

        products.append(product_obj)
        grand_total += subtotal

        if quantity != int(raw_quantity):
            cart_items[str(product_obj.id)] = quantity

    request.session['cart'] = cart_items
    request.session.modified = True

    return products, grand_total


# ==========================================
# PROFESSIONAL ADMIN DASHBOARD
# ==========================================

@staff_member_required(login_url='/accounts/login/')
def admin_dashboard(request):

    User = get_user_model()

    total_products = Product.objects.count()
    active_products = Product.objects.filter(is_active=True).count()
    total_categories = Category.objects.count()
    total_orders = Order.objects.count()

    total_customers = User.objects.filter(
        is_staff=False,
        is_superuser=False
    ).count()

    # Only paid orders count as revenue.
    paid_orders = Order.objects.filter(
        payment_status='Paid'
    ).exclude(status='Cancelled')

    total_revenue = paid_orders.aggregate(
        total=Sum('total_amount')
    )['total'] or Decimal('0.00')

    # Pending COD collection.
    pending_cod_orders_qs = Order.objects.filter(
        payment_method='COD',
        payment_status='Pending'
    ).exclude(status='Cancelled')

    pending_cod_collection = pending_cod_orders_qs.aggregate(
        total=Sum('total_amount')
    )['total'] or Decimal('0.00')

    pending_cod_orders = pending_cod_orders_qs.count()

    pending_orders = Order.objects.filter(
        status__in=['Order Placed', 'Processing']
    ).count()

    delivered_orders = Order.objects.filter(
        status='Delivered'
    ).count()

    cancelled_orders = Order.objects.filter(
        status='Cancelled'
    ).count()

    pending_returns = ReturnRequest.objects.filter(
        status='Pending'
    ).count()

    total_returns = ReturnRequest.objects.count()

    low_stock_products = Product.objects.filter(
        is_active=True,
        stock__lte=5
    ).order_by('stock')[:8]

    recent_orders = Order.objects.select_related(
        'user'
    ).order_by('-created_at')[:8]

    current_date = timezone.localtime(timezone.now()).date()
    current_month = current_date.year * 12 + current_date.month - 1

    monthly_revenue = paid_orders.annotate(
        month=TruncMonth('created_at')
    ).values('month').annotate(
        total=Sum('total_amount')
    ).order_by('month')

    revenue_map = {
        (item['month'].year, item['month'].month): float(item['total'])
        for item in monthly_revenue
        if item['month'] is not None
    }

    chart_labels = []
    chart_values = []

    for offset in range(5, -1, -1):

        month_index = current_month - offset
        year, month_number = divmod(month_index, 12)
        month_number += 1

        month_date = date(year, month_number, 1)

        chart_labels.append(month_date.strftime('%b %Y'))
        chart_values.append(
            revenue_map.get((year, month_number), 0)
        )

    context = {
        'total_products': total_products,
        'active_products': active_products,
        'total_categories': total_categories,
        'total_orders': total_orders,
        'total_customers': total_customers,
        'total_revenue': total_revenue,

        'pending_cod_collection': pending_cod_collection,
        'pending_cod_orders': pending_cod_orders,

        'pending_orders': pending_orders,
        'delivered_orders': delivered_orders,
        'cancelled_orders': cancelled_orders,
        'pending_returns': pending_returns,
        'total_returns': total_returns,
        'low_stock_products': low_stock_products,
        'recent_orders': recent_orders,
        'chart_labels': chart_labels,
        'chart_values': chart_values,
    }

    return render(request, 'admin_dashboard.html', context)


# ==========================================
# HELPER: COUPON DISCOUNT
# ==========================================

def get_coupon_data(request, total):

    coupon_code = request.session.get('coupon_code')

    if not coupon_code:
        return None, Decimal('0.00'), total

    coupon = Coupon.objects.filter(
        code__iexact=coupon_code,
        active=True
    ).first()

    if coupon is None:
        request.session.pop('coupon_code', None)
        return None, Decimal('0.00'), total

    if coupon.valid_until and coupon.valid_until < timezone.now():
        request.session.pop('coupon_code', None)
        return None, Decimal('0.00'), total

    if coupon.discount_percentage < 1 or coupon.discount_percentage > 100:
        request.session.pop('coupon_code', None)
        return None, Decimal('0.00'), total

    if total < coupon.minimum_order_amount:
        return coupon, Decimal('0.00'), total

    discount = (
        total * Decimal(coupon.discount_percentage) / Decimal('100')
    ).quantize(Decimal('0.01'))

    final_total = total - discount

    return coupon, discount, final_total


# ==========================================
# HELPER: ORDER EMAIL
# ==========================================

def send_order_notification(order, subject, message):

    try:

        if not order.user:
            print(
                f"ORDER EMAIL SKIPPED: Order #{order.id} has no user."
            )
            return False

        if not order.user.email:
            print(
                f"ORDER EMAIL SKIPPED: Order #{order.id} has no email."
            )
            return False

        print("ORDER EMAIL: Starting...")
        print("ORDER EMAIL: Order ID:", order.id)
        print("ORDER EMAIL: Recipient:", order.user.email)

        email_sent = send_order_email(
            order,
            subject,
            message
        )

        if email_sent:
            print(
                f"ORDER EMAIL SENT SUCCESSFULLY: Order #{order.id}"
            )
        else:
            print(
                f"ORDER EMAIL NOT SENT: Order #{order.id}"
            )

        return email_sent

    except Exception as e:

        print(
            f"ORDER EMAIL ERROR for Order #{order.id}: {repr(e)}"
        )

        return False


# ==========================================
# 1. PRODUCT PAGE
# ==========================================

def product(request):

    products = Product.objects.filter(is_active=True)

    search_query = request.GET.get('q', '').strip()
    category_slug = request.GET.get('category', '').strip()
    sort_by = request.GET.get('sort', '').strip()

    if search_query:
        products = products.filter(
            Q(title__icontains=search_query) |
            Q(description__icontains=search_query)
        )

    if category_slug:
        products = products.filter(category__slug=category_slug)

    if sort_by == 'price_low':
        products = products.order_by('price')

    elif sort_by == 'price_high':
        products = products.order_by('-price')

    elif sort_by == 'newest':
        products = products.order_by('-created_at')

    categories = Category.objects.all()

    return render(request, 'product.html', {
        'products': products,
        'categories': categories,
        'search_query': search_query,
        'selected_category': category_slug,
        'sort_by': sort_by,
    })


# ==========================================
# 2. PRODUCT DETAIL
# ==========================================

def product_detail(request, id):

    product_obj = get_object_or_404(
        Product,
        id=id,
        is_active=True
    )

    reviews = Review.objects.filter(
        product=product_obj
    ).select_related('user').order_by('-created_at')

    average_rating = reviews.aggregate(
        average=models.Avg('rating')
    )['average']

    related_products = Product.objects.filter(
        category=product_obj.category,
        is_active=True
    ).exclude(id=product_obj.id)[:4]

    return render(request, 'product_detail.html', {
        'product': product_obj,
        'reviews': reviews,
        'average_rating': average_rating,
        'related_products': related_products,
    })


# ==========================================
# 3. ADD TO CART
# ==========================================

@require_POST
def add_to_cart(request, id):

    product_obj = get_object_or_404(
        Product,
        id=id,
        is_active=True
    )

    cart_items = request.session.get('cart', {})

    if not isinstance(cart_items, dict):
        cart_items = {}

    product_id = str(product_obj.id)
    current_quantity = int(cart_items.get(product_id, 0))

    if current_quantity >= product_obj.stock:
        return redirect('cart')

    cart_items[product_id] = current_quantity + 1

    request.session['cart'] = cart_items
    request.session.modified = True

    return redirect('cart')


# ==========================================
# 4. CART PAGE
# ==========================================

def cart(request):

    products, grand_total = get_cart_data(request)

    coupon, discount, final_total = get_coupon_data(
        request,
        grand_total
    )

    return render(request, 'cart.html', {
        'products': products,
        'grand_total': grand_total,
        'coupon': coupon,
        'discount': discount,
        'final_total': final_total,
    })


# ==========================================
# 5. UPDATE CART
# ==========================================

@require_POST
def update_cart(request, id, action):

    cart_items = request.session.get('cart', {})
    product_id = str(id)

    if not isinstance(cart_items, dict) or product_id not in cart_items:
        return redirect('cart')

    product_obj = Product.objects.filter(
        id=id,
        is_active=True
    ).first()

    if product_obj is None:
        del cart_items[product_id]

    elif action == 'increase':

        current_quantity = int(cart_items[product_id])

        if current_quantity < product_obj.stock:
            cart_items[product_id] = current_quantity + 1

    elif action == 'decrease':

        cart_items[product_id] = int(cart_items[product_id]) - 1

        if cart_items[product_id] <= 0:
            del cart_items[product_id]

    elif action == 'remove':

        del cart_items[product_id]

    else:
        return redirect('cart')

    request.session['cart'] = cart_items
    request.session.modified = True

    return redirect('cart')


# ==========================================
# 6. APPLY COUPON
# ==========================================

@login_required(login_url='login')
@require_POST
def apply_coupon(request):

    code = request.POST.get('coupon_code', '').strip()

    if not code:
        return redirect('cart')

    coupon = Coupon.objects.filter(
        code__iexact=code,
        active=True
    ).first()

    if coupon is None:
        return redirect('cart')

    if coupon.valid_until and coupon.valid_until < timezone.now():
        return redirect('cart')

    if coupon.discount_percentage < 1 or coupon.discount_percentage > 100:
        return redirect('cart')

    products, total = get_cart_data(request)

    if not products:
        return redirect('cart')

    if total < coupon.minimum_order_amount:
        return redirect('cart')

    request.session['coupon_code'] = coupon.code
    request.session.modified = True

    return redirect('cart')


# ==========================================
# 7. REMOVE COUPON
# ==========================================

@require_POST
def remove_coupon(request):

    request.session.pop('coupon_code', None)
    request.session.modified = True

    return redirect('cart')


# ==========================================
# 8. CHECKOUT WITH EMAIL NOTIFICATION
# ==========================================

@login_required(login_url='login')
def checkout(request):

    products, total = get_cart_data(request)

    if not products:
        request.session['cart'] = {}
        request.session.modified = True
        return redirect('cart')

    coupon, discount, final_total = get_coupon_data(
        request,
        total
    )

    saved_addresses = Address.objects.filter(
        user=request.user
    ).order_by('-is_default', '-id')

    default_address = saved_addresses.filter(
        is_default=True
    ).first()

    def checkout_context(**extra):

        context = {
            'products': products,
            'grand_total': total,
            'discount': discount,
            'final_total': final_total,
            'coupon': coupon,
            'saved_addresses': saved_addresses,
            'selected_address': default_address,
        }

        context.update(extra)

        return context

    if request.method == 'GET':

        return render(
            request,
            'checkout.html',
            checkout_context()
        )

    if request.method == 'POST':

        address_id = request.POST.get(
            'address_id', ''
        ).strip()

        save_address = (
            request.POST.get('save_address') == 'on'
        )

        selected_address = None

        if address_id:

            selected_address = get_object_or_404(
                Address,
                id=address_id,
                user=request.user
            )

            customer_name = selected_address.full_name
            phone = selected_address.phone
            address = selected_address.address
            city = selected_address.city
            state = selected_address.state
            pincode = selected_address.pincode

        else:

            customer_name = request.POST.get(
                'customer_name', ''
            ).strip()

            phone = request.POST.get(
                'phone', ''
            ).strip()

            address = request.POST.get(
                'address', ''
            ).strip()

            city = request.POST.get(
                'city', ''
            ).strip()

            state = request.POST.get(
                'state', ''
            ).strip()

            pincode = request.POST.get(
                'pincode', ''
            ).strip()

        payment_method = request.POST.get(
            'payment_method', 'COD'
        )

        if not all([
            customer_name,
            phone,
            address,
            city,
            state,
            pincode
        ]):

            return render(
                request,
                'checkout.html',
                checkout_context(
                    error='Please fill all address details.',
                    selected_address=selected_address
                )
            )

        if not phone.isdigit() or not (10 <= len(phone) <= 15):

            return render(
                request,
                'checkout.html',
                checkout_context(
                    error='Please enter a valid phone number.',
                    selected_address=selected_address
                )
            )

        if not pincode.isdigit() or len(pincode) != 6:

            return render(
                request,
                'checkout.html',
                checkout_context(
                    error='Please enter a valid 6-digit pincode.',
                    selected_address=selected_address
                )
            )

        if payment_method not in [
            'COD', 'UPI', 'CARD', 'NETBANKING'
        ]:

            return render(
                request,
                'checkout.html',
                checkout_context(
                    error='Please select a valid payment method.',
                    selected_address=selected_address
                )
            )

        try:

            with transaction.atomic():

                locked_products = []

                for product_obj in products:

                    locked_product = Product.objects.select_for_update().get(
                        id=product_obj.id
                    )

                    if (
                        not locked_product.is_active or
                        locked_product.stock < product_obj.quantity
                    ):

                        raise ValueError(
                            f"Insufficient stock for {locked_product.title}"
                        )

                    locked_products.append(
                        (locked_product, product_obj.quantity)
                    )

                order = Order.objects.create(
                    user=request.user,
                    customer_name=customer_name,
                    phone=phone,
                    address=address,
                    city=city,
                    state=state,
                    pincode=pincode,
                    total_amount=final_total,
                    payment_method=payment_method,
                    payment_status='Pending'
                )

                for locked_product, quantity in locked_products:

                    OrderItem.objects.create(
                        order=order,
                        product=locked_product,
                        price=locked_product.price,
                        quantity=quantity
                    )

                    locked_product.stock -= quantity

                    locked_product.save(
                        update_fields=['stock']
                    )

        except ValueError as e:

            return render(
                request,
                'checkout.html',
                checkout_context(
                    error=str(e),
                    selected_address=selected_address
                )
            )

        except Exception as e:

            print("ORDER CREATION ERROR:", repr(e))

            return render(
                request,
                'checkout.html',
                checkout_context(
                    error='Unable to create order. Please try again.',
                    selected_address=selected_address
                )
            )

        if not address_id and save_address:

            make_default = not saved_addresses.filter(
                is_default=True
            ).exists()

            Address.objects.create(
                user=request.user,
                full_name=customer_name,
                phone=phone,
                address=address,
                city=city,
                state=state,
                pincode=pincode,
                is_default=make_default
            )

        request.session.pop('coupon_code', None)

        if payment_method == 'COD':

            send_order_notification(
                order,
                'MyShop - Order Confirmation',
                f"""
Hello {customer_name},

Thank you for shopping with MyShop!

Your order has been successfully placed.

Order ID: #{order.id}
Total Amount: Rs. {order.total_amount}
Payment Method: Cash on Delivery
Payment Status: Pending

Delivery Address:
{address}, {city}, {state} - {pincode}

We will keep you updated about your order.

Thank you,
Team MyShop
"""
            )

            request.session['cart'] = {}
            request.session.modified = True

            return redirect(
                'order_success',
                order_id=order.id
            )

        request.session['pending_demo_order_id'] = order.id
        request.session['cart'] = {}
        request.session.modified = True

        return redirect(
            'demo_payment',
            order_id=order.id
        )

    return redirect('cart')


# ==========================================
# 9. DEMO PAYMENT WITH EMAIL NOTIFICATION
# ==========================================

@login_required(login_url='login')
def demo_payment(request, order_id):

    order = get_object_or_404(
        Order,
        id=order_id,
        user=request.user
    )

    pending_order_id = request.session.get(
        'pending_demo_order_id'
    )

    if pending_order_id != order.id:
        return redirect('product')

    if order.payment_method == 'COD':
        return redirect('order_success', order_id=order.id)

    if order.payment_status == 'Paid':
        return redirect('order_success', order_id=order.id)

    if order.status == 'Cancelled':
        return redirect('my_orders')

    if request.method == 'POST':

        payment_result = request.POST.get(
            'payment_result'
        )

        if payment_result == 'success':

            order.payment_status = 'Paid'
            order.payment_type = order.get_payment_method_display()
            order.status = 'Order Placed'

            order.save()

            send_order_notification(
                order,
                'MyShop - Order Confirmation',
                f"""
Hello {order.customer_name},

Thank you for shopping with MyShop!

Your payment was successful and your order has been confirmed.

Order ID: #{order.id}
Total Amount: Rs. {order.total_amount}
Payment Method: {order.get_payment_method_display()}
Payment Status: Paid

Delivery Address:
{order.address}, {order.city}, {order.state} - {order.pincode}

We will keep you updated about your order.

Thank you,
Team MyShop
"""
            )

            request.session.pop(
                'pending_demo_order_id',
                None
            )

            return redirect(
                'order_success',
                order_id=order.id
            )

        elif payment_result == 'failed':

            order.payment_status = 'Failed'
            order.save()

            return render(request, 'demo_payment.html', {
                'order': order,
                'error': 'Demo payment failed. You can try again.'
            })

    return render(request, 'demo_payment.html', {
        'order': order
    })


# ==========================================
# 10. ORDER SUCCESS
# ==========================================

@login_required(login_url='login')
def order_success(request, order_id):

    order = get_object_or_404(
        Order,
        id=order_id,
        user=request.user
    )

    return render(request, 'order_success.html', {
        'order': order
    })


# ==========================================
# 11. MY ORDERS
# ==========================================

@login_required(login_url='login')
def my_orders(request):

    orders = Order.objects.filter(
        user=request.user
    ).prefetch_related('items__product').order_by('-created_at')

    return render(request, 'my_orders.html', {
        'orders': orders
    })


# ==========================================
# 12. ORDER DETAIL
# ==========================================

@login_required(login_url='login')
def order_detail(request, order_id):

    order = get_object_or_404(
        Order,
        id=order_id,
        user=request.user
    )

    return render(request, 'order_detail.html', {
        'order': order
    })


# ==========================================
# 13. ORDER TRACKING
# ==========================================

@login_required(login_url='login')
def track_order(request, order_id):

    order = get_object_or_404(
        Order,
        id=order_id,
        user=request.user
    )

    return render(request, 'order_tracking.html', {
        'order': order
    })


# ==========================================
# EMAIL ORDER TRACKING
# ==========================================

def email_track_order(request, order_id, token):

    try:
        data = signing.loads(
            token,
            salt='myshop.order.tracking',
            max_age=60 * 60 * 24 * 30
        )

        if data.get('order_id') != order_id:
            return HttpResponse(
                "Invalid tracking link.",
                status=403
            )

    except signing.BadSignature:
        return HttpResponse(
            "This tracking link is invalid or expired.",
            status=403
        )

    order = get_object_or_404(
        Order,
        id=order_id
    )

    return render(request, 'order_tracking.html', {
        'order': order,
        'email_tracking': True
    })


# ==========================================
# 14. CANCEL ORDER WITH EMAIL NOTIFICATION
# ==========================================

@login_required(login_url='login')
@require_POST
def cancel_order(request, order_id):

    with transaction.atomic():

        order = get_object_or_404(
            Order.objects.select_for_update(),
            id=order_id,
            user=request.user
        )

        if order.status not in ['Order Placed', 'Processing']:
            return redirect('my_orders')

        for item in order.items.all():

            product_obj = Product.objects.select_for_update().get(
                id=item.product_id
            )

            product_obj.stock += item.quantity

            product_obj.save(
                update_fields=['stock']
            )

        order.status = 'Cancelled'

        order.save(
            update_fields=['status']
        )

    send_order_notification(
        order,
        'MyShop - Your Order Has Been Cancelled',
        f"""Hello {order.customer_name},

Your order #{order.id} has been successfully cancelled.

Order Amount: Rs. {order.total_amount}
Payment Method: {order.get_payment_method_display()}
Payment Status: {order.payment_status}

If you have any questions, please contact our support team.

Thank you,
MyShop Team"""
    )

    return redirect('my_orders')


# ==========================================
# 15. WISHLIST PAGE
# ==========================================

@login_required(login_url='login')
def wishlist(request):

    wishlist_items = Wishlist.objects.filter(
        user=request.user
    ).select_related('product')

    return render(request, 'wishlist.html', {
        'wishlist_items': wishlist_items
    })


# ==========================================
# 16. ADD / REMOVE WISHLIST
# ==========================================

@login_required(login_url='login')
@require_POST
def toggle_wishlist(request, id):

    product_obj = get_object_or_404(
        Product,
        id=id,
        is_active=True
    )

    wishlist_item = Wishlist.objects.filter(
        user=request.user,
        product=product_obj
    ).first()

    if wishlist_item:
        wishlist_item.delete()

    else:
        Wishlist.objects.create(
            user=request.user,
            product=product_obj
        )

    return redirect(
        request.META.get('HTTP_REFERER', 'wishlist')
    )


# ==========================================
# 17. ADD / UPDATE PRODUCT REVIEW
# ==========================================

@login_required(login_url='login')
@require_POST
def add_review(request, id):

    product_obj = get_object_or_404(
        Product,
        id=id,
        is_active=True
    )

    rating = request.POST.get('rating', '')
    comment = request.POST.get('comment', '').strip()

    try:
        rating = int(rating)

    except (ValueError, TypeError):
        return redirect('product_detail', id=id)

    if rating not in [1, 2, 3, 4, 5]:
        return redirect('product_detail', id=id)

    Review.objects.update_or_create(
        user=request.user,
        product=product_obj,
        defaults={
            'rating': rating,
            'comment': comment
        }
    )

    return redirect('product_detail', id=id)


# ==========================================
# 18. CONTACT US
# ==========================================

def contact(request):

    success_message = None
    error_message = None
    form_data = {}

    if request.method == 'POST':

        name = request.POST.get('name', '').strip()
        email = request.POST.get('email', '').strip()
        subject = request.POST.get('subject', '').strip()
        message = request.POST.get('message', '').strip()

        form_data = {
            'name': name,
            'email': email,
            'subject': subject,
            'message': message,
        }

        if not all([name, email, subject, message]):
            error_message = "Please fill in all fields."

        elif len(name) > 150 or len(email) > 254 or len(subject) > 200 or len(message) > 5000:
            error_message = "Please check the length of your details."

        else:
            try:
                email_body = (
                    "New Contact Message - BhuviShop\n\n"
                    f"Name: {name}\n"
                    f"Customer Email: {email}\n"
                    f"Subject: {subject}\n\n"
                    f"Message:\n{message}\n"
                )

                email_message = EmailMessage(
                    subject=f"[BhuviShop Contact] {subject}",
                    body=email_body,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    to=[settings.EMAIL_HOST_USER],
                    reply_to=[email],
                )

                email_message.send(fail_silently=False)

                print("CONTACT EMAIL SENT SUCCESSFULLY")

                success_message = (
                    "Your message has been sent successfully! "
                    "We will get back to you soon."
                )

                form_data = {}

            except Exception as e:
                print("CONTACT EMAIL ERROR:", str(e))

                error_message = (
                    "Sorry, your message could not be sent. "
                    "Please try again later."
                )

    return render(request, 'contact.html', {
        'success_message': success_message,
        'error_message': error_message,
        'form_data': form_data,
    })


# ==========================================
# 19. ABOUT US
# ==========================================

def about(request):

    return render(request, 'about.html')


# ==========================================
# 20. CREATE RETURN REQUEST
# ==========================================

@login_required(login_url='login')
@require_POST
def create_return_request(request, order_id):

    order = get_object_or_404(
        Order,
        id=order_id,
        user=request.user
    )

    if order.status != 'Delivered':
        return redirect('my_orders')

    if ReturnRequest.objects.filter(order=order).exists():
        return redirect('my_orders')

    reason = request.POST.get('reason')
    description = request.POST.get(
        'description', ''
    ).strip()

    valid_reasons = [
        choice[0]
        for choice in ReturnRequest.RETURN_REASONS
    ]

    if reason not in valid_reasons:
        return redirect('my_orders')

    ReturnRequest.objects.create(
        order=order,
        reason=reason,
        description=description
    )

    return redirect('my_orders')


# ==========================================
# 21. DOWNLOAD ORDER INVOICE PDF
# ==========================================

@login_required(login_url='login')
def download_invoice(request, order_id):

    order = get_object_or_404(
        Order,
        id=order_id,
        user=request.user
    )

    buffer = BytesIO()

    pdf = canvas.Canvas(
        buffer,
        pagesize=A4
    )

    width, height = A4

    pdf.setFont("Helvetica-Bold", 24)
    pdf.drawString(50, height - 50, "MYSHOP")

    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(50, height - 90, "ORDER INVOICE")

    pdf.line(50, height - 105, width - 50, height - 105)

    pdf.setFont("Helvetica", 10)
    pdf.drawString(50, height - 135, f"Invoice Number: INV-{order.id}")
    pdf.drawString(50, height - 155, f"Order ID: #{order.id}")
    pdf.drawString(50, height - 175, f"Order Date: {order.created_at.strftime('%d-%m-%Y')}")
    pdf.drawString(50, height - 195, f"Order Status: {order.status}")

    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(50, height - 235, "Customer Details")

    pdf.setFont("Helvetica", 10)
    pdf.drawString(50, height - 255, f"Name: {order.customer_name[:60]}")
    pdf.drawString(50, height - 275, f"Phone: {order.phone}")
    pdf.drawString(50, height - 295, f"Address: {order.address[:65]}")
    pdf.drawString(50, height - 315, f"City: {order.city}, {order.state} - {order.pincode}")

    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(50, height - 355, "Ordered Products")

    y = height - 385

    def draw_table_header(header_y):

        pdf.setFont("Helvetica-Bold", 10)

        pdf.drawString(50, header_y, "Product")
        pdf.drawString(300, header_y, "Qty")
        pdf.drawString(355, header_y, "Price")
        pdf.drawString(450, header_y, "Total")

        pdf.line(
            50,
            header_y - 8,
            width - 50,
            header_y - 8
        )

    draw_table_header(y)

    y -= 30
    pdf.setFont("Helvetica", 9)

    for item in order.items.select_related('product').all():

        if y < 100:

            pdf.showPage()
            y = height - 60

            draw_table_header(y)

            y -= 30
            pdf.setFont("Helvetica", 9)

        product_name = item.product.title[:35]

        pdf.drawString(50, y, product_name)
        pdf.drawString(300, y, str(item.quantity))
        pdf.drawString(355, y, f"Rs. {item.price}")
        pdf.drawString(450, y, f"Rs. {item.line_total}")

        y -= 25

    if y < 130:
        pdf.showPage()
        y = height - 60

    y -= 10

    pdf.line(50, y, width - 50, y)

    y -= 30

    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(50, y, f"Total Amount: Rs. {order.total_amount}")

    y -= 25
    pdf.setFont("Helvetica", 10)

    pdf.drawString(
        50,
        y,
        f"Payment Method: {order.get_payment_method_display()}"
    )

    y -= 20

    pdf.drawString(
        50,
        y,
        f"Payment Status: {order.payment_status}"
    )

    pdf.setFont("Helvetica-Bold", 11)

    pdf.drawCentredString(
        width / 2,
        40,
        "Thank you for shopping with MyShop!"
    )

    pdf.save()
    buffer.seek(0)

    response = HttpResponse(
        buffer.getvalue(),
        content_type='application/pdf'
    )

    response['Content-Disposition'] = (
        f'attachment; filename="MyShop_Invoice_{order.id}.pdf"'
    )

    return response
