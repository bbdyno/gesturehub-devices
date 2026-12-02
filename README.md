# gesturehub-devices

GestureHub가 시뮬레이터 기기마다 다른 조작을 알아내는 **기기 프로필 카탈로그**입니다.
새 기기나 새 OS가 나왔을 때 앱을 다시 빌드하지 않고 이 저장소의 `catalog.json`만 고치면,
GestureHub가 받아서 곧바로 적용합니다.

## 앱이 이 파일을 쓰는 방법

- 앱에는 같은 내용의 기본 카탈로그가 들어 있습니다(`gesturectl catalog show --builtin`).
- 앱은 하루에 한 번, 또는 사용자가 **기기 추가 › 기기 카탈로그 › 지금 확인**(CLI: `gesturectl catalog update`)을 누르면
  아래 주소에서 `catalog.json`을 받습니다.

  ```
  https://raw.githubusercontent.com/bbdyno/gesturehub-devices/main/catalog.json
  ```

- 받은 파일은 `~/Library/Application Support/GestureHub/Devices/catalog.json`에 저장합니다
  (`GESTUREHUB_STATE_DIR`가 있으면 그 아래 `Devices`). 원격 주소는 `GESTUREHUB_CATALOG_URL`로 바꿀 수 있습니다.
- **revision이 앱 기본값보다 클 때만** 받은 카탈로그를 씁니다. 형식(`schemaVersion`)이 앱보다 새것이거나
  파일이 깨졌으면 무시하고 앱 기본값을 씁니다.
- 카탈로그에 없는 기기도 동작합니다. `productFamily`(iPhone, iPad, Apple Watch, Apple TV, Apple Vision)로
  기기군을 정해 그 기기군의 기본 조작을 쓰고, 그것도 모르면 이름으로 짐작합니다. 처음 보는 기기군은
  터치·키보드만 쓰는 일반 기기로 다룹니다.

## 형식

`schema/catalog.schema.json`에 자세히 적혀 있습니다. 요약하면 다음과 같습니다.

```jsonc
{
  "schemaVersion": 1,          // 형식 버전(지금은 1)
  "revision": 2,               // 내용을 바꿀 때마다 1씩 올린다
  "updated": "2026-12-03",
  "families": [                // 처음 맞는 규칙이 기기군과 기본 능력을 정한다
    {
      "family": "watch",       // phone, pad, watch, tv, vision
      "label": "Apple Watch",
      "match": { "productFamily": ["Apple Watch"] },
      "capabilities": {
        "crown": { "kind": "crown", "press": { "page": 12, "usage": 64 } },
        "buttons": { "side": { "page": 12, "usage": 149 } }
      }
    }
  ],
  "profiles": [                // 맞는 것을 모두 차례로 겹쳐 쓴다(뒤에 있는 것이 이긴다)
    {
      "id": "iphone-duo",
      "label": "iPhone Duo",
      "match": { "productFamily": ["iPhone"], "deviceType": ["com.apple.CoreSimulator.SimDeviceType.iPhone-Duo*"] },
      "capabilities": { "hinge": true, "displays": { "count": 2, "followLit": true } }
    }
  ]
}
```

### match

적힌 항목은 **모두** 맞아야 하고, 한 항목 안의 값은 **하나만** 맞으면 됩니다. 빈 `match`는 쓸 수 없습니다.

| 항목 | 뜻 | 예 |
| --- | --- | --- |
| `productFamily` | 기기 종류의 productFamily(대소문자 무시) | `"iPhone"`, `"Apple Watch"` |
| `deviceType` | 기기 종류 식별자, `*`·`?` 사용 가능 | `"com.apple.CoreSimulator.SimDeviceType.iPhone-Duo*"` |
| `model` | 모델 식별자 앞부분 | `"iPhone19,"` |
| `name` | 기기 종류 이름에 든 글자 | `"Ultra"` |
| `runtime` | 런타임 식별자, `*`·`?` 사용 가능 | `"com.apple.CoreSimulator.SimRuntime.iOS-*"` |
| `minRuntime`, `maxRuntime` | 런타임 버전 범위(포함) | `"27.0"` |

### capabilities

모든 값은 선택이며 앞 단계의 값을 덮어씁니다.

| 항목 | 뜻 |
| --- | --- |
| `touch`, `multiTouch`, `hardwareKeyboard` | 터치, 여러 손가락, Mac 키보드 연결 |
| `hinge` | 접는 기기 힌지. 비우면 화면 수(2개 이상)로 정하고, `false`면 쓰지 않음 |
| `remote` | Apple TV 리모컨 |
| `crown` | `kind`: `crown`(Watch), `dial`(Vision Pro), `none`. `press`: 누르기 HID usage |
| `buttons` | 이름 붙은 HID 버튼. 앱이 아는 이름은 `side`, `action`, `camera` |
| `removeButtons` | 물려받은 버튼 중 뺄 이름 |
| `displays` | `count`(화면 수), `followLit`(켜진 화면을 따라 미러링) |

HID usage는 10진수로 적습니다. 자주 쓰는 값은 다음과 같습니다.

| 버튼 | page | usage |
| --- | --- | --- |
| Watch 크라운 누르기(소비자 Home) | 12 (0x0C) | 64 (0x40) |
| Watch 사이드 버튼(전원) | 12 (0x0C) | 149 (0x95) |
| iPhone 동작 버튼 | 11 (0x0B) | 45 (0x2D) |
| Watch Ultra 동작 버튼 | 65281 (0xFF01) | 512 (0x200) |
| iPhone 카메라 제어 | 65280 (0xFF00) | 102 (0x66) |

## 고치는 순서

1. `catalog.json`을 고치고 `revision`을 1 올립니다.
2. 검사합니다(표준 라이브러리만 씁니다).

   ```sh
   python3 scripts/validate.py
   python3 scripts/validate.py --previous <(git show HEAD:catalog.json)   # revision을 올렸는지도 확인
   ```

3. 앱에서 확인합니다.

   ```sh
   gesturectl catalog validate catalog.json
   GESTUREHUB_CATALOG_URL="file://$PWD/catalog.json" gesturectl catalog update
   gesturectl catalog resolve "iPhone Duo"
   ```

4. 커밋하고 `main`에 올리면 사용자 앱이 다음 확인 때 받아 갑니다.

## 새 기기·런타임 받기

카탈로그와 별개로, GestureHub는 런타임과 기기를 앱 안에서 바로 받거나 만들 수 있습니다.

```sh
gesturectl runtimes --available              # Apple 목록에서 받을 수 있는 런타임
gesturectl runtime install ios --build 24B114
gesturectl devicetypes --runtime "iOS 27.0"
gesturectl create "내 Duo" "iPhone Duo" "iOS 27.0" --boot
```

앱에서는 **기기 › 기기 추가…**(⇧⌘N)를 엽니다.
