from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
import re
from .models import Player, PlayerRole

class PlayerSignUpForm(forms.ModelForm):
    name = forms.CharField(max_length=200)
    email = forms.EmailField(required=True)
    contact_number = forms.CharField(
        max_length=15, 
        required=True,
        help_text='Enter a valid phone number (numbers only, 10-15 digits)'
    )
    player_role = forms.ModelChoiceField(
        queryset=PlayerRole.objects.all(),
        required=True,
        empty_label="Select your role"
    )
    password1 = forms.CharField(
        label='Password',
        widget=forms.PasswordInput,
        help_text='Password must be at least 8 characters long and contain letters and numbers'
    )
    password2 = forms.CharField(
        label='Confirm Password',
        widget=forms.PasswordInput,
        help_text='Enter the same password as above'
    )

    class Meta:
        model = User
        fields = ('name', 'email', 'contact_number', 'player_role', 'password1', 'password2')

    def clean_contact_number(self):
        phone = self.cleaned_data.get('contact_number')
        # Remove any spaces, dashes, plus signs, or parentheses
        phone = re.sub(r'[\s\-\(\)\+]', '', phone)
        
        # Check if the number contains only digits
        if not phone.isdigit():
            raise ValidationError('Phone number should contain only numbers.')
        
        # Check length (most phone numbers worldwide are between 10 and 15 digits)
        if len(phone) < 10 or len(phone) > 15:
            raise ValidationError('Not a valid phone number')
            
        return phone

    def clean_password1(self):
        password = self.cleaned_data.get('password1')
        try:
            # Use Django's built-in password validation
            validate_password(password)
        except ValidationError as e:
            raise ValidationError(e.messages)

        # Additional custom password requirements
        if len(password) < 8:
            raise ValidationError('Password must be at least 8 characters long.')
        if not any(char.isdigit() for char in password):
            raise ValidationError('Password must contain at least one number.')
        if not any(char.isalpha() for char in password):
            raise ValidationError('Password must contain at least one letter.')
            
        return password

    def clean_password2(self):
        password1 = self.cleaned_data.get('password1')
        password2 = self.cleaned_data.get('password2')
        if password1 and password2 and password1 != password2:
            raise ValidationError('Passwords do not match.')
        return password2

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise ValidationError('This email is already registered.')
        return email

    def save(self, commit=True):
        user = User.objects.create_user(
            username=self.cleaned_data['email'],
            email=self.cleaned_data['email'],
            password=self.cleaned_data['password1']
        )
        
        if commit:
            user.save()
        return user
