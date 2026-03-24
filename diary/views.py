from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.models import User
from django.contrib import messages
from django.db.models import Q
from django.http import HttpResponse
from django.utils import timezone
from datetime import timedelta
from .models import DiaryEntry, AccessRequest, SharedEntry, Template, Font, UserProfile, Reminder
from .forms import CustomUserCreationForm, DiaryEntryForm, AccessRequestForm, ShareEntryForm, EditProfileForm, ReminderForm, PasswordResetRequestForm, OTPVerifyForm, SetNewPasswordForm
from django.core.mail import send_mail
import random
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
import io
from django.db import models
from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Count
from django.http import JsonResponse
import csv
import xlsxwriter
from io import BytesIO
from datetime import datetime
from django.views.decorators.http import require_http_methods
from django.contrib.auth.views import LoginView
from django.urls import reverse_lazy, reverse
import razorpay
from django.conf import settings
from django.views.decorators.csrf import csrf_exempt
import logging
import os

# Set up logging
logger = logging.getLogger(__name__)

def get_razorpay_client():
    """Initialize and return a Razorpay client instance"""
    try:
        return razorpay.Client(
            auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET)
        )
    except Exception as e:
        logger.error(f"Error initializing Razorpay client: {str(e)}")
        return None

class CustomLoginView(LoginView):
    def form_valid(self, form):
        response = super().form_valid(form)
        if self.request.user.is_superuser:
            return redirect('admin_dashboard')
        return response

def signup(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('home')
    else:
        form = CustomUserCreationForm()
    return render(request, 'registration/signup.html', {'form': form})

@login_required
def home(request):
    user_entries = DiaryEntry.objects.filter(user=request.user)
    
    # Get public entries with their access request status for the current user
    public_entries = DiaryEntry.objects.filter(
        is_public=True
    ).exclude(
        user=request.user
    ).prefetch_related(
        models.Prefetch(
            'accessrequest_set',
            queryset=AccessRequest.objects.filter(requester=request.user),
            to_attr='user_access_requests'
        )
    )
    
    shared_entries = DiaryEntry.objects.filter(
        sharedentry__shared_with=request.user,
        sharedentry__expires_at__gt=timezone.now()
    )
    
    # Get available templates and fonts for display
    available_templates = [('default', 'Default Template')]
    available_fonts = [('default', 'Default Font')]
    
    # Check if user is premium
    is_premium = request.user.profile.is_premium if hasattr(request.user, 'profile') else False
    
    if is_premium:
        # Add all templates and fonts from the database for premium users
        db_templates = Template.objects.all()
        db_fonts = Font.objects.all()
        
        for template in db_templates:
            available_templates.append((template.name, template.name))
            
        for font in db_fonts:
            available_fonts.append((font.name, font.name))
    
    context = {
        'user_entries': user_entries,
        'public_entries': public_entries,
        'shared_entries': shared_entries,
        'is_premium': is_premium,
        'available_templates': available_templates,
        'available_fonts': available_fonts,
    }
    return render(request, 'diary/home.html', context)

@login_required
def profile(request):
    is_premium = request.user.profile.is_premium if hasattr(request.user, 'profile') else False
    
    available_templates = []
    available_fonts = []
    if is_premium:
        db_templates = Template.objects.all()
        db_fonts = Font.objects.all()
        for template in db_templates:
            available_templates.append(template.name)
        for font in db_fonts:
            available_fonts.append(font.name)
            
    context = {
        'is_premium': is_premium,
        'available_templates': available_templates,
        'available_fonts': available_fonts,
        'user_entries_count': DiaryEntry.objects.filter(user=request.user).count(),
    }
    return render(request, 'diary/profile.html', context)

@login_required
def edit_profile(request):
    if request.method == 'POST':
        form = EditProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            user = form.save(commit=False)
            new_pw = form.cleaned_data.get('new_password')
            if new_pw:
                user.set_password(new_pw)
            user.save()
            # Keep the user logged in if password changed
            from django.contrib.auth import update_session_auth_hash
            update_session_auth_hash(request, user)
            messages.success(request, 'Your profile has been updated successfully!')
            return redirect('profile')
    else:
        form = EditProfileForm(instance=request.user)
    return render(request, 'diary/edit_profile.html', {'form': form})



@login_required
def create_entry(request):
    # Check if user is admin
    if request.user.is_superuser:
        messages.error(request, 'Administrators cannot create diary entries.')
        return redirect('admin_dashboard')
        
    if request.method == 'POST':
        form = DiaryEntryForm(request.POST, user=request.user)
        logger.info(f"Processing diary entry form submission for user {request.user.username}")
        
        if form.is_valid():
            logger.info("Form is valid, saving entry")
            try:
                # Create the entry
                entry = form.save(commit=False)
                entry.user = request.user
                entry.save()
                messages.success(request, 'Your diary entry has been created!')
                logger.info(f"Successfully created diary entry: {entry.title}")
                return redirect('home')
            except Exception as e:
                logger.error(f"Error saving diary entry: {str(e)}")
                messages.error(request, 'An error occurred while saving your entry. Please try again.')
        else:
            logger.error(f"Form validation errors: {form.errors}")
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"{field}: {error}")
    else:
        form = DiaryEntryForm(user=request.user)
        logger.info(f"Displaying new diary entry form for user {request.user.username}")
    
    # Get available templates and fonts for display
    available_templates = [('default', 'Default Template')]
    available_fonts = [('default', 'Default Font')]
    
    # Check if user is premium
    is_premium = request.user.userprofile.is_premium if hasattr(request.user, 'userprofile') else False
    
    if is_premium:
        # Add all templates and fonts from the database for premium users
        db_templates = Template.objects.all()
        db_fonts = Font.objects.all()
        
        logger.info(f"Premium user {request.user.username} has access to {db_templates.count()} templates and {db_fonts.count()} fonts")
        
        for template in db_templates:
            available_templates.append((template.name, template.name))
            
        for font in db_fonts:
            available_fonts.append((font.name, font.name))
    else:
        logger.info(f"Non-premium user {request.user.username} has access to default template and font only")

    context = {
        'form': form,
        'is_premium': is_premium,
        'available_templates': available_templates,
        'available_fonts': available_fonts,
    }
    
    return render(request, 'diary/diary_entry.html', context)

@login_required
def edit_entry(request, pk):
    entry = get_object_or_404(DiaryEntry, pk=pk, user=request.user)
    
    if request.method == 'POST':
        form = DiaryEntryForm(request.POST, instance=entry, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your diary entry has been updated!')
            return redirect('home')
    else:
        form = DiaryEntryForm(instance=entry, user=request.user)
    
    # Get available templates and fonts for display
    available_templates = [('default', 'Default Template')]
    available_fonts = [('default', 'Default Font')]
    
    # Check if user is premium
    is_premium = request.user.userprofile.is_premium if hasattr(request.user, 'userprofile') else False
    
    if is_premium:
        # Add all templates and fonts from the database for premium users
        db_templates = Template.objects.all()
        db_fonts = Font.objects.all()
        
        for template in db_templates:
            available_templates.append((template.name, template.name))
            
        for font in db_fonts:
            available_fonts.append((font.name, font.name))
    
    context = {
        'form': form,
        'entry': entry,
        'is_premium': is_premium,
        'available_templates': available_templates,
        'available_fonts': available_fonts,
    }
    
    return render(request, 'diary/diary_entry.html', context)

@login_required
def delete_entry(request, pk):
    entry = get_object_or_404(DiaryEntry, pk=pk, user=request.user)
    if request.method == 'POST':
        entry.delete()
        messages.success(request, 'Entry deleted successfully.')
        return redirect('home')
    return render(request, 'diary/delete_confirm.html', {'entry': entry})

@login_required
def view_entry(request, pk):
    entry = get_object_or_404(DiaryEntry, pk=pk)
    if entry.user == request.user:
        can_view = True
    else:
        can_view = (
            (entry.is_public and AccessRequest.objects.filter(
                requester=request.user,
                diary_entry=entry,
                status='approved'
            ).exists()) or
            SharedEntry.objects.filter(
                diary_entry=entry,
                shared_with=request.user,
                expires_at__gt=timezone.now()
            ).exists()
        )
    
    context = {
        'entry': entry,
        'can_view': can_view,
    }
    return render(request, 'diary/entry_detail.html', context)

@login_required
def request_access(request, pk):
    entry = get_object_or_404(DiaryEntry, pk=pk)
    
    # Check if the entry belongs to an admin user
    if entry.user.is_superuser:
        messages.error(request, 'Cannot request access to administrator entries.')
        return redirect('home')
        
    if request.method == 'POST':
        form = AccessRequestForm(request.POST)
        if form.is_valid():
            access_request = form.save(commit=False)
            access_request.requester = request.user
            access_request.diary_entry = entry
            access_request.save()
            messages.success(request, 'Access request sent successfully.')
            return redirect('home')
    else:
        form = AccessRequestForm(initial={'diary_entry': entry})
    return render(request, 'diary/request_access.html', {'form': form, 'entry': entry})

@login_required
def manage_requests(request):
    pending_requests = AccessRequest.objects.filter(
        diary_entry__user=request.user,
        status='pending'
    )
    return render(request, 'diary/manage_requests.html', {'requests': pending_requests})

@login_required
def process_request(request, pk, action):
    access_request = get_object_or_404(AccessRequest, pk=pk, diary_entry__user=request.user)
    if action == 'approve':
        access_request.approve()
        messages.success(request, 'Access request approved.')
    else:
        access_request.reject()
        messages.success(request, 'Access request rejected.')
    return redirect('manage_requests')

@login_required
def share_entry(request, pk):
    entry = get_object_or_404(DiaryEntry, pk=pk, user=request.user)
    if request.method == 'POST':
        form = ShareEntryForm(request.POST)
        if form.is_valid():
            try:
                shared_with = User.objects.get(username=form.cleaned_data['username'])
                SharedEntry.objects.create(
                    diary_entry=entry,
                    shared_with=shared_with,
                    expires_at=form.cleaned_data['expires_at']
                )
                messages.success(request, f'Entry shared with {shared_with.username}')
                return redirect('home')
            except User.DoesNotExist:
                messages.error(request, 'User not found.')
    else:
        form = ShareEntryForm()
    return render(request, 'diary/share_entry.html', {'form': form, 'entry': entry})

@login_required
def search_entries(request):
    query = request.GET.get('q', '')
    month = request.GET.get('month', '')
    year = request.GET.get('year', '')
    date = request.GET.get('date', '')
    
    # Start with user's entries, ordered by creation date (newest first)
    entries = DiaryEntry.objects.filter(user=request.user).order_by('-created_at')
    
    # Apply search filters
    if query:
        entries = entries.filter(Q(title__icontains=query) | Q(content__icontains=query))
    
    # Apply date filters
    if date:
        entries = entries.filter(created_at__date=date)
    else:
        if year:
            entries = entries.filter(created_at__year=int(year))
        if month:
            entries = entries.filter(created_at__month=int(month))
    
    # Get the current year
    current_year = timezone.now().year
    
    # Create a range of years (5 years in the past and 5 years in the future)
    years = list(range(current_year - 5, current_year + 6))
    
    # Create month choices
    months = [
        (1, 'January'), (2, 'February'), (3, 'March'),
        (4, 'April'), (5, 'May'), (6, 'June'),
        (7, 'July'), (8, 'August'), (9, 'September'),
        (10, 'October'), (11, 'November'), (12, 'December')
    ]
    
    context = {
        'entries': entries,
        'query': query,
        'month': int(month) if month else '',
        'year': int(year) if year else '',
        'date': date,
        'months': months,
        'years': years,
        'current_year': current_year,
    }
    
    return render(request, 'diary/search_results.html', context)

@login_required
def export_pdf(request, pk):
    entry = get_object_or_404(DiaryEntry, pk=pk, user=request.user)
    
    # Create a file-like buffer to receive PDF data
    buffer = io.BytesIO()
    
    # Create the PDF object, using the buffer as its "file."
    p = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter  # Get page dimensions
    
    def draw_header_footer(canvas, doc, page_number):
        # Draw header on each page
        canvas.saveState()
        canvas.setFont("Helvetica-Bold", 16)
        title = entry.title
        title_width = canvas.stringWidth(title, "Helvetica-Bold", 16)
        canvas.drawString((width - title_width) / 2, height - 50, title)
        
        # Add metadata
        canvas.setFont("Helvetica", 10)
        created_at = f"Created on: {entry.created_at.strftime('%B %d, %Y at %I:%M %p')}"
        canvas.drawString(50, height - 80, created_at)
        
        # Add a line under the header
        canvas.line(50, height - 90, width - 50, height - 90)
        
        # Add page number
        canvas.setFont("Helvetica", 10)
        canvas.drawString(width - 70, 30, f"Page {page_number}")
        
        # Add footer with template and font info
        canvas.setFont("Helvetica-Oblique", 8)
        template_info = f"Template: {entry.template}"
        font_info = f"Font: {entry.font}"
        canvas.drawString(50, 20, template_info)
        canvas.drawString(50, 10, font_info)
        
        canvas.restoreState()
    
    # Set up content area
    y = height - 120  # Start position for content
    margin = 50
    line_height = 15
    content_width = width - 2 * margin
    page_number = 1
    
    # Draw first page header
    draw_header_footer(p, None, page_number)
    
    def wrap_text(text, width):
        words = text.split()
        lines = []
        current_line = []
        
        for word in words:
            # Test if adding this word exceeds the line width
            test_line = ' '.join(current_line + [word])
            if p.stringWidth(test_line, "Helvetica", 12) <= width:
                current_line.append(word)
            else:
                if current_line:  # If we have words in the current line
                    lines.append(' '.join(current_line))
                current_line = [word]
        
        if current_line:  # Add the last line
            lines.append(' '.join(current_line))
        return lines
    
    # Process content paragraphs
    paragraphs = entry.content.split('\n')
    p.setFont("Helvetica", 12)
    
    for paragraph in paragraphs:
        if not paragraph.strip():  # Handle empty paragraphs
            y -= line_height
            continue
            
        # Wrap the paragraph text
        wrapped_lines = wrap_text(paragraph, content_width)
        
        for line in wrapped_lines:
            if y <= margin + 30:  # Check if we need a new page
                p.showPage()
                page_number += 1
                draw_header_footer(p, None, page_number)
                p.setFont("Helvetica", 12)
                y = height - 120
            
            p.drawString(margin, y, line)
            y -= line_height
        
        # Add space between paragraphs
        y -= line_height
    
    # Close the PDF object cleanly
    p.showPage()
    p.save()
    
    # FileResponse sets the Content-Disposition header so that browsers
    # present the option to save the file.
    buffer.seek(0)
    
    # Instead of directly returning the PDF response, save it to a file in the media directory
    pdf_dir = os.path.join(settings.MEDIA_ROOT, 'pdf')
    os.makedirs(pdf_dir, exist_ok=True)
    
    # Generate a unique filename
    filename = f"{entry.title}_{timezone.now().strftime('%Y%m%d%H%M%S')}.pdf"
    filepath = os.path.join(pdf_dir, filename)
    
    # Save PDF to file
    with open(filepath, 'wb') as f:
        f.write(buffer.getvalue())
    
    # Get the relative media URL
    media_url = os.path.join(settings.MEDIA_URL, 'pdf', filename)
    
    # Return a template that will trigger the download and show a success message
    context = {
        'entry': entry,
        'pdf_url': media_url,
    }
    
    return render(request, 'diary/pdf_download.html', context)

@login_required
def upgrade_to_premium(request):
    try:
        # First check if Razorpay client is properly initialized
        razorpay_client = get_razorpay_client()
        if not razorpay_client:
            raise Exception("Razorpay client not initialized")

        currency = 'INR'
        amount = settings.RAZORPAY_PREMIUM_MEMBERSHIP_PRICE

        # Create a Razorpay Order with proper data format
        data = {
            "amount": amount,
            "currency": currency,
            "receipt": f"order_rcptid_{request.user.id}",
            "notes": {
                "user_id": str(request.user.id),
                "email": request.user.email
            }
        }
        
        # Create the order with error handling
        try:
            razorpay_order = razorpay_client.order.create(data=data)
            logger.info(f"Razorpay order created: {razorpay_order}")
        except razorpay.errors.RazorpayError as e:
            logger.error(f"Error creating Razorpay order: {str(e)}")
            messages.error(request, 'Failed to create payment order. Please try again.')
            return redirect('home')

        if not razorpay_order.get('id'):
            raise Exception('Order ID not received from Razorpay')

        # Get the order id
        razorpay_order_id = razorpay_order['id']
        
        # Generate callback URL using reverse
        callback_url = request.build_absolute_uri(reverse('payment_callback'))
        logger.info(f"Callback URL: {callback_url}")

        # Context for the template
        context = {
            'razorpay_order_id': razorpay_order_id,
            'razorpay_merchant_key': settings.RAZORPAY_KEY_ID,
            'razorpay_amount': amount,
            'currency': currency,
            'callback_url': callback_url,
            'amount_display': f"₹{amount/100:.2f}",
            'user_email': request.user.email,
            'user_name': request.user.get_full_name() or request.user.username,
        }
        
        return render(request, 'diary/upgrade_premium.html', context)
    except Exception as e:
        logger.error(f"Error in upgrade_to_premium: {str(e)}")
        messages.error(request, f'An unexpected error occurred: {str(e)}')
        return redirect('home')

@csrf_exempt
@login_required
def payment_callback(request):
    if request.method == "POST":
        try:
            logger.info("Payment callback received")
            # get the required parameters from post request
            payment_id = request.POST.get('razorpay_payment_id', '')
            razorpay_order_id = request.POST.get('razorpay_order_id', '')
            signature = request.POST.get('razorpay_signature', '')

            logger.info(f"Payment details - Order ID: {razorpay_order_id}, Payment ID: {payment_id}")

            if not all([payment_id, razorpay_order_id, signature]):
                logger.error("Missing payment details")
                messages.error(request, 'Payment verification failed: Missing payment details')
                return redirect('upgrade_to_premium')

            params_dict = {
                'razorpay_order_id': razorpay_order_id,
                'razorpay_payment_id': payment_id,
                'razorpay_signature': signature
            }

            try:
                # verify the payment signature
                razorpay_client = get_razorpay_client()
                if not razorpay_client:
                    raise Exception("Razorpay client not initialized")
                    
                razorpay_client.utility.verify_payment_signature(params_dict)
                logger.info("Payment signature verified successfully")
                
                # Get the order details
                order = razorpay_client.order.fetch(razorpay_order_id)
                amount = order['amount']
                logger.info(f"Order amount: {amount}")

                # Verify the amount matches
                if amount != settings.RAZORPAY_PREMIUM_MEMBERSHIP_PRICE:
                    logger.error(f"Amount mismatch. Expected: {settings.RAZORPAY_PREMIUM_MEMBERSHIP_PRICE}, Got: {amount}")
                    messages.error(request, 'Payment verification failed: Amount mismatch')
                    return redirect('upgrade_to_premium')

                # Get payment details to check if already captured
                payment = razorpay_client.payment.fetch(payment_id)
                logger.info(f"Payment status: {payment['status']}")

                # Only capture if not already captured
                if payment['status'] != 'captured':
                    # Capture the payment
                    razorpay_client.payment.capture(payment_id, amount)
                    logger.info("Payment captured successfully")
                else:
                    logger.info("Payment already captured, skipping capture step")
                
                # Update user profile to premium
                profile, created = UserProfile.objects.get_or_create(user=request.user)
                
                # Check if user is already premium
                if profile.is_premium:
                    logger.info(f"User {request.user.username} is already premium")
                    messages.info(request, 'Your account is already premium!')
                    return redirect('create_entry')
                
                # Set premium status
                profile.is_premium = True
                profile.premium_expiry = timezone.now() + timedelta(days=365)
                
                # Add all premium templates and fonts to the user's profile
                premium_templates = Template.objects.filter(is_premium=True)
                premium_fonts = Font.objects.filter(is_premium=True)
                
                for template in premium_templates:
                    profile.premium_templates.add(template)
                
                for font in premium_fonts:
                    profile.premium_fonts.add(font)
                
                # Save the profile
                profile.save()
                
                # Verify the premium status was set correctly
                profile.refresh_from_db()
                if not profile.is_premium:
                    logger.error(f"Failed to set premium status for user {request.user.username}")
                    messages.error(request, 'There was an issue upgrading your account. Please contact support.')
                    return redirect('upgrade_to_premium')
                
                logger.info(f"User {request.user.username} upgraded to premium with access to {premium_templates.count()} templates and {premium_fonts.count()} fonts")
                logger.info(f"Premium status verified: {profile.is_premium}")
                
                messages.success(request, 'Payment successful! Your account has been upgraded to Premium! You now have access to all premium templates and fonts.')
                return redirect('create_entry')
            except razorpay.errors.SignatureVerificationError:
                logger.error("Payment signature verification failed")
                messages.error(request, 'Payment verification failed: Invalid signature')
                return redirect('upgrade_to_premium')
            except razorpay.errors.RazorpayError as e:
                logger.error(f"Razorpay error: {str(e)}")
                if "already been captured" in str(e):
                    # If payment is already captured, still upgrade the user
                    profile, created = UserProfile.objects.get_or_create(user=request.user)
                    if not profile.is_premium:
                        profile.is_premium = True
                        profile.premium_expiry = timezone.now() + timedelta(days=365)
                        
                        # Add premium templates and fonts
                        premium_templates = Template.objects.filter(is_premium=True)
                        premium_fonts = Font.objects.filter(is_premium=True)
                        
                        for template in premium_templates:
                            profile.premium_templates.add(template)
                        
                        for font in premium_fonts:
                            profile.premium_fonts.add(font)
                        
                        # Save the profile
                        profile.save()
                        
                        # Verify the premium status was set correctly
                        profile.refresh_from_db()
                        if not profile.is_premium:
                            logger.error(f"Failed to set premium status for user {request.user.username} after already captured payment")
                            messages.error(request, 'There was an issue upgrading your account. Please contact support.')
                            return redirect('upgrade_to_premium')
                        
                        logger.info(f"User {request.user.username} upgraded to premium after already captured payment")
                        logger.info(f"Premium status verified: {profile.is_premium}")
                        
                        messages.success(request, 'Your account has been upgraded to Premium! You now have access to all premium templates and fonts.')
                        return redirect('create_entry')
                    else:
                        messages.info(request, 'Your account is already premium!')
                        return redirect('create_entry')
                else:
                    messages.error(request, f'Payment processing failed: {str(e)}')
                    return redirect('upgrade_to_premium')
            except Exception as e:
                logger.error(f"Error processing payment: {str(e)}")
                messages.error(request, f'An unexpected error occurred: {str(e)}')
                return redirect('upgrade_to_premium')
        except Exception as e:
            logger.error(f"Error processing payment: {str(e)}")
            messages.error(request, f'An unexpected error occurred: {str(e)}')
            return redirect('upgrade_to_premium')
    
    return redirect('upgrade_to_premium')

@staff_member_required
def admin_dashboard(request):
    # Get statistics
    total_users = User.objects.count()
    premium_users = UserProfile.objects.filter(is_premium=True).count()
    total_entries = DiaryEntry.objects.count()
    public_entries = DiaryEntry.objects.filter(is_public=True).count()
    pending_requests = AccessRequest.objects.filter(status='pending').count()
    active_shares = SharedEntry.objects.filter(expires_at__gt=timezone.now()).count()

    # Get recent entries
    recent_entries = DiaryEntry.objects.select_related('user').order_by('-created_at')[:5]
    
    # Get recent access requests
    recent_requests = AccessRequest.objects.select_related('requester', 'diary_entry').order_by('-requested_at')[:5]

    # Get dashboard settings
    settings = {
        'items_per_page': request.session.get('dashboard_items_per_page', 10),
        'refresh_interval': request.session.get('dashboard_refresh_interval', 30),
    }

    context = {
        'active_tab': 'overview',
        'total_users': total_users,
        'premium_users': premium_users,
        'total_entries': total_entries,
        'public_entries': public_entries,
        'pending_requests': pending_requests,
        'active_shares': active_shares,
        'recent_entries': recent_entries,
        'recent_requests': recent_requests,
        'settings': settings,
    }
    return render(request, 'diary/admin_dashboard.html', context)

@staff_member_required
def admin_users(request):
    users = User.objects.annotate(
        entry_count=Count('diaryentry'),
        premium=Count('userprofile__is_premium')
    ).order_by('-date_joined')

    context = {
        'active_tab': 'users',
        'users': users,
    }
    return render(request, 'diary/admin_users.html', context)

@staff_member_required
def admin_entries(request):
    entries = DiaryEntry.objects.select_related('user').order_by('-created_at')
    
    context = {
        'active_tab': 'entries',
        'entries': entries,
    }
    return render(request, 'diary/admin_entries.html', context)

@staff_member_required
def admin_access_requests(request):
    access_requests = AccessRequest.objects.select_related('requester', 'diary_entry').order_by('-requested_at')
    
    # Calculate statistics
    total_requests = access_requests.count()
    pending_requests = access_requests.filter(status='pending').count()
    approved_requests = access_requests.filter(status='approved').count()
    
    context = {
        'active_tab': 'access_requests',
        'access_requests': access_requests,
        'total_requests': total_requests,
        'pending_requests': pending_requests,
        'approved_requests': approved_requests,
    }
    return render(request, 'diary/admin_access_requests.html', context)

@staff_member_required
def admin_stats(request):
    """AJAX endpoint for refreshing dashboard statistics"""
    stats = {
        'total_users': User.objects.count(),
        'premium_users': UserProfile.objects.filter(is_premium=True).count(),
        'total_entries': DiaryEntry.objects.count(),
        'pending_requests': AccessRequest.objects.filter(status='pending').count(),
    }
    return JsonResponse(stats)

@staff_member_required
def admin_settings(request):
    """Update dashboard settings"""
    if request.method == 'POST':
        request.session['dashboard_items_per_page'] = int(request.POST.get('items_per_page', 10))
        request.session['dashboard_refresh_interval'] = int(request.POST.get('refresh_interval', 30))
        messages.success(request, 'Dashboard settings updated successfully.')
    return redirect('admin_dashboard')

@staff_member_required
def admin_export(request):
    """Export data in CSV or Excel format"""
    logger = logging.getLogger(__name__)
    logger.info("Export function called")
    
    if request.method == 'POST':
        logger.info("POST request received")
        format = request.POST.get('format', 'csv')
        export_users = 'export_users' in request.POST
        export_entries = 'export_entries' in request.POST
        export_requests = 'export_requests' in request.POST
        
        logger.info(f"Export format: {format}")
        logger.info(f"Export users: {export_users}")
        logger.info(f"Export entries: {export_entries}")
        logger.info(f"Export requests: {export_requests}")

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        if format == 'csv':
            logger.info("Generating CSV export")
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = f'attachment; filename="export_{timestamp}.csv"'
            writer = csv.writer(response)

            if export_users:
                logger.info("Exporting users to CSV")
                writer.writerow(['Username', 'Email', 'Date Joined', 'Is Premium'])
                for user in User.objects.all():
                    writer.writerow([
                        user.username,
                        user.email,
                        user.date_joined,
                        hasattr(user, 'userprofile') and user.userprofile.is_premium
                    ])

            if export_entries:
                logger.info("Exporting entries to CSV")
                writer.writerow(['Title', 'Author', 'Created At', 'Is Public'])
                for entry in DiaryEntry.objects.all():
                    writer.writerow([
                        entry.title,
                        entry.user.username,
                        entry.created_at,
                        entry.is_public
                    ])

            if export_requests:
                logger.info("Exporting access requests to CSV")
                writer.writerow(['Requester', 'Entry', 'Status', 'Requested At'])
                for request in AccessRequest.objects.all():
                    writer.writerow([
                        request.requester.username,
                        request.diary_entry.title,
                        request.status,
                        request.requested_at
                    ])

            logger.info("CSV export completed")
            return response
        
        else:  # Excel format
            logger.info("Generating Excel export")
            output = BytesIO()
            workbook = xlsxwriter.Workbook(output)

            if export_users:
                logger.info("Exporting users to Excel")
                worksheet = workbook.add_worksheet('Users')
                headers = ['Username', 'Email', 'Date Joined', 'Is Premium']
                for col, header in enumerate(headers):
                    worksheet.write(0, col, header)
                
                for row, user in enumerate(User.objects.all(), start=1):
                    worksheet.write(row, 0, user.username)
                    worksheet.write(row, 1, user.email)
                    worksheet.write(row, 2, user.date_joined.strftime('%Y-%m-%d %H:%M:%S'))
                    worksheet.write(row, 3, hasattr(user, 'userprofile') and user.userprofile.is_premium)

            if export_entries:
                logger.info("Exporting entries to Excel")
                worksheet = workbook.add_worksheet('Entries')
                headers = ['Title', 'Author', 'Created At', 'Is Public']
                for col, header in enumerate(headers):
                    worksheet.write(0, col, header)
                
                for row, entry in enumerate(DiaryEntry.objects.all(), start=1):
                    worksheet.write(row, 0, entry.title)
                    worksheet.write(row, 1, entry.user.username)
                    worksheet.write(row, 2, entry.created_at.strftime('%Y-%m-%d %H:%M:%S'))
                    worksheet.write(row, 3, entry.is_public)

            if export_requests:
                logger.info("Exporting access requests to Excel")
                worksheet = workbook.add_worksheet('Access Requests')
                headers = ['Requester', 'Entry', 'Status', 'Requested At']
                for col, header in enumerate(headers):
                    worksheet.write(0, col, header)
                
                for row, request in enumerate(AccessRequest.objects.all(), start=1):
                    worksheet.write(row, 0, request.requester.username)
                    worksheet.write(row, 1, request.diary_entry.title)
                    worksheet.write(row, 2, request.status)
                    worksheet.write(row, 3, request.requested_at.strftime('%Y-%m-%d %H:%M:%S'))

            workbook.close()
            output.seek(0)

            response = HttpResponse(
                output.read(),
                content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            )
            response['Content-Disposition'] = f'attachment; filename="export_{timestamp}.xlsx"'
            logger.info("Excel export completed")
            return response

    logger.info("Redirecting to admin dashboard")
    return redirect('admin_dashboard')

@staff_member_required
def admin_toggle_premium(request, user_id):
    """Toggle premium status for a user"""
    if request.method == 'POST':
        user = get_object_or_404(User, id=user_id)
        profile, created = UserProfile.objects.get_or_create(user=user)
        profile.is_premium = not profile.is_premium
        if profile.is_premium:
            profile.premium_expiry = timezone.now() + timedelta(days=365)
        profile.save()
        messages.success(request, f'Premium status updated for {user.username}')
    return redirect('admin_users')

@staff_member_required
def admin_deactivate_user(request, user_id):
    """Deactivate a user account"""
    if request.method == 'POST':
        user = get_object_or_404(User, id=user_id)
        user.is_active = False
        user.save()
        messages.success(request, f'User {user.username} has been deactivated')
    return redirect('admin_users')

@staff_member_required
def admin_delete_entry(request, entry_id):
    """Delete a diary entry"""
    if request.method == 'POST':
        entry = get_object_or_404(DiaryEntry, id=entry_id)
        title = entry.title
        entry.delete()
        messages.success(request, f'Entry "{title}" has been deleted')
    return redirect('admin_entries')

@staff_member_required
def admin_process_request(request, request_id, action):
    """Process an access request"""
    if request.method == 'POST':
        access_request = get_object_or_404(AccessRequest, id=request_id)
        if action == 'approve':
            access_request.approve()
            messages.success(request, f'Access request from {access_request.requester.username} has been approved')
        elif action == 'reject':
            access_request.reject()
            messages.success(request, f'Access request from {access_request.requester.username} has been rejected')
    return redirect('admin_access_requests')

@require_http_methods(["GET", "POST"])
def logout_view(request):
    logout(request)
    messages.success(request, 'You have been successfully logged out.')
    return redirect('login')

# New view functions for custom admin pages
@staff_member_required
def admin_users_details(request):
    print("admin_users_details view function called")
    if not request.user.is_authenticated:
        print("User is not authenticated")
        return redirect('login')
    
    if not request.user.is_staff:
        print("User is not staff")
        return redirect('home')
    
    # Exclude both staff users and superusers from the list
    users = User.objects.filter(is_staff=False, is_superuser=False).annotate(
        entry_count=Count('diaryentry'),
        is_premium=Q(userprofile__is_premium=True)
    )
    print(f"Found {users.count()} users")
    context = {
        'active_tab': 'users',
        'users': users,
        'total_users': users.count(),
        'active_users': users.filter(is_active=True).count(),
        'inactive_users': users.filter(is_active=False).count(),
    }
    print("Rendering admin_users_details view with context:", context)
    return render(request, 'diary/admin_users.html', context)

@staff_member_required
def admin_edit_user(request, user_id):
    user = get_object_or_404(User, id=user_id)
    
    if request.method == 'POST':
        # Handle form submission
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        email = request.POST.get('email')
        is_active = request.POST.get('is_active') == 'on'
        is_premium = request.POST.get('is_premium') == 'on'
        
        # Update user
        user.first_name = first_name
        user.last_name = last_name
        user.email = email
        user.is_active = is_active
        user.save()
        
        # Update premium status
        profile, created = UserProfile.objects.get_or_create(user=user)
        profile.is_premium = is_premium
        profile.save()
        
        messages.success(request, f'User {user.username} has been updated successfully.')
        return redirect('admin_users_details')
    
    # Get user profile
    profile, created = UserProfile.objects.get_or_create(user=user)
    
    context = {
        'active_tab': 'users',
        'user': user,
        'profile': profile,
    }
    return render(request, 'diary/admin_edit_user.html', context)

@staff_member_required
def admin_entries_details(request):
    # Get the filter parameter from the URL
    filter_param = request.GET.get('filter', 'all')
    
    # Start with all entries
    entries = DiaryEntry.objects.all().order_by('-created_at')
    
    # Apply filters based on the filter parameter
    if filter_param == 'public':
        entries = entries.filter(is_public=True)
    elif filter_param == 'private':
        entries = entries.filter(is_public=False)
    elif filter_param == 'recent':
        # Filter entries from the last 7 days
        seven_days_ago = timezone.now() - timezone.timedelta(days=7)
        entries = entries.filter(created_at__gte=seven_days_ago)
    
    context = {
        'active_tab': 'entries',
        'entries': entries,
        'total_entries': entries.count(),
        'public_entries': DiaryEntry.objects.filter(is_public=True).count(),
        'private_entries': DiaryEntry.objects.filter(is_public=False).count(),
        'recent_entries': entries[:10],
        'current_filter': filter_param,
    }
    return render(request, 'diary/admin_entries.html', context)

@staff_member_required
def admin_templates_details(request):
    templates = Template.objects.all()
    context = {
        'active_tab': 'templates',
        'templates': templates,
        'total_templates': templates.count(),
        'premium_templates': templates.filter(is_premium=True).count(),
        'free_templates': templates.filter(is_premium=False).count(),
    }
    return render(request, 'admin/templates_details.html', context)

@staff_member_required
def admin_fonts_details(request):
    fonts = Font.objects.all()
    context = {
        'active_tab': 'fonts',
        'fonts': fonts,
        'total_fonts': fonts.count(),
        'premium_fonts': fonts.filter(is_premium=True).count(),
        'free_fonts': fonts.filter(is_premium=False).count(),
    }
    return render(request, 'admin/fonts_details.html', context)

@staff_member_required
def admin_premium_users_details(request):
    premium_users = User.objects.filter(userprofile__is_premium=True)
    context = {
        'active_tab': 'premium_users',
        'premium_users': premium_users,
        'total_premium_users': premium_users.count(),
        'active_premium_users': premium_users.filter(is_active=True).count(),
        'expired_premium_users': premium_users.filter(userprofile__premium_expiry__lt=timezone.now()).count(),
        'now': timezone.now(),
    }
    return render(request, 'admin/premium_users_details.html', context)

@staff_member_required
def admin_active_shares(request):
    shares = SharedEntry.objects.all()
    context = {
        'active_tab': 'active_shares',
        'shares': shares,
        'total_shares': shares.count(),
        'expired_shares': shares.filter(expires_at__lt=timezone.now()).count(),
        'active_shares': shares.filter(Q(expires_at__gt=timezone.now()) | Q(expires_at__isnull=True)).count(),
        'now': timezone.now(),
    }
    return render(request, 'diary/admin_active_shares.html', context)

@login_required
def diary_entry(request, entry_id=None):
    # Check if user is premium
    is_premium = request.user.userprofile.is_premium if hasattr(request.user, 'userprofile') else False
    logger.info(f"User {request.user.username} premium status: {is_premium}")
    
    if entry_id:
        entry = get_object_or_404(DiaryEntry, id=entry_id, user=request.user)
        form = DiaryEntryForm(instance=entry, user=request.user)
    else:
        entry = None
        form = DiaryEntryForm(user=request.user)

    if request.method == 'POST':
        form = DiaryEntryForm(request.POST, instance=entry, user=request.user)
        if form.is_valid():
            entry = form.save(commit=False)
            entry.user = request.user
            entry.save()
            messages.success(request, 'Diary entry saved successfully!')
            return redirect('diary_list')

    # Get available templates and fonts for display
    available_templates = [('default', 'Default Template')]
    available_fonts = [('default', 'Default Font')]
    
    if is_premium:
        # Add all templates and fonts from the database for premium users
        db_templates = Template.objects.all()
        db_fonts = Font.objects.all()
        
        logger.info(f"Premium user {request.user.username} has access to {db_templates.count()} templates and {db_fonts.count()} fonts")
        
        for template in db_templates:
            available_templates.append((template.name, template.name))
            
        for font in db_fonts:
            available_fonts.append((font.name, font.name))
    else:
        logger.info(f"Non-premium user {request.user.username} has access to default template and font only")

    # Log the available choices for debugging
    logger.info(f"Available templates: {available_templates}")
    logger.info(f"Available fonts: {available_fonts}")

    context = {
        'form': form,
        'entry': entry,
        'is_premium': is_premium,
        'available_templates': available_templates,
        'available_fonts': available_fonts,
    }
    return render(request, 'diary/diary_entry.html', context)


# ── REMINDER VIEWS ──────────────────────────────────────────────────────────

@login_required
def reminders(request):
    """List all reminders for the logged-in user."""
    user_reminders = Reminder.objects.filter(user=request.user)
    form = ReminderForm()
    context = {
        'reminders': user_reminders,
        'form': form,
        'pending_count': user_reminders.filter(is_done=False).count(),
    }
    return render(request, 'diary/reminders.html', context)


@login_required
def create_reminder(request):
    if request.method == 'POST':
        form = ReminderForm(request.POST)
        if form.is_valid():
            reminder = form.save(commit=False)
            reminder.user = request.user
            reminder.save()
            messages.success(request, 'Reminder created successfully!')
    return redirect('reminders')


@login_required
def toggle_reminder(request, pk):
    reminder = get_object_or_404(Reminder, pk=pk, user=request.user)
    reminder.is_done = not reminder.is_done
    reminder.save()
    return redirect('reminders')


@login_required
def delete_reminder(request, pk):
    reminder = get_object_or_404(Reminder, pk=pk, user=request.user)
    if request.method == 'POST':
        reminder.delete()
        messages.success(request, 'Reminder deleted.')
    return redirect('reminders')

# ── PASSWORD RESET WITH OTP ────────────────────────────────────────────────

def password_reset_request(request):
    if request.method == 'POST':
        form = PasswordResetRequestForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            email = form.cleaned_data['email']
            user = User.objects.filter(username=username, email=email).first()
            if user:
                # Generate 6-digit OTP
                otp = ''.join([str(random.randint(0, 9)) for _ in range(6)])
                profile, created = UserProfile.objects.get_or_create(user=user)
                profile.otp = otp
                profile.otp_created_at = timezone.now()
                profile.save()
                
                # Send email
                subject = 'Password Reset Code - Serene Script'
                message = f'Hi {user.username},\n\nYour password reset code is: {otp}\n\nThis code will expire in 20 minutes.'
                try:
                    send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [email])
                    request.session['reset_email'] = email
                    messages.success(request, 'A 6-digit code has been sent to your email.')
                    return redirect('password_reset_verify')
                except Exception as e:
                    messages.error(request, f'Error sending email: {str(e)}')
            else:
                messages.error(request, 'No user found with this email address.')
    else:
        form = PasswordResetRequestForm()
    return render(request, 'diary/password_reset_request.html', {'form': form})

def password_reset_verify(request):
    email = request.session.get('reset_email')
    if not email:
        return redirect('password_reset_request')
        
    if request.method == 'POST':
        form = OTPVerifyForm(request.POST)
        if form.is_valid():
            otp_entered = form.cleaned_data['otp']
            user = User.objects.get(email=email)
            profile = user.profile
            
            # Check if OTP is correct and not expired (20 min expiry)
            if profile.otp == otp_entered:
                timeout = timezone.now() - profile.otp_created_at
                if timeout.total_seconds() < 1200:
                    request.session['otp_verified'] = True
                    return redirect('password_reset_new_password')
                else:
                    messages.error(request, 'Code has expired. Please request a new one.')
            else:
                messages.error(request, 'Invalid code. Please try again.')
    else:
        form = OTPVerifyForm()
    return render(request, 'diary/password_reset_verify.html', {'form': form, 'email': email})

def password_reset_new_password(request):
    email = request.session.get('reset_email')
    verified = request.session.get('otp_verified')
    
    if not email or not verified:
        return redirect('password_reset_request')
        
    if request.method == 'POST':
        form = SetNewPasswordForm(request.POST)
        if form.is_valid():
            user = User.objects.get(email=email)
            user.set_password(form.cleaned_data['new_password'])
            user.save()
            
            # Clear profile OTP
            profile = user.profile
            profile.otp = None
            profile.save()
            
            # Clear session
            if 'reset_email' in request.session: del request.session['reset_email']
            if 'otp_verified' in request.session: del request.session['otp_verified']
            
            messages.success(request, 'Password reset successful! You can now log in.')
            return redirect('login')
    else:
        form = SetNewPasswordForm()
    return render(request, 'diary/password_reset_new_password.html', {'form': form})
