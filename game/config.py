"""Constants. World coordinates are in screen pixels, tile coordinates in tiles."""
WINDOW_WIDTH = 1152
WINDOW_HEIGHT = 704
WINDOW_TITLE = "Wildlands — Survival Prototype"
TILE_SIZE = 32
CHUNK_SIZE = 16
CHUNK_PIXELS = TILE_SIZE * CHUNK_SIZE
PLAYER_SPEED = 155.0
RUN_MULTIPLIER = 1.65
SEED_VERSION = 1
SAVE_INTERVAL = 30.0

# Player-centered camera zoom. 1.0 matches the original view.
CAMERA_MIN_ZOOM = 1.0
CAMERA_MAX_ZOOM = 3.0
CAMERA_ZOOM_STEP = 0.25
CAMERA_ZOOM_SMOOTHNESS = 12.0
