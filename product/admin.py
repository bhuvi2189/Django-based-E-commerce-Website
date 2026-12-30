
from django.contrib import admin

from .models import (
    Category,
    Product,
    Order,
    OrderItem,
    Wishlist,
    Coupon,
    Review,
    Address,
    ReturnRequest,
)

from .email_utils import send_order_email


def send_status_email(order, subject, message):
    try:
        sent = send_order_email(order, subject, message)

        if sent:
            print(f"STATUS EMAIL SENT: Order #{order.id}")
        else:
            print(f"STATUS EMAIL SKIPPED: Order #{order.id} has no registered email.")

    except Exception as e:
        print(f"STATUS EMAIL ERROR for Order #{order.id}: {repr(e)}")


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'slug')
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ('name',)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'title',
        'category',
        'price',
        'stock',
        'is_active',
    )
    list_filter = ('category', 'is_active')
    search_fields = ('title', 'description')
    list_editable = ('price', 'stock', 'is_active')


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'customer_name',
        'user',
        'total_amount',
        'payment_method',
        'payment_status',
        'status',
        'created_at',
    )

    list_filter = ('status', 'payment_status', 'payment_method')
    search_fields = ('customer_name', 'phone', 'user__username')
    inlines = [OrderItemInline]

    def save_model(self, request, obj, form, change):
        old_status = None

        if change:
            old_order = Order.objects.get(pk=obj.pk)
            old_status = old_order.status

        super().save_model(request, obj, form, change)

        if old_status == obj.status:
            return

        email_details = {
            'Shipped': (
                'MyShop - Your Order Has Been Shipped',
                f"""Hello {obj.customer_name},

Good news! Your order #{obj.id} has been shipped.

Your order is on its way.

Thank you for shopping with MyShop!"""
            ),

            'Out for Delivery': (
                'MyShop - Your Order Is Out for Delivery',
                f"""Hello {obj.customer_name},

Your order #{obj.id} is out for delivery.

Please keep your phone available so the delivery partner can contact you.

Thank you for shopping with MyShop!"""
            ),

            'Delivered': (
                'MyShop - Your Order Has Been Delivered',
                f"""Hello {obj.customer_name},

Your order #{obj.id} has been successfully delivered.

We hope you enjoy your purchase.

Thank you for shopping with MyShop!"""
            ),

            'Cancelled': (
                'MyShop - Your Order Has Been Cancelled',
                f"""Hello {obj.customer_name},

Your order #{obj.id} has been cancelled.

If you have any questions, please contact our support team.

Thank you,
MyShop Team"""
            ),
        }

        if obj.status in email_details:
            subject, message = email_details[obj.status]
            send_status_email(obj, subject, message)


@admin.register(Wishlist)
class WishlistAdmin(admin.ModelAdmin):
    list_display = ('user', 'product', 'created_at')
    search_fields = ('user__username', 'product__title')


@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = (
        'code',
        'discount_percentage',
        'minimum_order_amount',
        'active',
        'valid_until',
    )
    list_filter = ('active',)
    search_fields = ('code',)


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('product', 'user', 'rating', 'created_at')
    list_filter = ('rating',)
    search_fields = ('product__title', 'user__username')


@admin.register(Address)
class AddressAdmin(admin.ModelAdmin):
    list_display = (
        'user',
        'full_name',
        'phone',
        'city',
        'state',
        'pincode',
        'is_default',
    )
    search_fields = ('user__username', 'full_name', 'phone')


@admin.register(ReturnRequest)
class ReturnRequestAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'order',
        'reason',
        'status',
        'refund_status',
        'created_at',
        'updated_at',
    )

    list_filter = (
        'status',
        'refund_status',
        'reason',
        'created_at',
    )

    search_fields = (
        'order__id',
        'order__customer_name',
        'order__phone',
    )

    readonly_fields = (
        'created_at',
        'updated_at',
    )

    fieldsets = (
        ('Order Information', {
            'fields': (
                'order',
                'reason',
                'description',
            )
        }),

        ('Return Status', {
            'fields': (
                'status',
                'rejection_reason',
            )
        }),

        ('Refund Information', {
            'fields': (
                'refund_status',
            )
        }),

        ('Date Information', {
            'fields': (
                'created_at',
                'updated_at',
            )
        }),
    )

    ordering = ('-created_at',)

    def save_model(self, request, obj, form, change):
        old_status = None
        old_refund_status = None

        if change:
            old_request = ReturnRequest.objects.get(pk=obj.pk)
            old_status = old_request.status
            old_refund_status = old_request.refund_status

        super().save_model(request, obj, form, change)

        order = obj.order

        # Return Approved / Rejected emails
        if old_status != obj.status:

            if obj.status == 'Approved':
                subject = 'MyShop - Return Request Approved'
                message = f"""Hello {order.customer_name},

Your return request for Order #{order.id} has been approved.

Our team will process your refund according to the refund policy.

Thank you,
MyShop Team"""

                send_status_email(order, subject, message)

            elif obj.status == 'Rejected':
                subject = 'MyShop - Return Request Rejected'
                message = f"""Hello {order.customer_name},

Your return request for Order #{order.id} has been rejected.

Reason: {obj.rejection_reason or 'No specific reason provided.'}

For further assistance, please contact our support team.

Thank you,
MyShop Team"""

                send_status_email(order, subject, message)

        # Refund Processed email
        if old_refund_status != obj.refund_status:
            if obj.refund_status == 'Refunded':

                subject = 'MyShop - Your Refund Has Been Processed'

                message = f"""Hello {order.customer_name},

Good news! Your refund for Order #{order.id} has been processed.

Refund Amount: Rs. {order.total_amount}

Please check your original payment method or contact your bank for the credit.

Thank you for shopping with MyShop.

MyShop Team"""

                send_status_email(order, subject, message)
