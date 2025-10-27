from flask import Flask, request, jsonify, send_file
from PIL import Image
import io, os

app = Flask(__name__)

def get_image_size_kb(image_bytes):
    return len(image_bytes) / 1024  # convert bytes to KB

def compress_to_target_size(image, target_kb):
    # Convert PNG to RGB if needed
    if image.format == 'PNG':
        image = image.convert('RGB')
    
    # Binary search between quality 5 and 95
    low, high = 5, 95
    best_bytes = None
    while low <= high:
        mid = (low + high) // 2
        img_bytes = io.BytesIO()
        image.save(img_bytes, format='JPEG', quality=mid, optimize=True)
        size_kb = get_image_size_kb(img_bytes.getvalue())

        if size_kb <= target_kb:
            best_bytes = img_bytes.getvalue()
            low = mid + 1  # try higher quality
        else:
            high = mid - 1  # try lower quality

    return best_bytes

@app.route('/compress', methods=['POST'])
def compress_image():
    if 'image' not in request.files:
        return jsonify({"error": "No image uploaded"}), 400
    if 'target_size' not in request.form:
        return jsonify({"error": "No target size provided"}), 400

    image_file = request.files['image']
    target_kb = float(request.form['target_size'])

    try:
        # Open image
        img = Image.open(image_file)
        img_format = img.format

        # Original size
        original_bytes = io.BytesIO()
        img.save(original_bytes, format=img_format, optimize=True)
        original_kb = get_image_size_kb(original_bytes.getvalue())

        # Compress to target size
        compressed_bytes = compress_to_target_size(img, target_kb)
        if compressed_bytes is None:
            return jsonify({"error": "Unable to reach target size."}), 500

        # Save compressed image to memory
        output = io.BytesIO(compressed_bytes)
        compressed_kb = get_image_size_kb(compressed_bytes)

        # JSON metadata
        info = {
            "original_size_kb": round(original_kb, 2),
            "compressed_size_kb": round(compressed_kb, 2),
            "target_size_kb": target_kb,
            "compression_ratio": f"{(compressed_kb / original_kb) * 100:.1f}%",
            "status": "success"
        }

        # Return JSON + image
        response = send_file(
            output,
            mimetype='image/jpeg',
            as_attachment=True,
            download_name=f"compressed_{image_file.filename.split('.')[0]}.jpg"
        )

        response.headers['X-Compression-Info'] = str(info)
        return response

    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == '__main__':
    app.run(debug=True)
