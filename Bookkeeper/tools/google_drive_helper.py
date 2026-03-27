"""
Google Drive Helper Utilities
Handles all Google Drive API interactions for Taters bookkeeping automation
"""

import os
import pickle
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.api_core.exceptions import GoogleAPICallError
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Google Drive & Sheets API scopes
SCOPES = [
    'https://www.googleapis.com/auth/drive',
    'https://www.googleapis.com/auth/spreadsheets'
]

class GoogleDriveHelper:
    """Helper class for Google Drive operations"""
    
    def __init__(self, credentials_file='credentials.json', token_file='token.json'):
        """
        Initialize Google Drive client
        
        Args:
            credentials_file: Path to OAuth 2.0 credentials JSON
            token_file: Path to store user token for future use
        """
        self.credentials_file = credentials_file
        self.token_file = token_file
        self.service = self._authenticate()
    
    def _authenticate(self):
        """Authenticate with Google Drive API"""
        creds = None
        
        # Load existing token if available
        if os.path.exists(self.token_file):
            with open(self.token_file, 'rb') as token:
                creds = pickle.load(token)
        
        # If no valid credentials, request new ones
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(
                    self.credentials_file, SCOPES)
                creds = flow.run_local_server(port=0)
            
            # Save token for future use
            with open(self.token_file, 'wb') as token:
                pickle.dump(creds, token)
        
        try:
            service = build('drive', 'v3', credentials=creds)
            logger.info("Successfully authenticated with Google Drive")
            return service
        except Exception as e:
            logger.error(f"Authentication failed: {e}")
            raise
    
    def create_folder(self, folder_name, parent_folder_id=None):
        """
        Create a folder in Google Drive
        
        Args:
            folder_name: Name of the folder to create
            parent_folder_id: ID of parent folder (None for root)
            
        Returns:
            Folder ID
        """
        try:
            file_metadata = {
                'name': folder_name,
                'mimeType': 'application/vnd.google-apps.folder'
            }
            
            if parent_folder_id:
                file_metadata['parents'] = [parent_folder_id]
            
            folder = self.service.files().create(
                body=file_metadata,
                fields='id'
            ).execute()
            
            folder_id = folder.get('id')
            logger.info(f"Created folder: {folder_name} (ID: {folder_id})")
            return folder_id
        
        except Exception as e:
            logger.error(f"Error creating folder: {e}")
            raise
    
    def find_folder_by_name(self, folder_name, parent_folder_id=None):
        """Find a folder by name and return its ID"""
        try:
            query = f"name='{folder_name}' and mimeType='application/vnd.google-apps.folder' and trashed=false"
            
            if parent_folder_id:
                query += f" and '{parent_folder_id}' in parents"
            
            results = self.service.files().list(
                q=query,
                spaces='drive',
                fields='files(id, name)',
                pageSize=1
            ).execute()
            
            files = results.get('files', [])
            if files:
                folder_id = files[0]['id']
                logger.info(f"Found folder: {folder_name} (ID: {folder_id})")
                return folder_id
            else:
                logger.warning(f"Folder not found: {folder_name}")
                return None
        
        except Exception as e:
            logger.error(f"Error finding folder: {e}")
            raise
    
    def ensure_folder_structure(self, parent_id, folder_path):
        """
        Ensure a folder structure exists, creating folders as needed
        
        Args:
            parent_id: ID of parent folder
            folder_path: Path like "invoices/2026-Q1"
            
        Returns:
            Final folder ID
        """
        try:
            folders = folder_path.split('/')
            current_parent_id = parent_id
            
            for folder_name in folders:
                folder_id = self.find_folder_by_name(folder_name, current_parent_id)
                if not folder_id:
                    folder_id = self.create_folder(folder_name, current_parent_id)
                current_parent_id = folder_id
            
            logger.info(f"Ensured folder structure: {folder_path}")
            return current_parent_id
        
        except Exception as e:
            logger.error(f"Error ensuring folder structure: {e}")
            raise
    
    def upload_file(self, file_path, folder_id, file_name=None):
        """
        Upload a file to Google Drive
        
        Args:
            file_path: Local path to file
            folder_id: ID of destination folder
            file_name: Name for file in Google Drive (default: uses local name)
            
        Returns:
            File ID and shareable link
        """
        try:
            if not os.path.exists(file_path):
                raise FileNotFoundError(f"File not found: {file_path}")
            
            if file_name is None:
                file_name = os.path.basename(file_path)
            
            file_metadata = {
                'name': file_name,
                'parents': [folder_id]
            }
            
            # Detect MIME type based on file extension
            mime_type = self._get_mime_type(file_path)
            
            media = MediaFileUpload(file_path, mimetype=mime_type)
            
            file = self.service.files().create(
                body=file_metadata,
                media_body=media,
                fields='id, webViewLink'
            ).execute()
            
            file_id = file.get('id')
            shareable_link = file.get('webViewLink')
            
            logger.info(f"Uploaded file: {file_name} (ID: {file_id})")
            return file_id, shareable_link
        
        except Exception as e:
            logger.error(f"Error uploading file: {e}")
            raise
    
    def _get_mime_type(self, file_path):
        """Determine MIME type based on file extension"""
        ext = os.path.splitext(file_path)[1].lower()
        mime_types = {
            '.pdf': 'application/pdf',
            '.xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            '.xls': 'application/vnd.ms-excel',
            '.csv': 'text/csv',
            '.txt': 'text/plain',
            '.png': 'image/png',
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.gif': 'image/gif',
        }
        return mime_types.get(ext, 'application/octet-stream')
    
    def get_shareable_link(self, file_id):
        """Get shareable link for a file"""
        try:
            file = self.service.files().get(
                fileId=file_id,
                fields='webViewLink'
            ).execute()
            
            link = file.get('webViewLink')
            logger.info(f"Retrieved shareable link for file {file_id}")
            return link
        
        except Exception as e:
            logger.error(f"Error getting shareable link: {e}")
            raise
    
    def delete_file(self, file_id):
        """Delete a file from Google Drive"""
        try:
            self.service.files().delete(fileId=file_id).execute()
            logger.info(f"Deleted file: {file_id}")
        except Exception as e:
            logger.error(f"Error deleting file: {e}")
            raise

if __name__ == "__main__":
    # Test authentication
    try:
        helper = GoogleDriveHelper()
        print("✓ Google Drive authentication successful")
    except Exception as e:
        print(f"✗ Authentication failed: {e}")
