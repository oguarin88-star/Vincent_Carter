import importlib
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

def install_src_aliases():
    for pkg in [
        "src",
        "src.utils",
        "src.etl",
        "src.data_sources",
        "src.data_sources.game",
        "src.data_sources.team",
        "src.modeling",
        "src.predictions",
        "src.betting",
    ]:
        if pkg not in sys.modules:
            mod = types.ModuleType(pkg)
            mod.__path__ = []
            sys.modules[pkg] = mod

    for virtual_name, real_name in _ALIAS_MAP.items():
        if virtual_name not in sys.modules:
            try:
                sys.modules[virtual_name] = importlib.import_module(real_name)
            except Exception:
                pass

install_src_aliases()
