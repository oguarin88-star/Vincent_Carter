import importlib
import importlib.abc
import importlib.machinery
import sys
import types

_ALIAS_MAP = {
    "src.config": "config",
    "src.database": "database",
    "src.database_orm": "database_orm",
    "src.utils.timezone": "timezone",
    "src.utils.general_utils": "general_utils",
    "src.utils.data_source_utils": "data_source_utils",
    "src.utils.modeling_utils": "modeling_utils",
    "src.etl.main_etl": "main_etl",
    "src.etl.feature_creation": "feature_creation",
    "src.data_sources.team.nbastats_fetcher": "nbastats_fetcher",
    "src.modeling": "trainer",
    "src.modeling.trainer": "trainer",
    "src.predictions": "generator",
    "src.predictions.generator": "generator",
    "src.betting.account": "account",
}

_VIRTUAL_PKGS = {
    "src",
    "src.utils",
    "src.etl",
    "src.data_sources",
    "src.data_sources.game",
    "src.data_sources.team",
    "src.modeling",
    "src.predictions",
    "src.betting",
}


class _SrcAliasLoader(importlib.abc.Loader):
    def __init__(self, real_name: str | None):
        self.real_name = real_name

    def create_module(self, spec):
        if self.real_name is None:
            mod = types.ModuleType(spec.name)
            mod.__path__ = []
            return mod
        real_mod = importlib.import_module(self.real_name)
        sys.modules[spec.name] = real_mod
        return real_mod

    def exec_module(self, module):
        pass


class _SrcAliasFinder(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path, target=None):
        if fullname in _ALIAS_MAP:
            return importlib.machinery.ModuleSpec(
                fullname, _SrcAliasLoader(_ALIAS_MAP[fullname])
            )
        if fullname in _VIRTUAL_PKGS:
            return importlib.machinery.ModuleSpec(
                fullname, _SrcAliasLoader(None), is_package=True
            )
        return None


if not any(isinstance(f, _SrcAliasFinder) for f in sys.meta_path):
    sys.meta_path.insert(0, _SrcAliasFinder())
