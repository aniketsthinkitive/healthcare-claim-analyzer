import importlib

from claim_analyzer.validators.base import BaseValidator


class ValidatorRegistry:
    """
    Manages registration and instantiation of validators.
    Validators are registered by dotted path and instantiated lazily.
    """

    def __init__(self):
        self._validators: dict[str, type[BaseValidator]] = {}

    def register(self, dotted_path: str) -> None:
        module_path, class_name = dotted_path.rsplit(".", 1)
        module = importlib.import_module(module_path)
        cls = getattr(module, class_name)
        if not issubclass(cls, BaseValidator):
            raise TypeError(f"{dotted_path} is not a BaseValidator subclass")
        self._validators[dotted_path] = cls

    def get(self, dotted_path: str) -> BaseValidator:
        if dotted_path not in self._validators:
            self.register(dotted_path)
        return self._validators[dotted_path]()

    def build_pipeline(self, dotted_paths: list[str]) -> list[BaseValidator]:
        return [self.get(path) for path in dotted_paths]


registry = ValidatorRegistry()
