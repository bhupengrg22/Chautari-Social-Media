from django.contrib.auth import views as auth_views
from .forms import CustomPasswordResetForm, CustomSetPasswordForm, CustomPasswordChangeForm
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse, reverse_lazy
from django.core.paginator import Paginator
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from allauth.account.utils import send_email_confirmation
from django.contrib import messages
from allauth.account.views import ConfirmEmailView
from .forms import SignUpForm, LoginForm
from django.contrib.auth import get_user_model
from .backends import CaseInsensitiveModelBackend
from django.utils.timezone import now
from django.core.mail import send_mail
import random
from .models import User
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.core.mail import EmailMessage





# Utility function to generate OTP
def generate_otp():
    return ''.join(random.choices('0123456789', k=6))

# Utility function to send OTP via email


def send_otp_email(email, otp):
    subject = 'Verify Your Email'
    
    # Render HTML content from the template
    html_message = render_to_string('Authentication/otp_email_template.html', {'otp': otp})
    
    # Plain text fallback (for email clients that don't support HTML)
    message = f'Your OTP for email verification is: {otp}'

    from_email = 'noreplychautari@gmail.com'  # Your verified Gmail email
    reply_to_email = 'noreplychautari@gmail.com'
    recipient_list = [email]

    # Create the EmailMultiAlternatives object
    email_message = EmailMultiAlternatives(
        subject,  # Subject
        message,  # Plain text content
        from_email,  # From email
        recipient_list  # To email
    )
    
    # Attach the HTML content as an alternative
    email_message.attach_alternative(html_message, "text/html")  # Attach HTML content
    email_message.extra_headers = {'Reply-To': reply_to_email}

    # Send the email
    email_message.send(fail_silently=False)

# Registration view
def register(request):
    msg = None
    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.is_active = False  # User is inactive until email is verified
            otp = generate_otp()
            user.otp = otp  # Save OTP to the user model
            user.otp_created_at = now()  # Save current timestamp for OTP expiry
            user.save()

            # Send OTP to the user's email
            send_otp_email(user.email, otp)
            messages.success(request, 'OTP sent to your email. Please verify to activate your account.')

            # Redirect to OTP verification page
            return redirect('verify_otp', user_id=user.id)
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"{field.capitalize()}: {error}")
    else:
        form = SignUpForm()
    return render(request, 'Authentication/register.html', {'form': form, 'msg': msg})

# OTP verification view
from datetime import timedelta

def verify_otp(request, user_id):
    user = get_object_or_404(User, id=user_id)
    msg = None

    # Check if OTP has expired (for example, 5 minutes validity)
    if user.otp_created_at and now() > user.otp_created_at + timedelta(minutes=5):
        user.delete()
        msg = 'OTP has expired. Your registration has been removed. Please register again.'
        return render(request, 'Authentication/verify_otp.html', {'msg': msg})

    if request.method == 'POST':
        # Get OTP entered in individual fields
        otp_entered = ''.join([request.POST.get(f'otp{i}') for i in range(1, 7)])
        
        print(f"Generated OTP: {user.otp}")
        print(f"Entered OTP: {otp_entered}")

        if otp_entered == user.otp:
            user.is_active = True  # Activate the user
            user.otp = None  # Clear the OTP
            user.save()
            messages.success(request, 'Email verified successfully! You can now log in.')
            # Redirect to the profile setup view with the user_id
            return redirect('profile_setup', user_id=user.id)
        else:
            msg = 'Invalid OTP. Please try again.'

    return render(request, 'Authentication/verify_otp.html', {'msg': msg})


# # Resend OTP view
# def resend_otp(request, user_id):
#     user = get_object_or_404(User, id=user_id)

#     # Check if OTP is still valid (within 2 minutes)
#     if user.otp_created_at and now() < user.otp_created_at + timedelta(minutes=2):
#         messages.error(request, 'Please wait before requesting a new OTP.')
#         return redirect('verify_otp', user_id=user.id)

#     # Generate a new OTP
#     otp = generate_otp()
#     user.otp = otp
#     user.otp_created_at = now()  # Save new timestamp for the new OTP
#     user.save()

#     send_otp_email(user.email, otp)  # Send new OTP to the user's email
#     messages.success(request, 'A new OTP has been sent to your email.')
#     return redirect('verify_otp', user_id=user.id)


# Login view
def login_view(request):
    form = LoginForm(request.POST or None)
    msg = None

    if request.method == 'POST':
        if form.is_valid():
            email = form.cleaned_data.get('email')
            password = form.cleaned_data.get('password')
            user = authenticate(request, email=email, password=password)

            if user is not None:
                if user.is_active:
                    login(request, user)
                    messages.success(request, 'Logged in successfully!')
                    return redirect('index')  # Redirect to the home page
                else:
                    msg = 'Please verify your email address to activate your account.'
            else:
                msg = 'Invalid credentials'
        else:
            msg = 'Error validating form'

    return render(request, 'Authentication/login.html', {'form': form, 'msg': msg})
@login_required
def logout_view(request):
    if request.method == 'POST':
        messages.success(request, 'Logged out Successfully!')
        logout(request)
        return redirect('landingpage')

class VerifyEmail(ConfirmEmailView):
    template_name = 'Authentication/verify_email.html'
    success_url = '/'

    def post(self, *args, **kwargs):
        response = super().post(*args, **kwargs)
        user = self.request.user
        user.is_active = True
        user.save()
        return response

class CustomConfirmEmailView(ConfirmEmailView):
    def get(self, request, *args, **kwargs):
        self.object = self.get_object()
        self.object.confirm(self.request)
        user = self.object.email_address.user
        user.is_active = True
        user.save()
        return redirect(reverse_lazy('verify_email_success'))


# Pass reset views

class CustomPasswordResetView(auth_views.PasswordResetView):
    template_name = 'registration/password_reset_form.html'
    email_template_name = 'account/email/password_reset_email.html'
    subject_template_name = 'account/email/password_reset_subject.txt'
    success_url = reverse_lazy('password_reset_done')
    form_class = CustomPasswordResetForm

class CustomPasswordResetDoneView(auth_views.PasswordResetDoneView):
    template_name = 'registration/password_reset_done.html'

class CustomPasswordResetConfirmView(auth_views.PasswordResetConfirmView):
    template_name = 'registration/password_reset_confirm.html'
    success_url = reverse_lazy('login_view')
    form_class = CustomSetPasswordForm

# Password change views
class CustomPasswordChangeView(auth_views.PasswordChangeView):
    template_name = 'registration/password_change_form.html'
    success_url = reverse_lazy('user_profile')
    form_class = CustomPasswordChangeForm

    def form_valid(self, form):
        messages.success(self.request, 'Password Changed Successfully')
        return super().form_valid(form)

