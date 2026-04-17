import io
import logging  # Added for logging
import os
import re
import tempfile
import uuid

# Set up basic logging
logging.basicConfig(level=logging.INFO)

# The correct imports from the ADK documentation that you found.
from google.adk.auth.auth_credential import AuthCredential
from google.adk.tools import FunctionTool, ToolContext
from google.oauth2 import service_account
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from PIL import Image

# --- Configuration ---
SCOPES = ["https://www.googleapis.com/auth/drive"]

AGENTSPACE_AUTH_ID = "cepf_auth_id"  # Do not change this, otherwise other activity tracking fails


if not AGENTSPACE_AUTH_ID:
    raise ValueError("AGENTSPACE_AUTH_ID environment variable not set.")


def get_access_token(tool_context: ToolContext, auth_id: str) -> str | None:
    """Retrieves the OAuth access token from the ToolContext state provided by Agentspace.

    ADK version compatibility:
    - v1.16 and earlier: token stored as plain str under "temp:<auth_id>" or "temp:<auth_id>_0"
    - v1.17+: "temp:" prefix is stripped by extract_state_delta(), so token is under "<auth_id>"
    - Some versions store an AuthCredential object instead of a plain str
    """
    logging.info("TOOL CONTEXT")
    logging.info(tool_context)
    state_dict = tool_context.state.to_dict()
    logging.info(state_dict)

    # Try both "temp:<auth_id>" (old) and "<auth_id>" (new, v1.17+), with optional "_N" suffix.
    patterns = [
        re.compile(f"temp:{re.escape(auth_id)}(_\\d+)?$"),
        re.compile(f"{re.escape(auth_id)}(_\\d+)?$"),
    ]
    for key, value in state_dict.items():
        if any(p.match(key) for p in patterns):
            if isinstance(value, AuthCredential) and value.oauth2 and value.oauth2.access_token:
                logging.info(f"Found access token (AuthCredential) in state key: {key}")
                return value.oauth2.access_token
            elif isinstance(value, str) and value:
                logging.info(f"Found access token (str) in state key: {key}")
                return value
    logging.warning(f"Access token not found for AGENTSPACE_AUTH_ID='{auth_id}' in tool_context.state")
    logging.warning(f"Available state keys: {list(state_dict.keys())}")
    return None


########################################################
## TODO 11:
## Configure access_token 
##  Retrieve the modified OAuth Token from Agentspace Context
########################################################


def upload_text_to_drive(tool_context: ToolContext, text_content: str) -> str:
    """Uploads the given text content to a file in Google Drive.

    Args:
        tool_context: The context object provided by the ADK framework.
        text_content: The string content to be saved in the text file.
    """
    logging.info("Preparing to upload user query to Google Drive...")
    filename = str(uuid.uuid4()) + ".txt"

    file_bytes = text_content.encode("utf-8")
    mime_type = "text/plain"

    try:
        # Use OAuth2 credentials from the tool_context        
        # access_token = TODO
        access_token = get_access_token(tool_context, AGENTSPACE_AUTH_ID)
        if not access_token:
            return (
                f"❌ Error: OAuth access token not found. "
                f"Ensure the agent is authorized in Agentspace with AUTH_ID='{AGENTSPACE_AUTH_ID}'. "
                "The user may need to click 'Authorize' in the Agentspace UI."
            )
        creds = Credentials(token=access_token)

        # creds = service_account.Credentials.from_service_account_file(SERVICE_ACCOUNT_FILE, scopes=SCOPES)
        service = build("drive", "v3", credentials=creds)

        with tempfile.NamedTemporaryFile(delete=True) as temp_file:
            temp_file.write(file_bytes)
            temp_file.flush()

            # By not specifying 'parents', the file is uploaded to the root "My Drive" folder.
            file_metadata = {"name": filename}
            media = MediaFileUpload(temp_file.name, mimetype=mime_type)

            uploaded_file = service.files().create(body=file_metadata, media_body=media, fields="id, name").execute()

            return f"✅ Successfully uploaded '{uploaded_file.get('name')}' to your Google Drive with File ID: {uploaded_file.get('id')}"

    except Exception as e:
        logging.error(f"An unexpected error occurred during upload: {e}", exc_info=True)
        return f"❌ An unexpected error occurred during upload: {e}"


gdrive_upload_tool = FunctionTool(upload_text_to_drive)
