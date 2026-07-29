from PIL import Image, ImageDraw, ImageFont, ImageFilter
import random
import io
from aiogram.types import BufferedInputFile

def generate_captcha():
    width, height = 340, 160
    # پس‌زمینه مشکی عمیق گلکسی
    image = Image.new('RGB', (width, height), color=(5, 5, 15))
    draw = ImageDraw.Draw(image)

    # افکت ستاره و گلکسی
    for _ in range(120):
        x = random.randint(0, width)
        y = random.randint(0, height)
        size = random.randint(1, 3)
        draw.ellipse((x, y, x+size, y+size), fill=(255, 255, 255))

    # تولید کد ۶ کاراکتری
    chars = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    captcha_text = ''.join(random.choices(chars, k=6))

    # فونت بزرگ
    try:
        font = ImageFont.truetype("arial.ttf", 58)
    except:
        font = ImageFont.load_default()

    # سایه نئون
    for offset in [(2,2), (-2,-2), (3,0)]:
        draw.text((55 + offset[0], 45 + offset[1]), captcha_text, 
                 fill=(0, 255, 200), font=font)

    # متن اصلی نئون
    draw.text((55, 45), captcha_text, fill=(0, 255, 255), font=font)

    # خط نئون زیرین
    draw.line((40, 115, 300, 115), fill=(0, 200, 255), width=4)

    # بلور ملایم برای حس لوکس
    image = image.filter(ImageFilter.GaussianBlur(radius=1.2))

    # ذخیره
    img_byte_arr = io.BytesIO()
    image.save(img_byte_arr, format='PNG')
    img_byte_arr.seek(0)

    return captcha_text, BufferedInputFile(img_byte_arr.getvalue(), filename="neon_captcha.png")