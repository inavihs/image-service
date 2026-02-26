import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-only-secret-key-not-for-prod')

DEBUG = True
ALLOWED_HOSTS = ['localhost', 'localhost:8080', '127.0.0.1', '127.0.0.1:8080']

INSTALLED_APPS = [
    'django.contrib.staticfiles',
    'rest_framework',
    'images',
]

MIDDLEWARE = [
    'django.middleware.common.CommonMiddleware',
]

ROOT_URLCONF = 'image_service.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
            ],
        },
    },
]

WSGI_APPLICATION = 'image_service.wsgi.application'

# No SQL DB - using DynamoDB for storage
DATABASES = {}

STATIC_URL = '/static/'

# Tell DRF not to require django.contrib.auth (we have no user model)
REST_FRAMEWORK = {
    'UNAUTHENTICATED_USER': None,
}

# AWS / LocalStack config
AWS_ACCESS_KEY_ID = os.environ.get('AWS_ACCESS_KEY_ID', 'test')
AWS_SECRET_ACCESS_KEY = os.environ.get('AWS_SECRET_ACCESS_KEY', 'test')
AWS_DEFAULT_REGION = os.environ.get('AWS_DEFAULT_REGION', 'us-east-1')
AWS_ENDPOINT_URL = os.environ.get('AWS_ENDPOINT_URL', 'http://localhost:4566')

S3_BUCKET_NAME = os.environ.get('S3_BUCKET_NAME', 'images-bucket')
DYNAMODB_TABLE_NAME = os.environ.get('DYNAMODB_TABLE_NAME', 'images')
