import cv2
import numpy as np
from mtcnn import MTCNN
from facenet_pytorch import InceptionResnetV1
import torch
from PIL import Image
import io
import base64
import os

# Initialize face detector and face recognition model
detector = MTCNN()
model = InceptionResnetV1(pretrained='vggface2').eval()

def detect_face(image):
    """
    Detect the first face in an image using MTCNN.
    Args:
        image: NumPy array representing the image (BGR or RGB format)
    Returns:
        tuple: (face_box, face_img) where face_box is [x, y, w, h] and face_img is the cropped face,
               or (None, None) if no face is detected
    """
    try:
        # Ensure image is in RGB format (convert from BGR if needed)
        if len(image.shape) == 3 and image.shape[2] == 3:
            image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        else:
            image_rgb = image

        # Resize image if too large
        max_size = 1024
        height, width = image_rgb.shape[:2]
        if max(height, width) > max_size:
            scale = max_size / max(height, width)
            image_rgb = cv2.resize(image_rgb, (int(width * scale), int(height * scale)))

        # Detect faces with lower confidence threshold
        faces = detector.detect_faces(image_rgb)
        if not faces:
            print("No faces detected in the image")
            return None, None
        
        # Use the first detected face
        face = faces[0]
        x, y, w, h = face['box']
        
        # Add padding around the face
        padding = 20
        x = max(0, x - padding)
        y = max(0, y - padding)
        w = min(image_rgb.shape[1] - x, w + 2 * padding)
        h = min(image_rgb.shape[0] - y, h + 2 * padding)
        
        face_img = image_rgb[y:y+h, x:x+w]
        
        # Ensure face image is not empty
        if face_img.size == 0:
            print("Empty face image after cropping")
            return None, None
            
        return face['box'], face_img
    except Exception as e:
        print(f"Error in face detection: {str(e)}")
        return None, None

def get_face_embedding(face_img):
    """
    Generate a 512D embedding from a face image using FaceNet.
    Args:
        face_img: NumPy array of the cropped face (RGB format)
    Returns:
        list: 512D embedding as a list, or None if processing fails
    """
    try:
        # Convert to PIL Image and preprocess
        face_pil = Image.fromarray(face_img)
        
        # Ensure face image is square
        size = min(face_pil.size)
        face_pil = face_pil.crop((0, 0, size, size))
        
        # Resize to required size
        face_pil = face_pil.resize((160, 160))
        
        # Convert to numpy array and normalize
        face_array = np.array(face_pil).astype(np.float32) / 255.0
        
        # Ensure correct shape and type
        if face_array.shape != (160, 160, 3):
            print(f"Invalid face array shape: {face_array.shape}")
            return None
            
        # Convert to tensor
        face_tensor = torch.from_numpy(face_array).permute(2, 0, 1).unsqueeze(0)
        
        # Generate embedding
        with torch.no_grad():
            embedding = model(face_tensor).detach().numpy()
        
        return embedding[0].tolist()
    except Exception as e:
        print(f"Error in embedding generation: {str(e)}")
        return None

def compare_faces(embedding1, embedding2, threshold=0.6):
    """
    Compare two face embeddings using cosine similarity.
    Args:
        embedding1: First face embedding (list or numpy array)
        embedding2: Second face embedding (list or numpy array)
        threshold: Minimum similarity score for a match (default: 0.6)
    Returns:
        tuple: (is_match, similarity_score) where is_match is a boolean and similarity_score is a float
    """
    try:
        # Ensure both embeddings are numpy arrays
        emb1 = np.array(embedding1, dtype=np.float32)
        emb2 = np.array(embedding2, dtype=np.float32)
        
        # Ensure embeddings are 1D arrays
        emb1 = emb1.flatten()
        emb2 = emb2.flatten()
        
        # Calculate cosine similarity
        similarity = np.dot(emb1, emb2) / (np.linalg.norm(emb1) * np.linalg.norm(emb2))
        
        # Handle potential NaN values
        if np.isnan(similarity):
            print("NaN similarity score detected")
            return False, 0.0
        
        print(f"Similarity score: {similarity:.4f}")
        return similarity >= threshold, similarity
    except Exception as e:
        print(f"Error in face comparison: {str(e)}")
        return False, 0.0

def process_image(image_data):
    """
    Process a base64-encoded image to detect a face and generate its embedding.
    Args:
        image_data: Base64-encoded image string
    Returns:
        tuple: (face_box, embedding) where face_box is [x, y, w, h] and embedding is a 512D vector,
               or (None, None) if processing fails
    """
    try:
        # Decode base64 image
        if isinstance(image_data, str):
            if image_data.startswith('data:image'):
                image_data = image_data.split(',')[1]
            image_bytes = base64.b64decode(image_data)
        else:
            image_bytes = image_data

        # Convert to numpy array
        nparr = np.frombuffer(image_bytes, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if image is None:
            print("Failed to decode image")
            return None, None

        # Detect face
        face_box, face_img = detect_face(image)
        if face_box is None or face_img is None:
            print("No face detected in the image")
            return None, None

        # Generate embedding
        embedding = get_face_embedding(face_img)
        if embedding is None:
            print("Failed to generate face embedding")
            return None, None

        return face_box, embedding
    except Exception as e:
        print(f"Error processing image: {str(e)}")
        return None, None