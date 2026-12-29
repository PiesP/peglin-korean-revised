# 번역 제보 및 개발 안내

이 프로젝트는 Peglin 개발사 및 배급사와 무관한 비공식 커뮤니티 패치입니다.
번역과 용어에 관한 질문은 이 저장소에서 다룹니다. 패치의 번역을 확인하기 위해
개발사, 배급사, 공식 지원 또는 공식 커뮤니티에 직접 문의하거나 다른 사람에게
문의를 부탁하지 않습니다. 확보한 자료와 지원 빌드의
플레이만으로 확인하기 어려운 문구는 이 저장소에 근거와 함께 기록하고 초안으로 둡니다.

관리자 한 명이 AI의 도움을 받아 제보를 검토하고 변경을 반영합니다. 승인된 자동화는
내부 개발 절차를 지원합니다. 번역 문제와 기능 요청은 이슈로 알려 주세요.
외부 Pull Request와 코드·CSV 패치는 받지 않습니다.
지원 빌드의 원문과 기존 번역을 대조하고 실제 플레이 제보를 검토해 문구를 다듬습니다.
코드나 개발 도구를 몰라도 이슈로 편하게 알려 주세요. 번역 수정안을 몰라도 문제를
제보할 수 있습니다.

## 이슈로 제안하기

[번역 수정 제안 양식](https://github.com/PiesP/peglin-korean-revised/issues/new?template=translation-suggestion.yml)에
확인할 수 있는 정보를 적어 주세요. 모르는 버전은 `모름`이라고 적어도 됩니다.

- 설치한 패치 버전이나 릴리스 태그
- 게임 버전이나 Steam Build ID
- 게임에 표시된 문구
- 문구가 나온 화면이나 상황, 실제로 겪었거나 오해한 내용
- 해당 문구의 용어 키를 알고 있다면 정확한 키
- 더 나은 번역을 제안하고 싶을 때 제안 문구

수정안을 제안하지 않아도 이슈를 제출할 수 있습니다. 직접 작성한 번역 문구를
제안한다면 이슈 양식의 번역 문구 사용 허락 항목에 동의해 주세요. 권한 확인이 없는
제안 문구는 번역에 반영하지 않습니다. 관리자가 제보와 문맥을 검토하며, 이슈 내용이
자동으로 번역 파일에 복사되지는 않습니다.

스크린샷을 첨부하면 제보 내용을 더 쉽게 확인할 수 있습니다. 계정 이름, 개인 정보,
세이브 정보가 보이면 가린 뒤 올려 주세요.

## 번역과 검수 기준

### 번역 대상 전체 수록

지원 빌드의 번역 표에서 영어 원문이 비어 있지 않은 키를 모두 포함해야 합니다.
빌드 22988052에서는 원본 1,912행 중 1,899행이 대상입니다. 게임 파일의 해시와
[원문 잠금 정보](translation/source-lock.json)를 대조하고, 각 키에 연결된 원문과
문맥의 지문이 일치하는지 확인합니다. 원문이 바뀌면 해당 항목을 다시 검토합니다.

- [범주별 CSV](translation/terms)에서 각 키는 지정된 파일에 한 번만 나와야 합니다.
  빈 번역, 누락, 중복, 알 수 없는 키가 있으면 수록을 완료한 것으로 보지 않습니다.
- 한국어 글꼴을 지정하는 다섯 항목과 기호만 표시하는 네 항목은 지정된 값을 유지합니다.
  게임명, 약어, 수식처럼 영문이 필요한 경우 해당 문맥에서 확인합니다.
  수식의 X·Y와 배수를 나타내는 x는 항목별로 대소문자와 개수를 보존합니다.
  새 영문이 발견되면 미번역인지 먼저 확인하고 필요한 예외만 검토합니다.
- 자리표시자, 태그 속성, 스프라이트와 반복 횟수, 의미 있는 줄바꿈을 보존합니다.
  한국어 어순에 맞춰 위치를 바꿀 수 있지만 태그가 감싸는 의미와 짝은 유지합니다.
  원문의 잘못된 페그 아이콘 태그 두 건은 해당 빌드와 원문 지문에 한해 교정합니다.

관리자는 `uv run --locked peglin-l10n lint-overrides`로 대상 수와 초안·승인 수,
오류와 경고를 확인합니다. 오류를 해결하고 경고별 판단 근거와 남은 확인 사항을
기록합니다. 공개 검사는 원문 지문 자체의 일치 여부를 확인할 수 없습니다.
비공개 원본을 보유한 환경에서 `uv run --locked peglin-l10n validate --terms extracted/build-22988052/terms.csv`로
원문 변경 여부를 확인하고, `uv run --locked peglin-l10n build-patch`로 설치된 게임에서
추출한 대상 키 전체와 대조합니다. 지원 빌드가 바뀌면 해당 빌드의 추출본을 사용합니다.

### 문구 검토

- 버튼은 선택한 뒤 일어날 일을 짧게 쓰고, 조작 안내는 실행 순서대로 설명합니다.
  대사는 화자와 상황에 맞는 말투를 유지합니다.
- [용어집](translation/glossary.csv)과 관련 설명을 함께 확인합니다. 페그에 명중하는 것,
  페그를 활성화하는 것, 터뜨리는 것은 서로 다른 조건입니다.
- 효과를 받는 대상과 발동 조건, 시점, 횟수, 수치, 단위, 예외를 원문과 대조합니다.
  예를 들어 감염은 적과 플레이어의 체력 감소 시점과 양이 다릅니다.
- 변수에 이름과 숫자가 들어간 문장도 자연스럽게 읽히도록 조사와 띄어쓰기를 확인합니다.
  원문이나 문맥만으로 판단하기 어려운 부분은 추측하지 말고 확인할 상황을 남깁니다.

### 게임 내 검수와 승인

항목을 모두 수록해도 게임 내 검수는 별도로 진행합니다. 지원 빌드에서 해당 문구를
직접 띄워 변수 치환, 아이콘, 글꼴, 줄바꿈과 잘림을 확인하고 설명과 실제 동작을
대조합니다. 확인한 빌드와 화면, 재현 조건, 결과를 기록한 뒤 해당 행만
`approved`로 바꾸고 `ReviewedBuildId`에 그 빌드 번호를 적습니다.

확인하지 못했거나 번역·원문·표시 문맥이 바뀐 행은 `draft`로 두고
`ReviewedBuildId`를 비웁니다. 자동 검사, 패키지 생성, PR 병합은 게임 내 검수를
대신할 수 없습니다. 정식판을 배포해도 개별 행의 검수 기록은 바뀌지 않습니다.

### 정식 릴리스 기준

게임의 번역 대상 전체를 수록하고 다음 조건을 충족하면 개별 문구가 전부
`draft`여도 정식판을 낼 수 있습니다. 모든 문구를 게임에서 확인하거나 일정 비율
이상을 `approved`로 바꿀 필요는 없습니다.

1. 관리자는 [번역 대상 전체 수록](#번역-대상-전체-수록) 절차에 따라 설치된 지원 빌드와
   원문, 키, 서식, 용어를 대조합니다. 원문이 바뀐 항목을 다시 검토하고 검사 오류를 해결합니다.
   남은 경고는 배포에 미칠 영향을 확인합니다.
2. 배포할 버전으로 만든 설치 ZIP과 별도 번역 파일이 같은 내용을 담고 있는지 확인합니다.
   플러그인과 게임 파일의 해시, 파일 목록과 체크섬을 검증하고 설치·적용을 가로막거나
   플레이에 중대한 혼동을 주는 문제가 확인되면 해결할 때까지 정식 배포를 보류합니다.
   실행 코드가 바뀌면 [런타임 검증 절차](#product-runtime-composition-and-ownership)도 따릅니다.
3. 릴리스 안내에 지원 빌드, 수록 범위, 검수 승인 수와 초안 수, 확인하지 못한 범위와
   알려진 제약을 밝힙니다. 관리자가 변경 내용과 검증 결과를 검토한 뒤
   [출처·권리 확인과 보호된 배포 절차](#검토와-병합)를 거쳐 정식판 또는 시험판을 선택합니다.

설치된 게임과의 대조와 경고 검토는 관리자가 맡습니다. 공개 CI는 저장소의 원문 잠금
정보와 번역 파일을 검사하고, 릴리스 워크플로는 게시 전에 배포 파일도 검증합니다.

### 버전별 한국어 안내

릴리스 파일을 만들면 설치 ZIP에 넣을 `README.md`와 GitHub 릴리스 본문으로 사용할
`release-notes.md`가 자동으로 생성됩니다. 저장소의 README는 최신 정식판과 전체
릴리스 목록으로 연결되며 배포할 때 자동으로 커밋하지 않습니다.

별도 문안을 쓰지 않아도 GitHub에서 직전에 공개한 한국어 패치와 비교해 **달라진 점**을
작성합니다. 정식판과 시험판 모두 비교 대상입니다. 작성 중인 릴리스, 현재 태그와
버전 형식이 다른 태그는 제외합니다. 처음 실행된 릴리스 작업의 생성 시각을 기준으로
삼아 같은 작업을 다시 실행해도 그 뒤에 공개된 버전을 잘못 고르지 않습니다.

- 문구를 수정하거나 항목을 추가·제외한 경우 각각 개수와 주요 범주를 안내합니다.
  이름을 확인할 수 있는 구슬·유물·적·상태 효과 설명은 짧은 예시도 표시합니다.
- 게임 내 검수 상태만 달라진 경우는 문구 수정과 별도로 집계합니다.
  지원 빌드와 게임 파일, 플러그인이 바뀌었는지도 안내합니다.
- 비교할 이전 버전이 없으면 변경 기록을 연결합니다. 이전 버전의 파일을 받지
  못하거나 검증에 실패하면 배포를 중단합니다.

추가로 설명할 내용이 있으면 태그를 만들기 전에
`docs/release-changes/<전체 태그>.ko.md`에 공개할 한국어 문단이나 목록을 적고
해당 버전의 PR에서 검토하세요. 예를 들어 `peglin-ko-v1.2.0-rc.1`에는
`docs/release-changes/peglin-ko-v1.2.0-rc.1.ko.md`만 자동 요약 뒤에 덧붙입니다.
시험판용 문안은 정식판에 복사되지 않습니다.
[첫 정식판의 안내](docs/github-release.ko.md)는 당시 공개한 본문을 보관한 자료입니다.

## 관리자 내부 Pull Request 절차

관리자는 범주별 `translation/terms/<slug>.csv` 파일에서 수정할 문구를 찾고 필요한
행만 바꿉니다. 일반적인 번역 PR에서는 이 CSV 파일 외의 소스 잠금 파일, 용어집,
프로그램 코드와 GitHub Actions workflow를 수정하지 않습니다.

CSV는 UTF-8이며 열 순서와 이름을 그대로 유지합니다.

```csv
Term,Translation,Status,ReviewedBuildId,Comment
```

1. `Term` 값은 문구를 식별하는 키이므로 바꾸지 않습니다.
2. `Translation`에 제안하는 한국어 번역을 적습니다.
3. `Status`는 `draft`로 유지합니다. 관리자가 게임 화면과 빌드를 확인한 뒤 승인
   상태를 결정합니다.
4. `{0}`, `%s`, `<color>`, `[tag]`처럼 원문에 포함된 자리표시자와 마크업은
   삭제하거나 고치지 않습니다.
5. `ReviewedBuildId`는 비워 둡니다. 이 값은 관리자가 실제 게임 빌드를 검토한 뒤
   기록합니다.
6. `Comment`에는 문맥, 번역 의도나 확인이 필요한 내용을 간단히 적습니다.

값에 쉼표, 큰따옴표 또는 줄바꿈이 포함되면 표준 CSV 규칙에 따라 셀을
큰따옴표로 감싸고, 셀 안의 큰따옴표는 두 번 씁니다. `{0}`, `%s`, 태그와 기존
줄바꿈은 지우거나 바꾸지 않습니다.

관리자는 PR 설명에 수정한 `Term`과 파일 경로, 변경 전후 문구, 게임에서 확인한
위치를 적습니다. 아직 확인하지 못한 화면은 미검수로 표시합니다. 서로 관련된 변경을 한 PR에 묶어 검토합니다.

## 저장소에 포함하면 안 되는 자료

Peglin에서 추출한 영어 원문 표, 개발자 메모, 게임 파일이나 그 밖의 비공개 원본
자료를 이슈나 PR에 올리지 마세요. 번역 제안에 필요한 짧은 문맥만 직접 설명하고,
전체 원문 데이터 대신 용어 키를 사용해 주세요.

저장소의 MIT 라이선스는 직접 작성한 코드, 도구와 안내 문서에 적용되며
`translation/`의 게임 관련 번역 자료에는 적용되지 않습니다. 제안할 문구를
공개하고 이 패치에서 사용할 권한이 있는지 확인한 뒤 이슈를 제출해 주세요.
번역 문구를 제안하는 이슈를 제출하면, 제출자는 자신이
보유하거나 허락받은 권한 범위에서
프로젝트가 해당 문구를 저장소와 패치에 복제·수정·배포하고, 패치 사용자가 패치의
일부로 해당 문구를 사용할 수 있도록 비독점적이고 전 세계에서 유효한 무상 이용
허락을 부여합니다. 이 허락은 Peglin 또는 게임 내 콘텐츠의 권리까지
포함하지 않으며, 게임 권리자의 허락을 대신하지 않습니다. 필요한 권한을 보유하지
않았거나 확인할 수 없다면 해당 번역 문구를 제출하지 마세요. 이슈 양식의
권한 확인 항목에 동의해 주세요. 확인이 없는 외부 제안 문구는 번역 패치 릴리스
대상이 되지 않습니다. 관리자는 내부 PR에서 해당 권한을 확인합니다.

MIT 라이선스는 Peglin이나 게임 내 콘텐츠에 대한 권리를 부여하지 않습니다.
자세한 내용은 저장소의 [번역 자료 고지](TRANSLATION-NOTICE.txt)를 참고하세요.

## 검토와 병합

모든 PR은 최신 커밋에서 `validate`, `csharp-build`, `Security scan summary` 검사를
모두 통과해야 합니다. 번역 문구가 포함된 PR에서는 해당 문구의 사용 권한도 확인합니다.
승인된 자동화가 작성한 PR은 저장소 관리자가 최신 PR 헤드를 검토한 뒤 직접 병합합니다.
관리자가 작성한 PR은 필수 승인 수가 0이므로 자체 승인이 필요하지 않습니다. 관리자도
모든 필수 검사가 성공한 뒤 보호 규칙을 우회하지 않고 수동 병합합니다. 자동 병합은
사용하지 않습니다.
수정 요청이 남으면 해당 PR에서 내용을 보완해 주세요.

관리자가 이슈 제안을 반영할 때도 해당 이슈에서 사용 권한을 확인하고 PR을 열어 위의
보호된 병합 절차를 따릅니다. 릴리스 출처 검증기는 기존에 직접 반영된 번역 CSV 전용
단일 부모 이슈 커밋을 검사하는 경로를 유지합니다. 이 경우 커밋 메시지 마지막 줄에
`Issue: #번호`가 있고 해당 커밋에서 `validate`와 `csharp-build`가 모두 성공해야 합니다.
이 경로는 현재 보호 규칙을 우회할 권한을 주지 않습니다.

병합이나 이슈 반영만으로 릴리스가 생성되지는 않습니다. 관리자가 공개를 결정하면
`master`의 최신 커밋에 새 주석 태그(annotated tag)를 만들고 푸시합니다. 태그 대상이
현재 `master` 최신 커밋이 아니거나 출처 검증을 통과하지 못하면 릴리스가 거부됩니다.
태그는 덮어쓰거나 삭제하지 마세요.

| 버전 태그 예시 | GitHub Release | 번역 검수 상태 |
| --- | --- | --- |
| `peglin-ko-v1.0.0-rc.1` | 시험판(prerelease) | 초안 포함 또는 전체 승인 |
| `peglin-ko-v1.0.0` | 정식판 | 초안 포함 또는 전체 승인 |

`pyproject.toml`의 도구 버전이나 플러그인 버전과 별도로 번역 패치 버전을 정합니다.
태그의 `-rc.N` 접미사로 시험판 여부를 결정합니다. 한 항목이라도 초안이면 패키지의
검수 상태는 `draft`이고, 모든 항목이 승인되면 `approved`입니다.
태그를 푸시하기 전에 대상 커밋의 필수 검사가 성공했는지 확인하세요.
PR을 통해 반영한 커밋은 관리자 작성 여부와 관계없이 해당 PR 본문에 번역 기여 이용
허락 확인이 있어야 릴리스 출처로 인정됩니다. 아래는 시험판 태그를 만드는 예시입니다.

```sh
git fetch origin master
git tag -a peglin-ko-v1.0.0-rc.1 origin/master -m "Peglin Korean Revised v1.0.0-rc.1"
git push origin peglin-ko-v1.0.0-rc.1
```

태그 생성 규칙은 현재 관리자 계정 `PiesP`만 허용하고, 생성한 태그는 수정·삭제할 수
없게 설정되어 있습니다. 인증된 관리자 Git 계정으로 태그를 푸시해야 합니다. Actions의
`GITHUB_TOKEN`으로 태그를 만들면 태그 푸시 워크플로가 시작되지 않습니다. 릴리스
워크플로가 실패하면 Actions에서 실패한 실행을 다시 실행하세요.

## Automation command catalog

Python is the primary language for handwritten repository automation. The
`peglin-l10n` entry point is declared in `pyproject.toml`; `uv.lock` and
`[tool.maintenance]` select dependencies and runtimes. Use the locked Python
3.14 maintenance environment for local package commands. Install the uv version selected by
`[tool.maintenance]`, confirm it with `uv --version`, then run
`uv sync --locked --python 3.14`. C# under `plugin/` is product
code; workflow YAML, lockfiles, and generated release files are not scripts.
The [validation workflow](.github/workflows/validate.yml) runs both the Python
maintenance and minimum-supported compatibility lanes. The
[runtime check](.github/scripts/verify_python.py) owns the exact patch floors.
Use the [project manifest](pyproject.toml) for package and Ruff compatibility.

The default locked install covers game extraction, contribution checks and public
release assembly. The built-in reader supports the stripped little-endian Unity
2022.3 v22 Windows files used by the supported build. It resolves the language
object in `resources.assets` and verifies its script in the adjacent
`globalgamemanagers.assets`. New manifests record `scriptAssetSha256` in place
of `unityPyVersion`. Existing snapshots remain usable after the same source and
CSV checks. Unsupported asset layouts fail before output is written.
The empty `extract` extra preserves older command lines. Keep the complete
`uv.lock` graph in security scans.

The package uses `uv_build` for the maintained full-checkout editable workflow.
Build and sync with the uv version selected by `[tool.maintenance]`; its bundled
backend is the tested version. Other PEP 517 frontends resolve a backend within
the compatible `[build-system].requires` range. A uv upgrade or range change requires rebuilding
the wheel and sdist and rechecking installed CLI and release behavior. The sdist
intentionally contains only the Python package, license, and build metadata.
Game-backed commands and public release assembly need the full checkout,
including plugin and translation inputs; a standalone wheel or sdist is not a
supported release source.

Check maintained Python code before committing with `uv run --locked ruff check .`
and `uv run --locked ruff format --check .`. Use `uv run --locked ruff format .`
to apply the configured formatting.

### Protected merge security policy

`security.yaml` emits `Security scan summary` on every PR, default-branch push,
scheduled scan and manual scan. Its required producer is GitHub Actions (App ID
15368), alongside the unchanged `validate` and `csharp-build` checks. Success
requires a completed clean OSV scan of both `uv.lock` and
`plugin/packages.lock.json`, successful SARIF upload, and completion of all three
CodeQL language lanes. Failed, cancelled, unexpectedly skipped or missing work
cannot pass. CodeQL completion does not mean zero CodeQL alerts; no separate
code-scanning finding-severity rule is declared here.

The OSV findings policy has no exceptions: every reported finding blocks merging.
The helper supplies an empty scanner configuration outside the source checkout,
so candidate-local ignore files do not authorize exceptions. Findings and valid
reports from operational failures remain uploadable without making the policy
pass. Missing, empty, malformed or stale reports fail. A future exception needs a
separately reviewed policy change naming the advisory, package/version and lockfile,
rationale, owner and expiry or review trigger; a candidate must not grant itself
an ignore or select its own trusted baseline. Native auto-merge stays disabled;
release-tag protection and manual release admission remain separate.

Activate a new required context only after its PR producer has been observed.
Preserve the existing app-bound names and all other protection fields. If a
producer fails, repair or revert it through a protected PR while retaining the
last verified required contexts; never remove a failing gate to make a merge pass.


### .NET SDK selection

Public C# builds, CodeQL's C# build and `build-candidate` use the
SDK selected by the root `global.json`. Run `dotnet --version` from the repository
root and check that it matches `sdk.version`. If it differs or the SDK is missing,
install the selected version and check again. Local `build-candidate` invokes
`dotnet` from the selected project's directory. This defaults to `plugin/`
and can be another in-checkout project. Running `dotnet --version` outside
the checkout may select a different policy.

`rollForward: disable` requires the exact SDK. This fixes the build tool alongside
the NuGet locks; adopting a security update requires changing `global.json` and
revalidating public-stub and plugin builds. CI installs the SDK from that same
file. Both public-stub and CodeQL C# phases print and verify the selected SDK.

| Public command | Purpose and implementation | Runtime and prerequisites | Inputs, outputs, side effects, tests |
| --- | --- | --- | --- |
| `peglin-l10n extract` | Read the installed I2 table; `cli.py`, `extract.py` | Python 3.14 maintenance runtime, supported local Peglin installation | `--game-root`, optional `--output-dir`; writes an immutable `terms.csv`/`source.json` snapshot; package tests |
| `peglin-l10n build-patch` | Validate translations against a local game snapshot; `cli.py`, `patching.py`, `validation.py` | Same local game | Game, translations, glossary, snapshot/output paths; writes snapshot and overlay JSON; package tests |
| `peglin-l10n build-candidate` | Build the plugin and install ZIP from a local game; `cli.py`, `candidate.py` | Same local game, SDK from `global.json`, locked NuGet inputs | Game, plugin, source and output paths; invokes `dotnet`, writes snapshot, overlay and ZIP; package tests |
| `peglin-l10n build-local-candidate` | Build a private draft install ZIP from sparse local edits; `local_candidate.py`, `candidate.py` | Trusted full checkout, matching Steam Peglin installation, POSIX file permissions | `--game-root`, `--edits`, `--output-dir`; reads the installed game and verifies the retained DLL, writes only the private ZIP; `test_local_candidate.py` |
| `peglin-l10n build-release-candidate` | Build source-locked public files without a local game; `cli.py`, `release.py`, `candidate.py`, `player_docs.py`, `release_changes.py` | Python 3.14 maintenance runtime, default locked environment on Linux, tracked plugin DLL and source lock | Full source revision, reserved tag, translations, lock and output directory; writes overlay, ZIP, notices, manifest, notes and checksums. Optional `--footprint-report` writes a separate JSON report from a clean full-SHA checkout; `test_public_release.py` |
| `peglin-l10n lint-overrides` | Lint public translation CSVs; `cli.py`, `validation.py` | Locked package environment | Translation directory; JSON summary on stdout and diagnostics on stderr, no writes; package tests and `validate.yml` |
| `peglin-l10n validate` | Compare source snapshot and translations; `cli.py`, `validation.py` | Locked package environment and local snapshot | `--terms`, translations, glossary, optional source manifest; JSON summary and diagnostics, no writes; package tests |
| `peglin-l10n diff` | Compare two snapshots; `cli.py`, `diffing.py` | Locked package environment and two local snapshots | `--old`, `--new`, optional `--output`; JSON stdout or report file; package tests |
| `peglin-l10n fingerprint` | Compute one source row fingerprint; `cli.py`, `fingerprints.py` | Locked package environment and local `terms.csv` | `--terms`, `--term`; JSON stdout, no writes; package tests |

### Private local edits

Supply a UTF-8 JSON file up to 1 MiB with edits you independently have
permission to use. Each unique key must already exist in
[`translation/source-lock.json`](translation/source-lock.json). Its value
must contain exactly `translation` and `sourceFingerprint`. Copy the
fingerprint for that key from the lock. Changed entries must preserve the
protected tokens and use balanced markup. The same two sprite tag repairs as
in the public validator apply only to their exact build, key and fingerprint.
The following example uses an invented key and fingerprint.

```json
{
  "Example/Label": {
    "translation": "예시 {0}",
    "sourceFingerprint": "0000000000000000000000000000000000000000000000000000000000000000"
  }
}
```

From the trusted full checkout, pass the Steam installation and a private POSIX
directory outside the game and checkout. These commands use a new directory in
the user's home folder. Place the edit file in the home folder first.

```sh
mkdir -m 700 "$HOME/peglin-local-candidates"
uv run --locked peglin-l10n build-local-candidate \
  --game-root "/path/to/steamapps/common/Peglin" \
  --edits "$HOME/peglin-local-edits.json" \
  --output-dir "$HOME/peglin-local-candidates"
```

The command checks the Steam build, Unity version and both game-file hashes
before packaging. It reads the installed table in memory, verifies the tracked
plugin and uses the same plugin bytes in the ZIP. It neither compiles the
plugin nor writes a game snapshot. The overlay contains only changed entries
and marks each one as a draft. Unedited entries keep their installed values.

The output file is `PeglinKoreanRevised-local-<build>-<asset-prefix>.zip`
with mode `0600`. A successful build replaces the previous file of that name.
Use a separate output directory to keep another variant. An empty edit object
or edits identical to the installed Korean leave any previous ZIP untouched.
Keep the edits and ZIP private. The tool cannot verify permission to use the
edits or establish translation approval or redistribution rights.

### Product runtime composition and ownership

The required `Plugin : BaseUnityPlugin` is the framework composition root. It
loads an `OverlayPackage` before registering the scene callback, verifies the
installed game files synchronously before starting translation work, and owns
one `OverlaySession`. The package holds accepted terms and expected file hashes;
`SourceVerifier` owns the game-file hash decision. The session owns bounded
initial and scene polling, stable applied-source identity and late-callback
rejection. `I2LocalizationAdapter` owns I2 subscriptions and term writes behind
the session's batch localization port. `OnDestroy` detaches the scene callback
and disposes the session/adapter once; it does not restore previous translations.
The dependency-free `tests/csharp/OverlaySessionContracts` runner checks bounded
polling, stable source identity, update decisions and teardown under the pinned
SDK. Public stubs and this runner cannot establish actual I2/game behavior.
These are product-owned collaborators under the
[common composition policy](https://github.com/PiesP/.github/blob/master/MAINTENANCE_POLICY.md#composition-and-behavioral-contracts),
while `BaseUnityPlugin` remains the required external framework boundary.

The `build-candidate` command inventories the selected project's
SDK-default `.cs` compile inputs plus its project, NuGet configuration and lock
file. It records their path-bound digest in the candidate manifest and compares
the inventory and digests before and after compilation. These checks cannot
detect a change that is reverted between observations. The tracked release
DLL and source lock below bind the new game-reference build; the older retained
receipt belongs to its historical source and DLL. Game-runtime qualification of
the newly built candidate is required before integration.
The [existing candidate command](#automation-command-catalog) retains its own
package and game-input validation.
`build-candidate --plugin-project` must point to a project inside the current
checkout's source root. A project in a separate source tree is not supported.

The candidate packaging boundary validates the captured overlay bytes against
the supported runtime contract before creating or replacing an install ZIP.
All candidate routes require integer `schemaVersion: 1`, the Peglin/ko overlay identity,
`draft` or `approved` status, string Steam app ID `1296610`, the existing safe
build ID and lowercase SHA-256, and a nonblank string Unity version. Terms must
form a nonempty object with nonblank keys and object values containing nonblank
string `translation` fields. Whitespace-only values are rejected; accepted
strings, optional metadata, formatting and Korean bytes are preserved verbatim,
with the manifest hashing that same byte snapshot.

The `build-candidate` command validates before compilation and again after it.
It rejects invalid input before starting compilation and checks the overlay
and installed file identities again before replacing an existing ZIP. The producer emits this shape,
the C# reader independently fails closed, and the release verifier continues
to own archive/source/hash consistency. Extending the existing Python loader
closes the incomplete packaging check without a dependency or generated-schema
layer; keeping the old split would knowingly accept unusable candidates.
Python fixture packaging and public-stub C# builds do not establish game
execution. Runtime code, the retained DLL and supported-game identity remain
separate qualification boundaries.

`build-release-candidate --output-dir` requires an absent path with an existing
parent directory. The command creates that directory exclusively, so a repeated
build or a competing creator cannot overwrite a previous generation. Use a new
path for each attempt, including a retry after failure. An invalid tag or review status is
rejected before the directory is created. The tag alone sets `prerelease`.
The aggregate `status` records translation review for either channel.
The ZIP README derives its build and counts from the packaged overlay and
stays identical across tags for the same inputs. The release notes also include
the tag, exact ZIP filename, source revision, automatic comparison and
optional public Korean highlights. The pinned publisher supplies the versioned Korean title and
passes the same notes file to GitHub and the asset list.

For an offline comparison, pass `--previous-release DIR` to
`build-release-candidate`. Use the preceding release's verified
`release-manifest.json` and standalone translation JSON in that directory.
The CLI checks the overlay against the manifest before creating the release
directory. It does not contact GitHub or attest the origin of local inputs.
Without this input, a local preview uses the matching optional highlights
or a link to the tag's history. The hosted workflow selects the input automatically.

The read-only build job reads the original workflow run's creation time with
`actions: read`. It selects the most recently published versioned release
at or before that time, using the higher release ID to break a tie. It binds
the previous immutable release to its annotated tag and commit, checks both
JSON downloads against GitHub sizes and SHA-256 digests, and stages them
outside the upload directory. The comparison uses exact term keys and displayed
translations. It never copies previous text, arbitrary commit messages or
maintainer comments into the generated summary.

A write failure or interruption may leave a partial directory. Preserve it for diagnosis
or remove it deliberately after inspection. Do not upload or publish it. The checksum
list is written last and a generation is usable only after the command succeeds
and the maintained artifact verifier accepts all seven files. An interruption
after the checksum write may leave a complete, verifiable set even if the caller
did not observe success. These are application-level completion rules, not a
power-loss durability guarantee or a transaction across seven files. Python
3.11 [`os.replace`](https://docs.python.org/3.11/library/os.html#os.replace)
protects individual file replacements but cannot atomically
replace a populated directory. The release workflow supplies a fresh runner
temporary path and uploads only after the build step succeeds. A stable logical
output path is not required by the maintained CLI or workflow callers.

For a nonpublishing size review, run `build-release-candidate` from a clean
full-SHA checkout with `--footprint-report` pointing outside `--output-dir`.
The optional report reconciles the six install-ZIP members, compressed member
bytes and container overhead with the actual ZIP length and hashes. The overlay
is also a separate release asset, so its standalone bytes are not added to the
installed ZIP total. The tracked release DLL is identified separately from a
public-reference or installed-game build. Keep the report and comparison decision
in the owning review record; it is not an eighth public release file.

The tracked DLL and `translation/source-lock.json` bind the complete current
compile-input inventory and the newly built DLL bytes. Release validation
rejects extra, removed or modified SDK-default C# inputs and mismatched DLLs.
The old `translation/runtime-retention.json` remains byte-for-byte historical
evidence for the earlier DLL at source `c68920cacea8b052cf67894f9117aabf43fdd32a`;
it is not a receipt for the composed implementation. Git history retains the
old source and binary. The new association still requires fresh game-runtime
qualification before integration or public release. The supported-game file
hashes and translation status remain unchanged. The optional footprint report
identifies the current source digest and does not treat the historical receipt
as a current runtime credential.

| Workflow helper | Runtime, inputs and effects | Tests |
| --- | --- | --- |
| `python3 .github/scripts/resolve_toolchains.py` | Bootstrap Python on Ubuntu before setup-python or `uv`; reads only `pyproject.toml` with standard-library `tomllib`, appends validated Python/uv versions to `GITHUB_OUTPUT`. It cannot import installed project dependencies or assume a newer bootstrap Python. | `test_toolchain_selection.py` |
| `python3 .github/scripts/build_public_stub_plugin.py stubs <reference-directory>` | Ubuntu system Python 3.11 or newer and .NET SDK, before CodeQL initialization; checks all four public-stub lockfiles, restores and builds three projects with locked inputs, then copies four reference DLLs into a private directory. No package install or game DLL input. | `test_public_stub_build.py`, hosted `csharp-build` and CodeQL C# jobs |
| `python3 .github/scripts/build_public_stub_plugin.py plugin <reference-directory>` | Same system Python and .NET SDK, after CodeQL initialization for C#; checks the plugin lockfile and four public DLLs, restores and builds the plugin with a private temporary MSBuild target removed after use. | `test_public_stub_build.py`, hosted `csharp-build` and CodeQL C# jobs |
| `python3 .github/scripts/run_osv_scan.py` | Ubuntu system Python 3.11 or newer and Docker in `security.yaml`; reads `RUNNER_TEMP`, `GITHUB_WORKSPACE`, `OSV_SCANNER_IMAGE`, and `GITHUB_OUTPUT`, removes stale SARIF, supplies an empty ignore policy, scans both lockfiles, validates the report structure and appends `report=true` for uploadable SARIF. Findings and operational failures remain nonzero; only a clean completed scan emits `policy=clean`. See the protected merge security policy above. | `test_osv_scan.py`, hosted OSV job |
| `python3 .github/scripts/verify_release_source.py` | Source-eligibility job after read-only checkout and Python setup; reads tag, actor, source and repository environment, invokes `gh api` with inherited `GH_TOKEN`, and writes eligibility/source/tag/tag-object outputs. It never publishes. | `test_release_source_policy.py` |
| `python3 .github/scripts/prepare_release_comparison.py` | Eligible tag builds only. Uses read-only `gh api` to select and stage two previous public JSON assets in runner temporary storage. Outputs the directory path or an empty value when no previous version exists. | `test_release_changes.py`, `test_release_workflow.py` |
| `python3 .github/scripts/verify_release_artifacts.py` | Publication job, standard library only, from a reviewed immutable trusted checkout; reads downloaded current-run files and verified source/tag environment; appends release outputs only after every check passes. No candidate import/install or network call. | `test_release_artifact_verifier.py` |
| `python3 .github/scripts/publish_release.py` | Publication job after successful artifact verification; uses inherited `GH_TOKEN`, rechecks the annotated tag object through `gh api`, then passes the verified seven assets to `gh release create` as an argument vector. | `test_release_publisher.py` |

`validate.yml` and the build job in `release-translation.yml` use locked `uv`
for installation, Python lint and formatting, compilation, test discovery and
translation lint. On eligible tag pushes, the build job also runs
`build-release-candidate`; `upload-artifact` stores its outputs for the same
workflow run. The eligibility job verifies the tag, latest `master` source,
permission-confirmed contribution and both app-bound required checks on the exact
PR head and merged source commit. The legacy single-parent CSV-only issue source
path also requires both checks on the exact source commit. The release
workflow can also be started manually from the default branch to verify the
hosted release toolchain and shared quality gates. This manual run skips source
eligibility, release-file creation, artifact upload and publication; it does not
qualify a tag for release. The publication job has `contents: write`; its
downloaded candidate files are data, while the
verifier must come from a separately reviewed immutable full commit SHA with
`persist-credentials: false` and no candidate dependency install. Only then
may verifier outputs reach the tag-object recheck and release creation.
`release-translation.yml` is the authority for the reviewed helper commit. The
publication checkout loads only the two standard-library helper files into
`.trusted-release`, separately from downloaded artifacts; it does not install
the candidate package. When updating a helper, land and verify its code first,
then update this immutable pin in a separate reviewed change. Roll back by
restoring the previous reviewed pin; candidate source/tag identity stays in the
eligibility outputs. `test_release_artifact_verifier.py` and
`test_release_workflow.py` cover the CLI contract and trusted workflow wiring.

Remaining workflow `run:` blocks are short shell adapters: checkout/setup action
inputs are YAML; `python3` and `uv` commands start named helpers or package
checks. The release-source step retains a `set -euo pipefail` guard around one
Python command; the ineligible-source step emits a diagnostic and fails. The
multi-line release-candidate command passes four environment values as
arguments. The OSV image digest and permissions remain in `security.yaml`.
`security.yaml` and `csharp-build.yml` invoke the same Python build helper for
locked public reference-stub and plugin builds. These hosted builds use public
stubs, not game DLLs. On interruption, the build helper stops and reaps its
direct `dotnet` child and removes its temporary target; it does not create or
manage a process group. Test-created executable stand-ins exercise process
boundaries; they are fixtures, not operational shell automation. The release
workflow's artifact validation and release argument/tag checks live in its
Python helpers. Review the bootstrap constraint whenever
the runner Python, manifest parser or dependency order changes; review every
remaining inline block when its policy, permissions, source, outputs or
external command changes. `candidate.py` invokes `dotnet` through an argument
list; `verify_release_source.py` and the publisher likewise invoke `gh` without
shell interpolation. The maintainer's manual `git fetch/tag/push` example
above is a human release action, not a CI script.
