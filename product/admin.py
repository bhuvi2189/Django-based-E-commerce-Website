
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

        if old_status != obj.status:

            email_details = {
                'Shipped': (
                    'MyShop - Your Order Has Been Shipped',
                    f"""Hello {obj.customer_name},

Good news! Your order #{obj.id} has been shipped.

Your order is on its way.

Thank you for shopping with MyShop!
"""
                ),

                'Delivered': (
                    'MyShop - Your Order Has Been Delivered',
                    f"""Hello {obj.customer_name},

Your order #{obj.id} has been successfully delivered.

Thank you for shopping with MyShop!
"""
                ),
            }

            if obj.status in email_details:
                subject, message = email_details[obj.status]

                try:
                    sent = send_order_email(obj, subject, message)

                    if not sent:
                        print(f"ORDER EMAIL SKIPPED: Order #{obj.id} has no registered email.")

                except Exception as e:
                    print(f"ORDER STATUS EMAIL ERROR: {e}")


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


# ==========================================
# RETURN REQUEST ADMIN
# ==========================================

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

    # Refund status list page se edit kar sakte ho
    list_editable = ('refund_status',)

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

        if change:
            old_request = ReturnRequest.objects.get(pk=obj.pk)
            old_status = old_request.status

        super().save_model(request, obj, form, change)

        if old_status != obj.status:

            order = obj.order

            if obj.status == 'Approved':

                subject = 'MyShop - Return Request Approved'

                message = f"""Hello {order.customer_name},

Your return request for Order #{order.id} has been approved.

Our team will process your refund according to the refund policy.

Thank you,
MyShop Team
"""

            elif obj.status == 'Rejected':

                subject = 'MyShop - Return Request Rejected'

                message = f"""Hello {order.customer_name},

Your return request for Order #{order.id} has been rejected.

Reason: {obj.rejection_reason or 'No specific reason provided.'}

For further assistance, please contact our support team.

Thank you,
MyShop Team
"""

            else:
                return

            try:
                sent = send_order_email(order, subject, message)

                if not sent:
                    print(f"RETURN EMAIL SKIPPED: Order #{order.id} has no registered email.")

            except Exception as e:
                print(f"RETURN STATUS EMAIL ERROR: {e}")
