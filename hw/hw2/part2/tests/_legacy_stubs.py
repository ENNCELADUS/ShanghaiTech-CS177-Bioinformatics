import sys
import types


def install_prepare_import_stubs():
    for name in ["requests", "rustbpe", "tiktoken"]:
        sys.modules.setdefault(name, types.ModuleType(name))

    pyarrow = types.ModuleType("pyarrow")
    parquet = types.ModuleType("pyarrow.parquet")
    pyarrow.parquet = parquet
    sys.modules.setdefault("pyarrow", pyarrow)
    sys.modules.setdefault("pyarrow.parquet", parquet)

