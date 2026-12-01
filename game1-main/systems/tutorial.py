import math

import pygame

from systems.ui import CREAM, GOLD, GREEN, GRAY, wrap
from systems.world import TS, FIELD_SET


# Сколько нужно пройти пешком, чтобы засчитать первый шаг (в пикселях)
MOVE_GOAL = 220

# Шаги обучения идут по порядку. Каждый шаг завершается событием,
# которое игра сообщает через Tutorial.event(). Если игрок сделал что-то
# раньше времени, шаг засчитается сразу, когда до него дойдёт очередь.
# target: что подсвечивать в мире.
STEPS = [
    {
        "event": "move",
        "target": None,
        "text": "Добро пожаловать на ферму! Ходите клавишами W A S D. "
                "Пройдитесь немного по лугу.",
    },
    {
        "event": "dig",
        "target": "field",
        "text": "Сделаем грядку. Нажмите 1, чтобы взять лопату, встаньте "
                "перед клеткой внутри забора (она подсвечена) и нажмите "
                "ПРОБЕЛ. В мини-игре жмите ПРОБЕЛ, когда маркер в зелёной "
                "зоне: два попадания из трёх дают грядку.",
    },
    {
        "event": "plant",
        "target": "empty_plot",
        "text": "Теперь посадим растение. Нажмите 3 (повторное нажатие "
                "меняет растение), встаньте перед грядкой и нажмите "
                "ПРОБЕЛ.",
    },
    {
        "event": "water",
        "target": "dry_plot",
        "text": "Растение нужно полить. Нажмите 2, чтобы взять лейку, "
                "встаньте перед растением и нажмите ПРОБЕЛ. Держите "
                "лейку над растением клавишами A и D.",
    },
    {
        "event": "forage",
        "target": "spot",
        "text": "Теперь найдём новые растения. Ищите кустики с яркой "
                "почкой и стрелкой над ними: они есть на лугу, в лесу "
                "и в снегах. Подойдите и нажмите E. Найденное растение "
                "можно посадить и вырастить.",
    },
    {
        "event": "well",
        "target": "well",
        "text": "Воду для лейки набирают у колодца. Подойдите к нему "
                "возле дома и нажмите E.",
    },
    {
        "event": "sleep",
        "target": "door",
        "text": "Растения растут только ночью. С 19:00 подойдите к двери "
                "дома и нажмите E, чтобы лечь спать. До вечера можно "
                "искать растения.",
    },
    {
        "event": "harvest",
        "target": "mature_plot",
        "text": "Наступило утро, и растение выросло! Возьмите лопату (1) "
                "и нажмите ПРОБЕЛ перед растением, чтобы собрать урожай. "
                "Новый вид улетит в книгу, а полоска вверху сдвинется. "
                "Если растение не выросло, его забыли полить.",
    },
    {
        "event": "shop",
        "target": "merchant",
        "text": "Странник у моста покупает лишнее и продаёт растения. "
                "Подойдите к нему и нажмите E.",
    },
    {
        "event": "cross",
        "target": "station",
        "text": "На столе скрещивания из двух растений получается новое. "
                "Суперрастения можно получить только так. Подойдите к "
                "розовому свечению и нажмите E.",
    },
    {
        "event": "book",
        "target": None,
        "text": "Нажмите B, чтобы открыть книгу коллекционера. В ней все "
                "51 растение. Игра будет пройдена, когда вы вырастите "
                "их все.",
    },
]


class Tutorial:

    def __init__(self, done=False, step=0):

        self.done = done
        self.step = max(0, min(step, len(STEPS) - 1))
        self.events = set()
        self.moved = 0.0
        self.last_pos = None
        self.flash = 0.0
        self.time = 0.0

    # ==============================
    # СОХРАНЕНИЕ
    # ==============================

    def to_dict(self):
        return {"done": self.done, "step": self.step}

    @classmethod
    def from_dict(cls, data):

        if not isinstance(data, dict):
            # Старое сохранение без обучения: игрок уже умеет играть
            return cls(done=True)

        try:
            return cls(done=bool(data.get("done")),
                       step=int(data.get("step", 0)))
        except (TypeError, ValueError):
            return cls(done=True)

    # ==============================
    # ЛОГИКА
    # ==============================

    def event(self, name):
        self.events.add(name)

    def skip(self):
        self.done = True

    def current(self):
        return None if self.done else STEPS[self.step]

    def update(self, dt, game):
        # Возвращает True, если на этом кадре завершён шаг

        if self.done:
            return False

        self.time += dt
        self.flash = max(0.0, self.flash - dt)

        pos = (game.player.x, game.player.y)

        if (self.last_pos is not None and not game.modal
                and not game.transition):
            self.moved += math.hypot(pos[0] - self.last_pos[0],
                                     pos[1] - self.last_pos[1])

        self.last_pos = pos

        if self.moved >= MOVE_GOAL:
            self.events.add("move")

        finished = False

        while not self.done and STEPS[self.step]["event"] in self.events:

            finished = True
            self.flash = 0.8

            if self.step >= len(STEPS) - 1:
                self.done = True
            else:
                self.step += 1

        return finished

    # ==============================
    # ОТРИСОВКА
    # ==============================

    def target_points(self, game):
        # Возвращает (список точек мира, список прямоугольников мира)

        kind = STEPS[self.step]["target"]
        world = game.world
        state = game.state

        points = []
        rects = []

        if kind == "field":
            xs = [x for x, _ in FIELD_SET]
            ys = [y for _, y in FIELD_SET]
            rects.append(pygame.Rect(
                min(xs) * TS, min(ys) * TS,
                (max(xs) - min(xs) + 1) * TS,
                (max(ys) - min(ys) + 1) * TS))

        elif kind in ("empty_plot", "dry_plot", "mature_plot"):

            for (tx, ty), plot in state.plots.items():

                if kind == "empty_plot":
                    ok = not plot["plant"]
                elif kind == "dry_plot":
                    ok = (plot["plant"] and not plot["watered"]
                          and not plot["mature"])
                else:
                    ok = plot["plant"] and plot["mature"]

                if ok:
                    rects.append(pygame.Rect(tx * TS, ty * TS, TS, TS))
                    points.append((tx * TS + TS / 2, ty * TS))

        elif kind == "spot":

            fx, fy = game.feet()
            best = None
            best_dist = None

            for spot in state.spots:

                sx = spot["tx"] * TS + TS / 2
                sy = spot["ty"] * TS

                dist = math.hypot(fx - sx, fy - sy)

                if best is None or dist < best_dist:
                    best = (sx, sy)
                    best_dist = dist

            if best:
                points.append(best)

        elif kind == "well":
            points.append((world.well_pos[0], world.well_pos[1] - 30))

        elif kind == "door":
            points.append((world.door_pos[0], world.door_pos[1] - 40))

        elif kind == "merchant":
            points.append((world.merchant_pos[0],
                           world.merchant_pos[1] - 60))

        elif kind == "station":
            points.append((world.station_pos[0],
                           world.station_pos[1] - 40))

        return points, rects

    def draw_world(self, screen, game, camera):
        # Пульсирующие рамки и стрелки над тем, что нужно сделать

        if self.done:
            return

        points, rects = self.target_points(game)
        pulse = 0.5 + 0.5 * math.sin(self.time * 5)

        for rect in rects:

            shown = rect.move(-camera[0], -camera[1])
            overlay = pygame.Surface(shown.size, pygame.SRCALPHA)
            overlay.fill((255, 230, 120, int(25 + 30 * pulse)))
            screen.blit(overlay, shown.topleft)
            pygame.draw.rect(screen, GOLD, shown, 3)

        bob = math.sin(self.time * 6) * 6

        for x, y in points:

            x -= camera[0]
            y -= camera[1] + 34 - bob

            outline = [(x - 13, y - 14), (x + 13, y - 14), (x, y + 10)]
            fill = [(x - 9, y - 11), (x + 9, y - 11), (x, y + 4)]

            pygame.draw.polygon(screen, (40, 28, 18), outline)
            pygame.draw.polygon(screen, GOLD, fill)

    def draw(self, screen, ui):
        # Панель с текущим заданием в левом верхнем углу

        if self.done:
            return

        step = STEPS[self.step]
        width = 400
        inner = width - 28

        lines = wrap(ui.f12, step["text"], inner)
        line_h = ui.f12.get_linesize() + 2

        height = 14 + 20 + len(lines) * line_h + 8 + 16 + 10
        rect = pygame.Rect(16, 16, width, height)

        ui.panel(screen, rect)

        if self.flash > 0:
            pygame.draw.rect(screen, GREEN, rect, 4, border_radius=4)

        ui.text(screen, "ОБУЧЕНИЕ  %d/%d" % (self.step + 1, len(STEPS)),
                ui.f12, GOLD, (rect.x + 14, rect.y + 12))

        y = rect.y + 36

        for line in lines:
            ui.text(screen, line, ui.f12, CREAM, (rect.x + 14, y))
            y += line_h

        ui.text(screen, "TAB - пропустить обучение", ui.f10, GRAY,
                (rect.x + 14, rect.bottom - 24))
