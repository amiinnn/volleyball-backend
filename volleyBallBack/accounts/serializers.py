from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.core.validators import RegexValidator
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

User = get_user_model()

class RegisterSerializer(serializers.ModelSerializer):
    password2 = serializers.CharField(write_only=True, style={'input_type': 'password'})
    password = serializers.CharField(write_only=True, style={'input_type': 'password'})

    class Meta:
        model = User
        fields = ['email', 'full_name', 'national_id', 'phone', 'password', 'password2']
        extra_kwargs = {
            'password': {'write_only': True},
            'email': {'required': True},
            'full_name': {'required': True},
            'national_id': {'required': True},
            'phone': {'required': True}
        }

    def validate_password(self, value):
        try:
            validate_password(value)
        except ValidationError as e:
            raise serializers.ValidationError(list(e.messages))
        return value

    def validate(self, data):
        if data['password'] != data['password2']:
            raise serializers.ValidationError({"password": "رمز عبور و تکرار آن باید یکسان باشند."})
        
        # Validate national_id format
        if not data['national_id'].isdigit() or len(data['national_id']) != 10:
            raise serializers.ValidationError({"national_id": "کد ملی باید 10 رقم باشد."})
        
        # Validate phone format
        if not data['phone'].isdigit() or len(data['phone']) != 11:
            raise serializers.ValidationError({"phone": "شماره موبایل باید 11 رقم باشد."})
        
        return data

    def create(self, validated_data):
        validated_data.pop('password2')
        user = User.objects.create_user(**validated_data)
        return user

class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField(required=True)
    password = serializers.CharField(write_only=True, required=True, style={'input_type': 'password'})

    def validate(self, data):
        try:
            user = User.objects.get(email=data['email'])
        except User.DoesNotExist:
            raise serializers.ValidationError({"email": "کاربری با این ایمیل یافت نشد."})

        if not user.check_password(data['password']):
            raise serializers.ValidationError({"password": "رمز عبور اشتباه است."})

        if not user.is_active:
            raise serializers.ValidationError({"email": "این حساب کاربری غیرفعال است."})

        data['user'] = user
        return data

class ResetPasswordSerializer(serializers.Serializer):
    national_id = serializers.CharField(required=True)
    new_password = serializers.CharField(write_only=True, required=True, style={'input_type': 'password'})
    confirm_password = serializers.CharField(write_only=True, required=True, style={'input_type': 'password'})

    def validate_national_id(self, value):
        if not value.isdigit() or len(value) != 10:
            raise serializers.ValidationError("کد ملی باید 10 رقم باشد.")
        return value

    def validate_new_password(self, value):
        try:
            validate_password(value)
        except ValidationError as e:
            raise serializers.ValidationError(list(e.messages))
        return value

    def validate(self, data):
        if data['new_password'] != data['confirm_password']:
            raise serializers.ValidationError({"confirm_password": "رمز عبور جدید و تکرار آن باید یکسان باشند."})
        return data

    def save(self):
        national_id = self.validated_data['national_id']
        try:
            user = User.objects.get(national_id=national_id)
            user.set_password(self.validated_data['new_password'])
            user.save()
        except User.DoesNotExist:
            raise serializers.ValidationError({"national_id": "کاربری با این کد ملی یافت نشد."})
