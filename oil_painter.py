import math
import random
import sys
import pygame
from PIL import Image, ImageFilter


IMAGE_PATH = "closeup-enhanced.png"
FULLSCREEN = True
WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 720
BG_COLOR = (20, 15, 15)
FPS = 60

# (cell_step, stroke_len, stroke_thick, curve_amount, strokes_per_frame, alpha, mode)
PASSES = [
    (26, 30, 17, 0.22, 24, 245, "grid"),
    (16, 20, 11, 0.25, 32, 250, "grid"),
    (10, 13, 7,  0.20, 40, 255, "grid"),
    (6,  8,  4,  0.15, 48, 255, "detail"),
    (3,  5,  2,  0.10, 56, 255, "detail"),
]


def build_image_data(path: str, width: int, height: int):
    img = Image.open(path).convert("RGB")
    scale = min(width / img.width, height / img.height)
    new_w = max(1, int(img.width * scale))
    new_h = max(1, int(img.height * scale))
    resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)

    gray = resized.convert("L")
    edges = gray.filter(ImageFilter.FIND_EDGES)
    w, h = gray.size
    px = gray.load()
    epx = edges.load()

    angles = [[0.0] * w for _ in range(h)]
    edge_strength = [[0.0] * w for _ in range(h)]

    for y in range(1, h - 1):
        for x in range(1, w - 1):
            gx = (px[x + 1, y] - px[x - 1, y]) * 0.5
            gy = (px[x, y + 1] - px[x, y - 1]) * 0.5
            mag = math.hypot(gx, gy)
            score = mag * 0.7 + epx[x, y] * 0.85
            edge_strength[y][x] = score
            angles[y][x] = math.atan2(gy, gx) + (math.pi * 0.5)

    return resized, angles, edge_strength


def detect_eye_centers(img: Image.Image) -> tuple[tuple[float, float], tuple[float, float]]:
    w, h = img.size
    gray = img.convert("L").filter(ImageFilter.GaussianBlur(radius=2))
    px = gray.load()

    y_min = max(1, int(h * 0.36))
    y_max = min(h - 1, int(h * 0.58))

    left_x_min = max(1, int(w * 0.38))
    left_x_max = max(left_x_min + 2, int(w * 0.50))

    right_x_min = max(1, int(w * 0.51))
    right_x_max = min(w - 1, int(w * 0.64))

    def find_dark_cluster(x0: int, x1: int, y0: int, y1: int, fx: float, fy: float) -> tuple[float, float]:
        best_score = -1e9
        best_pt = (w * fx, h * fy)
        for y in range(y0, y1, 2):
            for x in range(x0, x1, 2):
                darkness = 255 - px[x, y]
                dist_pen = math.hypot((x - w * fx) / w, (y - h * fy) / h) * 140
                score = darkness - dist_pen
                if score > best_score:
                    best_score = score
                    best_pt = (float(x), float(y))
        return best_pt

    left_eye = find_dark_cluster(left_x_min, left_x_max, y_min, y_max, 0.435, 0.485)
    right_eye = find_dark_cluster(right_x_min, right_x_max, y_min, y_max, 0.562, 0.455)
    return left_eye, right_eye


def make_grid_points(w: int, h: int, step: int) -> list[tuple[int, int]]:
    pts = []
    half = max(1, step // 2)
    for y in range(half, h, step):
        for x in range(half, w, step):
            jx = int(random.gauss(0, step * 0.28))
            jy = int(random.gauss(0, step * 0.28))
            px = max(0, min(w - 1, x + jx))
            py = max(0, min(h - 1, y + jy))
            pts.append((px, py))
    random.shuffle(pts)
    return pts


def make_detail_points(w: int, h: int, edge_strength, count: int) -> list[tuple[int, int]]:
    candidates = []
    for _ in range(count * 5):
        if random.random() < 0.82:
            x = int(max(0, min(w - 1, random.gauss(w * 0.52, w * 0.14))))
            y = int(max(0, min(h - 1, random.gauss(h * 0.48, h * 0.24))))
        else:
            x = random.randint(0, w - 1)
            y = random.randint(0, h - 1)
        score = edge_strength[y][x] + random.uniform(0, 18)
        candidates.append((score, x, y))

    candidates.sort(key=lambda item: item[0], reverse=True)
    return [(x, y) for _, x, y in candidates[:count]]


def draw_curved_brushstroke(
    surface: pygame.Surface,
    x: int,
    y: int,
    color: tuple[int, int, int],
    length: float,
    thickness: int,
    curve_amount: float,
    angle: float,
    alpha: int,
) -> None:
    half_l = length * 0.5
    perp_x = -math.sin(angle)
    perp_y = math.cos(angle)
    dir_x = math.cos(angle)
    dir_y = math.sin(angle)

    bend = length * curve_amount * random.uniform(-1.0, 1.0)

    p0 = (x - dir_x * half_l, y - dir_y * half_l)
    p1 = (x + perp_x * bend, y + perp_y * bend)
    p2 = (x + dir_x * half_l, y + dir_y * half_l)

    pad = int(length) + thickness + 6
    stamp = pygame.Surface((pad * 2, pad * 2), pygame.SRCALPHA)
    cx, cy = pad, pad

    points = []
    steps = 6
    for i in range(steps + 1):
        t = i / steps
        inv = 1.0 - t
        qx = (inv * inv * p0[0]) + (2 * inv * t * p1[0]) + (t * t * p2[0])
        qy = (inv * inv * p0[1]) + (2 * inv * t * p1[1]) + (t * t * p2[1])
        points.append((cx + (qx - x), cy + (qy - y)))

    rgba = (*color, alpha)
    w_line = max(1, thickness)

    if w_line == 1:
        pygame.draw.aalines(stamp, rgba, False, points)
    else:
        for i in range(len(points) - 1):
            a = points[i]
            b = points[i + 1]
            seg_t = max(1, int(round(w_line * (1.0 - 0.22 * abs(i - steps * 0.5) / (steps * 0.5)))))
            pygame.draw.line(stamp, rgba, a, b, seg_t)
            pygame.draw.circle(stamp, rgba, (int(round(a[0])), int(round(a[1]))), max(1, seg_t // 2))
        last = points[-1]
        pygame.draw.circle(stamp, rgba, (int(round(last[0])), int(round(last[1]))), max(1, w_line // 2))

    surface.blit(stamp, (x - cx, y - cy))


def draw_subtle_iris_gaze(
    canvas: pygame.Surface,
    left_eye_canvas: tuple[float, float],
    right_eye_canvas: tuple[float, float],
    cursor_canvas: tuple[float, float],
) -> None:
    mx, my = cursor_canvas
    iris_r = 7.5
    pupil_r = 3.0
    max_shift = 2.8

    for ex, ey in (left_eye_canvas, right_eye_canvas):
        dx = mx - ex
        dy = my - ey
        dist = math.hypot(dx, dy)
        if dist > 1e-5:
            ux = dx / dist
            uy = dy / dist
            pull = min(1.0, dist / 180.0)
        else:
            ux, uy, pull = 0.0, 0.0, 0.0

        px = ex + ux * max_shift * pull
        py = ey + uy * max_shift * pull

        patch = pygame.Surface((32, 32), pygame.SRCALPHA)
        pc = 16.0
        rel_x = pc + (px - ex)
        rel_y = pc + (py - ey)

        pygame.draw.circle(patch, (48, 26, 18, 125), (int(round(rel_x)), int(round(rel_y))), int(round(iris_r)))
        pygame.draw.circle(patch, (16, 11, 11, 175), (int(round(rel_x)), int(round(rel_y))), int(round(pupil_r)))
        pygame.draw.circle(
            patch,
            (255, 250, 245, 195),
            (int(round(rel_x - 2.2)), int(round(rel_y - 2.2))),
            2,
        )

        canvas.blit(patch, (int(round(ex - pc)), int(round(ey - pc))))


def create_display(fullscreen: bool, fallback_w: int, fallback_h: int) -> tuple[pygame.Surface, int, int, bool]:
    if fullscreen:
        info = pygame.display.Info()
        w = info.current_w if info.current_w > 0 else fallback_w
        h = info.current_h if info.current_h > 0 else fallback_h
        surf = pygame.display.set_mode((w, h), pygame.FULLSCREEN)
        return surf, w, h, True
    surf = pygame.display.set_mode((fallback_w, fallback_h))
    return surf, fallback_w, fallback_h, False


def main() -> None:
    pygame.init()
    screen, screen_w, screen_h, is_fullscreen = create_display(
        FULLSCREEN, WINDOW_WIDTH, WINDOW_HEIGHT
    )
    pygame.display.set_caption("Oil Brushstroke Portrait — Fullscreen")
    clock = pygame.time.Clock()

    target_img, angles, edge_strength = build_image_data(
        IMAGE_PATH, screen_w, screen_h
    )
    w, h = target_img.size
    offset_x = (screen_w - w) // 2
    offset_y = (screen_h - h) // 2

    left_eye_rel, right_eye_rel = detect_eye_centers(target_img)

    painting_layer = pygame.Surface((screen_w, screen_h), pygame.SRCALPHA)
    painting_layer.fill((*BG_COLOR, 255))

    pass_index = 0
    queue: list[tuple[int, int]] = []
    paused = False
    painting_done = False

    target_zoom = 1.0
    current_zoom = 1.0
    zoom_into_eyes = False

    def prepare_pass(idx: int) -> list[tuple[int, int]]:
        step, _, _, _, _, _, mode = PASSES[idx]
        if mode == "grid":
            return make_grid_points(w, h, step)
        return make_detail_points(w, h, edge_strength, count=3600)

    queue = prepare_pass(0)

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_f:
                    is_fullscreen = not is_fullscreen
                    screen, screen_w, screen_h, is_fullscreen = create_display(
                        is_fullscreen, WINDOW_WIDTH, WINDOW_HEIGHT
                    )
                    target_img, angles, edge_strength = build_image_data(
                        IMAGE_PATH, screen_w, screen_h
                    )
                    w, h = target_img.size
                    offset_x = (screen_w - w) // 2
                    offset_y = (screen_h - h) // 2
                    left_eye_rel, right_eye_rel = detect_eye_centers(target_img)
                    painting_layer = pygame.Surface((screen_w, screen_h), pygame.SRCALPHA)
                    painting_layer.fill((*BG_COLOR, 255))
                    pass_index = 0
                    painting_done = False
                    zoom_into_eyes = False
                    target_zoom = 1.0
                    current_zoom = 1.0
                    queue = prepare_pass(0)
                elif event.key == pygame.K_ESCAPE and is_fullscreen:
                    is_fullscreen = False
                    screen, screen_w, screen_h, is_fullscreen = create_display(
                        False, WINDOW_WIDTH, WINDOW_HEIGHT
                    )
                elif event.key == pygame.K_SPACE:
                    paused = not paused
                elif event.key == pygame.K_r:
                    painting_layer.fill((*BG_COLOR, 255))
                    pass_index = 0
                    painting_done = False
                    zoom_into_eyes = False
                    target_zoom = 1.0
                    queue = prepare_pass(0)
                elif event.key == pygame.K_s:
                    pygame.image.save(screen, "painted_output.png")
                elif event.key == pygame.K_z:
                    zoom_into_eyes = not zoom_into_eyes
                    target_zoom = 2.15 if zoom_into_eyes else 1.0
                elif event.key == pygame.K_LEFT:
                    left_eye_rel = (left_eye_rel[0] - 3, left_eye_rel[1])
                    right_eye_rel = (right_eye_rel[0] - 3, right_eye_rel[1])
                elif event.key == pygame.K_RIGHT:
                    left_eye_rel = (left_eye_rel[0] + 3, left_eye_rel[1])
                    right_eye_rel = (right_eye_rel[0] + 3, right_eye_rel[1])
                elif event.key == pygame.K_UP:
                    left_eye_rel = (left_eye_rel[0], left_eye_rel[1] - 3)
                    right_eye_rel = (right_eye_rel[0], right_eye_rel[1] - 3)
                elif event.key == pygame.K_DOWN:
                    left_eye_rel = (left_eye_rel[0], left_eye_rel[1] + 3)
                    right_eye_rel = (right_eye_rel[0], right_eye_rel[1] + 3)

        if not paused and pass_index < len(PASSES):
            _, stroke_len, stroke_thick, curve_amt, per_frame, alpha, _ = PASSES[pass_index]
            for _ in range(per_frame):
                if not queue:
                    pass_index += 1
                    if pass_index < len(PASSES):
                        queue = prepare_pass(pass_index)
                    else:
                        painting_done = True
                        zoom_into_eyes = True
                        target_zoom = 2.15
                    break

                px, py = queue.pop()
                color = target_img.getpixel((px, py))
                if edge_strength[py][px] > 18:
                    angle = angles[py][px] + random.uniform(-0.12, 0.12)
                else:
                    angle = -0.3 + random.uniform(-0.18, 0.18)

                l_var = stroke_len * random.uniform(0.85, 1.15)
                draw_curved_brushstroke(
                    painting_layer,
                    offset_x + px,
                    offset_y + py,
                    color,
                    l_var,
                    stroke_thick,
                    curve_amt,
                    angle,
                    alpha,
                )

        current_zoom += (target_zoom - current_zoom) * 0.08

        scene = painting_layer.copy()
        left_eye_pos = (offset_x + left_eye_rel[0], offset_y + left_eye_rel[1])
        right_eye_pos = (offset_x + right_eye_rel[0], offset_y + right_eye_rel[1])
        eyes_mid = (
            (left_eye_pos[0] + right_eye_pos[0]) * 0.5,
            (left_eye_pos[1] + right_eye_pos[1]) * 0.5,
        )

        mx, my = pygame.mouse.get_pos()
        screen_cx, screen_cy = screen_w * 0.5, screen_h * 0.5
        cursor_scene = (
            eyes_mid[0] + (mx - screen_cx) / current_zoom,
            eyes_mid[1] + (my - screen_cy) / current_zoom,
        )

        if painting_done or current_zoom > 1.25:
            draw_subtle_iris_gaze(
                scene,
                left_eye_pos,
                right_eye_pos,
                cursor_scene,
            )

        screen.fill(BG_COLOR)
        if abs(current_zoom - 1.0) < 0.005:
            screen.blit(scene, (0, 0))
        else:
            zoom_w = max(1, int(round(screen_w * current_zoom)))
            zoom_h = max(1, int(round(screen_h * current_zoom)))
            scaled_scene = pygame.transform.smoothscale(scene, (zoom_w, zoom_h))

            focus_scaled_x = eyes_mid[0] * current_zoom
            focus_scaled_y = eyes_mid[1] * current_zoom
            blit_x = int(round(screen_cx - focus_scaled_x))
            blit_y = int(round(screen_cy - focus_scaled_y))
            screen.blit(scaled_scene, (blit_x, blit_y))

        pygame.display.flip()
        clock.tick(FPS)


if __name__ == "__main__":
    main()