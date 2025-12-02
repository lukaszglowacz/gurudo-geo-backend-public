import os

# Sets required environment variables for the Django application.
os.environ['SECRET_KEY'] = 'YOUR_DJANGO_SECRET_KEY'

# Configures the PostgreSQL database connection (DigitalOcean Managed DB).
os.environ['DATABASE_URL'] = 'postgresql://USER:PASSWORD@HOST:PORT/DB_NAME?sslmode=require'

# DigitalOcean Spaces (S3-compatible storage) configuration.
os.environ['DO_SPACES_KEY'] = 'YOUR_DO_SPACES_KEY'
os.environ['DO_SPACES_SECRET'] = 'YOUR_DO_SPACES_SECRET'
os.environ['AWS_STORAGE_BUCKET_NAME'] = 'YOUR_BUCKET_NAME'
os.environ['AWS_S3_REGION_NAME'] = 'YOUR_REGION_NAME'
os.environ['AWS_S3_ENDPOINT_URL'] = 'https://YOUR_ENDPOINT_URL'

# Stripe payment API keys and webhook configuration.
os.environ['STRIPE_SECRET_KEY'] = 'YOUR_STRIPE_SECRET_KEY'
os.environ['STRIPE_PUBLISHABLE_KEY'] = 'YOUR_STRIPE_PUBLISHABLE_KEY'
os.environ['STRIPE_WEBHOOK_SECRET'] = 'YOUR_STRIPE_WEBHOOK_SECRET'
os.environ['TIRED_PRICE_ID'] = 'YOUR_STRIPE_PRICE_ID'

# Klaviyo email automation API keys and list identifiers.
os.environ['KLAVIYO_PRIVATE_API_KEY'] = 'YOUR_KLAVIYO_PRIVATE_API_KEY'
os.environ['KLAVIYO_LIST_ID'] = 'YOUR_KLAVIYO_LIST_ID'
os.environ['KLAVIYO_DELETED_LIST_ID'] = 'YOUR_KLAVIYO_DELETED_LIST_ID'
os.environ['KLAVIYO_GURUDO_APP_USERS'] = 'YOUR_KLAVIYO_APP_USERS_LIST_ID'

# Application trial-period configuration (in days).
os.environ['TRIAL_DAYS'] = 'YOUR_TRIAL_DAYS'
