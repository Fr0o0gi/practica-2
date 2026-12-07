import argparse
from dataclasses import fields
from pathlib import Path

from .config import load_config
from .graph import build_graph, dependency_source, download_order
from .visualize import ascii_tree, save_graph


STAGE_CONFIG = 1
STAGE_DIRECT_DEPENDENCIES = 2
STAGE_GRAPH = 3
STAGE_DOWNLOAD_ORDER = 4
STAGE_VISUALIZATION = 5


def print_config(config):
    """Печатает настройки первого этапа в формате ключ=значение."""
    for field in fields(config):
        print(f"{field.name}={getattr(config, field.name)}")


def run_stage(config, stage):
    """Запускает проверку настроек, сбор или обход графа."""
    if stage == STAGE_CONFIG:
        print_config(config)
        return
    if stage == STAGE_DIRECT_DEPENDENCIES and config.test_mode:
        raise ValueError("этап 2 использует реальный APKINDEX")
    direct = dependency_source(config)
    if stage == STAGE_DIRECT_DEPENDENCIES:
        print(f"Прямые зависимости {config.package}:")
        for name in direct(config.package):
            print(name)
        return
    graph = build_graph(config.package, direct, config.max_depth)
    if stage == STAGE_VISUALIZATION:
        source = save_graph(config, graph)
        print(f"PlantUML: {source}")
        print(f"PNG: {config.output}")
        if config.ascii_tree:
            print(ascii_tree(graph, config.package))
        return
    if stage == STAGE_DOWNLOAD_ORDER:
        order, cycles = download_order(graph, config.package)
        print("Порядок загрузки: " + ", ".join(order))
        for source, target in cycles:
            print(f"Цикл: {source} -> {target}")
        return
    for name, dependencies in graph.items():
        print(f"{name}: {', '.join(dependencies) or '—'}")


def main():
    """Принимает путь к настройкам и запускает выбранный этап."""
    parser = argparse.ArgumentParser(description="Граф зависимостей Alpine APK")
    parser.add_argument("config", type=Path, help="файл настроек TOML")
    parser.add_argument(
        "--stage",
        type=int,
        choices=range(STAGE_CONFIG, STAGE_VISUALIZATION + 1),
        default=STAGE_VISUALIZATION,
    )
    args = parser.parse_args()
    try:
        run_stage(load_config(args.config), args.stage)
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
