import os
import json
from datetime import datetime

import google.oauth2
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

GMAIL_SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]
OAUTH2_CREDENTIALS = "credentials.json"
IMAP_CREDENTIALS = "imap_credentials.json"


def get_gmail_credentials(data_dir: str, account: str) -> google.oauth2.credentials.Credentials:
    """
    Retrieves the Gmail authentication credentials for the specified data_dir by either loading
    it from the <data_dir>/<account>_credentials.json file or by running the authentication flow.

    Args:
        data_dir (str): The path where to store data.
        account (str): The account name used to prefix the credentials file.

    Returns:
        google.oauth2.credentials.Credentials: The authentication credentials.
    """
    cred_filename = f"{account}_{OAUTH2_CREDENTIALS}"
    credential_path = os.path.join(data_dir, cred_filename)
    token_path = os.path.join(data_dir, f"{account}_token.json")

    if not os.path.exists(credential_path):
        raise ValueError(f"{OAUTH2_CREDENTIALS} not found in {data_dir}")

    creds = None
    if os.path.exists(token_path):
        try:
            creds = Credentials.from_authorized_user_file(token_path, GMAIL_SCOPES)
        except ValueError:
            # Token is corrupt, let the flow re-run
            pass

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            try:
                flow = InstalledAppFlow.from_client_secrets_file(
                    credential_path, GMAIL_SCOPES
                )
                creds = flow.run_local_server(port=0)
            except ValueError:
                raise ValueError(
                    f"Your '{cred_filename}' file is not a valid OAuth2 "
                    "credentials file."
                )
        with open(token_path, "w") as token:
            token.write(creds.to_json())

    return creds


def get_imap_credentials(data_dir: str, account: str) -> dict:
    """
    Retrieves the IMAP authentication credentials from the <account>_imap_credentials.json file.

    Args:
        data_dir (str): The path where credentials are stored.
        account (str): The account name used to prefix the credentials file.

    Returns:
        dict: The IMAP credentials with server, username, and password.
    """
    cred_filename = f"{account}_{IMAP_CREDENTIALS}"
    credential_path = os.path.join(data_dir, cred_filename)
    
    if not os.path.exists(credential_path):
        raise ValueError(f"{cred_filename} not found in {data_dir}")
    
    try:
        with open(credential_path, 'r') as f:
            credentials = json.load(f)
    except json.JSONDecodeError:
        raise ValueError(
            f"Your '{cred_filename}' file is not a valid JSON file."
        )

    required_keys = {"server", "username", "password"}
    missing_keys = required_keys - set(credentials.keys())
    if missing_keys:
        raise ValueError(
            f"Your '{cred_filename}' file is missing the following "
            f"required keys: {', '.join(missing_keys)}"
        )
        
    return credentials

def get_sync_start_date(data_dir: str, account: str, provider_type: str) -> datetime:
    """
    Retrieves the optional sync_start_date from the credential file.
    
    Args:
        data_dir (str): The path where credentials are stored.
        account (str): The account name.
        provider_type (str): 'gmail' or 'imap'.
        
    Returns:
        datetime: The parsed datetime or None.
    """
    if provider_type == "gmail":
        cred_filename = f"{account}_{OAUTH2_CREDENTIALS}"
    else:
        cred_filename = f"{account}_{IMAP_CREDENTIALS}"
        
    credential_path = os.path.join(data_dir, cred_filename)
    if os.path.exists(credential_path):
        try:
            with open(credential_path, 'r') as f:
                data = json.load(f)
            start_date_str = data.get("sync_start_date")
            if start_date_str:
                return datetime.fromisoformat(start_date_str)
        except Exception:
            pass
            
    return None
