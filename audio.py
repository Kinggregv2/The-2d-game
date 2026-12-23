"""The one sound output, shared by blind mode and the sounds of the world."""
import pygame

SAMPLE_RATE = 22050
CHANNELS = 96      # sounds and echoes that can play at the same time
BLIND_CHANNEL = 0  # kept free for blind mode


def start():
    """Open the sound output if needed. Returns False if there is none."""
    if pygame.mixer.get_init():
        return True
    try:
        pygame.mixer.init(SAMPLE_RATE, -16, 2, 512, allowedchanges=0)
    except pygame.error as error:
        print("No sound:", error)
        return False
    pygame.mixer.set_num_channels(CHANNELS)
    pygame.mixer.set_reserved(BLIND_CHANNEL + 1)
    return True
