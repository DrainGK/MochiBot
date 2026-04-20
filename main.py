import pygame
import sys
import time
import config as cfg
from face_renderer import FaceRenderer

KEY_EXPRESSIONS = {
    pygame.K_1: "idle",
    pygame.K_2: "happy",
    pygame.K_3: "curious",
    pygame.K_4: "surprised",
    pygame.K_5: "sleepy",
    pygame.K_6: "win",
    pygame.K_7: "lose",
}

HINT_LINES = [
    "1=idle  2=happy  3=curious  4=surprised",
    "5=sleepy  6=win  7=lose  SPACE=blink  Q=quit",
]


def main():
    pygame.init()

    flags = pygame.FULLSCREEN if cfg.FULLSCREEN else 0
    screen = pygame.display.set_mode((cfg.SCREEN_WIDTH, cfg.SCREEN_HEIGHT), flags)
    pygame.display.set_caption("MochiBot")
    clock = pygame.time.Clock()

    renderer = FaceRenderer()
    font = pygame.font.SysFont(None, 28)

    last_time = time.time()

    while True:
        now = time.time()
        dt = now - last_time
        last_time = now

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                _quit()
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_q or event.key == pygame.K_ESCAPE:
                    _quit()
                elif event.key == pygame.K_SPACE:
                    renderer.trigger_blink()
                elif event.key in KEY_EXPRESSIONS:
                    renderer.set_expression(KEY_EXPRESSIONS[event.key])

        renderer.update(dt)

        screen.fill(cfg.BACKGROUND_COLOR)
        renderer.draw(screen)

        # Keyboard hint overlay
        for i, line in enumerate(HINT_LINES):
            text = font.render(line, True, (100, 130, 160))
            screen.blit(text, (20, cfg.SCREEN_HEIGHT - 55 + i * 26))

        pygame.display.flip()
        clock.tick(cfg.FPS)


def _quit():
    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
