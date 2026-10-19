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



TREE_VARIANTS = 3


def tree_image(variant: int = 0) -> Image.Image:
    """A larger 32x48 original pixel-art tree, with three foliage palettes."""
    palettes = (
        ("#183b29", "#245b37", "#347744", "#489554", "#75b368"),
        ("#173b36", "#23594a", "#347560", "#45917a", "#7eb6a0"),
        ("#37482c", "#4b6133", "#647c3b", "#7b954a", "#adbb6a"),
    )
    dark, shade, mid, light, glint = palettes[variant % TREE_VARIANTS]
    im = Image.new("RGBA", (32, 48), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    # A soft pixel shadow at the foot of the trunk.
    d.ellipse((6, 42, 26, 46), fill=(10, 23, 14, 78))

    # Trunk and exposed roots: the tree's foot sits at the bottom of its tile.
    d.rectangle((12, 25, 19, 46), fill="#37291e")
    d.rectangle((14, 26, 18, 45), fill="#795032")
    d.rectangle((16, 29, 17, 43), fill="#aa7844")
    d.rectangle((10, 33, 13, 37), fill="#503521")
    d.rectangle((19, 32, 22, 35), fill="#503521")

    # Pixelated silhouette and overlapping tufts for a broad, layered canopy.
    d.polygon(
        [(11, 5), (20, 5), (20, 7), (24, 7), (24, 10),
         (28, 10), (28, 16), (30, 16), (30, 27), (27, 27),
         (27, 32), (23, 32), (23, 35), (8, 35), (8, 32),
         (4, 32), (4, 27), (2, 27), (2, 16), (5, 16),
         (5, 10), (9, 10), (9, 7), (11, 7)],
        fill=dark,
    )
    d.ellipse((3, 15, 18, 32), fill=shade)
    d.ellipse((13, 13, 29, 31), fill=shade)
    d.ellipse((7, 6, 25, 27), fill=shade)
    d.ellipse((5, 16, 17, 29), fill=mid)
    d.ellipse((15, 14, 27, 27), fill=mid)
    d.ellipse((10, 8, 23, 23), fill=mid)

    # Chunky highlights retain a pixel-art look at 2x nearest-neighbour scale.
    d.rectangle((8, 13, 12, 16), fill=light)
    d.rectangle((15, 9, 20, 12), fill=light)
    d.rectangle((21, 18, 25, 20), fill=light)
    d.rectangle((7, 21, 10, 23), fill=light)
    d.rectangle((17, 24, 20, 26), fill=light)
    d.rectangle((12, 11, 14, 12), fill=glint)
    d.rectangle((18, 15, 20, 16), fill=glint)
    d.rectangle((9, 20, 11, 21), fill=glint)

    # Minor silhouette differences prevent a visibly repeated stamp.
    if variant % TREE_VARIANTS == 1:
        d.rectangle((24, 22, 28, 26), fill=mid)
        d.rectangle((7, 17, 10, 18), fill=glint)
    elif variant % TREE_VARIANTS == 2:
        d.rectangle((3, 22, 7, 27), fill=mid)
        d.rectangle((20, 10, 23, 12), fill=glint)
    return im

def object_image(kind: str, variant: int = 0) -> Image.Image:
    if kind == "tree":
        return tree_image(variant)

    im = Image.new("RGBA", (16, 24), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if kind == "rock":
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
