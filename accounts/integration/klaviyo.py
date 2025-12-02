import os
import requests

# Load Klaviyo API credentials and list identifiers from environment variables.
API_KEY = os.getenv('KLAVIYO_PRIVATE_API_KEY')  # Your Klaviyo private API key
KLAVIYO_GURUDO_APP_USERS = os.getenv('KLAVIYO_GURUDO_APP_USERS')  # Target Klaviyo list ID

# Standard headers required by the Klaviyo API.
HEADERS = {
    "Authorization": f"Klaviyo-API-Key {API_KEY}",
    "accept": "application/vnd.api+json",
    "content-type": "application/vnd.api+json",
    "revision": "2025-04-15"
}


def add_user_to_main_list(email):
    """
    Subscribes a user to the primary Klaviyo email list.

    Args:
        email (str): The user's email address.

    This function creates a bulk subscription job in Klaviyo using their latest API
    specification. Users are marked as having provided marketing consent.
    """
    url = "https://a.klaviyo.com/api/profile-subscription-bulk-create-jobs"

    # Construct request payload according to Klaviyo's API schema.
    payload = {
        "data": {
            "type": "profile-subscription-bulk-create-job",
            "attributes": {
                "profiles": {
                    "data": [{
                        "type": "profile",
                        "attributes": {
                            "email": email,
                            "subscriptions": {
                                "email": {
                                    "marketing": {
                                        "consent": "SUBSCRIBED"
                                    }
                                }
                            }
                        }
                    }]
                },
                "historical_import": False
            },
            "relationships": {
                "list": {
                    "data": {
                        "type": "list",
                        "id": KLAVIYO_GURUDO_APP_USERS
                    }
                }
            }
        }
    }

    # Execute API request and handle potential errors.
    try:
        response = requests.post(url, headers=HEADERS, json=payload)
        response.raise_for_status()
    except requests.RequestException as e:
        print(f"Failed to subscribe {email} to Klaviyo: {e}")
