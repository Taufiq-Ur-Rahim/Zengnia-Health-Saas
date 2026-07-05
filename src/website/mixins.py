from django.http import JsonResponse
from django.contrib import messages
from django.shortcuts import get_object_or_404
from django.views import View
from src.core.mixins import CustomListViewMixin, CustomDeleteViewMixin, AjaxCRUDView
from src.services.telepharmacy.models import Cart, Product
from src.services.users.models import User


class CartContextMixin:
    """Mixin to add cart context to views"""
    
    def get_cart_items(self, user):
        if user.is_authenticated:
            return Cart.objects.filter(user=user).select_related('product')
        return Cart.objects.none()
    
    def get_cart_total(self, user):
        cart_items = self.get_cart_items(user)
        total = sum(item.product.selling_price * item.quantity for item in cart_items)
        return total
    
    def get_cart_count(self, user):
        if user.is_authenticated:
            return Cart.objects.filter(user=user).count()
        return 0
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        
        context['cart_items'] = self.get_cart_items(user)
        context['cart_total'] = self.get_cart_total(user)
        context['cart_count'] = self.get_cart_count(user)
        
        return context


class CartActionMixin:
    
    def add_to_cart(self, user, product_id, quantity=1):
        try:
            product = get_object_or_404(Product, id=product_id, is_active=True)
            
            if product.quantity < quantity:
                return {
                    'success': False,
                    'message': f'Only {product.quantity} items available in stock'
                }
            
            cart_item, created = Cart.objects.get_or_create(
                user=user,
                product=product,
                defaults={'quantity': quantity}
            )
            
            if not created:
                # Update quantity if item already exists
                new_quantity = cart_item.quantity + quantity
                if product.quantity < new_quantity:
                    return {
                        'success': False,
                        'message': f'Cannot add more items. Only {product.quantity} available'
                    }
                cart_item.quantity = new_quantity
                cart_item.save()
                message = f'Updated {product.name} quantity in cart'
            else:
                message = f'Added {product.name} to cart'
            
            return {
                'success': True,
                'message': message,
                'cart_count': self.get_cart_count(user)
            }
            
        except Product.DoesNotExist:
            return {
                'success': False,
                'message': 'Product not found'
            }
    
    def update_cart_item(self, user, cart_item_id, quantity):
        """Update cart item quantity"""
        try:
            cart_item = get_object_or_404(Cart, id=cart_item_id, user=user)
            
            if quantity <= 0:
                cart_item.delete()
                return {
                    'success': True,
                    'message': 'Item removed from cart',
                    'cart_count': self.get_cart_count(user)
                }
            
            if cart_item.product.quantity < quantity:
                return {
                    'success': False,
                    'message': f'Only {cart_item.product.quantity} items available'
                }
            
            cart_item.quantity = quantity
            cart_item.save()
            
            return {
                'success': True,
                'message': 'Cart updated successfully',
                'cart_count': self.get_cart_count(user)
            }
            
        except Cart.DoesNotExist:
            return {
                'success': False,
                'message': 'Cart item not found'
            }
    
    def remove_from_cart(self, user, cart_item_id):
        """Remove item from cart"""
        try:
            cart_item = get_object_or_404(Cart, id=cart_item_id, user=user)
            cart_item.delete()
            
            return {
                'success': True,
                'message': 'Item removed from cart',
                'cart_count': self.get_cart_count(user)
            }
            
        except Cart.DoesNotExist:
            return {
                'success': False,
                'message': 'Cart item not found'
            }
    
    def get_cart_count(self, user):
        """Get cart items count"""
        if user.is_authenticated:
            return Cart.objects.filter(user=user).count()
        return 0


class AjaxResponseMixin:
    """Mixin for AJAX responses"""
    
    def ajax_response(self, success=True, message='', data=None):
        """Return standardized AJAX response"""
        response_data = {
            'success': success,
            'message': message
        }
        
        if data:
            response_data.update(data)
        
        return JsonResponse(response_data)


class WebsiteListViewMixin(CustomListViewMixin):
    permission_prefix = 'website'


class WebsiteDeleteViewMixin(CustomDeleteViewMixin):
    permission_prefix = 'website'