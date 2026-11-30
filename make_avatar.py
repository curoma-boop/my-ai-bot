from PIL import Image, ImageDraw, ImageFilter

SIZE = 1024
image = Image.new("RGB", (SIZE, SIZE), "#101A3A")
draw = ImageDraw.Draw(image)

for y in range(SIZE):
    t = y / (SIZE - 1)
    color = (16, int(26 + 100 * t), int(58 + 28 * t))
    draw.line((0, y, SIZE, y), fill=color)

draw.ellipse((60, 60, 300, 300), fill="#5DE1E6", outline=None)
draw.ellipse((660, 650, 1040, 1030), fill="#7B61FF", outline=None)

shadow = Image.new("RGBA", image.size, (0, 0, 0, 0))
sd = ImageDraw.Draw(shadow)
sd.rounded_rectangle((200, 230, 824, 730), radius=160, fill=(0, 0, 0, 110))
shadow = shadow.filter(ImageFilter.GaussianBlur(24))
image = Image.alpha_composite(image.convert("RGBA"), shadow)
draw = ImageDraw.Draw(image)

draw.line((512, 175, 512, 117), fill="#A6DDE8", width=28)
draw.ellipse((484, 64, 540, 120), fill="#FFCE56")

draw.rounded_rectangle((220, 245, 804, 710), radius=150, fill="#C9EFF5", outline="#6AC6D3", width=18)
draw.rounded_rectangle((275, 350, 749, 585), radius=90, fill="#102044")

for x in (400, 624):
    draw.ellipse((x - 42, 426, x + 42, 510), fill="#5DE1E6")
    draw.ellipse((x - 24, 438, x - 2, 460), fill="#FFFFFF")

draw.arc((420, 575, 604, 670), 15, 165, fill="#102044", width=22)
draw.line((220, 430, 148, 430), fill="#A6DDE8", width=28)
draw.line((804, 430, 876, 430), fill="#A6DDE8", width=28)
draw.ellipse((108, 408, 152, 452), fill="#FFCE56")
draw.ellipse((872, 408, 916, 452), fill="#FFCE56")
draw.line((315, 730, 315, 805), fill="#A6DDE8", width=32)
draw.line((709, 730, 709, 805), fill="#A6DDE8", width=32)
draw.line((260, 805, 370, 805), fill="#5DE1E6", width=28)
draw.line((654, 805, 764, 805), fill="#5DE1E6", width=28)

image.convert("RGB").save("avatar.png", "PNG", optimize=True)
