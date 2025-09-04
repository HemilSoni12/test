from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.db.models import Q, Sum, Count, F
from django.core.paginator import Paginator
from django.http import JsonResponse
from .models import Product, Category, Customer, Order, OrderItem, Supplier
from .forms import ProductForm, CustomerForm, OrderForm

def dashboard(request):
    total_products = Product.objects.count()
    total_customers = Customer.objects.count()
    total_orders = Order.objects.count()
    low_stock_products = Product.objects.filter(stock_quantity__lte=F('min_stock_level')).count()
    recent_orders = Order.objects.select_related('customer').order_by('-order_date')[:5]
    top_products = Product.objects.annotate(
        total_sold=Sum('orderitem__quantity')
    ).order_by('-total_sold')[:5]

    context = {
        'total_products': total_products,
        'total_customers': total_customers,
        'total_orders': total_orders,
        'low_stock_products': low_stock_products,
        'recent_orders': recent_orders,
        'top_products': top_products,
    }
    return render(request, 'shop/dashboard.html', context)


def live_orders(request):
    # Fetch orders with status 'pending' or 'processing'
    ongoing_orders = Order.objects.select_related('customer').prefetch_related('items__product').filter(
        status__in=['pending', 'processing']  # Adjust based on your model's choices
    ).order_by('-order_date')

    context = {
        'ongoing_orders': ongoing_orders,
    }
    return render(request, 'shop/live_orders.html', context)

def product_list(request):
    products = Product.objects.select_related('category', 'supplier').filter(is_active=True)

    # Search functionality
    search_query = request.GET.get('search')
    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(sku__icontains=search_query)
        )

    # Category filter
    category_id = request.GET.get('category')
    if category_id:
        products = products.filter(category_id=category_id)

    # Pagination
    paginator = Paginator(products, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    categories = Category.objects.all()

    context = {
        'page_obj': page_obj,
        'categories': categories,
        'search_query': search_query,
        'selected_category': category_id,
    }
    return render(request, 'shop/product_list.html', context)

def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk)

    # Handle POST requests for editing product or adjusting stock
    if request.method == 'POST':
        if 'edit_product' in request.POST:
            # Handle product editing
            product.name = request.POST.get('name', product.name)
            product.sku = request.POST.get('sku', product.sku)
            product.description = request.POST.get('description', product.description)
            product.price = request.POST.get('price', product.price)
            product.cost_price = request.POST.get('cost_price', product.cost_price)
            product.min_stock_level = request.POST.get('min_stock_level', product.min_stock_level)
            product.is_active = 'is_active' in request.POST
            
            try:
                product.save()
                messages.success(request, f'Product "{product.name}" updated successfully!')
            except Exception as e:
                messages.error(request, f'Error updating product: {str(e)}')
            
            return redirect('product_detail', pk=pk)
        
        elif 'adjust_stock' in request.POST:
            # Handle stock adjustment
            adjustment_type = request.POST.get('adjustment_type')
            quantity = request.POST.get('quantity')
            reason = request.POST.get('reason', '')
            
            if adjustment_type and quantity:
                try:
                    quantity = int(quantity)
                    old_stock = product.stock_quantity
                    
                    if adjustment_type == 'add':
                        product.stock_quantity += quantity
                        action = f'Added {quantity} units'
                    elif adjustment_type == 'remove':
                        product.stock_quantity = max(0, product.stock_quantity - quantity)
                        action = f'Removed {quantity} units'
                    elif adjustment_type == 'set':
                        product.stock_quantity = quantity
                        action = f'Set stock to {quantity} units'
                    
                    product.save()
                    
                    messages.success(request, f'Stock adjusted successfully! {action}. Previous: {old_stock}, Current: {product.stock_quantity}')
                    
                except ValueError:
                    messages.error(request, 'Invalid quantity provided!')
                except Exception as e:
                    messages.error(request, f'Error adjusting stock: {str(e)}')
            else:
                messages.error(request, 'Adjustment type and quantity are required!')
            
            return redirect('product_detail', pk=pk)

    return render(request, 'shop/product_detail.html', {'product': product})

def add_product(request):
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            product = form.save()
            messages.success(request, f'Product "{product.name}" added successfully!')
            
            # Check if user wants to add another product
            if request.POST.get('save_and_add_another'):
                return redirect('add_product')
            else:
                return redirect('product_list')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = ProductForm()

    # Get categories and suppliers for the dropdowns
    categories = Category.objects.all()
    suppliers = Supplier.objects.all()
    total_products = Product.objects.count()

    context = {
        'form': form,
        'categories': categories,
        'suppliers': suppliers,
        'total_products': total_products,
    }
    return render(request, 'shop/add_product.html', context)

def customer_list(request):
    customers = Customer.objects.all()

    # Handle POST requests
    if request.method == 'POST':
        if 'add_customer' in request.POST:
            # Add new customer
            name = request.POST.get('name')
            email = request.POST.get('email')
            phone = request.POST.get('phone')
            address = request.POST.get('address')
            
            if name and email and phone and address:
                try:
                    Customer.objects.create(
                        name=name,
                        email=email,
                        phone=phone,
                        address=address
                    )
                    messages.success(request, f'Customer "{name}" added successfully!')
                except Exception as e:
                    messages.error(request, f'Error adding customer: {str(e)}')
            else:
                messages.error(request, 'All fields are required!')
            
            return redirect('customer_list')
        
        elif 'edit_customer' in request.POST:
            # Edit existing customer
            customer_id = request.POST.get('customer_id')
            name = request.POST.get('name')
            email = request.POST.get('email')
            phone = request.POST.get('phone')
            address = request.POST.get('address')
            
            if customer_id and name and email and phone and address:
                try:
                    customer = Customer.objects.get(id=customer_id)
                    customer.name = name
                    customer.email = email
                    customer.phone = phone
                    customer.address = address
                    customer.save()
                    messages.success(request, f'Customer "{name}" updated successfully!')
                except Customer.DoesNotExist:
                    messages.error(request, 'Customer not found!')
                except Exception as e:
                    messages.error(request, f'Error updating customer: {str(e)}')
            else:
                messages.error(request, 'All fields are required!')
            
            return redirect('customer_list')
        
        elif 'delete_customer' in request.POST:
            # Delete customer
            customer_id = request.POST.get('delete_customer')
            
            if customer_id:
                try:
                    customer = Customer.objects.get(id=customer_id)
                    customer_name = customer.name
                    
                    # Check if customer has orders
                    if customer.order_set.exists():
                        messages.warning(request, f'Cannot delete customer "{customer_name}" because they have existing orders!')
                    else:
                        customer.delete()
                        messages.success(request, f'Customer "{customer_name}" deleted successfully!')
                except Customer.DoesNotExist:
                    messages.error(request, 'Customer not found!')
                except Exception as e:
                    messages.error(request, f'Error deleting customer: {str(e)}')
            
            return redirect('customer_list')

    # Search functionality
    search_query = request.GET.get('search')
    if search_query:
        customers = customers.filter(
            Q(name__icontains=search_query) |
            Q(email__icontains=search_query) |
            Q(phone__icontains=search_query)
        )

    # Pagination
    paginator = Paginator(customers, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'shop/customer_list.html', {
        'page_obj': page_obj,
        'search_query': search_query,
    })

def order_list(request):
    orders = Order.objects.select_related('customer').prefetch_related('items__product').order_by('-order_date')
    
    # Get all customers for the dropdown
    customers = Customer.objects.all().order_by('name')

    # Handle POST requests
    if request.method == 'POST':
        if 'customer' in request.POST:
            # Add new order
            customer_id = request.POST.get('customer')
            status = request.POST.get('status', 'pending')
            notes = request.POST.get('notes', '')
            
            if customer_id:
                try:
                    customer = Customer.objects.get(id=customer_id)
                    order = Order.objects.create(
                        customer=customer,
                        status=status,
                        notes=notes,
                        total_amount=0  # Will be calculated when items are added
                    )
                    messages.success(request, f'Order #{order.id:05d} created successfully for {customer.name}!')
                    return redirect('order_list')
                except Customer.DoesNotExist:
                    messages.error(request, 'Selected customer does not exist!')
            else:
                messages.error(request, 'Customer selection is required!')
        
        elif 'delete_order' in request.POST:
            # Delete order
            order_id = request.POST.get('delete_order')
            
            if order_id:
                try:
                    order = Order.objects.get(id=order_id)
                    order_number = f"#{order.id:05d}"
                    customer_name = order.customer.name
                    order.delete()
                    messages.success(request, f'Order {order_number} for {customer_name} deleted successfully!')
                except Order.DoesNotExist:
                    messages.error(request, 'Order not found!')
                except Exception as e:
                    messages.error(request, f'Error deleting order: {str(e)}')
            
            return redirect('order_list')
        
        elif 'update_status_order_id' in request.POST:
            order_id = request.POST.get('update_status_order_id')
            new_status = request.POST.get('new_status')
            
            if order_id and new_status:
                try:
                    order = Order.objects.get(id=order_id)
                    if new_status in dict(Order.STATUS_CHOICES).keys():
                        order.status = new_status
                        order.save()
                        messages.success(request, f"Order #{order.id:05d} status updated to {order.get_status_display()}")
                except Order.DoesNotExist:
                    messages.error(request, "Order not found.")
            
            return redirect('order_list')

    # Filters
    status_filter = request.GET.get('status')
    if status_filter:
        orders = orders.filter(status=status_filter)

    search_query = request.GET.get('search')
    if search_query:
        orders = orders.filter(
            Q(id__icontains=search_query) |
            Q(customer__name__icontains=search_query)
        )

    # Pagination
    paginator = Paginator(orders, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'shop/order_list.html', {
        'page_obj': page_obj,
        'customers': customers,  # Add customers to context
        'status_filter': status_filter,
        'status_choices': Order.STATUS_CHOICES,
        'search_query': search_query,
    })

def update_order_status(request, order_id):
    if request.method == 'POST':
        order = get_object_or_404(Order, id=order_id)
        new_status = request.POST.get('status')
        if new_status in dict(Order.STATUS_CHOICES).keys():
            order.status = new_status
            order.save()
    return redirect('order_list')

def inventory_report(request):
    products = Product.objects.select_related('category').all()
    low_stock_products = products.filter(stock_quantity__lte=F('min_stock_level'))

    # Handle POST request for stock adjustments
    if request.method == 'POST':
        product_id = request.POST.get('product')
        adjustment_type = request.POST.get('adjustment_type')
        quantity = request.POST.get('quantity')
        reason = request.POST.get('reason', '')
        
        if product_id and adjustment_type and quantity:
            try:
                product = Product.objects.get(id=product_id)
                quantity = int(quantity)
                
                if adjustment_type == 'add':
                    product.stock_quantity += quantity
                elif adjustment_type == 'remove':
                    product.stock_quantity = max(0, product.stock_quantity - quantity)
                elif adjustment_type == 'set':
                    product.stock_quantity = quantity
                
                product.save()
                messages.success(request, f'Stock adjusted for {product.name}!')
                return redirect('inventory_report')
            except (Product.DoesNotExist, ValueError):
                messages.error(request, 'Invalid product or quantity!')
        else:
            messages.error(request, 'All fields are required for stock adjustment!')

    return render(request, 'shop/inventory_report.html', {
        'products': products,
        'low_stock_products': low_stock_products,
    })

# API endpoints for AJAX requests
def add_category_ajax(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        description = request.POST.get('description', '')
        
        if name:
            category = Category.objects.create(name=name, description=description)
            return JsonResponse({
                'success': True,
                'category': {
                    'id': category.id,
                    'name': category.name
                }
            })
        else:
            return JsonResponse({'success': False, 'error': 'Name is required'})

    return JsonResponse({'success': False, 'error': 'Invalid request method'})

def add_supplier_ajax(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        contact_person = request.POST.get('contact_person')
        email = request.POST.get('email')
        phone = request.POST.get('phone')
        address = request.POST.get('address')
        
        if all([name, contact_person, email, phone, address]):
            supplier = Supplier.objects.create(
                name=name,
                contact_person=contact_person,
                email=email,
                phone=phone,
                address=address
            )
            return JsonResponse({
                'success': True,
                'supplier': {
                    'id': supplier.id,
                    'name': supplier.name
                }
            })
        else:
            return JsonResponse({'success': False, 'error': 'All fields are required'})

    return JsonResponse({'success': False, 'error': 'Invalid request method'})
