document.getElementById('verify-btn').addEventListener('click', async () => {
    const statusMessage = document.getElementById('status-message');
    statusMessage.textContent = 'Verifying...';
    statusMessage.className = 'status';

    try {
        // --- Step 1: Fetch the expected session token ---
        const tokenResponse = await fetch('/get-token');
        const { token: expectedToken } = await tokenResponse.json();

        // --- Step 2: Fetch the stego image from the server ---
        const response = await fetch(`/auth/stego?t=${new Date().getTime()}`);
        if (!response.ok) {
            throw new Error(`Failed to fetch stego image: ${response.statusText}`);
        }
        const blob = await response.blob();
        const stegoImg = new Image();
        stegoImg.crossOrigin = "Anonymous";
        stegoImg.src = URL.createObjectURL(blob);

        stegoImg.onload = () => {
            document.getElementById('stego-img').src = stegoImg.src;
            // --- Step 3: Extract the token and dynamic Share-2 from the stego image ---
            const { sessionToken, share2Img: dynamicShare2Img } = extractData(stegoImg);

            // --- Step 4: Verify the session token ---
            if (sessionToken !== expectedToken) {
                updateStatus('Phishing attempt detected! Session token mismatch.', false);
                return;
            }

            // --- Step 5: Reconstruct the original Share-2 ---
            const share1Img = document.getElementById('share1-img');
            const shareDims = { width: share1Img.width * 2, height: share1Img.height * 2 };
            const mask = generateMask(sessionToken, shareDims);
            const share2Canvas = document.createElement('canvas');
            share2Canvas.width = shareDims.width;
            share2Canvas.height = shareDims.height;
            const share2Ctx = share2Canvas.getContext('2d');

            const dynamicShare2Ctx = dynamicShare2Img.getContext('2d');
            const dynamicShare2ImageData = dynamicShare2Ctx.getImageData(0, 0, shareDims.width, shareDims.height).data;

            const share2ImageData = share2Ctx.createImageData(shareDims.width, shareDims.height);
            for (let i = 0; i < share2ImageData.data.length; i += 4) {
                const dynamicPixel = dynamicShare2ImageData[i];
                const maskPixel = mask[i / 4];
                const originalPixel = dynamicPixel ^ maskPixel;

                share2ImageData.data[i] = originalPixel;
                share2ImageData.data[i + 1] = originalPixel;
                share2ImageData.data[i + 2] = originalPixel;
                share2ImageData.data[i + 3] = 255;
            }
            share2Ctx.putImageData(share2ImageData, 0, 0);


            // --- Step 6: Reconstruct the secret ---
            const reconstructedCanvas = document.getElementById('reconstructed-canvas');
            reconstruct(share1Img, share2Canvas, reconstructedCanvas);

            // --- Step 7: Update the status message ---
            updateStatus('Website is authentic!', true);
        };

        stegoImg.onerror = (e) => {
            updateStatus('Error loading the stego image.', false);
            console.error('Stego image loading error:', e);
        };

    } catch (error) {
        updateStatus('An error occurred during verification.', false);
        console.error('Verification failed:', error);
    }
});

function generateMask(token, dims) {
    const hash = CryptoJS.SHA256(token).toString(CryptoJS.enc.Hex);
    const seed = parseInt(hash.substring(0, 16), 16);

    // Simple PRNG (Linear Congruential Generator)
    let state = seed;
    const mask = new Uint8Array(dims.width * dims.height);
    for (let i = 0; i < mask.length; i++) {
        state = (state * 1103515245 + 12345) % 2**31;
        mask[i] = (state >> 16) & 0xFF;
    }

    return mask;
}


function extractData(stegoImg) {
    const canvas = document.createElement('canvas');
    const ctx = canvas.getContext('2d');
    canvas.width = stegoImg.width;
    canvas.height = stegoImg.height;
    ctx.drawImage(stegoImg, 0, 0);

    const imageData = ctx.getImageData(0, 0, canvas.width, canvas.height).data;
    let binaryData = '';

    for (let i = 0; i < imageData.length; i += 4) {
        binaryData += (imageData[i] & 1).toString();     // Red
        binaryData += (imageData[i + 1] & 1).toString(); // Green
        binaryData += (imageData[i + 2] & 1).toString(); // Blue
    }

    const delimiter = '1111111111111111';
    const delimiterIndex = binaryData.indexOf(delimiter);

    if (delimiterIndex === -1) {
        throw new Error('Delimiter not found in the stego image.');
    }

    const tokenBinary = binaryData.substring(0, delimiterIndex);
    const shareBinary = binaryData.substring(delimiterIndex + delimiter.length);

    let sessionToken = '';
    for (let i = 0; i < tokenBinary.length; i += 8) {
        const byte = tokenBinary.substring(i, i + 8);
        sessionToken += String.fromCharCode(parseInt(byte, 2));
    }

    // Since Share-1 and Share-2 have the same dimensions, we can get them from the visible share
    const share1Img = document.getElementById('share1-img');
    const shareWidth = share1Img.width * 2;
    const shareHeight = share1Img.height * 2;

    const shareCanvas = document.createElement('canvas');
    shareCanvas.width = shareWidth;
    shareCanvas.height = shareHeight;
    const shareCtx = shareCanvas.getContext('2d');
    const shareImageData = shareCtx.createImageData(shareWidth, shareHeight);

    for (let i = 0; i < shareWidth * shareHeight; i++) {
        const pixelValue = shareBinary[i] === '1' ? 255 : 0;
        shareImageData.data[i * 4] = pixelValue;
        shareImageData.data[i * 4 + 1] = pixelValue;
        shareImageData.data[i * 4 + 2] = pixelValue;
        shareImageData.data[i * 4 + 3] = 255; // Alpha
    }

    shareCtx.putImageData(shareImageData, 0, 0);

    return { sessionToken, share2Img: shareCanvas };
}

function reconstruct(share1Img, share2Canvas, reconstructedCanvas) {
    reconstructedCanvas.width = share2Canvas.width;
    reconstructedCanvas.height = share2Canvas.height;

    const ctx1 = document.createElement('canvas').getContext('2d');
    ctx1.canvas.width = share1Img.width;
    ctx1.canvas.height = share1Img.height;
    ctx1.drawImage(share1Img, 0, 0);
    const share1Data = ctx1.getImageData(0, 0, share1Img.width, share1Img.height).data;

    const ctx2 = share2Canvas.getContext('2d');
    const share2Data = ctx2.getImageData(0, 0, share2Canvas.width, share2Canvas.height).data;

    const reconstructedCtx = reconstructedCanvas.getContext('2d');
    const reconstructedImageData = reconstructedCtx.createImageData(reconstructedCanvas.width, reconstructedCanvas.height);

    for (let i = 0; i < reconstructedImageData.data.length; i += 4) {
        const pixel1 = share1Data[i] > 0 ? 1 : 0;
        const pixel2 = share2Data[i] > 0 ? 1 : 0;
        const reconstructedPixel = (pixel1 & pixel2) * 255;

        reconstructedImageData.data[i] = reconstructedPixel;
        reconstructedImageData.data[i + 1] = reconstructedPixel;
        reconstructedImageData.data[i + 2] = reconstructedPixel;
        reconstructedImageData.data[i + 3] = 255;
    }

    reconstructedCtx.putImageData(reconstructedImageData, 0, 0);
}

function updateStatus(message, isSuccess) {
    const statusMessage = document.getElementById('status-message');
    statusMessage.textContent = message;
    statusMessage.className = `status ${isSuccess ? 'success' : 'error'}`;
}
