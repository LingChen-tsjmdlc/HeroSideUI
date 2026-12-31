# <picture><source type="image/svg+xml" srcset="assets/herosideui.svg">![HeroSideUI][cover]</picture>

<!-- markdownlint-configure-file
{ "MD033": { "allowed_elements": ["p","strong","img","br","sub","a",
  "picture","source","details","summary"] } }
-->

<p align="center">
  <strong>HeroSideUI</strong> は、Python デスクトップアプリ向けに 61 系統のコンポーネントを提供する PySide6
  ライブラリです。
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
    <strong>日本語</strong> ·
    <a href="README.ko.md">한국어</a> ·
    <a href="README.es.md">Español</a> ·
    <a href="README.fr.md">Français</a> ·
    <a href="README.de.md">Deutsch</a> ·
    <a href="README.ru.md">Русский</a> ·
    <a href="README.pt-BR.md">Português (BR)</a>
  </sub>
</p>

## HeroSideUI を選ぶ理由

HeroSideUI は HeroUI v2 のデザインを Qt Widgets に取り入れたライブラリです。
既存の PySide6 アプリでボタン一つから導入でき、新規開発では起動画面からシステムトレイまで外観を統一できます。

- **段階的な導入** — 既存のシグナル、スロット、イベントループをそのままに、同じレイアウトで Qt 標準のウィジェットと併用できます。
- **自由な組み合わせ** — `Window.set_center()` で既存の検索欄をタイトルバーに置けます。
  カードやプレーヤーの操作部にも自作の `QWidget` を追加できます。
- **統一したデザイン** — 配色、フォント、角の丸みを一括で指定し、外観はシステムに合わせられます。
  ラベル、チェックマーク、タブにはアニメーションが組み込まれています。
- **デスクトップ操作** — 同じ `ContextMenu` を右クリックメニューとしても、選択範囲を保つフローティングツールバーとしても使えます。
- **選択状態の管理** — `Select` と `Tree` は選択状態を内部で管理でき、アプリ側から制御することもできます。
- **メディア機能は任意** — 基本機能は PySide6 Essentials で動作します。
  音声や動画の再生には `media` オプションで Qt Multimedia を追加できます。

## クイックスタート

1. **Git で HeroSideUI をインストール**

   ```bash
   pip install git+https://github.com/LingChen-tsjmdlc/HeroSideUI.git@main
   ```

2. **`main.py` を作成**

   ```python
   from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
   from hero_side_ui import Button, HeroSideUIProvider, ThemeProvider

   app = QApplication([])
   HeroSideUIProvider.setup(app, theme="auto")

   window = QWidget()
   layout = QVBoxLayout(window)
   button = Button("テーマを切り替える", color="default")
   button.clicked.connect(ThemeProvider.instance().toggle)
   layout.addWidget(button)
   window.show()
   app.exec()
   ```

3. **`python main.py` を実行。**
   「テーマを切り替える」をクリックすると、ライトモードとダークモードが切り替わります。

## コンポーネント一覧

- **ウィンドウとデスクトップ**　[`Window`][Window] · [`SplashScreen`][SplashScreen] ·
  [`MenuBar`][MenuBar] · [`SystemTray`][SystemTray] ·
  [`ShortcutEditor`][ShortcutEditor] · [`Kbd`][Kbd] ·
  [`ThemeSwitcher`][ThemeSwitcher]
- **ナビゲーションとメニュー**　[`Breadcrumbs`][Breadcrumbs] · [`Link`][Link] ·
  [`Tabs`][Tabs] · [`Dropdown`][Dropdown] · [`ContextMenu`][ContextMenu] ·
  [`Pagination`][Pagination]
- **レイアウト**　[`Card`][Card] · [`Accordion`][Accordion] ·
  [`SplitView`][SplitView] · [`FlowLayout`][FlowLayout] ·
  [`ScrollShadow`][ScrollShadow] · [`Divider`][Divider] · [`Spacer`][Spacer]
- **フォームと選択**　[`Button`][Button] · [`ButtonGroup`][ButtonGroup] ·
  [`Input`][Input] · [`NumberInput`][NumberInput] · [`InputOtp`][InputOtp] ·
  [`Textarea`][Textarea] · [`Select`][Select] ·
  [`Autocomplete`][Autocomplete] · [`Listbox`][Listbox] ·
  [`Checkbox`][Checkbox] · [`CheckboxGroup`][CheckboxGroup] ·
  [`Radio`][Radio] · [`RadioGroup`][RadioGroup] · [`Switch`][Switch] ·
  [`Slider`][Slider]
- **日付と時刻**　[`Calendar`][Calendar] · [`RangeCalendar`][RangeCalendar] ·
  [`DatePicker`][DatePicker] · [`DateRangePicker`][DateRangePicker] ·
  [`DateInput`][DateInput] · [`TimeInput`][TimeInput]
- **データとコンテンツ**　[`Table`][Table] · [`Tree`][Tree] · [`Text`][Text] ·
  [`Avatar`][Avatar] · [`AvatarGroup`][AvatarGroup] · [`Badge`][Badge] ·
  [`Chip`][Chip] · [`Icon`][Icon] · [`Markdown`][Markdown] ·
  [`CodeBlock`][CodeBlock] · [`CodeEditor`][CodeEditor]
- **色とメディア**　[`ColorPalette`][ColorPalette] · [`ColorPicker`][ColorPicker] ·
  [`ScreenColorPicker`][ScreenColorPicker] · [`Image`][Image] ·
  [`Carousel`][Carousel] · [`AudioPlayer`][AudioPlayer] ·
  [`VideoPlayer`][VideoPlayer]
- **オーバーレイ**　[`Dialog`][Dialog] · [`Drawer`][Drawer] · [`Popover`][Popover] ·
  [`Tooltip`][Tooltip]
- **フィードバック**　[`Alert`][Alert] · [`Progress`][Progress] ·
  [`CircularProgress`][CircularProgress] · [`Spinner`][Spinner] ·
  [`Skeleton`][Skeleton] · [`Toast`][Toast]

## コンポーネントを組み合わせてデスクトップアプリを作る

### アプリのデモ · タスク管理

この PySide6 アプリでは、スプラッシュ画面とメインウィンドウの両方に HeroSideUI のコンポーネントを使っています。
タイトルバーの検索欄、タスク一覧、編集フォーム、ダイアログは共通のテーマを使い、ライトモードとダークモードが一斉に切り替わります。

<picture>
  <source media="(prefers-color-scheme: dark)"
    srcset="assets/workspace-dark.webp">
  <img
    src="assets/workspace-light.webp"
    alt="タスク管理アプリのライトモードとダークモードの切り替え、タスク一覧、詳細パネル、新規タスクの作成ダイアログ">
</picture>

## ドキュメントとコントリビューション

各コンポーネントのガイドでは、デフォルト値、シグナル、キーボード操作を解説しています。
アプリ全体の設定は[テーマのカスタマイズ][custom]、独自のウィジェットとの連携は[ライトモードとダークモード][modes]で紹介しています。
ガイドの言語は簡体字中国語です。

ドキュメントの改善や小さな修正はプルリクエストで受け付けています。
新しいコンポーネントや公開 API の変更については、まず [Issues][issues] で議論します。
提出手順は[コントリビューションガイド][contribute]にまとめています。

## 謝辞

- [HeroUI][thanks-heroui] —
  HeroSideUI の配色や形状、操作感は HeroUI v2 のデザインシステムから着想を得ています。
- [Qt / PySide6][thanks-qt] —
  Qt Widgets と Python バインディングがデスクトップコンポーネントの基盤を支えています。
- [pyside-iconify][thanks-icons] — Qt で必要な Iconify アイコンを名前で読み込み、ローカルにキャッシュできます。

HeroSideUI のテストや不具合の報告、ドキュメントの改善、コードの提供にご協力くださる皆さまに感謝します。

## ライセンス

HeroSideUI は [MIT ライセンス][license] で公開されている独立したオープンソースプロジェクトです。
本プロジェクトは HeroUI プロジェクトとは無関係です。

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
