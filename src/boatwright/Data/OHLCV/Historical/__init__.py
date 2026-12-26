from importlib import import_module

from .Collector import Collector


_COLLECTOR_SPECS = {
    "alpaca": ("AlpacaPyCollector", "AlpacaPyCollector", "alpaca-py"),
    "coinbase": ("CoinbaseCollector", "CoinbaseCollector", "coinbase-advanced-py"),
    "yahoo": ("YahooCollector", "YahooCollector", "yfinance"),
    "polygon": ("PolygonCollector", "PolygonCollector", "polygon-api-client"),
    "massive": ("MassiveCollector", "MassiveCollector", "massive"),
    "twelvedata": ("TwelveDataCollector", "TwelveDataCollector", "twelvedata"),
}

_EXPORTED_CLASS_NAMES = {
    class_name: source for source, (_, class_name, _) in _COLLECTOR_SPECS.items()
}


def _load_collector_class(source: str):
    source_key = source.lower()
    try:
        module_name, class_name, dependency_name = _COLLECTOR_SPECS[source_key]
    except KeyError as exc:
        raise ValueError(f"Unsupported data source: {source}") from exc

    try:
        module = import_module(f".{module_name}", package=__name__)
    except ModuleNotFoundError as exc:
        missing_module_name = exc.name or ""
        expected_module_name = f"{__name__}.{module_name}"
        if missing_module_name in {module_name, expected_module_name}:
            raise
        raise ImportError(
            f"Collector '{source_key}' requires optional dependency '{dependency_name}'. "
            f"Install it to use this collector. Original error: {exc}"
        ) from exc

    collector_cls = getattr(module, class_name)
    # Importing a submodule initially installs it as an attribute of this
    # package. Cache the class so subsequent named imports return the class.
    globals()[class_name] = collector_cls
    return collector_cls


def get_collector(source, **kwargs):
    collector_cls = _load_collector_class(source)
    return collector_cls(**kwargs)


def __getattr__(name):
    if name in _EXPORTED_CLASS_NAMES:
        source = _EXPORTED_CLASS_NAMES[name]
        return _load_collector_class(source)
    raise AttributeError(f"module '{__name__}' has no attribute '{name}'")


__all__ = ["Collector", "get_collector"]
