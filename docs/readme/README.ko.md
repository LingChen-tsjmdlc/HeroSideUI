# <picture><source type="image/svg+xml" srcset="assets/herosideui.svg">![HeroSideUI][cover]</picture>

<!-- markdownlint-configure-file
{ "MD033": { "allowed_elements": ["p","strong","img","br","sub","a",
  "picture","source","details","summary"] } }
-->

<p align="center">
  <strong>HeroSideUI</strong>는 Python 데스크톱 앱을 위한 61개 컴포넌트 그룹을 제공하는 PySide6
  라이브러리입니다.
</p>

<p align="center">
  <a
    href="https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/pyproject.toml"><img
    alt="HeroSideUI · main"
    src="https://img.shields.io/badge/dynamic/toml?url=https%3A%2F%2Fraw.githubusercontent.com%2FLingChen-tsjmdlc%2FHeroSideUI%2Fmain%2Fpyproject.toml&amp;query=%24.project.version&amp;label=main&amp;color=0072F5&amp;logo=github&amp;logoColor=white"></a>
  <a
    href="https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/pyproject.toml"><img
    alt="Python 3.10–3.14"
    src="https://img.shields.io/badge/Python-3.10%E2%80%933.14-blue?style=flat&amp;color=0072F5&amp;logo=python&amp;logoColor=white"></a>
  <a
    href="https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/pyproject.toml"><img
    alt="PySide6 Essentials 6.11+"
    src="https://img.shields.io/badge/PySide6-6.11%2B-blue?style=flat&amp;color=0072F5&amp;logo=qt&amp;logoColor=white"></a>
  <a
    href="https://github.com/LingChen-tsjmdlc/HeroSideUI/actions/workflows/ci.yml"><img
    alt="CI"
    src="https://img.shields.io/github/actions/workflow/status/LingChen-tsjmdlc/HeroSideUI/ci.yml?branch=main&amp;label=CI&amp;logo=githubactions&amp;logoColor=white"></a>
  <a
    href="https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/LICENSE"><img
    alt="MIT"
    src="https://img.shields.io/github/license/LingChen-tsjmdlc/HeroSideUI?label=license&amp;color=0072F5&amp;logo=opensourceinitiative&amp;logoColor=white"></a>
  <br>
  <sub>
    <a href="../../README.md">English</a> ·
    <a href="README.zh-CN.md">简体中文</a> ·
    <a href="README.ja.md">日本語</a> ·
    <strong>한국어</strong> ·
    <a href="README.es.md">Español</a> ·
    <a href="README.fr.md">Français</a> ·
    <a href="README.de.md">Deutsch</a> ·
    <a href="README.ru.md">Русский</a> ·
    <a href="README.pt-BR.md">Português (BR)</a>
  </sub>
</p>

## HeroSideUI를 선택하는 이유

HeroSideUI는 HeroUI v2의 디자인을 Qt Widgets에 적용합니다. 기존 PySide6 앱에서 버튼 하나만 바꾸거나 시작
화면부터 시스템 트레이까지 같은 디자인을 사용할 수 있습니다.

- **점진적 도입** — 기존 시그널과 슬롯, 이벤트 루프를 유지하면서 같은 레이아웃에 HeroSideUI와 기본 Qt 위젯을 함께 배치할
  수 있습니다.
- **자유로운 구성** — `Window.set_center()`로 기존 검색창을 제목 표시줄에 배치하세요. 카드와 미디어 컨트롤에도 직접
  만든 `QWidget`을 추가할 수 있습니다.
- **일관된 디자인** — 색상, 글꼴, 모서리 반경을 한 번에 설정하고 시스템 테마를 따를 수 있습니다. 플로팅 레이블, 체크 표시, 탭에
  애니메이션이 내장되어 있습니다.
- **데스크톱 상호작용** — 같은 `ContextMenu`를 오른쪽 클릭 메뉴로 열거나 텍스트 선택을 유지한 채 플로팅 도구 모음으로
  표시할 수 있습니다.
- **선택 상태 관리** — `Select`와 `Tree`가 선택 상태를 직접 관리하거나 앱에서 제어할 수 있습니다.
- **선택적 미디어 기능** — 기본 구성에는 PySide6 Essentials를 사용합니다. 오디오와 동영상 재생에는 `media`
  옵션으로 Qt Multimedia를 추가하세요.

## 빠른 시작

1. **Git으로 HeroSideUI 설치**

   ```bash
   pip install git+https://github.com/LingChen-tsjmdlc/HeroSideUI.git@main
   ```

2. **`main.py` 파일 만들기**

   ```python
   from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
   from hero_side_ui import Button, HeroSideUIProvider, ThemeProvider

   app = QApplication([])
   HeroSideUIProvider.setup(app, theme="auto")

   window = QWidget()
   layout = QVBoxLayout(window)
   button = Button("테마 전환", color="default")
   button.clicked.connect(ThemeProvider.instance().toggle)
   layout.addWidget(button)
   window.show()
   app.exec()
   ```

3. **`python main.py` 실행하기**
   **테마 전환**을 클릭하면 라이트 모드와 다크 모드가 전환됩니다.

## 컴포넌트 목록

- **창과 데스크톱**　[`Window`][Window] · [`SplashScreen`][SplashScreen] ·
  [`MenuBar`][MenuBar] · [`SystemTray`][SystemTray] ·
  [`ShortcutEditor`][ShortcutEditor] · [`Kbd`][Kbd] ·
  [`ThemeSwitcher`][ThemeSwitcher]
- **탐색과 메뉴**　[`Breadcrumbs`][Breadcrumbs] · [`Link`][Link] · [`Tabs`][Tabs] ·
  [`Dropdown`][Dropdown] · [`ContextMenu`][ContextMenu] ·
  [`Pagination`][Pagination]
- **레이아웃**　[`Card`][Card] · [`Accordion`][Accordion] ·
  [`SplitView`][SplitView] · [`FlowLayout`][FlowLayout] ·
  [`ScrollShadow`][ScrollShadow] · [`Divider`][Divider] · [`Spacer`][Spacer]
- **폼과 선택**　[`Button`][Button] · [`ButtonGroup`][ButtonGroup] ·
  [`Input`][Input] · [`NumberInput`][NumberInput] · [`InputOtp`][InputOtp] ·
  [`Textarea`][Textarea] · [`Select`][Select] ·
  [`Autocomplete`][Autocomplete] · [`Listbox`][Listbox] ·
  [`Checkbox`][Checkbox] · [`CheckboxGroup`][CheckboxGroup] ·
  [`Radio`][Radio] · [`RadioGroup`][RadioGroup] · [`Switch`][Switch] ·
  [`Slider`][Slider]
- **날짜와 시간**　[`Calendar`][Calendar] · [`RangeCalendar`][RangeCalendar] ·
  [`DatePicker`][DatePicker] · [`DateRangePicker`][DateRangePicker] ·
  [`DateInput`][DateInput] · [`TimeInput`][TimeInput]
- **데이터와 콘텐츠**　[`Table`][Table] · [`Tree`][Tree] · [`Text`][Text] ·
  [`Avatar`][Avatar] · [`AvatarGroup`][AvatarGroup] · [`Badge`][Badge] ·
  [`Chip`][Chip] · [`Icon`][Icon] · [`Markdown`][Markdown] ·
  [`CodeBlock`][CodeBlock] · [`CodeEditor`][CodeEditor]
- **색상과 미디어**　[`ColorPalette`][ColorPalette] · [`ColorPicker`][ColorPicker] ·
  [`ScreenColorPicker`][ScreenColorPicker] · [`Image`][Image] ·
  [`Carousel`][Carousel] · [`AudioPlayer`][AudioPlayer] ·
  [`VideoPlayer`][VideoPlayer]
- **오버레이**　[`Dialog`][Dialog] · [`Drawer`][Drawer] · [`Popover`][Popover] ·
  [`Tooltip`][Tooltip]
- **피드백**　[`Alert`][Alert] · [`Progress`][Progress] ·
  [`CircularProgress`][CircularProgress] · [`Spinner`][Spinner] ·
  [`Skeleton`][Skeleton] · [`Toast`][Toast]

## 컴포넌트로 완성하는 데스크톱 앱

### 앱 데모 · 작업 관리

이 PySide6 앱은 시작 화면과 메인 창을 모두 HeroSideUI 컴포넌트로 구성했습니다.
제목 표시줄의 검색창, 작업 목록, 편집 양식, 대화 상자가 하나의 테마를 공유해 라이트 모드와
다크 모드가 함께 전환됩니다.

<picture>
  <source media="(prefers-color-scheme: dark)"
    srcset="assets/workspace-dark.webp">
  <img
    src="assets/workspace-light.webp"
    alt="작업 관리 앱의 라이트 모드와 다크 모드 전환, 작업 목록, 세부 정보 패널, 새 작업 만들기 대화 상자">
</picture>

## 문서 및 기여

컴포넌트별 가이드에서는 기본값, 시그널, 키보드 동작을 설명합니다. 앱 전체 설정은 [테마 사용자 지정][custom]에서, 사용자 정의
위젯 연동 방법은 [라이트 모드와 다크 모드][modes]에서 다룹니다. 가이드는 중국어 간체로 제공됩니다.

문서 개선과 간단한 수정은 풀 리퀘스트로 환영합니다. 새 컴포넌트와 공개 API 변경에 관한 논의는 [Issues][issues]에서
시작합니다. 제출 절차는 [기여 가이드][contribute]에 정리되어 있습니다.

## 특별히 감사드립니다

- [HeroUI][thanks-heroui] — HeroUI v2 디자인 시스템에서 HeroSideUI의 색상과 형태, 상호작용에 대한
  영감을 얻었습니다.
- [Qt / PySide6][thanks-qt] — Qt Widgets와 Python 바인딩은 데스크톱 컴포넌트의 기반입니다.
- [pyside-iconify][thanks-icons] — Qt에서 필요한 Iconify 아이콘을 이름으로 불러와 로컬에 캐시할 수 있게
  해 줍니다.

HeroSideUI를 테스트하고 문제를 알려 주시거나 문서와 코드 개선에 참여해 주신 모든 분께 감사드립니다.

## 라이선스

HeroSideUI는 [MIT 라이선스][license]로 배포되는 독립 오픈 소스 프로젝트입니다.
이 프로젝트는 HeroUI 프로젝트와 관련이 없습니다.

[cover]: assets/herosideui.webp
[Window]: ../components/window.md
[SplashScreen]: ../components/splash_screen.md
[MenuBar]: ../components/menu_bar.md
[SystemTray]: ../components/system_tray.md
[ShortcutEditor]: ../components/shortcut_editor.md
[Kbd]: ../components/kbd.md
[ThemeSwitcher]: ../components/theme_switcher.md
[Breadcrumbs]: ../components/breadcrumbs.md
[Link]: ../components/link.md
[Tabs]: ../components/tabs.md
[Dropdown]: ../components/dropdown.md
[ContextMenu]: ../components/context_menu.md
[Pagination]: ../components/pagination.md
[Card]: ../components/card.md
[Accordion]: ../components/accordion.md
[SplitView]: ../components/split_view.md
[FlowLayout]: ../components/flow_layout.md
[ScrollShadow]: ../components/scroll_shadow.md
[Divider]: ../components/divider.md
[Spacer]: ../components/spacer.md
[Button]: ../components/button.md
[ButtonGroup]: ../components/button.md
[Input]: ../components/input.md
[NumberInput]: ../components/number_input.md
[InputOtp]: ../components/input_otp.md
[Textarea]: ../components/textarea.md
[Select]: ../components/select.md
[Autocomplete]: ../components/autocomplete.md
[Listbox]: ../components/listbox.md
[Checkbox]: ../components/checkbox.md
[CheckboxGroup]: ../components/checkbox.md
[Radio]: ../components/radio.md
[RadioGroup]: ../components/radio.md
[Switch]: ../components/switch.md
[Slider]: ../components/slider.md
[Calendar]: ../components/calendar.md
[RangeCalendar]: ../components/calendar.md
[DatePicker]: ../components/date_picker.md
[DateRangePicker]: ../components/date_picker.md
[DateInput]: ../components/date_input.md
[TimeInput]: ../components/time_input.md
[Table]: ../components/table.md
[Tree]: ../components/tree.md
[Text]: ../components/text.md
[Avatar]: ../components/avatar.md
[AvatarGroup]: ../components/avatar.md
[Badge]: ../components/badge.md
[Chip]: ../components/chip.md
[Icon]: ../components/icon.md
[Markdown]: ../components/markdown.md
[CodeBlock]: ../components/code_block.md
[CodeEditor]: ../components/code_editor.md
[ColorPalette]: ../components/color_palette.md
[ColorPicker]: ../components/color_picker.md
[ScreenColorPicker]: ../components/screen_color_picker.md
[Image]: ../components/image.md
[Carousel]: ../components/carousel.md
[AudioPlayer]: ../components/media_player.md
[VideoPlayer]: ../components/media_player.md
[Dialog]: ../components/dialog.md
[Drawer]: ../components/drawer.md
[Popover]: ../components/popover.md
[Tooltip]: ../components/tooltip.md
[Alert]: ../components/alert.md
[Progress]: ../components/progress.md
[CircularProgress]: ../components/progress.md
[Spinner]: ../components/spinner.md
[Skeleton]: ../components/skeleton.md
[Toast]: ../components/toast.md
[custom]: ../theme/theme-customization.md
[modes]: ../theme/theme-provider.md
[issues]: https://github.com/LingChen-tsjmdlc/HeroSideUI/issues
[contribute]: ../../CONTRIBUTING.md
[license]: ../../LICENSE
[thanks-heroui]: https://heroui.com/
[thanks-qt]: https://doc.qt.io/qtforpython-6/
[thanks-icons]: https://github.com/LingChen-tsjmdlc/pyside-iconify
