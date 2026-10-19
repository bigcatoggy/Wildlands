"""Tiny original pixel-art textures drawn with Pillow; no external assets needed."""
from PIL import Image, ImageDraw

TERRAIN_COLORS = {
    "water": ((27, 79, 128), (36, 102, 150)),
    "shallow": ((43, 116, 158), (59, 146, 165)),
    "sand": ((193, 164, 105), (224, 196, 124)),
    "stone": ((103, 104, 103), (144, 145, 137)),
    "dirt": ((117, 87, 60), (149, 111, 69)),
    "dry_grass": ((116, 144, 72), (152, 168, 87)),
    "grass": ((59, 143, 80), (84, 174, 94)),
    "forest": ((42, 114, 66), (62, 147, 76)),
}


def terrain_image(terrain: str, variant: int = 0) -> Image.Image:
    base, detail = TERRAIN_COLORS[terrain]
    im = Image.new("RGBA", (16, 16), base + (255,))
    d = ImageDraw.Draw(im)
    for i in range(4):
        x = (3 + variant * 7 + i * 11) % 15
        y = (5 + variant * 9 + i * 7) % 15
        if terrain in ("water", "shallow"):
            d.line((x, y, min(15, x + 3), y), fill=detail + (255,))
        else:
            d.rectangle((x, y, x + 1, y + 1), fill=detail + (255,))
    return im


def object_image(kind: str) -> Image.Image:
    im = Image.new("RGBA", (16, 24), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if kind == "tree":
        d.rectangle((6, 15, 9, 23), fill="#62422c")
        d.rectangle((5, 12, 10, 19), fill="#855638")
        d.rectangle((3, 5, 12, 16), fill="#1c703b")
        d.rectangle((1, 9, 14, 14), fill="#277f3c")
        d.rectangle((5, 2, 10, 13), fill="#32964b")
        d.rectangle((3, 7, 6, 10), fill="#5bb05a")
        d.rectangle((9, 4, 11, 6), fill="#5bb05a")
    elif kind == "rock":
        d.polygon([(1, 23), (2, 17), (5, 14), (11, 14), (15, 20), (13, 23)], fill="#5e686d")
        d.polygon([(5, 14), (11, 14), (13, 18), (5, 19)], fill="#a5afb0")
        d.polygon([(2, 20), (5, 19), (5, 23), (1, 23)], fill="#424f54")
    elif kind == "berry":
        d.rectangle((7, 16, 8, 23), fill="#6a482f")
        d.ellipse((1, 12, 14, 22), fill="#3e8c43")
        for x, y in ((4, 16), (10, 19), (8, 14), (12, 16)):
            d.rectangle((x, y, x + 1, y + 1), fill="#e23f55")
    elif kind == "campfire":
        d.line((3, 21, 12, 23), fill="#604632", width=3)
        d.line((4, 23, 12, 19), fill="#8a5b36", width=3)
        d.polygon([(6, 20), (5, 15), (8, 7), (11, 16), (10, 21)], fill="#ef7430")
        d.polygon([(8, 20), (7, 16), (9, 11), (10, 19)], fill="#ffdf67")
    return im


def player_image() -> Image.Image:
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle((4, 9, 7, 15), fill="#34475c")
    d.rectangle((9, 9, 12, 15), fill="#34475c")
    d.rectangle((3, 5, 12, 12), fill="#c89a5e")
    d.rectangle((5, 6, 10, 11), fill="#578ac0")
    d.rectangle((4, 0, 11, 7), fill="#e9b684")
    d.rectangle((4, 0, 11, 2), fill="#40312e")
    d.point((6, 4), fill="#2b2624")
    d.point((9, 4), fill="#2b2624")
    return im
