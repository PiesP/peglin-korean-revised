"""Korean player instructions shared by install archives and GitHub releases."""

from __future__ import annotations

from typing import Any

from .release_tag import is_prerelease_tag

_REPO = "https://github.com/PiesP/peglin-korean-revised"
_PACK = "https://thunderstore.io/c/peglin/p/BepInEx/BepInExPack_Peglin/"
_TITLE = "페글린(Peglin) 비공식 한국어 패치"

_INSTALL = """## 처음 설치할 때

1. 페글린을 종료하고 평소 실행 방법에 맞춰 BepInEx를 준비하세요. 이미 설치했다면 설치 위치만 확인하세요.
   - **Steam에서 직접 실행** — 라이브러리에서 페글린을 우클릭하고 **관리 → 로컬 파일 찾아보기**를 선택하세요. BepInEx 팩을 별도 폴더에 풀고 `BepInExPack_Peglin` 안의 파일과 폴더를 `Peglin.exe`가 있는 게임 폴더로 옮기세요.
   - **Thunderstore Mod Manager 또는 r2modman** — 사용할 페글린 프로필에 팩을 설치하세요. 아래 단계에서는 게임 폴더 대신 선택한 프로필 폴더를 사용하고 게임도 매니저에서 실행하세요.
2. 게임을 한 번 실행하고 종료하세요. `BepInEx/config/BepInEx.cfg`를 메모장으로 열고 `[Preloader.Entrypoint]` 항목에서 `Type = MonoBehaviour`로 설정한 뒤 저장하세요. 다른 설정은 그대로 두세요.
3. 한국어 패치 ZIP을 별도 폴더에 푸세요. 그 안의 `BepInEx/plugins/PeglinKoreanRevised` 폴더를 통째로 게임 또는 프로필의 `BepInEx/plugins` 안에 복사하세요. `plugins` 폴더가 없으면 만드세요.
4. `PeglinKoreanRevised` 폴더 바로 아래에 `PeglinKoreanRevised.dll`, `overlay.json`, `manifest.json`이 있는지 확인하세요. 게임을 실행하고 언어 설정에서 **한국어**를 선택하세요."""

_LAYOUT = """<details>
<summary>수동 설치 후 폴더 구조 보기</summary>

```text
Peglin/
├── Peglin.exe
├── BepInEx/
│   ├── config/
│   │   └── BepInEx.cfg
│   └── plugins/
│       └── PeglinKoreanRevised/
│           ├── PeglinKoreanRevised.dll
│           ├── overlay.json
│           └── manifest.json
├── winhttp.dll
├── doorstop_config.ini
└── doorstop_libs/
```

ZIP의 맨 위에 있는 다음 파일은 설치 안내와 권리 고지입니다. 원본 ZIP과 함께 보관하세요.

```text
├── README.md
├── LICENSE
└── TRANSLATION-NOTICE.txt
```

</details>"""

_MAINTENANCE = f"""## 업데이트와 복구

- **업데이트** — 게임을 종료하고 기존 `BepInEx/plugins/PeglinKoreanRevised` 폴더를 바탕 화면으로 옮겨 백업하세요. 새 ZIP에서 같은 이름의 폴더를 꺼내 원래 자리에 넣으세요. 두 버전의 파일을 섞지 마세요.
- **복구** — 게임을 종료한 뒤 새 패치 폴더를 게임 폴더와 프로필 폴더 밖으로 옮기세요. 이전 버전이 현재 게임 빌드를 지원할 때만 백업한 폴더를 원래 위치로 돌려놓으세요.
- **삭제** — 게임을 종료하고 `BepInEx/plugins/PeglinKoreanRevised` 폴더만 삭제하세요. 다른 모드가 BepInEx를 쓸 수 있으니 BepInEx와 설정 파일은 남겨 두세요.

## 번역이 바뀌지 않을 때

게임 파일이 지원 빌드와 다르면 패치가 적용되지 않습니다. 게임을 업데이트했다면 [호환되는 패치]({_REPO}/releases)가 있는지 먼저 확인하세요.

게임 폴더 또는 실행에 사용한 Peglin 프로필의 `BepInEx/LogOutput.log`에서 `Peglin Korean Revised`를 검색하세요. `Loaded`는 파일을 읽었다는 뜻이며 적용 완료가 아닙니다. `Applied`가 나오면 번역을 게임에 반영한 것입니다. 화면의 한국어 문구도 확인하세요. [로그별 해결 방법]({_REPO}/blob/master/README.md#적용-상태-확인과-문제-해결)을 참고하세요."""

_REPORTS = f"""- [번역 및 표시 오류]({_REPO}/issues/new?template=translation-suggestion.yml) — 문제가 있는 문구와 장면을 알려 주세요. 수정안은 없어도 됩니다.
- [설치 및 실행 문제]({_REPO}/issues/new?template=patch-problem.yml) — 설치 방법, 게임과 BepInEx 버전, 관련 로그 몇 줄을 알려 주세요.

제보는 공개됩니다. 계정 이름과 개인 경로는 가리고 전체 로그, 세이브 파일, 게임 파일이나 DLL은 올리지 마세요."""

_NOTICE = """페글린 개발사 및 배급사와 무관한 비공식 커뮤니티 패치입니다. 문의와 제보는 이 저장소에서만 받습니다. 개발, 번역, 검수, 테스트와 문서 작성에 AI 도구의 도움을 받았습니다."""


def _review(overlay: dict[str, Any]) -> str:
    entries = overlay["terms"].values()
    summary = f"수록 항목은 총 {len(entries):,}개입니다."
    if all(row.get("status") in ("draft", "approved") for row in entries):
        approved = sum(row["status"] == "approved" for row in entries)
        summary += f" 게임 내 검수 승인 {approved:,}개, 초안 {len(entries) - approved:,}개입니다."
    if overlay["status"] == "draft":
        return (
            summary
            + " 게임에서 아직 검수하지 않은 문구가 있습니다. 정식판에도 검수 전 문구가 포함될 수 있습니다."
        )
    return summary + " 개별 문구가 승인됐어도 게임의 모든 장면을 확인했다는 뜻은 아닙니다."


def _intro(overlay: dict[str, Any]) -> str:
    return (
        f"Windows용 Steam 페글린(빌드 **{overlay['source']['steamBuildId']}**)의 한국어 번역을 다듬은 패치입니다. "
        f"게임 원본 파일은 바꾸지 않습니다. 실행하려면 [페글린용 BepInEx 팩]({_PACK})이 필요합니다."
    )


def _support(overlay: dict[str, Any]) -> str:
    return f"""## 번역 범위와 오류 신고

{_review(overlay)} 원문 대조와 실제 플레이에서 발견한 사용자 제보를 바탕으로 번역을 다듬습니다.

{_REPORTS}"""


def candidate_readme(overlay: dict[str, Any], *, private: bool) -> str:
    # Keep ZIP content independent of the release tag, including local candidates.
    warning = (
        "**개인용 초안입니다. 이 ZIP과 내용물을 공유하거나 배포하지 마세요.** (Private local draft)\n\n"
        if private
        else ""
    )
    return f"""{warning}# {_TITLE}

{_intro(overlay)}

{_INSTALL}

{_LAYOUT}

{_MAINTENANCE}

{_support(overlay)}

## 라이선스와 AI 사용 안내

직접 작성한 코드, 도구와 안내 문서에는 MIT 라이선스를 적용합니다. 게임 관련 번역 자료에는 별도의 권리 고지가 적용됩니다. ZIP에 포함된 `LICENSE`와 `TRANSLATION-NOTICE.txt`를 확인하세요.

{_NOTICE}
"""


def release_notes(
    release_tag: str,
    source_revision: str,
    source_lock: dict[str, Any],
    overlay: dict[str, Any],
    archive_name: str,
    highlights: str,
) -> bytes:
    version = release_tag.removeprefix("peglin-ko-")
    channel = "시험판" if is_prerelease_tag(release_tag) else "정식판"
    download = f"{_REPO}/releases/download/{release_tag}"
    guide = f"{_REPO}/blob/{release_tag}/README.md"
    if not highlights:
        highlights = f"[이 버전까지의 변경 기록]({_REPO}/commits/{release_tag})에서 자세한 내용을 확인하세요."
    return f"""# {_TITLE} {version} {channel}

{_intro(overlay)}

**[{version} 설치용 ZIP 다운로드]({download}/{archive_name})** · [파일 확인용 SHA256SUMS.txt]({download}/SHA256SUMS.txt)

[릴리스 페이지]({_REPO}/releases/tag/{release_tag})의 **Assets**에서 직접 받으려면 `{archive_name}`을 선택하세요. **Source code** 압축 파일이나 별도 JSON 파일은 설치에 필요하지 않습니다. 이미 설치했다면 아래 **업데이트와 복구**부터 읽어 주세요.

## {version}에서 달라진 점

{highlights}

<details>
<summary>다운로드한 ZIP 확인하기</summary>

ZIP과 `SHA256SUMS.txt`를 같은 폴더에 받으세요. 그 폴더에서 PowerShell을 열고 다음 명령을 실행하세요.

```powershell
(Get-FileHash -Algorithm SHA256 .\\{archive_name}).Hash
```

`SHA256SUMS.txt`에서 **ZIP 파일 이름이 적힌 줄**을 찾으세요. 그 줄의 앞 64자리와 명령 결과가 대소문자를 제외하고 일치해야 합니다. 다르면 설치를 중단하고 같은 버전의 두 파일을 다시 받으세요.

</details>

{_INSTALL}

{_MAINTENANCE}

{_support(overlay)}

<details>
<summary>지원 범위와 배포 정보</summary>

- 위에 표시한 Windows용 Steam 빌드만 지원합니다. 게임 전체 플레이, Steam 연동과 DLC, 실물 그래픽 장치와 오디오, 게임이 번역을 처음 불러오는 순서에 따른 동작은 패키지 검사만으로 확인할 수 없습니다.
- 원본 번역 표의 {source_lock["sourceRowCount"]:,}개 항목 중 번역 대상 {source_lock["translationCount"]:,}개를 모두 수록했습니다. 번역 검수 상태는 `{overlay["status"]}`입니다.
- [배포 소스 `{source_revision}`]({_REPO}/commit/{source_revision}) · [태그 {release_tag}]({_REPO}/tree/{release_tag}) · [설치 안내]({guide}) · [번역 자료 권리 고지]({_REPO}/blob/{release_tag}/TRANSLATION-NOTICE.txt)

</details>

{_NOTICE}
""".encode("utf-8")
