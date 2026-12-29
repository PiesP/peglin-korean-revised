# 페글린(Peglin) 비공식 한국어 패치

페글린의 기존 한국어 번역을 다듬어 구슬과 유물의 효과, 전투 조건, 대화와 조작 안내를 더 쉽게 이해할 수 있도록 했습니다. 게임 원본 파일은 바꾸지 않습니다.

**[최신 정식판 다운로드 및 설치 안내](https://github.com/PiesP/peglin-korean-revised/releases/latest)** · [시험판과 이전 버전](https://github.com/PiesP/peglin-korean-revised/releases)

- **지원 게임** — Windows용 Steam 페글린입니다. 게임 빌드는 받으려는 버전의 릴리스 안내에서 확인하세요.
- **필수 프로그램** — [페글린용 BepInEx 팩](https://thunderstore.io/c/peglin/p/BepInEx/BepInExPack_Peglin/)
- **이미 설치했다면** — [업데이트와 복구](#업데이트와-복구)로 바로 가세요.

## 처음 설치할 때

### 1. BepInEx 설치하기

페글린을 종료하고 평소 게임을 실행하는 방법에 맞춰 **한 가지 방법만** 선택하세요. BepInEx가 이미 설치돼 있다면 아래에서 설치 위치만 확인하세요.

**Steam에서 직접 실행한다면**

1. Steam 라이브러리에서 페글린을 우클릭하고 **관리 → 로컬 파일 찾아보기**를 선택하세요. `Peglin.exe`가 있는 곳이 **게임 폴더**입니다.
2. BepInEx 팩을 별도 폴더에 풀고 `BepInExPack_Peglin` **안의 파일과 폴더**를 게임 폴더로 옮기세요. `Peglin.exe` 옆에 `BepInEx` 폴더와 `winhttp.dll`이 있어야 합니다.

**Thunderstore Mod Manager나 r2modman을 쓴다면**

매니저에서 페글린 프로필을 선택하고 BepInEx 팩을 설치하세요. 아래 단계에서는 게임 폴더 대신 **선택한 프로필 폴더**를 사용하고, 게임도 매니저에서 실행하세요.

### 2. 패치 실행 설정하기

1. 게임을 한 번 실행한 뒤 종료하세요.
2. 위에서 확인한 게임 폴더 또는 프로필 폴더에서 `BepInEx/config/BepInEx.cfg`를 메모장으로 여세요.
3. `[Preloader.Entrypoint]` 항목을 찾아 `Type`만 아래와 같이 설정하고 저장하세요. 이미 같은 값이면 그대로 두세요.

   ```ini
   Type = MonoBehaviour
   ```

### 3. 한국어 패치 넣기

1. 릴리스 안내에서 **설치용 ZIP 다운로드**를 선택하고 받은 파일을 별도 폴더에 풀어 주세요. 파일 이름은 `PeglinKoreanRevised-`로 시작합니다. GitHub의 **Source code** 압축 파일이나 별도 JSON 파일은 설치에 필요하지 않습니다.
2. 압축을 푼 곳에서 `BepInEx/plugins`를 열고 **`PeglinKoreanRevised` 폴더 전체**를 게임 또는 프로필의 `BepInEx/plugins` 안에 복사하세요. `plugins` 폴더가 없으면 만드세요.
3. 게임을 실행하고 언어 설정에서 **한국어**를 선택하세요. 언어 목록에 새 항목이 추가되지는 않습니다.

<details>
<summary>설치가 끝난 뒤의 폴더 구조 보기</summary>

게임 폴더 또는 프로필 폴더에서 아래 세 파일이 같은 위치에 있는지 확인하세요. `BepInEx`나 `PeglinKoreanRevised` 폴더가 두 번 겹치면 패치가 올바르게 작동하지 않을 수 있습니다.

```text
BepInEx/
├── config/
│   └── BepInEx.cfg
└── plugins/
    └── PeglinKoreanRevised/
        ├── PeglinKoreanRevised.dll
        ├── overlay.json
        └── manifest.json
```

ZIP에 함께 들어 있는 `README.md`, `LICENSE`, `TRANSLATION-NOTICE.txt`는 설치 안내와 권리 고지입니다. 원본 ZIP과 함께 보관하세요.

</details>

## 업데이트와 복구

- **업데이트** — 게임을 종료하고 기존 `BepInEx/plugins/PeglinKoreanRevised` 폴더를 바탕 화면으로 옮겨 백업하세요. 새 ZIP에서 같은 이름의 폴더를 꺼내 원래 자리에 넣으세요. 서로 다른 버전의 파일을 섞지 마세요.
- **이전 버전으로 복구** — 게임을 종료하고 새 패치 폴더를 게임 폴더와 프로필 폴더 밖으로 옮기세요. 이전 패치가 현재 게임 빌드를 지원할 때만 백업한 폴더를 원래 위치에 돌려놓으세요.
- **삭제** — 게임을 종료하고 `BepInEx/plugins/PeglinKoreanRevised` 폴더만 삭제하세요. 다른 모드가 BepInEx를 쓸 수 있으니 BepInEx와 설정 파일은 남겨 두세요.

## 적용 상태 확인과 문제 해결

**한국어가 보이는데 패치가 적용됐는지 모르겠어요.** 페글린은 원래 한국어를 지원합니다. 이번 실행의 `BepInEx/LogOutput.log`에서 `Peglin Korean Revised`와 `Applied`를 찾아보세요. 번역 표에 반영됐다는 뜻입니다. 화면에서도 ‘제작진’, ‘음악 및 효과음’ 같은 문구를 확인해 보세요.

**패치 메시지가 전혀 없어요.** 수동 설치라면 게임 폴더에서, 모드 매니저를 쓴다면 방금 실행한 프로필 폴더에서 로그를 여세요. BepInEx가 실행됐는지, 패치 파일 세 개가 한 폴더에 있는지, `Type = MonoBehaviour`로 설정했는지 확인하세요.

**게임 업데이트 후 패치가 작동하지 않아요.** 게임 파일이 지원 빌드와 다르면 패치가 번역을 적용하지 않습니다. [릴리스 목록](https://github.com/PiesP/peglin-korean-revised/releases)에서 호환 버전을 확인하세요. 아직 없다면 새 버전을 기다려 주세요.

<details>
<summary>로그 메시지별 의미와 해결 방법 보기</summary>

| 로그에 포함된 문구 | 의미와 다음 단계 |
| --- | --- |
| `Loaded … Korean terms` | 패치 파일을 읽었습니다. 아직 번역 적용이 끝난 단계는 아닙니다. |
| `Starting Peglin source file verification` 또는 `Hashing` | 게임 파일을 검사하고 있습니다. 시간이 오래 걸리면 파일 크기와 이어지는 `Verified`의 검사 시간을 확인하세요. 이 시간은 게임 전체 실행 시간과 다릅니다. |
| `Verified resources.assets SHA-256` | 두 게임 파일이 지원 빌드와 일치합니다. 이어서 `Applied`가 나오는지 확인하세요. |
| `Waiting for the Korean I2 Localization source` | 게임이 번역 데이터를 불러오기를 기다리고 있습니다. |
| `Applied … Korean translations` | 번역 표에 반영했습니다. 개별 문구가 화면에 올바르게 표시되는지도 확인하세요. |
| `does not match this candidate` | 지원하는 게임 파일과 다릅니다. 호환 패치를 확인하세요. 해시 값을 수정하거나 검사를 끄지 마세요. |
| `resources.assets was not found` 또는 `Assembly-CSharp.dll was not found` | 게임 폴더와 실행 프로필을 확인하고 Steam에서 게임 파일 무결성을 검사하세요. |
| `Korean overlay could not start` | 패치 파일이 빠졌거나 손상됐을 수 있습니다. 한 ZIP에 들어 있는 패치 폴더 전체를 다시 설치하세요. |
| `Could not verify` 또는 `Korean source verification could not start` | 게임 파일 검사에 실패했습니다. 뒤따르는 오류 메시지와 설치 방법을 알려 주세요. |
| `No overlay terms matched the Korean I2 source` | 번역을 적용할 항목을 찾지 못했습니다. 게임 언어와 실행 프로필을 확인한 뒤 제보해 주세요. |

</details>

## 오류 신고와 기능 요청

[기존 제보](https://github.com/PiesP/peglin-korean-revised/issues?q=is%3Aissue)에서 같은 문제를 찾으면 댓글로 상황을 덧붙여 주세요.

- [번역 및 표시 오류](https://github.com/PiesP/peglin-korean-revised/issues/new?template=translation-suggestion.yml) — 오역, 미번역, 어색한 표현, 글자 잘림이나 깨짐을 발견한 화면과 문구를 알려 주세요. 수정안은 없어도 됩니다.
- [설치 및 실행 문제](https://github.com/PiesP/peglin-korean-revised/issues/new?template=patch-problem.yml) — 패치와 BepInEx 버전, 설치 방법, 확인 가능한 게임 빌드와 관련 로그 몇 줄을 알려 주세요.
- [기능 요청](https://github.com/PiesP/peglin-korean-revised/issues/new?template=feature_request.yml) — 어떤 상황에서 불편했는지, 어떻게 바뀌면 좋을지 알려 주세요.

제보는 공개됩니다. 계정 이름과 개인 경로는 가리고 전체 로그, 세이브 파일, 게임 파일이나 DLL은 올리지 마세요. [보안 문제는 비공개로 신고](https://github.com/PiesP/peglin-korean-revised/security/advisories/new)해 주세요.

이 패치는 페글린 개발사 및 배급사와 무관한 비공식 프로젝트입니다. 패치 관련 문의는 이 저장소에서만 받습니다. 관리자 한 명이 제보를 검토해 직접 수정하며 외부 Pull Request나 코드·CSV 패치는 받지 않습니다.

## 번역 범위와 검수 현황

릴리스 안내의 **번역 범위와 오류 신고**에서 해당 버전의 수록 항목 수와 게임 내 검수 현황을 확인하세요. 정식판에도 검수 전 문구(`draft`)가 포함될 수 있습니다. 이미지 속 글자, 번역 표 밖의 문구와 다른 모드가 추가한 내용은 집계에서 제외합니다.

<details>
<summary>첫 정식판 v1.0.0의 번역 범위 보기</summary>

Windows용 Steam 빌드 **22988052**의 번역 표 1,912개 항목 중 영어 원문이 비어 있는 13개를 제외한 **1,899개**를 수록했습니다. 여기에는 글꼴 지정 5개와 기호만 표시하는 항목 4개가 포함됩니다. [v1.0.0](https://github.com/PiesP/peglin-korean-revised/releases/tag/peglin-ko-v1.0.0) 배포 당시에는 1,899개 모두 검수 전이었습니다.

</details>

[범주별 번역 파일](translation/terms)에서 `Translation` 열의 한국어 문구를 찾을 수 있습니다. 제보할 때 같은 행의 `Term` 값을 알려 주시면 도움이 됩니다. 저장소의 문구는 배포본보다 먼저 바뀔 수 있습니다.

[번역 제안과 검수 기준](CONTRIBUTING.ko.md#번역과-검수-기준) · [지원 빌드와 게임 파일 해시](translation/source-lock.json)

## AI 사용 안내

개발, 번역, 검수, 테스트와 문서 작성에 AI를 사용했습니다.

## 라이선스

직접 작성한 코드, 도구와 안내 문서에는 [MIT 라이선스](LICENSE)를 적용합니다. 게임 관련 번역 자료에는 별도의 [권리 고지](TRANSLATION-NOTICE.txt)가 적용됩니다.
