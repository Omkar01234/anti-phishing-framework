from PIL import Image
import numpy as np
import random
import hashlib

def split_image(secret_image_path):
    """
    Splits a secret image into two shares using a (2,2) visual cryptography scheme.
    """
    try:
        img = Image.open(secret_image_path).convert('1')
    except IOError:
        print(f"Error: Cannot open image at {secret_image_path}")
        return None, None

    img_array = np.array(img, dtype=np.uint8)
    height, width = img_array.shape

    share1 = np.zeros((height * 2, width * 2), dtype=np.uint8)
    share2 = np.zeros((height * 2, width * 2), dtype=np.uint8)

    for i in range(height):
        for j in range(width):
            pixel = img_array[i, j]
            pattern = random.randint(0, 1)

            # Subpixel patterns for a (2,2) scheme
            # For a white pixel, the subpixels in the shares are complementary
            # For a black pixel, the subpixels are the same
            if pixel == 255:  # White pixel
                if pattern == 0:
                    share1[i*2:(i*2)+2, j*2:(j*2)+2] = [[255, 0], [0, 255]]
                    share2[i*2:(i*2)+2, j*2:(j*2)+2] = [[0, 255], [255, 0]]
                else:
                    share1[i*2:(i*2)+2, j*2:(j*2)+2] = [[0, 255], [255, 0]]
                    share2[i*2:(i*2)+2, j*2:(j*2)+2] = [[255, 0], [0, 255]]
            else:  # Black pixel
                if pattern == 0:
                    share1[i*2:(i*2)+2, j*2:(j*2)+2] = [[255, 0], [0, 255]]
                    share2[i*2:(i*2)+2, j*2:(j*2)+2] = [[255, 0], [0, 255]]
                else:
                    share1[i*2:(i*2)+2, j*2:(j*2)+2] = [[0, 255], [255, 0]]
                    share2[i*2:(i*2)+2, j*2:(j*2)+2] = [[0, 255], [255, 0]]

    share1_img = Image.fromarray(share1)
    share2_img = Image.fromarray(share2)

    return share1_img, share2_img

def reconstruct_image(share1_img, share2_img):
    """
    Reconstructs the secret image by overlaying two shares.
    """
    share1_array = np.array(share1_img, dtype=np.uint8)
    share2_array = np.array(share2_img, dtype=np.uint8)

    # The reconstructed image is the bitwise AND of the two shares
    reconstructed_array = np.bitwise_and(share1_array, share2_array)
    reconstructed_img = Image.fromarray(reconstructed_array)

    return reconstructed_img

def generate_mask(token, dims):
    """
    Generates a deterministic mask from a session token.
    """
    hasher = hashlib.sha256()
    hasher.update(token.encode('utf-8'))
    seed = int.from_bytes(hasher.digest(), 'big')

    rng = np.random.RandomState(seed)
    mask = rng.randint(0, 256, size=dims, dtype=np.uint8)

    return mask
