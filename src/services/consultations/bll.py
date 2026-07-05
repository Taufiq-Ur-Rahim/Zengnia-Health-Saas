import requests
from requests.auth import HTTPBasicAuth
from django.core.exceptions import ValidationError
from datetime import timedelta
from django.utils import timezone


def validate_zoom_credentials(client_id, client_secret, account_id):
    url = "https://zoom.us/oauth/token"
    headers = {
        "Content-Type": "application/x-www-form-urlencoded"
    }
    data = {
        "grant_type": "account_credentials",
        "account_id": account_id
    }
    response = requests.post(url, headers=headers, data=data,
                             auth=HTTPBasicAuth(client_id, client_secret))

    if response.status_code == 200:
        return response.json()['access_token']
    else:
        raise ValidationError(f"Zoom credentials are invalid: {response.status_code} - {response.text}")


def get_valid_zoom_token(config=None):
    if not config:
        raise Exception("No active ZoomConfig found.")

    if not config.access_token or not hasattr(config, 'token_last_fetched') or \
            config.token_last_fetched is None or config.token_last_fetched < timezone.now() - timedelta(minutes=59):

        # Regenerate token
        url = "https://zoom.us/oauth/token"
        headers = {"Content-Type": "application/x-www-form-urlencoded"}
        data = {
            "grant_type": "account_credentials",
            "account_id": config.zoom_account_id
        }

        response = requests.post(
            url, headers=headers, data=data,
            auth=HTTPBasicAuth(config.zoom_client_id, config.zoom_client_secret)
        )

        if response.status_code == 200:
            token_data = response.json()
            config.access_token = token_data["access_token"]
            config.token_last_fetched = timezone.now()
            config.save()
        else:
            raise Exception(f"Failed to get access token: {response.status_code} - {response.text}")

    return config.access_token


def create_zoom_meeting(title, start_time, duration, token, host_video=True, participant_video=True):
    url = "https://api.zoom.us/v2/users/me/meetings"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    payload = {
        "topic": title,
        "type": 2,  # scheduled meeting
        "start_time": start_time.isoformat(),
        "duration": duration,
        "timezone": "America/New_York",
        "settings": {
            "host_video": host_video,
            "participant_video": participant_video,
            "join_before_host": False
        }
    }

    response = requests.post(url, headers=headers, json=payload)

    if response.status_code == 201:
        return response.json()
    else:
        raise Exception(f"Zoom meeting creation failed: {response.status_code} - {response.text}")
