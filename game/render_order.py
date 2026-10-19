"""Render depth helpers, independent of Arcade and OpenGL."""


def y_sort_key(sprite) -> float:
    """Return the Y coordinate of the sprite's feet for top-down depth.

    Arcade uses Y-up coordinates, so sprite lists must be sorted with
    reverse=True: distant/higher feet are drawn first, foreground/lower
    feet are drawn last. Center-Y fails for tall sprites such as trees.
    """
    return sprite.bottom
