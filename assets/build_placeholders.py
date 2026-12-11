"""외부 파일 없이 임시 WebP와 PNG 18장을 만드는 도구."""

from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent
SIZE = (960, 540)


def room(level, changed=False, ending=False):
    """공간 번호와 변형을 받아 같은 카메라 구도의 임시 장면을 그린다."""
    wall, floor, light, dark = (
        ("#C5B76F", "#807653", "#E4E3CB", "#292B20"),
        ("#C4A5AA", "#806957", "#D8C8B4", "#252330"),
        ("#DFE9E6", "#76BDBB", "#DFE9E6", "#203D42"),
    )[level]
    canvas = Image.new("RGB", SIZE, dark)
    d = ImageDraw.Draw(canvas)
    d.polygon([(0, 0), (960, 0), (690, 112), (280, 112)], fill=light)
    d.polygon([(0, 0), (280, 112), (280, 334), (0, 540)], fill=wall)
    d.polygon([(960, 0), (690, 112), (690, 334), (960, 540)], fill=wall)
    d.rectangle((280, 112, 690, 334), fill=wall, outline=dark, width=2)
    d.polygon([(0, 540), (280, 334), (690, 334), (960, 540)], fill=floor)
    d.line([(0, 540), (280, 334), (690, 334), (960, 540)], fill=dark, width=3)
    d.line([(0, 0), (280, 112), (690, 112), (960, 0)], fill=dark, width=2)
    if level == 0:
        for x in range(24, 960, 26):
            y0 = min(112, x * 112 / 280, (960 - x) * 112 / 270)
            y1 = min(540, 334 + max(0, 280 - x) * .74 + max(0, x - 690) * .76)
            d.line((x, y0, x, y1), fill="#B5A765")
        for inset in (0, 28, 47, 60):
            d.rectangle((320 + inset, 140 + inset // 3, 431 - inset // 2, 334 - inset // 2),
                        fill="#655A39" if inset == 0 else "#A89B5E", outline=dark, width=2)
        d.polygon([(425, 65), (555, 65), (530, 92), (454, 92)], fill="#FFFEE0", outline="#676348", width=3)
        d.polygon([(211, 346), (253, 344), (265, 364), (221, 370)], fill="#DDD0A2")
        d.polygon([(686, 370), (727, 356), (758, 383), (714, 398)], fill="#393021", outline="#D7C8A0", width=4)
        for x in range(758, 786, 8):
            d.line((x, 234, x - 8, 257), fill="#61502E", width=2)
        if changed:
            d.rectangle((512, 156, 624, 334), fill="#423922", outline="#292B20", width=7)
            d.rectangle((530, 171, 606, 310), outline="#807148", width=3)
            d.ellipse((590, 249, 599, 258), fill="#D0C58A")
            d.rectangle((634, 224, 654, 253), fill="#292B20")
            d.rectangle((638, 229, 650, 236), fill="#829C76")
    elif level == 1:
        d.rectangle((676, 101, 784, 201), fill="#FADEC5" if ending else dark, outline="#4E3936", width=6)
        d.line((730, 105, 730, 198), fill="#806957", width=4)
        d.line((680, 151, 780, 151), fill="#806957", width=4)
        d.ellipse((248, 112, 310, 174), fill="#D8BB54", outline="#806957", width=3)
        d.ellipse((255, 119, 303, 167), fill="#E5E5DA")
        d.line((279, 126, 279, 143, 267, 151), fill=dark, width=3)
        d.rectangle((425, 159, 504, 220), fill="#806957", outline=dark, width=2)
        d.rectangle((433, 167, 496, 212), fill="#B8999D")
        if changed:
            d.rectangle((434, 168, 495, 211), fill="#A58D7D")
            d.rectangle((442, 184, 471, 208), fill="#D8C8B4")
            d.rectangle((479, 173, 490, 209), fill="#4B4137")
        d.polygon([(184, 279), (398, 270), (499, 411), (135, 441)], fill="#58463E")
        d.polygon([(189, 267), (397, 259), (479, 383), (149, 418)], fill="#D8C8B4")
        d.polygon([(189, 289), (410, 278), (479, 383), (149, 418)], fill="#AF8F94")
        d.ellipse((195, 268, 288, 299), fill="#E9DACA")
        d.rounded_rectangle((335, 312, 372, 349), radius=7, fill="#527DBB", outline=dark, width=2)
        d.rectangle((650, 319, 753, 379), fill="#604843", outline=dark, width=3)
        d.rounded_rectangle((650, 269, 754, 338), radius=12, fill=dark, outline="#806957", width=4)
        d.rounded_rectangle((658, 278, 735, 329), radius=8, fill="#527F82" if changed else "#AD5757")
        if changed:
            d.rectangle((661, 281, 732, 298), fill="#DFE9E6")
            d.arc((684, 283, 709, 321), 180, 360, fill=dark, width=3)
        d.polygon([(526, 417), (574, 407), (621, 429), (565, 449)], fill="#615044")
        d.line((574, 409, 565, 446), fill="#D8C8B4", width=3)
    else:
        for y in (130, 156, 186, 221, 263, 310):
            d.line((280, y, 690, y), fill="#ADBAB8", width=2)
        for x in range(290, 691, 40):
            d.line((x, 112, x, 334), fill="#ADBAB8", width=2)
        for x in (352, 455, 557):
            d.ellipse((x, 168, x + 81, 270), fill=dark)
            d.rectangle((x, 220, x + 81, 334), fill=dark)
        d.polygon([(55, 540), (308, 350), (650, 350), (910, 540)], fill="#427C80", outline=light, width=5)
        d.polygon([(96, 540), (319, 359), (639, 359), (861, 540)], fill=floor)
        for y in range(370, 541, 22):
            d.line((max(88, 310 - (y - 360) * 1.22), y, min(873, 644 + (y - 360) * 1.28), y), fill="#6BAEAD")
        for x, color in zip((182, 240, 298), ("#AD5757", "#527DBB", "#D8BB54")):
            d.rectangle((x - 19, 312, x + 19, 343), fill=color, outline=dark, width=2)
        d.rectangle((213, 177, 285, 211), fill="#426166", outline=dark, width=3)
        for x, color in zip((224, 246, 268), ("#AD5757", "#527DBB", "#D8BB54")):
            d.rectangle((x, 187, x + 12, 200), fill=color)
        d.rectangle((648, 151, 718, 238), fill="#AEC9C8", outline="#427C80", width=4)
        d.line((655, 224, 708, 166), fill=light, width=2)
        d.rectangle((718, 302, 761, 357), fill=dark, outline="#427C80", width=3)
        d.line((728, 325, 752, 325), fill=light, width=3)
        d.rectangle((82, 151, 153, 194), fill="#9BB4A5", outline=dark, width=2)
        if changed:
            d.rectangle((803, 178, 890, 380), fill="#172529", outline=dark, width=6)
            d.rectangle((817, 190, 876, 365), outline="#829C76", width=4)
    return canvas


def save_webp(image, name, size):
    """임시 이미지를 지정된 크기의 로컬 WebP로 저장한다."""
    path = ROOT / name
    path.parent.mkdir(parents=True, exist_ok=True)
    image.resize(size, Image.Resampling.LANCZOS).save(path, quality=86)


def crop(scene, x, y):
    """배경의 상대 좌표 주변을 정사각형으로 잘라 확대용 이미지를 반환한다."""
    half = 100
    x = max(half, min(scene.width - half, int(x * scene.width)))
    y = max(half, min(scene.height - half, int(y * scene.height)))
    return scene.crop((x - half, y - half, x + half, y + half))


def main():
    """PRD의 18개 이미지 경로를 채운다."""
    scenes = [room(level) for level in range(3)]
    for level, scene in enumerate(scenes):
        save_webp(scene, f"backgrounds/level_{level:02}.webp", (1920, 1080))
        save_webp(room(level, changed=True), f"backgrounds/level_{level:02}_changed.webp", (1920, 1080))
    save_webp(scenes[0], "backgrounds/title.webp", (1920, 1080))
    save_webp(room(1, ending=True), "endings/ending_success.webp", (1920, 1080))
    save_webp(ImageChops.multiply(scenes[0], Image.new("RGB", SIZE, "#54564C")), "endings/ending_failure.webp", (1920, 1080))
    for name, level, x, y in (
        ("symbol_note", 0, .25, .66), ("diary", 1, .60, .80), ("color_toys", 1, .37, .62),
        ("clock", 1, .29, .26), ("tv_screen", 1, .73, .58), ("pool_tiles", 2, .25, .61), ("mirror", 2, .71, .36),
    ):
        save_webp(crop(scenes[level], x, y), f"clues/{name}.webp", (1024, 1024))
    photo = room(1)
    d = ImageDraw.Draw(photo)
    d.ellipse((248, 112, 310, 174), fill="#E5E5DA", outline="#806957", width=3)
    d.line((279, 126, 279, 143, 267, 151), fill="#252330", width=3)
    d.rounded_rectangle((335, 312, 372, 349), radius=7, fill="#AD5757")
    d.rounded_rectangle((658, 278, 735, 329), radius=8, fill="#829C76")
    d.rectangle((536, 161, 618, 335), fill="#4F423F", outline="#2F2625", width=5)
    save_webp(photo.filter(ImageFilter.GaussianBlur(.4)), "items/bedroom_photo.webp", (1280, 720))
    card = Image.new("RGBA", (512, 512))
    d = ImageDraw.Draw(card)
    d.rounded_rectangle((32, 102, 480, 410), radius=26, fill="#252820", outline="#D0C58A", width=6)
    d.rectangle((58, 146, 454, 206), fill="#829C76")
    d.rectangle((66, 278, 159, 362), fill="#D0C58A")
    for x in range(360, 442, 14):
        d.line((x, 281, x, 356), fill="#D0C58A", width=4)
    card.save(ROOT / "items/reality_card.png")


if __name__ == "__main__":
    main()
