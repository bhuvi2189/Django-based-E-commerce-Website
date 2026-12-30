
from io import BytesIO
from html import escape

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.core import signing
from django.urls import reverse

from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4


def generate_order_invoice(order):

    buffer = BytesIO()

    pdf = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    y = height - 50

    pdf.setFont("Helvetica-Bold", 24)
    pdf.drawString(50, y, "MYSHOP")

    y -= 35

    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(50, y, "ORDER INVOICE")

    y -= 35

    pdf.setFont("Helvetica", 10)

    details = [
        f"Invoice Number: INV-{order.id}",
        f"Order ID: #{order.id}",
        f"Customer: {order.customer_name}",
        f"Phone: {order.phone}",
        f"Address: {order.address}",
        f"City: {order.city}, {order.state} - {order.pincode}",
        f"Order Status: {order.status}",
        f"Payment Method: {order.get_payment_method_display()}",
        f"Payment Status: {order.payment_status}",
    ]

    for detail in details:
        pdf.drawString(50, y, detail[:100])
        y -= 20

    y -= 15

    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(50, y, "Product")
    pdf.drawString(300, y, "Qty")
    pdf.drawString(360, y, "Price")
    pdf.drawString(450, y, "Total")

    y -= 20

    pdf.setFont("Helvetica", 9)

    for item in order.items.select_related('product').all():

        if y < 80:
            pdf.showPage()
            y = height - 60
            pdf.setFont("Helvetica", 9)

        pdf.drawString(50, y, item.product.title[:38])
        pdf.drawString(300, y, str(item.quantity))
        pdf.drawString(360, y, str(item.price))
        pdf.drawString(450, y, str(item.line_total))

        y -= 20

    y -= 15

    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawString(50, y, f"Total Amount: Rs. {order.total_amount}")

    pdf.save()

    buffer.seek(0)

    return buffer.getvalue()


def send_order_email(order, subject, message):

    if not order.user or not order.user.email:
        return False

    site_url = getattr(
        settings,
        'MYSHOP_SITE_URL',
        'http://127.0.0.1:8000'
    ).rstrip('/')

    try:
        token = signing.dumps(
            {'order_id': order.id},
            salt='myshop.order.tracking'
        )

        tracking_path = reverse(
            'email_track_order',
            args=[order.id, token]
        )

        tracking_url = f"{site_url}{tracking_path}"

        print("TRACKING URL GENERATED:", tracking_url)

    except Exception as e:
        print("TRACKING URL ERROR:", repr(e))
        tracking_url = site_url

    safe_message = escape(message).replace('\n', '<br>')

    html_message = f"""
    <html>
    <body style="margin:0; padding:25px; background:#f4f6f9;
                 font-family:Arial,sans-serif;">

        <div style="max-width:600px; margin:auto; background:white;
                    padding:30px; border-radius:10px;">

            <h1 style="color:#2563eb; margin-top:0;">MYSHOP</h1>

            <h2 style="color:#222;">{escape(subject)}</h2>

            <div style="font-size:15px; line-height:1.8; color:#444;">
                {safe_message}
            </div>

            <div style="margin-top:25px;">
                <a href="{escape(tracking_url, quote=True)}"
                   style="background:#2563eb; color:white;
                          padding:12px 22px; text-decoration:none;
                          border-radius:6px; display:inline-block;">
                    Track Your Order
                </a>
            </div>

            <hr style="margin-top:30px; border:0;
                       border-top:1px solid #eee;">

            <p style="color:#888; font-size:12px;">
                Thank you for shopping with MyShop.
            </p>

        </div>
    </body>
    </html>
    """

    email = EmailMultiAlternatives(
        subject=subject,
        body=f"{message}\n\nTrack your order: {tracking_url}",
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[order.user.email]
    )

    email.attach_alternative(
        html_message,
        "text/html"
    )

    try:
        invoice_pdf = generate_order_invoice(order)

        email.attach(
            f"MyShop_Invoice_{order.id}.pdf",
            invoice_pdf,
            'application/pdf'
        )

    except Exception as e:
        print("INVOICE ATTACHMENT ERROR:", repr(e))

    email.send(fail_silently=False)

    return True
