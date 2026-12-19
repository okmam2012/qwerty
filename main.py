import logging
from functools import wraps
from pathlib import Path


def setup_logging(log_file: str = "simulation.log", level: int = logging.DEBUG) -> logging.Logger:
    """Конфигурирует логгер симуляции (консоль + файл)."""
    logger = logging.getLogger("sims")
    logger.setLevel(level)
    logger.propagate = False

    if logger.handlers:
        return logger

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)

    Path(log_file).parent.mkdir(parents=True, exist_ok=True)
    file_handler = logging.FileHandler(log_file, mode="w", encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)

    logger.addHandler(console_handler)
    logger.addHandler(file_handler)
    return logger


def log_errors(logger: logging.Logger, reraise: bool = True):
    """Декоратор логирования ошибок при выполнении методов/функций симуляции."""

    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as exc:
                logger.exception(
                    "Ошибка в %s(args=%s, kwargs=%s): %s",
                    func.__qualname__,
                    args[1:] if args and hasattr(args[0], "__dict__") else args,
                    kwargs,
                    exc,
                )
                if reraise:
                    raise
                return None

        return wrapper

    return decorator


class Fridge:
    def __init__(self, food_portions: int = 2, logger: logging.Logger | None = None) -> None:
        self.food_portions = food_portions
        self.logger = logger or logging.getLogger("sims")

    @log_errors(logging.getLogger("sims"), reraise=True)
    def take_meal(self) -> None:
        if self.food_portions <= 0:
            raise ValueError("В холодильнике закончилась еда")
        self.food_portions -= 1
        self.logger.debug("Взята 1 порция еды. Осталось: %d", self.food_portions)

    def restock(self, portions: int) -> None:
        if portions <= 0:
            raise ValueError("Количество порций должно быть положительным")
        self.food_portions += portions
        self.logger.info("Холодильник пополнен на %d порций. Всего: %d", portions, self.food_portions)


class Sim:
    def __init__(
            self,
            name: str,
            fridge: Fridge,
            energy: int = 100,
            hunger: int = 20,
            money: int = 50,
            logger: logging.Logger | None = None,
    ) -> None:
        self.name = name
        self.fridge = fridge
        self.energy = energy
        self.hunger = hunger
        self.money = money
        self.logger = logger or logging.getLogger("sims")

    def eat(self) -> None:
        self.logger.debug("%s пытается поесть (голод=%d)", self.name, self.hunger)
        self.fridge.take_meal()
        self.hunger = max(0, self.hunger - 35)
        self.logger.info("%s поел. Голод: %d, порций в холодильнике: %d", self.name, self.hunger,
                         self.fridge.food_portions)

    def work(self, hours: int = 4) -> None:
        if hours <= 0:
            raise ValueError("Часы работы должны быть > 0")
        self.energy = max(0, self.energy - hours * 15)
        self.hunger = min(100, self.hunger + hours * 10)
        earned = hours * 25
        self.money += earned
        self.logger.info("%s отработал %d ч, заработал %d. Деньги: %d, энергия: %d", self.name, hours, earned,
                         self.money, self.energy)

    def buy_groceries(self, portions: int = 3, cost_per_portion: int = 15) -> None:
        total = portions * cost_per_portion
        if self.money < total:
            raise RuntimeError(f"Недостаточно средств: нужно {total}, есть {self.money}")
        self.money -= total
        self.fridge.restock(portions)
        self.logger.info("%s купил продукты (%d шт. за %d). Баланс: %d", self.name, portions, total, self.money)


def run_simulation(days: int = 3, log_file: str = "simulation.log") -> Sim:
    logger = setup_logging(log_file=log_file)
    fridge = Fridge(food_portions=1, logger=logger)
    sim = Sim("Alex", fridge=fridge, money=60, logger=logger)

    logger.info("Старт симуляции на %d дн.", days)
    for day in range(1, days + 1):
        logger.info("--- День %d ---", day)
        sim.work(hours=2)
        try:
            sim.eat()
        except ValueError:
            logger.warning("Еды нет, пробуем докупить продукты")
            sim.buy_groceries(portions=2, cost_per_portion=15)
            sim.eat()
    return sim


if __name__ == "__main__":
    run_simulation(days=3)
Второй проход:", list(primes))