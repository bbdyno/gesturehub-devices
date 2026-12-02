#!/usr/bin/env python3
"""GestureHub 기기 카탈로그(catalog.json)를 검사한다. 표준 라이브러리만 쓴다.

    python3 scripts/validate.py                 # catalog.json 검사
    python3 scripts/validate.py 다른파일.json
    python3 scripts/validate.py --previous 옛catalog.json   # revision이 올랐는지도 본다

1) schema/catalog.schema.json의 규칙(type, required, properties, additionalProperties,
   items, enum, const, minimum, maximum, minLength, minItems, minProperties, pattern, $ref)
2) 앱과 같은 추가 규칙: 프로필 id 중복 금지, 빈 match 금지, 앱이 아는 버튼 이름 확인
"""

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KNOWN_BUTTONS = {"side", "action", "camera"}
TYPES = {
    "object": dict,
    "array": list,
    "string": str,
    "boolean": bool,
}


def type_ok(value, expected):
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    return isinstance(value, TYPES[expected])


class Validator:
    def __init__(self, schema):
        self.root = schema
        self.errors = []

    def resolve(self, ref):
        if not ref.startswith("#/"):
            raise ValueError(f"지원하지 않는 $ref: {ref}")
        node = self.root
        for part in ref[2:].split("/"):
            node = node[part]
        return node

    def check(self, value, schema, path="$"):
        if "$ref" in schema:
            self.check(value, self.resolve(schema["$ref"]), path)
        expected = schema.get("type")
        if expected and not type_ok(value, expected):
            self.errors.append(f"{path}: {expected} 형식이어야 합니다")
            return
        if "const" in schema and value != schema["const"]:
            self.errors.append(f"{path}: {schema['const']!r}이어야 합니다")
        if "enum" in schema and value not in schema["enum"]:
            self.errors.append(f"{path}: {', '.join(map(str, schema['enum']))} 중 하나여야 합니다")
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            if "minimum" in schema and value < schema["minimum"]:
                self.errors.append(f"{path}: {schema['minimum']} 이상이어야 합니다")
            if "maximum" in schema and value > schema["maximum"]:
                self.errors.append(f"{path}: {schema['maximum']} 이하여야 합니다")
        if isinstance(value, str):
            if len(value) < schema.get("minLength", 0):
                self.errors.append(f"{path}: 비어 있으면 안 됩니다")
            if "pattern" in schema and not re.search(schema["pattern"], value):
                self.errors.append(f"{path}: 형식({schema['pattern']})에 맞지 않습니다: {value!r}")
        if isinstance(value, list):
            if len(value) < schema.get("minItems", 0):
                self.errors.append(f"{path}: 값이 {schema['minItems']}개 이상 있어야 합니다")
            if "items" in schema:
                for i, item in enumerate(value):
                    self.check(item, schema["items"], f"{path}[{i}]")
        if isinstance(value, dict):
            if len(value) < schema.get("minProperties", 0):
                self.errors.append(f"{path}: 조건이 하나 이상 있어야 합니다")
            for key in schema.get("required", []):
                if key not in value:
                    self.errors.append(f"{path}: {key} 항목이 없습니다")
            props = schema.get("properties", {})
            extra = schema.get("additionalProperties", True)
            for key, item in value.items():
                if key in props:
                    self.check(item, props[key], f"{path}.{key}")
                elif extra is False:
                    self.errors.append(f"{path}: 모르는 항목 {key}")
                elif isinstance(extra, dict):
                    self.check(item, extra, f"{path}.{key}")


def semantic_errors(catalog):
    errors = []
    seen = set()
    for i, profile in enumerate(catalog.get("profiles", [])):
        pid = profile.get("id")
        if pid in seen:
            errors.append(f"$.profiles[{i}]: 프로필 id가 겹칩니다: {pid}")
        seen.add(pid)
    rules = [("families", r) for r in catalog.get("families", [])] + [("profiles", p) for p in catalog.get("profiles", [])]
    for where, item in rules:
        caps = item.get("capabilities", {}) or {}
        for name in list((caps.get("buttons") or {}).keys()) + list(caps.get("removeButtons") or []):
            if name not in KNOWN_BUTTONS:
                # 앱은 모르는 버튼도 읽지만 조작 메뉴에는 나오지 않는다.
                print(f"참고: {where} {item.get('id') or item.get('family')}: 앱이 아직 쓰지 않는 버튼 이름 {name}")
    families = [r.get("family") for r in catalog.get("families", [])]
    for family in ("phone", "pad", "watch", "tv", "vision"):
        if family not in families:
            errors.append(f"$.families: {family} 기기군 규칙이 없습니다(앱 기본값보다 조작이 줄어듭니다)")
    return errors


def main():
    parser = argparse.ArgumentParser(description="GestureHub 기기 카탈로그 검사")
    parser.add_argument("path", nargs="?", default=str(ROOT / "catalog.json"))
    parser.add_argument("--schema", default=str(ROOT / "schema" / "catalog.schema.json"))
    parser.add_argument("--previous", help="이전 catalog.json. revision이 올랐는지 확인한다")
    args = parser.parse_args()

    try:
        catalog = json.loads(Path(args.path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        print(f"✗ {args.path}: JSON을 읽지 못했습니다: {error}")
        return 1
    schema = json.loads(Path(args.schema).read_text(encoding="utf-8"))

    validator = Validator(schema)
    validator.check(catalog, schema)
    errors = validator.errors + (semantic_errors(catalog) if not validator.errors else [])

    if args.previous:
        previous = json.loads(Path(args.previous).read_text(encoding="utf-8"))
        if catalog != previous and catalog.get("revision", 0) <= previous.get("revision", 0):
            errors.append(f"$.revision: 내용이 바뀌었으면 revision을 {previous.get('revision', 0) + 1} 이상으로 올리세요")

    if errors:
        for error in errors:
            print(f"✗ {error}")
        return 1
    print(f"✓ {args.path}: revision {catalog['revision']}, 기기군 {len(catalog['families'])}개, 프로필 {len(catalog['profiles'])}개")
    return 0


if __name__ == "__main__":
    sys.exit(main())
