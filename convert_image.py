import base64

def encode_image(image_path):
    with open(image_path, "rb") as image_file:
        encoded_string = base64.b64encode(image_file.read()).decode('utf-8')
    return encoded_string

image_path = "static/img/banner.png"
encoded_string = encode_image(image_path)
print(encoded_string)
