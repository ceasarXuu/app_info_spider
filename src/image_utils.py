import requests
import hashlib
import os
from PIL import Image
import io
from .utils import get_random_header, random_sleep

def download_image(url):
    """
    Download image from URL and return bytes.
    Returns None if download fails.
    """
    try:
        # Check if we should sleep slightly?
        random_sleep(0.5, 1.5)
        response = requests.get(url, headers=get_random_header(), timeout=10)
        response.raise_for_status()
        return response.content
    except Exception as e:
        print(f"Error downloading {url}: {e}")
        return None

def get_image_hash(image_bytes):
    """
    Calculate SHA256 hash of image bytes.
    """
    if not image_bytes:
        return None
    return hashlib.sha256(image_bytes).hexdigest()

def save_icon(image_bytes, store, app_id, icon_hash, output_root):
    """
    Save image bytes to output_root/icons/{store}/{app_id}/{icon_hash}.png
    Returns the relative path to the icon.
    """
    if not image_bytes or not icon_hash:
        return None
    
    # Structure: icons/ios/12345/abcde...png
    # This avoids too many files in one folder and organizes by app
    
    # However, PRD suggested storing by hash to avoid dupes across apps?
    # PRD said: "store/app_id/icon_hash.png" -> This implies app-centric storage.
    # PRD also said: "icon_hash 用于：去重（同图多 URL）"
    # If we store by app_id, we might duplicate files if two apps share the same icon (unlikely)
    # But wait, PRD Point 3: "对象存储落盘：以 store/app_id/icon_hash.png 命名"
    # So we follow that structure.
    
    relative_dir = os.path.join('icons', store, app_id)
    full_dir = os.path.join(output_root, relative_dir)
    os.makedirs(full_dir, exist_ok=True)
    
    filename = f"{icon_hash}.png" # We assume png for simplicity, or we could detect mime.
    # Most app icons are png/jpg. PRD mentions "icon_hash.png".
    
    file_path = os.path.join(full_dir, filename)
    
    if os.path.exists(file_path):
        # Already saved
        # Check thumbnail
        _save_thumbnail(file_path, full_dir, filename, 128)
        return os.path.join(relative_dir, filename)
        
    try:
        with open(file_path, 'wb') as f:
            f.write(image_bytes)
            
        # Generate Thumbnail
        _save_thumbnail(file_path, full_dir, filename, 128)
        
        return os.path.join(relative_dir, filename)
    except Exception as e:
        print(f"Error saving image {file_path}: {e}")
        return None

def _save_thumbnail(original_path, full_dir, filename, size=128):
    """
    Helper to save a resized thumbnail.
    Saves to same directory with _small suffix (e.g. hash_small.png).
    """
    name, ext = os.path.splitext(filename)
    thumb_filename = f"{name}_small{ext}"
    thumb_path = os.path.join(full_dir, thumb_filename)
    
    if os.path.exists(thumb_path):
        return

    try:
        with Image.open(original_path) as img:
            img.thumbnail((size, size))
            img.save(thumb_path)
    except Exception as e:
        print(f"Error creating thumbnail for {filename}: {e}")
