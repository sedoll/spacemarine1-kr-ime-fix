# Warhammer 40,000: Space Marine — Windows 11 IME Fix & 신규 한글패치

**《Warhammer 40,000: Space Marine - Anniversary Edition》 (Steam AppID: `55150`)** 을 Windows 11 환경에서 쾌적하게 플레이하기 위한 **① Windows 11 IME/TSF 프레임 드랍 픽스(`version.dll`)** 와 **② 처음부터 새로 제작한 전체 한글패치 + Noto Sans KR 벡터 폰트 패처** 프로젝트입니다.

---

## 스크린샷

| 일시 정지 및 임무 목표 | 온라인 메뉴 | 게임플레이 옵션 |
| :---: | :---: | :---: |
| ![일시 정지 메뉴](images/pause_menu.jpg) | ![온라인 메뉴](images/online_menu.jpg) | ![게임플레이 옵션](images/gameplay_options.jpg) |

---

## 주요 기능

### 1. Windows 11 IME/TSF 프레임 드랍 픽스 (`ime_fix/`)
Windows 11의 신형 Microsoft 입력기(TSF)가 구형 게임 엔진과 충돌해 발생하는 심각한 프레임 드랍 및 입력 끊김을 **윈도우 전역 IME 설정을 건드리지 않고** 해결합니다.
* `SpaceMarine.exe`(32비트)와 같은 폴더에 프록시 `version.dll`을 배치하는 방식
* 프로세스 로드 시점에 `ImmDisableIME(-1)` 및 `ImmDisableTextFrameService(-1)` 호출
* 원본 `SpaceMarine.exe`를 수정하지 않아 원복이 간편(파일 1개 삭제)하며, `dinput8.dll`을 쓰는 CPU 코어 픽스(`SpaceMarineCoreFix`)와도 충돌하지 않음

### 2. 신규 전체 한글패치 & Noto Sans KR 폰트 패처 (`ko_patch/`)
기존 비공식 패치 파일을 전혀 사용하지 않고, 원본 게임 데이터 구조를 분석해 처음부터 새로 제작한 패처입니다.
* **전체 텍스트 한국어화:** 캠페인 자막·대화, 메뉴, 옵션, 무기·특전(퍽) 설명, 로딩 팁, 오디오 로그, 온라인/익스터미나투스/도전과제 등 총 **9,845개** 항목 번역 (내부 식별자/개발용 문자열 448개 제외)
* **무료 오픈소스 폰트 적용:** **Noto Sans KR (SIL OFL 1.1)** 등 로컬 TrueType 폰트(`.ttf`)에서 2,799개 벡터 글리프를 추출해 Scaleform `DefineFont3` (`Medium` / `Bold`)로 직접 빌드
* **안전한 로컬 패치:** 게임 원본 에셋이나 타인의 패치 파일을 재배포하지 않고, 사용자의 게임 폴더 원본 파일을 자동 백업(`_backup_english/`)한 뒤 로컬에서 직접 패치
* **100% 무결성 검증:** 모든 `%...%` 플레이스홀더 보존, EUC-KR 호환 문자 검증, 비디오 옵션 설명 텍스트 겹침 수정 반영

---

## 설치 방법

### 방법 1: 원클릭 설치 파일 사용 (가장 쉬움, Python 불필요)
1. 오른쪽 **Releases** 탭에서 `SpaceMarine_KR_IME_Patcher.exe` (또는 `SpaceMarine_KR_IME_Patcher_v1.0.0.zip`)를 다운로드합니다.
2. `SpaceMarine_KR_IME_Patcher.exe`를 더블클릭 실행하면 스팀 게임 경로를 자동 감지합니다.
3. 메뉴에서 원하는 항목을 선택하세요:
   - `[1] IME 픽스 + 한글패치 모두 설치 (권장)`
   - `[2] Windows 11 IME 픽스 (version.dll)만 설치`
   - `[3] 한글패치만 설치`
   - `[4] 전체 원복 (영문 원본 복구 + version.dll 제거)`

### 방법 2: `.bat` 또는 Python 직접 실행
저장소를 클론/다운로드한 뒤 `install.bat`을 더블클릭하거나 아래 명령을 실행합니다.

```bash
pip install -r ko_patch/requirements.txt
python ko_patch/patch.py --game-dir "D:\SteamLibrary\steamapps\common\Warhammer 40,000 Space Marine"
```

* 기본으로 Windows에 설치된 `NotoSansKR-VF.ttf`(없으면 `malgun.ttf`)를 사용합니다.
* 원하는 무료 TrueType 폰트(`.ttf`)를 지정하려면 `--font` 옵션을 사용하세요:
  ```bash
  python ko_patch/patch.py --game-dir "게임폴더경로" --font "C:\Windows\Fonts\NotoSansKR-VF.ttf"
  ```

### 영문 원본으로 복구
`uninstall.bat`을 실행하거나 아래 명령을 입력합니다.
```bash
python ko_patch/patch.py --restore
```

---

## 폴더 구조

```text
.
├── ime_fix/
│   ├── version_proxy.cpp   # 32-bit version.dll 프록시 (ImmDisableIME + ImmDisableTextFrameService)
│   ├── version.def         # version.dll 17개 export 정의
│   └── build.bat           # MSVC x86 빌드 스크립트
├── release/
│   └── version.dll         # 빌드된 32-bit IME 픽스 DLL
├── ko_patch/
│   ├── patch.py            # ucs.pc + ui_common_pc.oppc(DefineFont3) 통합 패처
│   ├── translations_ko.json # 9,845개 신규 한국어 번역 데이터
│   └── requirements.txt    # fonttools
├── images/                 # 적용 스크린샷
├── LICENSE                 # MIT License
└── README.md
```

---

## 주의사항

> **비공식 팬 패치입니다. 사용에 따른 책임은 사용자에게 있습니다.**

1. **기존 한글패치가 설치된 경우**
   * 패처는 최초 실행 시 현재 게임 폴더의 파일을 `_backup_english/`에 백업합니다.
   * 이미 다른 비공식 한글패치가 설치되어 있다면 **반드시 스팀에서 `속성 → 설치된 파일 → 게임 파일 무결성 검사`로 영문 원본을 복구한 뒤** 이 패처를 실행하세요.
2. **멀티플레이 / 익스터미나투스 관련**
   * **IME 픽스(`version.dll`)** 는 원본 게임 파일을 수정하지 않아 멀티플레이에 영향을 주지 않습니다.
   * **한글패치(`ucs.pc`, `ui_common_pc.oppc`)** 는 게임 데이터 파일을 변경하므로, 멀티플레이 중 문제가 발생하면 `uninstall.bat` 또는 패처 메뉴 `[4] 전체 원복`으로 영문 원본으로 되돌려 플레이하세요.
3. **게임 내 한글 채팅 불가 (`version.dll`)**
   * IME/TSF 비활성화 패치 적용 시 게임 프로세스 내 입력기가 꺼지므로, 게임 내 채팅창에서는 영문만 입력할 수 있습니다.
   * `dinput8.dll`을 사용하는 고코어 CPU 크래시 픽스(`SpaceMarineCoreFix`)와는 충돌하지 않고 함께 사용할 수 있습니다.
4. **Windows SmartScreen / 백신 경고 안내**
   * `SpaceMarine_KR_IME_Patcher.exe`(PyInstaller 패키징)와 `version.dll`은 코드 서명이 없는 오픈소스 빌드이므로 Windows Defender/SmartScreen 경고가 표시될 수 있습니다.
   * 불안하신 경우 이 저장소의 소스코드(`ime_fix/version_proxy.cpp`, `ko_patch/patch.py`)를 직접 확인한 뒤 `ime_fix/build.bat` 및 `python ko_patch/patch.py`로 직접 빌드·적용하실 수 있습니다.
5. **무결성 검사 및 번역 피드백**
   * 스팀 게임 파일 무결성 검사를 실행하면 한글패치 파일이 영문 원본으로 초기화되므로 패처를 다시 실행해 주세요.
   * 전체 9,845개 항목을 번역했으며, 플레이 중 어색한 번역이나 UI 겹침·잘림을 발견하시면 GitHub Issues로 제보해 주세요.

---

## 참고 및 면책 사항
* 본 프로젝트는 비공식 유저 패치이며, *Warhammer 40,000: Space Marine*의 모든 원작 권리는 Games Workshop, SEGA 및 Relic Entertainment에 있습니다.
* 게임 원본 바이너리 및 에셋 파일은 본 저장소에 포함되어 있지 않습니다.
