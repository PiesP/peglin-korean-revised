Windows용 Steam 페글린의 한국어 번역을 다듬은 첫 정식판입니다. 지원하는 게임 빌드는 **22988052**입니다. 게임 원본 파일은 바꾸지 않으며, 실행하려면 [페글린용 BepInEx 팩](https://thunderstore.io/c/peglin/p/BepInEx/BepInExPack_Peglin/)이 필요합니다.

**[v1.0.0 설치용 ZIP 다운로드](https://github.com/PiesP/peglin-korean-revised/releases/download/peglin-ko-v1.0.0/PeglinKoreanRevised-22988052-6625e7db.zip)** · [파일 확인용 SHA256SUMS.txt](https://github.com/PiesP/peglin-korean-revised/releases/download/peglin-ko-v1.0.0/SHA256SUMS.txt)

아래 **Assets**에서 직접 받으려면 `PeglinKoreanRevised-22988052-6625e7db.zip`을 선택하세요. **Source code** 압축 파일이나 별도 JSON 파일은 설치에 필요하지 않습니다. 기존 패치를 쓰고 있다면 아래 **업데이트와 복구**부터 읽어 주세요.

## v1.0.0에서 달라진 점

이전 시험판(rc.3)과 비교해 **문구 16개**를 다듬었습니다. 지원하는 게임 빌드와 플러그인은 그대로입니다.

- 공격할 때만 발동하는 효과와 구슬을 버려도 발동하는 효과를 구분했습니다. 다음 구슬에 더해지는 수치가 각각 일반 대미지와 치명타 대미지라는 점도 밝혔습니다.
- 적과 플레이어가 감염 상태일 때 각각 언제, 얼마나 체력을 잃는지 명확히 했습니다.
- 멀티볼과 연쇄 번개 등의 설명을 고치고 컨트롤러 보정 안내를 조작 순서에 맞춰 나눴습니다.

<details>
<summary>다운로드한 ZIP 확인하기</summary>

ZIP과 `SHA256SUMS.txt`를 같은 폴더에 받으세요. 그 폴더에서 PowerShell을 열고 다음 명령을 실행하세요.

```powershell
(Get-FileHash -Algorithm SHA256 .\PeglinKoreanRevised-22988052-6625e7db.zip).Hash
```

`SHA256SUMS.txt`에서 **ZIP 파일 이름이 적힌 줄**을 찾으세요. 그 줄의 앞 64자리와 명령 결과가 대소문자를 제외하고 일치해야 합니다. 다르면 설치를 중단하고 이 페이지에서 두 파일을 다시 받으세요.

</details>

## 처음 설치할 때

1. 페글린을 종료하고 아래에서 평소 실행 방법에 맞춰 BepInEx를 준비하세요.
   - **Steam에서 직접 실행** — 라이브러리에서 페글린을 우클릭하고 **관리 → 로컬 파일 찾아보기**를 선택하세요. BepInEx 팩을 별도 폴더에 풀고 `BepInExPack_Peglin` 안의 파일과 폴더를 `Peglin.exe`가 있는 게임 폴더로 옮기세요.
   - **Thunderstore Mod Manager 또는 r2modman** — 사용할 페글린 프로필에 팩을 설치하세요. 아래 단계에서는 게임 폴더 대신 선택한 프로필 폴더를 사용하고 게임도 매니저에서 실행하세요.
2. 게임을 한 번 실행하고 종료하세요. `BepInEx/config/BepInEx.cfg`를 메모장으로 열고 `[Preloader.Entrypoint]` 항목에서 `Type = MonoBehaviour`로 설정한 뒤 저장하세요.
3. 한국어 패치 ZIP을 별도 폴더에 푸세요. 그 안의 `BepInEx/plugins/PeglinKoreanRevised` 폴더를 통째로 게임 또는 프로필의 `BepInEx/plugins` 안에 복사하세요. `plugins` 폴더가 없으면 만드세요.
4. `PeglinKoreanRevised` 폴더 바로 아래에 `PeglinKoreanRevised.dll`, `overlay.json`, `manifest.json`이 있는지 확인하세요. 게임을 실행하고 언어 설정에서 **한국어**를 선택하세요.

## 업데이트와 복구

- **업데이트** — 게임을 종료하고 기존 `BepInEx/plugins/PeglinKoreanRevised` 폴더를 바탕 화면으로 옮겨 백업하세요. 새 ZIP에서 같은 이름의 폴더를 꺼내 원래 자리에 넣으세요. 두 버전의 파일을 섞지 마세요.
- **복구** — 게임을 종료한 뒤 새 패치 폴더를 게임 폴더와 프로필 폴더 밖으로 옮기세요. 이전 버전이 현재 게임 빌드를 지원할 때만 백업을 원래 위치로 돌려놓으세요.
- **삭제** — 게임을 종료한 뒤 `BepInEx/plugins/PeglinKoreanRevised` 폴더만 삭제하세요. 다른 모드가 사용할 수 있는 BepInEx와 설정 파일은 남겨 두세요.

## 번역이 바뀌지 않을 때

게임 파일이 지원 빌드와 다르면 패치가 적용되지 않습니다. 게임을 업데이트했다면 [호환되는 패치](https://github.com/PiesP/peglin-korean-revised/releases)가 있는지 먼저 확인하세요.

이번에 실행한 게임 또는 프로필 폴더의 `BepInEx/LogOutput.log`에서 `Peglin Korean Revised`를 검색하세요. `Loaded`는 패치 파일을 읽었다는 뜻이고, `Applied`는 번역을 게임에 반영했다는 뜻입니다. [로그별 해결 방법](https://github.com/PiesP/peglin-korean-revised/blob/master/README.md#적용-상태-확인과-문제-해결)도 참고하세요.

## 번역 범위와 오류 신고

번역 대상 **1,899개를 모두 수록**했습니다. 게임 화면과 동작을 확인해 개별 검수를 마친 항목은 아직 없습니다. 치유 슬라임의 발동 조건과 유물 두 개의 페그 아이콘 표시는 추가 확인이 필요합니다.

- [번역 및 표시 오류](https://github.com/PiesP/peglin-korean-revised/issues/new?template=translation-suggestion.yml) — 문제가 있는 문구와 장면을 알려 주세요. 수정안은 없어도 됩니다.
- [설치 및 실행 문제](https://github.com/PiesP/peglin-korean-revised/issues/new?template=patch-problem.yml) — 설치 방법, 게임과 BepInEx 버전, 관련 로그 몇 줄을 알려 주세요.

제보는 공개됩니다. 계정 이름과 개인 경로는 가리고 전체 로그, 세이브 파일, 게임 파일이나 DLL은 올리지 마세요.

<details>
<summary>지원 범위와 배포 정보</summary>

- 지원 대상은 위에 표시한 Windows용 Steam 빌드입니다. 게임 전체 플레이, Steam 연동과 DLC, 실물 그래픽 장치와 오디오 동작, 게임이 번역을 처음 불러오는 순서에 따른 동작은 이번 버전에서 별도로 검증하지 않았습니다.
- 원본 번역 표 1,912개 중 영어가 비어 있는 13개를 제외했습니다. 수록한 1,899개 항목의 검수 상태는 모두 `draft`입니다.
- [배포 소스](https://github.com/PiesP/peglin-korean-revised/commit/5ab23d3e19c83b09d2a944f9340493660bfbceb4) · [태그 peglin-ko-v1.0.0](https://github.com/PiesP/peglin-korean-revised/tree/peglin-ko-v1.0.0) · [번역 자료 권리 고지](https://github.com/PiesP/peglin-korean-revised/blob/peglin-ko-v1.0.0/TRANSLATION-NOTICE.txt)

</details>

페글린 개발사 및 배급사와 무관한 비공식 커뮤니티 패치입니다. 문의와 제보는 이 저장소에서만 받습니다. 개발, 번역, 검수, 테스트와 문서 작성에 AI를 사용했습니다.
