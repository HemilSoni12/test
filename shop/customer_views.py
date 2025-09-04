from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.db.models import Q
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from .models import Product, Category, Customer, Order, OrderItem
import json

def customer_store(request):
    """Customer store homepage with featured products"""
    products = Product.objects.filter(is_active=True, stock_quantity__gt=0)[:8]
    categories = Category.objects.all()
    
    # Get cart count from session
    cart = request.session.get('cart', {})
    cart_count = sum(item['quantity'] for item in cart.values())
    
    context = {
        'products': products,
        'categories': categories,
        'cart_count': cart_count,
    }
    return render(request, 'customer/store.html', context)

def product_catalog(request):
    """Product catalog with search and filtering"""
    products = Product.objects.filter(is_active=True, stock_quantity__gt=0)
    categories = Category.objects.all()
    
    # Search functionality
    search_query = request.GET.get('search')
    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query)
        )
    
    # Category filter
    category_id = request.GET.get('category')
    if category_id:
        products = products.filter(category_id=category_id)
    
    # Sorting
    sort_by = request.GET.get('sort', 'name')
    if sort_by == 'price_low':
        products = products.order_by('price')
    elif sort_by == 'price_high':
        products = products.order_by('-price')
    elif sort_by == 'newest':
        products = products.order_by('-created_at')
    else:
        products = products.order_by('name')
    
    # Pagination
    paginator = Paginator(products, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Get cart count from session
    cart = request.session.get('cart', {})
    cart_count = sum(item['quantity'] for item in cart.values())
    
    context = {
        'page_obj': page_obj,
        'categories': categories,
        'search_query': search_query,
        'selected_category': category_id,
        'sort_by': sort_by,
        'cart_count': cart_count,
    }
    return render(request, 'customer/catalog.html', context)


def product_detail_customer(request, pk):
    """Customer product detail view"""
    product = get_object_or_404(Product, pk=pk, is_active=True)
    related_products = Product.objects.filter(
        category=product.category, 
        is_active=True, 
        stock_quantity__gt=0
    ).exclude(pk=pk)[:4]
    
    # Get cart count from session
    cart = request.session.get('cart', {})
    cart_count = sum(item['quantity'] for item in cart.values())
    
    context = {
        'product': product,
        'related_products': related_products,
        'cart_count': cart_count,
    }
    return render(request, 'customer/product_detail.html', context)

@csrf_exempt
@login_required
def add_to_cart(request):
    """Add product to cart (stored in session)"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            product_id = data.get('product_id')
            quantity = int(data.get('quantity', 1))
            
            product = Product.objects.get(id=product_id, is_active=True)
            
            if product.stock_quantity < quantity:
                return JsonResponse({
                    'success': False, 
                    'message': 'Not enough stock available'
                })
            
            # Get or create cart in session
            cart = request.session.get('cart', {})
            
            if str(product_id) in cart:
                cart[str(product_id)]['quantity'] += quantity
            else:
                cart[str(product_id)] = {
                    'name': product.name,
                    'price': float(product.price),
                    'quantity': quantity,
                    'image': product.image.url if product.image else None
                }
            
            # Check total quantity doesn't exceed stock
            if cart[str(product_id)]['quantity'] > product.stock_quantity:
                cart[str(product_id)]['quantity'] = product.stock_quantity
                message = f'Added to cart. Maximum available quantity is {product.stock_quantity}'
            else:
                message = f'{product.name} added to cart'
            
            request.session['cart'] = cart
            cart_count = sum(item['quantity'] for item in cart.values())
            
            return JsonResponse({
                'success': True,
                'message': message,
                'cart_count': cart_count
            })
            
        except Product.DoesNotExist:
            return JsonResponse({
                'success': False,
                'message': 'Product not found'
            })
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': str(e)
            })
    
    return JsonResponse({'success': False, 'message': 'Invalid request'})

@login_required
def view_cart(request):
    """View shopping cart"""
    cart = request.session.get('cart', {})
    cart_items = []
    total = 0
    
    for product_id, item in cart.items():
        subtotal = item['price'] * item['quantity']
        cart_items.append({
            'product_id': product_id,
            'name': item['name'],
            'price': item['price'],
            'quantity': item['quantity'],
            'subtotal': subtotal,
            'image': item.get('image')
        })
        total += subtotal
    
    context = {
        'cart_items': cart_items,
        'total': total,
        'cart_count': len(cart_items)
    }
    return render(request, 'customer/cart.html', context)

@csrf_exempt
@login_required
def update_cart(request):
    """Update cart item quantity"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            product_id = data.get('product_id')
            quantity = int(data.get('quantity', 0))
            
            cart = request.session.get('cart', {})
            
            if quantity <= 0:
                # Remove item from cart
                if str(product_id) in cart:
                    del cart[str(product_id)]
                    message = 'Item removed from cart'
            else:
                # Update quantity
                product = Product.objects.get(id=product_id)
                if quantity > product.stock_quantity:
                    quantity = product.stock_quantity
                    message = f'Quantity updated to maximum available ({quantity})'
                else:
                    message = 'Cart updated'
                
                if str(product_id) in cart:
                    cart[str(product_id)]['quantity'] = quantity
            
            request.session['cart'] = cart
            cart_count = sum(item['quantity'] for item in cart.values())
            total = sum(item['price'] * item['quantity'] for item in cart.values())
            
            return JsonResponse({
                'success': True,
                'message': message,
                'cart_count': cart_count,
                'total': total
            })
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': str(e)
            })
    
    return JsonResponse({'success': False, 'message': 'Invalid request'})

@login_required
def checkout(request):
    """Checkout page"""
    cart = request.session.get('cart', {})
    
    if not cart:
        messages.error(request, 'Your cart is empty!')
        return redirect('customer_store')
    
    cart_items = []
    total = 0
    
    for product_id, item in cart.items():
        subtotal = item['price'] * item['quantity']
        cart_items.append({
            'product_id': product_id,
            'name': item['name'],
            'price': item['price'],
            'quantity': item['quantity'],
            'subtotal': subtotal
        })
        total += subtotal
    
    if request.method == 'POST':
        # Process order
        name = request.POST.get('name')
        email = request.POST.get('email')
        phone = request.POST.get('phone')
        address = request.POST.get('address')
        
        if all([name, email, phone, address]):
            try:
                # Create or get customer
                customer, created = Customer.objects.get_or_create(
                    email=email,
                    defaults={
                        'name': name,
                        'phone': phone,
                        'address': address
                    }
                )
                
                # Create order
                order = Order.objects.create(
                    customer=customer,
                    total_amount=total,
                    status='pending',
                    notes=f'Online order from {name}'
                )
                
                # Create order items and update stock
                for item in cart_items:
                    product = Product.objects.get(id=item['product_id'])
                    
                    # Check stock availability
                    if product.stock_quantity >= item['quantity']:
                        OrderItem.objects.create(
                            order=order,
                            product=product,
                            quantity=item['quantity'],
                            price=item['price']
                        )
                        
                        # Update stock
                        product.stock_quantity -= item['quantity']
                        product.save()
                    else:
                        # Handle insufficient stock
                        order.delete()
                        messages.error(request, f'Insufficient stock for {product.name}')
                        return redirect('view_cart')
                
                # Clear cart
                request.session['cart'] = {}
                
                messages.success(request, f'Order #{order.id:05d} placed successfully! We will contact you soon.')
                return redirect('order_success', order_id=order.id)
                
            except Exception as e:
                messages.error(request, f'Error processing order: {str(e)}')
        else:
            messages.error(request, 'Please fill in all required fields')
    
    context = {
        'cart_items': cart_items,
        'total': total,
        'cart_count': len(cart_items)
    }
    return render(request, 'customer/checkout.html', context)

@login_required
def order_success(request, order_id):
    """Order success page"""
    order = get_object_or_404(Order, id=order_id)
    
    context = {
        'order': order,
        'cart_count': 0
    }
    return render(request, 'customer/order_success.html', context)

@csrf_exempt
def customer_register(request):
    """Customer registration"""
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')
        name = request.POST.get('name')
        phone = request.POST.get('phone')
        address = request.POST.get('address')
        
        if password != confirm_password:
            messages.error(request, 'Passwords do not match')
        elif User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists')
        elif User.objects.filter(email=email).exists():
            messages.error(request, 'Email already registered')
        else:
            try:
                # Create user
                user = User.objects.create_user(
                    username=username,
                    email=email,
                    password=password,
                    first_name=name
                )
                
                # Create customer profile
                Customer.objects.create(
                    name=name,
                    email=email,
                    phone=phone,
                    address=address
                )
                
                messages.success(request, 'Registration successful! You can now login.')
                return redirect('customer_login')
                
            except Exception as e:
                messages.error(request, f'Registration failed: {str(e)}')
    
    return render(request, 'customer/register.html')

def customer_login(request):
    """Customer login"""
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            messages.success(request, f'Welcome back, {user.first_name}!')
            return redirect('customer_store')
        else:
            messages.error(request, 'Invalid username or password')
    
    return render(request, 'customer/login.html')

@login_required
def customer_logout(request):
    """Customer logout"""
    logout(request)
    messages.success(request, 'You have been logged out successfully')
    return redirect('customer_store')

@login_required
def customer_profile(request):
    """Customer profile and order history"""
    try:
        customer = Customer.objects.get(email=request.user.email)
        orders = Order.objects.filter(customer=customer).order_by('-order_date')
    except Customer.DoesNotExist:
        customer = None
        orders = []
    
    # Handle profile update
    if request.method == 'POST' and 'update_profile' in request.POST:
        name = request.POST.get('name')
        email = request.POST.get('email')
        phone = request.POST.get('phone')
        address = request.POST.get('address')
        
        if all([name, email, phone, address]):
            try:
                # Update user
                request.user.first_name = name
                request.user.email = email
                request.user.save()
                
                # Update or create customer
                if customer:
                    customer.name = name
                    customer.email = email
                    customer.phone = phone
                    customer.address = address
                    customer.save()
                else:
                    customer = Customer.objects.create(
                        name=name,
                        email=email,
                        phone=phone,
                        address=address
                    )
                
                messages.success(request, 'Profile updated successfully!')
                return redirect('customer_profile')
                
            except Exception as e:
                messages.error(request, f'Error updating profile: {str(e)}')
        else:
            messages.error(request, 'All fields are required!')
    
    context = {
        'customer': customer,
        'orders': orders,
        'cart_count': sum(item['quantity'] for item in request.session.get('cart', {}).values())
    }
    return render(request, 'customer/profile.html', context)
