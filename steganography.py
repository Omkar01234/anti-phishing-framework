from PIL import Image
import numpy as np

def embed(cover_image_path, share2_img, session_token, logger):
    """
    Embeds Share-2 and a session token into a cover image using LSB steganography.
    """
    try:
        cover_img = Image.open(cover_image_path).convert('RGB')
    except IOError:
        logger.error(f"Error: Cannot open image at {cover_image_path}")
        raise ValueError(f"Could not open cover image at {cover_image_path}")

    try:
        # Convert session token to a binary string and add a delimiter
        token_binary = ''.join(format(ord(char), '08b') for char in session_token)
        delimiter = '1111111111111111'  # 16 bits of 1s

        # Convert Share-2 to a binary string
        share2_array = np.array(share2_img.convert('L'), dtype=np.uint8)
        share2_flat = share2_array.flatten()
        share2_binary = ''.join(['1' if pixel > 0 else '0' for pixel in share2_flat])

        # Combine token, delimiter, and share data into a single payload
        payload = token_binary + delimiter + share2_binary

        # Check if the cover image is large enough to hold the payload
        width, height = cover_img.size
        if len(payload) > width * height * 3:
            raise ValueError("Cover image is not large enough to hold the payload.")

        # Embed the payload into the cover image
        data_index = 0
        img_data = np.array(cover_img)

        for i in range(height):
            for j in range(width):
                pixel = img_data[i, j]
                for k in range(3):  # R, G, B channels
                    if data_index < len(payload):
                        # Modify the LSB of the color channel
                        pixel[k] = (pixel[k] & 0xFE) | int(payload[data_index])
                        data_index += 1
                img_data[i, j] = pixel

        stego_img = Image.fromarray(img_data)
        return stego_img
    except Exception as e:
        logger.error(f"Error during embedding: {e}")
        raise e

def extract(stego_img, share_dims):
    """
    Extracts the session token and Share-2 from a stego image.
    """
    img_data = np.array(stego_img)
    height, width, _ = img_data.shape
    binary_data = ""

    # Extract LSBs from all pixels
    for i in range(height):
        for j in range(width):
            for k in range(3):
                binary_data += str(img_data[i, j][k] & 1)

    # Find the delimiter
    delimiter = '1111111111111111'
    delimiter_index = binary_data.find(delimiter)
    if delimiter_index == -1:
        raise ValueError("Delimiter not found in the stego image.")

    # Extract the session token and share data
    token_binary = binary_data[:delimiter_index]
    share_binary = binary_data[delimiter_index + len(delimiter):]

    # Convert binary token to string
    session_token = ""
    for i in range(0, len(token_binary), 8):
        byte = token_binary[i:i+8]
        session_token += chr(int(byte, 2))

    # Reconstruct Share-2
    share_height, share_width = share_dims
    share_flat = np.array([255 if bit == '1' else 0 for bit in share_binary[:share_width*share_height]])

    if len(share_flat) < share_width * share_height:
        raise ValueError("Not enough data to reconstruct the share.")

    share_array = share_flat.reshape(share_dims)
    share2_img = Image.fromarray(share_array.astype(np.uint8))

    return session_token, share2_img
