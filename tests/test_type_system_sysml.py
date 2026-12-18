"""sysml_v2_checker_advanced.type_system のユニットテスト。"""

import pytest

from sysml_v2_checker_advanced.type_system import TypeCategory, TypeInfo, TypeSystemFoundation


def test_type_info_post_init_lists():
    t = TypeInfo(name="T", category=TypeCategory.PART)
    assert t.specializations == []
    assert t.generalizations == []


def test_register_and_get():
    ts = TypeSystemFoundation()
    ts.register_type(TypeInfo(name="MyPart", category=TypeCategory.PART, namespace="ns"))
    assert "MyPart" in ts.types


def test_register_duplicate_same_namespace_raises():
    ts = TypeSystemFoundation()
    ts.register_type(TypeInfo(name="Dup", category=TypeCategory.ITEM, namespace="n"))
    with pytest.raises(ValueError):
        ts.register_type(TypeInfo(name="Dup", category=TypeCategory.PART, namespace="n"))


def test_is_compatible_builtin():
    ts = TypeSystemFoundation()
    assert ts.is_compatible_types("String", "String") is True


def test_deep_package_nesting_registers_each_definition_once():
    """C-M3: 入れ子のpackageは1回だけたどるので、キーの数は段数に比例する
    （以前は2^段数で、20段で約1 GB使った）。"""
    from sysml_v2_checker_advanced import parse_sysml

    depth = 40
    src = "".join(f"package P{i} {{\n" for i in range(depth)) + "part def A :> Missing;\n" + "}\n" * depth
    ts = TypeSystemFoundation()
    ts.build_specialization_graph(parse_sysml(src))
    keys = [k for k in ts.types if k not in ts.builtin_types]
    assert keys == ["A", "::".join(f"P{i}" for i in range(depth)) + "::A"]
    assert len(ts.validate_type_system()) == 2
