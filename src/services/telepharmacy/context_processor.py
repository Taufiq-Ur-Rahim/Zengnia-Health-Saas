from django.db.models import Sum, F
from django.contrib.auth.models import AnonymousUser

def cart_context(request):
    """
    Context processor to provide cart data to all templates
    """
    context = {
        'header_cart_items': [],
        'header_cart_item': 0,
        'header_cart_subtotal': 0,
        'header_cart_shipping': 25.00,  # Fixed shipping cost
        'header_cart_tax': 0.00,       # Fixed tax
        'header_cart_total': 0.00,
    }
    
    if request.user.is_authenticated:
        try:
            from .models import Cart
            
            cart_items = Cart.objects.filter(
                user=request.user
            ).select_related('product')

            if cart_items.exists():
                subtotal = sum(float(item.product.selling_price) * item.quantity for item in cart_items)
                context['header_cart_tax'] = subtotal * 0.1 
                total = subtotal + context['header_cart_shipping'] + context['header_cart_tax']
                
                context.update({
                    'header_cart_items': cart_items[:3],
                    'header_cart_item': cart_items.count(),
                    'header_cart_subtotal': subtotal,
                    'header_cart_total': total,
                })
                
        except Exception as e:
            pass
    
    return context